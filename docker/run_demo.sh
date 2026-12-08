#!/bin/bash
# Default demo: gown + shorts force-map estimation with the shipped pretrained LSTMs, headless.
OUT=${1:-/out}
mkdir -p "$OUT"
export CUDA_VISIBLE_DEVICES=""
python -c "import keras, theano, numpy; print '[demo] keras %s, theano %s (device %s), numpy %s' % (keras.__version__, theano.__version__, theano.config.device, numpy.__version__)" 2>&1 | grep demo
pass=0
for task in gown shorts; do
  /opt/lf/docker/xrun.sh python /opt/lf/docker/demo_forcemaps.py $task "$OUT" > /tmp/$task.log 2>&1
  grep -v -E "^\[\[|Screenshot saved|^Using Theano" /tmp/$task.log | tail -25
  grep -q "$task RESULT: PASS" /tmp/$task.log && pass=$((pass+1))
done
if [ $pass -eq 2 ]; then echo "[demo] RESULT: PASS (gown + shorts; outputs in $OUT)"; else echo "[demo] RESULT: FAIL ($pass/2 tasks passed)"; exit 1; fi
