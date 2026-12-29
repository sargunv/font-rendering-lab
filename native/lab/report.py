import base64
import csv
import io
import json
from pathlib import Path

from PIL import Image
from run import modes

root = Path("results")
labels = {
    "base": "Original 24 px SDF",
    "slug": "Direct Slug",
    "cpu": "Demand CPU SDF",
    "local": "CPU geometric SDF",
    "lite": "Tuned CPU SDF",
    "crisp": "GPU geometric SDF",
    "mask": "CPU coverage",
    "gmask": "GPU coverage",
    "gpu": "GPU SDF · original AA",
    "hybrid": "Slug fill + SDF halo",
    "auto": "Orientation · fill",
    "route": "Orientation · both",
    "large": "Magnified · fill",
    "select": "4× bucket · both",
    "cpuwide": "Wide SDF margin",
    "cpu2": "48 px floor",
    "double": "Double density",
    "sharp": "48 px · sharp fill",
    "sdf": "CPU SDF · RGBA",
    "lean": "Narrower fill",
    "edge": "Narrower both",
    "thin": "Extra narrow",
    "geom": "CPU geometric · global",
    "near": "CPU near-edge",
    "ref": "6× reference",
}
assert set(labels) == set(modes + ["ref"])
scenes = {
    "sf": "San Francisco",
    "jp": "Tokyo",
    "tilt": "Tilted SF",
    "rotate": "Rotation",
    "curve": "Curved street",
    "cjk": "Japanese",
    "pitch": "Pitch",
    "zoom": "Zoom",
    "halo": "Halo",
    "wide": "Wide halo",
    "blur": "Blurred halo",
    "tiny": "11 px",
    "large": "65 px",
    "pan": "Subpixel pan",
}
devices = {
    "motogplay2024": "Moto G Play · 90 Hz",
    "SMA075M": "Samsung A07 · 90 Hz",
    "HBNLX9Hi": "Huawei · 120 Hz · 3.5×",
    "HBNLX9": "Huawei · 120 Hz · 2×",
    "linux": "Radeon 780M · desktop",
}
crop = {"sf": ("pan", 210, 613), "jp": ("tokyo", 233, 224), "tilt": ("turn", 194, 749)}
q = {
    r["scenario"] + "/" + r["method"]: [float(r["mae"]), float(r["temporal_mae"])]
    for r in csv.DictReader((root / "quality.csv").read_text().splitlines())
}
speed = {
    r["device"] + "/" + r["scene"] + "/" + r["path"]: [
        float(r[k] or 0)
        for k in ["ms_per_frame", "fps", "cold_map_ms", "glyph_bytes", "laps"]
    ]
    for r in csv.DictReader((root / "speed.csv").read_text().splitlines())
}


def data(im):
    out = io.BytesIO()
    im.save(out, format="PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def generate(compact):
    keys = ["base", "local", "slug", "crisp", "lite", "cpu"] if compact else modes
    shots = {}
    for sk in ["sf", "jp", "rotate", "curve", "wide"] if compact else scenes:
        shots[sk] = {}
        for m in keys if sk in crop else keys + ["ref"]:
            if sk in crop:
                s, x, y = crop[sk]
                im = Image.open(root / "maps" / s / m / "000.png").convert("RGB")
                shots[sk][m] = [data(im.crop((x, y, x + 344, y + 146)))]
            else:
                if compact:
                    indices = [4 if sk != "curve" else 9]
                else:
                    indices = range(20)
                shots[sk][m] = [
                    data(
                        Image.open(root / "quality" / sk / m / f"{i:03}.png")
                        .convert("L")
                        .crop((220, 111, 564, 257) if compact else (0, 0, 768, 368))
                    )
                    for i in indices
                ]
    payload = {
        "shots": shots,
        "speed": speed,
        "q": q,
        "labels": labels,
        "scenes": scenes,
        "devices": devices,
        "compact": compact,
    }
    template = Path(__file__).with_name("report.html").read_text()
    standalone = """<style>:root{--border:#d0d6df;--muted-foreground:#526070;--chart-1:#317c76;--chart-2:#ca733d;--secondary:#edf0f4;--radius:8px;--foreground:#122538;--background:#fff;--font-sans:system-ui}body{max-width:980px;margin:24px auto;padding:0 12px;color:var(--foreground);font-family:system-ui}</style>"""
    (root / ("compact.html" if compact else "compare.html")).write_text(
        template.replace(
            "/*DATA*/", json.dumps(payload, separators=(",", ":"))
        ).replace("<!--EXTRA-->", standalone)
    )


generate(True)
generate(False)
