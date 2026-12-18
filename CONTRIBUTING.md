# Contributing to PairedBench

Use Python 3.11+ and uv. Work from a local branch. From the repository root
run the following checks before proposing changes.

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
uv run --locked --group reference python scripts/check_statistics.py
uv build --no-sources
```

Run `uv run --locked ruff format .` to apply formatting. Update the lockfile
with `uv lock` when intentionally changing dependencies. The separate reference
group installs SciPy for a numerical cross-check. The normal execution path
requires no external account, provider credentials or Docker.

Include a focused test and update documentation with each behavior change.
For a metric change, state the estimand, independent unit, exclusions and
expected values from an independent calculation. For a schema change, address
existing data and manifest identity. For architecture changes, add a brief
decision record explaining alternatives and consequences.

Keep regression fixtures small, deterministic and clearly labelled. Include
provenance and redistribution rights. Never submit secrets, private traces,
real provider logs or run databases. Follow the [security guidance](SECURITY.md)
for isolation work and private disclosure.
