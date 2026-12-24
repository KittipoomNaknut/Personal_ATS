"""Input models, output models and the JSON schemas sent to the API."""

from __future__ import annotations

from typing import Any, Final, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "JUDGE_SCHEMA",
    "MAX_REQUIREMENTS",
    "PARSE_JD_SCHEMA",
    "STRUCTURE_SCHEMA",
    "BulletIn",
    "JobDescriptionOutput",
    "JudgeOutput",
    "RequirementIn",
    "ResumeStructureOutput",
]

MAX_REQUIREMENTS: Final = 40
MAX_EVIDENCE: Final = 3

Kind = Literal[
    "skill", "experience", "education", "certification", "language", "soft_skill", "other"
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RequirementOut(_Strict):
    text: str = Field(min_length=1)
    kind: Kind
    importance: Literal["required", "preferred"]
    min_years: float | None = Field(ge=0, le=50)
    knockout: bool


class JobDescriptionOutput(_Strict):
    job_title: str
    requirements: list[RequirementOut] = Field(max_length=MAX_REQUIREMENTS)


class JobOut(_Strict):
    title: str
    organization: str
    start: str
    end: str
    bullet_ids: list[str]


class EducationOut(_Strict):
    degree: str
    field: str
    institution: str
    year: str


class LanguageOut(_Strict):
    language: str
    level: str


class ResumeStructureOutput(_Strict):
    jobs: list[JobOut]
    education: list[EducationOut]
    certifications: list[str]
    languages: list[LanguageOut]


class EvidenceOut(_Strict):
    bullet_id: str
    quote: str


class JudgeOutput(_Strict):
    verdict: Literal["met", "partial", "not_met"]
    evidence: list[EvidenceOut] = Field(max_length=MAX_EVIDENCE)
    rationale: str


# ── JSON schemas sent to the API ─────────────────────────────────────────


def _object(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_STRING: Final = {"type": "string"}

PARSE_JD_SCHEMA: Final = _object(
    {
        "job_title": _STRING,
        "requirements": {
            "type": "array",
            "items": _object(
                {
                    "text": _STRING,
                    "kind": {"type": "string", "enum": list(get_args(Kind))},
                    "importance": {"type": "string", "enum": ["required", "preferred"]},
                    "min_years": {"anyOf": [{"type": "number"}, {"type": "null"}]},
                    "knockout": {"type": "boolean"},
                }
            ),
        },
    }
)

STRUCTURE_SCHEMA: Final = _object(
    {
        "jobs": {
            "type": "array",
            "items": _object(
                {
                    "title": _STRING,
                    "organization": _STRING,
                    "start": _STRING,
                    "end": _STRING,
                    "bullet_ids": {"type": "array", "items": _STRING},
                }
            ),
        },
        "education": {
            "type": "array",
            "items": _object(
                {"degree": _STRING, "field": _STRING, "institution": _STRING, "year": _STRING}
            ),
        },
        "certifications": {"type": "array", "items": _STRING},
        "languages": {"type": "array", "items": _object({"language": _STRING, "level": _STRING})},
    }
)

JUDGE_SCHEMA: Final = _object(
    {
        "verdict": {"type": "string", "enum": ["met", "partial", "not_met"]},
        "evidence": {
            "type": "array",
            "items": _object({"bullet_id": _STRING, "quote": _STRING}),
        },
        "rationale": _STRING,
    }
)


# ── Inputs ───────────────────────────────────────────────────────────────


class BulletIn(_Strict):
    id: str = Field(pattern=r"^b\d{1,4}$")
    text: str = Field(max_length=2_000)


class RequirementIn(_Strict):
    id: str = Field(min_length=1, max_length=20)
    text: str = Field(min_length=1, max_length=1_000)
    kind: Kind
    importance: Literal["required", "preferred"]
    min_years: float | None = Field(default=None, ge=0, le=50)
    knockout: bool = False
