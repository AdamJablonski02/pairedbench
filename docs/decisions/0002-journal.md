# ADR 2 — Store a checked prefix in SQLite

Accepted 2026-12-18.

A run can be interrupted mid-pair. Appending independent files would require
coordinating a progress marker with trial data. SQLite provides local locking
and atomic updates. Store versioned JSON rows so the data model remains
portable. A manifest and chained digests support reload validation. A unique
position and checked prefix prevent two local writers from advancing the same
position. Reporters read a coherent snapshot.

The serial design trades throughput for simple recovery. SQLite files belong
on a trusted local filesystem with working locks. Hashes lack authenticity.
Use a different claim and reconciliation protocol before distributed execution
or any external side effects. See the [lifecycle](../architecture.md).
