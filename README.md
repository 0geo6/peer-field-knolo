# Peer Field — traceable knowledge handoff and correction

**Knolo Lane 3 · offline viewer · Apache-2.0 candidate**

A valid knowledge receipt can outlive a conclusion that used it. Peer Field combines real, pinned agent-to-agent knowledge exchange with an append-only dependency ledger that makes later contradictions, corrections and stale descendants explicit.

## 30-second review: Experience → Understand → Verify

Open [visual/experience.html](visual/experience.html) in a browser (local file; no build or network). The front door animates the existing recorded handoff: A and B contribute the 8 s and 12 s observations, a shared recurrence of 24 s emerges, and C receives the derived insight. Motion is an illustrative, time-compressed replay, not a new model or transport session.

- **Experience:** click Introduce contradiction → Apply explicit correction → Recompute. The original 24 s result and three descendants are blocked, then become stale; the new recurrence is 60 s and the exclusive stop leaves no eligible positive alignment. No new corrected result is sent to C. The original records remain visible.
- **Understand:** select a peer or an insight to see individual perspective, parents, conflicts, superseded observations and consequences. Inspect all normalized records.
- **Verify:** inspect the archived exact event and actual Knolo receipt summary, or an explicitly unsigned normalized draft; access the recorded model perspectives, full lab, JSON export and developer tools. Existing archived proof remains intact even when interactive descendants go stale.

The full original [correction and developer lab](visual/index.html) remains unmodified: inventory, custom JSON import/append/export, and complete dependency graph. The original [recorded replay](visual/recorded.html) remains unmodified. The front door calls the very same ledger and fixture steps, does not add a backend, perform new AI reasoning, or generate fresh signed evidence. Reduced-motion system preference skips animation; all states remain inspectable.

## Reuse the code, not just the visualization

`visual/ledger.js` is a dependency-free module used directly by the browser and by `ledger-cli.js` in Node. It provides `validate`, `evaluate`, `append` and `shareable`. It deliberately validates provenance structure, not factual truth or arbitrary domain formulas.

```js
const L = require("./visual/ledger.js");
const state = L.evaluate(require("./fixtures/inventory-corrected.json"));
console.log(state.counts, state.states);
```

### Data contract

A ledger is `{"format":"peer-field-ledger-v1","events":[...]}`. Each immutable event has exactly these fields:

```json
{
  "id":"stock-observed-2",
  "author":"Reviewer",
  "context":"warehouse-trial",
  "metric":"on_hand",
  "kind":"observation",
  "value":9,
  "scope":"shared",
  "parents":[],
  "supersedes":["stock-observed-1"]
}
```

- IDs, authors, context and metric are case-sensitive identifiers (1–64 ASCII alphanumeric characters, then dots, underscores, colons or hyphens permitted). Encode stable meaning/units in the metric and context. Each event must be at most 420 UTF-8 bytes when normalized, maximum 64 events and 16 references per list. Values may be bounded JSON values; integral numbers must be safely representable. For exact decimal or very large number semantics, use strings and a separate domain-specific validator. Equality is canonical JSON equality, not unit conversion or semantic equivalence.
- Observation events have no parents. Derived events require at least one preceding parent. A correction is a new event that explicitly supersedes prior IDs with the same context, metric, and kind. New facts do not overwrite old ones; a later correction does not revive earlier superseded records. Conflicting active observations of the same context and metric with different values block their descendants. Independent observations in another context or metric are not conflicts.
- Status: **current** (no lineage blocker found, not true/approved), **conflict** (incompatible active observations), **blocked** (depends on conflict), **stale** (depends on superseded parent, transitively), **superseded** (record replaced but preserved). When stale and blocked conditions coexist, both root-cause lists are retained. Relationships are explicit; the generic evaluator cannot infer missing lineage or the truth/authority of a correction.
- IDs must resolve in append order; duplicate IDs/references, missing parents or correction targets, cycles, wrong-context/metric/kind correction and shared references to local-only records are rejected. The browser is a single local ledger, not an access-control system. The replay separately depicts the actual recorded limited peer holdings.
- A complete ledger with only `scope: shared` is required for custom pack export. The exporter refuses local records and runs Knolo's skills-only export checks. Scope is not authorization or a substitute for screening secrets; only use material you are entitled to package and license. The converter does not post anywhere.

The two built-in domain calculators use the exact fixture and recompute only after explicit correction. A custom import is intentionally not fed into those formulas; developers supply their own domain validation and new derived values.

## Reproduce on a fresh machine

