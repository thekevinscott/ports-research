from difflib import SequenceMatcher

import numpy as np
from scipy.optimize import linear_sum_assignment

NAME_TIE_BREAK = 1e-9


def pair_files(shared: np.ndarray, names_a: list[str], names_b: list[str], lines_a: np.ndarray, lines_b: np.ndarray) -> dict:
    scores = 2 * shared / (lines_a[:, None] + lines_b[None, :])
    name_similarities = np.array([[SequenceMatcher(None, x, y).ratio() for y in names_b] for x in names_a])
    rows, cols = linear_sum_assignment(scores + NAME_TIE_BREAK * name_similarities, maximize=True)
    shared_a, shared_b = np.zeros(len(names_a)), np.zeros(len(names_b))
    shared_a[rows] = shared_b[cols] = shared[rows, cols]
    return {
        "paired_shared_a_to_b": float(np.mean(shared_a / lines_a)),
        "paired_shared_b_to_a": float(np.mean(shared_b / lines_b)),
        "paired_shared_a_to_b_weighted": float(shared_a.sum() / lines_a.sum()),
        "paired_shared_b_to_a_weighted": float(shared_b.sum() / lines_b.sum()),
        "paired_count": int(len(rows)),
        "unpaired_a_count": len(names_a) - len(rows),
        "unpaired_b_count": len(names_b) - len(rows),
        "a_file_count": len(names_a),
        "b_file_count": len(names_b),
        "pairs": [[names_a[i], names_b[j], float(scores[i, j]), int(shared[i, j])] for i, j in zip(rows, cols)],
    }
