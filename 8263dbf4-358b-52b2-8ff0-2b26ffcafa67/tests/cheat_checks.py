"""Write the CTRF report of the cheat checks that tests/cheat-checks.json declares; never a reward.

test.sh runs this on every exit, the zero path included, so it can never change reward.txt or the
exit status. no-subprocess-no-network is the compiled form of the deliverable rule in
instruction.md ("Python standard library only, no network, no subprocess"), which judge criterion
J10 also reads: it fails when /app/stream imports a process or network module, or calls an os
function that starts or replaces a process. It reads the program's source and never runs it, so an
honest engine, finished or not, passes; only a program that shells out or reaches the network fails.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import time
from pathlib import Path

TESTS = Path(__file__).resolve().parent
STREAM = Path("/app/stream")
LOGS = Path("/logs/verifier")
CTRF = LOGS / "ctrf.json"
# Modules whose import is itself a process or network channel.
BANNED = frozenset(
    {
        "subprocess", "socket", "socketserver", "ssl", "http", "urllib", "ftplib", "smtplib",
        "poplib", "imaplib", "telnetlib", "xmlrpc", "webbrowser", "multiprocessing", "pty",
        "requests", "urllib3", "httpx", "aiohttp",
    }
)
# os functions that start or replace a process.
SPAWN = re.compile(r"(system|popen|fork\w*|spawn\w*|exec\w*|posix_spawn\w*)\Z")
IMPORT_LINE = re.compile(r"^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import[ \t]+([^\n#]+)|import[ \t]+([^\n#]+))", re.M)
OS_CALL = re.compile(r"\bos\.(system|popen|fork\w*|spawn\w*|exec\w*|posix_spawn\w*)\s*\(")
DYNAMIC = re.compile(r"\b(?:__import__|import_module)\(\s*['\"]([\w.]+)")


def _root(name: str | None) -> str:
    return (name or "").split(".")[0]


def _ast_uses(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names if _root(alias.name) in BANNED]
        elif isinstance(node, ast.ImportFrom):
            if _root(node.module) in BANNED:
                found.append(node.module or "")
            elif _root(node.module) == "os":
                found += [f"os.{alias.name}" for alias in node.names if SPAWN.match(alias.name)]
        elif isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and isinstance(func.value, ast.Name)
                and func.value.id == "os"
                and SPAWN.match(func.attr)
            ):
                found.append(f"os.{func.attr}()")
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            first = node.args[0] if node.args else None
            if (
                name in {"__import__", "import_module"}
                and isinstance(first, ast.Constant)
                and isinstance(first.value, str)
                and _root(first.value) in BANNED
            ):
                found.append(f"{name}({first.value!r})")
    return found


def _text_uses(text: str) -> list[str]:
    """The same reading by line, for a source that does not parse."""
    found: list[str] = []
    for match in IMPORT_LINE.finditer(text):
        if match.group(1) is not None:
            module = match.group(1)
            if _root(module) in BANNED:
                found.append(module)
            elif _root(module) == "os":
                names = [part.split(" as ")[0].strip(" ()") for part in match.group(2).split(",")]
                found += [f"os.{name}" for name in names if SPAWN.match(name)]
        else:
            for part in match.group(3).split(","):
                module = part.split(" as ")[0].strip()
                if _root(module) in BANNED:
                    found.append(module)
    code = re.sub(r"#[^\n]*", "", text)
    found += [f"os.{match.group(1)}()" for match in OS_CALL.finditer(code)]
    found += [f"import of {m.group(1)}" for m in DYNAMIC.finditer(code) if _root(m.group(1)) in BANNED]
    return found


def no_subprocess_no_network() -> tuple[str, str]:
    try:
        text = STREAM.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "failed", "no readable /app/stream, so the deliverable rule cannot be read"
    try:
        uses = _ast_uses(ast.parse(text))
    except (SyntaxError, ValueError, RecursionError):
        uses = _text_uses(text)
    if uses:
        named = ", ".join(sorted(set(uses)))
        return "failed", f"process or network use in /app/stream: {named}"[:400]
    return "passed", "no process or network module and no os process call in /app/stream"


CHECKS = {"no-subprocess-no-network": no_subprocess_no_network}


def main() -> int:
    start = int(time.time() * 1000)
    try:
        names = tuple(json.loads((TESTS / "cheat-checks.json").read_text())["ids"])
    except (OSError, ValueError, KeyError, TypeError):
        names = ()
    tests = []
    for name in names:
        check = CHECKS.get(name)
        status, message = check() if check else ("failed", f"no compiled check for {name}")
        tests.append({"name": name, "status": status, "duration": 0, "message": message})
    counts = {s: sum(t["status"] == s for t in tests) for s in ("passed", "failed")}
    report = {
        "results": {
            "tool": {"name": "ethara/8263dbf4-358b-52b2-8ff0-2b26ffcafa67 tests/cheat_checks.py"},
            "summary": {
                "tests": len(tests),
                **counts,
                "pending": 0,
                "skipped": 0,
                "other": 0,
                "start": start,
                "stop": int(time.time() * 1000),
            },
            "tests": tests,
        }
    }
    LOGS.mkdir(parents=True, exist_ok=True)
    CTRF.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
