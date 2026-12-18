"""Plain text views of the same records emitted as JSON."""

from .analysis import ComparisonResult, Effect, Report
from .metrics import ArmSummary, Cost, Total
from .storage import Run

NOTICE = "PairedBench | Synthetic development fixtures only"


def rate(value: float | None) -> str:
    return "unknown" if value is None else f"{100 * value:.1f}%"


def points(value: float | None) -> str:
    return "unknown" if value is None else f"{value:+.2f} pp"


def effect(value: Effect) -> str:
    return (
        f"{rate(value.baseline_rate)} -> {rate(value.intervention_rate)}  "
        f"({points(value.difference_pp)})"
    )


def measured(value: Total | Cost, trials: int) -> str:
    amount = value.total if isinstance(value, Total) else value.usd
    return f"{amount if amount is not None else 'unknown'} [{value.observed}/{trials}]"


def resources(arm: ArmSummary) -> list[str]:
    duration = arm.duration_ns.total
    time = "unknown" if duration is None else f"{duration / 1_000_000:.3f} ms"
    failures = ", ".join(f"{name}={count}" for name, count in arm.failures.items()) or "none"
    policies = " then ".join(
        f"{app.intervention} ({app.mode})"
        + (f" omitting {', '.join(app.omit)}" if app.omit else "")
        for app in arm.applications
    )
    return [
        f"  {arm.condition}  limit {arm.max_steps} steps  |  "
        f"{arm.successes} passed, {arm.valid} valid, {arm.invalid} invalid  |  {time} total",
        f"    Policies  {policies or 'none'}",
        f"    Failures  {failures}",
        f"    Steps {measured(arm.steps, arm.trials)}  |  "
        f"tokens in {measured(arm.input_tokens, arm.trials)}, "
        f"cached {measured(arm.cached_input_tokens, arm.trials)}, "
        f"out {measured(arm.output_tokens, arm.trials)}, "
        f"reasoning {measured(arm.reasoning_tokens, arm.trials)}",
        f"    USD estimated {measured(arm.estimated_cost, arm.trials)}, "
        f"charged {measured(arm.charged_cost, arm.trials)}",
    ]


def contrast(result: ComparisonResult, detailed: bool) -> list[str]:
    lower, upper = result.missing_outcome_bounds_pp
    se = result.task_standard_error_pp
    uncertainty = "unknown" if se is None else f"{se:.2f} pp"
    lines = [
        "",
        f"{result.baseline} -> {result.intervention}  |  {result.budget_design} step limits",
        f"  Task-weighted success  {effect(result.effect)}  |  {result.matched_tasks} matched tasks",
        f"  {result.matched_pairs} pairs  |  {result.wins} wins, {result.losses} losses, "
        f"{result.ties} ties  |  {result.invalid_pairs} invalid, {result.pending_pairs} pending",
        f"  Descriptive task SE {uncertainty}  |  "
        f"full-schedule missing-outcome bounds [{lower:+.2f}, {upper:+.2f}] pp",
    ]
    if detailed:
        for group in result.categories:
            lines.append(
                f"  Category {group.category}  {effect(group.effect)}  "
                f"({group.matched_tasks}/{group.tasks} tasks)"
            )
            for row in result.tasks:
                if row.category == group.category:
                    lines.append(f"    {row.task:<20} {effect(row.effect)}  {row.pairs} pairs")
    return lines


def render_report(report: Report, *, detailed: bool) -> str:
    lines = [
        NOTICE,
        f"{report.experiment}  |  run {report.run_id}  |  "
        f"{'complete' if report.complete else 'partial'}",
        f"{report.tasks} tasks, {report.repeats} repeats, "
        f"{report.recorded_trials}/{report.planned_trials} trials  |  "
        f"{report.valid} valid, {report.invalid} invalid",
        "",
        "All recorded attempts [observed/trials]",
    ]
    for arm in report.conditions:
        lines.extend(resources(arm))
    for comparison in report.comparisons:
        lines.extend(contrast(comparison, detailed))
    warnings = dict.fromkeys(w for result in report.comparisons for w in result.warnings)
    lines.extend(["", "Interpretation", *(f"  {warning}" for warning in warnings)])
    return "\n".join(lines)


def render_inspection(run: Run) -> str:
    manifest = run.manifest
    exp = manifest.experiment
    return "\n".join(
        [
            NOTICE,
            f"{exp.id}  |  run {manifest.run_id}  |  {manifest.created_at.isoformat()}",
            f"Experiment SHA-256  {manifest.experiment_sha256}",
            f"Schedule SHA-256    {manifest.schedule_sha256}",
            f"Seed {exp.seed}  |  {exp.repeats} repeats  |  "
            f"{len(run.results)}/{exp.trial_count} trials",
            f"Baseline {exp.baseline.id}  |  Conditions {', '.join(c.id for c in exp.conditions)}",
            "",
            "Trial   Task                 Repeat  Condition          Outcome",
            *(
                f"{r.trial.position:>5}   {r.trial.task:<20} {r.trial.repeat:>6}  "
                f"{r.trial.condition:<17}  {r.status}"
                for r in run.results
            ),
        ]
    )
