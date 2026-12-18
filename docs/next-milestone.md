# Engineering brief for milestone 2

**Objective.** Run a real pinned repository task with a deterministic patch
producer and independent, isolated verification. Preserve the v1 fixture and
its CLI. No model, provider credential, paid service or public deployment is
required.

## Work in order

1. Define a versioned repository bundle with a public instruction and tree,
   full Git commit, image digest, dependency lock, tier, category, licence,
   resource limits and explicit acceptance criteria. Place hidden tests,
   reference patch and expected regression results in a separate trusted bundle.
   Bind both to the manifest by digest. Reject missing capability guarantees.
2. Evaluate a pinned Harbor release on a disposable hardened worker. Compare
   its separate-verifier mode and artifact transfer with a minimal alternative.
   Record the actual host, kernel boundary, egress controls and teardown
   semantics in an ADR. Do not execute untrusted setup steps on the host.
3. Start from a project-owned small repository. Use identical fresh agent
   environments for a no-op, known-good patch, plausible wrong fix and regression.
   Transfer a bounded, validated patch to a fresh verifier. Reconstruct the
   trusted base and run hidden acceptance and regression checks outside the
   agent environment. Persist verifier identity and check evidence.
4. Separate durable attempt state from the short synthetic transaction. Reserve
   identities before provisioning, record start, verification, cleanup and
   terminal outcome, reconcile interrupted work and keep retry lineage.
   Preserve pending, invalid and negative outcome distinctions.
5. Add opt-in integration tests for isolated workers and offline protocol
   fixtures for regular CI. Document backend-specific guarantees, platform
   support, image provenance and repeatable setup.

## Release criteria for this milestone

* A pinned task can be rerun from a clean checkout. A known-good solution
  passes all checks. A no-op, wrong answer and regression fail for the
  expected reasons. A broken verifier produces an invalid observation.
* Tests demonstrate no agent access to hidden tests, reference solutions,
  host credentials, the results store, other arms or unauthorized network.
  Validate paths, links, size, time and process limits with safe canaries.
  A worker missing required isolation must refuse dispatch.
* Interrupt execution during provisioning, execution and verification.
  Confirm teardown and explicit reconciliation before any retry. Reload the
  journal and reproduce the same matched counts and failure classifications.
* Existing v1 readers and tests still pass. Publish no benchmark performance
  claims from deterministic producers.

## Candidate future case study

After several PairedBench revisions, curate historical bugs or features from
this repository. Start from the pre-change tree without solution commits, later
docs, future regression tests or issue spoilers. Have a second reviewer derive
the task from the original requirements. Check multiple acceptable solutions,
track possible public training exposure and disclose author overlap. Keep a
separate external holdout to measure generalization.
