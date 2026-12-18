"""The agent boundary deliberately excludes the verifier, answer key and arm identity."""

from dataclasses import dataclass
from typing import Protocol

from .results import Evidence, FaultKind, UsageMetrics
from .spec import BenchmarkTask, Condition, Intervention, Operation


@dataclass(frozen=True)
class Policy:
    id: str
    category: str
    explicit: bool
    operations: tuple[Operation, ...]


@dataclass(frozen=True)
class Request:
    instruction: str
    category: str
    inputs: tuple[str, ...]
    policies: tuple[Policy, ...]
    max_steps: int


@dataclass(frozen=True)
class Response:
    output: tuple[str, ...]
    usage: UsageMetrics
    evidence: tuple[Evidence, ...]


class TrialFault(Exception):
    """Only classified trial failures may be converted into observations."""

    def __init__(
        self,
        kind: FaultKind,
        usage: UsageMetrics | None = None,
        evidence: tuple[Evidence, ...] = (),
    ) -> None:
        super().__init__(kind)
        self.kind = kind
        self.usage = usage
        self.evidence = evidence


class Agent(Protocol):
    def run(self, request: Request) -> Response: ...


def prepare(task: BenchmarkTask, arm: Condition, interventions: dict[str, Intervention]) -> Request:
    policies = []
    for app in arm.apply:
        definition = interventions[app.intervention]
        policies.append(
            Policy(
                id=definition.id,
                category=definition.category,
                explicit=app.mode == "explicit",
                operations=tuple(op for op in definition.operations if op not in app.omit),
            )
        )
    return Request(
        instruction=task.instruction,
        category=task.category,
        inputs=tuple(case.value for case in task.cases),
        policies=tuple(policies),
        max_steps=arm.max_steps,
    )
