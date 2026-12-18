"""One fresh task input, one agent attempt and an independent objective verifier."""

from datetime import UTC, datetime
from time import perf_counter_ns

from .adapter import Agent, TrialFault, prepare
from .results import Evidence, ExecutionResult, Status, UsageMetrics, VerificationResult
from .schedule import Trial
from .spec import BenchmarkTask, Experiment


def verify(task: BenchmarkTask, output: tuple[str, ...]) -> VerificationResult:
    return VerificationResult(
        correct_length=len(output) == len(task.cases),
        checks=tuple(
            i < len(output) and output[i] == case.expected for i, case in enumerate(task.cases)
        ),
    )


def execute(experiment: Experiment, trial: Trial, agent: Agent) -> ExecutionResult:
    task = next(t for t in experiment.suite.tasks if t.id == trial.task)
    arm = next(c for c in experiment.arms if c.id == trial.condition)
    started_at = datetime.now(UTC)
    start = perf_counter_ns()
    usage = UsageMetrics()
    evidence: tuple[Evidence, ...] = ()
    status: Status
    output = None
    verification = None
    try:
        if task.offline_repeat == trial.repeat:
            raise TrialFault("infrastructure_error")
        request = prepare(task, arm, {i.id: i for i in experiment.interventions})
        response = agent.run(request)
        usage, evidence, output = response.usage, response.evidence, response.output
        verification = verify(task, output)
        status = "passed" if verification.passed else "failed"
    except TrialFault as error:
        status = error.kind
        if error.usage is not None:
            usage = error.usage
        if error.evidence:
            evidence = error.evidence

    return ExecutionResult(
        trial=trial,
        started_at=started_at,
        duration_ns=perf_counter_ns() - start,
        status=status,
        usage=usage,
        evidence=evidence,
        output=output,
        verification=verification,
    )
