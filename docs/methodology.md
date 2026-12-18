# How to interpret a PairedBench comparison

## Question and scope

V1 measures how a specified assignment changes **binary task success** on a
fixed, synthetic suite. Every case, including regressions, must pass. A trial is
one scheduled execution for one task, repeat and condition. A pair joins the
baseline and a single intervention on the same task and repeat within one run.
Each intervention gets its own comparison and may have different matched controls.

The fixture agent transforms strings and ignores the natural-language instruction.
There is no language model. These cases were chosen to exercise the evaluator and
cannot support claims about the effectiveness of real skills, agents or models.

## Controls and allocation

The experiment has one suite, runtime version, set of inputs, evaluation rule,
repeat count and ordering seed. Configuration rejects unknown fields, a treated
baseline, ambiguous IDs, missing references, empty ablations and undeclared budget
differences. Individual arms set the ordered application list, mode, omitted
components and step cap. A step is one operation on one input, including the
initial trim. Equal caps ask how assignment changes success under a common
ceiling. Realized work can still differ. An unequal cap changes the question
to the difference between two policy-and-budget packages. Reports flag this
per comparison. A bundle contrast alone cannot identify its individual effects.

Each repeat orders tasks by SHA-256 of `seed|task|zero_based_repeat|task_id`.
Within each task, arms start sorted by SHA-256 of `seed|arm|task_id|arm_id`.
Rotate left by the zero-based repeat modulo arm count. Trial positions and
reported repeats start at one. With `a` arms and `q * a + r` repeats, where
`0 <= r < a`, each position within a task sees `r` arms exactly `q + 1` times
and every other arm `q` times. With fewer repeats than arms, each arm
occupies a different position on every repeat. Rotation does not balance all
carryover effects. The scheduler uses fresh requests and agents, no output cache
and no cross-trial memory. The seed controls order only. Real inference can vary
even under identical seeds and model settings.

## Intervention evidence

The primary contrast uses the **assigned** condition even when a policy is ignored.
Conditioning on successful activation could introduce post-treatment selection.

| Field | Direct evidence in the synthetic adapter |
| --- | --- |
| Installed | The policy was supplied to the adapter in a fresh request. |
| Discovered | The category selector matched in discoverable mode. Explicit mode bypasses selection, so discovery is unknown. |
| Loaded | The adapter selected the policy's effective operations for execution. |
| Followed | All selected operations were executed across inputs. A completed unselected policy records false. An interrupted sequence leaves adherence unknown. |
| Improvement | Derived separately from verified paired outcomes. Applying a policy can cause regressions. |

An absent event supplies no evidence. Real adapters must define a versioned
mapping from observable traces to these fields. Reading a file does not establish
compliance. An optional future judge needs a frozen rubric, model snapshot,
calibration set, inter-rater agreement and blinded review of disagreements.
Report its score independently from executable checks.

## Failure and missing-data policy

| Recorded status | Counts as valid | Binary outcome |
| --- | --- | --- |
| `passed` | yes | 1 |
| `failed` (answer check failed) | yes | 0 |
| `agent_error`, `budget_exhausted` | yes | 0 under the assigned policy |
| `invalid_task`, `infrastructure_error`, `provider_error`, `verifier_error` | no | missing |

The example exercises the first two statuses and an injected infrastructure
outage. Budget exhaustion is executable by reducing a step limit. Other classified
errors are tested through the adapter boundary. Unexpected engine exceptions
stop the run and preserve the committed prefix. A verifier crash differs from
a valid negative verdict. No automatic retries or replacement observations.

Per-arm resource and status totals include all recorded attempts. For each
contrast a missing arm makes the pair pending. Two recorded arms with either
outcome invalid make the pair invalid. Only two valid outcomes enter the
matched estimator. A task with zero matches is shown and excluded from its
denominator. With no matched tasks the rates and difference are null.
Complete-case estimates can be biased by informative outages, task invalidity
or early termination. Reassess invalid tasks across **all** arms before a
confirmatory analysis and publish exclusions with reasons.

