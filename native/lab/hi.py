import json

from run import modes, run

for i in range(2):
    for m in modes[:: 1 if i == 0 else -1]:
        r = run(m, {"SCENE": "pan", "STEPS": "120", "LAPS": "3", "DPR": "4"})
        row = json.loads(r.split("RESULT ")[1])
        row["scene"] = "4x"
        print(json.dumps(row), flush=True)
