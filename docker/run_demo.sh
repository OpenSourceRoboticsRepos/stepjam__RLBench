#!/bin/bash
# Default demo: (1) census of all tasks/variations, (2) motion-planned demos for a sample of tasks.
set -u
cd /rlbench
OUT=${DEMO_OUT:-/out}; mkdir -p $OUT
TASKS=${DEMO_TASKS:-"reach_target push_button pick_and_lift pick_up_cup stack_blocks open_drawer close_drawer open_box take_lid_off_saucepan put_item_in_drawer turn_tap slide_block_to_target insert_onto_square_peg put_groceries_in_cupboard light_bulb_in sweep_to_dustpan"}
export DISPLAY=:99
Xvfb :99 -screen 0 1280x1024x24 +extension GLX -nolisten tcp >/tmp/xvfb.log 2>&1 &
sleep 2
glxinfo -B 2>/dev/null | grep -E "renderer string|version string" | sed 's/^/[demo] /'
rc=0
if [ "${DEMO_CENSUS:-1}" = "1" ]; then
  rm -f $OUT/census.json
  python3 docker/census.py $OUT/census.json 2>&1 | grep --line-buffered -v "^QStandardPaths"
  [ -s $OUT/census.json ] || rc=1
fi
python3 docker/demos.py --tasks $TASKS --episodes ${DEMO_EPISODES:-1} --variations ${DEMO_VARIATIONS:-2} \
  --image_size ${DEMO_IMAGE_SIZE:-128} --out $OUT 2>&1 | grep --line-buffered -v "^QStandardPaths"
python3 - "$OUT" <<'PY'
import json, sys
d = json.load(open(sys.argv[1] + '/demo_results.json'))['results']
ok = sum(1 for r in d.values() if r['success'] > 0)
att = sum(r['attempts'] for r in d.values()); suc = sum(r['success'] for r in d.values())
print(f'[demo] tasks with >=1 successful demo: {ok}/{len(d)}; demos {suc}/{att} attempts ({suc/max(att,1):.2f})')
sys.exit(0 if ok >= 0.8 * len(d) else 1)
PY
[ $? -eq 0 ] || rc=1
[ $rc -eq 0 ] && echo "[demo] RESULT: PASS" || echo "[demo] RESULT: FAIL"
exit $rc
