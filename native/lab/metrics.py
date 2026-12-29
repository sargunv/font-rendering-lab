import csv
from pathlib import Path

import numpy as np
from PIL import Image

root = Path("results/quality")


def read(dir):
    return np.stack(
        [np.asarray(Image.open(f).convert("L")) for f in sorted(dir.glob("*.png"))]
    ).astype("float32")


def measure(case):
    if not (case / "ref" / "019.png").exists():
        return
    if Image.open(case / "ref" / "019.png").width != 768:
        return
    ref = read(case / "ref")
    bg = ref[0, 0, 0]
    assert np.all(np.abs(ref - bg).sum(axis=(1, 2)) > 20000), str(case)
    region = np.abs(ref - bg) > 2
    for d in sorted(case.iterdir()):
        if d.name == "ref" or not (d / "019.png").exists():
            continue
        img = read(d)
        assert img.shape == ref.shape
        diff = img - ref
        mae = np.abs(diff).sum() / region.sum()
        rmse = np.sqrt(np.square(diff).sum() / region.sum())
        motion = np.abs(np.diff(diff, axis=0)).sum() / (region[1:] | region[:-1]).sum()
        contrast = np.abs(img - bg).sum() / np.abs(ref - bg).sum()
        yield (
            case.name,
            d.name,
            round(float(mae), 3),
            round(float(rmse), 3),
            round(float(motion), 3),
            round(float(contrast), 4),
        )


with open("results/quality.csv", "w") as f:
    writer = csv.writer(f)
    writer.writerow(["scenario", "method", "mae", "rms", "temporal_mae", "ink_ratio"])
    for d in sorted(root.iterdir()):
        for row in measure(d):
            writer.writerow(row)
