"""Kevin's questions about the charted ports, answered from the same CSVs, ladder cache and run folders.

    python3 -I scripts/questions.py --experiments .../experiments --output public/questions.json
"""

import argparse
import csv
import json
import pickle
import statistics
from collections import Counter
from pathlib import Path

LADDER = Path.home() / ".cache" / "ports" / "analysis" / "codebases" / "exercise-api" / "ladder"
EXCLUDED_DIRS = {"node_modules", "__pycache__", ".venv", ".pytest_cache", "dist", "dev-deps", "tests", "test", "builder", "dev"}
SOURCE_SUFFIXES = {".ts", ".js", ".mjs", ".py"}
LOC_THRESHOLD = 3000
SLOW_THRESHOLD = 3.8


def run_dirs(experiments: Path) -> dict[str, Path]:
    return {path.name: path for path in experiments.glob("*/runs/*") if path.is_dir()}


def source_files(port: Path):
    for path in port.rglob("*"):
        relative = path.relative_to(port)
        if path.is_file() and path.suffix in SOURCE_SUFFIXES and not EXCLUDED_DIRS & set(relative.parts[:-1]):
            yield relative, sum(1 for line in path.read_text(errors="ignore").splitlines() if line.strip())


def is_test_file(name: str) -> bool:
    return "_test." in name or ".test." in name or name.startswith("test_")


def duplicate_trees(files: list) -> tuple[str, str, int] | None:
    """Two top-level folders holding the same relative file paths: a second copy of the library."""
    by_top: dict[str, set] = {}
    for relative, _ in files:
        if len(relative.parts) > 1:
            by_top.setdefault(relative.parts[0], set()).add(Path(*relative.parts[1:]))
    tops = sorted(by_top, key=lambda top: -len(by_top[top]))
    for i, a in enumerate(tops):
        for b in tops[i + 1:]:
            shared = len(by_top[a] & by_top[b])
            if shared >= 10:
                return a, b, shared
    return None


def port_shape(port: Path) -> dict:
    files = list(source_files(port))
    total = sum(lines for _, lines in files)
    tests = sum(lines for relative, lines in files if is_test_file(relative.name))
    biggest = sorted(files, key=lambda item: -item[1])[:5]
    return {
        "lines": total,
        "test_lines": tests,
        "duplicate": duplicate_trees(files),
        "biggest": [f"{relative} ({lines})" for relative, lines in biggest],
    }


def big_ports(runs: list[dict], dirs: dict[str, Path], reference: dict) -> dict:
    shapes = {r["run_id"]: port_shape(dirs[r["run_id"]] / "ported_implementation") for r in runs}
    big = sorted((r for r in runs if float(r["loc"]) > LOC_THRESHOLD), key=lambda r: -float(r["loc"]))
    with_tests = sum(1 for s in shapes.values() if s["test_lines"])
    duplicated = [r for r in runs if shapes[r["run_id"]]["duplicate"]]
    test_share = lambda run_id: round(100 * shapes[run_id]["test_lines"] / shapes[run_id]["lines"]) if shapes[run_id]["lines"] else 0
    return {
        "id": "big-ports",
        "answer": f"{len(big)} ports, all Python → TypeScript. Colocated test files are {min(test_share(r['run_id']) for r in big)}-{max(test_share(r['run_id']) for r in big)}% of their lines, and {sum(1 for r in big if shapes[r['run_id']]['duplicate'])} holds a second copy of the library.",
        "question": "The ports that are over 3k LOC - what the hell is going on in those?",
        "asked": "2026-12-04",
        "findings": [
            f"{len(big)} of {len(runs)} ports are over {LOC_THRESHOLD:,} lines of code. "
            f"Reference: {reference['python→javascript']['loc']:,} lines in TypeScript, {reference['javascript→python']['loc']:,} in Python.",
            "Directions: " + ", ".join(f"{d} {n}" for d, n in Counter(r["direction"] for r in big).most_common()) + ".",
            "Lines of code counts colocated test files (rules_builder_test.ts and the like); only tests/ folders are left out. Same as the original deck.",
            f"Across all {len(runs)} ports, {with_tests} carry colocated test files.",
            f"{len(duplicated)} ports hold a second copy of the library in another top-level folder.",
        ],
        "tables": [
            {
                "title": f"Ports over {LOC_THRESHOLD:,} lines",
                "columns": ["run", "model", "effort", "direction", "lines of code", "files", "test-file share", "second copy", "biggest files (non-blank lines)"],
                "rows": [
                    [r["run_id"], r["model"], r["effort"], r["direction"], r["loc"], r["file_count"], f"{test_share(r['run_id'])}%",
                     " + ".join(shapes[r["run_id"]]["duplicate"][:2]) + f" ({shapes[r['run_id']]['duplicate'][2]} shared files)" if shapes[r["run_id"]]["duplicate"] else "",
                     "; ".join(shapes[r["run_id"]]["biggest"])]
                    for r in big
                ],
            },
            {
                "title": "Ports with a second copy of the library",
                "columns": ["run", "model", "effort", "direction", "lines of code", "folders", "shared files"],
                "rows": [[r["run_id"], r["model"], r["effort"], r["direction"], r["loc"], " + ".join(shapes[r["run_id"]]["duplicate"][:2]), shapes[r["run_id"]]["duplicate"][2]] for r in duplicated],
            },
            {
                "title": "Test-file share of lines, by model (median across ports)",
                "columns": ["model", "ports", "with colocated tests", "median test-file share"],
                "rows": [
                    [model, len(ids), sum(1 for i in ids if shapes[i]["test_lines"]), f"{sorted(test_share(i) for i in ids)[len(ids) // 2]}%"]
                    for model, ids in sorted(group(runs, "model").items())
                ],
            },
        ],
    }


