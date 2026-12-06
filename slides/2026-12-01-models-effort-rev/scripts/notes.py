"""Notes for the deck: findings kept out of the charted measures, built from the same CSVs and ladder cache.

    python3 -I scripts/notes.py public/notes.json
"""

import csv
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

LADDER = Path.home() / ".cache" / "ports" / "analysis" / "codebases" / "exercise-api" / "ladder"
NAMES = {"python→javascript": "Python → TypeScript", "javascript→python": "TypeScript → Python"}


def key(entry: dict) -> tuple[str, int]:
    return entry["rung"], entry["input_len"]


def beyond_reference(ladder: list[dict]) -> dict:
    timed = [r for r in ladder if r["ladder_ref_ratio"]]
    ports, rungs, errors, models, totals = Counter(), Counter(), Counter(), Counter(), Counter()
    for r in timed:
        result = pickle.loads((LADDER / f"{r['run_id']}.pkl").read_bytes())
        extra = {key(t) for t in result["timings"]} - {key(t) for t in result["reference_timings"]}
        for d in result.get("disagreements") or []:
            if not d["reference"]["ok"]:
                errors[(r["direction"], d["case"]["rung"], len(d["case"]["input"]), d["reference"]["error_type"])] = 1
        for rung in extra:
            rungs[(r["direction"], *rung)] += 1
        totals[r["direction"]] += 1
        ports[r["direction"]] += bool(extra)
        models[(r["direction"], r["model"], "total")] += 1
        models[(r["direction"], r["model"], "beyond")] += bool(extra)
    error = {k[:3]: k[3] for k in errors}
    directions = sorted(totals)
    return {
        "id": "beyond-reference",
        "title": "Some ports finish inputs the reference crashes on",
        "date": "2026-12-04",
        "summary": "Python → TypeScript: " + f"{ports['python→javascript']} of {totals['python→javascript']} ports. TypeScript → Python: {ports['javascript→python']} of {totals['javascript→python']}. These rungs are left out of the speed ratio.",
        "findings": [
            "The speed ladder feeds each grammar inputs of growing length. The handwritten reference crashes on the longest ones: Python with RecursionError or MemoryError, TypeScript with RangeError (call stack exceeded).",
            "A port that finishes such a rung has a timing the reference has none to compare with. The speed ratio uses only the rungs the reference finishes in every timing result, so these do not count toward speed.",
            "Finishing means the port returned a result in time. This note does not check that result against anything.",
        ],
        "tables": [
            {
                "title": "Rungs the reference crashes on: ports that finish each",
                "columns": ["direction", "rung", "input length", "reference error", "ports that finish", "timed ports"],
                "rows": [[NAMES[d], rung, length, error.get((d, rung, length), ""), n, totals[d]] for (d, rung, length), n in sorted(rungs.items())],
            },
            {
                "title": "Ports that finish at least one such rung, by model",
                "columns": ["direction", "model", "ports", "timed ports"],
                "rows": [[NAMES[d], m, models[(d, m, "beyond")], models[(d, m, "total")]] for d in directions for m in sorted({k[1] for k in models if k[0] == d})],
            },
        ],
    }


def main(output: str) -> None:
    public = Path(output).parent
    ladder = list(csv.DictReader((public / "models-effort-ladder.csv").open()))
    notes = [beyond_reference(ladder)]
    Path(output).write_text(json.dumps(notes, indent=1, ensure_ascii=False))
    print(f"wrote {len(notes)} notes to {output}")


if __name__ == "__main__":
    main(sys.argv[1])
