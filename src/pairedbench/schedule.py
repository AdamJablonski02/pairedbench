"""Stable block ordering independent of Python's hash seed and RNG implementation."""

from hashlib import sha256

from pydantic import PositiveInt

from .spec import Experiment, Identifier, Versioned


class Trial(Versioned):
    position: PositiveInt
    task: Identifier
    repeat: PositiveInt
    condition: Identifier


def schedule(experiment: Experiment) -> tuple[Trial, ...]:
    def rank(*parts: object) -> bytes:
        # Identifiers cannot contain the separator.
        key = "|".join(str(part) for part in (experiment.seed, *parts))
        return sha256(key.encode("ascii")).digest()

    trials: list[Trial] = []
    for index in range(experiment.repeats):
        tasks = sorted(experiment.suite.tasks, key=lambda t: rank("task", index, t.id))
        for task in tasks:
            arms = sorted(experiment.arms, key=lambda c: rank("arm", task.id, c.id))
            offset = index % len(arms)
            for arm in arms[offset:] + arms[:offset]:
                trials.append(
                    Trial(
                        position=len(trials) + 1,
                        task=task.id,
                        repeat=index + 1,
                        condition=arm.id,
                    )
                )
    return tuple(trials)
