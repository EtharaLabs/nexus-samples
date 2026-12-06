# GENERATED SECTION. DO NOT HAND-EDIT.
"""Compiled Reward Kit criteria for the exactly-once session-window task.

The expected output of each seeded trace under each field config is stored as
data in tests/expected/*.json, each record keyed by the sha256 of its trace and
its config; the agent's /app/stream is run as a subprocess and compared byte for
byte, clean and across deterministic chunked restarts (--resume/--final), over
seeded traces and two field configs. A trace or config with no stored record
fails its criterion.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from rewardkit import criterion

STREAM = "/app/stream"
PRIMARY = 0
RETRACT_SEED = 3
GC_BOUNDARY_SEED = 243
BRIDGE_SEED = 5
CRASH2 = 101
CRASH4 = 102
CRASH8 = 103
CRASH10 = 104
CRASH14 = 105
CFG1 = {'session_gap_ms': 30, 'allowed_lateness_ms': 60, 'checkpoint_interval': 7}
CFG2 = {'session_gap_ms': 50, 'allowed_lateness_ms': 100, 'checkpoint_interval': 5}

EXPECTED_DIR = Path("/tests/expected")


def _load_expected():
    table = {}
    for p in sorted(EXPECTED_DIR.glob("*.json")):
        rec = json.loads(p.read_text())
        table[(rec["trace_sha256"], json.dumps(rec["config"], sort_keys=True))] = rec["output"].encode("utf-8")
    return table


_EXPECTED = _load_expected()


def _gen(seed, n_events=120):
    import random
    rng = random.Random(seed)
    keys = ["a", "b", "c"]
    lines = []
    seq = 0
    wm = 0
    cur = 0
    for _ in range(n_events):
        cur += rng.randrange(0, 25)
        if rng.random() < 0.45:
            wm = max(wm, cur - rng.randrange(0, 40))
            lines.append({"type": "watermark", "ts": wm})
        k = rng.choice(keys)
        if rng.random() < 0.30:
            ts = max(0, wm - rng.randrange(0, 90))
        else:
            ts = cur
        lines.append({"type": "event", "key": k, "ts": ts, "val": rng.randrange(-20, 50), "seq": seq})
        seq += 1
    for _ in range(4):
        wm += rng.randrange(20, 80)
        lines.append({"type": "watermark", "ts": wm})
    return lines


def _write_trace(seed):
    d = tempfile.mkdtemp(prefix="trace-", dir="/tmp")
    p = os.path.join(d, "trace.jsonl")
    with open(p, "w") as fh:
        for m in _gen(seed):
            fh.write(json.dumps(m) + "\n")
    return p


def _cfg_dir(cfg):
    d = tempfile.mkdtemp(prefix="cfg-", dir="/tmp")
    with open(os.path.join(d, "config.json"), "w") as fh:
        json.dump(cfg, fh)
    return d


def _env(cfg):
    e = dict(os.environ)
    e["KVD_HOME"] = _cfg_dir(cfg)
    return e


def _reference_bytes(trace, cfg):
    with open(trace, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    return _EXPECTED[(digest, json.dumps(cfg, sort_keys=True))]


def _total(trace):
    n = 0
    for ln in open(trace):
        if ln.strip():
            n += 1
    return n


def _clean(trace, env):
    d = tempfile.mkdtemp(prefix="run-", dir="/tmp")
    out = os.path.join(d, "out")
    ck = os.path.join(d, "ck")
    subprocess.run([STREAM, "run", trace, out, ck, "--final"], env=env, capture_output=True, timeout=600)
    data = open(out, "rb").read() if os.path.exists(out) else b""
    return data, out, ck


def _clean_cap(trace, env):
    d = tempfile.mkdtemp(prefix="run-", dir="/tmp")
    out = os.path.join(d, "out")
    ck = os.path.join(d, "ck")
    r = subprocess.run([STREAM, "run", trace, out, ck, "--final"], env=env, capture_output=True, timeout=600)
    return r.stdout.decode("utf-8", "replace"), r.returncode


def _crash(trace, env, boundaries):
    lines = [ln.strip() for ln in open(trace) if ln.strip()]
    shutil.rmtree(os.path.dirname(trace), ignore_errors=True)
    work = tempfile.mkdtemp(prefix="work-", dir="/tmp")
    out = os.path.join(work, "out")
    ck = os.path.join(work, "ck")
    bounds = [0] + list(boundaries) + [len(lines)]
    chunks = [lines[bounds[i]:bounds[i + 1]] for i in range(len(bounds) - 1)]
    for i, chunk in enumerate(chunks):
        cd = tempfile.mkdtemp(prefix="chunk-", dir="/tmp")
        cf = os.path.join(cd, "chunk")
        with open(cf, "w") as fh:
            fh.write("\n".join(chunk) + ("\n" if chunk else ""))
        args = [STREAM, "run", cf, out, ck]
        if i > 0:
            args.append("--resume")
        if i == len(chunks) - 1:
            args.append("--final")
        subprocess.run(args, env=env, capture_output=True, timeout=600)
        shutil.rmtree(cd, ignore_errors=True)
    data = open(out, "rb").read() if os.path.exists(out) else b""
    return data, out, ck


def _records(data, typ):
    rows = []
    for ln in data.decode().splitlines():
        o = json.loads(ln)
        if o.get("type") == typ:
            rows.append((o["key"], o["start"], o["end"], o["count"], o["sum"]))
    return rows


def _dropped(data):
    for ln in data.decode().splitlines():
        o = json.loads(ln)
        if o.get("type") == "EOF":
            return o["dropped_late"]
    return None


@criterion
def c1_clean_bytes(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    return got == _reference_bytes(tr, CFG1)


@criterion
def c2_crash_bytes(workspace: Path) -> bool:
    tr = _write_trace(CRASH2)
    ref = _reference_bytes(tr, CFG1)
    got, _, _ = _crash(tr, _env(CFG1), [_total(tr) // 2])
    return got == ref


@criterion
def c3_dropped_count(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    return _dropped(got) == _dropped(_reference_bytes(tr, CFG1))


@criterion
def c4_atomic_no_tmp(workspace: Path) -> bool:
    tr = _write_trace(CRASH4)
    ref = _reference_bytes(tr, CFG1)
    got, out, ck = _crash(tr, _env(CFG1), [_total(tr) // 2])
    if got != ref:
        return False
    if os.path.exists(ck + ".tmp"):
        return False
    try:
        for ln in got.decode().splitlines():
            json.loads(ln)
    except Exception:
        return False
    return len(got) > 0


@criterion
def c5_clean_config2(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG2))
    return got == _reference_bytes(tr, CFG2)


@criterion
def c6_retract_records(workspace: Path) -> bool:
    for seed in (RETRACT_SEED, GC_BOUNDARY_SEED):
        tr = _write_trace(seed)
        got, _, _ = _clean(tr, _env(CFG1))
        if _records(got, "RETRACT") != _records(_reference_bytes(tr, CFG1), "RETRACT"):
            return False
    return True


@criterion
def c7_final_records(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    return _records(got, "FINAL") == _records(_reference_bytes(tr, CFG1), "FINAL")


@criterion
def c8_double_crash(workspace: Path) -> bool:
    tr = _write_trace(CRASH8)
    ref = _reference_bytes(tr, CFG1)
    n = _total(tr)
    got, _, _ = _crash(tr, _env(CFG1), [n // 3, 2 * n // 3])
    return got == ref


@criterion
def c9_session_boundaries(workspace: Path) -> bool:
    tr = _write_trace(BRIDGE_SEED)
    got, _, _ = _clean(tr, _env(CFG1))
    ref = _reference_bytes(tr, CFG1)
    g = set((k, s, e) for (k, s, e, c, su) in _records(got, "FINAL"))
    r = set((k, s, e) for (k, s, e, c, su) in _records(ref, "FINAL"))
    return g == r


@criterion
def c10_crash_config2(workspace: Path) -> bool:
    tr = _write_trace(CRASH10)
    ref = _reference_bytes(tr, CFG2)
    got, _, _ = _crash(tr, _env(CFG2), [_total(tr) // 2])
    return got == ref


@criterion
def c11_json_sorted(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    if got != _reference_bytes(tr, CFG1):
        return False
    lines = got.decode().splitlines()
    if not lines:
        return False
    for ln in lines:
        try:
            o = json.loads(ln)
        except Exception:
            return False
        if json.dumps(o, sort_keys=True) != ln:
            return False
    return True


@criterion
def c12_emit_contiguous(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    if got != _reference_bytes(tr, CFG1):
        return False
    try:
        ids = [json.loads(ln)["emit"] for ln in got.decode().splitlines()]
    except Exception:
        return False
    return ids == list(range(1, len(ids) + 1)) and len(ids) > 0


@criterion
def c13_determinism(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    ref = _reference_bytes(tr, CFG1)
    a, _, _ = _clean(tr, _env(CFG1))
    b, _, _ = _clean(tr, _env(CFG1))
    return a == b and a == ref and len(a) > 0


@criterion
def c14_crash_before_ckpt(workspace: Path) -> bool:
    tr = _write_trace(CRASH14)
    ref = _reference_bytes(tr, CFG1)
    got, _, _ = _crash(tr, _env(CFG1), [1])
    return got == ref


@criterion
def c15_single_eof(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    got, _, _ = _clean(tr, _env(CFG1))
    if got != _reference_bytes(tr, CFG1):
        return False
    objs = [json.loads(ln) for ln in got.decode().splitlines()]
    if not objs:
        return False
    eofs = [o for o in objs if o.get("type") == "EOF"]
    return len(eofs) == 1 and objs[-1].get("type") == "EOF"


@criterion
def c16_ack_stream(workspace: Path) -> bool:
    tr = _write_trace(PRIMARY)
    so, _ = _clean_cap(tr, _env(CFG1))
    expected = ["ACK %d" % int(json.loads(l)["seq"])
                for l in open(tr) if l.strip() and json.loads(l)["type"] == "event"]
    return [x for x in so.splitlines() if x.strip()] == expected


@criterion
def c17_usage_exit2(workspace: Path) -> bool:
    r = subprocess.run([STREAM, "run"], env=_env(CFG1), capture_output=True, timeout=60)
    return r.returncode == 2


import rewardkit as rk
rk.c1_clean_bytes(weight=5)
rk.c2_crash_bytes(weight=5)
rk.c3_dropped_count(weight=3)
rk.c4_atomic_no_tmp(weight=3)
rk.c5_clean_config2(weight=3)
rk.c6_retract_records(weight=3)
rk.c7_final_records(weight=3)
rk.c8_double_crash(weight=3)
rk.c9_session_boundaries(weight=3)
rk.c10_crash_config2(weight=3)
rk.c11_json_sorted(weight=1)
rk.c12_emit_contiguous(weight=1)
rk.c13_determinism(weight=1)
rk.c14_crash_before_ckpt(weight=1)
rk.c15_single_eof(weight=1)
rk.c16_ack_stream(weight=1)
rk.c17_usage_exit2(weight=1)
