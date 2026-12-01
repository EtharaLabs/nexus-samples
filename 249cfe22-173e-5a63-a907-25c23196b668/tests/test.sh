#!/bin/bash
# Island microgrid verifier (Reward Kit 0.2.4). grade.py reads the ems-sim collect step's export
# (O1-O4 from its replay, and the expected incident set) and scores the incident report (O5); no
# simulator runs here. Reward is the binary all-pass of the compiled items O1-O5 (tests/reward.toml).
# FAIL-CLOSED: /logs/verifier/reward.txt starts at 0 and becomes 1 only when Reward Kit's reward is
# 1.0. A missing or invalid export, a missing API call, a missing incident report, or any grader or
# Reward Kit failure writes 0 and exits non-zero. rewardkit.json holds Reward Kit's own scores.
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
cp /tests/test_output.py "$scratch/" && cp /tests/reward-compiled.toml "$scratch/reward.toml"
REWARD_SCOPE=full timeout 1200 rewardkit "$scratch" --workspace /workspace --output "$rk" >"$logs/rewardkit.log" 2>&1 \
  || fail "Reward Kit failed; reward 0"
python3 -c 'import json, sys; sys.exit(json.load(open(sys.argv[1]))["reward"] < 1.0 - 1e-9)' "$rk" \
  || fail "Reward Kit score below 1.0, or no readable score; reward 0"
echo 1 >/logs/verifier/reward.txt
# Weight-0 judge (tests/judge.toml, judge = 0.0 in tests/reward.toml): it runs only after
# /logs/verifier/reward.txt is final, writes only under /logs/verifier/judge/, is bounded to 600 s,
# and its outcome is ignored, so it can never change reward.txt or the exit status.
judge_dir=/logs/verifier/judge
rm -rf /tmp/rk-judge "$judge_dir"
mkdir -p /tmp/rk-judge "$judge_dir"
{ cp /tests/test_output.py /tests/reward.toml /tests/judge.toml /tmp/rk-judge/ \
  && REWARD_SCOPE=full timeout -k 10 600 rewardkit /tmp/rk-judge --workspace /workspace --output "$judge_dir/rewardkit.json"; } \
  >"$judge_dir/rewardkit.log" 2>&1 \
  || echo "the judge did not complete; it carries weight 0, so the reward is the compiled all-pass" >>"$judge_dir/rewardkit.log"
exit 0
