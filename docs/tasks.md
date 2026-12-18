# Authoring an experiment

Use the [bundled TOML](../src/pairedbench/examples/text.toml) as a complete
reference. `pairedbench example` prints it from an installed wheel. Run
`pairedbench validate my-study.toml` before execution. Files are UTF-8 and
limited to 1 MiB. Extra keys and implicit scalar conversions are errors.

## V1 authoring contract

* Set `schema_version = "1"`, a unique experiment `id`, an integer `seed`
  in [0, 2^63 − 1] and `repeats` in [1, 100]. IDs and categories start with
  a lowercase ASCII letter, followed by up to 63 lowercase letters, digits,
  underscores or hyphens. Versions are nonblank strings.
* `[agent]` selects `runtime = "synthetic-text"`, version `"1"` and the
  in-memory environment. All conditions share this definition. No provider,
  repository, image, plugin, executable or shell field is supported.
* `[suite]` sets `id`, `version`, `provenance` and `license` for 1–100 tasks.
  Each `[[suite.tasks]]` has an ID unique in the suite, version, category,
  instruction and 1–32 ordered cases. At least one case must be an acceptance
  case. A case has `value`, `expected` (strings up to 256 characters each)
  and optional `kind` of `acceptance` or `regression`. These are all tier 1,
  synthetic difficulty, exact-text-v1. Check results follow case order.
* Optional `offline_repeat` simulates environment failure on that one-based
  repeat for **every** arm of the task. Do not use it to encode an answer.
* Define 1–32 `[[interventions]]` with unique IDs, a version, a discovery
  category and a nonempty ordered list of distinct operations. Available
  operations are Unicode `lowercase`, `uppercase` and `collapse_spaces`,
  which joins whitespace-separated words with a single ASCII space.
  The adapter strips surrounding whitespace before any policy.
* `[baseline]` and 1–8 `[[conditions]]` each have a unique ID and a
  `max_steps` cap in [1, 10000]. The baseline has no applications.
  Other arms list 1–8 distinct interventions in `apply`, in execution order.
  Use `mode = "discoverable"` for an exact category match or
  `mode = "explicit"` to bypass that selector. Set `budget_design = "unequal"`
  at the top level if and only if a cap differs. The default is `"equal"`.
  The complete schedule is limited to 10,000 trials.

### Component ablation

To compare a bundle with one component removed, add the following tables
to the example. Both arms are compared to vanilla. The difference between
those two contrasts is not itself a tested ablation effect.

```toml
[[interventions]]
id = "style"
version = "1"
category = "label"
operations = ["collapse_spaces", "lowercase"]

[[conditions]]
id = "full-style"
max_steps = 12
apply = [{ intervention = "style", mode = "explicit" }]

[[conditions]]
id = "without-case-change"
max_steps = 12
apply = [{ intervention = "style", mode = "explicit", omit = ["lowercase"] }]
```

An omission must be a proper subset of the declared operations. Omit the
entire application to remove a policy from a combination. To compare with
no policies, use the baseline. Intervention versions are author-supplied.
The manifest also records content fingerprints.

## Repository tasks and later tiers (design only)

The next task format should use a distinct version and split the public task
from a trusted evaluator bundle. Bind both digests, a commit and tree identity,
provenance, rights, a pinned environment image and dependency locks into the
manifest. Public data includes instructions, explicit acceptance criteria,
difficulty, tier, tools, resource requirements, network policy, wall and
verification timeouts. Keep regression and acceptance suites, evaluation
configuration and reference patches in the evaluator bundle. Verify the oracle
and at least one broken candidate in clean workers before admission.

| Tier | Unit of work | Additional controls to record |
| --- | --- | --- |
| 1 | Isolated bug fix or focused change | Minimal pinned tree, target and regression checks |
| 2 | Multi-file feature | Interface contracts and integration boundaries |
| 3 | Integration | Service images, seeded data, API contracts and egress |
| 4 | Migration or refactor | Compatibility, performance tolerances and upgrade paths |
| 5 | Application from requirements | Staged acceptance criteria and environment lifecycle |
| 6 | Multi-session project evolution | Per-condition state lineage, sealed requirements and persistent regressions |

For tier 6, allocate a separate lineage per run, project, condition and replicate.
Link every session to its own previous snapshot digest. Publish only the next
common requirement after the session boundary. Freeze identical external
dependencies and keep solution history, future requirements and other
conditions' state inaccessible. Define continuation after a failed session
before running. Report attrition and compare whole trajectories.
