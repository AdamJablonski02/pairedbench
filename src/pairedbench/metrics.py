"""Coverage and resource totals for all recorded attempts, including invalid ones."""

from collections import Counter
from collections.abc import Iterable
from decimal import Decimal

from pydantic import NonNegativeInt

from .results import ExecutionResult
from .spec import Application, Condition, Identifier, Record


class Total(Record):
    observed: NonNegativeInt
    total: NonNegativeInt | None


class Cost(Record):
    observed: NonNegativeInt
    usd: Decimal | None


class ArmSummary(Record):
    condition: Identifier
    applications: tuple[Application, ...]
    max_steps: int
    trials: int
    valid: int
    invalid: int
    successes: int
    failures: dict[str, int]
    duration_ns: Total
    steps: Total
    input_tokens: Total
    cached_input_tokens: Total
    output_tokens: Total
    reasoning_tokens: Total
    estimated_cost: Cost
    charged_cost: Cost


def total(values: Iterable[int | None]) -> Total:
    observed = [v for v in values if v is not None]
    return Total(observed=len(observed), total=sum(observed) if observed else None)


def summarize(arm: Condition, results: tuple[ExecutionResult, ...]) -> ArmSummary:
    rows = [r for r in results if r.trial.condition == arm.id]
    valid = sum(r.valid for r in rows)

    def cost(basis: str) -> Cost:
        amounts = [
            r.usage.cost_usd
            for r in rows
            if r.usage.cost_basis == basis and r.usage.cost_usd is not None
        ]
        return Cost(observed=len(amounts), usd=sum(amounts, Decimal(0)) if amounts else None)

    return ArmSummary(
        condition=arm.id,
        applications=arm.apply,
        max_steps=arm.max_steps,
        trials=len(rows),
        valid=valid,
        invalid=len(rows) - valid,
        successes=sum(r.status == "passed" for r in rows),
        failures=dict(sorted(Counter(r.status for r in rows if r.status != "passed").items())),
        duration_ns=total(r.duration_ns for r in rows),
        steps=total(r.usage.steps for r in rows),
        input_tokens=total(r.usage.input_tokens for r in rows),
        cached_input_tokens=total(r.usage.cached_input_tokens for r in rows),
        output_tokens=total(r.usage.output_tokens for r in rows),
        reasoning_tokens=total(r.usage.reasoning_tokens for r in rows),
        estimated_cost=cost("estimated"),
        charged_cost=cost("charged"),
    )
