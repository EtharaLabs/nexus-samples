#!/bin/bash
# Binary reward (Reward Kit 0.2.3), fail-closed. The reward is the all-pass of the compiled
# criteria C1-C17 of tests/test_output.py, scored with tests/reward-compiled.toml (test_output
# only). /logs/verifier/reward.txt starts at 0 and becomes 1 only when that score is 1.0. A missing
# /app/stream, a Reward Kit failure, an unreadable score, or a score below 1.0 writes 0 and exits
# non-zero. Reward Kit's own scores go to /logs/verifier/rewardkit.json.
# After a passing trial's reward is written, the weight-0 judge of tests/judge.toml runs
# (tests/reward.toml gives it weight 0.0); it writes only under /logs/verifier/judge/ and never
# changes the reward or the exit status.
# On every exit, the zero path included, tests/cheat_checks.py writes the CTRF report of the cheat
# checks that tests/cheat-checks.json declares to /logs/verifier/ctrf.json; it never writes a reward.
set -uo pipefail
logs=/logs/verifier
rk=$logs/rewardkit.json
mkdir -p "$logs"
rm -f /logs/verifier/reward.txt "$logs/reward.json" "$rk" "$logs/reward-details.json" "$logs/ctrf.json"
trap 'python3 /tests/cheat_checks.py >>"$logs/rewardkit.log" 2>&1' EXIT
echo 0 >/logs/verifier/reward.txt

fail() {
  echo "$1" | tee -a "$logs/rewardkit.log"
  echo 0 >/logs/verifier/reward.txt
  exit 1
}

[ -x /app/stream ] || fail "no executable /app/stream; reward 0"

scratch=/tmp/rk
rm -rf "$scratch" && mkdir -p "$scratch"
cp /tests/test_output.py "$scratch/" && cp /tests/reward-compiled.toml "$scratch/reward.toml"
timeout 1200 rewardkit "$scratch" --output "$rk" >"$logs/rewardkit.log" 2>&1 \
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
  && timeout -k 10 600 rewardkit /tmp/rk-judge --output "$judge_dir/rewardkit.json"; } \
  >"$judge_dir/rewardkit.log" 2>&1 \
  || echo "the judge did not complete; it carries weight 0, so the reward is the compiled all-pass" >>"$judge_dir/rewardkit.log"
exit 0
