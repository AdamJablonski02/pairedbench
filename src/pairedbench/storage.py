"""A serial, append-only trial journal for trusted local SQLite files."""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

from .manifest import ExperimentManifest, digest
from .results import ExecutionResult
from .schedule import Trial


@dataclass(frozen=True)
class Run:
    manifest: ExperimentManifest
    results: tuple[ExecutionResult, ...]

    @property
    def complete(self) -> bool:
        return len(self.results) == self.manifest.experiment.trial_count


@contextmanager
def connect(path: Path, *, writable: bool) -> Iterator[sqlite3.Connection]:
    if not path.is_file():
        raise ValueError("expected an existing PairedBench SQLite file")
    mode = "rw" if writable else "ro"
    uri = f"{path.resolve().as_uri()}?mode={mode}"
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as db:
        db.execute("PRAGMA trusted_schema = OFF")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 * 1024 * 1024)
        yield db


def create(path: Path, manifest: ExperimentManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb"):
        pass  # Exclusive creation. An existing run is never truncated.
    with connect(path, writable=True) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("PRAGMA user_version = 1")
        db.execute(
            "CREATE TABLE run (id INTEGER PRIMARY KEY CHECK (id=1), "
            "manifest TEXT NOT NULL, completed INTEGER NOT NULL, head TEXT NOT NULL)"
        )
        db.execute("CREATE TABLE trials (position INTEGER PRIMARY KEY, result TEXT NOT NULL)")
        payload = manifest.model_dump_json()
        db.execute("INSERT INTO run VALUES (1, ?, 0, ?)", (payload, digest(payload)))


def read_snapshot(db: sqlite3.Connection) -> tuple[Run, tuple[Trial, ...], str]:
    """Read a consistent prefix and verify both its identity and hash chain."""
    with db:
        db.execute("BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("unsupported database version, expected PairedBench v1")
        row = db.execute("SELECT manifest, completed, head FROM run WHERE id=1").fetchone()
        if not row:
            raise ValueError("missing run manifest")
        payload, completed, head = row
        if not isinstance(payload, str) or not isinstance(completed, int):
            raise ValueError("malformed run header")
        manifest = ExperimentManifest.model_validate_json(payload)
        trials = manifest.checked_schedule()
        chain = digest(payload)
        results: list[ExecutionResult] = []
        for position, raw in db.execute("SELECT position, result FROM trials ORDER BY position"):
            index = len(results)
            if position != index + 1 or index >= len(trials) or not isinstance(raw, str):
                raise ValueError("invalid trial sequence")
            result = ExecutionResult.model_validate_json(raw)
            if result.trial != trials[index]:
                raise ValueError(f"trial {position} disagrees with the planned schedule")
            chain = digest(chain + raw)
            results.append(result)
        if len(results) != completed or head != chain:
            raise ValueError("run integrity check failed, the journal was changed or truncated")
        return Run(manifest, tuple(results)), trials, chain


def load(path: Path) -> Run:
    with connect(path, writable=False) as db:
        run, _, _ = read_snapshot(db)
        return run


class Journal:
    """Acquire the write lock before each pure synthetic attempt."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.run, self.trials, self.head = read_snapshot(db)

    def record(self, trial: Trial, attempt: Callable[[Trial], ExecutionResult]) -> ExecutionResult:
        position = trial.position
        if position > len(self.trials) or trial != self.trials[position - 1]:
            raise ValueError("trial does not match the planned schedule")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.db.execute("SELECT completed, head FROM run WHERE id=1").fetchone()
            if state != (position - 1, self.head):
                raise ValueError("run advanced in another process, inspect before resuming")
            result = attempt(trial)
            if result.trial != trial:
                raise ValueError("attempt returned a different trial")
            payload = result.model_dump_json()
            head = digest(self.head + payload)
            self.db.execute("INSERT INTO trials VALUES (?, ?)", (position, payload))
            self.db.execute("UPDATE run SET completed=?, head=? WHERE id=1", (position, head))
        self.head = head
        return result
