"""Immutable v1 specifications for the bounded synthetic task format."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Label = Annotated[str, StringConstraints(min_length=1, max_length=512, pattern=r"\S")]
Value = Annotated[str, StringConstraints(max_length=256)]
Operation = Literal["lowercase", "collapse_spaces", "uppercase"]
StepLimit = Annotated[int, Field(ge=1, le=10_000)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)


class Versioned(Record):
    schema_version: Literal["1"] = "1"


def unique(items: tuple[str, ...], label: str) -> None:
    if len(items) != len(set(items)):
        raise ValueError(f"duplicate {label}")


class Case(Record):
    value: Value
    expected: Value
    kind: Literal["acceptance", "regression"] = "acceptance"


class BenchmarkTask(Versioned):
    id: Identifier
    version: Label
    category: Identifier
    instruction: Label
    cases: tuple[Case, ...] = Field(min_length=1, max_length=32)
    offline_repeat: int | None = Field(default=None, ge=1)
    tier: int = Field(default=1, ge=1, le=1)
    difficulty: Literal["synthetic"] = "synthetic"
    verifier: Literal["exact-text-v1"] = "exact-text-v1"

    @model_validator(mode="after")
    def validate_cases(self) -> Self:
        if not any(case.kind == "acceptance" for case in self.cases):
            raise ValueError(f"{self.id} needs an acceptance case")
        expected: dict[str, str] = {}
        for case in self.cases:
            if expected.setdefault(case.value, case.expected) != case.expected:
                raise ValueError(f"{self.id} has conflicting expectations for an input")
        return self


class BenchmarkSuite(Versioned):
    id: Identifier
    version: Label
    provenance: Label
    license: Label
    tasks: tuple[BenchmarkTask, ...] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_tasks(self) -> Self:
        unique(tuple(t.id for t in self.tasks), "task id")
        return self


class AgentConfig(Versioned):
    runtime: Literal["synthetic-text"] = "synthetic-text"
    version: Literal["1"] = "1"
    environment: Literal["in-memory"] = "in-memory"


class Intervention(Versioned):
    id: Identifier
    version: Label
    category: Identifier
    operations: tuple[Operation, ...] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def validate_operations(self) -> Self:
        unique(self.operations, "operation")
        return self


class Application(Record):
    intervention: Identifier
    mode: Literal["discoverable", "explicit"]
    omit: tuple[Operation, ...] = ()


class Condition(Versioned):
    id: Identifier
    max_steps: StepLimit
    apply: tuple[Application, ...] = Field(default=(), max_length=8)

    @model_validator(mode="after")
    def validate_applications(self) -> Self:
        unique(tuple(a.intervention for a in self.apply), "intervention within condition")
        return self


class Experiment(Versioned):
    id: Identifier
    seed: int = Field(ge=0, le=2**63 - 1)
    repeats: int = Field(ge=1, le=100)
    budget_design: Literal["equal", "unequal"] = "equal"
    agent: AgentConfig
    suite: BenchmarkSuite
    interventions: tuple[Intervention, ...] = Field(min_length=1, max_length=32)
    baseline: Condition
    conditions: tuple[Condition, ...] = Field(min_length=1, max_length=8)

    @property
    def arms(self) -> tuple[Condition, ...]:
        return (self.baseline, *self.conditions)

    @property
    def trial_count(self) -> int:
        return len(self.suite.tasks) * self.repeats * len(self.arms)

    def design_warnings(self, arm: Condition) -> tuple[str, ...]:
        warnings = []
        if arm.max_steps != self.baseline.max_steps:
            warnings.append(
                f"{arm.id} has a different step limit. The contrast includes both policy and budget changes."
            )
        if len(arm.apply) > 1:
            warnings.append(f"{arm.id} combines policies. The contrast cannot isolate each effect.")
        categories = {t.category for t in self.suite.tasks}
        definitions = {i.id: i for i in self.interventions}
        for app in arm.apply:
            policy = definitions[app.intervention]
            if app.mode == "discoverable" and policy.category not in categories:
                warnings.append(
                    f"{arm.id} cannot discover {policy.id}. No task has category {policy.category}."
                )
        return tuple(warnings)

    @model_validator(mode="after")
    def validate_design(self) -> Self:
        if self.trial_count > 10_000:
            raise ValueError("synthetic experiments are limited to 10000 trials")
        if self.baseline.apply:
            raise ValueError("baseline must have no interventions")
        unique(tuple(arm.id for arm in self.arms), "condition id")
        unique(tuple(i.id for i in self.interventions), "intervention id")
        definitions = {i.id: i for i in self.interventions}
        for arm in self.conditions:
            if not arm.apply:
                raise ValueError(f"{arm.id} needs an intervention")
            for app in arm.apply:
                if app.intervention not in definitions:
                    raise ValueError(f"{arm.id} references an unknown intervention")
                unique(app.omit, "omitted operation")
                if not set(app.omit) < set(definitions[app.intervention].operations):
                    raise ValueError(f"{arm.id} must omit a proper subset of operations")
        unequal = any(c.max_steps != self.baseline.max_steps for c in self.conditions)
        if unequal != (self.budget_design == "unequal"):
            raise ValueError("budget_design must match the actual step limits")
        for task in self.suite.tasks:
            if task.offline_repeat is not None and task.offline_repeat > self.repeats:
                raise ValueError(f"{task.id} has offline_repeat outside the trial schedule")
        return self
