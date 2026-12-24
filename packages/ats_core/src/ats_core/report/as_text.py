"""Render a check report as Thai or English text."""

from __future__ import annotations

from typing import Final

from ats_core.analysis.models import Verdict
from ats_core.analysis.pipeline import RequirementResult
from ats_core.checks.issues import Language, Severity, render_issue
from ats_core.checks.keywords import KeywordReport, SkillMatch
from ats_core.report.labels import LABELS, PII_LABELS
from ats_core.report.model import CheckReport, pii_counts

__all__ = ["render_text"]


def _percent(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.0f}%"


def _match_line(match: SkillMatch, labels: dict[str, str]) -> str:
    name = match.requirement.skill.name
    if not match.found:
        return f"    [ ] {name}"
    line = f"    [x] {name}"
    if not match.exact_term:
        line += (
            "  ("
            + labels["synonym"].format(
                resume=match.resume_mentions[0].text, jd=match.requirement.terms[0]
            )
            + ")"
        )
    return line


def _keyword_lines(keywords: KeywordReport | None, labels: dict[str, str]) -> list[str]:
    lines = ["", labels["keywords"]]
    if keywords is None:
        return [*lines, f"  {labels['no_jd']}"]
    if not keywords.matches:
        return [*lines, f"  {labels['no_jd_skills']}"]
    for key, matches, coverage in (
        ("required", keywords.required, keywords.required_coverage),
        ("preferred", keywords.preferred, keywords.preferred_coverage),
    ):
        if matches:
            found = sum(m.found for m in matches)
            lines.append(f"  {labels[key]}: {found}/{len(matches)} ({_percent(coverage)})")
            lines.extend(_match_line(m, labels) for m in matches)
    if keywords.resume_only:
        names = ", ".join(s.name for s in keywords.resume_only)
        lines.append(f"  {labels['resume_only']}: {names}")
    return lines


_MARK: Final = {Verdict.MET: "[x]", Verdict.PARTIAL: "[~]", Verdict.NOT_MET: "[ ]"}
_COMPONENTS: Final = ("required", "preferred", "experience", "keywords", "education")


def _requirement_lines(result: RequirementResult, labels: dict[str, str]) -> list[str]:
    requirement, consensus = result.requirement, result.consensus
    line = f"    {_MARK[consensus.verdict]} {requirement.id} {requirement.text}"
    if requirement.min_years is not None and result.years is not None:
        line += "  (" + labels["years"].format(need=requirement.min_years, have=result.years) + ")"
    if consensus.low_confidence:
        line += f"  [{labels['low_confidence']} {'/'.join(v.value for v in consensus.votes)}]"
    lines = [line]
    lines.extend(f'        {labels["evidence"]}: "{text}"' for text in result.evidence_text)
    if result.rationale:
        lines.append(f"        {labels['reason']}: {result.rationale}")
    return lines


def _ai_lines(report: CheckReport, labels: dict[str, str]) -> list[str]:
    ai = report.ai
    if ai is None:
        return []
    score = ai.score
    names = dict(zip(_COMPONENTS, labels["component_names"].split("|"), strict=True))
    lines = [
        "",
        f"{labels['ai']}: {score.final:.2f} / 1.00  ({score.match:.2f} {labels['ai_before']})",
    ]
    if score.components:
        parts = [f"{names[k]} {v:.2f}" for k, v in score.components.items()]
        lines.append(f"  {labels['components']}: " + " | ".join(parts))
    by_id = {r.requirement.id: r for r in ai.results}
    for requirement_id in score.failed_knockouts:
        lines.append(f"  [!] {labels['knockout']}: {by_id[requirement_id].requirement.text}")
    for key, required in (("required", True), ("preferred", False)):
        group = [r for r in ai.results if r.requirement.required is required]
        if group:
            met = sum(r.consensus.verdict is Verdict.MET for r in group)
            lines.append(f"  {labels[key]}: {met}/{len(group)}")
            for result in group:
                lines.extend(_requirement_lines(result, labels))
    if ai.warnings:
        lines.append(f"  {labels['notes']}:")
        lines.extend(f"    - {warning}" for warning in ai.warnings)
    client = f" ({labels['client']}: {report.client})" if report.client else ""
    lines.append(f"  {labels['cost']}: {ai.cost_usd} USD{client}")
    return lines


def render_text(report: CheckReport, language: Language = "th") -> str:
    labels = LABELS[language]
    doc = report.document
    unit = labels["page"] if doc.page_count == 1 else labels["pages"]
    pages = f", {doc.page_count} {unit}" if doc.page_count else ""
    lines = [
        f"{labels['title']}: {report.source_name}",
        "=" * 60,
        f"{labels['format']}: {doc.source_format.value.upper()}{pages}",
        "",
        f"{labels['parseability']}: {report.parseability.score:.2f} / 1.00",
    ]
    if not report.parseability.issues:
        lines.append(f"  {labels['no_issues']}")
    for severity in Severity:
        for issue in report.parseability.by_severity(severity):
            problem, fix = render_issue(issue, language)
            lines.append(f"  [{labels[severity.value]}] {problem}")
            lines.append(f"      {labels['fix']}: {fix}")
    sections = sorted(s.value for s in report.parseability.sections_found)
    lines.append(f"  {labels['sections']}: {', '.join(sections) or '-'}")
    lines.extend(_keyword_lines(report.keywords, labels))
    lines.extend(_ai_lines(report, labels))
    lines.extend(["", labels["privacy"]])
    counts = pii_counts(report.redaction)
    if counts:
        pii_labels = PII_LABELS[language]
        lines.append("  " + ", ".join(f"{pii_labels[k]} {n}" for k, n in counts.items()))
    else:
        lines.append(f"  {labels['privacy_none']}")
    return "\n".join(lines) + "\n"
