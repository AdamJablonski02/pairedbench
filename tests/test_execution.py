import json
from decimal import Decimal
from typing import Literal

import pytest
from pydantic import ValidationError

from pairedbench.adapter import Request, Response, TrialFault
from pairedbench.config import load_experiment
from pairedbench.execution import execute, verify
from pairedbench.results import ExecutionResult, UsageMetrics
from pairedbench.schedule import Trial
from pairedbench.spec import Application, Experiment, Intervention
from pairedbench.synthetic import TextAgent


def attempt(
    task: str, condition: str, repeat: int = 1, exp: Experiment | None = None
) -> ExecutionResult:
    trial = Trial(position=1, task=task, condition=condition, repeat=repeat)
    return execute(exp or load_experiment(), trial, TextAgent())


def test_observed_outcomes_and_regressions() -> None:
    assert attempt("route-key", "vanilla").success is False
    assert attempt("route-key", "natural").success is True
    assert attempt("opaque-id", "vanilla").success is True
    regression = attempt("opaque-id", "natural")
    assert regression.success is False
    assert regression.verification is not None
    assert regression.verification.checks == (False, False)
    assert regression.evidence[0].followed
    for condition in ("vanilla", "natural"):
        assert attempt("already-clean", condition).success
        assert not attempt("country-code", condition).success


def test_selection_and_composition_are_observable() -> None:
    natural = attempt("column-label", "natural")
    assert natural.evidence[0].installed
    assert natural.evidence[0].discovered is False
    assert natural.evidence[0].loaded is False
    forced = attempt("column-label", "forced")
    assert forced.evidence[0].discovered is None
    assert forced.evidence[0].loaded
    assert forced.output == ("order   date",)
    combined = attempt("column-label", "combined")
    assert combined.success
    assert [event.followed for event in combined.evidence] == [False, True]


def test_ablation_changes_only_selected_operations() -> None:
    exp = load_experiment()
    policy = Intervention(
        id="mixed", version="1", category="label", operations=("lowercase", "collapse_spaces")
    )
    app = Application(intervention="mixed", mode="explicit", omit=("lowercase",))
    arm = exp.conditions[0].model_copy(update={"apply": (app,)})
    data = exp.model_dump(mode="json")
    data.update(interventions=[policy.model_dump()], conditions=[arm.model_dump()])
    changed = Experiment.model_validate_json(json.dumps(data))
    assert attempt("column-label", arm.id, exp=changed).output == ("Order date",)


def test_budget_exhaustion_counts_as_failure() -> None:
    exp = load_experiment()
    arm = exp.conditions[0].model_copy(update={"max_steps": 1})
    different = exp.model_copy(update={"conditions": (arm,), "budget_design": "unequal"})
    result = attempt("route-key", arm.id, exp=different)
    assert result.status == "budget_exhausted"
    assert result.valid and result.success is False
    assert result.usage.steps == 1
    assert result.evidence[0].followed is None
    assert result.verification is None


def test_environment_outage_is_missing() -> None:
    result = attempt("worker-outage", "forced", repeat=2)
    assert result.status == "infrastructure_error"
    assert result.success is None
    assert result.usage.steps is None
    assert result.usage.cost_usd is None
    assert not result.evidence


def test_answer_is_separate_and_verifier_rejects_wrong_length() -> None:
    exp = load_experiment()

    class Spy:
        def run(self, request: Request) -> Response:
            assert "page-a" not in repr(request)
            assert request.inputs == ("  Page-A ", "home")
            assert not hasattr(request, "condition")
            return Response(("page-a",), UsageMetrics(), ())

    t = Trial(position=1, task="route-key", condition="vanilla", repeat=1)
    result = execute(exp, t, Spy())
    assert result.status == "failed"
    assert result.verification and result.verification.checks == (True, False)
    assert not verify(exp.suite.tasks[0], ("page-a", "home", "")).passed


@pytest.mark.parametrize(
    "kind", ["provider_error", "verifier_error", "invalid_task", "agent_error"]
)
def test_classified_failures(
    kind: Literal["provider_error", "verifier_error", "invalid_task", "agent_error"],
) -> None:
    class Broken:
        def run(self, request: Request) -> Response:
            raise TrialFault(kind)

    t = Trial(position=1, task="route-key", condition="vanilla", repeat=1)
    assert execute(load_experiment(), t, Broken()).valid == (kind == "agent_error")


def test_usage_requires_cost_provenance() -> None:
    with pytest.raises(ValidationError, match="cost_basis"):
        UsageMetrics(cost_usd=Decimal("0"))
    with pytest.raises(ValidationError):
        UsageMetrics(input_tokens=-1)
    usage = UsageMetrics(cost_usd=Decimal("0"), cost_basis="charged")
    assert usage.cost_usd == 0
    assert usage.input_tokens is None
