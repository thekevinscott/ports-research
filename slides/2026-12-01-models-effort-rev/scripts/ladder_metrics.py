"""Join cached ladder pickles onto a runs CSV: ladder_ref_ratio, ladder_rungs_completed, ladder_total_ms per run.

Formulas copied from notebook-v1 analysis/notebook/src/Codebase.py (ladder_ref_ratio,
ladder_rungs_completed, ladder_total_ms), except that ladder_ref_ratio is taken only over the rungs the
reference finishes in every pickle for that direction: a rung the reference crashes on is not a speed result.
A run with no pickle or a LoadError pickle gets empty cells.

    uv run --script scripts/ladder_metrics.py public/tests-configuration-runs.csv public/tests-configuration-ladder.csv
"""

import csv
import pickle
import statistics
import sys
from pathlib import Path

LADDER = Path.home() / ".cache" / "ports" / "analysis" / "codebases" / "exercise-api" / "ladder"
KEEP = ["run_id", "model", "effort", "condition", "direction"]


def add_ms(entry: dict) -> float:
    return entry["add_ns"]["median"] / 1e6


def load(run_id: str) -> dict | None:
    path = LADDER / f"{run_id}.pkl"
    return pickle.loads(path.read_bytes()) if path.exists() else None


def key(entry: dict) -> tuple[str, int]:
    return entry["rung"], entry["input_len"]


def reference_rungs(rows: list[dict]) -> dict[str, set]:
    """Per direction, the rungs the reference finished in every pickle."""
    rungs: dict[str, set] = {}
    for row in rows:
        result = load(row["run_id"])
        if result and result.get("timings") and result.get("reference_timings"):
            finished = {key(e) for e in result["reference_timings"]}
            rungs[row["direction"]] = rungs.get(row["direction"], finished) & finished
    return rungs


def metrics(run_id: str, rungs: set) -> dict[str, str]:
    result = load(run_id)
    timings = result and result.get("timings")
    if not timings:
        return {}
    target = [add_ms(e) for e in timings if key(e) in rungs]
    reference = [add_ms(e) for e in result.get("reference_timings") or [] if key(e) in rungs]
    return {
        "ladder_ref_ratio": f"{statistics.median(target) / statistics.median(reference):.4f}" if target and reference else "",
        "ladder_rungs_completed": str(len(timings)),
        "ladder_total_ms": f"{sum(add_ms(e) for e in timings):.1f}",
    }


def main(source: str, output: str) -> None:
    rows = list(csv.DictReader(open(source)))
    rungs = reference_rungs(rows)
    for direction, finished in sorted(rungs.items()):
        print(f"{direction}: ratio over {len(finished)} rungs the reference always finishes")
    fields = [k for k in KEEP if k in rows[0]] + ["ladder_ref_ratio", "ladder_rungs_completed", "ladder_total_ms"]
    with open(output, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            out = {k: row[k] for k in fields if k in row}
            out.update(metrics(row["run_id"], rungs.get(row["direction"], set())))
            writer.writerow(out)
    timed = sum(1 for r in csv.DictReader(open(output)) if r["ladder_ref_ratio"])
    print(f"{output}: {len(rows)} runs, {timed} with ladder timings")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
