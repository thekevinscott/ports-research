import json

import numpy as np
import pytest

from measure_embedding.load_line_counts import load_line_counts


@pytest.fixture
def directory(tmp_path):
    target = tmp_path / "target"
    (target / "pkg").mkdir(parents=True)
    (target / "pkg" / "a.py").write_text("# note\na = 1\nb = 2\n")
    (target / "b.py").write_text("c = 3\n")
    out = tmp_path / "out"
    out.mkdir()
    (out / "index.json").write_text(json.dumps({"target": str(target), "files": ["pkg/a.py", "b.py"]}))
    return out


def describe_load_line_counts():
    def it_counts_the_lines_of_each_source_under_the_target_in_index_order(directory):
        np.testing.assert_allclose(load_line_counts(directory), [3, 1])

    def it_counts_the_stripped_text_when_it_was_embedded(directory):
        (directory / "pkg").mkdir()
        (directory / "pkg" / "a.py.stripped").write_text("a = 1\n")
        np.testing.assert_allclose(load_line_counts(directory), [1, 1])

    def it_returns_float64(directory):
        assert load_line_counts(directory).dtype == np.float64
