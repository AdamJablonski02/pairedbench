"""Match by task and repeat, then give every represented task equal weight."""

from collections.abc import Sequence
from math import sqrt
from statistics import fmean, stdev
from typing import Literal
from uuid import UUID

from .metrics import ArmSummary, summarize
from .results import ExecutionResult
from .spec import Condition, Experiment, Identifier, Record, Versioned
from .storage import Run


class Effect(Record):
    baseline_rate: float | None
    intervention_rate: float | None
    difference_pp: float | None


class TaskResult(Record):
    task: Identifier
    category: Identifier
    pairs: int
    wins: int
    losses: int
    ties: int
    effect: Effect


class CategoryResult(Record):
    category: Identifier
    tasks: int
    matched_tasks: int
    effect: Effect


class ComparisonResult(Versioned):
    baseline: Identifier
    intervention: Identifier
    budget_design: Literal["equal", "unequal"]
    matched_tasks: int
    matched_pairs: int
    invalid_pairs: int
    pending_pairs: int
    wins: int
    losses: int
    ties: int
    effect: Effect
    task_standard_error_pp: float | None
    missing_outcome_bounds_pp: tuple[float, float]
    tasks: tuple[TaskResult, ...]
    categories: tuple[CategoryResult, ...]
    warnings: tuple[str, ...]


class Report(Versioned):
    method: Literal["paired-task-mean-v1"] = "paired-task-mean-v1"
    run_id: UUID
    experiment: Identifier
    experiment_sha256: str
    synthetic: Literal[True] = True
    complete: bool
    tasks: int
    repeats: int
    planned_trials: int
    recorded_trials: int
    valid: int
    invalid: int
    conditions: tuple[ArmSummary, ...]
    comparisons: tuple[ComparisonResult, ...]


def mean_or_none(values: Sequence[float | None]) -> float | None:
    observed = [value for value in values if value is not None]
    return fmean(observed) if observed else None


def aggregate(rows: Sequence[TaskResult]) -> Effect:
    return Effect(
        baseline_rate=mean_or_none([row.effect.baseline_rate for row in rows]),
        intervention_rate=mean_or_none([row.effect.intervention_rate for row in rows]),
        difference_pp=mean_or_none([row.effect.difference_pp for row in rows]),
    )


def categories(rows: Sequence[TaskResult]) -> tuple[CategoryResult, ...]:
    groups: dict[str, list[TaskResult]] = {}
    for row in rows:
        groups.setdefault(row.category, []).append(row)
    return tuple(
        CategoryResult(
            category=key,
            tasks=len(group),
            matched_tasks=sum(row.pairs > 0 for row in group),
            effect=aggregate(group),
        )
        for key, group in groups.items()
    )


def sensitivity(result: ExecutionResult | None) -> tuple[int, int]:
    if result is None or result.success is None:
        return 0, 1
    return int(result.success), int(result.success)


def compare(
    exp: Experiment,
    arm: Condition,
    observations: dict[tuple[str, int, str], ExecutionResult],
) -> ComparisonResult:
    rows = []
    pending = invalid = lower = upper = 0
    for task in exp.suite.tasks:
        wins = losses = ties = baseline_success = intervention_success = 0
        for repeat in range(1, exp.repeats + 1):
            base = observations.get((task.id, repeat, exp.baseline.id))
            other = observations.get((task.id, repeat, arm.id))
            # Worst and best possible effects on the entire planned suite.
            b_min, b_max = sensitivity(base)
            i_min, i_max = sensitivity(other)
            lower += i_min - b_max
            upper += i_max - b_min
            if base is None or other is None:
                pending += 1
            elif base.success is None or other.success is None:
                invalid += 1
            else:
                baseline_success += base.success
                intervention_success += other.success
                wins += other.success and not base.success
                losses += base.success and not other.success
                ties += base.success == other.success
        pairs = wins + losses + ties
        rows.append(
            TaskResult(
                task=task.id,
                category=task.category,
                pairs=pairs,
                wins=wins,
                losses=losses,
                ties=ties,
                effect=Effect(
                    baseline_rate=baseline_success / pairs if pairs else None,
                    intervention_rate=intervention_success / pairs if pairs else None,
                    difference_pp=100 * (wins - losses) / pairs if pairs else None,
                ),
            )
        )

    differences = [r.effect.difference_pp for r in rows if r.effect.difference_pp is not None]
    n = len(differences)
    planned = len(rows) * exp.repeats
    equal = exp.baseline.max_steps == arm.max_steps
    warnings = [
        "Deterministic synthetic fixtures provide insufficient evidence for agent performance, "
        "significance or equivalence. Repeats are not independent tasks."
    ]
    warnings.extend(exp.design_warnings(arm))
    if pending:
        warnings.append("Partial run. Unrecorded pairs are excluded from success rates.")
    if invalid:
        warnings.append("Invalid pairs excluded. Missingness may bias the matched comparison.")
    if n < len(rows):
        warnings.append(f"{len(rows) - n} tasks have no valid pairs.")
    if n == 0:
        warnings.append("No matched outcomes. Success rates and differences are unavailable.")
    if n < 2:
        warnings.append("At least two matched tasks are needed for a task standard error.")

    return ComparisonResult(
        baseline=exp.baseline.id,
        intervention=arm.id,
        budget_design="equal" if equal else "unequal",
        matched_tasks=n,
        matched_pairs=planned - invalid - pending,
        invalid_pairs=invalid,
        pending_pairs=pending,
        wins=sum(r.wins for r in rows),
        losses=sum(r.losses for r in rows),
        ties=sum(r.ties for r in rows),
        effect=aggregate(rows),
        task_standard_error_pp=stdev(differences) / sqrt(n) if n >= 2 else None,
        missing_outcome_bounds_pp=(100 * lower / planned, 100 * upper / planned),
        tasks=tuple(rows),
        categories=categories(rows),
        warnings=tuple(warnings),
    )


def report(run: Run, condition: str | None = None) -> Report:
    exp = run.manifest.experiment
    arms = [c for c in exp.conditions if condition is None or c.id == condition]
    if not arms:
        raise ValueError("unknown intervention condition, use inspect to list the conditions")
    observations = {(r.trial.task, r.trial.repeat, r.trial.condition): r for r in run.results}
    if len(observations) != len(run.results):
        raise ValueError("duplicate observation for a task, repeat and condition")
    valid = sum(r.valid for r in run.results)
    return Report(
        run_id=run.manifest.run_id,
        experiment=exp.id,
        experiment_sha256=run.manifest.experiment_sha256,
        complete=run.complete,
        tasks=len(exp.suite.tasks),
        repeats=exp.repeats,
        planned_trials=exp.trial_count,
        recorded_trials=len(run.results),
        valid=valid,
        invalid=len(run.results) - valid,
        conditions=tuple(summarize(arm, run.results) for arm in exp.arms),
        comparisons=tuple(compare(exp, arm, observations) for arm in arms),
    )
