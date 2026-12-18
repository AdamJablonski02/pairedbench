# PairedBench roadmap

The order reflects engineering dependencies. Only milestone 1 is implemented.
The [implementation plan](docs/plan.md) records current verification and handoff.

## 1. Local paired engine — implemented

**Deliverables** include a versioned synthetic suite, counterbalanced schedule,
bounded text adapter, verifier, resumable journal, CLI and matched reports.
**Acceptance** requires the installed wheel to execute the fixture, expose
both signs of change and ties, preserve missingness and agree with independent
statistical references. **Dependencies** are local Python and locked packages.
**Risk** is overinterpreting fixtures as evidence about real agents.

## 2. Isolated execution and repository tasks — next

**Deliverables** include a pinned repository task bundle, separate agent and
verifier workers, resource enforcement, artifact validation and a Harbor evaluation.
**Acceptance** requires repeatable clean starts, passing reference changes,
failing negative controls, sealed tests, enforced egress denial and cleanup
after cancellation. **Dependencies** include milestone 1, a disposable test
host and vetted images. **Risks** include isolation gaps, build-time execution
and flaky checks. See the [engineering brief](docs/next-milestone.md).

## 3. First coding runtime

**Deliverables** include a pinned Codex CLI adapter, redacted event ingestion,
provider-side reconciliation and pre-dispatch spend controls. **Acceptance**
requires offline replay of success, refusal, timeout, provider failure and
ambiguous charge scenarios. An authorized capped live smoke test is a separate
gate. **Dependencies** include milestone 2, explicit spending authorization
and an isolated credential broker. **Risks** include runtime drift and duplicate
charges after a crash.

## 4. Real intervention installation and evidence

**Deliverables** include content-addressed Agent Skills bundles, discovery,
explicit invocation, combinations and ablation. **Acceptance** requires a
clean baseline, trace-backed distinctions between installation, selection,
read and adherence, and unknowns for unsupported events. **Dependencies**
include milestone 3 and a reviewed skill inventory. **Risks** include
executable payloads, prompt leakage and post-treatment selection.

## 5. Study design and inference

**Deliverables** include preregistered estimands, power simulation, independent
cluster definitions, confidence intervals, paired tests, multiplicity controls
and practical equivalence margins. **Acceptance** requires simulated coverage
and error-rate checks, independent reference calculations and documented
missing-data sensitivity. **Dependencies** include validated trial data and
a task sampling plan. **Risks** include pseudoreplication, low power and
changing provider behavior. Statistical design starts before data collection.

## 6. Multiple runtimes and controls

**Deliverables** include Claude Code and OpenCode adapters, tool and instruction
policies, reasoning settings, memory, orchestration and runtime capability
matrices. **Acceptance** requires shared conformance fixtures, deliberate
configuration-difference reports and rejection of unsupported controls.
**Dependencies** include milestones 3–5. **Risks** include incompatible usage
definitions, implicit retries and shared runtime state.

## 7. Curated production suites

**Deliverables** include licensed, stratified tasks across tiers 1–5, human
difficulty estimates, revisioned oracles, regression checks and reserved
holdouts. **Acceptance** requires independent review, alternate correct patches,
negative controls, contamination assessment and a public errata process.
**Dependencies** include isolation, study design and provenance review.
**Risks** include benchmark leakage, weak tests and selection bias.

## 8. Longitudinal and multi-session evaluation

**Deliverables** include sealed requirement sequences and per-condition project,
memory and dependency histories. **Acceptance** requires replayable state
lineage, no future-task or cross-arm leaks and trajectory-level attrition and
regression reporting. **Dependencies** include milestones 6–7 and a state
retention policy. **Risks** include compounding failures and survivorship bias.

## 9. Distributed execution and budgets

**Deliverables** include durable worker claims, quota reservations, retries,
PostgreSQL persistence and content-addressed artifacts. **Acceptance** requires
crash and partition tests without duplicate dispatch, reconciliation of unknown
work and reproducible comparisons against the local executor. **Dependencies**
include measured scaling demand and the billing controls from milestone 3.
**Risks** include spend races and stale or hostile workers.

## 10. Interactive reporting and public results

**Deliverables** include drill-down reports, provenance bundles, submission
review and a reproducibility checklist. **Acceptance** requires independent
report regeneration, access controls, redaction and clear uncertainty and
selection disclosures. **Dependencies** include vetted suites, statistical
review and publication rights. **Risks** include private data disclosure,
gaming and misleading rankings. Hosting requires separate authorization.

## 11. Continuous evaluation and model upgrades

**Deliverables** include snapshot comparisons, intervention-by-generation
effects, drift tracking and spend-capped schedules. **Acceptance** requires
a fixed bridge suite across snapshots, explicit rebaselining after changes and
calibrated alert rates under repeated looks. **Dependencies** include stable
versioned suites, repeatable adapters and operational budgets. **Risks**
include model alias changes, multiple testing and silent benchmark saturation.
