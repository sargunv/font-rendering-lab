from statistics import mean

from compute import collect
from run import modes

raw = collect()
n = 0
for (device, scene, m), rows in raw.items():
    assert m in modes
    n += len(rows)
    for row in rows:
        assert len(row["ms"]) == (3 if device == "linux" else 2)
        if scene != "turn":
            assert row["incomplete"] == 0
        if m != "base" and scene != "stock":
            assert row["stats"][0] > 0
for scene in ["pan", "turn", "tokyo", "stock"]:
    assert all(len(raw["linux", scene, m]) == 2 for m in modes)
for device in ["SMA075M", "HBNLX9", "motogplay2024"]:
    for scene in ["pan", "tokyo"]:
        assert all(len(raw[device, scene, m]) >= 1 for m in modes if m != "sdf")
print(n, "timed runs;", len(raw), "cells")
for device, scene in sorted({(d, s) for d, s, m in raw}):
    print(
        device,
        scene,
        " ".join(
            m
            + " {:.3f}".format(mean(t for r in raw[device, scene, m] for t in r["ms"]))
            for m in [
                "base",
                "slug",
                "cpu",
                "local",
                "lite",
                "crisp",
                "hybrid",
                "auto",
                "select",
            ]
            if (device, scene, m) in raw
        ),
    )
