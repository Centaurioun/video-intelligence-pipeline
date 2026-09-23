# Gate-1 / Gate-2 Code Convergence and Disposition Analysis v1

**Canonical main frozen:** `01378575dddf4ac3bb84716db55599126daf7861`  
**Gate-1 controller frozen:** `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`  
**Gate-2 controller frozen:** `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`  
**Mode:** read-only analysis of product/controller history; this branch contains analysis artifacts only.

This analysis does **not** authorize or execute a merge, cherry-pick, rebase, product implementation, Gate execution/promotion, provider/model activity, protected-media work, destructive cleanup, branch deletion, or preservation-tag creation.

## Executive disposition

Neither controller branch should be merged wholesale.

Both branches preserve valid historical `M3_SYNTHETIC_READY` evidence already reconciled onto canonical main, but both diverged before substantial later product work. Gate-1 is 20 commits ahead / 93 behind current main; Gate-2 is 32 ahead / 93 behind, with common merge-base `2d9981c1de62b77df6b095aadbc72439a86356a3`.

The simplest future convergence is:

1. preserve both branches as history until bounded canonicalization is executed;
2. rebuild the still-needed Gate-1 comparison-contract layer against current contracts while reusing current representation/ranking primitives;
3. port only a very small Gate-2 measurement primitive if still useful, and reimplement the rest of the Gate-2 reliability apparatus around the current executable pipeline;
4. keep all scale mechanisms evidence-gated; current measurements do **not** justify ANN/vector DB, durable queue, Redis/Kafka, distributed leases, worker pools, or new cache infrastructure.

---

## Gate 1

### Frozen branch/head

- Branch: `controller/gate1/portfolio-v1`
- Head: `fdb39ea358cbf8690321df2790696669818d91d6`
- Merge-base with current main: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- Unique commits: **20**
- Behind current main: **93**
- Unique paths: **69**

Canonical main already reconciles Gate-1 as `M3_SYNTHETIC_READY`. Real benchmark, model/provider result, and winner evidence remain `NOT_OBSERVED`; the real-outcome frontier remains parked.

### Unique implementation surfaces

| Surface | What it contains | Future disposition | Confidence |
| --- | --- | --- | --- |
| Gate-local specs/plans/state/receipt | B-prime design, synthetic plans, M3 readiness provenance | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| `src/gate1/canonical_json.py` | deterministic JSON/JSONL/digests | `SUPERSEDED_BY_MAIN` | HIGH |
| `src/gate1/ranking.py` | exact cosine + deterministic ordering | `SUPERSEDED_BY_MAIN` | HIGH |
| `schemas/gate1/**` + `src/gate1/contracts/**` | comparison contract, capability descriptor, common envelope, policy/dependency validation | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| `src/gate1/evaluation.py` | validity/outcome separation, coverage/failure accounting | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| `src/gate1/artifacts.py`, `verify.py`, verifier script | closed artifact set, digest/reference closure, synthetic firewall, recomputation | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| fake adapter, synthetic runner, tests/fixtures | zero-provider synthetic protocol and accepted M3 test evidence | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| `requirements/gate1.lock` | synthetic test lock only | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| Gate-1 bootstrap `.gitignore` entry | controller-era local workspace ignore | `REMOVE_FROM_FUTURE_PRODUCT_SCOPE` | HIGH |

### Still-useful capabilities

The useful Gate-1 contribution is **not** a model/provider implementation. It is the benchmark-control layer:

- typed capability descriptors;
- common benchmark envelope separated from operation-specific payloads;
- one-material-axis comparison with pinned controls;
- source-disjointness and label firewall;
- effective policy eligibility;
- explicit failures/omissions rather than silent drops;
- separation of protocol validity from benchmark outcome;
- deterministic verification and rebuildability checks.

Those concepts remain suitable for Gate 1.

However, the old implementation is not a safe current authority surface. Its real-mode validation rejects the obsolete Gate-0 continuation SHA but otherwise accepts an arbitrary 40-hex Gate-0 SHA; it does not positively prove that the supplied SHA is the current validity-bearing prerequisite. That must be redesigned against the current Gate-0 Revision-18 lineage/outcome when real Gate-1 work is eventually authorized.

### Main equivalents

Current main already owns several low-level primitives that Gate-1 duplicated:

