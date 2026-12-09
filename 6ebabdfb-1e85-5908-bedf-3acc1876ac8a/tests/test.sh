#!/bin/bash
# Binary reward (task.toml reward_type = "binary", Reward Kit 0.2.4). grade.py re-runs
# every finding against the reference, the shipped engine and the twelve single-fix
# variants, stages the judge's inputs, and writes the twenty compiled items
# tests/test_output.py reads. Reward Kit scores them with tests/reward-compiled.toml
# (test_output only, all-pass), so the reward is 1 only when all twenty pass with the
# precision gate clear.
# FAIL-CLOSED: /logs/verifier/reward.txt starts at 0. A missing or invalid findings.json
# (grade.py's gate is then not clear), a grade.py failure, a compiled item that fails, a
# Reward Kit failure or a score below 1.0 writes 0 and exits non-zero through fault().
# After a passing trial's reward is written, the weight-0 judge of tests/judge.toml runs
# (tests/reward.toml gives it weight 0.0), bounded to 600 s and writing its scores under
# /logs/verifier/judge/. The judge runs as the same user as this script, so once it has
# exited the reward already decided is written again and the exit status already decided
# is kept: the judge never changes either.
#
# The grader's own files are found beside this script, and the judge's inputs are staged
# in judge/ under the working directory. Three locations are Harbor's: the directory it
# reads the reward from, and the two places it puts the artifacts task.toml collects.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
logs=/logs/verifier
rk=$logs/rewardkit.json
judge=judge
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
LOG=/srv/results/calls.jsonl
[ -f "$FINDINGS" ] || echo "no findings.json was written"
[ -f "$LOG" ] || LOG=""

python3 "$here/grade.py" --findings "$FINDINGS" --build "$here/build" --log "$LOG" \
  --budget "${WARDD_BUDGET:-240}" --judge-dir "$judge" \
  --out "$logs/grade.json" >"$logs/grade.log" 2>&1 \
  || { cat "$logs/grade.log"; fault "grade.py failed"; }
cat "$logs/grade.log"
[ -f "$logs/grade.json" ] || fault "grade.py wrote no grade.json"

python3 - "$logs/grade.json" <<'PY'
import json
import sys

report = json.load(open(sys.argv[1]))
for name, score in report.get("items", {}).items():
    print(f"  {name:30s} {score:.0f}")
for rec in report.get("findings", []):
    notes = [f"{k}={rec[k]}" for k in ("verdict", "expected_ok", "observed_ok") if k in rec]
    print(f"  finding {rec.get('index')}: " + " ".join(str(n) for n in notes))
PY

python3 -c 'import json, sys; r = json.load(open(sys.argv[1])); i = r.get("items", {}); sys.exit(not (r.get("gate", {}).get("ok") and len(i) == 20 and all(v >= 1.0 for v in i.values())))' "$logs/grade.json" \
  || fault "a compiled item failed or the precision gate is not clear"

# Reward Kit reads the compiled items from grade.json beside test_output.py.
scratch=/tmp/rk
rm -rf "$scratch" && mkdir -p "$scratch"
cp "$here/test_output.py" "$logs/grade.json" "$scratch/" && cp "$here/reward-compiled.toml" "$scratch/reward.toml"
REWARD_SCOPE=full timeout 1500 rewardkit "$scratch" --workspace . --output "$rk" >"$logs/rewardkit.log" 2>&1 \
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
{ cp "$here/test_output.py" "$here/reward.toml" "$here/judge.toml" "$logs/grade.json" /tmp/rk-judge/ \
  && REWARD_SCOPE=full timeout -k 10 600 rewardkit /tmp/rk-judge --workspace . --output "$judge_dir/rewardkit.json"; } \
  >"$judge_dir/rewardkit.log" 2>&1 \
  || echo "the judge did not complete; it carries weight 0, so the reward is the compiled all-pass" >>"$judge_dir/rewardkit.log"
# The judge has exited: write the reward already decided again, whatever the judge left.
chmod u+rwx "$logs" 2>/dev/null
rm -f /logs/verifier/reward.txt
echo 1 >/logs/verifier/reward.txt
exit 0
