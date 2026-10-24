# ROOT D — Gate 1 Owner Decision Packet

**Run:** `run-20261020-root-d-gate1-frontier`
**Base:** canonical `main` = `origin/main` = `bae340ae6588ee4a873aab6c61c90033cfc5f811`
**Question for the Owner:** which next Gate-1 action is authorized, and what exact grant record must exist first?
**Status today:** real three-way execution `BLOCKED`; benchmark package `NOT_READY_FOR_FUTURE_EXECUTION`;
no Gate-1 source grant exists.

---

## 1. What is already settled (no decision needed)

- Three-arm **design** exists as a frozen preparation package `docs/benchmarks/siglip-three-way/` `B00`–`B17`
  (18 artifacts; `benchmark_pack_state: COMPLETE`; `execution_authorized: false`).
- Required arms and contract evidence are fixed by `ADR-0002`:
  `VIP_V1_BASE` = `google/siglip-base-patch16-224` (768, `MEASURED` in a bounded pilot),
  `VIP_V2_BASE` = `google/siglip2-base-patch16-224` (768, `OFFICIAL_EXTERNAL`, not runtime-observed),
  `VIP_V2_SO400M` = `google/siglip2-so400m-patch14-384` (1152, `OFFICIAL_EXTERNAL`, not runtime-observed).
- Historical Gate-1 synthetic certification is real and reproduces today: `M3_SYNTHETIC_READY` at `2db80cdc…`
  gives 247 passing tests, 80 integration, `GATE1_VERIFY_OK` — but on a branch that is not an ancestor of
  `main`, and with **2-arm** capability only.
- Canonical `main` carries a different, later 2-arm generated-fixture protocol harness (`120 passed`,
  schema verifier `PASS`). Protocol readiness only, not a three-arm benchmark.

## 2. Why nothing further can be done without a decision

1. **Real execution** needs V2 Base and V2 So400M to exist and be verified (Gate B), a completed `B16` freeze
   with a `B17` sample plan and all protocol digests, model/media authority, and an execution grant. None exists;
   `AUTH-02` = `BLOCKED_AUTHORITY`.
2. **The benchmark package itself is not executable as written.** An independent audit of all 18 artifacts
   (re-verified by the Lead) found two BLOCKING defects and thirteen MATERIAL comparability/provenance defects:
   - `BQ-01` no sample/duration/query **adequacy** target (Gate-1 requires sample adequacy);
   - `BQ-02` `sample_id` is not unified across `B17`/`B10`/`B06` (`hit_id` is never declared equal to
     `sample_id`), so cross-arm sample equality and the judgment join are unverifiable;
   - plus unfrozen digest canonicalization, missing `judgment_set_digest` in the run manifest, mixed
     pooled/exhaustive nDCG, unpinned frame-extraction identity, no equal-envelope fail-closed gate, and
     `B16` not being 1:1 with `B01`–`B13`.
   `B16` therefore cannot honestly be completed until these are repaired.
3. **Model-free source work** is also unavailable: the source-authorization resolver reports
   `current-write-root=NONE` for the Gate-1 branch, so any new enumerated source file classifies
   `UNAUTHORIZED` regardless of chat-level intent.

## 3. Options

### Option A (recommended) — authorize reversible benchmark-preparation repair

Repair the `B00`–`B17` package so it is genuinely executable and freezable. This is exactly ROOT D's exclusive
"frozen sample and relevance comparability" domain and is **documentation-only**.

Proposed repair scope, in dependency order:

1. `BQ-01` declare and freeze Gate-1 adequacy: duration feasibility, minimum sources, minimum frozen samples,
   minimum queries per stratum, minimum analysis clusters, query balance rules — and surface them in `B16`/`B12`.
2. `BQ-02` unify sample identity: declare `hit_id` = `sample_id`, add `sample_id`/`selected_stream` to the
   result and judgment schemas, enforce cross-arm equality, and define the judgment join.
3. `BQ-03` held-out/source-disjoint declaration against prior development/evaluation data.
4. `BQ-04` require a provisional operating envelope/configuration in the winner outcome.
5. `BQ-05` common-evaluable-set definition and missing-sample/ineligible-arm estimand.
6. `BQ-06`/`BQ-07` `judgment_set_digest` in `B11`/`B09`/`B15` and frozen digest canonicalization.
7. `BQ-08`/`BQ-09`/`BQ-10` equal-envelope fail-closed gate, frozen frame-extraction identity, and
   `include_in_all_arms` semantics.
8. `BQ-11`/`BQ-12` nDCG mode homogeneity and `N_common`/guardrail quantification.
9. `BQ-13`–`BQ-16` benchmark identity digests, reporting fields, `B16` 1:1 mapping, and minor drift fixes.

