"""Content identity and the recorded execution environment."""

import json
import platform
import sqlite3
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
from os import cpu_count
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from pydantic import AwareDatetime

from .schedule import Trial, schedule
from .spec import Experiment, Record, Versioned


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def fingerprint(record: Record) -> str:
    return digest(canonical(record.model_dump(mode="json")))


class Runtime(Record):
    python: str
    system: str
    release: str
    machine: str
    logical_cpus: int | None
    sqlite: str
    packages: tuple[tuple[str, str], ...]
    source_sha256: str


def source_digest(package: Path) -> str:
    """Hash normalized source text by package-relative path, retaining flat v1 keys."""
    sources = {
        path.relative_to(package).as_posix(): path.read_text(encoding="utf-8")
        for path in package.rglob("*.py")
        if path.is_file()
    }
    return digest(canonical(sources))


def runtime() -> Runtime:
    dependencies = (
        "pairedbench",
        "pydantic",
        "pydantic-core",
        "annotated-types",
        "typing-extensions",
        "typing-inspection",
    )
    return Runtime(
        python=f"{platform.python_implementation()} {platform.python_version()}",
        system=platform.system(),
        release=platform.release(),
        machine=platform.machine(),
        logical_cpus=cpu_count(),
        sqlite=sqlite3.sqlite_version,
        packages=tuple((name, version(name)) for name in dependencies),
        source_sha256=source_digest(Path(__file__).parent),
    )


def schedule_digest(trials: tuple[Trial, ...]) -> str:
    return digest(canonical([t.model_dump(mode="json") for t in trials]))


class ExperimentManifest(Versioned):
    run_id: UUID
    created_at: AwareDatetime
    synthetic: Literal[True] = True
    runtime: Runtime
    experiment: Experiment
    experiment_sha256: str
    intervention_sha256: tuple[tuple[str, str], ...]
    ordering: Literal["sha256-rotation-v1"] = "sha256-rotation-v1"
    schedule_sha256: str

    @classmethod
    def create(cls, experiment: Experiment) -> "ExperimentManifest":
        return cls(
            run_id=uuid4(),
            created_at=datetime.now(UTC),
            runtime=runtime(),
            experiment=experiment,
            experiment_sha256=fingerprint(experiment),
            intervention_sha256=tuple((i.id, fingerprint(i)) for i in experiment.interventions),
            schedule_sha256=schedule_digest(schedule(experiment)),
        )

    def checked_schedule(self) -> tuple[Trial, ...]:
        exp = self.experiment
        if fingerprint(exp) != self.experiment_sha256 or self.intervention_sha256 != tuple(
            (i.id, fingerprint(i)) for i in exp.interventions
        ):
            raise ValueError("experiment or intervention fingerprint mismatch")
        trials = schedule(exp)
        if self.schedule_sha256 != schedule_digest(trials):
            raise ValueError("schedule fingerprint mismatch")
        return trials
