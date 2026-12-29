"""Build the lossless, deduplicated frame sheets shipped on GitHub Pages."""

import csv
import hashlib
import io
import json
import shutil
from pathlib import Path

from label_data import summarize
from PIL import Image, ImageChops
from run import modes

dest = Path(__file__).resolve().parents[2] / "docs"
out = dest / "assets"
out.mkdir(exist_ok=True, parents=True)
root = Path("results")
index = {}


def sheet(scene, mode, files, mono):
    # One request per strip. The grid stays below the 4096 texture limit.
    mosaic = None
    for i, path in enumerate(files):
        frame = Image.open(path)
        if mono:
            gray = frame.convert("L")
            assert (
                ImageChops.difference(
                    frame.convert("RGB"), gray.convert("RGB")
                ).getbbox()
                is None
            )
            frame = gray
        if len(files) == 1:
            mosaic = frame.convert("RGB")
        else:
            assert frame.size == (768, 368) and frame.getbbox()
            if mosaic is None:
                mosaic = Image.new(frame.mode, (768 * 4, 368 * 5))
            mosaic.paste(frame, (768 * (i % 4), 368 * (i // 4)))
    buf = io.BytesIO()
    if len(files) == 1:
        mosaic.save(buf, format="WEBP", lossless=True, method=4)
    else:
        mosaic.save(buf, format="PNG", compress_level=6)
    data = buf.getvalue()
    key = hashlib.sha256(data).hexdigest()[:20] + (
        ".webp" if len(files) == 1 else ".png"
    )
    if not (out / key).exists():
        (out / key).write_bytes(data)
    index.setdefault(scene, {})[mode] = key


for group in ["quality", "color", "maps"]:
    for folder in sorted((root / group).iterdir()):
        scene = folder.name if group != "maps" else "map-" + folder.name
        print(scene, flush=True)
        paths = sorted(d for d in folder.iterdir() if d.is_dir())
        if group != "color":
            assert set(modes).issubset({d.name for d in paths})
        for d in paths:
            files = sorted(d.glob("*.png"))
            assert len(files) == (1 if group == "maps" else 20)
            sheet(scene, d.name, files, group == "quality")


def rows(key):
    file = root / (key + ".csv")
    shutil.copy(file, dest / "data")
    with file.open() as f:
        return list(csv.DictReader(f))


meta = {
    "scenes": index,
    "labels": summarize(root / "labels.jsonl.gz", index, dest / "data/labels.csv"),
    "quality": rows("quality"),
    "speed": rows("speed"),
    "crosscheck": rows("independent"),
}
(dest / "data" / "index.json").write_text(
    json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n"
)
