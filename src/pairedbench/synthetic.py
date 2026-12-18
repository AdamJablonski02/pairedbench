"""Pure, bounded string operations used only to test the evaluation pipeline."""

from typing import assert_never

from .adapter import Request, Response, TrialFault
from .results import Evidence, UsageMetrics
from .spec import Operation


def transform(value: str, operation: Operation) -> str:
    match operation:
        case "lowercase":
            return value.lower()
        case "uppercase":
            return value.upper()
        case "collapse_spaces":
            return " ".join(value.split())
        case _:
            assert_never(operation)


class TextAgent:
    """Always strip surrounding whitespace, then apply selected operations in order."""

    def run(self, request: Request) -> Response:
        evidence = []
        operations: list[Operation] = []
        for policy in request.policies:
            matches = request.category == policy.category
            selected = policy.explicit or matches
            if selected:
                operations.extend(policy.operations)
            evidence.append(
                Evidence(
                    intervention=policy.id,
                    installed=True,
                    discovered=None if policy.explicit else matches,
                    loaded=selected,
                )
            )

        steps = 0

        def spend() -> None:
            nonlocal steps
            if steps == request.max_steps:
                raise TrialFault("budget_exhausted", UsageMetrics(steps=steps), tuple(evidence))
            steps += 1

        outputs = []
        for value in request.inputs:
            spend()
            result = value.strip()
            for operation in operations:
                spend()
                result = transform(result, operation)
            outputs.append(result)

        return Response(
            output=tuple(outputs),
            usage=UsageMetrics(steps=steps),
            evidence=tuple(
                event.model_copy(update={"followed": event.loaded}) for event in evidence
            ),
        )
