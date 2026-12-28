# Peer Field · a verifiable agent handoff
**Lane 3 | Apache-2.0 candidate | Offline replay**

An agent inherits a conclusion. Can it distinguish what it actually received, trace that conclusion to its evidence, and adapt to changed assumptions without seeing the original conversations?

Peer Field is a small local-first reference implementation for **traceable knowledge handoffs**: a shared event ledger, distinct peer views, recursive derivations, and inheritance by a fresh model context. The reviewer has a navigable graph, real Knolo exchange artifacts, an open skills-only pack, and official receipt verification. No hosted vector database, Hub account, paid model API, or new server is required.

## Try it
Open `visual/recorded.html` in a browser (works offline, no build). Select checkpoint 2 and Peer C: C received the derived 24-second recurrence, not the two raw inputs. Click the recurrence; its two parent IDs are intentionally unavailable. Switch to the whole field to traverse those parents. Select checkpoint 6 and Peer D: navigate from the inherited plan to its parents, inspect a portable query receipt, and compare three actual recorded model responses. I and II are brief foundation tests in the same viewer; the full raw synthetic artifacts and scripts remain in separate folders.

## What is useful for a Knolo host?
- The host can hand off a compact, version-pinned image without replaying a full dialogue.
- A receiving agent can inspect direct evidence and distinguish a derived record from an upstream reference it cannot resolve.
- Preserve disagreement and old assumptions instead of silently overwriting records.
- On a changed task, a fresh context can cite an inherited source and explicitly supersede an old conclusion. A contributor may use the included handoff rule card in another host.
- The browser is a **recorded replay**, not a live agent host, private ACL enforcement, or a replacement for Knolo.

## Three progressively stronger experiments

| Experiment | What actually ran | Observable result |
| --- | --- | --- |
| I — Selective exchange | 2 isolated Knolo peers; scripted decisions; 4 transfers | 2 W × 3 h = 6 Wh; new conflicting 3 W input produces HOLD and retains historical result; invented local-only event never exported |
| II — Independent perspectives | 2 independently initialized conversational AI contexts; host relays only recovered fields; 3 transfers | both derive 1.5 s lag; one suggests advancing projection, other delaying sound; proposals not physical tests |
| III — Recursive integration and inheritance | 4 independent model contexts and 2 fresh controls, 13 actual local signed image transfers | nine events inherited by D; with reveal period changed to 14 s and stop 47 s, D calculates 24 s / phase +10 s and 168 s unshifted, cites inherited IDs and marks old timing conclusions superseded |

The original III run derives 24 s from 8/12 s observations, passes only that derivation to C, receives C's 72 s result, then incorporates a 60 s stop and adjustable reveal phase. A and B derive 24/+6 and 48/+12. C returns a fixed-phase next event of 96 s. D subsequently receives the nine accumulated records in one image, including source and parent IDs. Its changed problem has a new answer not present in those records. No-pack control abstains; flat-summary control also calculates the new answer but cannot cite event IDs. **The controls show provenance value, not unique reasoning ability.**

## Reproduce

Tested on Linux, Node 24.24.0, npm 11.21.3, Python 3.12.16, OpenSSL. Requires loopback ports for exchange replay; Node 22.19+ is recommended. Pinned CLI 6.2.13, box 0.1.4, MCP 0.2.6. Dependency installation accesses npm; all subsequent verification is local-only.

```sh
npm ci --ignore-scripts --no-audit --no-fund
python3 verify.py
python3 verify_experiment3.py
node test_field.js
python3 test_integrity.py
python3 replay_all.py
```

- verify.py independently re-queries nine records from the exact inherited exchange image, verifies all ten portable receipt bundles against the curated skills image using published CLI, and mounts that pack with actual stdio MCP to retrieve all twenty cited ranges. It checks exact normalized event agreement.
- verify_experiment3.py independently enumerates timing results and validates the archived visibility/lineage and control results.
- test_field.js tests lens visibility, locked references, parent navigation and edge derivation from the recorded journal.
- replay_all.py copies the recorded experiment fixtures into a temporary directory and runs all three actual local exchange scripts, so original artifacts remain byte-for-byte intact. Fresh ephemeral signing/TLS keys are generated; receipt IDs differ across runs. The 21 + 12 + 49 transport/behavior assertions and 16 independent timing/lineage assertions pass. Recorded model outputs are supplied as replay inputs, not generated afresh. Source scripts use loopback only.

## Knolo submission artifacts

The original inherited image and the curated contest pack serve different purposes. The former contains the actual nine wire events sent from A to D; the latter is a skills-only projection of those exact recovered events plus an original general handoff procedure, created with `knolo-box build/export --scope skills`. The contest pack is locally mounted over MCP and has ten portable query receipts. It contains **no private memory, credentials, dialogues, or transcripts**. The source archive includes short, synthetic task replies for auditing the recorded AI experiment; not personal user chat or private model instructions.

- Image: `pack/skills.v5`
- SHA-256: `06e6fe0094745ad0b62dc7d7d580a3eee85924479cb1d874de8133a39e46cb0b`
- stateRoot: `sha256-21e47710ac4108483d30add5869bef3e14479dc5d2fbe1e43a55021c6c6953b2`
- License: Apache-2.0 (see LICENSE; candidate pending entrant rights confirmation).
- All queries, receipts, verify/cite output: `evidence/`; exact digest/pin/proof index `evidence/manifest.json`.
- One example:
```sh
npx --no-install knolo receipt verify evidence/ab-common.receipt.json --pack pack/skills.v5
npx --no-install knolo receipt cite evidence/ab-common.receipt.json --pack pack/skills.v5
```
- `python3 verify.py --build` can rebuild the pack and regenerate the portable receipts from the skills directory (run on a disposable copy, because fresh receipt metadata overwrites the archived proof). `python3 build_view.py` regenerates the browser data from the archived trace and proof files.

Original run artifacts:
- `results/` I, `model-results/` II, `experiment3-results/` III, including signed recipient receipts, public keyrings, exchanged images, traces, exact IDs and SHA-256. No ephemeral private keys.
- `visual/` browser replay; pure navigation core and graph tests.
- `skills/` nine original synthetic event cards and a host handoff rule.
- `evidence/` contest pack query evidence, deterministic checks.

## What this does not establish
The exchange signatures and official receipts prove transport/record integrity and replayable query evidence, not the physical truth of a claim. The model replies are actual isolated conversational AI outputs, recorded during the prior experiments; a host mediated their messages and normalized their outputs, rather than autonomous model processes calling network clients. The synthetic observations, scope policy, deterministic arithmetic evaluation, orchestration and visual playback are scripted. No model weights or persistent identities were transferred, no live installation was measured, no population-level reasoning improvement is claimed. Knolo's existing exchange API does the transport; the project adds a reusable event-level handoff pattern and inspectable lineage around it.

AI disclosure: OpenAI conversational AI and coding automation authored, implemented, and tested this original candidate at the user's request. Actual model replies are separated from scripted behavior. The human entrant must confirm the license and take responsibility for publication. No external submission has been made.

Upstream references: [Knolo Challenge #294](https://github.com/HiveForensics-AI/knolo-core/issues/294), [peer exchange guide](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/agents-sharing-knowledge.md), [receipt workflow](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md).
