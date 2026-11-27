#!/bin/bash
# Island microgrid verifier (Reward Kit 0.2.4). grade.py reads the ems-sim collect step's export
# (O1-O4 from its replay, and the expected incident set) and scores the incident report (O5); no
# simulator runs here. Reward is the binary all-pass of the compiled items O1-O5 (tests/reward.toml).
# FAIL-CLOSED: /logs/verifier/reward.txt starts at 0 and becomes 1 only when Reward Kit's reward is
# 1.0. A missing or invalid export, a missing API call, a missing incident report, or any grader or
# Reward Kit failure writes 0 and exits non-zero. rewardkit.json holds Reward Kit's own scores.
set -uo pipefail
logs=/logs/verifier
rk=$logs/rewardkit.json
mkdir -p "$logs"
rm -f /logs/verifier/reward.txt "$logs/reward.json" "$rk" "$logs/reward-details.json" "$logs/grade.json"
echo 0 >/logs/verifier/reward.txt

fail() {
  echo "$1" >>"$logs/grade.log"
  echo 0 >/logs/verifier/reward.txt
  exit 1
}

python3 /tests/grade.py >"$logs/grade.log" 2>&1 || fail "grade.py exited $?: no valid trial export or incident report; reward 0"
[ -s "$logs/grade.json" ] || fail "grade.py wrote no grade; reward 0"

scratch=/tmp/rk
rm -rf "$scratch" && mkdir -p "$scratch"
cp /tests/test_output.py /tests/reward.toml "$scratch/"
REWARD_SCOPE=full timeout 1200 rewardkit "$scratch" --workspace /workspace --output "$rk" >"$logs/rewardkit.log" 2>&1 \
  || fail "Reward Kit failed; reward 0"
python3 -c 'import json, sys; sys.exit(json.load(open(sys.argv[1]))["reward"] < 1.0 - 1e-9)' "$rk" \
  || fail "Reward Kit score below 1.0, or no readable score; reward 0"
echo 1 >/logs/verifier/reward.txt
exit 0