- `docs/architecture/CANONICAL_CONTRACTS.md` — canonical `space_id` / `representation_id` concepts;
- `src/gate0/canonical_json.py` — canonical serialization;
- `src/gate0/ranking.py` — deterministic local cosine ranking;
- `src/gate0/arms/semantic.py` — current representation identity including model/processor/preprocessing/sampling identity and vector digest;
- `experiments/persistent_local_index/search.py` — current exact persisted-vector search.

A future Gate-1 implementation should therefore add a **comparison/benchmark layer**, not another copy of serialization, representation, or ranking.

### Stale / premature capabilities

- The synthetic `query_macro_hit_at_k_delta` fixture result is historical protocol-test evidence, not a real Gate-1 default metric or winner criterion.
- Provider/cloud arms remain unauthorized.
- Multimodal, audio/transcript, image-reference, video-reference, fusion and routing remain future study options, not current implementations.
- Persistent vector service is not Gate-1 product architecture; the old design correctly rejected that promotion.

### Gate-1 cleanup implication

`controller/gate1/portfolio-v1 = BLOCK_CLEANUP_UNTIL_DISPOSITION_EXECUTED`

The branch still contains non-canonical benchmark-contract/verifier implementation ideas that are useful enough to preserve until a bounded current Gate-1 contract layer is canonicalized or deliberately reimplemented. After that action, history can be preserved and branch retirement reconsidered by a separate cleanup decision.

---

## Gate 2

### Frozen branch/head

- Branch: `controller/gate2/portfolio-v1`
- Head: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Merge-base with current main: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- Unique commits: **32**
- Behind current main: **93**
- Unique paths: **96**

Canonical main already reconciles Gate-2 as `M3_SYNTHETIC_READY`. Reliability/scale deficit remains `NOT_OBSERVED`; mechanism justified remains **NONE**; `M4` remains not authorized/not ready.

### Unique implementation surfaces

| Surface | What it contains | Future disposition | Confidence |
| --- | --- | --- | --- |
| specs/plans/receipts/agent-run evidence | M3 synthetic provenance, no-deficit/no-mechanism conclusion | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| `src/gate2/measure.py` + measurement schema | explicit measured vs `NOT_OBSERVED` carrier | `INTEGRATE_PARTIAL_CANDIDATE` | HIGH |
| preregistration protocol/schema | sealed inputs, placeholder rejection, mechanism-preselection rejection | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| decision/discrimination/metaguard | C1-C7 discrimination, clean-negative path, evidence-to-mechanism decision | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| workload/job/fault/runner/T1-T9 apparatus | synthetic fault/recovery model | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| evidence/verifier/schema/CLI/verifier script | M2/M3 derivation tied to old Gate-0 surface | `REIMPLEMENT_AGAINST_CURRENT_ARCHITECTURE` | HIGH |
| old package constants/config/egress attestation/maturity scaffolding | old Gate-0 aggregate, old execution base, resource-policy-v2-era pins | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| tests | historical certified synthetic corpus | `HISTORICAL_IMPLEMENTATION_ONLY` | HIGH |
| branch version of `scripts/verify-workspace.sh` | old source allowlist widening | `SUPERSEDED_BY_MAIN` | HIGH |

### Useful Gate-2 code that remains

The smallest plausible direct-port candidate is the **measurement carrier**:

- `src/gate2/measure.py`
- `schemas/gate2/measurement.json`

Its separation of measured values from `NOT_OBSERVED` still matches canonical evidence discipline and is sufficiently small to evaluate independently later.

The broader useful concepts are also clear, but their old code should be rebuilt around current architecture:

- preregistration before measurement;
- explicit clean-negative outcome;
- no mechanism preselection;
- deficit classification before mechanism consideration;
- deterministic fault schedules;
- recovery/conservation predicates;
- fail-closed evidence verification;
- mechanism adoption kept false until the exact required measured pattern exists.

### Why the old Gate-2 package is stale as a whole

It is pinned to the 2026-09-13 Gate-0 surface and older portfolio policy. Current main has subsequently acquired important executable surfaces that the branch never modeled:

- `experiments/persistent_local_index/storage.py`: SQLite lifecycle state, append-only vector storage, one-writer lock, crash-tail recovery;
- current restartable persistent-index behavior;
- current Gate-0 failure/repeat code;
- the later FVS chain;
- resource-policy v3.

