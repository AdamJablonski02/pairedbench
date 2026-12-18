"""Command-line entry point. Machine-readable output stays on stdout."""

import argparse
import json
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from pydantic import ValidationError

from . import __version__
from .analysis import report
from .config import example, load_experiment
from .engine import resume, start
from .manifest import fingerprint, schedule_digest
from .render import NOTICE, render_inspection, render_report
from .schedule import schedule
from .spec import Experiment
from .storage import Run, load


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ValueError(f"{message}. See {self.prog} --help")


def parser() -> Parser:
    root = Parser(prog="pairedbench", description="Run and review synthetic paired experiments.")
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("example", help="print the bundled example TOML")
    for name, help_text in [
        ("validate", "check the design and estimate the step ceiling"),
        ("run", "run an experiment into a new SQLite file"),
        ("resume", "finish an interrupted synthetic run"),
        ("inspect", "list recorded trials or inspect one trial"),
        ("compare", "compare interventions with the baseline"),
        ("report", "include task and category breakdowns"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--json", action="store_true", help="emit versioned JSON")
        if name in ("validate", "run"):
            command.add_argument(
                "config", nargs="?", type=Path, help="experiment TOML (default: bundled example)"
            )
        else:
            command.add_argument("database", type=Path, help="local run SQLite file")
        if name == "run":
            command.add_argument("--out", type=Path, required=True, help="new SQLite file")
        if name == "inspect":
            command.add_argument("--trial", type=int, help="one-based execution position")
        if name == "compare":
            command.add_argument("--condition", help="limit contrasts to one intervention arm")
    return root


def validation(exp: Experiment, machine: bool) -> str:
    step_limit = len(exp.suite.tasks) * exp.repeats * sum(c.max_steps for c in exp.arms)
    warnings = [message for arm in exp.conditions for message in exp.design_warnings(arm)]
    if machine:
        return json.dumps(
            {
                "schema_version": exp.schema_version,
                "synthetic": True,
                "experiment": exp.id,
                "experiment_sha256": fingerprint(exp),
                "schedule_sha256": schedule_digest(schedule(exp)),
                "tasks": len(exp.suite.tasks),
                "repeats": exp.repeats,
                "conditions": [c.id for c in exp.arms],
                "budget_design": exp.budget_design,
                "planned_trials": exp.trial_count,
                "max_total_steps": step_limit,
                "warnings": warnings,
            }
        )
    return (
        f"{NOTICE}\nValid experiment {exp.id}  |  {len(exp.suite.tasks)} tasks, "
        f"{len(exp.arms)} conditions, {exp.repeats} repeats, {exp.trial_count} trials\n"
        f"Budget design {exp.budget_design}  |  at most {step_limit} synthetic steps\n"
        f"Experiment SHA-256  {fingerprint(exp)}"
        + "".join(f"\nWarning - {message}" for message in warnings)
    )


def inspection(run: Run, position: int | None, machine: bool) -> str:
    if position is not None:
        if not 1 <= position <= len(run.results):
            raise ValueError("trial is not recorded, use inspect to list recorded positions")
        result = run.results[position - 1]
        return json.dumps(
            {
                "schema_version": "1",
                "synthetic": True,
                "run_id": str(run.manifest.run_id),
                "result": result.model_dump(mode="json"),
            },
            indent=None if machine else 2,
        )
    if machine:
        return json.dumps(
            {
                "schema_version": "1",
                "complete": run.complete,
                "manifest": run.manifest.model_dump(mode="json"),
                "results": [r.model_dump(mode="json") for r in run.results],
            }
        )
    return render_inspection(run)


def dispatch(args: argparse.Namespace) -> str:
    if args.command == "example":
        return example().rstrip()
    if args.command == "validate":
        return validation(load_experiment(args.config), args.json)
    if args.command == "run":
        run = start(args.out, load_experiment(args.config))
    elif args.command == "resume":
        run = resume(args.database)
    else:
        run = load(args.database)
    if args.command == "inspect":
        return inspection(run, args.trial, args.json)
    comparison = report(run, getattr(args, "condition", None))
    if args.json:
        return comparison.model_dump_json()
    return render_report(comparison, detailed=args.command == "report")


def diagnostic(error: Exception) -> str:
    if isinstance(error, ValidationError):
        errors = error.errors(include_input=False, include_url=False, include_context=False)
        messages = [
            f"{'.'.join(map(str, item['loc'])) or 'design'} - {item['msg']}" for item in errors[:5]
        ]
        return " | ".join(messages)
    if isinstance(error, FileExistsError):
        return "output exists, choose a new --out path or resume the previous run"
    if isinstance(error, UnicodeError):
        return "expected UTF-8 input"
    return str(error)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        print(dispatch(parser().parse_args(arguments)))
        return 0
    except KeyboardInterrupt:
        message = "interrupted, use inspect and resume on an initialized run"
        code = 130
    except (OSError, ValueError, sqlite3.Error) as error:
        message = diagnostic(error)
        code = 2
    if "--json" in arguments:
        print(json.dumps({"schema_version": "1", "error": message}), file=sys.stderr)
    else:
        print(f"pairedbench error - {message}", file=sys.stderr)
    return code
