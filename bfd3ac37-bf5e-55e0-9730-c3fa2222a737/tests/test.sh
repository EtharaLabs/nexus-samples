#!/bin/bash
# Binary reward (Reward Kit 0.2.4). tests/reward.toml scores the all-pass of the compiled items
# O1-O5 of tests/test_output.py, so the reward is 1 only when every compiled item passes, and 0
# otherwise.
# grade.py reads the scada-sim collect step's export (O1-O4 from its replay, the expected
# incident set, and the request log) and scores the incident report (O5); no simulator runs here.
# The reward goes to /logs/verifier/reward.txt and starts at 0 (fail-closed): the zero rule (no
# API call recorded, or no incident report), a missing or invalid export, a grade.py failure, a
# Reward Kit failure, or a score below 1.0 leaves 0 and exits non-zero.
# Reward Kit's reward goes to rewardkit.json; its reward-details.json stays in /logs/verifier.
# On every exit, the zero path included, grade.py writes the CTRF report of the cheat checks that
# tests/cheat-checks.json declares to /logs/verifier/ctrf.json; it never writes a reward.
set -uo pipefail
logs=/logs/verifier
rk=$logs/rewardkit.json
mkdir -p "$logs"
rm -f /logs/verifier/reward.txt "$logs/reward.json" "$rk" "$logs/reward-details.json" "$logs/grade.json" "$logs/ctrf.json"
trap 'python3 /tests/grade.py ctrf >>"$logs/grade.log" 2>&1' EXIT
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
# The tolerance only absorbs float rounding.
python3 -c 'import json, sys; sys.exit(json.load(open(sys.argv[1]))["reward"] < 1.0 - 1e-9)' "$rk" \
  || fail "Reward Kit score below 1.0, or no readable score; reward 0"
echo 1 >/logs/verifier/reward.txt
exit 0
