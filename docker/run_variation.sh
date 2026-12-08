#!/bin/bash
# Reduced Fig. 12 reproduction: run_variation.sh [N positions per speed] [task]
N=${1:-4}
TASKS=${2:-"gown shorts"}
export CUDA_VISIBLE_DEVICES=""
for t in $TASKS; do
  python /opt/lf/docker/variation_subset.py $t $N 2>&1 | grep -E "^\[var\]|Error|error"
done
mkdir -p /out 2>/dev/null && cp -r /opt/lf/physx_simulation/pysim/comparison /out/ 2>/dev/null || true
