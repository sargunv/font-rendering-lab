"""Render the same color glyphs with CPU rasterization and paint programs."""

import hashlib
import json
import shutil
import tempfile
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from run import run

fonts = {
    "Noto-COLRv1.ttf": "0ae57fe58645638523ba35f388d93739d292539a9acb84df5700c81b1e1a28d2",
    "NotoColorEmoji.ttf": "72a635cb3d2f3524c51620cdde406b217204e8a6a06c6a096ff8ed4b5fd6e27b",
}
snapshot = "c54d0403431b73953292bfbe5738be5225783fcaafef2319c9387e065482d0fa"
cases = {
    "shield": ("shields.ttf", "#12 #34", 51),
    "paint": ("color.ttf", "RWTDOK", 28),
    "emoji": ("Noto-COLRv1.ttf", "🚗🚦🌲", 39),
}


def draw(case, mode, font, text, size, temp):
    folder = Path("results/color") / case / mode
    folder.mkdir(parents=True, exist_ok=True)
    style = {
        "version": 8,
        "font-faces": {"Color": "asset://" + font},
        "sources": {
            "s": {"type": "geojson", "data": {"type": "Point", "coordinates": [0, 0]}}
        },
        "layers": [
            {
                "id": "text",
                "type": "symbol",
                "source": "s",
                "layout": {
                    "text-font": ["Color"],
                    "text-field": text,
                    "text-size": size,
                    "text-rotation-alignment": "map",
                    "text-pitch-alignment": "viewport",
                    "text-max-width": 50,
                },
                "paint": {"text-color": "#1559b3" if case == "shield" else "#df4123"},
            }
        ],
    }
    path = folder / "style.json"
    path.write_text(json.dumps(style))
    run(
        "base" if mode == "raster" else "slug",
        {
            "SCENE": "rotate",
            "STYLE": str(path),
            "SAVE": str(folder),
            "STEPS": "20",
            "DPR": "2",
            "MLN_BENCH_FIXTURES": str(temp),
        },
    )


@contextmanager
def color_assets():
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        assets = temp / snapshot
        assets.mkdir()
        shutil.copy("src/tools/bench/fixtures.json", assets / "fixtures.json")
        (assets / "styles").mkdir()
        (assets / "styles/liberty.json").write_text(
            '{"version":8,"sources":{},"layers":[]}'
        )
        for name in ["shields.ttf", "color.ttf"]:
            shutil.copy(
                Path("src/tools/render-test/testdata/mln-rs/assets/glyphs") / name,
                assets,
            )
        for name, checksum in fonts.items():
            font = Path("extra-fonts") / name
            if not font.exists():
                font.parent.mkdir(exist_ok=True)
                urllib.request.urlretrieve(
                    "https://raw.githubusercontent.com/googlefonts/noto-emoji/v2.051/fonts/"
                    + name,
                    font,
                )
            assert hashlib.sha256(font.read_bytes()).hexdigest() == checksum
            shutil.copy(font, assets)
        yield temp


if __name__ == "__main__":
    with color_assets() as temp:
        for scene, (font, text, size) in cases.items():
            for mode in ("raster", "direct"):
                print(scene, mode, flush=True)
                draw(scene, mode, font, text, size, temp)
            if scene == "emoji":
                draw(scene, "bitmap", "NotoColorEmoji.ttf", text, size, temp)
