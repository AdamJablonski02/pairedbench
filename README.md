# PairedBench

**Same model. Same task. Measure the difference.**

**Milestone 1 is an early development build that runs synthetic fixtures only.**
PairedBench aims to measure when skills, tools and orchestration improve
coding-agent performance and what those improvements cost. The local engine
validates a design, assigns repeated paired trials, runs deterministic text
transformations, checks answers independently, journals each attempt and
reports task-weighted changes. The example tests the pipeline. It provides
no evidence about real agents or skills.

The built-in adapter runs in process without a sandbox. It accepts only
declarative text operations and makes no model calls. Repository execution,
real Agent Skills, coding runtimes and isolation are [future work](ROADMAP.md).

## Run the packaged experiment

From the repository root, use Python 3.11+ and [uv](https://docs.astral.sh/uv/).
The lockfile pins the development environment. The example ships in the wheel.

```sh
uv sync --locked
uv run --locked pairedbench --version
uv run --locked pairedbench --help
uv run --locked pairedbench validate
uv run --locked pairedbench run --out .pairedbench/demo.sqlite3
uv run --locked pairedbench inspect .pairedbench/demo.sqlite3 --trial 1
uv run --locked pairedbench compare .pairedbench/demo.sqlite3 --condition natural
uv run --locked pairedbench report .pairedbench/demo.sqlite3
uv run --locked pairedbench report .pairedbench/demo.sqlite3 --json
```

For a standalone installation, run `python -m pip install .` in an activated
fresh virtual environment. Use `pairedbench` directly in place of
`uv run --locked pairedbench`. Nothing needs to be downloaded during an
installed experiment. Keep active journals on a trusted local filesystem.
Save local exports under the Git-ignored `.pairedbench/` directory. Inspection
exports contain the full experiment, answer keys and recorded outputs.

Each run requires a fresh output file. To continue an interrupted run,
use `uv run --locked pairedbench resume .pairedbench/demo.sqlite3`.
Completed attempts are preserved. A changed runtime or engine blocks
continuation of a partial run.

## What the example exercises

The [TOML experiment](src/pairedbench/examples/text.toml) defines six tasks,
four repeats and four conditions. The baseline trims whitespace. A lowercase
policy helps normalize route keys and breaks opaque IDs. Numeric identifiers
are unchanged. A second policy compacts spaces. A simulated worker outage
affects one repeat in each condition. Token counts and monetary costs are
unknown because there is no model.

The example schedules 96 trials. Expect 92 valid outcomes, four invalid
attempts and 23 matched pairs for each contrast. These are fixture checks.
Passing and failing tasks both count as valid observations. Rates give every
represented task equal weight. A tie in the aggregate can hide opposite
effects on individual tasks. See [methodology](docs/methodology.md) before
interpreting the results.

## CLI

| Command after `pairedbench` | Purpose |
| --- | --- |
| `example` | Print a complete editable TOML definition. |
| `validate [CONFIG]` | Check the design and display the maximum number of synthetic steps. |
| `run [CONFIG] --out DB` | Create a new journal and run the design. Without CONFIG, use the bundled example. |
| `inspect DB [--trial N]` | List attempts or show a single result by one-based execution position. |
| `resume DB` | Continue from the verified prefix or return the completed report. |
| `compare DB [--condition ID]` | Compare one or all intervention arms against vanilla. |
| `report DB` | Include category and task detail in the terminal report. |

All data commands except `example` accept `--json`. Use `inspect DB --json` for
the manifest and complete recorded evidence. Use `report DB --json` for the
derived summaries and comparisons. JSON goes to stdout, errors to stderr.
Exit 0 means the command completed, even if individual trials failed.
Input and storage errors exit 2. Interruption exits 130.

## Engineering notes

* [Authoring and task tiers](docs/tasks.md) · [Architecture and decisions](docs/architecture.md)
* [Research landscape](docs/research/landscape.md) · [Scientific methodology](docs/methodology.md)
* [Security boundaries](SECURITY.md) · [Contributing and verification](CONTRIBUTING.md)
* [Implementation plan](docs/plan.md) · [Roadmap](ROADMAP.md) · [Next engineering brief](docs/next-milestone.md)
* [Changelog](CHANGELOG.md) · [Apache License 2.0](LICENSE)