Tested Linux, Node 24.24.0, npm 11.21.3, Python 3.12.16, OpenSSL. Node 22.19+ recommended. Pinned public npm packages: CLI 6.2.13, box 0.1.4, MCP 0.2.6. No model API/account/Hub/hosted vector DB, no network after dependency installation (loopback only for exchange replay).

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
python3 replay_all.py
```

The test command runs:
- The reusable ledger's deterministic unit tests; independent Python closure oracle over 64 generated cases plus the five shipped fixtures; independent arithmetic enumeration.
- The original graph navigation assertions, altered-image rejection, and 16 archived reasoning/visibility checks.
- Real Knolo local verification of nine exact original inherited events, ten archived query receipts, 20 live retrieved ranges, and the separately generated custom inventory pack's eight receipts/16 live ranges.

`replay_all.py` performs all 20 real direct loopback exchanges using fresh ephemeral identities, copying the archived original data to a temporary directory without altering it. It checks 21 + 12 + 49 transport/behavior assertions and 16 semantic checks. It replays actual earlier model outputs as fixture input; it does not generate new responses. See [RECORDED-EXPERIMENTS.md](RECORDED-EXPERIMENTS.md) for the original details, controls, and artifacts.

### Build an actual Knolo pack from your own normalized JSON

```sh
node ledger-cli.js check fixtures/inventory-corrected.json
python3 custom_pack.py build fixtures/inventory-corrected.json --out my-proof --license Apache-2.0
python3 custom_pack.py verify my-proof
```

Use a new output directory. This local command runs the same ledger validator, refuses local-only input, builds/export skills-only with Knolo Box, mounts the resulting exact image over real stdio MCP, and performs a query for each unique indexed record. It exports official redacted portable receipt bundles, verifies and cites each with the published CLI, uses `knolo_get` to fetch every corresponding live range, and compares each recovered event **exactly** to normalized input. The second command re-verifies from disk without trusting the browser or rebuilding the image. Outputs include the normalized ledger, deterministic states, original skill cards, pack pin/policy, queries, receipts, verify/cite output, and a manifest. An incorrect claim still can have a valid retrieval receipt; proof does not establish truth.

The shipped `custom-proof/` is a real build of the independent inventory example, eight records including the two superseded and two stale records; its own eight receipts and sixteen live ranges verify. A two-record browser JSON export was also actually built and verified in a separate scratch directory; exact input and result are recorded in `fixtures/browser-export.json` and `evidence/browser-export-proof.json` (the supplemental inventory pack, not this short test, is shipped with full raw receipts).

## Contest pin and proof

Primary inheritance pack (unchanged):
- Path `pack/skills.v5`; SHA-256 `06e6fe0094745ad0b62dc7d7d580a3eee85924479cb1d874de8133a39e46cb0b`
- stateRoot `sha256-21e47710ac4108483d30add5869bef3e14479dc5d2fbe1e43a55021c6c6953b2`
- Ten official portable receipts, `evidence/manifest.json`.

Supplemental reusable JSON demonstration (same candidate, not a third entry):
- Path `custom-proof/pack/skills.v5`; SHA-256 `a06e8b5f024c4ee9a21dacda8c8e2c41aa9fbc92e447a36febc7f649a508778f`
- stateRoot `sha256-81908a7250c9060e952b4fab806adda28cb25f99e03dadb14f86ea01e16ee1e0`
- Eight official portable receipts, `custom-proof/manifest.json`.

Both images are skills-only export with no private memory, credentials or transcripts. Original rules and synthetic fixtures are prepared for Apache-2.0 contribution, pending human entrant rights confirmation. Example commands using locally installed CLI:

```sh
npx --no-install knolo receipt verify evidence/ab-common.receipt.json --pack pack/skills.v5
npx --no-install knolo receipt cite evidence/ab-common.receipt.json --pack pack/skills.v5
npx --no-install knolo receipt verify custom-proof/evidence/event-006.receipt.json --pack custom-proof/pack/skills.v5
npx --no-install knolo receipt cite custom-proof/evidence/event-006.receipt.json --pack custom-proof/pack/skills.v5
```

## What is actually demonstrated?

I (scripted decisions, real transport) retained incompatible observations and withheld a current answer. II (two separately initialized actual conversational AI contexts, real transport) converged on a 1.5 s lag but proposed distinct interventions. III (three distinct source contexts + a fresh inheritor, real transport) produced two generations of synthesis and transferred nine records in one verified image. The fresh model solved a changed task without prior dialogue; the blind control abstained and a plain-summary control did the arithmetic but could not cite IDs. These are single-run controls, not a statistical superiority claim.

The new lab is a **new, separately identified deterministic normalization of the nine shared record values** with append-only correction events. It is not a modification of the archived image or source model responses, not an actual new AI session, and not a claim that the original receipts certify new values. The independent Python oracle checks statuses and ancestor causes; the two domain checks separately establish the worked arithmetic. A valid receipt checks evidence retrieval, not model correctness, physical truth, authority, persistent model identity or cognitive enhancement.

AI disclosure: OpenAI conversational AI and coding automation authored, implemented and tested this original candidate at the human entrant's request. Earlier actual model outputs, scripted deterministic behavior and local Knolo verification are distinguished in source and UI. The human entrant must confirm rights and approve the public submission. No submission has been made.

Upstream: [Knolo Open-Source Challenge #294](https://github.com/HiveForensics-AI/knolo-core/issues/294), [direct agent exchange](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/agents-sharing-knowledge.md), [receipt workflow](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md).
