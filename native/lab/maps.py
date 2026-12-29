from pathlib import Path

from run import modes, run

for scene in ["pan", "tokyo", "turn", "stock"]:
    for m in modes:
        d = Path("results/maps") / scene / m
        if not (d / "000.png").exists():
            print(scene, m, flush=True)
            run(m, {"SCENE": scene, "STEPS": "1", "SAVE": str(d)})
