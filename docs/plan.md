# Milestone 1 implementation plan

Working branch `feat/core-foundation`, from `9507471`. Preserve the upstream Apache-2.0
licence. The exit criterion is a clean wheel running a reproducible, inspectable
paired experiment from configuration to both report formats, without a provider.

1. [x] Inspect upstream, review primary sources, identify validity and isolation risks.
2. [x] Record the landscape and decisions. Bootstrap Python, locked tooling and CI.
3. [x] Define the strict v1 experiment, task, intervention, trial and result contracts.
   Test rejected configurations, identity and the reproducible order.
4. [x] Run bounded synthetic operations through independent verification. Persist
   the manifest and each completed trial atomically. Exercise interruption and resume.
5. [x] Compare matched observations at the task level. Cross-check uncertainty,
   missingness, failure accounting and telemetry against independent calculations.
6. [x] Ship a CLI and packaged fixture. Exercise a clean installation, invalid inputs,
   successful and unsuccessful tasks, reload, structured and terminal reports.
7. [x] Review the security boundary, documentation and roadmap. Run all checks and
   record remaining risks for the next session.

See [architecture](architecture.md), [methodology](methodology.md),
[research](research/landscape.md) and the [roadmap](../ROADMAP.md).
Keep early experiments synthetic. A real repository or model requires separate
isolation and billing controls.

## Local verification on 2026-12-18

* Windows with CPython 3.11.18, 3.13.14, 3.14.11 and 3.15.3 passed 55 tests
  each and strict mypy. Ruff lint and format checks and lock validation passed.
* Built an sdist and wheel, tested the isolated wheel and a fresh pip installation,
  and checked dependency consistency. The editable install, pip and wheel agreed
  on source and schedule fingerprints and all 96 synthetic outcomes, excluding
  variable timestamps and durations. Four planned invalid attempts left 23
  matched pairs for each contrast.
* The SciPy reference check matched all three task standard errors. Tests cover
  asymmetric exclusions, interruption, stale writers, integrity failures and
  CLI output. Local documentation links and the TOML ablation example checked.
* The hosted GitHub Actions workflow and Linux jobs were not executed locally.
  No model, paid inference or untrusted repository was run.

Next, follow the [milestone 2 brief](next-milestone.md). The first decision
is whether a pinned Harbor backend can meet the separate-worker, artifact
transfer and network requirements. Preserve the current offline conformance
tests while developing that integration.
