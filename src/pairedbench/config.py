"""Parse only bounded TOML data. No paths, environment interpolation or code hooks."""

import json
import tomllib
from importlib.resources import files
from pathlib import Path

from .spec import Experiment

MAX_BYTES = 1_048_576


def example() -> str:
    return files("pairedbench").joinpath("examples/text.toml").read_text(encoding="utf-8")


def load_experiment(path: Path | None = None) -> Experiment:
    if path is None:
        source = example()
    else:
        if not path.is_file():
            raise ValueError("expected an existing experiment TOML file")
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("experiment exceeds the 1 MiB limit")
        source = data.decode("utf-8-sig")
    try:
        document = tomllib.loads(source)
        if "schema_version" not in document:
            raise ValueError('experiment requires schema_version = "1"')
        # Strict JSON mode allows arrays for tuple fields without coercing scalar types.
        encoded = json.dumps(document, allow_nan=False)
    except (TypeError, RecursionError) as error:
        raise ValueError("expected TOML tables, arrays and plain scalar values") from error
    return Experiment.model_validate_json(encoded)