def group(runs: list[dict], key: str) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for r in runs:
        groups.setdefault(r[key], []).append(r["run_id"])
    return groups


def rung_ratios(run_id: str) -> list[tuple]:
    result = pickle.loads((LADDER / f"{run_id}.pkl").read_bytes())
    reference = {(t["rung"], t["input_len"]): t for t in result.get("reference_timings") or []}
    rows = []
    for t in result.get("timings") or []:
        ref = reference.get((t["rung"], t["input_len"]))
        rows.append((t["rung"], t["input_len"], ref and t["construct_ns"]["median"] / ref["construct_ns"]["median"], ref and t["add_ns"]["median"] / ref["add_ns"]["median"]))
    return rows


def shared_rung_ratio(run_id: str) -> float:
    """The ladder ratio over only the rungs the reference also finished."""
    result = pickle.loads((LADDER / f"{run_id}.pkl").read_bytes())
    reference = {(t["rung"], t["input_len"]): t["add_ns"]["median"] for t in result["reference_timings"]}
    target = {(t["rung"], t["input_len"]): t["add_ns"]["median"] for t in result["timings"]}
    shared = reference.keys() & target.keys()
    return statistics.median(target[k] for k in shared) / statistics.median(reference[k] for k in shared)


def slow_python(ladder: list[dict]) -> dict:
    timed = [r for r in ladder if r["direction"].endswith("python") and r["ladder_ref_ratio"]]
    slow = sorted((r for r in timed if float(r["ladder_ref_ratio"]) > SLOW_THRESHOLD), key=lambda r: -float(r["ladder_ref_ratio"]))
    shared = {r["run_id"]: shared_rung_ratio(r["run_id"]) for r in timed}
    rung_counts = {r["run_id"]: (len(rung_ratios(r["run_id"])), sum(1 for row in rung_ratios(r["run_id"]) if row[3] is not None)) for r in slow}
    fmt = lambda v: "" if v is None else f"{v:.1f}"
    tables = [
        {
            "title": f"Python ports over {SLOW_THRESHOLD}x the reference",
            "columns": ["run", "model", "effort", "ladder ratio (charted)", "rungs the port finished", "of those, rungs the reference finished", "ratio on shared rungs only"],
            "rows": [[r["run_id"], r["model"], r["effort"], r["ladder_ref_ratio"], *rung_counts[r["run_id"]], f"{shared[r['run_id']]:.2f}"] for r in slow],
        },
        {
            "title": "All timed Python ports: how many clear each threshold",
            "columns": ["ratio", "charted", "shared rungs only"],
            "rows": [[f"over {t}x", sum(1 for r in timed if float(r["ladder_ref_ratio"]) > t), sum(1 for v in shared.values() if v > t)] for t in (1.5, 2, 3, SLOW_THRESHOLD)],
        },
    ]
    for r in slow:
        tables.append({
            "title": f"{r['run_id']} ({r['model']} {r['effort']}): each rung, x reference (blank: the reference did not finish it)",
            "columns": ["rung", "input length", "construct", "add"],
            "rows": [[rung, length, fmt(c), fmt(a)] for rung, length, c, a in rung_ratios(r["run_id"])],
        })
    return {
        "id": "slow-python",
        "answer": f"The reference fails the longest rungs, so the charted ratio compares the port's median over more and slower rungs. On rungs both finished, the five are {min(shared[r['run_id']] for r in slow):.1f}-{max(shared[r['run_id']] for r in slow):.1f}x, and no Python port is over {SLOW_THRESHOLD}x.",
        "question": "The python ports that are more than 3.8x as slow - what's going on with those?",
        "asked": "2026-12-04",
        "findings": [
            f"{len(slow)} of {len(timed)} timed TypeScript → Python ports have a charted ratio over {SLOW_THRESHOLD}x.",
            "By model and effort: " + ", ".join(f"{m} {e} {n}" for (m, e), n in Counter((r["model"], r["effort"]) for r in slow).most_common()) + ".",
            "The charted ratio is the port's median add time across the rungs it finished, over the reference's median across the rungs the reference finished. Add is feeding the grammar input; construct is building it.",
            "The reference raises RecursionError on the longest rungs (rule references at 515 chars, JSON at 16,384 and 65,536, JSON depth at 16,390). Those rungs drop out of the reference's median but stay in the port's, and they are the slowest rungs.",
            f"On the rungs both finished, {sum(1 for v in shared.values() if v > SLOW_THRESHOLD)} of {len(timed)} Python ports are over {SLOW_THRESHOLD}x. The five range {min(shared[r['run_id']] for r in slow):.2f}x to {max(shared[r['run_id']] for r in slow):.2f}x.",
            "The speed chart uses the charted ratio, the formula copied from notebook-v1. Not changed here.",
        ],
        "tables": tables,
    }


