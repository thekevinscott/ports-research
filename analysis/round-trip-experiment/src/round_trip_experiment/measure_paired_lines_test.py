from pathlib import Path

import pytest

from round_trip_experiment.measure_paired_lines import measure_paired_lines

FIELDS = {
    "language",
    "a",
    "b",
    "paired_shared_a_to_b",
    "paired_shared_b_to_a",
    "paired_shared_a_to_b_weighted",
    "paired_shared_b_to_a_weighted",
    "paired_count",
    "unpaired_a_count",
    "unpaired_b_count",
    "a_file_count",
    "b_file_count",
    "empty_a_count",
    "empty_b_count",
    "pairs",
    "formatter_failures",
}
GRAMMAR = "def parse(text):\n    tokens = text.split()\n    return tokens\n"
RULES = "def rule(name):\n    return name\n"


def write_tree(root: Path, files: dict[str, str]) -> Path:
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return root


def measure(a, b, exclude=[]):
    return measure_paired_lines(language="python", a=a, b=b, exclude=exclude)


@pytest.fixture
def a(tmp_path):
    return write_tree(tmp_path / "a", {"grammar.py": GRAMMAR, "rules.py": RULES, "notes.py": "# only a comment\n"})


@pytest.fixture
def b(tmp_path):
    return write_tree(
        tmp_path / "b",
        {"parser.py": GRAMMAR.replace("tokens", "words"), "rule.py": RULES, "extra.py": "x = 1\n"},
    )


def describe_measure_paired_lines():
    def it_reports_every_field(a, b):
        assert set(measure(a, b)) == FIELDS

    def it_echoes_language_and_both_paths(a, b):
        report = measure(a, b)
        assert (report["language"], report["a"], report["b"]) == ("python", str(a), str(b))

    def it_pairs_files_by_their_shared_normalized_lines(a, b):
        assert measure(a, b)["pairs"] == [
            ["grammar.py", "parser.py", pytest.approx(2 * 1 / 6), 1],
            ["rules.py", "rule.py", 1.0, 2],
        ]

    def it_leaves_files_empty_after_normalization_out_of_the_pairing(a, b):
        report = measure(a, b)
        assert (report["empty_a_count"], report["empty_b_count"], report["a_file_count"]) == (1, 0, 2)

    def it_counts_the_extra_port_file_as_unpaired(a, b):
        report = measure(a, b)
        assert (report["paired_count"], report["unpaired_a_count"], report["unpaired_b_count"]) == (2, 0, 1)

    def it_scores_a_tree_against_itself_fully_shared(a):
        report = measure(a, a)
        assert (report["paired_shared_a_to_b"], report["paired_shared_b_to_a_weighted"]) == (1.0, 1.0)

    def it_honours_the_excludes_on_both_sides(a, b):
        assert measure(a, b, exclude=["rule*.py"])["a_file_count"] == 1

    def it_labels_each_formatter_failure_with_its_side(tmp_path, b):
        a = write_tree(tmp_path / "a", {"m.py": "x = 1\n", "bad.py": "def (:\n"})
        assert measure(a, b)["formatter_failures"] == [{"side": "a", "path": "bad.py"}]
