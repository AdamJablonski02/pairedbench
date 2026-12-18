"""Independent reference check. SciPy is only required by the reference group."""

from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from scipy.stats import sem

from pairedbench.analysis import report
from pairedbench.config import load_experiment
from pairedbench.engine import start


def main() -> None:
    # Per-task expected changes from the six fixture specifications, in percentage points.
    reference = {
        "natural": [100, -100, 0, 0, 0, 0],
        "forced": [100, -100, 0, 0, 0, -100],
        "combined": [100, -100, 0, 100, 0, 0],
    }
    with TemporaryDirectory() as folder:
        comparisons = report(
            start(Path(folder) / "reference.sqlite3", load_experiment())
        ).comparisons
    if set(reference) != {c.intervention for c in comparisons}:
        raise ValueError("fixture conditions changed")
    for comparison in comparisons:
        observed = comparison.task_standard_error_pp
        expected = float(sem(reference[comparison.intervention]))
        if observed is None or not isclose(observed, expected, rel_tol=1e-12):
            raise ValueError(f"{comparison.intervention} SE {observed} differs from {expected}")
        print(f"{comparison.intervention} agrees with scipy.stats.sem ({expected:.6f} pp)")


if __name__ == "__main__":
    main()
