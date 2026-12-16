import numpy as np
import pytest

from round_trip_experiment.pair_files import pair_files


def pair(shared, lines_a, lines_b, names_a=None, names_b=None):
    names_a = names_a or [f"a{i}.py" for i in range(len(lines_a))]
    names_b = names_b or [f"b{j}.py" for j in range(len(lines_b))]
    return pair_files(np.array(shared, dtype=float), names_a, names_b, np.array(lines_a), np.array(lines_b))


def describe_pair_files():
    def it_maximises_the_total_score_where_greedy_would_not():
        # Greedy takes a0-b0 (1.0) and leaves a1-b1 (0.0); optimal takes 0.9 + 0.9.
        report = pair([[10, 9], [9, 0]], [10, 10], [10, 10])
        assert [p[:2] for p in report["pairs"]] == [["a0.py", "b1.py"], ["a1.py", "b0.py"]]

    def it_scores_a_pair_as_dice_over_the_two_files_lines():
        report = pair([[3]], [4], [8])
        assert report["pairs"] == [["a0.py", "b0.py", pytest.approx(2 * 3 / 12), 3]]

    def it_scores_unpaired_files_zero_when_the_sides_differ_in_size():
        report = pair([[4], [2]], [4, 4], [4])
        assert (report["paired_count"], report["unpaired_a_count"], report["unpaired_b_count"]) == (1, 1, 0)
        assert report["paired_shared_a_to_b"] == pytest.approx((1 + 0) / 2)
        assert report["paired_shared_b_to_a"] == pytest.approx(1.0)

    def it_breaks_a_tie_by_the_closer_file_name():
        report = pair([[2, 2]], [2], [2, 2], names_a=["pkg/grammar.py"], names_b=["pkg/aaa.py", "pkg/grammar.ts"])
        assert report["pairs"][0][1] == "pkg/grammar.ts"

    def it_keeps_the_tie_break_out_of_the_reported_score():
        report = pair([[2, 2]], [2], [2, 2], names_a=["pkg/grammar.py"], names_b=["pkg/aaa.py", "pkg/grammar.ts"])
        assert report["pairs"][0][2] == 1.0

    def it_reports_each_direction_over_its_own_files_lines():
        report = pair([[2]], [2], [8])
        assert (report["paired_shared_a_to_b"], report["paired_shared_b_to_a"]) == (1.0, 0.25)

    def it_weights_by_size_as_total_shared_over_total_lines():
        report = pair([[1, 0], [0, 90]], [2, 100], [1, 90])
        assert report["paired_shared_a_to_b"] == pytest.approx((0.5 + 0.9) / 2)
        assert report["paired_shared_a_to_b_weighted"] == pytest.approx(91 / 102)
        assert report["paired_shared_b_to_a_weighted"] == pytest.approx(1.0)

    def it_lists_pairs_in_a_path_order():
        report = pair([[0, 5], [5, 0]], [5, 5], [5, 5])
        assert [p[0] for p in report["pairs"]] == ["a0.py", "a1.py"]
