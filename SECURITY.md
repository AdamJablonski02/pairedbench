# Security and isolation

## Supported boundary

V1 supports only the built-in synthetic text adapter and exact-text verifier.
No task code, repository checkout, third-party skill, shell, service, model,
network request or credential is needed at runtime. Configuration accepts a
small allowlist of transformations. Fresh immutable inputs and a new adapter
are created for each trial. The adapter receives no expected values or arm ID.
Limits bound file size, shape, schedule size and transformation count.

This is an **in-process test backend**. It has no OS sandbox, enforced network
boundary, CPU quota or wall timeout. The answer key is visible in the TOML,
database and inspection export. The independent verifier is a separate function
in the same trusted process. Do not use this backend for executable submissions,
private tests, credentials or untrusted plugins.

## Handling data

* Install trusted builds. Keep the checkout, interpreter, dependencies, output
  directory and databases under your control. Use a private local filesystem.
  Avoid synchronized or network storage for active SQLite writers.
* Treat instructions, inputs and outputs as potentially sensitive. Configurations
  and results are stored in full without encryption. Do not put secrets in them.
  Inspect exports before sharing. Validation diagnostics omit raw Pydantic input
  values, but field names, file paths and parse errors can reveal information.
* Open only trusted local journals. Read views use SQLite read-only mode.
  Exclusive creation, transaction checks and hashes target accidental damage.
  They cannot prevent forgery, hostile database files or local filesystem races
  against an attacker with write access. File permissions follow the local OS.
* CI requires no provider keys. Review dependency, build backend, action and
  lockfile changes together. Third-party source, data and images require separate
  licence and supply-chain review.

## Required design before executing repository code

Use an ephemeral hardened worker on a disposable host with a reviewed isolation
boundary. Ordinary Docker shares the host kernel. Evaluate gVisor or microVMs
and enforce non-root execution, restricted system calls and capabilities, no
host mounts or daemon socket, denied egress, bounded storage, processes, memory,
CPU and time. Fail closed if a required guarantee cannot be established.

Build and validate images separately. Pin digests and keep secrets in an
external broker with per-run limits. Disable ambient configuration, hooks and
untrusted MCP servers. Use separate agent and verification environments.
Transfer only bounded, validated regular files or a constrained patch. Reject
traversal, links, special files and excessive expansion. Keep hidden tests,
future requirements, control-plane credentials and journal writes outside
the agent boundary. Treat generated code as hostile in the verifier too.
Enforce cleanup on cancellation and verify it. See [research](docs/research/landscape.md).

## Reporting a vulnerability

Use the repository's private vulnerability reporting option if enabled,
or contact the maintainer privately through a verified channel. Include
the affected revision, environment, impact and a minimal safe reproducer.
Avoid public disclosure of sensitive details or real credentials.
