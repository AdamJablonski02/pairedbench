import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import pytest

from pairedbench import engine, manifest
from pairedbench.adapter import Request, Response
from pairedbench.config import load_experiment
from pairedbench.execution import execute
from pairedbench.manifest import ExperimentManifest, source_digest
from pairedbench.results import ExecutionResult
from pairedbench.schedule import Trial
from pairedbench.storage import Journal, connect, create, load
from pairedbench.synthetic import TextAgent


def test_round_trip_and_exclusive_creation(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "run #1%.sqlite3"
    exp = load_experiment()
    run = engine.start(path, exp)
    assert run.complete and len(run.results) == exp.trial_count
    assert run == load(path) == engine.resume(path)
    assert run.manifest.experiment == exp
    with pytest.raises(FileExistsError):
        engine.start(path, exp)
    assert load(path) == run


def test_interrupt_leaves_a_restartable_prefix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "run.sqlite3"
    original = TextAgent.run
    calls = 0

    def interrupt(self: TextAgent, request: Request) -> Response:
        nonlocal calls
        calls += 1
        if calls == 4:
            raise KeyboardInterrupt
        return original(self, request)

    with monkeypatch.context() as patch:
        patch.setattr(TextAgent, "run", interrupt)
        with pytest.raises(KeyboardInterrupt):
            engine.start(path, load_experiment())
    partial = load(path)
    assert not partial.complete and len(partial.results) == 3
    completed = engine.resume(path)
    assert completed.manifest == partial.manifest
    assert completed.results[:3] == partial.results
    assert completed.complete
    assert load(path) == completed


def test_stale_writer_rejected_before_attempt(tmp_path: Path) -> None:
    path = tmp_path / "run.sqlite3"
    exp = load_experiment()
    create(path, ExperimentManifest.create(exp))
    with connect(path, writable=True) as one, connect(path, writable=True) as two:
        owner = Journal(one)
        stale = Journal(two)
        trial = owner.trials[0]
        result = owner.record(trial, lambda t: execute(exp, t, TextAgent()))

        def unexpected(t: Trial) -> ExecutionResult:
            pytest.fail("stale runner started a duplicate attempt")

        with pytest.raises(ValueError, match="advanced"):
            stale.record(trial, unexpected)
    assert load(path).results == (result,)


def test_source_digest_preserves_flat_v1_encoding(tmp_path: Path) -> None:
    (tmp_path / "z.py").write_bytes(b"z = 2\r\n")
    (tmp_path / "a.py").write_bytes(b"a = 1\n")
    (tmp_path / "notes.txt").write_bytes(b"ignored")
    expected = sha256(b'{"a.py":"a = 1\\n","z.py":"z = 2\\n"}').hexdigest()
    assert source_digest(tmp_path) == expected


def test_resume_detects_nested_source_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = tmp_path / "package"
    nested = package / "agents" / "text" / "run.py"
    nested.parent.mkdir(parents=True)
    nested.write_bytes(b"v = 1\n")
    (package / "run.py").write_bytes(b"v = 2\n")
    monkeypatch.setattr(manifest, "__file__", str(package / "manifest.py"))
    path = tmp_path / "run.sqlite3"
    original = ExperimentManifest.create(load_experiment())
    expected = sha256(b'{"agents/text/run.py":"v = 1\\n","run.py":"v = 2\\n"}').hexdigest()
    assert original.runtime.source_sha256 == expected
    create(path, original)

    nested.write_bytes(b"v = 3\n")
    assert load(path).manifest == original
    with pytest.raises(ValueError, match="source changed"):
        engine.resume(path)
    assert not load(path).results


@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("PRAGMA user_version = 2", "unsupported"),
        ("DELETE FROM trials WHERE position=96", "integrity"),
        ("DELETE FROM trials WHERE position=1", "sequence"),
        ("UPDATE trials SET result=result || ' ' WHERE position=1", "integrity"),
        (
            "UPDATE trials SET result=(SELECT result FROM trials WHERE position=2) WHERE position=1",
            "schedule",
        ),
        ("UPDATE run SET manifest=replace(manifest,'opaque-id','different')", "fingerprint"),
    ],
)
def test_corrupt_or_incompatible_files_are_rejected(tmp_path: Path, sql: str, message: str) -> None:
    path = tmp_path / "run.sqlite3"
    engine.start(path, load_experiment())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql)
    with pytest.raises(ValueError, match=message):
        load(path)


def test_unknown_file_never_created_by_read_or_resume(tmp_path: Path) -> None:
    path = tmp_path / "missing.sqlite3"
    for action in (load, engine.resume):
        with pytest.raises(ValueError, match="existing"):
            action(path)
        assert not path.exists()
