import json
import os
import subprocess
import sys

modes = os.getenv(
    "PATHS",
    "base slug cpu mask gpu gmask hybrid auto route large sdf cpuwide cpu2 double sharp select lean edge thin crisp geom near local lite",
).split()


def run(m, env):
    r = subprocess.run(
        ["./" + ("base" if m == "base" else "src") + "-bin"],
        env=dict(os.environ, MLN_RENDER_BACKEND="webgpu", PATH_MODE=m, **env),
        text=True,
        capture_output=True,
        check=False,
    )
    if r.returncode or "ERROR" in r.stderr or "ERROR" in r.stdout or "WARN" in r.stdout:
        print(r.stdout[-1500:], r.stderr[-1500:], flush=True, file=sys.stderr)
        if r.returncode or "ERROR" in r.stdout + r.stderr:
            raise SystemExit(1)
    return r.stdout


if __name__ == "__main__":
    for scene in sys.argv[1:]:
        for i in range(2):
            for m in modes[:: 1 if i == 0 else -1]:
                r = run(
                    m, {"SCENE": scene, "STEPS": "120", "LAPS": "3", "DESKTOP": "1"}
                )
                row = json.loads(r.split("RESULT ")[1])
                print(json.dumps(row), flush=True)
