# Evaluation infrastructure and evidence

Desk review on **2026-12-18**. All links below were accessed on that date. The
observations describe the linked papers or upstream documentation at review time.
They are not independent reproductions. No external benchmark code, models or
sandboxes were run. Recheck versions, terms and trace schemas at integration time.

## Verified observations and implications

| Source and observation | PairedBench recommendation |
| --- | --- |
| [SWE-bench harness](https://www.swebench.com/SWE-bench/reference/harness/) evaluates patches in Docker. [OpenAI's Verified retrospective](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) describes fail-to-pass and pass-to-pass tests and expert curation of 500 items. A later audit found over-specific tests in a **selected** subset of hard problems and evidence of contamination. | Keep acceptance and regression checks separate. Exercise multiple valid solutions, broken solutions and a no-op. Avoid extrapolating audit percentages to the whole suite. Freeze private holdouts and record exposure risks even for internal Git history. |
| [Terminal-Bench 2](https://www.tbench.ai/news/announcement-2-0) uses Harbor and human and model-assisted review. [2.1 errata](https://www.tbench.ai/news/terminal-bench-2-1) include insufficient resource budgets. | Version task revisions, resource caps and verifier fixes together. Re-run both arms after a correction. |
| [Harbor](https://github.com/harbor-framework/harbor) supports multiple runtimes and execution providers. Its [task layout](https://docs.harborframework.com/tasks/overview) separates instructions, environments, solutions and tests. [Separate verification](https://docs.harborframework.com/tasks/separate-verifier) transfers artifacts and filters archives. Omitting both mode and verifier environment still selects shared verification. | First integration candidate for repository tasks. Explicitly require separate mode, review the provider's actual network policy and constrain artifacts further. Test that an untrusted submission cannot write scores. |
| [SkillsBench](https://arxiv.org/abs/2602.12670) compares matched curated-skill and no-skill runs across domains using deterministic verifiers. [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) pairs skills with pinned repositories and measures per-requirement changes with and without each skill. The paper describes one execution per arm per configuration and requirement. | Paired skill comparisons already exist. Preserve negative effects, task heterogeneity and distinguish between-task variation from repeat noise. A skill-selected task mix may overstate utility in ordinary work. |
| [Skilljack Evals](https://github.com/olaservo/skilljack-evals) uses paired controls, fresh workspaces, runner-specific invocation signals, optional diagnostic judges and prompt nudges. | Treat the nudge as an intervention. File reads, explicit invocations and adherence answer different questions. Disable outcome caching for independent repeats. |
| [RELAI Agent Eval Loop](https://github.com/relai-ai/agent-eval-loop) builds evals from work sessions and traces and includes code checks and judge feedback. A [different project of the same name](https://github.com/ivaylogb/agent-eval-loop) uses simulation and calibrated evaluation to improve prompts. | Mine project history for candidate tasks, then separate development, judge calibration and locked evaluation sets. Keep subjective ratings distinct from executable evidence. |
| [Inspect AI](https://inspect.aisi.org.uk/) separates datasets, solvers and scorers. It has [evaluation logs](https://inspect.aisi.org.uk/eval-logs.html) and [sharding and concurrency](https://inspect.aisi.org.uk/running.html). | Evaluate a log importer and scorer bridge for model-based studies. Verify task identity, sample failures, retries and tool traces before accepting an imported pair. |
| [OpenAI Evals](https://github.com/openai/evals) is an open-source evaluation framework and registry. The [hosted migration guide](https://developers.openai.com/api/docs/guides/evals) records the API and dashboard shutdown on 2026-11-30. [OpenAI's skill evaluation guide](https://developers.openai.com/blog/eval-skills) combines outcome checks with process observations. | Keep cases, graders and reports portable. No dependency on hosted Evals. |
| [METR time horizons](https://metr.org/time-horizons/) relate agent completion probabilities to human expert task duration. [Miller](https://arxiv.org/abs/2411.00640) and the [accompanying overview](https://www.anthropic.com/research/statistical-approach-to-model-evals) discuss paired differences and power. [SciPy bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) supports resampling shared indices. | Calibrate future difficulty with measured human effort. Preserve pair identity and resample independent clusters. Multiple sessions on one evolving project are dependent. |

## Runtime and telemetry review

* [Codex CLI](https://developers.openai.com/codex/noninteractive/) supports
  `exec --json`, sandbox selection and turn usage events with input, cached input,
  output and reasoning output tokens. Trusting a project can enable project-defined
  MCP servers. The [SDK](https://developers.openai.com/codex/sdk/) exposes thread
  control. **Recommendation** — start with a pinned CLI and isolated config,
  capture turn IDs, errors and usage, test against recorded events before spending.
  No assumption that a turn contains an authoritative price.
* [Claude Code](https://code.claude.com/docs/en/headless) supports print mode and
  structured streams. Bare mode skips discovery including skills and hooks.
  Project settings in unattended runs deserve particular review. The
  [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/cost-tracking)
  describes cost estimates, caching, multi-step and parallel tool accounting.
  **Recommendation** — control discovery identically across arms, deduplicate
  message usage and label client prices as estimates.
* [OpenCode CLI](https://opencode.ai/docs/cli/) documents a shared background
  service and standalone operation. The [SDK](https://opencode.ai/docs/build/sdk/)
  supports sessions and streamed events. [Console inference](https://opencode.ai/docs/console/api/inference/)
  documents charges, estimates and absent prices. **Recommendation** — isolate
  service state and home directories. Console fields cannot be assumed present
  in every runtime or third-party provider event.
* The [Agent Skills specification](https://agentskills.io/specification)
  defines a directory with YAML frontmatter in `SKILL.md`, optional scripts
  and resources, and progressive disclosure. **Recommendation** — hash a
  canonical file inventory including referenced resources, reject unsafe links,
  and log installation, discovery, reads and evidence of use independently.
  Metadata alone cannot demonstrate adherence.

## Isolation, dependency and licensing review

[Docker's security overview](https://docs.docker.com/engine/security/) describes
namespaces, capabilities and daemon exposure. [gVisor](https://gvisor.dev/docs/architecture_guide/security/)
reduces direct host kernel exposure. [Firecracker's production guidance](https://github.com/firecracker-microvm/firecracker/blob/main/docs/prod-host-setup.md)
addresses KVM, patching and process confinement. **Recommendation** — compare
provider-enforced isolation on a disposable worker, including egress, mounts,
secrets, storage, process limits and teardown. A Docker image digest is useful
provenance and gives no assurance that a workload is safe.

Upstream repositories identify [Harbor](https://github.com/harbor-framework/harbor),
[Terminal-Bench 1](https://github.com/harbor-framework/terminal-bench-1),
[SkillsBench](https://github.com/benchflow-ai/skillsbench) and
[RELAI](https://github.com/relai-ai/agent-eval-loop) as Apache-2.0.
[SWE-bench](https://github.com/SWE-bench/SWE-bench),
[SWE-Skills-Bench](https://github.com/ControllableModel/SWE-Skills-Bench),
[Skilljack](https://github.com/olaservo/skilljack-evals),
[Inspect](https://github.com/UKGovernmentBEIS/inspect_ai) and
[OpenAI Evals](https://github.com/openai/evals) indicate MIT.
These code licences are plausible candidates for reuse with the project's
Apache-2.0 terms subject to notice, attribution and change obligations.
No third-party benchmark material is bundled. Dataset terms, individual
repositories, skill files, model terms, image layers and redistribution rights
require separate revision-specific review. Unverified rights block redistribution.

## Assumptions and decision

We expect serial local runs to be sufficient to validate the paired design.
The cost of supporting another executor, its isolation guarantees and the
fidelity of cross-runtime telemetry remain unmeasured. Adopt a small local
control layer, evaluate Harbor for execution and Inspect for exchange, and
defer commitment until a conformance test can replay the same tasks and
recover the same match keys and failures. The research opportunity is to
track **when** an intervention stops helping under model changes, with auditable
budgets, missing observations, state lineage and multiple interventions.
This is a proposed use case, not a claim of novelty or demonstrated benefit.
