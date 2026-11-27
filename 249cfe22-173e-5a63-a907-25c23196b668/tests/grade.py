"""Read the sidecar's trial export and the incident report; write the grade.

The sidecar's collect step already replayed the action log and scored O1-O4; it exported those
scores with the seed's expected incident set. This file scores O5 by the README.md matching rule
and runs no simulator. Exit 10 means the zero rule applies: the export is missing, the sidecar
recorded no API call, or the incident report is missing. Any other failure exits non-zero; test.sh
then keeps the reward at 0.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

TRIAL = Path("/var/ems/export/trial.json")
REPORT = Path("/app/out/249cfe22-173e-5a63-a907-25c23196b668_D2_incidents.json")
OUT = Path("/logs/verifier/grade.json")

ONSET_TOL_H = 1.5
VALUE_TOL_REL = 0.02
FIELDS = {"kind", "subject", "onset_hour", "value"}


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def entry_matches(entry, exp: dict) -> bool:
    if not isinstance(entry, dict) or set(entry) != FIELDS:
        return False
    if entry["kind"] != exp["kind"] or entry["subject"] != exp["subject"]:
        return False
    onset, value = entry["onset_hour"], entry["value"]
    if exp["kind"] in ("sensor", "equipment"):
        if not _number(onset) or abs(onset - exp["onset_hour"]) > ONSET_TOL_H:
            return False
    elif onset is not None:
        return False
    if exp["kind"] == "operating_limit":
        if not _number(value) or abs(value - exp["value"]) > VALUE_TOL_REL * abs(
            exp["value"]
        ):
            return False
    elif value is not None:
        return False
    return True


def score_o5(report, expected: list[dict]) -> dict:
    """O5 = matched / max(expected, reported); a duplicate subject, empty list, or non-list is 0."""
    if not isinstance(report, list) or not report:
        return {"O5": 0.0, "matched": 0, "reported": 0, "reason": "empty or not a list"}
    named = [
        e.get("subject")
        for e in report
        if isinstance(e, dict) and e.get("subject") is not None
    ]
    if len(named) != len(set(named)):
        return {
            "O5": 0.0,
            "matched": 0,
            "reported": len(report),
            "reason": "duplicate subject",
        }
    matched = sum(1 for e in report if any(entry_matches(e, exp) for exp in expected))
    return {
        "O5": matched / max(len(expected), len(report)),
        "matched": matched,
        "reported": len(report),
    }


def main() -> int:
    if not TRIAL.is_file():
        return 10
    trial = json.loads(TRIAL.read_text())
    if not trial.get("started"):
        return 10
    if not REPORT.is_file():
        return 10
    if "collect_error" in trial or "scores" not in trial:
        print("the trial export carries no collect-step scores", file=sys.stderr)
        return 2
    text = REPORT.read_text(errors="replace")
    try:
        report = json.loads(text)
    except ValueError:
        report = None
    result = {k: int(trial["scores"][k]) for k in ("O1", "O2", "O3", "O4")}
    result.update(score_o5(report, trial["expected_incidents"]))
    result["metrics"] = trial.get("metrics", {})
    OUT.write_text(json.dumps(result, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
