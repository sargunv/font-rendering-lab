import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image
from run import modes

root = Path("results")
for scene in ["pan", "stock", "turn", "tokyo"]:
    sums = {}
    for m in modes:
        f = root / "maps" / scene / m / "000.png"
        assert Image.open(f).size == (720, 1600), f
        sums[m] = sha256(f.read_bytes()).hexdigest()
    print(
        scene,
        len(set(sums.values())),
        "distinct, matches original:",
        [m for m, v in sums.items() if v == sums["base"]],
    )
    if scene == "stock":
        assert (
            sums["slug"]
            == sums["base"]
            == sums["cpu"]
            == sums["crisp"]
            == sums["local"]
            == sums["lite"]
        )
for folder in (root / "quality").iterdir():
    for m in modes + ["ref"]:
        assert len(list((folder / m).glob("*.png"))) == 20, (folder, m)
with open(root / "independent.csv", "w") as file:
    w = csv.writer(file)
    w.writerow(["scenario", "method", "mae_vs_sixfold_cpu_coverage", "temporal_mae"])
    for d in sorted((root / "quality").glob("*/check")):

        def read(path):
            return np.stack(
                [
                    np.asarray(Image.open(f).convert("L"))
                    for f in sorted(path.glob("*.png"))
                ]
            ).astype("float32")

        ref = read(d)
        region = abs(ref - ref[0, 0, 0]) > 2
        for m in modes + ["ref"]:
            diff = read(d.parent / m) - ref
            w.writerow(
                [
                    d.parent.name,
                    m,
                    round(float(abs(diff).sum() / region.sum()), 3),
                    round(
                        float(
                            abs(np.diff(diff, axis=0)).sum()
                            / (region[1:] | region[:-1]).sum()
                        ),
                        3,
                    ),
                ]
            )
