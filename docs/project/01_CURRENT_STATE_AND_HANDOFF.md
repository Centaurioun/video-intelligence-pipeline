# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent post-run reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Current canonical anchor before this documentation refresh:** `main@f6ffca024a336c94528ed2189da941b14f5e3333`  
**Current planning evidence:** `planning/superpowers-orchestration-v2@a4289595cf35c2a6ee9c7c365bb226e71e5a15db`  
**Pilot-1 evidence branch:** `pilot-1/issue15-20260913@f545d24c7cd5271319383cb2c255caaf854e3bad`  
**Detailed Pilot reconciliation:** `docs/audits/2026-09-13-post-pilot1-terminal-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified repository evidence override this summary.

---

## 1. Current Project State

Gate-0 T00–T11 local/synthetic implementation remains:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 implementation maturity remains:

`M3_SYNTHETIC_READY`

This is synthetic implementation readiness only. Real Gate-0 archive/corpus outcome evidence, model feasibility, provider behavior, archive-scale performance, and real process-boundary behavior are not established.

Pilot 1 / Issue #15 terminated with:

`PILOT_1_NEEDS_WORK`

Current topology disposition:

`KEEP_2_CONTROLLERS`

Do **not** expand to three controllers yet.

---

## 2. Pilot-1 Terminal Evidence

Independently verified repository evidence includes:

- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- Controller A candidate `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`, receipt binding `228a21746e4b2bf0709c3f27fa916642f7def3ea`;
- Controller B candidate `94114153d88660e7054cf750ee30090cc3b66397`, receipt binding `1efcf1b0a3f18d7093484c4ffc517e68abd8589b`;
- fresh recertification target `da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- fresh recertifier A: PASS;
- fresh recertifier B: NEEDS_WORK;
- fresh recertifier C: PASS within scope;
- `CERTIFIED_CANDIDATE_SHA`: not established;
- terminal disposition commit / `CLOSEOUT_HEAD_SHA = 324d4464bf06263a3648c52962690caedabadfe6`;
- later remote Pilot bookkeeping head `f545d24c7cd5271319383cb2c255caaf854e3bad`.

Committed Pilot measurements remain `MATCHED`, not newly re-measured by reconciliation: 3 useful children in the single-controller comparator; 6 in the two-controller characterization; ready-frontier width 1 vs 2; integration backlog high-water 0 vs 1; injected recovery `0.012534 s`; no remaining stale-base or semantic conflicts after remediation. The separate corrected threaded rerun recorded approximately `0.025204 s` vs `0.025227 s`, but that concurrency claim failed reproducibility certification because the committed executable fixture remained sequential.

---

## 3. Sole Remaining Pilot Blocker

### `B-RECERT-01` — committed concurrency fixture is not reproducible

Fresh recertifier B verified that frozen-base identity, shared-contract hashes, path ownership, deterministic integration, stale-base handling, and static hygiene are acceptable.

The remaining blocker is limited to executable-artifact reproducibility:

- historical `controllers/B/synthetic_characterization.py --mode two` remains sequential;
- corrected overlap evidence exists only in a separate threaded/barrier experiment;
- therefore the corrected concurrency claim cannot be reproduced directly from the immutable committed fixture.

Issue #15 exhausted its one permitted remediation generation. Any further correction must be a new bounded continuation, not a second Issue #15 remediation.

---

## 4. Issue #16 Planning State

A new planning-only continuation has been prepared and independently verified on:

`planning/superpowers-orchestration-v2@a4289595cf35c2a6ee9c7c365bb226e71e5a15db`

Approved prepared plan:

`docs/superpowers/plans/2026-09-13-pilot-1-concurrency-reproducibility-closure.md`

Plan blob:

`692c7ac147a90015a453950ec55fcf492963e82b`

Prepared inactive Goal:

`docs/goals/issue-16-pilot-1-concurrency-reproducibility-closure-goal.md`

Goal blob:

`8cafbf1e4f8aa00963af926ce0c23db5695c1c03`

No genuine architecture/shared-contract ambiguity remains. The continuation is intentionally narrow:

- create a new run-scoped committed Controller-B fixture;
- prove deterministic six-child accounting;
- emit machine-readable start/end intervals and overlap predicate;
- preserve deterministic recovery/accounting evidence;
- run the canonical command against the checked-in fixture itself;
- regenerate only invalidated Controller-B concurrency evidence;
- reuse unchanged Controller-A evidence and frozen contracts by exact binding;
- rebuild the minimal immutable portfolio candidate;
- run three fresh certification lanes;
- permit at most one new bounded remediation/recertification generation.

The historical Issue #15 evidence tree remains immutable. Controller A is not rerun unless fresh dependency evidence proves the narrow continuation insufficient.

---

## 5. Immediate Next Action

The next process step is **explicit activation of the prepared Issue #16 Goal**.

Do not execute it merely because the Goal exists. Activation must be current and explicit.

On activation, the executor must freshly synchronize repository state, verify the exact plan/Goal blobs, verify ancestry/shared-contract hashes/changed-path disjointness, and then execute only the bounded `B-RECERT-01` closure.

Expected narrow sequence:

`fresh sync / verify exact Goal+plan`
→ `record RED from historical sequential fixture`
→ `focused failing tests`
→ `minimal committed synchronized Controller-B fixture`
→ `machine-readable deterministic measurement from checked-in artifact`
→ `invalidate/regenerate only affected B evidence`
→ `minimal immutable portfolio candidate`
→ `three fresh certifiers`
→ `at most one bounded remediation + recertification`
→ `PILOT_1_COMPLETE` or `PILOT_1_NEEDS_WORK`.

`KEEP_2_CONTROLLERS` remains the preserved topology disposition unless new reproducible evidence directly falsifies it. No three-controller expansion is authorized.

---

## 6. Current Authorization Boundary

Current state does **not** authorize:

- real/protected archive/media execution;
- model downloads;
- provider/cloud calls;
- external product/runtime network egress;
- Gate 1–3 execution;
- real-media editing/render/export;
- production promotion;
- destructive cleanup;
- three- or four-controller expansion;
- canonical-main integration of Pilot artifacts;
- modification of the historical Issue #15 evidence tree;
- shared-contract or production/runtime behavior changes.

Actual `/usr/bin/bwrap` + `/usr/bin/python3.11` process-boundary execution, real archive/corpus outcomes, model feasibility, provider behavior, representative heavy local-process contention, and archive-scale performance remain `NOT_OBSERVED`.

---

## 7. Closeout / Evidence Semantics

Keep distinct:

- `CERTIFIED_CANDIDATE_SHA` — exact immutable integration candidate on which all required certifiers pass;
- `CLOSEOUT_HEAD_SHA` — later evidence/bookkeeping head, if any;
- `REMOTE_DURABILITY` — independently observed remote ref/SHA after permitted non-force push/fetch.

Timing alone is supplemental. Concurrency/overlap evidence must come from machine-readable interval relationships emitted by the committed fixture itself.

---

## 8. Fresh-Session Rule

A fresh agent should:

1. read `AGENTS.md`;
2. read `docs/INDEX.md`;
3. read `docs/project/00_PROJECT_CHARTER.md`;
4. read this file;
5. read `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. read `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. inspect `docs/audits/2026-09-13-post-pilot1-terminal-reconciliation.md`;
8. inspect the Pilot-1 disposition and fresh recertifier-B memo on `pilot-1/issue15-20260913`;
9. inspect the prepared Issue #16 plan/Goal on `planning/superpowers-orchestration-v2`;
10. verify mutable/current claims against GitHub/repository state before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
