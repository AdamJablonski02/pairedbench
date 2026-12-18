# PairedBench

* The current backend only runs built-in synthetic text operations. Keep real
  repositories, shell commands, skill scripts and provider calls off the host.
* Keep assignment and verification separate. The adapter must never receive
  expected answers. Preserve unknown telemetry and the distinction between a
  negative result and an invalid observation.
* Match by task and repeat within a run. Aggregate tasks equally. See
  [methodology](docs/methodology.md) before changing estimates.
* Version persisted changes and test old journals or reject them explicitly.
  Keep the example in `src/pairedbench/examples/text.toml` usable from a wheel.
* Run `uv sync --locked`, `uv run --locked ruff check .`,
  `uv run --locked ruff format --check .`, `uv run --locked mypy` and
  `uv run --locked pytest`. For numerical changes also run
  `uv run --locked --group reference python scripts/check_statistics.py`.
* [Current plan](docs/plan.md) and [next milestone](docs/next-milestone.md).