## Estimand and arithmetic

Let `P_t` be the valid matched repeats of task `t` and `T` the tasks with
at least one such repeat. For binary outcomes `B` and `I`, the report uses

```text
b_t = mean(B_tr for r in P_t)
i_t = mean(I_tr for r in P_t)
d_t = 100 (i_t - b_t)
baseline_rate     = mean(b_t for t in T)
intervention_rate = mean(i_t for t in T)
difference_pp     = mean(d_t for t in T)
```

JSON rates are fractions. Differences are signed percentage points, intervention
minus baseline. Categories use the same equal-task weighting within each category.
The overall mean weights tasks equally across the suite. Wins are matched
`(B=0, I=1)`, losses `(1,0)` and ties `(0,0)` or `(1,1)`. These are **pair counts**.
For example, a task with one win and another with three losses give a mean
change of zero percentage points despite unequal pair counts.

### Uncertainty and sensitivity

* For at least two represented tasks, the descriptive standard error in percentage
  points is the sample standard deviation of the task differences divided by
  `sqrt(len(T))`. Repeating one task does not increase the number of independent
  tasks. The formula has an inferential interpretation only under appropriate
  sampling and independent-task assumptions. Common repositories, task templates,
  providers and sessions can violate independence. A zero spread on fixtures
  provides no evidence of equivalence.
* The missing-outcome bounds target the **full scheduled** change. Keep every
  known binary outcome. For the lower bound give unknown interventions zero
  and unknown controls one. Reverse the assignments for the upper bound.
  Average over all planned pairs, which weights tasks equally because the repeat
  count is constant. These hypothetical extremes assume binary outcomes can
  be defined even for invalid trials. They quantify sensitivity to missing data.
  They are not confidence limits and need not contain the complete-case estimate.
* A curated deterministic suite supplies neither a random task sample nor
  stochastic replicates. V1 therefore reports no confidence intervals, p-values,
  equivalence verdicts or significance decisions. Synthetic timings are host
  diagnostics only.

## Resource measurements

UTC records the start. A monotonic nanosecond clock spans request preparation,
execution and verification or failure handling. It excludes scheduling, SQLite
and reporting. Token categories use separate sums and coverage counts. Never
add cached input or reasoning to other totals without a provider-specific
definition of overlap. Estimated and charged USD amounts use separate decimal
totals. Only observed values contribute. Zero observed values yield a null
total. A measured zero remains zero. No token counts or prices are imputed
for the text fixture.

## Before making real-world claims

1. Preregister the sampling frame, repository clusters, eligibility, primary
   endpoint, budget, hypotheses, minimum practical difference and stopping rule.
   Stratify by language, category and difficulty. Preserve confidential holdouts,
   reference solutions, negative controls and independent reviewer sign-off.
2. Pilot task-level discordance, between-repository dependence, within-task
   variability and attrition. For independent task differences with pilot SD
   `s`, a rough normal planning approximation is
   `n = ((z_(1-alpha/2) + z_power) s / delta)^2`. Simulate the actual clustered
   design and missingness before fixing sample size. Choose new tasks versus
   additional repeats according to the source of variance.
3. Use an exact McNemar test for a single matched binary pair per independent
   unit when appropriate. For repeats or shared repositories, plan a cluster
   bootstrap preserving arms and repeats, a design-valid randomization test
   or a hierarchical model. Check interval coverage in simulation. Adjust
   prespecified families of contrasts, for example with Holm's procedure.
4. Compare a confidence interval with the practical threshold. Evidence of
   equivalence requires prespecified margins and an appropriate equivalence
   test. A non-significant result alone is inconclusive. Report sensitivity to
   invalidity, provider drift, execution order, interventions and cost assumptions.
5. For model upgrades estimate the change in the paired intervention effect
   on the same tasks across snapshots, blocking on runtime and calendar time.
   For longitudinal studies assign entire trajectories, keep state separate,
   and resample independent projects. Sessions inherit previous decisions.

See the [research review](research/landscape.md) for sources and caveats.