Therefore a future reliability study must measure the **current pipeline**, not revive the old synthetic job/projection model unchanged.

### Current evidence and premature mechanisms

Current main now preserves bounded measurements from the persistent-local-index work:

- one explicitly authorized real-video persistent-index smoke;
- a synthetic 320,000-row storage/search benchmark approximating the coarse ~400-hour sample-count design target;
- pre-optimization 320k full metadata+search median around **3043.62 ms**;
- bounded materialization optimization bringing the measured 320k path to about **47.69 ms** median;
- exact vector scan itself around tens of milliseconds;
- no archive-wide reliability, production concurrency, distributed writer, or long-run restart conclusion.

The important Gate-2 implication is negative: the measured evidence does **not** justify jumping to ANN/vector DB infrastructure. It also does not justify Redis/Kafka, durable queues, distributed leases, worker pools/backpressure systems, retry services, or new cache infrastructure.

The existing local SQLite/vector/crash-tail mechanism should be treated as the current baseline subject for future reliability measurement, not as proof of Gate-2 promotion.

### Gate-2 cleanup implication

`controller/gate2/portfolio-v1 = BLOCK_CLEANUP_UNTIL_DISPOSITION_EXECUTED`

The branch still contains useful measurement/decision/fault-methodology code and historical M3 evidence. Before retirement, the bounded reusable measurement primitive must be dispositioned and the future Gate-2 protocol must either port or explicitly replace the still-useful semantics.

---

## Cross-Gate dependencies

### Gate-2 -> Gate-1

The Gate-2 design contains one important Gate-1 dependency, but it is **future semantic dependency**, not a code dependency.

`GATE2_DEPENDS_ON_GATE1_SURFACE = frozen representation/arm identity only when the future real Gate-2 workload actually depends on that representation choice`

Classification: **FUTURE_DEPENDENCY**

Evidence:

- Gate-2 P6 / DEP-6 requires the upstream dependency set to be frozen before real outcome-gated work.
- Current main still records no Gate-1 model/provider/representation winner.
- No `src/gate2` module imports `gate1`.
- No Gate-1 schema is copied into Gate-2.

Therefore the current local SigLIP pilot and the old Gate-1 synthetic fixture must **not** be silently promoted into a frozen Gate-1 winner merely to unblock Gate 2.

### Shared canonical contract

Both old controllers pin `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, and that blob still matches current main. The shared conceptual evidence/representation contract itself is therefore not the stale point; the branch-local execution prerequisites and surface hashes are.

---

## Recommended canonicalization work

1. **Gate 1:** reimplement the comparison-contract layer only — capability descriptor/common envelope, positive upstream eligibility binding, question-specific metric/decision rule, validity/outcome separation, and compact fail-closed verifier. Reuse current representation/ranking/serialization primitives.
2. **Gate 2:** independently evaluate a small port of `src/gate2/measure.py` + its measurement schema; otherwise rebuild the preregistration/deficit/fault/recovery apparatus around the current persistent-index/FVS frontier and resource-policy v3.
3. **Defer:** every real Gate-1 model/provider arm and every Gate-2 infrastructure mechanism until its exact prerequisite/authorization/measured-deficit condition exists.
4. **Historical only:** controller state, old plans/reviews/receipts, old synthetic runners/fixtures, old Gate-0 aggregate hashes and controller-era orchestration details.

No whole-branch merge recommendation is made.

## Branch cleanup implication

| Branch | Status | Exact unblock condition |
| --- | --- | --- |
| `controller/gate1/portfolio-v1` | `BLOCK_CLEANUP_UNTIL_DISPOSITION_EXECUTED` | current Gate-1 comparison layer canonicalized/reimplemented, selected adversarial tests ported if wanted, historical authority/evidence preserved, then equivalence rechecked |
| `controller/gate2/portfolio-v1` | `BLOCK_CLEANUP_UNTIL_DISPOSITION_EXECUTED` | bounded measurement primitive dispositioned, useful reliability semantics canonicalized/reimplemented against current main, historical M3 evidence preserved, then equivalence rechecked |

The machine-readable companion contains the full unique-commit/path inventories and primary disposition IDs.
