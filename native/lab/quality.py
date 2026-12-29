import json
import math
import os
import sys
from pathlib import Path

from run import modes, run


def style(scene):
    curve = scene == "curve"
    halo = scene in ["halo", "curve", "wide", "blur"]
    text = {
        "cjk": "東京駅前 日本橋",
        "curve": "Market Street",
        "zoom": "Pacific",
        "large": "Granite",
        "tiny": "Oak St  15B",
        "wide": "Hong Kong",
        "blur": "Hong Kong",
    }.get(scene, "Pacific Ave  28")
    size = {
        "large": 65,
        "tiny": 11,
        "cjk": 18,
        "zoom": ["interpolate", ["linear"], ["zoom"], 14, 12, 16, 56],
    }.get(scene, 21)
    orient = "viewport" if scene in ["pan", "large", "tiny"] else "map"
    layout = {
        "text-field": text,
        "text-font": ["Demo"],
        "text-size": size,
        "text-allow-overlap": False,
        "text-ignore-placement": False,
        "text-rotation-alignment": orient,
        "text-pitch-alignment": "map" if scene == "pitch" else "viewport",
        "text-max-width": 50,
    }
    if curve:
        layout.update({"symbol-placement": "line-center", "text-max-angle": 60})
    paint = {"text-color": "black"}
    if halo:
        paint.update(
            {
                "text-halo-width": 4 if scene == "wide" else 1.5,
                "text-halo-color": "white",
                "text-halo-blur": 1.5 if scene == "blur" else 0,
            }
        )
    line = [
        [i * 360 / (512 * 32768), 0.00037 * math.cos(i / 52)]
        for i in range(-140, 141, 14)
    ]
    data = {
        "type": "Feature",
        "properties": {},
        "geometry": {"type": "LineString", "coordinates": line}
        if curve
        else {"type": "Point", "coordinates": [0, 0]},
    }
    doc = {
        "version": 8,
        "font-faces": {
            "Demo": "asset://fonts/"
            + ("NotoSansJP-Regular.otf" if scene == "cjk" else "NotoSans-Regular.ttf")
        },
        "sources": {"s": {"type": "geojson", "data": data}},
        "layers": [
            {
                "id": "bg",
                "type": "background",
                "paint": {"background-color": "#888888" if halo else "#ffffff"},
            },
            {
                "id": "text",
                "type": "symbol",
                "source": "s",
                "layout": layout,
                "paint": paint,
            },
        ],
    }
    path = Path("results/styles") / (scene + ".json")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(doc))
    return str(path)


def camera(scene):
    return (
        scene
        if scene in ["pan", "curve", "pitch", "zoom", "large", "tiny"]
        else "rotate"
    )


def render(scene, mode):
    steps = int(os.getenv("SAMPLES", "20"))
    out = Path("results/quality") / scene / mode
    if (out / f"{steps - 1:03}.png").exists():
        return
    ref = mode in ["ref", "check"]
    actual = {"ref": "slug", "check": "mask"}.get(mode, mode)
    print(scene, mode, flush=True)
    run(
        actual,
        {
            "SCENE": camera(scene),
            "STYLE": style(scene),
            "STEPS": str(steps),
            "SAVE": str(out),
            "DPR": "12" if ref else "2",
        },
    )
    if ref:
        from PIL import Image

        for f in out.glob("*.png"):
            im = Image.open(f)
            assert im.size == (4608, 2208)
            im.resize((768, 368), Image.Resampling.BOX).save(f)


if __name__ == "__main__":
    for scene in sys.argv[1:]:
        for m in os.getenv("MODES", "ref " + " ".join(modes)).split():
            render(scene, m)
