"""The v1 executor only dispatches pure, repeatable synthetic attempts."""

from pathlib import Path

from .execution import execute
from .manifest import ExperimentManifest, runtime
from .results import ExecutionResult
from .schedule import Trial
from .spec import Experiment
from .storage import Journal, Run, connect, create
from .synthetic import TextAgent


def start(path: Path, experiment: Experiment) -> Run:
    create(path, ExperimentManifest.create(experiment))
    return resume(path)


def resume(path: Path) -> Run:
    with connect(path, writable=True) as db:
        journal = Journal(db)
        run = journal.run
        if run.complete:
            return run
        if run.manifest.runtime != runtime():
            raise ValueError("runtime or engine source changed, restore it or start a new run")

        def attempt(trial: Trial) -> ExecutionResult:
            return execute(run.manifest.experiment, trial, TextAgent())

        results = list(run.results)
        for trial in journal.trials[len(results) :]:
            results.append(journal.record(trial, attempt))
        return Run(run.manifest, tuple(results))
