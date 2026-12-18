# Milestone 1 architecture

PairedBench is a single Python application. The execution path is deliberately
limited to synthetic data and built-in, bounded text operations. No installed
agent runtime is needed.

```text
TOML -> Experiment -> manifest and schedule -> SQLite journal
                           |                        |
                           v                        |
               prepare one fresh request            |
                     TextAgent                      |
                exact-text verifier                 |
                           |                        |
                           +-> ExecutionResult -----+
                                                    |
                                    checked snapshot of run
                                                    |
                            per-arm metrics + matched analysis
                                                    |
                                  terminal and versioned JSON
```

## Responsibilities

| Source under [src/pairedbench](../src/pairedbench) | Contract |
| --- | --- |
| `config.py`, `spec.py` | Parse bounded UTF-8 TOML, enforce an immutable shared design, reject unknown controls and invalid references. |
| `schedule.py` | Derive position, task, repeat and condition deterministically. A run UUID scopes these local keys. |
| `manifest.py` | Record identities, effective settings and execution provenance. |
| `engine.py`, `storage.py` | Create a run, serialize attempts, validate the committed prefix and resume eligible synthetic work. |
| `adapter.py` | Resolve ordered policies and omissions. Pass the agent only a typed request. No configuration-selected Python imports. |
| `synthetic.py` | Handle policy selection, observed activation, step limits and pure transforms. |
| `execution.py`, `results.py` | Provision fresh inputs, measure elapsed time, verify returned values independently, classify faults and validate observed records. |
| `metrics.py`, `analysis.py` | Aggregate coverage, usage and validity, match pairs and calculate effects and sensitivity. |
| `cli.py`, `render.py` | Parse arguments and produce human or machine views of the same results. |

The in-memory backend has no filesystem workspace. The only adapter selected
by the engine is `TextAgent`. The request protocol is a seam for replacing an
implementation in tests. Integrating a real runtime also requires a workspace
handle, isolation contract, capability checks, usage events and a durable
attempt lifecycle. Never add a shell adapter to this execution path.

## Persisted v1 formats

* An author supplies `schema_version = "1"` in the [experiment](tasks.md).
  Task and intervention content versions have separate meanings. JSON records
  carry `schema_version`. Changes to meanings require a new schema or a
  versioned method and explicit compatibility tests.
* SQLite `user_version = 1` stores a singleton run row with the full manifest,
  committed count and chain head. Each ordered trial row contains one JSON
  execution result. Unrecognized versions are refused. There is no migration
  or destructive repair command.
* The manifest records a UUID, UTC creation time, normalized experiment, SHA-256
  identities, scheduler ID, package versions, Python, SQLite, OS, machine
  architecture and logical CPU count. The source fingerprint covers all
  `*.py` files recursively under the installed package. It hashes a sorted
  JSON map from package-relative paths (using `/`) to LF-normalized UTF-8
  text. Keep the source revision or wheel separately for reproduction.
* For the same flat sources the keys and digest match the original v1
  algorithm. Older fingerprints omitted nested modules. V1 journals remain
  readable, including completed runs from earlier engine revisions. As with
  any source edit, this change alters the engine digest. To resume an older
  partial run, restore its original package and runtime. There is no fallback
  to a top-level-only comparison.
* Configuration, policies and schedules are hashed as compact sorted-key JSON
  with ASCII escapes, including effective defaults. An intervention fingerprint
  covers its full definition. Mode, order and ablation are part of the experiment
  fingerprint. Comments and TOML formatting have no effect. No host environment
  variables, credentials or project paths are intentionally captured.
* The chain starts with SHA-256 of the UTF-8 manifest JSON as stored. Each link
  hashes the previous lowercase hexadecimal digest concatenated with the stored
  trial JSON. Readers also validate domains, sequence, expected trial identities
  and total count. This detects accidental damage. Anyone with write access
  could replace content and recompute the hashes.
* `inspect --json` exports manifest and committed records, including checks,
  outputs and nullable usage. The journal provides structured per-trial logging.
  `report --json` exports a derived analysis linked by run ID and experiment hash.
  Preserve both for audit. Aggregate reports alone cannot replay a run.

## Interruption and concurrency

Creation reserves a new path exclusively. The initialized run can be inspected
before any trial finishes. An interruption during initialization can leave an
empty file. Choose a fresh output path in that case. Each subsequent transaction
takes a write lock, checks the expected prefix, executes one short pure attempt,
and commits its record and head together. A stale writer stops before execution.
Exceptions roll back the current attempt. A recorded failure is terminal.
`resume` validates current source and runtime against the manifest before
continuing. Completed runs return their stored records unchanged.

These transactions are suitable only for local, side-effect-free attempts.
Before billable execution, introduce durable attempt IDs, pre-dispatch budget
reservations, acknowledged starts, provider reconciliation, explicit retry
lineage and an unresolved state for ambiguous charges. Never automatically
replay an uncertain external action. A PostgreSQL backend can implement these
transitions with compare-and-set claims. Do not hold a database transaction
over network calls.

## Decisions and open work

* [ADR 1 — Local control layer and reuse](decisions/0001-control-layer.md)
* [ADR 2 — Journal and recovery](decisions/0002-journal.md)
* [ADR 3 — Task-level comparisons](decisions/0003-estimation.md)
* [Security boundaries](../SECURITY.md), [methodology](methodology.md) and
  [next milestone](next-milestone.md)
