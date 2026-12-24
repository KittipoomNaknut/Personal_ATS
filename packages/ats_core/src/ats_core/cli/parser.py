"""Command-line arguments of ``ats``."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from ats_core import __version__

__all__ = ["build_parser"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ats", description="Check how an applicant tracking system reads a resume."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser(
        "check", help="audit a resume, optionally against a job description"
    )
    check.add_argument("resume", type=Path, help="resume file (PDF or DOCX)")
    check.add_argument("--jd", type=Path, help="job description (text, PDF or DOCX)")
    check.add_argument("--lang", choices=("th", "en"), default="th", help="report language")
    check.add_argument("--json", action="store_true", help="machine-readable output")
    check.add_argument(
        "--name", action="append", default=[], metavar="NAME",
        help="the candidate's name, to make sure it is redacted (repeatable)",
    )  # fmt: skip
    check.add_argument(
        "--show-redacted", action="store_true",
        help="also print the resume text exactly as it would be sent to AI (personal data removed)",
    )  # fmt: skip
    check.add_argument("--ai", action="store_true", help="also judge every requirement with Claude")
    check.add_argument("--client", metavar="NAME", help="bill this analysis to a client")
    check.add_argument("--yes", action="store_true", help="accept the cost estimate without asking")

    costs = commands.add_parser("costs", help="what analyses cost, per client")
    costs.add_argument("--client", metavar="NAME")
    period = costs.add_mutually_exclusive_group()
    period.add_argument("--month", metavar="YYYY-MM", help="default: the current month")
    period.add_argument("--from", dest="start", type=date.fromisoformat, metavar="YYYY-MM-DD")
    costs.add_argument("--to", dest="end", type=date.fromisoformat, metavar="YYYY-MM-DD")
    costs.add_argument("--fx", metavar="RATE", help="THB per USD, e.g. 36.20")
    costs.add_argument("--markup", metavar="PERCENT", default="0", help="added on top of cost")
    costs.add_argument("--csv", action="store_true", help="CSV output")
    costs.add_argument(
        "--invoice", action="store_true", help="save an invoice snapshot (needs --client and --fx)"
    )

    forget = commands.add_parser("forget", help="remove a client's name and document fingerprints")
    forget.add_argument("--client", metavar="NAME", required=True)
    forget.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    return parser
