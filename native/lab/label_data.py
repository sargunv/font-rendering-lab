"""Aggregate paired native timestamps and verify coverage against the image set."""

import csv
import gzip
import json
from statistics import median


def summarize(samples, scenes, csv_path):
    remaining = {
        (scene, method)
        for scene, methods in scenes.items()
        if not scene.startswith("map-")
        for method in methods
        if method not in {"ref", "check"}
    }
    labels = {}
    with gzip.open(samples, "rt") as raw, csv_path.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "scene",
                "method",
                "frame_1_based",
                "gpu_us_per_label",
                "sequence_median_us",
            ]
        )
        for line in raw:
            row = json.loads(line)
            scene, method = row["scene"], row["method"]
            remaining.remove((scene, method))
            extra = row["high"] - row["low"]
            frames = []
            for pairs in row["frames"]:
                if len(pairs) != 5 or any(f <= 0 or v <= 0 for _, _, f, v in pairs):
                    raise ValueError(f"Missing replay samples for {scene}/{method}")
                frames.append(median((b - a) / (extra * 1000) for a, b, _, _ in pairs))
            if len(frames) != 20 or min(frames) <= 0:
                raise ValueError(f"Invalid timing sequence for {scene}/{method}")
            mid = round(median(frames), 4)
            values = [round(value, 4) for value in frames]
            labels.setdefault(scene, {})[method] = {"frames": values, "median": mid}
            for i, value in enumerate(values, 1):
                writer.writerow([scene, method, i, value, mid])
    if remaining:
        raise ValueError(f"Missing measurements for {remaining}")
    return labels
