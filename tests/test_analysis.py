from dataclasses import replace
from decimal import Decimal
from math import sqrt

import pytest

from pairedbench.analysis import report
from pairedbench.config import load_experiment
from pairedbench.execution import execute
from pairedbench.manifest import ExperimentManifest
from pairedbench.results import UsageMetrics
from pairedbench.schedule import schedule
from pairedbench.storage import Run
from pairedbench.synthetic import TextAgent


@pytest.fixture(scope="module")
def run() -> Run:
    exp = load_experiment()
    results = tuple(execute(exp, t, TextAgent()) for t in schedule(exp))
    return Run(ExperimentManifest.create(exp), results)


def test_reference_counts_and_uncertainty(run: Run) -> None:
    full = report(run)
    assert full.complete and full.recorded_trials == 96
    assert (full.valid, full.invalid) == (92, 4)
    vanilla = full.conditions[0]
    assert vanilla.failures == {"failed": 12, "infrastructure_error": 1}
    assert vanilla.successes == 11
    assert vanilla.duration_ns.observed == 24
    assert vanilla.steps.observed == 23
    assert vanilla.estimated_cost.observed == 0
    assert vanilla.input_tokens.total is None
    natural, forced, combined = full.comparisons
    assert (natural.matched_tasks, natural.matched_pairs, natural.invalid_pairs) == (6, 23, 1)
    assert (natural.wins, natural.losses, natural.ties) == (4, 4, 15)
    assert natural.effect.baseline_rate == natural.effect.intervention_rate == 0.5
    assert natural.effect.difference_pp == 0
    # Six task deltas (+100, -100, 0, 0, 0, 0), sum of squares 20000, df=5.
    assert natural.task_standard_error_pp == pytest.approx(sqrt(20_000 / 30))
    assert natural.missing_outcome_bounds_pp == pytest.approx((-100 / 24, 100 / 24))
    assert forced.effect.difference_pp == pytest.approx(-100 / 6)
    assert combined.effect.difference_pp == pytest.approx(100 / 6)
    assert combined.categories[1].effect.difference_pp == pytest.approx(100 / 3)
    assert any("insufficient evidence" in warning for warning in natural.warnings)


def test_four_repeats_do_not_produce_four_independent_tasks(run: Run) -> None:
    one = report(replace(run, results=run.results[:24])).comparisons[0]
    four = report(run).comparisons[0]
    assert one.matched_tasks == four.matched_tasks == 6
    assert one.effect == four.effect
    assert one.task_standard_error_pp == four.task_standard_error_pp
    assert one.pending_pairs == 18


def test_asymmetric_missing_data_retains_matching_and_task_weight(run: Run) -> None:
    # Remove three of the four winning intervention outcomes, keeping their valid controls.
    rows = tuple(
        r
        for r in run.results
        if not (
            r.trial.task == "route-key" and r.trial.condition == "natural" and r.trial.repeat > 1
        )
    )
    comparison = report(replace(run, results=rows), "natural").comparisons[0]
    assert (comparison.wins, comparison.losses) == (1, 4)
    assert (comparison.pending_pairs, comparison.invalid_pairs) == (3, 1)
    assert comparison.effect.difference_pp == 0
    assert comparison.missing_outcome_bounds_pp == pytest.approx((-400 / 24, 100 / 24))


def test_one_sided_invalid_run_is_not_scored_as_a_loss(run: Run) -> None:
    rows = tuple(
        r.model_copy(update={"verification": None, "status": "provider_error", "output": None})
        if r.trial.task == "route-key" and r.trial.condition == "natural" and r.trial.repeat == 1
        else r
        for r in run.results
    )
    comparison = report(replace(run, results=rows)).comparisons[0]
    assert comparison.matched_pairs == 22
    assert comparison.invalid_pairs == 2
    assert comparison.effect.difference_pp == 0


def test_zero_or_one_matched_task(run: Run) -> None:
    empty = report(replace(run, results=()))
    for comparison in empty.comparisons:
        assert comparison.matched_pairs == 0
        assert comparison.effect.difference_pp is None
        assert comparison.effect.intervention_rate is None
        assert comparison.missing_outcome_bounds_pp == (-100, 100)
        assert comparison.task_standard_error_pp is None
    first = report(replace(run, results=run.results[:4])).comparisons[0]
    assert first.matched_tasks == 1
    assert first.task_standard_error_pp is None


def test_telemetry_totals_preserve_coverage_and_basis(run: Run) -> None:
    observed = [
        UsageMetrics(
            input_tokens=12,
            cached_input_tokens=8,
            cost_usd=Decimal("0.003"),
            cost_basis="estimated",
        ),
        UsageMetrics(input_tokens=0, cost_usd=Decimal("0"), cost_basis="charged"),
    ]
    rows = list(run.results)
    for idx, measurement in zip((0, 4), observed, strict=True):
        # Supply measurements to two distinct recorded attempts of one arm.
        pos = next(i for i, r in enumerate(rows) if i >= idx and r.trial.condition == "vanilla")
        rows[pos] = rows[pos].model_copy(update={"usage": measurement})
    summary = report(replace(run, results=tuple(rows))).conditions[0]
    assert summary.input_tokens.observed == 2
    assert summary.input_tokens.total == 12
    assert summary.cached_input_tokens.observed == 1
    assert summary.output_tokens.total is None
    assert summary.charged_cost.usd == 0
    assert summary.estimated_cost.usd == Decimal("0.003")


def test_duplicate_matches_and_unknown_conditions_are_errors(run: Run) -> None:
    with pytest.raises(ValueError, match="duplicate observation"):
        report(replace(run, results=run.results * 2))
    with pytest.raises(ValueError, match="unknown intervention"):
        report(run, "unknown")
