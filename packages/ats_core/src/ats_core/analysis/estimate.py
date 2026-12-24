"""Cost estimate for the judging phase, shown to the operator before any of it is spent."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

from ats_core.analysis.models import Bullet, Requirement
from ats_core.billing.ledger import Ledger

__all__ = ["Estimate", "estimate_judging"]

JUDGE_TASK: Final = "judge.v1"
_MIN_HISTORY: Final = 5
# Before there is history: Opus 5.5 rates per million tokens. The first judge call
# writes the resume to the cache, later ones read it; output includes thinking.
_INPUT_RATE: Final = Decimal(4)
_CACHE_WRITE_RATE: Final = Decimal(5)
_CACHE_READ_RATE: Final = Decimal("0.20")
_OUTPUT_RATE: Final = Decimal(20)
_PROMPT_OVERHEAD_TOKENS: Final = 900  # instructions + requirement + facts
_OUTPUT_TOKENS_LOW: Final = 300
_OUTPUT_TOKENS_HIGH: Final = 2_000
_CHARS_PER_TOKEN: Final = 3  # conservative for mixed Thai / English


@dataclass(frozen=True, slots=True)
class Estimate:
    """Cost estimate for the judging phase (the expensive part)."""

    calls_min: int
    calls_max: int
    judge_low: Decimal
    judge_high: Decimal
    spent: Decimal
    """Already spent on this analysis (reading the JD and the resume)."""
    basis: str
    """"history" (recent real costs) or "token estimate" (no history yet)."""

    @property
    def total_low(self) -> Decimal:
        return self.spent + self.judge_low

    @property
    def total_high(self) -> Decimal:
        return self.spent + self.judge_high


def _quantile(values: Sequence[Decimal], q: float) -> Decimal:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))
    return ordered[index]


def estimate_judging(
    requirements: Sequence[Requirement],
    bullets: Sequence[Bullet],
    ledger: Ledger,
    *,
    spent: Decimal = Decimal(0),
) -> Estimate:
    """Required requirements take 2-3 calls, preferred ones 1."""
    required = sum(1 for r in requirements if r.required)
    calls_min = 2 * required + (len(requirements) - required)
    calls_max = calls_min + required  # every required one might need a tiebreak
    history = ledger.task_costs(JUDGE_TASK)
    if calls_min == 0:
        return Estimate(0, 0, Decimal(0), Decimal(0), spent, "no requirements")
    if len(history) >= _MIN_HISTORY:
        low = _quantile(history, 0.25) * calls_min
        high = _quantile(history, 0.9) * calls_max
        return Estimate(calls_min, calls_max, low, high, spent, "history")
    resume_tokens = Decimal(sum(len(b.text) + 6 for b in bullets) // _CHARS_PER_TOKEN)
    overhead = Decimal(_PROMPT_OVERHEAD_TOKENS) * _INPUT_RATE
    per_million = Decimal(1_000_000)
    cheapest = (
        resume_tokens * _CACHE_READ_RATE + overhead + _OUTPUT_TOKENS_LOW * _OUTPUT_RATE
    ) / per_million
    first = (
        resume_tokens * _CACHE_WRITE_RATE + overhead + _OUTPUT_TOKENS_HIGH * _OUTPUT_RATE
    ) / per_million
    dearest = (
        resume_tokens * _CACHE_READ_RATE + overhead + _OUTPUT_TOKENS_HIGH * _OUTPUT_RATE
    ) / per_million
    low = cheapest * calls_min
    high = first + dearest * (calls_max - 1)
    return Estimate(calls_min, calls_max, low, high, spent, "token estimate")
