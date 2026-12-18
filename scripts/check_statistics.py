"""Cross-check reports against hand-solved fixtures, exact fractions and SciPy."""

from dataclasses import replace
from fractions import Fraction
from itertools import product
from math import isclose
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from scipy.stats import sem

from pairedbench.analysis import ComparisonResult, Effect, report
from pairedbench.config import load_experiment
from pairedbench.engine import start
from pairedbench.results import ExecutionResult, UsageMetrics
from pairedbench.storage import Run

# Each pair gives one task's matched baseline and intervention success fractions.
Rates = tuple[int | Fraction, int | Fraction]


def check(name: str, actual: float | None, expected: float | Fraction) -> None:
    if actual is None or not isclose(actual, float(expected), rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(f"{name} was {actual}, expected {expected}")


def check_effect(name: str, observed: Effect, rates: list[Rates]) -> None:
    baseline = mean(Fraction(b) for b, _ in rates)
    intervention = mean(Fraction(i) for _, i in rates)
    check(f"{name} baseline", observed.baseline_rate, baseline)
    check(f"{name} intervention", observed.intervention_rate, intervention)
    check(f"{name} signed pp", observed.difference_pp, 100 * (intervention - baseline))


def check_comparison(
    observed: ComparisonResult,
    groups: dict[str, list[Rates]],
    baseline_totals: range,
    intervention_totals: range,
) -> None:
    name = observed.intervention
    rates = [pair for group in groups.values() for pair in group]
    check_effect(name, observed.effect, rates)
    deltas = [float(100 * (i - b)) for b, i in rates]
    check(f"{name} task SE", observed.task_standard_error_pp, float(sem(deltas)))

    if {g.category for g in observed.categories} != groups.keys():
        raise ValueError(f"{name} category set changed")
    for group in observed.categories:
        expected = groups[group.category]
        if group.tasks != 3 or group.matched_tasks != len(expected):
            raise ValueError(f"{name} {group.category} task coverage changed")
        check_effect(f"{name} {group.category}", group.effect, expected)

    # Enumerate all possible full-arm success totals over six tasks x four repeats.
    # This uses marginal totals, independent of the estimator's pairwise bounds.
    effects = [
        Fraction(100 * (i - b), 24) for b, i in product(baseline_totals, intervention_totals)
    ]
    lower, upper = observed.missing_outcome_bounds_pp
    check(f"{name} lower bound", lower, min(effects))
    check(f"{name} upper bound", upper, max(effects))
    print(f"{name} agrees on rates, signed effects, categories, SciPy SE and sensitivity bounds")


def sparse_case(run: Run) -> Run:
    """Make an in-memory contrast with unequal coverage and one mixed-outcome task."""
    rows = []
    for result in run.results:
        t = result.trial
        if t.task == "already-clean":
            continue
        if t.condition == "vanilla" and (
            (t.task == "route-key" and t.repeat > 1) or (t.task == "column-label" and t.repeat == 4)
        ):
            continue
        if t.condition == "combined" and t.task == "opaque-id" and t.repeat == 1:
            continue
        if t.condition == "combined" and t.task == "column-label" and t.repeat == 3:
            result = ExecutionResult(
                trial=t,
                started_at=result.started_at,
                duration_ns=result.duration_ns,
                status="agent_error",
                usage=UsageMetrics(),
            )
        rows.append(result)
    return replace(run, results=tuple(rows))


def main() -> None:
    with TemporaryDirectory() as folder:
        run = start(Path(folder) / "reference.sqlite3", load_experiment())

    # In suite order, solve each task by hand. The worker outage leaves one
    # unknown outcome per arm and 11, 11, 8 and 15 known successes respectively.
    identifiers: list[Rates] = [(0, 1), (1, 0), (1, 1)]
    labels: dict[str, list[Rates]] = {
        "natural": [(0, 0), (0, 0), (1, 1)],
        "forced": [(0, 0), (0, 0), (1, 0)],
        "combined": [(0, 1), (0, 0), (1, 1)],
    }
    successes = {"natural": 11, "forced": 8, "combined": 15}
    comparisons = report(run).comparisons
    if {c.intervention for c in comparisons} != labels.keys():
        raise ValueError("fixture conditions changed")
    for comparison in comparisons:
        arm = comparison.intervention
        check_comparison(
            comparison,
            {"identifier": identifiers, "label": labels[arm]},
            range(11, 13),
            range(successes[arm], successes[arm] + 2),
        )

    # Route and opaque have 1 and 3 pairs. Column has two wins in three pairs
    # plus an unmatched intervention success. Already-clean has no observations.
    # Vanilla has 7 known successes and 9 unknowns, combined has 10 and 6.
    print("Asymmetric missing observations and an entirely missing task")
    sparse = report(sparse_case(run), "combined").comparisons[0]
    if (sparse.matched_tasks, sparse.matched_pairs, sparse.invalid_pairs, sparse.pending_pairs) != (
        5,
        14,
        1,
        9,
    ):
        raise ValueError("unexpected coverage in the sparse comparison")
    missing = [task for task in sparse.tasks if task.pairs == 0]
    if (
        len(missing) != 1
        or missing[0].task != "already-clean"
        or any(value is not None for value in missing[0].effect.model_dump().values())
    ):
        raise ValueError("the entirely missing task must remain visible with unknown effects")
    check_comparison(
        sparse,
        {"identifier": [(0, 1), (1, 0)], "label": [(0, Fraction(2, 3)), (0, 0), (1, 1)]},
        range(7, 17),
        range(10, 17),
    )


if __name__ == "__main__":
    main()
