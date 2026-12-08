"""Apply a unified diff to a target tree, stdlib only, no relative imports.

test.sh seeds each engine tree from tests/build/shipped/, then applies that tree's
stored unified diff under tests/patches/ to turn it into the milestone or reference
engine. The verifier image (python:3.13-slim-bookworm) ships no diff tool, so the
reassembly uses this script. The diffs are ordinary unified diffs with a/ and b/
prefixes, so git apply -p1 applies them too.

    python3 apply_diff.py <diff-file> <target-root>
"""

import re
import sys
from pathlib import Path

_HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def parse(text):
    out = []
    rel = None
    hunks = None
    i = 0
    lines = text.splitlines(keepends=True)
    while i < len(lines):
        line = lines[i]
        if line.startswith("--- "):
            plus = lines[i + 1]
            if not plus.startswith("+++ "):
                raise SystemExit("malformed diff: --- without +++")
            rel = plus[4:].rstrip("\r\n")
            if rel.startswith("b/") or rel.startswith("a/"):
                rel = rel[2:]
            hunks = []
            out.append((rel, hunks))
            i += 2
            continue
        m = _HUNK.match(line)
        if m is not None:
            start = int(m.group(1))
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("@@") and not lines[i].startswith("--- "):
                body.append(lines[i])
                i += 1
            hunks.append((start, body))
            continue
        i += 1
    return out


def apply_one(original, hunks):
    orig = original.splitlines(keepends=True)
    result = []
    idx = 0
    for start, body in hunks:
        head = start - 1
        result.extend(orig[idx:head])
        idx = head
        j = 0
        while j < len(body):
            row = body[j]
            if row.startswith("\\"):
                j += 1
                continue
            tag, text = row[:1], row[1:]
            if j + 1 < len(body) and body[j + 1].startswith("\\"):
                text = text.rstrip("\n")
            if tag == " ":
                result.append(orig[idx])
                idx += 1
            elif tag == "-":
                idx += 1
            elif tag == "+":
                result.append(text)
            else:
                raise SystemExit(f"malformed hunk row: {row!r}")
            j += 1
    result.extend(orig[idx:])
    return "".join(result)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: apply_diff.py <diff-file> <target-root>")
    diff_text = Path(sys.argv[1]).read_text(encoding="utf-8")
    root = Path(sys.argv[2])
    for rel, hunks in parse(diff_text):
        target = root / rel
        target.write_text(apply_one(target.read_text(encoding="utf-8"), hunks), encoding="utf-8")


if __name__ == "__main__":
    main()
