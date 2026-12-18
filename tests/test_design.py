from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

from pairedbench.config import MAX_BYTES, example, load_experiment
from pairedbench.schedule import schedule


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        ('schema_version = "1"', "", "requires schema_version"),
        ('schema_version = "1"', 'schema_version = "2"', "schema_version"),
        ("seed = 731", 'seed = "731"', "seed"),
        ("repeats = 4", "repeats = true", "repeats"),
        ("repeats = 4", "repeats = 0", "repeats"),
        ("repeats = 4", "repeats = 1", "offline_repeat"),
        ('id = "forced"', 'id = "vanilla"', "duplicate condition"),
        ('id = "country-code"', 'id = "opaque-id"', "duplicate task"),
        ('id = "compact"', 'id = "fold"', "duplicate intervention"),
        ('mode = "explicit"', 'mode = "explicit", omit = ["lowercase"]', "proper subset"),
        ('intervention = "fold"', 'intervention = "missing"', "unknown intervention"),
        ('id = "natural"', 'id = "../bad"', "conditions"),
        ('id = "natural"', 'id = "natural"\nmodel = "other"', "model"),
        ('runtime = "synthetic-text"', 'runtime = "shell"', "runtime"),
        ("max_steps = 12", "max_steps = 6", "budget_design"),
        (
            'id = "vanilla"',
            'id = "vanilla"\napply = [{ intervention = "fold", mode = "explicit" }]',
            "baseline",
        ),
        ('operations = ["lowercase"]', 'operations = ["exec"]', "operations"),
        ('value = "home"', 'value = "  Page-A "', "conflicting"),
    ],
)
def test_invalid_experiment(tmp_path: Path, old: str, new: str, reason: str) -> None:
    path = tmp_path / "experiment.toml"
    path.write_text(example().replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ValueError, match=reason):
        load_experiment(path)


def test_input_limits(tmp_path: Path) -> None:
    path = tmp_path / "large.toml"
    path.write_bytes(b" " * (MAX_BYTES + 1))
    with pytest.raises(ValueError, match="1 MiB"):
        load_experiment(path)


def test_order_is_reproducible_and_balanced() -> None:
    exp = load_experiment()
    trials = schedule(exp)
    assert trials == schedule(load_experiment())
    assert trials != schedule(exp.model_copy(update={"seed": 92}))
    assert [t.position for t in trials] == list(range(1, 97))
    assert len({(t.task, t.repeat, t.condition) for t in trials}) == len(trials)
    assert {t.condition for t in trials} == {c.id for c in exp.arms}
    counts = Counter((t.task, t.condition, (t.position - 1) % 4) for t in trials)
    assert len(counts) == 96
    for start in range(0, len(trials), 4):
        assert len({(t.task, t.repeat) for t in trials[start : start + 4]}) == 1


def test_experiment_is_frozen() -> None:
    exp = load_experiment()
    with pytest.raises(ValidationError):
        exp.seed = 1  # type: ignore[misc]
