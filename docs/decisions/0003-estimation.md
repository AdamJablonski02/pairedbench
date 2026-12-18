# ADR 3 — Estimate matched task effects

Accepted 2026-12-18.

Pooling trials would give more weight to tasks with more surviving repeats.
Independent-arm rates could compare different task mixes. Match within each
task and repeat, average observed differences per task, then give tasks equal
weight. Retain raw paired counts and coverage for audit.

A complete-case effect can still be biased. Report full-schedule sensitivity
bounds alongside descriptive task dispersion. Defer confidence intervals and
hypothesis testing until the sampling assumptions can be defended. This loses
the convenience of one headline significance flag and makes missingness and
the sampling unit explicit. See the [estimand](../methodology.md).
