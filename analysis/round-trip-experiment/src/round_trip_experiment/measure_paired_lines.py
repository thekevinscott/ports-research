from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from round_trip_experiment.git_diff_stats import git_diff
from round_trip_experiment.normalize_tree import normalize_tree
from round_trip_experiment.pair_files import pair_files

SCRATCH = Path("/tmp/claude")


def line_count(path: Path) -> int:
    return len(path.read_bytes().splitlines())


def deletions(a: Path, b: Path) -> int:
    rows = git_diff(a, b, "--numstat").splitlines()
    return sum(int(row.split("\t")[1]) for row in rows)


def measure_paired_lines(*, language: str, a: Path, b: Path, exclude: list[str]) -> dict:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="measure-paired-lines-", dir=SCRATCH) as scratch:
        roots = {side: Path(scratch, side) for side in ("a", "b")}
        sides = {
            side: normalize_tree(language=language, source=source, destination=roots[side], exclude=exclude)
            for side, source in (("a", a), ("b", b))
        }
        lines = {side: {path: line_count(roots[side] / path) for path in sides[side]["paths"]} for side in sides}
        files = {side: [path for path, count in lines[side].items() if count] for side in sides}
        shared = np.array(
            [
                [lines["a"][x] - deletions(roots["a"] / x, roots["b"] / y) for y in files["b"]]
                for x in files["a"]
            ],
            dtype=float,
        ).reshape(len(files["a"]), len(files["b"]))
    return {
        "language": language,
        "a": str(a),
        "b": str(b),
        **pair_files(
            shared,
            files["a"],
            files["b"],
            np.array([lines["a"][path] for path in files["a"]]),
            np.array([lines["b"][path] for path in files["b"]]),
        ),
        "empty_a_count": len(lines["a"]) - len(files["a"]),
        "empty_b_count": len(lines["b"]) - len(files["b"]),
        "formatter_failures": [
            {"side": side, "path": path} for side, report in sides.items() for path in report["formatter_failures"]
        ],
    }
