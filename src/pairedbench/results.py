"""Observed outcomes. Only specified agent-side failures count against success."""

from datetime import timedelta
from decimal import Decimal
from typing import Literal, Self

from pydantic import AwareDatetime, Field, NonNegativeInt, model_validator

from .schedule import Trial
from .spec import Identifier, Record, Versioned

FaultKind = Literal[
    "agent_error",
    "budget_exhausted",
    "provider_error",
    "infrastructure_error",
    "invalid_task",
    "verifier_error",
]
Status = Literal["passed", "failed", FaultKind]
INVALID = frozenset({"infrastructure_error", "invalid_task", "provider_error", "verifier_error"})


class UsageMetrics(Versioned):
    steps: NonNegativeInt | None = None
    input_tokens: NonNegativeInt | None = None
    cached_input_tokens: NonNegativeInt | None = None
    output_tokens: NonNegativeInt | None = None
    reasoning_tokens: NonNegativeInt | None = None
    cost_usd: Decimal | None = Field(default=None, ge=0, max_digits=24, decimal_places=12)
    cost_basis: Literal["estimated", "charged"] | None = None

    @model_validator(mode="after")
    def check_cost(self) -> Self:
        if (self.cost_usd is None) != (self.cost_basis is None):
            raise ValueError("cost_usd and cost_basis must be supplied together")
        return self


class Evidence(Record):
    intervention: Identifier
    installed: bool
    discovered: bool | None = None
    loaded: bool | None = None
    followed: bool | None = None


class VerificationResult(Versioned):
    checks: tuple[bool, ...] = Field(min_length=1)
    correct_length: bool

    @property
    def passed(self) -> bool:
        return self.correct_length and all(self.checks)


class ExecutionResult(Versioned):
    trial: Trial
    started_at: AwareDatetime
    duration_ns: NonNegativeInt
    status: Status
    usage: UsageMetrics
    evidence: tuple[Evidence, ...] = ()
    output: tuple[str, ...] | None = None
    verification: VerificationResult | None = None

    @model_validator(mode="after")
    def check_outcome(self) -> Self:
        if self.started_at.utcoffset() != timedelta(0):
            raise ValueError("trial timestamps must use UTC")
        if self.status in ("passed", "failed"):
            if self.verification is None or self.output is None:
                raise ValueError("verified outcomes require an output and verification")
            if self.verification.passed != (self.status == "passed"):
                raise ValueError("verification disagrees with status")
        elif self.verification is not None:
            raise ValueError("an interrupted evaluation cannot have a verdict")
        return self

    @property
    def valid(self) -> bool:
        return self.status not in INVALID

    @property
    def success(self) -> bool | None:
        return self.status == "passed" if self.valid else None
