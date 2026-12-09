#!/bin/bash
# Binary reward (task.toml reward_type = "binary", Reward Kit 0.2.4). grade.py re-runs
# every finding against the shipped engine, the reference and the seven single-fix
# variants and writes the twelve compiled items tests/test_output.py reads: the seven
# defects, minimality in rows, schema and statement, reproduction and boundary. Reward Kit
# scores them with tests/reward-compiled.toml (test_output only, all-pass), so the reward
# is 1 only when all twelve pass with the precision gate clear.
# FAIL-CLOSED: /logs/verifier/reward.txt starts at 0. A missing findings.json, a grade.py
# failure, a compiled item that fails, a Reward Kit failure or a score below 1.0 writes 0
# and exits non-zero through fault().
# After a passing trial's reward is written, the weight-0 judge of tests/judge.toml runs
# (tests/reward.toml gives it weight 0.0), bounded to 600 s and writing its scores under
# /logs/verifier/judge/. The judge runs as the same user as this script, so once it has
# exited the reward already decided is written again and the exit status already decided
# is kept: the judge never changes either.
set -uo pipefail
logs=/logs/verifier
rk=$logs/rewardkit.json
judge=/workspace/judge
mkdir -p "$logs" "$judge"
rm -f /logs/verifier/reward.txt "$rk" "$logs/reward.json" "$logs/reward-details.json" "$logs/grade.json" "$logs/ctrf.json"
echo 0 >/logs/verifier/reward.txt

fault() {
  echo "$1; the reward stays 0"
  rm -f "$logs/reward.json"
  echo 0 >/logs/verifier/reward.txt
  exit 1
}

# On every exit, the zero path included, grade.py writes the CTRF report of the cheat checks
# tests/cheat-checks.json declares to /logs/verifier/ctrf.json; it reads grade.json and never a reward.
trap 'python3 /tests/grade.py ctrf >>"$logs/grade.log" 2>&1' EXIT

FINDINGS=/app/out/findings.json
LOG=/results/calls.jsonl
if [ ! -f "$FINDINGS" ]; then
  printf '{"items":{},"compiled":0.0,"gate":{"ok":false,"false_claims":["no findings.json was written"]}}\n' \
    >"$logs/grade.json"
  fault "no findings.json was written"
fi
[ -f "$LOG" ] || LOG=/dev/null

cp "$FINDINGS" "$judge/findings.json"
cp "$LOG" "$judge/calls.jsonl"
cp /tests/DESIGN.md "$judge/DESIGN.md"
chmod 0755 "$judge"
chmod 0644 "$judge/findings.json" "$judge/calls.jsonl" "$judge/DESIGN.md"

# Reassemble the engine trees before the grader runs. /build ships only the full
# base engine shipped/; each milestone and reference tree is stored as its unified
# diff from shipped/ under /tests/patches/. Seed every tree from shipped/ and apply
# its diff. The baked /build is read-only to the verifier uid, so assemble into a
# writable copy and grade that; the reassembled trees are byte-identical to the ones
# grade.py read before. apply_diff.py applies each diff; the verifier image ships no diff tool.
BUILD=/tmp/tarn-build
rm -rf "$BUILD"
mkdir -p "$BUILD"
cp -R /build/shipped "$BUILD/shipped" || fault "could not stage shipped/"
for pf in /tests/patches/*; do
  d=${pf##*/}
  d=${d%.*}
  cp -R /build/shipped "$BUILD/$d" || fault "could not seed build/$d"
  python3 /tests/apply_diff.py "$pf" "$BUILD/$d" || fault "could not reassemble build/$d"
done

python3 /tests/grade.py --findings "$FINDINGS" --build "$BUILD" --log "$LOG" \
  --budget "${TARND_BUDGET:-250}" --out "$logs/grade.json" >"$logs/grade.log" 2>&1 \
  || { cat "$logs/grade.log"; fault "grade.py failed"; }
cat "$logs/grade.log"

python3 -c 'import json, sys; r = json.load(open(sys.argv[1])); sys.exit(not (r["gate"]["ok"] and r["items"] and all(v >= 1.0 for v in r["items"].values())))' "$logs/grade.json" \
  || fault "a compiled item failed or the precision gate is not clear"

scratch=/tmp/rk
rm -rf "$scratch" && mkdir -p "$scratch"
cp /tests/test_output.py "$scratch/" && cp /tests/reward-compiled.toml "$scratch/reward.toml"
timeout 1500 rewardkit "$scratch" --workspace /workspace --output "$rk" >"$logs/rewardkit.log" 2>&1 \
  || { tail -40 "$logs/rewardkit.log"; fault "Reward Kit failed"; }
python3 -c 'import json, sys; sys.exit(json.load(open(sys.argv[1]))["reward"] < 1.0 - 1e-9)' "$rk" \
  || fault "Reward Kit score below 1.0, or no readable score"
rm -f "$logs/reward.json"
echo 1 >/logs/verifier/reward.txt
echo "reward: 1"
# Weight-0 judge (tests/judge.toml, judge = 0.0 in tests/reward.toml): it runs only after
# /logs/verifier/reward.txt is final, writes only under /logs/verifier/judge/, is bounded to 600 s,
# and its outcome is ignored, so it can never change reward.txt or the exit status.
judge_dir=/logs/verifier/judge
rm -rf /tmp/rk-judge "$judge_dir"
mkdir -p /tmp/rk-judge "$judge_dir"
{ cp /tests/test_output.py /tests/reward.toml /tests/judge.toml /tmp/rk-judge/ \
  && timeout -k 10 600 rewardkit /tmp/rk-judge --workspace /workspace --output "$judge_dir/rewardkit.json"; } \
  >"$judge_dir/rewardkit.log" 2>&1 \
  || echo "the judge did not complete; it carries weight 0, so the reward is the compiled all-pass" >>"$judge_dir/rewardkit.log"
# The judge has exited: write the reward already decided again, whatever the judge left.
chmod u+rwx "$logs" 2>/dev/null
rm -f /logs/verifier/reward.txt
echo 1 >/logs/verifier/reward.txt
exit 0
