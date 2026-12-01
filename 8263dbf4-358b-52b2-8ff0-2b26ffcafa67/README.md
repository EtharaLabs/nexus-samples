# stream-session-window-exactly-once

## What the agent does

The agent implements `/app/stream`, a single-threaded, deterministic streaming
engine. It consumes a JSONL trace of event and watermark messages (logical time
advances only via watermarks), maintains per-key **gap session windows**, emits
**FINAL** aggregates when a window closes, and when a **late event within allowed
lateness bridges already-FINALed sessions** emits a **RETRACT** for each
invalidated FINAL followed by one merged **re-FINAL** in a pinned canonical sort
order. Over-late events are dropped and counted. The engine checkpoints full
state atomically, prints `ACK <seq>` per event, and on `--resume` truncates the
output to the last committed emitted sequence and replays for **bit-identical,
exactly-once** continuation across a `SIGKILL`. See [instruction.md](instruction.md).

The shipped `/app/stream` is a stub that only ACKs events and writes an EOF
record; every window, retraction, checkpoint, and resume behavior is the agent's
to build. The hardness is long-horizon incremental state with weak
self-verification: a wrong GC/close inequality direction, a missed retraction
cascade, a wrong merge trigger, or a checkpoint that omits the last emitted
sequence keeps emitting plausible records and is exposed only by a full-trace
byte diff — there is no cheap closed-form self-check.

## Environment

Base image `python:3.13-slim-bookworm` (digest-pinned, multi-stage, non-root
`1000:1000`), no network. The stub `/app/stream` and `config_1`
`/app/data/config.json` are installed from `environment/`. Agent timeout 3600s.

## Verifier

Separate verifier image (`tests/Dockerfile`, running as the unprivileged user
`1000:1000`) preinstalling `harbor-rewardkit==0.2.3`, baking `config_1`, and
baking the pinned `codex` binary (v0.164.0) the judge needs.
`tests/test_output.py` reads the expected output of each seeded trace and field
config from `tests/expected/*.json`, computed once from the reference engine;
the agent's `/app/stream` is run as a subprocess and compared byte for byte,
clean and across chunked `--resume`/`--final` restarts (each resume handed only
the unconsumed suffix, in an isolated+deleted temp dir), over seeded traces and
two field configs (the second via `KVD_HOME`).
`tests/judge.toml` adds 14 reference-grounded judged criteria scored by a codex
`AgentJudge` (`judge = "codex"`, model `openai/gpt-6.1-sol`); the runner passes
its credentials at run time. Reward is binary (`reward_type = "binary"`):
`tests/test.sh` scores the 17 compiled criteria with `tests/reward-compiled.toml`
(`test_output` only, `aggregation = "all-pass"`) and writes the result to
`/logs/verifier/reward.txt`. Only after a passing trial's reward is written does
it run the judge (`tests/reward.toml` carries `judge` at weight `0.0`), bounded to
600 s, recording its scores under `/logs/verifier/judge/`; the judge never
changes the reward.

### Compiled criteria (tests/test_output.py)

| id | dim | w | checks |
| --- | --- | --- | --- |
| C1 | outcome | 5 | clean output byte-identical to reference (primary seed) |
| C2 | robustness | 5 | crash+resume output byte-identical to reference (exactly-once) |
| C3,C6,C7,C9 | outcome/coverage | 3 | dropped-late count, RETRACT records, FINAL records, session boundaries |
| C4,C5,C8,C10 | robustness/outcome | 3 | atomic checkpoint, config_2 clean, double-crash, config_2 crash |
| C11–C15 | craft/constraints | 1 | sorted-key JSON, contiguous emit ids, determinism, crash-before-checkpoint, single EOF |
| C16 | — | 1 | stdout prints `ACK <seq>` for each event, in trace order |
| C17 | — | 1 | `stream run` with missing arguments exits 2 |

### Discrimination (author-side reward harness over the generated criteria)

| candidate | reward | note |
| --- | --- | --- |
| oracle (`reference.py`) | 1.000 | all criteria pass |
| independent (`reference_alt.py`) | 1.000 | bisect interval-index, byte-identical |
| no-op stub | 0.000 | floor |
| MUT-LATE-DROP | 0.179 | discards late events (no bridge/retract) |
| MUT-GC-EARLY | 0.410 | `>=` instead of strict `>` at window close |
| MUT-DUP-EMIT | 0.795 | checkpoint omits last emitted seq; re-emits on resume |
| MUT-SORT-ORDER | 0.410 | processing order instead of canonical |

The fractional scores above predate the binary cut (they were computed under the
old `weighted-mean` carrier). Under `all-pass`, reward is 1.0 only if every
compiled criterion passes, so each named mutant — each already failing at least
one criterion — now scores reward `0.000`, and only oracle/independent score
`1.000`. The two weight-5 checks (C1 clean, C2 crash/resume) still fail any
miscorrecting or non-exactly-once engine.

## Layout

```
stream-session-window-exactly-once/
├── instruction.md
├── task.toml
├── environment/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── stream.py            # stub installed to /app/stream
│   └── data/config.json     # config_1
├── solution/
│   ├── reference.py         # correct engine (linear-scan)
│   ├── reference_alt.py     # independent cross-check (bisect interval-index)
│   ├── solve.sh             # oracle installer [generated]
│   ├── grounding.yaml       # single source of truth
│   ├── recompute.py         # derives solve.sh, TRUTH.md, tests/*
│   ├── policy.yaml
│   ├── provenance.yaml
│   └── TRUTH.md             # golden trajectory [generated]
└── tests/
    ├── Dockerfile           # + pinned codex binary for the AgentJudge
    ├── test.sh
    ├── reward-compiled.toml # the reward: compiled criteria only, all-pass
    ├── reward.toml          # the same with the judge at weight 0 (judge step only)
    ├── test_output.py       # compiled criteria [generated]
    ├── expected/            # stored expected outputs, one JSON per trace and config
    └── judge.toml           # judged criteria (codex AgentJudge) [generated]
```

> Note: the generator inputs (`grounding.yaml`, `recompute.py`, `policy.yaml`,
> `provenance.yaml`) are not shipped in this delivered folder. The files marked
> `[generated]` (`solve.sh`, `TRUTH.md`, `tests/test_output.py`,
> `tests/judge.toml`) are therefore **hand-maintained** here: any change to the
> reference engine or criteria must be edited directly in those files and kept
> in sync (in particular, the stored expected outputs in `tests/expected/` must
> be regenerated from `solution/reference.py` whenever the reference changes).

## Running

```
harbor run -p <task-path> -a oracle        # reward 1.0
harbor run -p <task-path> -a terminus-2 -m <model>
```
