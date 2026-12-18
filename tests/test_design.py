from collections import Counter
from itertools import pairwise
from pathlib import Path

import pytest
from pydantic import ValidationError

from pairedbench.config import MAX_BYTES, example, load_experiment
from pairedbench.manifest import ExperimentManifest
from pairedbench.schedule import schedule
from pairedbench.spec import Experiment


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


def test_bundled_schedule_v1_known_answer() -> None:
    # The original 96 trial records from the v1 example, in execution order.
    manifest = ExperimentManifest.create(load_experiment())
    assert manifest.ordering == "sha256-rotation-v1"
    assert (
        manifest.schedule_sha256
        == "321e3e1c1bff039978030becd597f9451d1a5a154fdd3272a0db9595c7dfcbfc"
    )


def test_example_order_is_reproducible() -> None:
    exp = load_experiment()
    trials = schedule(exp)
    assert trials == schedule(load_experiment())
    assert trials != schedule(exp.model_copy(update={"seed": 92}))


@pytest.mark.parametrize(
    ("arms", "repeats"),
    [(2, 1), (2, 4), (3, 2), (3, 7), (4, 4), (5, 10), (5, 13), (9, 8), (9, 18)],
)
def test_counterbalanced_task_blocks(arms: int, repeats: int) -> None:
    template = load_experiment()
    # Exclude the repeat-specific outage so even a one-repeat schedule is valid.
    tasks = tuple(t for t in template.suite.tasks if t.offline_repeat is None)
    conditions = tuple(
        template.conditions[0].model_copy(update={"id": f"arm-{i}"}) for i in range(1, arms)
    )
    exp = Experiment.model_validate(
        {
            **template.model_dump(),
            "suite": template.suite.model_copy(update={"tasks": tasks}),
            "conditions": conditions,
            "repeats": repeats,
        }
    )
    trials = schedule(exp)
    assert len(trials) == len(tasks) * arms * repeats
    assert [t.position for t in trials] == list(range(1, len(trials) + 1))
    arm_ids = {c.id for c in exp.arms}
    orders: dict[str, list[tuple[str, ...]]] = {task.id: [] for task in tasks}
    for start in range(0, len(trials), arms):
        block = trials[start : start + arms]
        task_id = block[0].task
        repeat = start // (len(tasks) * arms) + 1
        assert {(t.task, t.repeat) for t in block} == {(task_id, repeat)}
        assert len(orders[task_id]) == repeat - 1
        assert {t.condition for t in block} == arm_ids
        orders[task_id].append(tuple(t.condition for t in block))

    cycles, extra = divmod(repeats, arms)
    for blocks in orders.values():
        assert len(blocks) == repeats
        for previous, current in pairwise(blocks):
            assert current == previous[1:] + previous[:1]
        # Each slot gets every arm once per cycle. A partial cycle adds distinct arms.
        for slot in zip(*blocks, strict=True):
            counts = Counter(slot)
            assert sorted(counts[arm] for arm in arm_ids) == (
                [cycles] * (arms - extra) + [cycles + 1] * extra
            )


def test_experiment_is_frozen() -> None:
    exp = load_experiment()
    with pytest.raises(ValidationError):
        exp.seed = 1  # type: ignore[misc]
