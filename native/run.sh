#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
unset PATHS MODES SCENE STYLE STEPS SAVE DESKTOP DPR LAPS SAMPLES
bash lab/build.sh base src
python lab/quality.py pan rotate pitch zoom curve cjk tiny large halo wide blur
MODES=check python lab/quality.py pan rotate pitch cjk tiny large
python lab/maps.py
python lab/verify.py
python lab/audit.py
python lab/metrics.py
PATHS="base cpu lean edge geom near slug gpu crisp select large auto local lite" python lab/hi.py >results/hi2.jsonl
python lab/run.py pan tokyo turn stock >results/final.jsonl
python lab/compute.py
python lab/report.py
