import json
from pathlib import Path

import numpy as np


def load_line_counts(directory: Path) -> np.ndarray:
    index = json.loads((directory / "index.json").read_text())
    counts = []
    for name in index["files"]:
        stripped = directory / f"{name}.stripped"
        source = stripped if stripped.is_file() else Path(index["target"]) / name
        counts.append(len(source.read_bytes().decode(errors="replace").splitlines()))
    return np.array(counts, dtype=np.float64)
