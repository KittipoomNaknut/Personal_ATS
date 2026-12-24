"""``ats check``: audit a resume, optionally with AI analysis."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Final, TextIO

from ats_core.analysis.estimate import Estimate
from ats_core.analysis.pipeline import AnalysisCancelled, run_ai_analysis
from ats_core.billing.ledger import Ledger
from ats_core.cli.common import (
    EXIT_AI_FAILED,
    EXIT_CANCELLED,
    EXIT_UNPARSEABLE,
    EXIT_USAGE,
    CliError,
    Confirm,
    read_bytes,
)
from ats_core.extract import ExtractionError, UnsupportedFormatError, extract_document
from ats_core.gateway_client import GatewayClient, GatewayError, default_socket_path
from ats_core.paths import ledger_path
from ats_core.report import CheckReport, Language, build_report, render_json, render_text

__all__ = ["check"]

MAX_JD_TEXT_BYTES: Final = 1024 * 1024


def _read_jd(path: Path) -> str:
    """A job description may be plain text, PDF or DOCX."""
    data = read_bytes(path)
    try:
        return extract_document(data).text
    except UnsupportedFormatError:
        pass
    except ExtractionError as exc:
        raise CliError(f"cannot parse job description {path}: {exc}", EXIT_UNPARSEABLE) from exc
    if len(data) > MAX_JD_TEXT_BYTES:
        raise CliError(f"job description {path} is larger than 1 MB", EXIT_UNPARSEABLE)
    return data.decode("utf-8", errors="replace")


def _estimate_text(estimate: Estimate, remaining: str | None) -> str:
    lines = [
        f"Estimated cost of judging {estimate.calls_min}-{estimate.calls_max} calls: "
        f"{estimate.judge_low:.4f}-{estimate.judge_high:.4f} USD ({estimate.basis})",
        f"Already spent on this analysis: {estimate.spent:.4f} USD",
        f"Expected total: {estimate.total_low:.4f}-{estimate.total_high:.4f} USD",
    ]
    if remaining is not None:
        lines.append(f"Daily budget remaining: {remaining} USD")
    return "\n".join(lines)


def check(args: argparse.Namespace, out: TextIO, env: Mapping[str, str], confirm: Confirm) -> None:
    if (args.ai or args.client) and args.jd is None:
        raise CliError("--ai needs a job description (--jd)", EXIT_USAGE)
    if args.client and not args.ai:
        raise CliError("--client only applies with --ai", EXIT_USAGE)
    data = read_bytes(args.resume)
    try:
        document = extract_document(data)
    except ExtractionError as exc:
        raise CliError(f"cannot parse {args.resume}: {exc}", EXIT_UNPARSEABLE) from exc
    jd_text = _read_jd(args.jd) if args.jd is not None else None
    language: Language = args.lang
    report = build_report(
        document, source_name=args.resume.name, jd_text=jd_text, extra_names=args.name
    )

    if args.ai and jd_text is not None:
        report = _with_ai(args, report, document.visible_text, jd_text, env, confirm, language)

    out.write(render_json(report, language) if args.json else render_text(report, language))
    if args.show_redacted:
        out.write("\n" + "-" * 60 + "\n" + report.redaction.text + "\n")


def _with_ai(
    args: argparse.Namespace,
    report: CheckReport,
    visible_text: str,
    jd_text: str,
    env: Mapping[str, str],
    confirm: Confirm,
    language: Language,
) -> CheckReport:
    try:
        gateway = GatewayClient(default_socket_path(env))
        health = gateway.health()
    except GatewayError as exc:
        raise CliError(str(exc), EXIT_AI_FAILED) from exc
    remaining = str(health.get("budget", {}).get("remaining_usd")) if health else None

    def decide(estimate: Estimate) -> bool:
        text = _estimate_text(estimate, remaining)
        print(text, file=sys.stderr)
        return True if args.yes else confirm("Continue with the AI analysis?")

    with Ledger(ledger_path(env)) as ledger:
        client_id = ledger.client_for(args.client).id if args.client else None
        try:
            analysis = run_ai_analysis(
                visible_text,
                jd_text,
                gateway,
                ledger,
                parseability=report.parseability.score,
                keyword_coverage=report.keywords.required_coverage if report.keywords else None,
                client_id=client_id,
                extra_names=args.name,
                language=language,
                on_progress=lambda message: print(f"... {message}", file=sys.stderr),
                confirm=decide,
            )
        except AnalysisCancelled as exc:
            raise CliError(
                f"cancelled; {exc.cost_usd} USD was spent reading the documents", EXIT_CANCELLED
            ) from exc
        except GatewayError as exc:
            spent = f" ({exc.cost_usd} USD spent on that step)" if exc.cost_usd is not None else ""
            raise CliError(f"AI analysis failed: {exc}{spent}", EXIT_AI_FAILED) from exc
    return replace(report, ai=analysis, client=args.client)
