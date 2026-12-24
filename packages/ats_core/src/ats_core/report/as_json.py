"""Render a check report as JSON."""

from __future__ import annotations

import json
from typing import Any, Final

from ats_core.analysis.pipeline import AiAnalysis
from ats_core.checks.issues import Language, render_issue
from ats_core.checks.keywords import SkillMatch
from ats_core.report.model import CheckReport, pii_counts

__all__ = ["render_json", "to_dict"]

REPORT_VERSION: Final = 2  # 2: optional "ai" section


def _match_json(match: SkillMatch) -> dict[str, Any]:
    return {
        "skill_id": match.requirement.skill.id,
        "name": match.requirement.skill.name,
        "importance": match.requirement.importance.value,
        "jd_terms": list(match.requirement.terms),
        "found": match.found,
        "exact_term": match.exact_term,
        "resume_terms": sorted({m.text for m in match.resume_mentions}),
    }


def _ai_json(ai: AiAnalysis | None) -> dict[str, Any] | None:
    if ai is None:
        return None
    return {
        "analysis_id": ai.analysis_id,
        "job_title": ai.job_title,
        "score": ai.score.final,
        "match": ai.score.match,
        "components": dict(ai.score.components),
        "weights_used": dict(ai.score.weights_used),
        "failed_knockouts": list(ai.score.failed_knockouts),
        "total_years": ai.total_years,
        "requirements": [
            {
                "id": r.requirement.id,
                "text": r.requirement.text,
                "kind": r.requirement.kind.value,
                "required": r.requirement.required,
                "min_years": r.requirement.min_years,
                "knockout": r.requirement.knockout,
                "verdict": r.consensus.verdict.value,
                "votes": [v.value for v in r.consensus.votes],
                "low_confidence": r.consensus.low_confidence,
                "downgraded": r.consensus.chosen.downgraded,
                "years": r.years,
                "evidence": list(r.evidence_text),
                "rationale": r.rationale,
            }
            for r in ai.results
        ],
        "warnings": list(ai.warnings),
        "cost_usd": str(ai.cost_usd),
    }


def to_dict(report: CheckReport, language: Language = "th") -> dict[str, Any]:
    """Stable, JSON-serialisable view of the report (no personal values)."""
    keywords = report.keywords
    return {
        "report_version": REPORT_VERSION,
        "source": report.source_name,
        "format": report.document.source_format.value,
        "pages": report.document.page_count,
        "parseability": {
            "score": report.parseability.score,
            "sections_found": sorted(s.value for s in report.parseability.sections_found),
            "issues": [
                {
                    "code": issue.code.value,
                    "severity": issue.severity.value,
                    "problem": render_issue(issue, language)[0],
                    "fix": render_issue(issue, language)[1],
                    "details": dict(issue.details),
                }
                for issue in report.parseability.issues
            ],
        },
        "keywords": None
        if keywords is None
        else {
            "required_coverage": keywords.required_coverage,
            "preferred_coverage": keywords.preferred_coverage,
            "matches": [_match_json(m) for m in keywords.matches],
            "resume_only": [s.id for s in keywords.resume_only],
        },
        "ai": _ai_json(report.ai),
        "client": report.client,
        "privacy": {k.value: n for k, n in pii_counts(report.redaction).items()},
    }


def render_json(report: CheckReport, language: Language = "th") -> str:
    return json.dumps(to_dict(report, language), ensure_ascii=False, indent=2) + "\n"
