import numpy as np
import pytest

from measure_embedding.paired_similarity import paired_similarity


def run(similarities, names_a=None, names_b=None, weights_a=None, weights_b=None):
    similarities = np.array(similarities, dtype=np.float64)
    n, m = similarities.shape
    return paired_similarity(
        similarities,
        names_a or [f"a{i}.py" for i in range(n)],
        names_b or [f"b{j}.py" for j in range(m)],
        np.ones(n) if weights_a is None else np.array(weights_a, dtype=np.float64),
        np.ones(m) if weights_b is None else np.array(weights_b, dtype=np.float64),
    )


def describe_paired_similarity():
    def it_pairs_to_maximise_total_similarity_rather_than_greedily():
        report = run([[0.90, 0.80], [0.85, 0.10]], ["a1.py", "a2.py"], ["b1.py", "b2.py"])
        assert report["pairs"] == [["a1.py", "b2.py", pytest.approx(0.80)], ["a2.py", "b1.py", pytest.approx(0.85)]]
        assert report["paired_similarity_a_to_b"] == pytest.approx(0.825)
        assert report["paired_similarity_b_to_a"] == pytest.approx(0.825)

    def it_scores_unpaired_files_zero_when_the_sides_differ_in_size():
        report = run([[0.9], [0.5], [0.2]])
        assert report["pairs"] == [["a0.py", "b0.py", pytest.approx(0.9)]]
        assert report["paired_similarity_a_to_b"] == pytest.approx(0.3)
        assert report["paired_similarity_b_to_a"] == pytest.approx(0.9)
        assert (report["paired_count"], report["unpaired_a_count"], report["unpaired_b_count"]) == (1, 2, 0)

    def it_breaks_a_similarity_tie_by_the_closer_file_name():
        report = run([[0.5, 0.5]], ["pkg/parser.py"], ["src/grammar.ts", "src/parser.ts"])
        assert report["pairs"] == [["pkg/parser.py", "src/parser.ts", 0.5]]

    def it_keeps_the_tie_break_out_of_the_reported_similarity():
        report = run([[0.5, 0.5]], ["pkg/parser.py"], ["src/grammar.ts", "src/parser.ts"])
        assert report["paired_similarity_a_to_b"] == 0.5

    def it_weights_each_file_by_its_line_count():
        report = run([[0.9, 0.0], [0.0, 0.3]], weights_a=[3, 1], weights_b=[1, 1])
        assert report["paired_similarity_a_to_b_weighted"] == pytest.approx(0.75)
        assert report["paired_similarity_b_to_a_weighted"] == pytest.approx(0.6)
        assert report["paired_similarity_a_to_b"] == pytest.approx(0.6)

    def it_counts_unpaired_files_as_zero_in_the_weighted_mean():
        report = run([[0.8, 0.4]], weights_b=[1, 3])
        assert report["paired_similarity_b_to_a_weighted"] == pytest.approx(0.2)
        assert report["unpaired_b_count"] == 1

    def it_lists_pairs_in_a_file_order():
        report = run([[0.1, 0.9], [0.9, 0.1]])
        assert [pair[0] for pair in report["pairs"]] == ["a0.py", "a1.py"]
