"""The assembled result of one check, before it is rendered."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from ats_core.analysis.pipeline import AiAnalysis
from ats_core.checks.keywords import KeywordReport, match_keywords
from ats_core.checks.parseability import ParseabilityReport, audit
from ats_core.extract import ExtractedDocument
from ats_core.privacy.pii import PiiKind, RedactionResult, redact_pii

__all__ = ["CheckReport", "build_report", "pii_counts"]


@dataclass(frozen=True, slots=True)
class CheckReport:
    source_name: str
    document: ExtractedDocument
    parseability: ParseabilityReport
    keywords: KeywordReport | None
    redaction: RedactionResult
    ai: AiAnalysis | None = None
    client: str | None = None


def build_report(
    document: ExtractedDocument,
    *,
    source_name: str,
    jd_text: str | None = None,
    extra_names: Sequence[str] = (),
    today: date | None = None,
) -> CheckReport:
    # Keywords count only what a reader can see; redaction covers everything,
    # because hidden text can contain personal data too.
    keywords = match_keywords(document.visible_text, jd_text) if jd_text is not None else None
    return CheckReport(
        source_name=source_name,
        document=document,
        parseability=audit(document),
        keywords=keywords,
        redaction=redact_pii(document.text, extra_names=extra_names, today=today),
    )


def pii_counts(redaction: RedactionResult) -> dict[PiiKind, int]:
    return {kind: redaction.count(kind) for kind in PiiKind if redaction.count(kind)}
