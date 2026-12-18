# ADR 1 — Own pairing and analysis, evaluate execution backends separately

Accepted 2026-12-18.

[Harbor and Inspect](../research/landscape.md) already provide substantial
execution, scoring and reporting infrastructure. The first deliverable needs
neither remote calls nor a daemon. It needs testable ownership of allocation,
assignment, matched exclusions, budgets and provenance.

Use Python 3.11+, TOML, strict Pydantic models, a typed agent protocol and an
independent exact verifier. Use uv for a portable lock and builds. Choose
argparse and plain text for the current command set. SciPy checks the statistics
in a separate dependency group. This keeps the installed surface small and
the fixture usable offline. The cost is maintaining our CLI and local adapter.

Defer a Harbor dependency until a separate-verifier conformance test passes.
Evaluate Inspect logs as an interchange source. Revisit Typer, Rich or a larger
statistical runtime when complexity warrants them. Executable repositories and
arbitrary skills are outside the in-process trust boundary.
