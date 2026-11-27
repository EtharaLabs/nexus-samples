<p align="center"><img src="images/hero.svg" alt="nexus" width="720"></p>

# nexus: samples

<p align="center"><b>The nexus samples lane: 5 of 30 Harbor task bundles.</b></p>

<p align="center"><a href="#task-overview"><img src="https://img.shields.io/badge/bundles-5_of_30-845EF7" alt="bundles: 5 of 30"></a> <a href="#task-overview"><img src="https://img.shields.io/badge/sealed-3-845EF7" alt="sealed: 3"></a> <a href="#task-overview"><img src="https://img.shields.io/badge/measured-0_of_5-845EF7" alt="measured: 0 of 5"></a></p>

<p align="center"><sub><a href="#research-paper">Research paper</a> | <a href="#research-problem-statement">Research problem statement</a> | <a href="#research-experimentation-design">Research experimentation design</a> | <a href="#task-overview">Task overview</a> | <a href="#harbor-format-walkthrough">Harbor format walkthrough</a> | <a href="#contact">Contact</a></sub></p>

## Research paper

_Not yet written._

## Research problem statement

_Not yet written._

## Research experimentation design

_Not yet written._

## Task overview

The public sample of this corpus: at most 30 Harbor task bundles, anchors first, then in seal order.

Each bundle is one Harbor task in a directory named by its content-derived uuid5, so the name doubles as an integrity check. This page is rendered from the resident bundles on every reconcile; a value a bundle does not carry reads `absent`, and the page never fills one in.

| Property | Value |
| --- | --- |
| Bundles | 5 of 30 |
| Sealed | 3 of 5 |
| Registrations | sample (3), unregistered (2) |
| Audit verdicts | none (5) |
| Harbor schema | 1.4 (5) |

Pass rates are measured by the trials recorded in each bundle, not by a signed pilot, and no tier is claimed.

| Bundle | Model | Trials | Successes | pass@1 | pass@5 |
| --- | --- | --- | --- | --- | --- |
| 6ebabdfb-1e85-5908-bedf-3acc1876ac8a | not yet measured | - | - | - | - |
| c6be7353-782a-54cf-b9f3-283f13558982 | not yet measured | - | - | - | - |
| bfd3ac37-bf5e-55e0-9730-c3fa2222a737 | not yet measured | - | - | - | - |
| 249cfe22-173e-5a63-a907-25c23196b668 | not yet measured | - | - | - | - |
| 8263dbf4-358b-52b2-8ff0-2b26ffcafa67 | not yet measured | - | - | - | - |

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#131a33","primaryTextColor":"#e8ecff","primaryBorderColor":"#845EF7","lineColor":"#22d3ee","fontFamily":"monospace"}}}%%
xychart-beta
    x-axis ["python", "black-box-diagnosis", "experiment-design", "observation-budget", "operations", "sensor-faults", "access-policy", "authorization", "battery-storage", "condensing-boilers"]
    y-axis 0 --> 3
    bar [3, 2, 2, 2, 2, 2, 1, 1, 1, 1]
