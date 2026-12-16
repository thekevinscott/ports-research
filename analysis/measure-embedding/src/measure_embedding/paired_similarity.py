from difflib import SequenceMatcher

import numpy as np
from scipy.optimize import linear_sum_assignment

NAME_TIE_BREAK = 1e-9


def paired_similarity(
    similarities: np.ndarray,
    names_a: list[str],
    names_b: list[str],
    weights_a: np.ndarray,
    weights_b: np.ndarray,
) -> dict:
    name_similarities = np.array([[SequenceMatcher(None, x, y).ratio() for y in names_b] for x in names_a])
    rows, cols = linear_sum_assignment(similarities + NAME_TIE_BREAK * name_similarities, maximize=True)
    scores_a, scores_b = np.zeros(len(names_a)), np.zeros(len(names_b))
    scores_a[rows] = scores_b[cols] = similarities[rows, cols]
    return {
        "paired_similarity_a_to_b": float(scores_a.mean()),
        "paired_similarity_b_to_a": float(scores_b.mean()),
        "paired_similarity_a_to_b_weighted": float(np.average(scores_a, weights=weights_a)),
        "paired_similarity_b_to_a_weighted": float(np.average(scores_b, weights=weights_b)),
        "paired_count": int(len(rows)),
        "unpaired_a_count": len(names_a) - len(rows),
        "unpaired_b_count": len(names_b) - len(rows),
        "pairs": [[names_a[i], names_b[j], float(similarities[i, j])] for i, j in zip(rows, cols)],
    }
