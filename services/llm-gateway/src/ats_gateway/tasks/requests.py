"""Build the Claude request of each task from its versioned prompt."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from functools import cache
from importlib import resources
from typing import Any, Final, Literal

from ats_gateway.claude.caller import ClaudeRequest
from ats_gateway.tasks.schemas import (
    JUDGE_SCHEMA,
    PARSE_JD_SCHEMA,
    STRUCTURE_SCHEMA,
    BulletIn,
    RequirementIn,
)

__all__ = [
    "PROMPT_VERSION",
    "judge_request",
    "parse_jd_request",
    "structure_request",
    "system_prompt",
]

PROMPT_VERSION: Final = "v1"

_TAGS: Final = ("job_description", "resume", "facts", "requirement")
_TAG_PATTERN: Final = re.compile(rf"<(/?\s*(?:{'|'.join(_TAGS)}))", re.IGNORECASE)


def _json_format(schema: dict[str, Any]) -> dict[str, Any]:
    return {"type": "json_schema", "schema": schema}


@cache
def system_prompt(task: str) -> str:
    path = resources.files(__package__).joinpath(f"prompts/{task}.{PROMPT_VERSION}.md")
    return path.read_text(encoding="utf-8").strip()


def _neutralise(text: str) -> str:
    """Stop untrusted text from opening or closing our tags (``<`` becomes U+2039)."""
    return _TAG_PATTERN.sub("\u2039\\1", text)


def _resume_block(bullets: Sequence[BulletIn]) -> str:
    lines = "\n".join(f"{b.id}: {_neutralise(b.text)}" for b in bullets)
    return f"<resume>\n{lines}\n</resume>"


def parse_jd_request(jd_text: str) -> ClaudeRequest:
    return ClaudeRequest(
        task=f"parse_jd.{PROMPT_VERSION}",
        system=system_prompt("parse_jd"),
        messages=[
            {
                "role": "user",
                "content": f"<job_description>\n{_neutralise(jd_text)}\n</job_description>",
            }
        ],
        max_tokens=16_000,
        effort="high",
        output_format=_json_format(PARSE_JD_SCHEMA),
    )


def structure_request(bullets: Sequence[BulletIn]) -> ClaudeRequest:
    return ClaudeRequest(
        task=f"structure_resume.{PROMPT_VERSION}",
        system=system_prompt("structure_resume"),
        messages=[{"role": "user", "content": _resume_block(bullets)}],
        max_tokens=16_000,
        effort="medium",
        output_format=_json_format(STRUCTURE_SCHEMA),
    )


def judge_request(
    requirement: RequirementIn,
    bullets: Sequence[BulletIn],
    *,
    total_years: float | None,
    language: Literal["th", "en"],
) -> ClaudeRequest:
    facts = {"total_years_of_experience": total_years}
    detail = {
        "text": requirement.text,
        "kind": requirement.kind,
        "importance": requirement.importance,
        "min_years": requirement.min_years,
    }
    rationale_language = "Thai" if language == "th" else "English"
    return ClaudeRequest(
        task=f"judge.{PROMPT_VERSION}",
        system=system_prompt("judge"),
        messages=[
            {
                "role": "user",
                "content": [
                    # The resume is identical for every requirement of an analysis:
                    # cache it, and put what changes after it.
                    {
                        "type": "text",
                        "text": _resume_block(bullets),
                        "cache_control": {"type": "ephemeral"},
                    },
                    {
                        "type": "text",
                        "text": (
                            f"<facts>\n{json.dumps(facts, ensure_ascii=False)}\n</facts>\n"
                            "<requirement>\n"
                            f"{_neutralise(json.dumps(detail, ensure_ascii=False))}\n"
                            "</requirement>\n"
                            f"Write the rationale in {rationale_language}."
                        ),
                    },
                ],
            }
        ],
        max_tokens=4_000,
        effort="high",
        output_format=_json_format(JUDGE_SCHEMA),
    )