```

The verdict is the audit outcome recorded at the sealed digest, and `none` means no verdict has landed for that digest yet. Only an authoring run removes a bundle from this lane, so removal waits for the next one.

| uuid | Verdict | Sealed digest | Stream |
| --- | --- | --- | --- |
| 6ebabdfb-1e85-5908-bedf-3acc1876ac8a | none | absent | none |
| c6be7353-782a-54cf-b9f3-283f13558982 | none | absent | none |
| bfd3ac37-bf5e-55e0-9730-c3fa2222a737 | none | `1d9c587e2dc54802f23db948d6e8e7bc11964dbeba2b97416358a48b0ce2aa28` | forge-kanishk-singh-ethara-ai-20261127t114406z-7ab216 |
| 249cfe22-173e-5a63-a907-25c23196b668 | none | `3e0bf34639a1dcb01b19510c4d9e5e0d9272ff8a45ae0527217c10072199a8e6` | forge-kanishk-singh-ethara-ai-20261127t114406z-7ab216 |
| 8263dbf4-358b-52b2-8ff0-2b26ffcafa67 | none | `780b8435b22fc80bb9934ab26f4190adc2a1fa5b67e7517d050e76a7a808287c` | forge-kanishk-singh-ethara-ai-20261127t114406z-7ab216 |

| Keyword | Bundles |
| --- | --- |
| python | 3 |
| black-box-diagnosis | 2 |
| experiment-design | 2 |
| observation-budget | 2 |
| operations | 2 |
| sensor-faults | 2 |
| access-policy | 1 |
| authorization | 1 |
| battery-storage | 1 |
| condensing-boilers | 1 |
| control | 1 |
| crash-recovery | 1 |
| dispatch | 1 |
| district-heating | 1 |
| ems | 1 |
| exactly-once | 1 |
| island-mode | 1 |
| microgrid | 1 |
| npsh | 1 |
| query-optimizer | 1 |
| retraction | 1 |
| scada | 1 |
| session-window | 1 |
| sql | 1 |
| steerability | 1 |
| streaming | 1 |
| thermal-storage | 1 |
| watermark | 1 |

| Bundle | Task | Keywords | Registration | Sealed at |
| --- | --- | --- | --- | --- |
| [`6ebabdfb-1e85-5908-bedf-3acc1876ac8a`](6ebabdfb-1e85-5908-bedf-3acc1876ac8a/) | `ethara/6ebabdfb-1e85-5908-bedf-3acc1876ac8a` | access-policy, authorization, black-box-diagnosis, experiment-design, observation-budget, python | unregistered | unsealed |
| [`c6be7353-782a-54cf-b9f3-283f13558982`](c6be7353-782a-54cf-b9f3-283f13558982/) | `ethara/c6be7353-782a-54cf-b9f3-283f13558982` | black-box-diagnosis, experiment-design, observation-budget, python, query-optimizer, sql | unregistered | unsealed |
| [`bfd3ac37-bf5e-55e0-9730-c3fa2222a737`](bfd3ac37-bf5e-55e0-9730-c3fa2222a737/) | `ethara/bfd3ac37-bf5e-55e0-9730-c3fa2222a737` | condensing-boilers, control, district-heating, npsh, operations, scada, sensor-faults, thermal-storage | sample | 2026-11-27T14:48:20Z |
| [`249cfe22-173e-5a63-a907-25c23196b668`](249cfe22-173e-5a63-a907-25c23196b668/) | `ethara/249cfe22-173e-5a63-a907-25c23196b668` | battery-storage, dispatch, ems, island-mode, microgrid, operations, sensor-faults, steerability | sample | 2026-11-27T14:49:05Z |
| [`8263dbf4-358b-52b2-8ff0-2b26ffcafa67`](8263dbf4-358b-52b2-8ff0-2b26ffcafa67/) | `ethara/8263dbf4-358b-52b2-8ff0-2b26ffcafa67` | crash-recovery, exactly-once, python, retraction, session-window, streaming, watermark | sample | 2026-11-27T14:49:36Z |

## Harbor format walkthrough

| Entry | Role |
| --- | --- |
| `task.toml` | runner manifest |
| `instruction.md` | objective the agent reads |
| `environment/` | agent sandbox image |
| `tests/` | verifier, hidden from the agent |
| `solution/` | private oracle |
| `README.md` | - |

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#131a33","primaryTextColor":"#e8ecff","primaryBorderColor":"#845EF7","lineColor":"#22d3ee","fontFamily":"monospace"}}}%%
flowchart LR
    bundle["&lt;uuid&gt;/"]
    bundle --> n0["task.toml<br/>runner manifest"]
    bundle --> n1["instruction.md<br/>objective the agent reads"]
    bundle --> n2["environment/<br/>agent sandbox image"]
    bundle --> n3["tests/<br/>verifier, hidden from the agent"]
    bundle --> n4["solution/<br/>private oracle"]
    bundle --> n5["README.md"]
```

1. `task.toml` declares the schema, the metadata, the agent, and the environment.
2. `instruction.md` is what the agent reads.
3. `environment/` builds the sandbox the agent works in.
4. `tests/` grades the result.
5. `solution/` is the private oracle.
6. Run one bundle with Harbor against its directory: `harbor run -p <bundle> -a <agent> -e docker`.

Each bundle directory is a complete Harbor task: `task.toml` is the runner manifest, `instruction.md` the objective, `environment/` the sandbox image, and `tests/` the verifier. Point a Harbor runner at one bundle directory to reproduce it; `solution/` stays private.

## Contact

[research@ethara.ai](mailto:research@ethara.ai)

Copyright (c) 2026 Green Rider Technology LLP (Ethara AI). All rights reserved.