def source_layout(port: Path, direction: str) -> str:
    files = [relative for relative, _ in source_files(port) if not is_test_file(relative.name)]
    if len(files) <= 3:
        return "library in 3 files or fewer"
    if direction.endswith("javascript") and any("_" in part for f in files for part in f.parts[:-1]):
        return "snake_case folders (reference: kebab-case)"
    return "other"


LAYOUT_ORDER = ["library in 3 files or fewer", "snake_case folders (reference: kebab-case)", "other"]


def zero_shared(runs: list[dict], dirs: dict[str, Path]) -> dict:
    gpt = [r for r in runs if r["model"].startswith("gpt")]
    zero = [r for r in gpt if float(r["reference_diff_similarity_pct"]) == 0]
    layout = {r["run_id"]: source_layout(dirs[r["run_id"]] / "ported_implementation", r["direction"]) for r in gpt}
    counts = Counter(layout[r["run_id"]] for r in zero)
    return {
        "id": "zero-shared",
        "answer": f"{len(zero)} of {len(gpt)} GPT ports score 0%. No port file lines up with a reference file: {counts[LAYOUT_ORDER[0]]} put the library in 3 files or fewer, {counts[LAYOUT_ORDER[1]]} keep Python's snake_case folders in TypeScript. Renaming one such port's folders moves it from 0% to 21.7%.",
        "question": 'For the GPTs that have 0 "lines shared with reference %" - what is going on with those ports? Why are they so different?',
        "asked": "2026-12-04",
        "findings": [
            f"{len(zero)} of {len(gpt)} GPT ports share 0% of lines with the reference. Across all models: {sum(1 for r in runs if float(r['reference_diff_similarity_pct']) == 0)} of {len(runs)}.",
            "How the measure works: both trees are stripped of comments and blank lines and formatted, then compared with git diff -M. A port file is compared with a reference file only when it sits at the same path, or when git pairs it as a rename, which needs 50% of the content to match. 0% means no port file was paired with any reference file.",
            "Two layouts account for the zeros: the whole library written into 1 to 3 files, and Python's snake_case folder names (grammar_graph/) kept in TypeScript, where the reference uses kebab-case (grammar-graph/).",
            "Check on one port: crimson-lab (gpt-6-luna max, Python → TypeScript) scores 0%. The same files with folders and file names renamed to kebab-case score 21.7%. Diff lines go from 3,023 to 2,367.",
            "The original deck had a backup slide with layout-corrected similarity for the earlier models (scripts/layout_corrected in the 2026-10-29 deck). It went with the appendix.",
        ],
        "tables": [
            {
                "title": "GPT ports at 0%, by layout",
                "columns": ["layout", "ports at 0%", "GPT ports with this layout", "share at 0%"],
                "rows": [[name, counts[name], sum(1 for v in layout.values() if v == name), f"{round(100 * counts[name] / max(1, sum(1 for v in layout.values() if v == name)))}%"] for name in LAYOUT_ORDER],
            },
            {
                "title": "GPT ports at 0%, by model and direction",
                "columns": ["model", "direction", "ports at 0%", "ports", *LAYOUT_ORDER],
                "rows": [
                    [m, d, sum(1 for r in zero if (r["model"], r["direction"]) == (m, d)), sum(1 for r in gpt if (r["model"], r["direction"]) == (m, d)),
                     *[sum(1 for r in zero if (r["model"], r["direction"]) == (m, d) and layout[r["run_id"]] == name) for name in LAYOUT_ORDER]]
                    for m, d in sorted({(r["model"], r["direction"]) for r in gpt})
                ],
            },
            {
                "title": "Smallest GPT ports at 0% (lines of code)",
                "columns": ["run", "model", "effort", "direction", "lines of code", "layout"],
                "rows": [[r["run_id"], r["model"], r["effort"], r["direction"], r["loc"], layout[r["run_id"]]] for r in sorted(zero, key=lambda r: float(r["loc"]))[:10]],
            },
        ],
    }


