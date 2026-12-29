import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


def collect():
    data = defaultdict(list)
    for f in [
        Path("results/final.jsonl"),
        Path("results/hi2.jsonl"),
        Path("results/scoped.jsonl"),
        Path("results/scopedhi.jsonl"),
        *sorted(Path("results").glob("*-*.log")),
    ]:
        name = "linux" if f.suffix == ".jsonl" else f.name.split("-")[0].split(".")[0]
        if not f.exists():
            continue
        rows = f.read_text(errors="ignore").splitlines()
        for line in rows:
            if f.suffix == ".log":
                if "RESULT {" not in line:
                    continue
                line = line.split("RESULT ")[1]
            try:
                r = json.loads(line)
            except ValueError as error:
                raise ValueError((str(f), line[:60])) from error
            assert r["ms"] and min(r["ms"]) > 0
            data[name, r["scene"], r["path"]].append(r)
    return data


if __name__ == "__main__":
    with open("results/speed.csv", "w") as file:
        w = csv.writer(file)
        w.writerow(
            [
                "device",
                "scene",
                "path",
                "laps",
                "ms_per_frame",
                "fps",
                "cold_map_ms",
                "generated_glyphs",
                "glyph_bytes",
                "front_end_ms_excl_final_alpha_edt",
                "not_full",
                "draw_calls",
                "lap_ms_per_frame",
                "median_lap_ms_per_frame",
                "runs",
            ]
        )
        for (name, scene, mode), runs in sorted(collect().items()):
            times = [dt for r in runs for dt in r["ms"]]
            ms = mean(times)
            stats = runs[-1]["stats"] or [None, None, 0]
            w.writerow(
                [
                    name,
                    scene,
                    mode,
                    len(times),
                    round(ms, 4),
                    round(1000 / ms, 2),
                    round(mean(r["cold"] for r in runs), 1),
                    stats[0],
                    stats[1],
                    round(mean(r["stats"][2] for r in runs) / 1e6, 2)
                    if runs[0]["stats"]
                    else None,
                    sum(r["incomplete"] for r in runs),
                    runs[0]["calls"],
                    " ".join(str(round(dt, 3)) for dt in times),
                    round(median(times), 4),
                    len(runs),
                ]
            )