**Why:** it is the cheapest genuine Gate-1 advance and the precondition for every later step; without it the
benchmark cannot be frozen even after Gate B.
**Requires:** an explicit owner authorization for benchmark-preparation repair (because
`docs/project/02:272-273` permits reversible benchmark preparation "only when separately authorized"), an exact
allowed-path manifest (`docs/benchmarks/siglip-three-way/**`, plus the migration-pack documents whose stale
facts must be corrected), a frozen base SHA, and independent review of the repaired package.
**Explicitly excluded:** any execution, model/media/network/provider work, maturity change, or Gate promotion.

### Option B — bounded model-free Gate-1 synthetic three-arm protocol slice

Extend the **canonical-main** Gate-1 harness so the frozen three-arm protocol is mechanically exercisable with
fake vectors only:

- arm cardinality 2 → 3 with an explicit n-arm contract and a `B13`-compatible pairwise/omnibus rule;
- profile-derived 768-D/1152-D geometry with distinct synthetic semantic-space identities per arm;
- seeded deterministic fake-vector generation at both widths (replacing the 2-D literals);
- metric conformance to `B07` primary definitions (`Success@5`, `nDCG@10`) or an explicitly reduced, pre-signed set;
- a `B10`-conformant result schema (or mapping layer) that enforces `embedding_dim` per candidate;
- fail-closed rejection of dimension/semantic-space mixing and of 768-D So400M manifests.

**Requires:** Option A's design repair as input, a new exact owner grant, **and** a source-authorization
normalization amendment plus a registered root/slot with a validated task packet and positive current witness.
**Excluded:** model/tokenizer/processor/checkpoint access or download, inference/MPS, network/provider/cloud,
media, benchmark execution producing a winner, Gate promotion, canonical-`main` write.

### Option C — canonical documentation reconciliation only

Fix the stale Gate-1 bookkeeping on canonical `main`: correct `docs/project/01:491`, which cites a
`docs/gates/gate1/…` receipt that does not exist on `main`; restate the maturity basis so branch-local historical
`M3_SYNTHETIC_READY` is not conflated with the canonical protocol-readiness surface; record the two divergent
Gate-1 harness lineages.
**Requires** owner direction (mutates canonical project state). No capability advance.

### Option D — no action; remain parked

Keep Gate 1 `PARKED_UPSTREAM_DEPENDENCY` until the Gate-0 terminal receipt and/or Gate B path lands.
**Consequence:** the benchmark remains unexecutable and unfreezable even after Gate B.

---

## 4. Exact grant fields

### 4.1 Option A — preparation repair (documentation-only)

| Field | Required binding |
| --- | --- |
| Grant ID / record path | new owner-recorded authority file |
| Task ID | e.g. `G1-PREP-REPAIR-01` |
| Base | exact `BASE_SHA` (successor of `bae340ae6…`) |
| Branch / worktree | isolated `root-d/...` branch and worktree |
| Allowed paths | `docs/benchmarks/siglip-three-way/**`; the specific `docs/migrations/siglip2-post-completion/**` files whose stale `REVERIFY_AT_V1_COMPLETION` facts are corrected; this run's ledger directory |
| Forbidden paths | all `src/**`, `schemas/**`, `tests/**`, `scripts/**`, shared contracts, admin refs |
| Allowed operations | documentation edits only; local Markdown/YAML/JSON/CSV validation |
| Forbidden operations | any execution; model/media/network/provider; Gate promotion; canonical-main write |
| Required output | a versioned package amendment + updated `B16`/`B12` structure + a repair receipt listing every `BQ` defect and its disposition |
| Review | independent review of the repaired package against the `BQ` register |
| Expiry / supersession | explicit |

### 4.2 Option B — synthetic three-arm source slice

Adds to the Option A binding: exact accepted plan/spec commit/blob; the source/test/schema/verifier path manifest
(`src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `scripts/verify-gate1.py`, `requirements/gate1.lock`);
source-authorization normalization amendment; registered root/slot + validated task packet + positive witness;
TDD RED→GREEN evidence; determinism/rebuildability; 10-artifact closure integrity; feature-level independent
review; no model/media/network/provider/benchmark/winner/promotion/canonical-main action.

---

## 5. What this packet does **not** authorize

It grants nothing. This root performed no source write, no model or media access, no provider call, no benchmark
run, no winner selection, and no Gate promotion; none may be inferred from this document.

## 6. Recommended immediate Owner action

Authorize **Option A** first (cheap, documentation-only, unblocks honest `B16` freeze and de-risks every later
step), then **Option B** for the model-free protocol proof, and defer any real-execution request until Gate B and
the model/media authority exist. Option C is a useful bookkeeping add-on if canonical state is being touched
anyway.
