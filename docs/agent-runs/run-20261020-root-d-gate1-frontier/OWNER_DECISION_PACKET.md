# ROOT D — Gate 1 Owner Decision Packet

**Run:** `run-20261020-root-d-gate1-frontier`
**Base:** canonical `main` = `origin/main` = `bae340ae6588ee4a873aab6c61c90033cfc5f811`
**Question for the Owner:** what is the next *exactly authorized* Gate-1 action, and which grant record must exist
before any source write?
**Status today:** `BLOCKED` for real three-way execution; `NO_GRANT` for any model-free Gate-1 source slice.

---

## 1. What is already settled (no decision needed)

- The three-arm benchmark **design** is frozen as a preparation package: `docs/benchmarks/siglip-three-way/`
  `B00`–`B17` (18 artifacts), `benchmark_pack_state: COMPLETE`, `execution_authorized: false`.
- The three required arms and their contract evidence are fixed by `ADR-0002`:
  `VIP_V1_BASE` = `google/siglip-base-patch16-224` (768, `MEASURED` in a bounded pilot),
  `VIP_V2_BASE` = `google/siglip2-base-patch16-224` (768, `OFFICIAL_EXTERNAL`, not runtime-observed),
  `VIP_V2_SO400M` = `google/siglip2-so400m-patch14-384` (1152, `OFFICIAL_EXTERNAL`, not runtime-observed).
- The historical Gate-1 synthetic certification is real and still reproducible:
  `M3_SYNTHETIC_READY` at `2db80cdc…` reproduces 247/80 passing tests and `GATE1_VERIFY_OK` today — but on a
  branch that is not an ancestor of `main`, and with **2-arm** capability only.
- Canonical `main` carries a different, later 2-arm generated-fixture protocol harness
  (`120 passed`, schema verifier `PASS`). It is protocol readiness, not a three-arm benchmark.

## 2. Why nothing further can be done without a decision

1. Real three-way execution requires V2 Base and V2 So400M to exist and be verified (Gate B), a completed
   `B16` freeze with `B17` sample plan and protocol digests, model/media authority, and an execution grant.
   None exists; `AUTH-02` is `BLOCKED_AUTHORITY`.
2. Model-free Gate-1 **source** work is also unavailable: the repository's source-authorization resolver reports
   `current-write-root=NONE` for the Gate-1 branch, so any new enumerated source file classifies `UNAUTHORIZED`
   regardless of chat-level intent.
3. Therefore the honest frontier is: verified evidence, reconciled state, and an exact grant request — which is
   what this packet is.

## 3. Options

### Option A (recommended) — bounded model-free Gate-1 synthetic three-arm protocol slice

Extend the **canonical-main** Gate-1 harness so the frozen three-arm protocol can be exercised without any model,
media, provider, or network path:

- arm cardinality 2 → 3 with an explicit n-arm comparison contract and a B13-compatible pairwise/omnibus rule;
- profile-derived 768-D / 1152-D geometry with distinct synthetic semantic-space identities per arm;
- seeded deterministic fake-vector generation (replacing 2-D literals) at both widths;
- metrics conformance to the B07 declared primary set (at minimum `Success@5` and `nDCG@10`, or an explicit,
  pre-declared reduction that the Owner signs off);
- a B10-conformant result schema (or a documented mapping layer) that enforces `embedding_dim` per candidate;
- fail-closed rejection of dimension/semantic-space mixing and of 768-D So400M manifests.

**Why:** it is the only substantive Gate-1 advance reachable under the absolute hard stop, and it converts the
future benchmark from "design only" to "protocol-proven, model-blocked".

**Requires (all of):**

1. a new exact Owner task grant (fields in §4);
2. a source-authorization normalization amendment, because the target paths would otherwise be `UNAUTHORIZED`
   (`scripts/verify-workspace.sh` SOURCE-AUTH), plus a registered root/slot with a validated task packet and
   positive current witness;
3. an accepted plan/spec reference for the slice (the existing Gate-1 design spec does not cover 3 arms);
4. feature-level verification and independent review before any integration; and
5. an explicit statement that this changes **no** Gate maturity, Task 0 `NO_GO_BLOCKED`, or Gate B state.

**Explicitly excluded:** any model/tokenizer/processor/checkpoint access, download, cache, or inference; any
network/provider/cloud call; any real or protected media; any corpus construction from archive material; any
benchmark execution that produces a winner; any Gate promotion; any canonical-`main` write.

### Option B — canonical documentation reconciliation only

Correct the stale Gate-1 bookkeeping on canonical `main`:

- fix `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:491`, which cites a `docs/gates/gate1/…` receipt that does not
  exist on `main`;
- restate the Gate-1 maturity basis so branch-local historical `M3_SYNTHETIC_READY` is not conflated with the
  canonical-main protocol-readiness surface;
- record the two divergent Gate-1 harness lineages and choose which one future work extends.

**Why:** removes a real evidence-traceability defect. **Requires** owner direction because it mutates canonical
project state, and it does not itself advance runtime capability.

### Option C — no action; remain parked

Keep Gate 1 `PARKED_UPSTREAM_DEPENDENCY` until the Gate-0 terminal receipt and/or Gate B path lands, then revisit.
**Consequence:** no Gate-1 capability progress; the design remains unproven at the three-arm protocol level.

---

## 4. Exact grant fields required for Option A (minimum)

| Field | Required binding in this project |
| --- | --- |
| Grant ID / record path | new owner-recorded authority file alongside existing root authorizations |
| Task / slice ID | e.g. `G1-SYN3-01` |
| Accepted plan and spec | exact path + commit/blob SHA of the approved three-arm extension plan/spec |
| Base | exact `BASE_SHA` (successor of `bae340ae6588ee4a873aab6c61c90033cfc5f811`) |
| Branch + worktree | isolated `root-d/...` branch and its worktree path |
| Allowed paths | exclusive manifest (proposed: `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `scripts/verify-gate1.py`, `requirements/gate1.lock`, plus the slice's docs ledger) |
| Paths forbidden | `src/gate0/**`, `src/gate2/**`, `src/gate3/**`, `src/vip_fvs/**`, `docs/architecture/**`, shared contracts, admin refs |
| Authorized operations | source/test/schema edits, local `pytest`, local verifier, determinism rebuild |
| Forbidden operations | model/processor/checkpoint/cache read or acquisition, inference/MPS, network/provider/cloud, real or protected media, benchmark execution producing a winner, Gate promotion, canonical-main write, destructive Git |
| Behavioral requirements | 3-arm contract; profile-derived 768/1152; distinct synthetic spaces; seeded fake vectors; B07 metric conformance; B10-conformant schema with enforced dimension; fail-closed mixing |
| Evidence requirements | TDD RED→GREEN, determinism/rebuildability, exact pass counts and exit codes, 10-artifact closure integrity |
| Review | independent feature-level review of the exact candidate tree |
| Expiry / supersession | explicit expiry and supersession rules |
| Authority mechanics | source-authorization amendment + registered root/slot + validated task packet + positive current witness |

---

## 5. What this packet does **not** authorize

It grants nothing. It records that this root made no source write, no model or media access, no provider call,
no benchmark run, no winner selection, and no Gate promotion, and that none of those may be inferred from this
document.

## 6. Recommended immediate Owner action

Choose **Option A** (or **B** if canonical bookkeeping should be fixed first), then emit the exact grant record
described in §4. Without one of these, Gate 1 stays correctly parked with all findings above preserved.
