"""Measure the warm draw cost of the labels in the published frame sheets."""

import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from color import color_assets
from quality import camera
from run import modes, run


def specimens():
    for style in sorted(Path("results/styles").glob("*.json")):
        scene = style.stem
        for mode in modes:
            yield (
                scene,
                mode,
                mode,
                Path("results/quality") / scene / mode,
                {"SCENE": camera(scene), "STYLE": str(style)},
            )
    with color_assets() as fixtures:
        for style in sorted(Path("results/color").glob("*/*/style.json")):
            scene, mode = style.parts[2:4]
            yield (
                scene,
                mode,
                "base" if mode == "raster" else "slug",
                style.parent,
                {
                    "SCENE": "rotate",
                    "STYLE": str(style),
                    "MLN_BENCH_FIXTURES": str(fixtures),
                },
            )


def capture():
    with gzip.open("results/labels.jsonl.gz", "wt") as out:
        for scene, mode, path, images, env in specimens():
            print(scene, mode, flush=True)
            env.update(STEPS="20", DPR="2")
            with TemporaryDirectory() as tmp:
                run(path, dict(env, SAVE=tmp))
                for i in range(20):
                    file = f"{i:03}.png"
                    if (images / file).read_bytes() != (Path(tmp) / file).read_bytes():
                        raise ValueError(f"Capture mismatch in {images / file}")
            result = run(path, dict(env, PROFILE_LABEL="1"))
            gpu, samples = result.split("PROFILE ")
            row = dict(scene=scene, method=mode, gpu=gpu.strip(), **json.loads(samples))
            print(json.dumps(row), file=out)


if __name__ == "__main__":
    capture()
