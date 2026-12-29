from pathlib import Path

from PIL import Image, ImageChops
from run import modes, run

root = Path("results")
for case in [
    "pan",
    "rotate",
    "pitch",
    "cjk",
    "halo",
    "tiny",
    "wide",
    "zoom",
    "curve",
    "large",
    "blur",
]:
    for a, b in [("edge", "lite"), ("geom", "local")]:
        for n in range(20):
            d = root / "quality" / case
            x, y = (Image.open(d / m / f"{n:03}.png").convert("RGB") for m in [a, b])
            assert ImageChops.difference(x, y).getbbox() is None, (case, a, b, n)
print("440 outline-only renders identical between scoped and global AA")
for m in modes:
    d = Path("audit") / m
    run(m, {"SCENE": "pan", "STEPS": "1", "SAVE": str(d)})
    im = Image.open(d / "000.png").convert("RGB")
    expected = Image.open(root / "maps" / "pan" / m / "000.png").convert("RGB")
    assert ImageChops.difference(im, expected).getbbox() is None, m
print("All SF crops and full frames reproduced with final binary")
