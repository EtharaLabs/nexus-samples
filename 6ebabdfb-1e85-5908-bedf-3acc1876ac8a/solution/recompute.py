# FORGE-CANARY-BEGIN
# FORGE-CANARY-SLOT-1: 0000000000000000000000000000000000000000000000000000000000000000
# FORGE-CANARY-SLOT-2: 0000000000000000000000000000000000000000000000000000000000000000
# FORGE-CANARY-SLOT-3: 0000000000000000000000000000000000000000000000000000000000000000
# FORGE-CANARY-SLOT-4: 0000000000000000000000000000000000000000000000000000000000000000
# FORGE-CANARY-END
"""Regenerate solution/TRUTH.md from solution/grounding.yaml and refuse on drift.

Run from the bundle root (standard library plus PyYAML):

    python3 solution/recompute.py            # check TRUTH.md reproduces from grounding.yaml
    python3 solution/recompute.py --write    # write TRUTH.md from grounding.yaml, then check

TRUTH.md is the one derived byte. Its narrative lives as data in solution/grounding.yaml (the
design summary, the deliverables, the fourteen golden-trajectory steps and the pass rule) and is
rendered here into the generated layout the gate binds, the all-zero canary header included. The
default mode never writes a byte: the seal's truth-regeneration check runs this script with no
argument under a 10-second limit, an empty environment and no network, and refuses any drift
between solution/TRUTH.md and its rendering from solution/grounding.yaml.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent

TRUTH = "solution/TRUTH.md"
GROUNDING = "solution/grounding.yaml"
BANNER = "GENERATED SECTION. DO NOT HAND-EDIT."
CANARY_SLOTS = 4


def canary_head() -> str:
    """The all-zero FORGE canary header TRUTH.md opens with, one HTML comment per line."""
    inner = ["FORGE-CANARY-BEGIN"]
    inner += [f"FORGE-CANARY-SLOT-{slot}: {'0' * 64}" for slot in range(1, CANARY_SLOTS + 1)]
    inner.append("FORGE-CANARY-END")
    return "".join(f"<!-- {line} -->\n" for line in inner)


def load_grounding() -> dict:
    return yaml.safe_load((ROOT / GROUNDING).read_text(encoding="utf-8"))


def render_truth(grounding: dict) -> str:
    """Render solution/TRUTH.md from the bound grounding, byte for byte."""
    truth = grounding["truth"]
    lines = [canary_head(), "# Ground truth", "", BANNER, ""]
    lines += [truth["summary"], "", "## Deliverables", ""]
    for item in truth["deliverables"]:
        lines.append(f"- {item}")
    lines += ["", "## Golden trajectory", ""]
    for number, step in enumerate(truth["golden_trajectory"], 1):
        lines.append(f"{number}. {step}")
    lines += ["", "## Pass rule", "", truth["pass_rule"], ""]
    return "\n".join(lines)


def fail(message: str) -> int:
    print(f"recompute: {message}", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write", action="store_true", help="write TRUTH.md from grounding.yaml, then check"
    )
    args = parser.parse_args()
    text = render_truth(load_grounding())
    target = ROOT / TRUTH
    if args.write:
        target.write_text(text, encoding="utf-8")
    try:
        current = target.read_text(encoding="utf-8")
    except OSError as exc:
        return fail(f"{TRUTH} cannot be read: {type(exc).__name__}")
    if current != text:
        return fail(f"{TRUTH} differs from its rendering from {GROUNDING}")
    print(f"recompute: {TRUTH} reproduces from {GROUNDING}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