def correlation(xs: list[float], ys: list[float]) -> float:
    return statistics.correlation(xs, ys)


def diff_lines(runs: list[dict]) -> dict:
    rows = []
    for d in ("python→javascript", "javascript→python"):
        zero = [r for r in runs if r["direction"] == d and float(r["reference_diff_similarity_pct"]) == 0]
        some = [r for r in runs if r["direction"] == d and float(r["reference_diff_similarity_pct"]) > 0]
        rows.append([d, len(zero), f"{correlation([float(r['loc']) for r in zero], [float(r['diff_lines_changed']) for r in zero]):.2f}",
                     len(some), f"{correlation([float(r['reference_diff_similarity_pct']) for r in some], [float(r['diff_lines_changed']) for r in some]):.2f}"])
    zero = [r for r in runs if float(r["reference_diff_similarity_pct"]) == 0]
    return {
        "id": "diff-lines",
        "answer": "When a port shares nothing, diff lines is the reference's size plus the port's size, so it measures port size, not likeness. Among 0% ports it tracks lines of code at r = " + " and ".join(row[2] for row in rows) + ".",
        "question": 'And if I do "diff lines with reference" then they look totally different. What\'s going on there?',
        "asked": "2026-12-04",
        "findings": [
            "Diff lines is lines added plus lines deleted in the same git diff that gives lines shared. Lines shared is the reference's lines minus deletions, as a share of both sides' lines.",
            "When a port shares nothing, every reference line counts as deleted and every port line as added. Diff lines is then the reference's size plus the port's size, so among those ports it ranks them by size alone.",
            "So among 0% ports, the smallest port has the fewest diff lines, though it shares nothing.",
            "Some of the small ones pack the library into a few files with long lines: throbbing-darkness (gpt-6-luna medium) is one 19-line index.ts of 6,347 characters, longest line 1,366. The measure reformats both sides first, so its own line counts differ from lines of code.",
        ],
        "tables": [
            {
                "title": "Correlations (Pearson), all models",
                "columns": ["direction", "ports at 0%", "lines of code vs diff lines, at 0%", "ports above 0%", "lines shared vs diff lines, above 0%"],
                "rows": rows,
            },
            {
                "title": "Ports at 0% with the fewest diff lines",
                "columns": ["run", "model", "effort", "direction", "lines of code", "diff lines"],
                "rows": [[r["run_id"], r["model"], r["effort"], r["direction"], r["loc"], r["diff_lines_changed"]] for r in sorted(zero, key=lambda r: float(r["diff_lines_changed"]))[:10]],
            },
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    public = args.output.parent
    runs = list(csv.DictReader((public / "models-effort-runs.csv").open()))
    ladder = list(csv.DictReader((public / "models-effort-ladder.csv").open()))
    reference = json.loads((public / "reference.json").read_text())
    dirs = run_dirs(args.experiments)
    questions = [big_ports(runs, dirs, reference), slow_python(ladder), zero_shared(runs, dirs), diff_lines(runs)]
    args.output.write_text(json.dumps(questions, indent=1, ensure_ascii=False))
    print(f"wrote {len(questions)} questions to {args.output}")


if __name__ == "__main__":
    main()
