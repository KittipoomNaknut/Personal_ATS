"""Assemble an ATS check report and render it as text (Thai / English) or JSON.

The report never contains personal values: it only counts what redaction would
remove. The redacted text itself is available separately for inspection.
"""

from __future__ import annotations

from ats_core.checks.issues import Language
from ats_core.report.as_json import render_json, to_dict
from ats_core.report.as_text import render_text
from ats_core.report.model import CheckReport, build_report

__all__ = ["CheckReport", "Language", "build_report", "render_json", "render_text", "to_dict"]
