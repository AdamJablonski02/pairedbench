import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pairedbench import __version__
from pairedbench.cli import main
from pairedbench.config import example, load_experiment
from pairedbench.manifest import ExperimentManifest
from pairedbench.storage import create


def test_console_entry_point(tmp_path: Path) -> None:
    executable = shutil.which("pairedbench")
    assert executable

    def invoke(*args: str) -> str:
        return subprocess.run(
            [executable, *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout

    assert invoke("--version").strip() == f"pairedbench {__version__}"
    assert "validate" in invoke("--help")
    config = tmp_path / "fixture.toml"
    config.write_text(invoke("example"), encoding="utf-8")
    checked = json.loads(invoke("validate", str(config), "--json"))
    assert checked["max_total_steps"] == 1152
    path = "output with spaces.sqlite3"
    run = json.loads(invoke("run", str(config), "--out", path, "--json"))
    assert run["experiment_sha256"] == checked["experiment_sha256"]
    assert run["complete"] and (run["valid"], run["invalid"]) == (92, 4)
    assert run["conditions"][1]["applications"] == [
        {"intervention": "fold", "mode": "discoverable", "omit": []}
    ]
    inspection = json.loads(invoke("inspect", path, "--json"))
    manifest = inspection["manifest"]
    assert checked["schedule_sha256"] == manifest["schedule_sha256"]
    assert manifest["run_id"] == run["run_id"]
    assert manifest["synthetic"] is True
    assert len(inspection["results"]) == 96
    first = json.loads(invoke("inspect", path, "--trial", "1", "--json"))
    assert first["result"] == inspection["results"][0]
    comparison = json.loads(invoke("compare", path, "--condition", "natural", "--json"))
    assert comparison["comparisons"] == [run["comparisons"][0]]
    assert json.loads(invoke("report", path, "--json")) == run
    assert json.loads(invoke("resume", path, "--json")) == run
    text = invoke("report", path)
    for expected in (
        "Synthetic",
        "insufficient evidence",
        "Category",
        "route-key",
        "unknown",
        "23 pairs",
    ):
        assert expected in text
    # Check the first contrast. The next category heading ends the preceding task list.
    first_contrast = text.split("vanilla -> forced", 1)[0]
    identifiers, labels = first_contrast.split("Category identifier")[1].split("Category label")
    for task in ("route-key", "opaque-id", "already-clean"):
        assert task in identifiers and task not in labels
    for task in ("column-label", "country-code", "worker-outage"):
        assert task in labels and task not in identifiers


def test_invalid_configuration_is_safe_and_actionable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "bad.toml"
    config.write_text(
        example().replace('version = "1"\n\n[baseline]', 'api_key = "sensitive"\n\n[baseline]'),
        encoding="utf-8",
    )
    path = tmp_path / "absent.sqlite3"
    assert main(["run", str(config), "--out", str(path), "--json"]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "agent.api_key" in json.loads(captured.err)["error"]
    assert "sensitive" not in captured.err
    assert not path.exists()


def test_partial_reporting_and_failures(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "run.sqlite3"
    create(path, ExperimentManifest.create(load_experiment()))
    assert main(["report", str(path)]) == 0
    output = capsys.readouterr().out
    assert "partial" in output and "unknown -> unknown" in output
    for command in (
        ["run", "--out", str(path)],
        ["compare", str(path), "--condition", "absent"],
        ["inspect", str(path), "--trial", "1"],
        ["inspect", str(path), "--trial", "0"],
        ["validate", str(path)],
        ["run"],
    ):
        assert main([*command, "--json"]) == 2
        captured = capsys.readouterr()
        assert not captured.out
        assert json.loads(captured.err)["error"]
    assert main(["resume", str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["complete"]


def test_budget_design_changes_are_disclosed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "run.sqlite3"
    config = tmp_path / "unequal.toml"
    config.write_text(
        example()
        .replace('design = "equal"', 'design = "unequal"')
        .replace('id = "natural"\nmax_steps = 12', 'id = "natural"\nmax_steps = 1'),
        encoding="utf-8",
    )
    assert main(["run", str(config), "--out", str(path), "--json"]) == 0
    output = json.loads(capsys.readouterr().out)
    natural, forced, _ = output["comparisons"]
    assert natural["budget_design"] == "unequal"
    assert forced["budget_design"] == "equal"
    assert any("budget changes" in w for w in natural["warnings"])
    assert output["conditions"][1]["failures"]["budget_exhausted"] > 0


def test_discovery_mismatch_warns_only_for_natural_selection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mismatch.toml"
    config.write_text(
        example().replace('category = "identifier"', 'category = "absent"', 1), encoding="utf-8"
    )
    assert main(["validate", str(config), "--json"]) == 0
    warnings = json.loads(capsys.readouterr().out)["warnings"]
    assert any("natural cannot discover fold" in w for w in warnings)
    assert not any("forced" in w for w in warnings)
