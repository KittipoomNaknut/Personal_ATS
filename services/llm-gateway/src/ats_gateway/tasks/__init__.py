"""The three AI tasks: prompts, output schemas, request builders and output parsing.

Each task has a versioned prompt file (``prompts/<task>.v1.md``), a JSON schema
enforced by the API (structured outputs) and a pydantic model that validates the
result again, including constraints the API cannot enforce (numeric ranges,
list lengths).

Untrusted text (job descriptions, resumes) never goes into the system prompt:
it is sent in the user message inside clearly named tags, and occurrences of
those tag names inside the text are neutralised so the data cannot close the
tag and pose as instructions.
"""

from __future__ import annotations

from ats_gateway.tasks.parsing import InvalidOutputError, parse_output
from ats_gateway.tasks.requests import (
    PROMPT_VERSION,
    judge_request,
    parse_jd_request,
    structure_request,
    system_prompt,
)
from ats_gateway.tasks.schemas import (
    JUDGE_SCHEMA,
    MAX_REQUIREMENTS,
    PARSE_JD_SCHEMA,
    STRUCTURE_SCHEMA,
    BulletIn,
    JobDescriptionOutput,
    JudgeOutput,
    RequirementIn,
    ResumeStructureOutput,
)

__all__ = [
    "JUDGE_SCHEMA",
    "MAX_REQUIREMENTS",
    "PARSE_JD_SCHEMA",
    "PROMPT_VERSION",
    "STRUCTURE_SCHEMA",
    "BulletIn",
    "InvalidOutputError",
    "JobDescriptionOutput",
    "JudgeOutput",
    "RequirementIn",
    "ResumeStructureOutput",
    "judge_request",
    "parse_jd_request",
    "parse_output",
    "structure_request",
    "system_prompt",
]
