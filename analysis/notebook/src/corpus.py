"""Shared corpus selection for the notebook and embedding pair export."""

import shutil
from fnmatch import fnmatch
from pathlib import Path

from dirsql._dirsql import DirSQL

from src.Codebase import REFERENCE_CHECKOUT, Codebase, pinned_reference
from src.run_table import completed_runs, is_v2

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "experiments"
# Which V2 experiment the notebook reads: "v2-tests-configuration" or "v2-models-effort".
EXPERIMENT = "v2-tests-configuration"
REVERSE = ROOT / "analysis" / "round-trip-experiment" / "reverse"
# The pinned gbnf reference, one package per language.
REFERENCE = REFERENCE_CHECKOUT / "packages" / "gbnf"
GENERATED = [
    "node_modules",
    "__pycache__",
    ".venv",
    ".pytest_cache",
    "dist",
    "dev-deps",
]
TESTS = [
    "tests",
    "test",
    "integration-tests",
    "conftest.py",
    "*_test.py",
    "test_*.py",
    "*.test.ts",
    "*.spec.ts",
]
EXCLUDE = [*GENERATED, *TESTS]
EXCLUDE_BY_LANGUAGE = {
    "python": EXCLUDE,
    "typescript": [*EXCLUDE, "builder", "dev"],
    # V2 names its typescript target "javascript".
    "javascript": [*EXCLUDE, "builder", "dev"],
}
PACKAGE_EXCLUDE = GENERATED


def matches(relative: Path, patterns: list[str]) -> bool:
    return any(fnmatch(part, pattern) for pattern in patterns for part in [str(relative), *relative.parts])


def tests_view(source: Path, destination: Path, *, language: str) -> Path:
    """Copy the test files under source into destination, keeping their relative paths."""
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        if path.is_file() and matches(relative, TESTS) and not matches(relative, GENERATED):
            (destination / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination / relative)
    return destination


def runs_under(root, table, experiment, *, include_nonzero_exit=False):
    """Completed runs under root: every V1 run, and the V2 runs filed under the experiment."""
    # A fresh DirSQL scan every run, so a run banked since the last refresh is picked up.
    db = DirSQL(str(root), tables=[table], no_ignore=True)
    runs = completed_runs(db, table.name, include_nonzero_exit=include_nonzero_exit)
    return [run for run in runs if not is_v2(run) or run["experiment"] == experiment]


def codebases_under(root, table, experiment):
    pinned_reference()
    return [
        Codebase.from_run(
            row,
            exclude=EXCLUDE_BY_LANGUAGE[row["target_language"]],
            reference=REFERENCE / row["target_language"],
        )
        for row in runs_under(root, table, experiment)
    ]

