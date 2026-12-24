"""Errors the gateway reports to its callers."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from ats_core.billing.budget import BudgetDecision
from ats_core.privacy.pii import PiiKind

__all__ = [
    "BudgetExceededError",
    "GatewayError",
    "PiiLeakError",
    "RefusedError",
    "TruncatedError",
    "UpstreamError",
]


class GatewayError(Exception):
    """Base class for errors the gateway reports to its callers."""


class PiiLeakError(GatewayError):
    def __init__(self, kinds: Sequence[PiiKind]) -> None:
        super().__init__("personal data still present: " + ", ".join(k.value for k in kinds))
        self.kinds = tuple(kinds)


class BudgetExceededError(GatewayError):
    def __init__(self, decision: BudgetDecision) -> None:
        super().__init__(
            f"daily budget would be exceeded: spent {decision.spent} of {decision.limit} USD, "
            f"this call could cost up to {decision.requested} USD"
        )
        self.decision = decision


class RefusedError(GatewayError):
    def __init__(self, category: str | None, cost: Decimal) -> None:
        super().__init__(f"the model declined the request (category: {category or 'unspecified'})")
        self.category = category
        self.cost = cost


class TruncatedError(GatewayError):
    def __init__(self, cost: Decimal) -> None:
        super().__init__("the answer was cut off at max_tokens")
        self.cost = cost


class UpstreamError(GatewayError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
