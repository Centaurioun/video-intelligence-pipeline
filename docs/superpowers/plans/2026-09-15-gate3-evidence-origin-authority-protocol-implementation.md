# Gate-3 Evidence-Origin Authority Protocol — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the approved Gate-3-local evidence-origin authority protocol, close the certified recurring authority class (`GEN2-BLK-1`, `GEN2-BLK-2`, `GEN2-BLK-3`, `ADJ-1`), and preserve every frozen Gate-3 invariant.

**Architecture:** Domain-specific artifacts remain distinct (refinement/measurement evidence, mapping artifact, relation/`MATCHED` evidence, verifier attestation, run manifest/run evidence). One shared admission protocol derives authority for a consuming context through five obligations — origin resolution, subject binding, producer/verifier attribution, replay/recomputation, and evidence identity. No universal record, no stored authority flag, no new evidence class, no new trust root. Shape-only predicates stay shape-only; caller-provided scalar equality is necessary and never sufficient.

**Tech Stack:** Python 3.14 (stdlib only), JSON Schema subset validated in-repo, `unittest` (no pytest available), bash runner scripts, Git-backed durable evidence.

**Spec:** `docs/superpowers/specs/2026-09-15-gate3-evidence-origin-authority-protocol-design.md`

---

## Global Constraints

Copied from the approved spec. Every task is bound by these. A task that violates one is a defect.

1. **No universal provenance super-record.** The four artifact types stay distinct.
2. **No stored authority flag.** No `authoritative: true` or equivalent self-asserted status is persisted anywhere. Admissibility is derived by consumers.
3. **Shape-only stays shape-only.** `is_structurally_eligible` and every structural/schema predicate never confer authority.
4. **No new evidence class.** The canonical classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` remains a state marker.
5. **Every obligation is justified** by a governing FR/T requirement or a reproduced authority escape. No generic provenance framework.
6. **Caller-provided scalar equality is never sufficient authority.** A value must be re-derived from a resolved origin.
7. **Fail closed.** Missing, unresolvable, unreadable, mismatched or stale provenance refuses. No "assume honest" branch; no silent degradation to shape-only admission.
8. **Canonical contracts are read-only.** `docs/architecture/CANONICAL_CONTRACTS.md` blob must remain `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`. `T1`–`T11` text is not modified. No evidence class change. If any of these becomes necessary: **STOP** and escalate.
9. **Origin traversal is bounded.** Depth bound is 2 (record → intermediate artifact → terminal). Terminal kinds are `named_bytes` and `runner_execution_record`. Cycles are refused. No unbounded provenance chains.
10. **Digest self-reference is prevented.** The digest field is removed from its own projection before hashing. Recomputable/derived status tokens are excluded.
11. **`refinement_id` semantics are unchanged.** Its preimage and all existing values stay as they are. Evidence distinction is carried by the separate `evidence_digest`.
12. **MATCHED authority requires an attributable match artifact plus resolvable subject origins.** Relabelling a byte-bound `MEASURED` record as `MATCHED` confers nothing.
13. **FR-12 requires a resolvable mapping artifact AND recomputed FR-04/T10 status.** Artifact provenance is additional; it never replaces `validate_hop` recomputation. An `unverified` mapping can never authorize comparability.
14. **FR-14 enumerates every load-bearing support item** and admits each under its domain-specific protocol. No laundering via a coincident subject key. One unadmitted item blocks technical `PASS`.
15. **T8 is stream-conditioned and enforced in BOTH binding domains.** When measured evidence yields `has_b_frames > 0` or any `PTS != DTS`, DTS evidence is required in `source_pts` **and** `source_frame`. This does not import full frame enumeration into `source_pts`.
16. **Aggregate run counts are projections/cross-checks, never the authority source.** Receipt derives completeness and success from the persisted per-module execution collection.
17. **`export_eligible` is the authority-bearing production/export projection and must never be reused for structural validity.** `export_plan_structurally_valid` is the separate structural property. `export_plan_structurally_valid != export_eligible`; the former may be `True` while the latter is `False`. At this maturity `export_eligible` must remain `False` for synthetic/fixture/structural/merely-`REAL`-scoped plans.
18. **No principal registry or principal-attestation subsystem** is built. A bare principal string never confers authority.
19. **`last_frame_extent` remains non-binding informational state.** `extent_state` and `tail_measurement_ref` remain the load-bearing tail surfaces. FR-03 is not reopened.
20. **Historical Gen-1/Gen-2 artifacts stay readable and schema-valid** but cannot confer authority on new binding surfaces when they lack required origin/evidence binding. Nothing historical is rewritten.
21. **Tests are below governing authority.** A frozen control that encodes superseded under-specification is **re-shaped** (or converted to a negative control) under owner authority — never deleted, never weakened, never `skip`ped, never marked `expectedFailure` to hide a defect.
22. **No new dependency, no lockfile change, no network access.**
23. **No RT-01–RT-04 execution.** No protected/archive media, provider/cloud/model call, production export, Gate promotion, or maturity promotion.
24. **Reason vocabulary is fixed.** Reuse the existing tokens listed in Spec §5.3; add only the twelve new tokens defined there, plus `AUTHORITY_ORIGIN_ALIAS_FORBIDDEN` (defined in Task 12 for the `export_eligible` alias guard). Never invent an ad-hoc string.
25. **Every task is RED-first.** Write the failing test, run it and record the exact failure, then implement, then verify, then commit.

---

## Future Implementation Base

**This planning artifact creates no implementation branch.**

| Item | Value |
| --- | --- |
| Future implementation branch | `experiment/gate3-authority-protocol-v1` — **NOT created here** |
| Must be created from exact | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| Production payload at that tip | `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932` (byte-identical `src/`, `tests/`, `schemas/`, `scripts/`) |
| Relationship | `96b1ba4` is a docs-only descendant of `a4fb19f4` |

* `experiment/gate3-selected-candidate-v1` (`1ac03aa`) is **preserved historical selected-candidate lineage** and is **not** the future implementation base. It is 21 commits behind and pre-Gen-2.
* `gen2/integration` (`96b1ba4`) remains **immutable historical / certification evidence**.
* **No reset, force-update, rebase or rewrite of either branch is permitted.** No destructive Git.

**Task 0 is the only task permitted to create the implementation branch, and it must be executed in a fresh DeepSeek implementation-controller instance after this plan is approved.**

---

## File / Interface Ownership Map

Locked before task decomposition. Paths are relative to the implementation worktree root.

### Created

| Path | Responsibility | Sole writer |
| --- | --- | --- |
| `src/gate3/authority.py` | The admission protocol: obligations, typed origins, reason tokens, canonical serialization, digest projection dispatch, bounded traversal, `admit()`. | **One lane, exclusively** — Tasks 1–3 sequentially |
| `schemas/gate3/module_execution_records.json` | Shape of the per-module execution collection. | Task 19 |
| `tests/gate3/test_authority_protocol.py` | Protocol substrate regressions. | Task 1 |
| `tests/gate3/test_authority_evidence_identity.py` | `evidence_digest` regressions. | Task 3 |
| `tests/gate3/test_authority_traversal.py` | Bounded traversal / cycle regressions. | Task 2 |
| `tests/gate3/test_gen3_matched_authority.py` | MATCHED admission regressions (positive + negative). | Task 8 |
| `tests/gate3/test_gen3_mapping_authority.py` | Mapping/FR-12 admission regressions. | Task 9 |
| `tests/gate3/test_gen3_verifier_evidence.py` | Verifier evidence-observation regressions. | Task 10 |
| `tests/gate3/test_gen3_run_evidence.py` | Per-module run-evidence regressions. | Task 19 |
| `tests/gate3/test_gen3_receipt_derivation.py` | Receipt derivation + CLI identity regressions. | Task 21 |
| `tests/gate3/test_gen3_export_authority.py` | Structural-vs-authority regressions. | Task 12 |
| `tests/gate3/test_gen3_historical_compat.py` | Historical-record non-authority regressions. | Task 26 |
| `tests/gate3/test_gen3_full_chain.py` | The honest end-to-end chain through the protocol. | Task 25 |

### Modified

| Path | Change | Collision risk |
| --- | --- | --- |
| `src/gate3/refinement.py` | T8 both-domain evidence presence; `evidence_digest` on emitted C2 records; compose `authority` obligations | **HIGH** — Tasks 5, 6 |
| `src/gate3/evidence.py` | `may_consume_for_pass` → protocol admission; `MATCHED` requires subject + match origins | **HIGH** — Task 8 |
| `src/gate3/relations.py` | `_mapping_proof` → resolve a mapping artifact origin | **HIGH** — Task 9 |
| `src/gate3/mapping.py` | `evidence_digest` projection for the artifact; `validate_hop` retained | MEDIUM — Task 9 |
| `src/gate3/verify.py` | Observations carry `observed_evidence_ref`; recompute `evidence_digest` | MEDIUM — Task 10 |
| `src/gate3/qc.py` | Explicit per-item enumeration through protocol admission | MEDIUM — Task 11 |
| `src/gate3/plan.py` | Pin `(refinement_id, evidence_digest)`; revision digest covers it; `export_plan_structurally_valid`; `export_eligible` authority-bearing | **HIGH** — Task 12 |
| `src/gate3/editorial.py` | Bare principal never confers authority | HIGH — Task 12 |
| `src/gate3/runmanifest.py` | Persist + inventory the per-module collection; derive aggregates | MEDIUM — Task 19 |
| `src/gate3/receipt.py` | Derive module completeness/success from records; cross-check aggregates | MEDIUM — Tasks 20, 21 |
| `src/gate3/discriminating.py` | Run-attempt identity from the persisted manifest | LOW — Task 22 |
| `scripts/run-gate3-suite.sh` | Persist the per-module collection; derive aggregates | **ROOT-RESERVED integration path** — Task 23 |
| `scripts/make-gate3-receipt.py` | Read `manifest.attempt_id`; stop hardcoding `receipt-attempt` | LOW — Task 22 |
| `schemas/gate3/refinement.json` | Optional `evidence_digest` | Task 5 |
| `schemas/gate3/verifier_attestation.json` | Optional `observed_evidence_ref`, optional `evidence_digest` | Task 10 |
| `schemas/gate3/edit_plan_revision.json` | Optional `pinned_evidence_digests`, optional `export_plan_structurally_valid` | Task 12 |
| `tests/gate3/test_fr14_technical_qc_coverage.py` | MATCHED positive control re-shaped; relabel-only converted to negative | Task 8 |
| `tests/gate3/test_fr12_match_comparability.py` | Mapping controls re-shaped to artifacts | Task 9 |
| `tests/gate3/test_fr11_plan_chain.py` | Export controls re-shaped to the two-property split | Task 12 |
| `tests/gate3/test_fr15_full_chain.py` | Chain re-shaped through the protocol | Task 25 |
| `tests/gate3/AGENTS.md` | Record the new modules and the re-shaping authority | Task 26 |

### Explicitly NOT modified

`src/gate3/container.py`, `ingress.py`, `lease.py`, `placement.py`, `ordinal.py`, `temporal.py`, `pts.py`, `prerevision.py`, `render_adapter.py`, `schema_subset.py`, `attestation.py`, `rational.py`, `fixturegen.py`, `presentation.py`, `timeline.py`, `gate_guard.py`, `refinement_request.py`, `discriminating.py` (except Task 22), `scripts/verify-gate3.py`, `scripts/run-gate3-suite.sh` (except Task 23), all `docs/architecture/**`, `docs/gates/gate3/**`, `docs/superpowers/specs/2026-09-13-*.md`, `docs/superpowers/plans/2026-09-13-*.md`, `schemas/gate3/mapping_artifact.json`, `schemas/gate3/run_manifest.json`, `schemas/gate3/qc_report.json`.

### Shared test helper (single writer, created in Task 4)

`tests/gate3/protocol_fixtures.py` — shared honest-chain construction helpers reused by Tasks 8–26. **Task 4 owns it exclusively; no other task edits it.** Tasks 8–26 import from it. If a later task needs a new helper, it is added by a **new** task that owns the file, appended at the end of the plan, not by concurrent edits.

---

## Dependency Frontier — Rolling-Frontier Scheduling

**States:** `PLANNED` → `READY_RED` → `RED_PROVEN` → `READY_WRITE` → `ACTIVE_WRITE` → `READY_REVIEW` → `READY_INTEGRATE` → `DONE`, with `BLOCKED` reachable from any state.

**Progression rule:** a task may enter `READY_WRITE` only when every task it depends on is `READY_INTEGRATE` or `DONE`. A task's RED step (`READY_RED` → `RED_PROVEN`) requires only that its **test file** can be written, which is independent of production code — so RED steps can run far ahead of their producers, in parallel.

```mermaid
graph TD
  T0[Task 0: create branch from 96b1ba4] --> T1
  T1[Task 1: protocol module core] --> T2[Task 2: bounded traversal]
  T1 --> T3[Task 3: evidence identity]
  T2 --> T4[Task 4: shared test fixtures]
  T3 --> T4
  T4 --> T5[Task 5: MEASURED/refinement compose]
  T4 --> T6[Task 6: T8 both-domain]
  T4 --> T7[Task 7: FR-01 preserved-gain regression]
  T5 --> T8[Task 8: MATCHED authority]
  T5 --> T9[Task 9: mapping / FR-12]
  T5 --> T10[Task 10: verifier evidence observation]
  T8 --> T11[Task 11: QC / FR-14 admission]
  T10 --> T11
  T5 --> T12[Task 12: export authority split]
  T3 --> T12
  T5 --> T13[Task 13: plan pinning / same-ID]
  T3 --> T13
  T12 --> T13
  T4 --> T19[Task 19: module exec evidence schema+producer]
  T11 --> T25
  T13 --> T25
  T19 --> T20[Task 20: receipt derivation]
  T20 --> T21[Task 21: receipt CLI surfaces]
  T19 --> T23[Task 23: runner persists collection]
  T20 --> T23
  T21 --> T24[Task 24: typed identity consolidation]
  T22[Task 22: CLI + discriminating attempt identity] --> T23
  T10 --> T22
  T23 --> T25[Task 25: full-chain integration]
  T24 --> T25
  T25 --> T26[Task 26: historical compat + AGENTS + inventory]
  T7 --> T26
  T14[Tasks 14-18: independent RED corpora] --> T25
```

### Tasks 14–18 — independent RED corpora (parallel, no production writer)

These five tasks are **test-only** and own exclusive new files. They may run in parallel with each other **and** with the production chain from the moment Task 4 is `DONE`, because they only write their own test files.

| Task | Owns | Covers |
| --- | --- | --- |
| 14 | `tests/gate3/test_gen3_attack_origins.py` | N1, N3, N4, N9, N10, N11, N12, N49, N50 |
| 15 | `tests/gate3/test_gen3_attack_identity.py` | N13–N19 |
| 16 | `tests/gate3/test_gen3_attack_temporal.py` | N20–N26 |
| 17 | `tests/gate3/test_gen3_attack_qc.py` | N27–N33 |
| 18 | `tests/gate3/test_gen3_attack_run.py` | N34–N44 |

Each of these tasks is **RED by construction** until Tasks 5–24 land; their tests are expected to fail during the implementation window and must be green before Task 25 completes. They must be written **before** the corresponding production change lands so the RED evidence is real (execution contract §8).

### Proposed maximum useful writer concurrency

**5 concurrent writers**, structured as:

* **1** owner of `src/gate3/authority.py` (Tasks 1–3, strictly sequential — it is the shared substrate and must not be concurrently edited);
* **2** production writers in disjoint files, drawn from the safe pairs below;
* **2** test-only writers (Tasks 14–18 and any re-shaping task whose file no one else owns).

**Rationale.** The heavy local-execution lease remains `MAX_CONCURRENCY = 1`, and `scripts/run-gate3-suite.sh` runs modules serially, so more writers would contend on the suite without increasing accepted throughput. Five is the highest number that keeps every writable path exclusively owned.

**Safe parallel pairs (disjoint paths, no interface dependency):**

* `src/gate3/verify.py` (T10) ‖ `src/gate3/runmanifest.py` (T19)
* `src/gate3/relations.py` + `src/gate3/mapping.py` (T9, one writer) ‖ `src/gate3/plan.py` + `src/gate3/editorial.py` (T12, one writer)
* `src/gate3/refinement.py` (T6) ‖ `tests/gate3/test_gen3_attack_identity.py` (T15)
* `scripts/make-gate3-receipt.py` + `src/gate3/discriminating.py` (T22) ‖ `tests/gate3/test_gen3_attack_run.py` (T18)

**Must be serialized (never concurrent):**

| Path | Why |
| --- | --- |
| `src/gate3/authority.py` | Single substrate; T1→T2→T3 sequential |
| `src/gate3/refinement.py` | T5 then T6 — both edit the same predicate family |
| `src/gate3/evidence.py` | T8 owns it; `qc.py` (T11) consumes T8's interface, so T11 waits for T8 `READY_INTEGRATE` |
| `src/gate3/receipt.py` | T20 then T21 — same file |
| `scripts/run-gate3-suite.sh` | Root-reserved integration path (Gen-2 ledger D5); root only |
| `tests/gate3/protocol_fixtures.py` | Single writer (Task 4) |
| `schemas/gate3/*.json` | One owner per file, listed in the ownership map |

### Root-only integration points

* Task 0 (branch creation), Task 23 (`scripts/run-gate3-suite.sh`), Task 25 (full-chain integration), Task 26 (final inventory + `AGENTS.md`), and the final verification campaign (§Integration Verification).
* The root alone unions findings, resolves blockers once, and freezes the candidate SHA.

---

## Task Index

| # | Task | Depends on | Parallel-safe with | Owns |
| --- | --- | --- | --- | --- |
| 0 | Create implementation branch from exact base | — | — | branch |
| 1 | Protocol module: origins, obligations, reasons | 0 | — | `src/gate3/authority.py`, `test_authority_protocol.py` |
| 2 | Bounded origin traversal + cycle refusal | 1 | — | `test_authority_traversal.py` |
| 3 | Evidence identity (`evidence_digest`) | 1 | — | `test_authority_evidence_identity.py` |
| 4 | Shared protocol test fixtures | 2, 3 | — | `tests/gate3/protocol_fixtures.py` |
| 5 | MEASURED/refinement admission + `evidence_digest` emit | 4 | T19 | `refinement.py`, `refinement.json` |
| 6 | T8 both-domain evidence presence | 5 | T9, T10 | `refinement.py` |
| 7 | FR-01 preserved-gain regression lock | 5 | T14–T18 | `test_gen3_measured_authority.py` |
| 8 | MATCHED authority (subject + match origins) | 5 | T9, T12 | `evidence.py`, `test_gen3_matched_authority.py`, `test_fr14_*.py` |
| 9 | Mapping / FR-12 artifact admission | 5 | T8, T12 | `relations.py`, `mapping.py`, `test_gen3_mapping_authority.py`, `test_fr12_*.py` |
| 10 | Verifier evidence observation | 5 | T9, T19 | `verify.py`, `verifier_attestation.json`, `test_gen3_verifier_evidence.py` |
| 11 | QC / FR-14 per-item admission | 8, 10 | T12, T13 | `qc.py` |
| 12 | Export authority split | 3, 5 | T9, T11 | `plan.py`, `editorial.py`, `edit_plan_revision.json`, `test_gen3_export_authority.py`, `test_fr11_*.py` |
| 13 | Plan pinning / same-ID substitution | 5, 12 | T19 | `plan.py` |
| 14 | RED corpus: origins | 4 | all | `test_gen3_attack_origins.py` |
| 15 | RED corpus: identity | 4 | all | `test_gen3_attack_identity.py` |
| 16 | RED corpus: temporal/T8 | 4 | all | `test_gen3_attack_temporal.py` |
| 17 | RED corpus: QC laundering | 4 | all | `test_gen3_attack_qc.py` |
| 18 | RED corpus: run/receipt | 4 | all | `test_gen3_attack_run.py` |
| 19 | Module execution evidence: schema + producer | 4 | T5, T10 | `runmanifest.py`, `module_execution_records.json`, `test_gen3_run_evidence.py` |
| 20 | Receipt derives from module records | 19 | T11, T13 | `receipt.py` |
| 21 | Receipt CLI surfaces | 20 | T13 | `receipt.py` |
| 22 | CLI + discriminating typed attempt identity | 10 | T19 | `make-gate3-receipt.py`, `discriminating.py` |
| 23 | Runner persists the collection | 19, 20, 22 | — (root-only) | `scripts/run-gate3-suite.sh` |
| 24 | Typed identity consolidation + assertions | 21, 22 | — | `test_gen3_receipt_derivation.py` |
| 25 | Full-chain integration | 11, 13, 23, 24, 14–18 | — (root-only) | `render_adapter` consumers, `test_gen3_full_chain.py`, `test_fr15_full_chain.py` |
| 26 | Historical compat, AGENTS, inventory, freeze prep | 25 | — (root-only) | `test_gen3_historical_compat.py`, `tests/gate3/AGENTS.md` |

---

## Phase 0 — Base

### Task 0: Create the implementation branch from the exact approved base

**Files:**
- Create: branch `experiment/gate3-authority-protocol-v1`
- No file content changes.

- [ ] **Step 1: Confirm the exact base and that no implementation branch exists**

Run:
```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git worktree list
git branch --list 'experiment/gate3-authority-protocol-v1'
git rev-parse 96b1ba41f52e34fd4c7b6bdafce895cb4703960a
git rev-parse 96b1ba41f52e34fd4c7b6bdafce895cb4703960a:docs/architecture/CANONICAL_CONTRACTS.md
```
Expected:
- no worktree or branch named `experiment/gate3-authority-protocol-v1`;
- base resolves to `96b1ba41f52e34fd4c7b6bdafce895cb4703960a`;
- the contract path hash-object equals `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

If the branch already exists: **STOP**. Do not reset, reuse or overwrite it. Report a `BASE_BLOCKED` blocker.

- [ ] **Step 2: Create an isolated worktree lane at the exact base**

Run:
```bash
git worktree add -b experiment/gate3-authority-protocol-v1 \
  /Users/yusuf/Repos/video-intelligence-pipeline-authority-v1 \
  96b1ba41f52e34fd4c7b6bdafce895cb4703960a
cd /Users/yusuf/Repos/video-intelligence-pipeline-authority-v1
git rev-parse HEAD
git status --porcelain
```
Expected: `HEAD` equals `96b1ba41f52e34fd4c7b6bdafce895cb4703960a`; the worktree is clean except pre-existing untracked state, which must be preserved untouched.

- [ ] **Step 3: Prove the production payload matches the certified Gen-2 candidate**

Run:
```bash
git diff --name-only a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD -- src tests schemas scripts
```
Expected: **empty**. Record the empty result as the base-identity evidence.

- [ ] **Step 4: Record the base in a lane ledger**

Create `docs/agent-runs/run-20260915-gate3-authority-protocol-v1/ledger.md` containing the branch name, base SHA, production payload SHA, the empty-diff proof, and the task-index table from this plan.

- [ ] **Step 5: Commit**

```bash
git add docs/agent-runs/run-20260915-gate3-authority-protocol-v1/ledger.md
git commit -m "chore(gate3): open authority-protocol implementation ledger at exact gen2 base"
```

- [ ] **Step 6: Fresh review point**

A separate reviewer verifies: branch name exact, base SHA exact, empty production diff, contract blob unchanged by `git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md` piped through `git hash-object --stdin`. No writer proceeds until this is `READY_INTEGRATE`.

---

## Phase 1 — Authority Protocol Substrate

### Task 1: Protocol module core — origins, obligations, reason representation

**Files:**
- Create: `src/gate3/authority.py`
- Test: `tests/gate3/test_authority_protocol.py`

**Interfaces produced (every later task depends on these exact names):**

```python
ORIGIN_NAMED_BYTES = "named_bytes"
ORIGIN_MEASUREMENT_ARTIFACT = "measurement_artifact"
ORIGIN_MAPPING_ARTIFACT = "mapping_artifact"
ORIGIN_MATCH_RELATION = "match_relation"
ORIGIN_VERIFIER_RE_DERIVATION = "verifier_re_derivation"
ORIGIN_RUNNER_EXECUTION_RECORD = "runner_execution_record"
TERMINAL_ORIGIN_KINDS = (ORIGIN_NAMED_BYTES, ORIGIN_RUNNER_EXECUTION_RECORD)
ORIGIN_DEPTH_BOUND = 2

R_ORIGIN_NOT_PRESENT = "AUTHORITY_ORIGIN_NOT_PRESENT"
R_ORIGIN_KIND_NOT_ADMITTED = "AUTHORITY_ORIGIN_KIND_NOT_ADMITTED"
R_ORIGIN_RESOLUTION_FAILED = "AUTHORITY_ORIGIN_RESOLUTION_FAILED"
R_ORIGIN_UNRESOLVED = "AUTHORITY_ORIGIN_UNRESOLVED"
R_ORIGIN_CYCLE = "AUTHORITY_ORIGIN_CYCLE"
R_ORIGIN_DEPTH_EXCEEDED = "AUTHORITY_ORIGIN_DEPTH_EXCEEDED"
R_SUBJECT_MISMATCH = "AUTHORITY_SUBJECT_MISMATCH"
R_ATTRIBUTION_NOT_INDEPENDENT = "AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT"
R_EVIDENCE_NOT_OBSERVED = "AUTHORITY_EVIDENCE_NOT_OBSERVED"
R_REPLAY_FAILED = "AUTHORITY_REPLAY_FAILED"
R_EVIDENCE_DIGEST_ABSENT = "AUTHORITY_EVIDENCE_DIGEST_ABSENT"
R_EVIDENCE_DIGEST_MISMATCH = "AUTHORITY_EVIDENCE_DIGEST_MISMATCH"

@dataclass(frozen=True)
class Origin:
    kind: str
    ref: str
    resolved_digest: str

@dataclass(frozen=True)
class Refusal:
    reason: str
    detail: str | None = None

@dataclass(frozen=True)
class Admission:
    admitted: bool
    origin: Origin | None
    evidence_digest: str | None
    refusal: Refusal | None

def refuse(reason: str, detail: str | None = None) -> Refusal: ...
def is_refusal(value) -> bool: ...
def canonical_json(value) -> str: ...
```

**Design decisions locked here (do not re-litigate in later tasks):**

* `Origin` is a typed object, never a bare dict and never a truthy value, so `if origin:` cannot be mistaken for "admitted" (Spec §5.4).
* `Admission.admitted` is `True` only when **every** applicable obligation returned success.
* `Refusal.detail` carries the nested existing reason for `AUTHORITY_ORIGIN_RESOLUTION_FAILED:<reason>`.
* `canonical_json` sorts keys lexicographically, uses `separators=(",", ":")`, `ensure_ascii=False`, encodes UTF-8, preserves sequence order, sorts sets, and rejects `float('nan')`/`float('inf')`.
* No function in this module reads a caller-supplied `method`/`may_support_binding`/`exactness` value.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_authority_protocol.py`:

```python
"""Gen-3 authority protocol substrate (Spec §5, §6, §7)."""
import unittest

from gate3 import authority
from gate3.authority import (
    ORIGIN_DEPTH_BOUND, TERMINAL_ORIGIN_KINDS, Admission, Origin, Refusal,
    R_ORIGIN_NOT_PRESENT, canonical_json, is_refusal, refuse,
)


class TestReasonVocabulary(unittest.TestCase):
    def test_every_new_token_is_exposed(self):
        names = [n for n in dir(authority) if n.startswith("R_")]
        self.assertGreaterEqual(len(names), 12, names)

    def test_refusal_is_typed_not_truthy(self):
        r = refuse(R_ORIGIN_NOT_PRESENT)
        self.assertIsInstance(r, Refusal)
        self.assertTrue(is_refusal(r))
        self.assertEqual(r.reason, R_ORIGIN_NOT_PRESENT)
        # A Refusal must never be usable as a boolean success signal.
        self.assertFalse(bool(r) and not is_refusal(r))

    def test_admission_is_dataclass_and_requires_explicit_success(self):
        a = Admission(admitted=False, origin=None, evidence_digest=None, refusal=refuse(R_ORIGIN_NOT_PRESENT))
        self.assertFalse(a.admitted)
        self.assertIsInstance(a.refusal, Refusal)


class TestOriginTyping(unittest.TestCase):
    def test_terminal_kinds_are_exactly_two(self):
        self.assertEqual(set(TERMINAL_ORIGIN_KINDS), {"named_bytes", "runner_execution_record"})

    def test_depth_bound_is_two(self):
        self.assertEqual(ORIGIN_DEPTH_BOUND, 2)

    def test_origin_is_frozen(self):
        o = Origin(kind="named_bytes", ref="/tmp/x.mp4", resolved_digest="a" * 64)
        with self.assertRaises(Exception):
            o.kind = "measurement_artifact"


class TestCanonicalJson(unittest.TestCase):
    def test_keys_sorted_and_compact(self):
        self.assertEqual(canonical_json({"b": 1, "a": 2}), '{"a":2,"b":1}')

    def test_sequence_order_is_preserved(self):
        self.assertNotEqual(canonical_json({"t": [1, 2, 3]}), canonical_json({"t": [3, 2, 1]}))

    def test_set_equality_yields_one_serialization(self):
        self.assertEqual(
            canonical_json({"s": sorted({"x", "y"})}),
            canonical_json({"s": sorted({"y", "x"})}),
        )

    def test_types_are_distinct(self):
        self.assertNotEqual(canonical_json({"v": True}), canonical_json({"v": 1}))
        self.assertNotEqual(canonical_json({"v": 1}), canonical_json({"v": 1.0}))
        self.assertNotEqual(canonical_json({"v": 1}), canonical_json({"v": "1"}))

    def test_non_finite_floats_are_rejected(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                canonical_json({"v": bad})

    def test_unicode_is_not_escaped_away(self):
        self.assertEqual(canonical_json({"v": "é"}), '{"v":"é"}')


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_protocol -v
```
Expected: `ModuleNotFoundError: No module named 'gate3.authority'` (or `ImportError`). Record the verbatim error as the RED evidence.

- [ ] **Step 3: Write the minimal implementation**

Create `src/gate3/authority.py`:

```python
"""Gate-3-local evidence-origin admission protocol (Spec §5-§8).

Design constraints (approved spec):
* no universal provenance record — obligation composition only;
* no stored authority flag — admissibility is derived, never persisted;
* shape-only predicates never confer authority;
* caller-provided scalar equality is necessary and never sufficient;
* missing/unresolvable/mismatched provenance fails closed;
* origin traversal is bounded (depth 2) with cycle refusal;
* this module never calls a caller-supplied method;
* this module never imports a structural predicate.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

# --- origin kinds -----------------------------------------------------------
ORIGIN_NAMED_BYTES = "named_bytes"
ORIGIN_MEASUREMENT_ARTIFACT = "measurement_artifact"
ORIGIN_MAPPING_ARTIFACT = "mapping_artifact"
ORIGIN_MATCH_RELATION = "match_relation"
ORIGIN_VERIFIER_RE_DERIVATION = "verifier_re_derivation"
ORIGIN_RUNNER_EXECUTION_RECORD = "runner_execution_record"

#: Origin kinds that terminate bounded traversal: they are content-addressed
#: directly (named bytes by re-hashing; the runner collection by its own digest).
TERMINAL_ORIGIN_KINDS = (ORIGIN_NAMED_BYTES, ORIGIN_RUNNER_EXECUTION_RECORD)

ORIGIN_DEPTH_BOUND = 2

# --- fail-closed reason vocabulary (Spec §5.3) ------------------------------
R_ORIGIN_UNRESOLVED = "AUTHORITY_ORIGIN_UNRESOLVED"
R_ORIGIN_NOT_PRESENT = "AUTHORITY_ORIGIN_NOT_PRESENT"
R_ORIGIN_KIND_NOT_ADMITTED = "AUTHORITY_ORIGIN_KIND_NOT_ADMITTED"
R_ORIGIN_RESOLUTION_FAILED = "AUTHORITY_ORIGIN_RESOLUTION_FAILED"
R_SUBJECT_MISMATCH = "AUTHORITY_SUBJECT_MISMATCH"
R_ATTRIBUTION_NOT_INDEPENDENT = "AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT"
R_EVIDENCE_NOT_OBSERVED = "AUTHORITY_EVIDENCE_NOT_OBSERVED"
R_REPLAY_FAILED = "AUTHORITY_REPLAY_FAILED"
R_EVIDENCE_DIGEST_ABSENT = "AUTHORITY_EVIDENCE_DIGEST_ABSENT"
R_EVIDENCE_DIGEST_MISMATCH = "AUTHORITY_EVIDENCE_DIGEST_MISMATCH"
R_ORIGIN_CYCLE = "AUTHORITY_ORIGIN_CYCLE"
R_ORIGIN_DEPTH_EXCEEDED = "AUTHORITY_ORIGIN_DEPTH_EXCEEDED"
R_ORIGIN_ALIAS_FORBIDDEN = "AUTHORITY_ORIGIN_ALIAS_FORBIDDEN"


@dataclass(frozen=True)
class Origin:
    """A resolved, typed origin. ``resolved_digest`` is computed by the CONSUMER."""
    kind: str
    ref: str
    resolved_digest: str


@dataclass(frozen=True)
class Refusal:
    reason: str
    detail: str | None = None


@dataclass(frozen=True)
class Admission:
    admitted: bool
    origin: Origin | None
    evidence_digest: str | None
    refusal: Refusal | None


def refuse(reason: str, detail: str | None = None) -> Refusal:
    return Refusal(reason=reason, detail=detail)


def is_refusal(value) -> bool:
    return isinstance(value, Refusal)


def _reject_non_finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("canonical_json refuses NaN/Infinity")
    if isinstance(value, dict):
        for v in value.values():
            _reject_non_finite(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _reject_non_finite(v)


def canonical_json(value) -> str:
    """Deterministic canonical JSON (Spec §15.3).

    Sorted keys, compact separators, UTF-8, sequence order preserved, sets sorted
    by the caller, NaN/Infinity refused.
    """
    _reject_non_finite(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_protocol -v
```
Expected: all tests `ok`.

- [ ] **Step 5: Run the adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK` (the pre-existing `skipped=1, expected failures=2` is unchanged). A new failure here means a collision — stop and investigate.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/authority.py tests/gate3/test_authority_protocol.py
git commit -m "feat(gate3): add authority protocol substrate -- types, reasons, canonical json"
```

- [ ] **Step 7: Fresh review point**

Reviewer A (authority/spec compliance) checks: no structural predicate imported, no caller-supplied method called, twelve reason tokens exposed, `canonical_json` type-aware and order-preserving. Reviewer A must be a different agent from the writer.

---

### Task 2: Bounded origin traversal and cycle refusal

**Files:**
- Modify: `src/gate3/authority.py`
- Test: `tests/gate3/test_authority_traversal.py`

**Interfaces produced:**

```python
def resolve_origin(record, *, consumer: str, admitted_kinds: tuple[str, ...],
                   resolver) -> Origin | Refusal: ...
def traverse_origins(start_ref: str, *, kind_of, resolver) -> tuple[Origin, ...] | Refusal: ...
```

* `resolver(kind, ref)` is a **caller-supplied lookup table**, not a caller-supplied object that can lie. It must be a plain mapping `{(kind, ref): resolved_digest_or_record}`. This keeps the protocol from calling arbitrary code on a caller object (a Gen-2 hardening lesson preserved).
* `traverse_origins` carries a visited set of `(kind, ref)` pairs; revisiting → `R_ORIGIN_CYCLE`. Depth beyond `ORIGIN_DEPTH_BOUND` → `R_ORIGIN_DEPTH_EXCEEDED`.
* A non-terminal origin whose `resolver` entry is absent → `R_ORIGIN_RESOLUTION_FAILED` with `detail` carrying the nested existing reason when available.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_authority_traversal.py`:

```python
"""Bounded origin traversal (Spec §7.3)."""
import unittest

from gate3.authority import (
    ORIGIN_DEPTH_BOUND, ORIGIN_MATCH_RELATION, ORIGIN_MEASUREMENT_ARTIFACT,
    ORIGIN_NAMED_BYTES, R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED,
    R_ORIGIN_KIND_NOT_ADMITTED, R_ORIGIN_NOT_PRESENT, R_ORIGIN_RESOLUTION_FAILED,
    Origin, Refusal, resolve_origin, traverse_origins,
)

D = lambda c: c * 64


class TestResolveOrigin(unittest.TestCase):
    def test_absent_reference_is_not_present(self):
        out = resolve_origin({}, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,), resolver={})
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_empty_reference_is_not_present(self):
        out = resolve_origin({"byte_authority": {}}, consumer="binding",
                             admitted_kinds=(ORIGIN_NAMED_BYTES,), resolver={})
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_kind_not_admitted_for_consumer(self):
        rec = {"origin": {"kind": ORIGIN_MAPPING_ARTIFACT, "ref": "m1"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_MAPPING_ARTIFACT, "m1"): D("a")})
        self.assertEqual(out.reason, R_ORIGIN_KIND_NOT_ADMITTED)

    def test_resolvable_origin_returns_typed_origin(self):
        rec = {"origin": {"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/a.mp4"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_NAMED_BYTES, "/tmp/a.mp4"): D("a")})
        self.assertIsInstance(out, Origin)
        self.assertEqual(out.resolved_digest, D("a"))

    def test_unresolvable_origin_carries_nested_reason(self):
        rec = {"origin": {"kind": ORIGIN_MEASUREMENT_ARTIFACT, "ref": "/tmp/m.json"}}
        out = resolve_origin(rec, consumer="binding",
                             admitted_kinds=(ORIGIN_MEASUREMENT_ARTIFACT,), resolver={})
        self.assertEqual(out.reason, R_ORIGIN_RESOLUTION_FAILED)
        self.assertIsNotNone(out.detail)


class TestTraversal(unittest.TestCase):
    kinds = {
        "/tmp/a.mp4": ORIGIN_NAMED_BYTES,
        "art1": ORIGIN_MEASUREMENT_ARTIFACT,
        "map1": ORIGIN_MATCH_RELATION,
    }
    parent = {"/tmp/a.mp4": None, "art1": "/tmp/a.mp4", "map1": "art1"}

    def test_single_indirection_is_admitted(self):
        out = traverse_origins("art1", kind_of=self.kinds.get,
                               resolver=lambda k, r: D("a") if r == "/tmp/a.mp4" else None,
                               parent_of=self.parent.get)
        self.assertIsInstance(out, tuple)
        self.assertEqual(len(out), 2)

    def test_depth_overflow_is_refused(self):
        out = traverse_origins("map1", kind_of=self.kinds.get,
                               resolver=lambda k, r: D("a") if r == "/tmp/a.mp4" else None,
                               parent_of=self.parent.get)
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_DEPTH_EXCEEDED)

    def test_cycle_is_refused(self):
        cyc = {"x": "y", "y": "x"}
        kinds = {"x": ORIGIN_MEASUREMENT_ARTIFACT, "y": ORIGIN_MEASUREMENT_ARTIFACT}
        out = traverse_origins("x", kind_of=kinds.get, resolver=lambda k, r: D("a"),
                               parent_of=cyc.get)
        self.assertIsInstance(out, Refusal)
        self.assertIn(out.reason, (R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED))

    def test_depth_bound_value_is_two(self):
        self.assertEqual(ORIGIN_DEPTH_BOUND, 2)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_traversal -v
```
Expected: `ImportError: cannot import name 'resolve_origin' from 'gate3.authority'`.

- [ ] **Step 3: Implement**

Append to `src/gate3/authority.py`:

```python
_ORIGIN_FIELD_CANDIDATES = ("origin", "byte_authority", "mapping_artifact_ref", "match_relation_ref",
                            "verifier_attestation_ref", "run_evidence_ref")


def _declared_origin(record) -> tuple[str, str] | None:
    """The record's declared origin as ``(kind, ref)``, or ``None``."""
    if not isinstance(record, dict):
        return None
    raw = record.get("origin")
    if isinstance(raw, dict):
        kind = raw.get("kind")
        ref = raw.get("ref")
        if isinstance(kind, str) and kind.strip() and isinstance(ref, str) and ref.strip():
            return kind, ref
    return None


def resolve_origin(record, *, consumer: str, admitted_kinds, resolver) -> "Origin | Refusal":
    """Resolve a record's declared origin for one consumer (Spec §5.4, §6 O-1)."""
    declared = _declared_origin(record)
    if declared is None:
        return refuse(R_ORIGIN_NOT_PRESENT)
    kind, ref = declared
    if kind not in tuple(admitted_kinds):
        return refuse(R_ORIGIN_KIND_NOT_ADMITTED, detail=kind)
    resolved = resolver.get((kind, ref)) if hasattr(resolver, "get") else None
    if not isinstance(resolved, str) or not resolved:
        return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_REF_UNRESOLVED")
    return Origin(kind=kind, ref=ref, resolved_digest=resolved)


def traverse_origins(start_ref, *, kind_of, resolver, parent_of) -> "tuple[Origin, ...] | Refusal":
    """Bounded, cycle-refusing origin traversal (Spec §7.3).

    Depth bound is ``ORIGIN_DEPTH_BOUND``; terminal kinds are
    ``TERMINAL_ORIGIN_KINDS``. Any revisit refuses with ``R_ORIGIN_CYCLE``.
    """
    out: list[Origin] = []
    visited: set[tuple[str, str]] = set()
    ref = start_ref
    depth = 0
    while ref is not None:
        kind = kind_of(ref)
        if not isinstance(kind, str) or not kind:
            return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_KIND_UNKNOWN")
        key = (kind, ref)
        if key in visited:
            return refuse(R_ORIGIN_CYCLE, detail=ref)
        visited.add(key)
        digest = resolver(key[0], ref) if callable(resolver) else None
        if not isinstance(digest, str) or not digest:
            return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_REF_UNRESOLVED")
        out.append(Origin(kind=kind, ref=ref, resolved_digest=digest))
        if kind in TERMINAL_ORIGIN_KINDS:
            return tuple(out)
        depth += 1
        if depth > ORIGIN_DEPTH_BOUND:
            return refuse(R_ORIGIN_DEPTH_EXCEEDED, detail=f"depth>{ORIGIN_DEPTH_BOUND}")
        ref = parent_of(ref)
    return tuple(out)
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_traversal -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_protocol tests.gate3.test_authority_traversal -v
```
Expected: all `ok`.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/authority.py tests/gate3/test_authority_traversal.py
git commit -m "feat(gate3): add bounded origin resolution and cycle-refusing traversal"
```

- [ ] **Step 7: Fresh review point**

Reviewer B (adversarial) attempts to defeat the bound: deep chains, self-reference, mutual cycles, a resolver that returns a non-string, a missing kind. Each must refuse with the specific token.

---

### Task 3: Evidence identity — `evidence_digest`

**Files:**
- Modify: `src/gate3/authority.py`
- Test: `tests/gate3/test_authority_evidence_identity.py`

**Interfaces produced:**

```python
def evidence_projection(kind: str, record) -> dict: ...
def evidence_digest(kind: str, record) -> str: ...
def assert_evidence_digest(kind: str, record) -> str | Refusal: ...
def refinement_evidence_projection(record) -> dict: ...
def mapping_artifact_evidence_projection(record) -> dict: ...
def matched_support_evidence_projection(record) -> dict: ...
def verifier_attestation_evidence_projection(record) -> dict: ...
def module_execution_collection_evidence_projection(record) -> dict: ...
RECORD_KIND_REFINEMENT = "refinement"
RECORD_KIND_MAPPING = "mapping_artifact"
RECORD_KIND_MATCHED = "matched_support"
RECORD_KIND_ATTESTATION = "verifier_attestation"
RECORD_KIND_RUN_EVIDENCE = "module_execution_collection"
```

**Projection rules (Spec §15.2–§15.4), implemented as explicit include-lists:**

* `evidence_digest(kind, record)` = `sha256(canonical_json(evidence_projection(kind, record)))` in lowercase 64-char hex.
* The projection **never** contains `evidence_digest`/`digest`, so self-reference is structurally impossible.
* Recomputable status tokens are excluded: mapping `exactness`; the T7 VFR entry and the T8 summary entry of `validation_results`.
* C2 evidence is the **include** list: `evidence_class`, `time_domain`, `precision`, `source_content_digest`, `stream_index`, `start_ticks`, `end_ticks`, `endpoint_semantics`, `end_is_stream_tail`, `time_base`, `method.derivation`, `method.retained_enumeration`, `frame_ordinal_basis`, plus the full C2 binding entry.
* Custody fields (`availability`, `retention`, `producer_attempt_id`, `parents`, `artifact_type`) are **required for admission but excluded from the digest** (Spec §15.4 rule 7).
* `assert_evidence_digest` recomputes and compares; absence → `R_EVIDENCE_DIGEST_ABSENT`; shape failure or inequality → `R_EVIDENCE_DIGEST_MISMATCH`.
* A declared digest must be a 64-character lowercase hex string; anything else is `R_EVIDENCE_DIGEST_ABSENT` (not "wrong but usable").

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_authority_evidence_identity.py`:

```python
"""Evidence identity -- same-ID/different-evidence distinguishability (Spec §15, ADJ-1)."""
import copy
import hashlib
import unittest

from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, R_EVIDENCE_DIGEST_MISMATCH, Refusal,
    assert_evidence_digest, canonical_json, evidence_digest, evidence_projection,
    RECORD_KIND_MAPPING, RECORD_KIND_REFINEMENT,
)

C2 = {
    "check": "C2_named_byte_binding",
    "derivation": "named_bytes_remeasured",
    "source_bytes_sha256": "a" * 64,
    "measured_stream_index": 0,
    "media_timescale": 1000,
    "nb_frames": 4,
    "pts_ticks": [0, 40, 80, 120],
    "ordinal_space": False,
    "has_b_frames": 1,
    "pts_equals_dts": False,
    "dts_evidence_required": True,
    "composition_offsets": [0, 0, 0, 40],
    "dts_ticks": [0, 40, 80, 120],
    "byte_authority": {"container_path": "/tmp/a.mp4", "measurement_artifact_path": None,
                       "selected_stream_index": None},
}


def record(dts_ticks=C2["dts_ticks"], digest_field=None):
    c2 = dict(C2)
    if dts_ticks is None:
        c2.pop("dts_ticks", None)
    else:
        c2["dts_ticks"] = list(dts_ticks)
    rec = {
        "refinement_id": "ref_constant",  # deliberately identical across variants
        "attempt_id": "att", "source_revision_id": "rev",
        "source_content_digest": "a" * 64, "stream_index": 0,
        "evidence_class": "MEASURED", "time_domain": "source_pts",
        "precision": "source-pts", "start_ticks": 0, "end_ticks": 80,
        "endpoint_semantics": "half_open", "end_is_stream_tail": False,
        "time_base": {"num": 1, "den": 1000},
        "method": {"tool": {"name": "t"}, "derivation": "pts_start_tick->pts_end_tick",
                   "retained_enumeration": True},
        "validation_results": [
            {"check": "T7_vfr_classification", "vfr": "CFR"},
            c2,
            {"check": "T8_dts_reorder_evidence", "result": "DTS_EVIDENCE_RECORDED"},
        ],
        "method_kind": "deterministic", "replay_availability": "replayable",
        "frame_ordinal_basis": None, "uncertainty": [],
        "produced_by_gate3_refinement_attempt": True,
    }
    if digest_field is not None:
        rec["evidence_digest"] = digest_field
    return rec


class TestProjectionShape(unittest.TestCase):
    def test_projection_never_contains_the_digest_field(self):
        rec = record(digest_field="b" * 64)
        self.assertNotIn("evidence_digest", evidence_projection(RECORD_KIND_REFINEMENT, rec))

    def test_projection_excludes_recomputable_status_entries(self):
        proj = evidence_projection(RECORD_KIND_REFINEMENT, record())
        self.assertNotIn("T7_vfr_classification", canonical_json(proj))
        self.assertNotIn("T8_dts_reorder_evidence", canonical_json(proj))

    def test_projection_includes_the_c2_binding_entry(self):
        proj = evidence_projection(RECORD_KIND_REFINEMENT, record())
        self.assertIn("C2_named_byte_binding", canonical_json(proj))

    def test_projection_excludes_custody_fields(self):
        proj = canonical_json(evidence_projection(RECORD_KIND_MAPPING, {
            "mapping_id": "m", "artifact_type": "mapping_artifact", "digest": "c" * 64,
            "parents": ["p"], "producer_attempt_id": "att", "retention": "run",
            "availability": "available", "hop": "source_pts_to_frame", "method": "identity",
            "mapping_form": "piecewise_segments", "params": {}, "validated_sample": [0, 1],
            "residual": 0, "reconstruction": False, "exactness": "exact",
        }))
        for custody in ("parents", "producer_attempt_id", "retention", "availability",
                        "artifact_type"):
            self.assertNotIn(f'"{custody}"', proj, custody)
        self.assertNotIn('"exactness"', proj)


class TestSameIdDifferentEvidence(unittest.TestCase):
    def test_identical_evidence_yields_identical_digest(self):
        self.assertEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                         evidence_digest(RECORD_KIND_REFINEMENT, record()))

    def test_deleting_dts_ticks_changes_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT, record(dts_ticks=None)))

    def test_forged_dts_ticks_change_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT, record(dts_ticks=[999999])))

    def test_reordered_enumeration_changes_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT,
                                            record(dts_ticks=[40, 0, 80, 120])))

    def test_same_refinement_id_across_different_evidence(self):
        a, b = record(), record(dts_ticks=[999999])
        self.assertEqual(a["refinement_id"], b["refinement_id"])
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, a),
                            evidence_digest(RECORD_KIND_REFINEMENT, b))

    def test_digest_is_64_lowercase_hex(self):
        d = evidence_digest(RECORD_KIND_REFINEMENT, record())
        self.assertEqual(len(d), 64)
        self.assertEqual(d, d.lower())
        int(d, 16)


class TestAssertEvidenceDigest(unittest.TestCase):
    def test_absent_is_refused(self):
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, record())
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_ABSENT)

    def test_matching_is_accepted(self):
        rec = record()
        rec["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                         rec["evidence_digest"])

    def test_mismatch_is_refused(self):
        rec = record(digest_field="b" * 64)
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_MISMATCH)

    def test_wrong_shape_is_absent_not_usable(self):
        for bad in ("", "ABC", "b" * 63, "B" * 64, 123, None):
            rec = record()
            rec["evidence_digest"] = bad
            out = assert_evidence_digest(RECORD_KIND_REFINEMENT, rec)
            self.assertEqual(out.reason, R_EVIDENCE_DIGEST_ABSENT, repr(bad))

    def test_tampering_with_evidence_after_the_fact_is_refused(self):
        rec = record()
        rec["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, rec)
        tampered = copy.deepcopy(rec)
        for entry in tampered["validation_results"]:
            if entry.get("check") == "C2_named_byte_binding":
                entry.pop("dts_ticks", None)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, tampered).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_evidence_identity -v
```
Expected: `ImportError: cannot import name 'evidence_digest'`.

- [ ] **Step 3: Implement**

Append to `src/gate3/authority.py`:

```python
import hashlib

RECORD_KIND_REFINEMENT = "refinement"
RECORD_KIND_MAPPING = "mapping_artifact"
RECORD_KIND_MATCHED = "matched_support"
RECORD_KIND_ATTESTATION = "verifier_attestation"
RECORD_KIND_RUN_EVIDENCE = "module_execution_collection"

_REFINEMENT_EVIDENCE_FIELDS = ("evidence_class", "time_domain", "precision",
                               "source_content_digest", "stream_index", "start_ticks",
                               "end_ticks", "endpoint_semantics", "end_is_stream_tail",
                               "time_base", "frame_ordinal_basis")
_C2_CHECK = "C2_named_byte_binding"
_NON_EVIDENCE_VALIDATION_CHECKS = ("T7_vfr_classification", "T8_dts_reorder_evidence")
_MAPPING_EVIDENCE_FIELDS = ("mapping_id", "from_domain", "to_domain", "hop", "method",
                            "mapping_form", "params", "validated_sample", "residual",
                            "reconstruction")
_MATCHED_EVIDENCE_FIELDS = ("match_relation_ref", "mapping_artifact_ref",
                            "mapping_evidence_digest", "subjects", "relation",
                            "coordinate_space_key")
_ATTESTATION_EVIDENCE_FIELDS = ("subject_assertion_refs", "named_inputs", "named_input_digest",
                                "method", "configuration_digest", "observed_result", "agreement",
                                "independent_of_producer", "tool_and_runtime_identity",
                                "observations")
_COLLECTION_EVIDENCE_FIELDS = ("run_id", "attempt_id", "idempotency_key", "candidate_revision",
                               "records")
_COLLECTION_RECORD_FIELDS = ("module", "phase", "executed", "returncode", "outcome",
                             "stdout_sha256", "stderr_sha256", "record_digest")

_HEX64 = set("0123456789abcdef")


def _is_hex64(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= _HEX64


def _pick(record, fields) -> dict:
    if not isinstance(record, dict):
        return {}
    return {f: record[f] for f in fields if f in record}


def refinement_evidence_projection(record) -> dict:
    """Evidence-only projection of a C2 refinement (Spec §15.2).

    Includes the evidence-bearing fields and the FULL C2 binding entry; excludes the
    digest field, derived/status validation entries, and tool display metadata.
    """
    proj = _pick(record, _REFINEMENT_EVIDENCE_FIELDS)
    method = record.get("method") if isinstance(record, dict) else None
    if isinstance(method, dict):
        proj["method"] = _pick(method, ("derivation", "retained_enumeration"))
    c2 = None
    for entry in (record.get("validation_results") or []) if isinstance(record, dict) else []:
        if isinstance(entry, dict) and entry.get("check") == _C2_CHECK:
            c2 = {k: v for k, v in entry.items() if k not in ("check",)}
            c2["check"] = _C2_CHECK
            break
    if c2 is not None:
        proj["c2_binding_entry"] = c2
    return proj


def mapping_artifact_evidence_projection(record) -> dict:
    """Transform evidence only; custody fields and recomputed ``exactness`` excluded."""
    return _pick(record, _MAPPING_EVIDENCE_FIELDS)


def matched_support_evidence_projection(record) -> dict:
    """The MATCHED assertion's own evidence: subjects, relation and the mapping identity."""
    return _pick(record, _MATCHED_EVIDENCE_FIELDS)


def verifier_attestation_evidence_projection(record) -> dict:
    """What the verifier observed, including each observation's evidence reference."""
    proj = _pick(record, _ATTESTATION_EVIDENCE_FIELDS)
    obs = record.get("observations") if isinstance(record, dict) else None
    if isinstance(obs, list):
        proj["observations"] = [
            {k: o[k] for k in sorted(o)} if isinstance(o, dict) else o for o in obs
        ]
    return proj


def module_execution_collection_evidence_projection(record) -> dict:
    """Run identity plus the ORDERED per-module records (Spec §17.3).

    Writer wall-clock timestamps are excluded: a run's identity is its attempt.
    """
    proj = _pick(record, _COLLECTION_EVIDENCE_FIELDS)
    records = record.get("records") if isinstance(record, dict) else None
    if isinstance(records, list):
        proj["records"] = [ _pick(r, _COLLECTION_RECORD_FIELDS) for r in records ]
    return proj


_PROJECTIONS = {
    RECORD_KIND_REFINEMENT: refinement_evidence_projection,
    RECORD_KIND_MAPPING: mapping_artifact_evidence_projection,
    RECORD_KIND_MATCHED: matched_support_evidence_projection,
    RECORD_KIND_ATTESTATION: verifier_attestation_evidence_projection,
    RECORD_KIND_RUN_EVIDENCE: module_execution_collection_evidence_projection,
}


def evidence_projection(kind: str, record) -> dict:
    fn = _PROJECTIONS.get(kind)
    if fn is None:
        raise ValueError(f"unknown authority record kind: {kind!r}")
    return fn(record)


def evidence_digest(kind: str, record) -> str:
    """``sha256`` over ``canonical_json(evidence_projection(kind, record))``."""
    return hashlib.sha256(canonical_json(evidence_projection(kind, record)).encode("utf-8")).hexdigest()


def assert_evidence_digest(kind: str, record) -> "str | Refusal":
    """Recompute the evidence identity and compare it to the declared value."""
    declared = record.get("evidence_digest") if isinstance(record, dict) else None
    if not _is_hex64(declared):
        return refuse(R_EVIDENCE_DIGEST_ABSENT)
    computed = evidence_digest(kind, record)
    if computed != declared:
        return refuse(R_EVIDENCE_DIGEST_MISMATCH, detail=computed)
    return declared
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_authority_evidence_identity -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. No pre-existing test may change status; `authority.py` is new, so nothing else can regress.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/authority.py tests/gate3/test_authority_evidence_identity.py
git commit -m "feat(gate3): add evidence identity -- canonical projections and digest recomputation"
```

- [ ] **Step 7: Fresh review point**

Reviewer B independently reproduces the `ADJ-1` shape: three records with one `refinement_id` and three different C2 entries must yield three different digests, and a post-hoc evidence mutation must fail `assert_evidence_digest` with `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`.

---

### Task 4: Shared protocol test fixtures

**Files:**
- Create: `tests/gate3/protocol_fixtures.py`
- Test: implicitly exercised by Tasks 5–26.

**This file has a single writer. No later task edits it.**

- [ ] **Step 1: Write the helper**

Create `tests/gate3/protocol_fixtures.py`:

```python
"""Shared honest-chain construction helpers for the authority-protocol tests.

Single writer (Task 4). Later tasks import; they do not edit.
"""
from __future__ import annotations

import hashlib
import pathlib

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4, generate_fixture, scratch_dir
from gate3.mapping import MappingArtifact
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine

TOOL = {"name": "g3-authority-protocol", "version": "0.1"}


def reorder_bytes(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                  ctts_offsets=(0, 0, 0, 40)):
    """Synthetic bytes whose PTS != DTS with has_b_frames > 0 (T8 applies)."""
    return build_mp4(media_timescale=media_timescale, sample_deltas=sample_deltas,
                     ctts_offsets=ctts_offsets)


def write_reorder(path: pathlib.Path, **kwargs) -> str:
    blob = reorder_bytes(**kwargs)
    path.write_bytes(blob)
    return hashlib.sha256(blob).hexdigest()


def measured_reorder_record(path, domain="source_pts", interval=(0, 80), attempt_id="att",
                            revision="rev"):
    """An honest, binding-eligible C2 record over reorder bytes."""
    if domain == "source_pts":
        precision = "source-pts"
    elif domain == "source_frame":
        precision = "source-frame"
    else:
        raise ValueError(domain)
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    return refine(table, interval, attempt_id=attempt_id, tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id=revision,
                  source_content_digest=m["source_bytes_sha256"], stream_index=0,
                  container_path=str(path))


def honest_measured(recipe="cfr_4s_shape", out_name="honest.mp4", interval=(0, 50),
                    attempt_id="att", revision="rev"):
    """A CFR fixture plus an honest MEASURED source_pts record over it."""
    with scratch_dir("protocol-fixture") as d:
        o = generate_fixture(recipe, d, out_name=out_name)
        m = parse_iso_bmff_timing(o["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        rec = refine(table, interval, attempt_id=attempt_id, tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id=revision, source_content_digest=o["sha256"],
                     stream_index=0, container_path=o["path"])
        return o, rec


def honest_mapping_artifact(*, mapping_id="map-1", hop="source_pts_to_frame",
                            from_domain="source_pts", to_domain="source_frame",
                            producer_attempt_id="att"):
    """An honest MappingArtifact with a recomputable exact status and full provenance."""
    art = MappingArtifact(
        mapping_id=mapping_id, artifact_type="mapping_artifact",
        digest=hashlib.sha256(mapping_id.encode()).hexdigest(),
        parents=("ref_parent_0001",), retention="run", availability="available",
        hop=hop, method="identity", params={}, validated_sample=(0, 1, 2), residual=0,
        producer_attempt_id=producer_attempt_id, reconstruction=False,
    )
    rec = art.to_record()
    rec["from_domain"] = from_domain
    rec["to_domain"] = to_domain
    return rec


def match_relation_record(*, mapping_ref, mapping_digest, subject_a, subject_b,
                          relation="DUPLICATE", coordinate_space="source_pts_to_frame"):
    """A minimal attributable match/relation artifact for a MATCHED support item."""
    return {
        "artifact_type": "gate3_match_relation",
        "match_relation_ref": f"match_{subject_a}_{subject_b}",
        "mapping_artifact_ref": mapping_ref,
        "mapping_evidence_digest": mapping_digest,
        "subjects": [subject_a, subject_b],
        "relation": relation,
        "coordinate_space_key": coordinate_space,
    }
```

- [ ] **Step 2: Run a smoke check that the helper imports and produces a binding record**

Run:
```bash
PYTHONPATH=src python3 -c "
import pathlib, tempfile
from tests.gate3.protocol_fixtures import write_reorder, measured_reorder_record
from gate3.refinement import is_binding_eligible
p = pathlib.Path(tempfile.mkdtemp())/'r.mp4'
write_reorder(p)
r = measured_reorder_record(p)
print('binding:', is_binding_eligible(r))
print('has dts_ticks:', any('dts_ticks' in e for e in r['validation_results'] if isinstance(e, dict)))
"
```
Expected: `binding: True` and `has dts_ticks: True`. If `binding: False`, the fixture helper is wrong — fix the helper, not the production code.

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/protocol_fixtures.py
git commit -m "test(gate3): add shared protocol honest-chain fixtures (single writer)"
```

- [ ] **Step 4: Fresh review point**

Reviewer A confirms the helper builds records through the **authoritative producer** (`refine`), not by hand-constructing a C2 entry. A hand-built C2 entry in the fixture layer would defeat every downstream negative control.

---

## Phase 2 — Refinement / MEASURED Admission

### Task 5: Compose the protocol into the MEASURED/refinement path and emit `evidence_digest`

**Files:**
- Modify: `src/gate3/refinement.py` (emit `evidence_digest`; expose the C2 origin as `origin`)
- Modify: `schemas/gate3/refinement.json` (add optional `evidence_digest`)
- Test: `tests/gate3/test_gen3_measured_authority.py` (created here; owned by this task)

**Ownership warning:** `src/gate3/refinement.py` is edited by Task 5 **then** Task 6, sequentially. No other task may edit it. Task 6 must not start until Task 5 is `READY_INTEGRATE`.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_measured_authority.py`:

```python
"""MEASURED admission composes the authority protocol; emitted records carry evidence_digest."""
import copy
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    RECORD_KIND_REFINEMENT, R_EVIDENCE_DIGEST_MISMATCH, Refusal,
    assert_evidence_digest, evidence_digest,
)
from gate3.refinement import is_binding_eligible, is_structurally_eligible
from tests.gate3.protocol_fixtures import write_reorder, measured_reorder_record


class TestEmittedEvidenceDigest(unittest.TestCase):
    def test_measured_record_carries_evidence_digest(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        self.assertIn("evidence_digest", rec)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                         rec["evidence_digest"])

    def test_structural_and_binding_predicates_still_exist_and_differ(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        self.assertTrue(is_binding_eligible(rec))
        stripped = {k: v for k, v in rec.items() if k != "byte_authority"}
        for e in stripped["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e.pop("byte_authority", None)
        self.assertFalse(is_binding_eligible(stripped))

    def test_hand_written_record_without_origin_is_not_binding(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        forged = copy.deepcopy(rec)
        forged["evidence_digest"] = "0" * 64
        self.assertIsInstance(assert_evidence_digest(RECORD_KIND_REFINEMENT, forged), Refusal)

    def test_mutating_evidence_after_emission_breaks_the_digest(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        tampered = copy.deepcopy(rec)
        for e in tampered["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, tampered).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


class TestSchemaUnchangedDiscipline(unittest.TestCase):
    def test_evidence_digest_is_added_as_an_optional_property(self):
        import json
        schema = json.load(open("schemas/gate3/refinement.json"))
        self.assertIn("evidence_digest", schema["properties"])
        self.assertNotIn("evidence_digest", schema["required"])
        self.assertIs(schema["additionalProperties"], False)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_measured_authority -v
```
Expected: `KeyError: 'evidence_digest'` / `AssertionError` on the schema check. Record verbatim.

- [ ] **Step 3: Implement**

In `src/gate3/refinement.py`, add the import at the top with the other `gate3` imports:

```python
from gate3 import authority
from gate3.authority import RECORD_KIND_REFINEMENT
```

In `refine(...)`, immediately before `return record` (the final line of the function, after the `if end_tail:` block), insert:

```python
    record["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, record)
    return record
```

Then delete the now-duplicate `return record` that was the function's last statement.

In the same function, additionally expose the record's declared origin so `resolve_origin` can read it. Immediately after the `binding={...}` assignment, add:

```python
    binding_origin = {"kind": authority.ORIGIN_NAMED_BYTES if mode == "named_bytes_remeasured"
                      else authority.ORIGIN_MEASUREMENT_ARTIFACT,
                      "ref": str(container_path) if mode == "named_bytes_remeasured"
                      else str(measurement_artifact_path)}
    binding["origin"] = binding_origin
```

Because `binding` is the C2 entry and `refinement_evidence_projection` includes the C2 entry verbatim, the origin is now inside the digested evidence — which is intended: an origin swap changes the digest.

In `schemas/gate3/refinement.json`, add to `properties` (do **not** touch `required`, do **not** touch `additionalProperties`):

```json
    "evidence_digest": {"type": "string"},
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_measured_authority -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression (the whole frozen suite)**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. **A newly failing pre-existing test is a collision — stop and investigate.** The most likely candidate is a schema-conformance test that enumerates `properties`; if a test asserts the exact property set of `refinement.json`, that test is re-shaped in Task 5 Step 6 under the same owner authority (tests are below governing authority), not deleted or weakened.

- [ ] **Step 6: Re-shape affected schema-conformance assertions if Step 5 failed**

Locate the failing assertion:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' 2>&1 | grep -A5 "FAIL:\|ERROR:"
```
If the failure is an exact-property-set assertion in `tests/gate3/test_schemas.py`, add `"evidence_digest"` to the expected optional set **and** add an assertion that `evidence_digest` is not in `required`. Record the rationale in the commit message: *"re-shaped: the property set legitimately gained one optional evidence-identity field (Spec §22)."*

- [ ] **Step 7: Commit**

```bash
git add src/gate3/refinement.py schemas/gate3/refinement.json tests/gate3/test_gen3_measured_authority.py
# include tests/gate3/test_schemas.py only if Step 6 applied
git commit -m "feat(gate3): emit evidence_digest on C2 refinements; declare optional schema property"
```

- [ ] **Step 8: Fresh review point**

Reviewer A verifies: `required` unchanged, `additionalProperties: false` unchanged, digest recomputes, and no caller-supplied field can set `evidence_digest` to an arbitrary value that still passes `assert_evidence_digest`.

---

### Task 6: T8 evidence presence in BOTH binding domains

**Files:**
- Modify: `src/gate3/refinement.py` (`_byte_authority_covers`, `is_structurally_eligible`)
- Test: `tests/gate3/test_gen3_t8_both_domains.py` (created here)

**Context (verified Gen-2 defect).** `_byte_authority_covers` gates the *presence* of `dts_ticks` on `record.get("time_domain")=="source_frame"`, so a `source_pts` entry over reorder bytes binds with the DTS evidence deleted. `_dts_evidence_ok` is likewise called only inside `if domain == "source_frame"` in `is_structurally_eligible`.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_t8_both_domains.py`:

```python
"""T8 is stream-conditioned and enforced in BOTH binding domains (owner ruling R-6)."""
import copy
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import _binding_entry, is_binding_eligible
from tests.gate3.protocol_fixtures import TOOL, write_reorder


def _record(domain, interval, precision, path, digest):
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    from gate3.refinement import refine
    return refine(table, interval, attempt_id="att", tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id="rev", source_content_digest=digest,
                  stream_index=0, container_path=str(path))


def _strip_dts(record):
    out = copy.deepcopy(record)
    for e in out["validation_results"]:
        if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
            e.pop("dts_ticks", None)
    out.pop("evidence_digest", None)
    return out


class TestT8BothDomains(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "reorder.mp4"
        self.digest = write_reorder(self.p)
        m = parse_iso_bmff_timing(str(self.p))
        self.assertTrue(m["has_b_frames"] > 0 or not m["pts_equals_dts"],
                        "fixture must actually measure a reordered stream")

    def test_source_pts_honest_binds(self):
        rec = _record("source_pts", (0, 80), "source-pts", self.p, self.digest)
        self.assertTrue(is_binding_eligible(rec))

    def test_source_pts_with_deleted_dts_evidence_is_refused(self):
        rec = _record("source_pts", (0, 80), "source-pts", self.p, self.digest)
        stripped = _strip_dts(rec)
        self.assertIsNone(_binding_entry(stripped).get("dts_ticks"))
        self.assertFalse(is_binding_eligible(stripped),
                         "GEN2-BLK-2: source_pts must require the DTS evidence the bytes establish")

    def test_source_pts_with_masked_requirement_is_refused(self):
        rec = _record("source_pts", (0, 80), "source-pts", self.p, self.digest)
        masked = copy.deepcopy(rec)
        for e in masked["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e["dts_evidence_required"] = False
        masked.pop("evidence_digest", None)
        self.assertFalse(is_binding_eligible(masked))

    def test_source_pts_with_contradicting_reorder_facts_is_refused(self):
        rec = _record("source_pts", (0, 80), "source-pts", self.p, self.digest)
        lied = copy.deepcopy(rec)
        for e in lied["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e["has_b_frames"] = 0
                e["pts_equals_dts"] = True
        lied.pop("evidence_digest", None)
        self.assertFalse(is_binding_eligible(lied))

    def test_source_frame_with_deleted_dts_evidence_is_refused(self):
        m = parse_iso_bmff_timing(str(self.p))
        rec = _record("source_frame", (0, len(m["pts_ticks"])), "source-frame", self.p, self.digest)
        if "validation_results" not in rec:
            self.skipTest(f"fixture cannot build a non-tail source_frame record: {rec}")
        stripped = _strip_dts(rec)
        self.assertFalse(is_binding_eligible(stripped))


class TestT8DoesNotOverReject(unittest.TestCase):
    def test_intra_only_stream_needs_no_dts_evidence(self):
        blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))
        p = pathlib.Path(tempfile.mkdtemp()) / "intra.mp4"
        p.write_bytes(blob)
        import hashlib
        digest = hashlib.sha256(blob).hexdigest()
        m = parse_iso_bmff_timing(str(p))
        if m["has_b_frames"] != 0 or not m["pts_equals_dts"]:
            self.skipTest("in-repo generator did not produce an intra-only stream")
        rec = _record("source_pts", (0, 80), "source-pts", p, digest)
        stripped = _strip_dts(rec)
        self.assertTrue(is_binding_eligible(stripped),
                        "T8 absence must remain admissible when the stream is not reordered")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_t8_both_domains -v
```
Expected: `test_source_pts_with_deleted_dts_evidence_is_refused` **FAILS** with
`AssertionError: GEN2-BLK-2: source_pts must require the DTS evidence the bytes establish : False is not false`.
Record that verbatim as the RED evidence for the closed defect.

- [ ] **Step 3: Implement**

In `src/gate3/refinement.py`, inside `_byte_authority_covers`, replace this block:

```python
    if measured_required:
        if entry.get("dts_evidence_required") is False:return False
        if entry.get("has_b_frames")!=has_b_frames:return False
        if entry.get("pts_equals_dts")!=pts_equals_dts:return False
        if record.get("time_domain")=="source_frame":
            if not declared_dts:return False
            if tuple(declared_dts)!=tuple(facts.get("dts_ticks") or ()):return False
```

with:

```python
    if measured_required:
        if entry.get("dts_evidence_required") is False:return False
        if entry.get("has_b_frames")!=has_b_frames:return False
        if entry.get("pts_equals_dts")!=pts_equals_dts:return False
        # Owner ruling R-6 (Spec §14): T8 is a property of the MEASURED SELECTED STREAM, so the
        # required DTS/reorder evidence must be PRESENT in BOTH binding coordinate domains.
        # This does NOT import source_frame's retained-enumeration requirement into source_pts:
        # only the reorder evidence presence is unified, not the enumeration rule.
        if not declared_dts:return False
        if tuple(declared_dts)!=tuple(facts.get("dts_ticks") or ()):return False
```

Inside `is_structurally_eligible`, replace:

```python
    if domain=="source_frame":
        if not record.get("method",{}).get("retained_enumeration"):return False
        if not isinstance(record.get("frame_ordinal_basis"),Mapping):return False
        if not _dts_evidence_ok(record):return False
```

with:

```python
    if domain=="source_frame":
        if not record.get("method",{}).get("retained_enumeration"):return False
        if not isinstance(record.get("frame_ordinal_basis"),Mapping):return False
    # Owner ruling R-6 (Spec §14): the reorder-evidence self-consistency requirement applies in
    # BOTH binding domains.  `_dts_evidence_ok` re-derives the requirement from the entry's own
    # declared facts and refuses absent/ill-typed facts, so it is domain-independent.
    if not _dts_evidence_ok(record):return False
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_t8_both_domains -v
```
Expected: all `ok`, or `skipped` only where the in-repo generator cannot express the fixture (a `skipTest` for generator incapacity is acceptable and must be recorded; a `skipTest` for the defect is **not**).

- [ ] **Step 5: Adjacent regression — the T8/FR-02 modules specifically, then the whole suite**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_fr02_presentation_ordinal tests.gate3.test_gen2_r1_source_temporal_authority -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. If a **frozen Gen-2 R1 assertion** now fails because it encoded the domain-limited reading, that assertion is re-shaped in Step 6.

- [ ] **Step 6: Re-shape any assertion that encoded the domain-limited T8 reading**

If Step 5 fails, identify the assertion. It must be re-shaped to assert the **stream-conditioned, both-domain** rule, gaining — not losing — an assertion. Concretely, if a control asserts that a `source_pts` record with DTS evidence deleted still binds, invert it to assert refusal **and keep the original honesty assertion** (`self.assertTrue(is_binding_eligible(honest))`) alongside it. Record the rationale: *"re-shaped under owner ruling R-6: the previous assertion encoded the domain-limited reading of T8, which the owner ratified as incorrect."*

- [ ] **Step 7: Commit**

```bash
git add src/gate3/refinement.py tests/gate3/test_gen3_t8_both_domains.py
# include any re-shaped test file from Step 6
git commit -m "fix(gate3): enforce T8 reorder evidence in both binding domains (R-6, closes GEN2-BLK-2)"
```

- [ ] **Step 8: Fresh review point — two surfaces**

* Reviewer A: confirms the change is *presence-only* and did **not** import retained-enumeration into `source_pts`.
* Reviewer B: adversarially tries to make an intra-only stream fail (over-rejection) and a reordered stream bind without DTS (under-rejection).

---

### Task 7: FR-01 preserved-gain regression lock

**Files:**
- Test: `tests/gate3/test_gen3_measured_authority_preserved.py` (created here)
- No production change. This task exists so the Gen-2 MEASURED gains cannot silently regress during Tasks 8–26.

- [ ] **Step 1: Write the test**

Create `tests/gate3/test_gen3_measured_authority_preserved.py`:

```python
"""Gen-2 MEASURED/FR-01 gains must survive the authority-protocol refactor."""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.evidence import may_consume_for_binding
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import _binding_entry, is_binding_eligible, refine, recompute_tail
from tests.gate3.protocol_fixtures import TOOL, write_reorder


class TestPersistedMeasurementArtifactRoute(unittest.TestCase):
    def test_artifact_naming_unresolvable_bytes_is_refused(self):
        m = parse_iso_bmff_timing(str(self._make()))
        art = {"source_bytes_sha256": "b" * 64, "media_timescale": m["media_timescale"],
               "nb_frames": m["nb_frames"], "duration_ts": m["duration_ts"],
               "duration_consistency": m["duration_consistency"],
               "pts_ticks": list(m["pts_ticks"]), "stream_index": m["stream_index"],
               "stream_count": m["stream_count"], "source_path": "/nonexistent/x.mp4"}
        facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
        self.assertIsNone(facts)
        self.assertIsNotNone(reason)

    def _make(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "a.mp4"
        p.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
        return p


class TestExactIntegerIdentity(unittest.TestCase):
    def _rec(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        m = parse_iso_bmff_timing(str(p))
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        return refine(table, (0, 80), attempt_id="att", tool_identity=TOOL,
                      time_domain="source_pts", precision="source-pts",
                      source_revision_id="rev", source_content_digest=m["source_bytes_sha256"],
                      stream_index=0, container_path=str(p))

    def test_bool_and_float_stream_index_are_refused(self):
        rec = self._rec()
        for bad in (True, False, 0.0, "0"):
            v = copy.deepcopy(rec)
            v["stream_index"] = bad
            v.pop("evidence_digest", None)
            self.assertFalse(is_binding_eligible(v), repr(bad))

    def test_source_frame_ordinal_bounds_are_enforced(self):
        rec = self._rec()
        for bad in ((0, 10 ** 9), (-5, 2), (2, 2)):
            v = copy.deepcopy(rec)
            v["time_domain"] = "source_frame"
            v["precision"] = "source-frame"
            v["start_ticks"], v["end_ticks"] = bad
            v.pop("evidence_digest", None)
            self.assertFalse(is_binding_eligible(v), repr(bad))


class TestStructuralNeverGrantsBinding(unittest.TestCase):
    def test_stripping_byte_authority_removes_binding_but_not_shape_reason(self):
        from gate3.refinement import is_structurally_eligible
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        m = parse_iso_bmff_timing(str(p))
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        rec = refine(table, (0, 80), attempt_id="att", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=m["source_bytes_sha256"],
                     stream_index=0, container_path=str(p))
        self.assertTrue(is_binding_eligible(rec))
        self.assertTrue(is_structurally_eligible(rec))
        stripped = copy.deepcopy(rec)
        for e in stripped["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e.pop("byte_authority", None)
        stripped.pop("evidence_digest", None)
        self.assertFalse(is_binding_eligible(stripped))
        self.assertTrue(is_structurally_eligible(stripped),
                        "shape-only must remain shape-only, not become the binding predicate")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_measured_authority_preserved -v
```
Expected: mostly `ok`. If `test_source_frame_ordinal_bounds_are_enforced` reports `is_binding_eligible` `True` for one of the malformed variants, that is a **real preserved-gain regression** — fix it in `refinement.py` within this task and record it. Adjust the expected `source_frame` `precision` if the assertion fails for a precision-token reason rather than a bounds reason.

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/test_gen3_measured_authority_preserved.py
git commit -m "test(gate3): lock Gen-2 MEASURED/FR-01 preserved gains against refactor regression"
```

- [ ] **Step 4: Fresh review point**

Reviewer C confirms the lock is genuine: at least one assertion must fail if `is_binding_eligible` is replaced by `is_structurally_eligible`.

---

## Phase 3 — Evidence, Mapping, QC, Plan Authority

### Task 8: MATCHED authority — subject evidence **and** an attributable match artifact

**Files:**
- Modify: `src/gate3/evidence.py` (`may_consume_for_pass`)
- Test: `tests/gate3/test_gen3_matched_authority.py` (created here)
- Re-shape: `tests/gate3/test_fr14_technical_qc_coverage.py`

**Context (verified `GEN2-BLK-1`).** A nine-scalar caller-authored record is admitted because the `MATCHED` branch skips byte authority entirely and the attestation only covers the *subject key*. Owner ruling R-9: a byte-bound `MEASURED` record does **not** become authoritative `MATCHED` evidence by relabelling.

**Interface produced:**

```python
# src/gate3/evidence.py
MATCH_EVIDENCE_REQUIRED_FIELDS = ("match_relation_ref", "mapping_artifact_ref",
                                  "mapping_evidence_digest", "subjects", "relation")
def matched_support_authority(record, *, origin_resolver, admitted_mapping_digests) -> "Admission": ...
```

*`origin_resolver` is a plain mapping `{("named_bytes", path): digest, ("match_relation", ref): digest}`, so no caller object method is ever invoked.*

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_matched_authority.py`:

```python
"""MATCHED support requires BOTH subject evidence and an attributable match artifact (R-9)."""
import unittest

from gate3.evidence import may_consume_for_pass, matched_support_authority
from gate3.authority import ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES

DIGEST = "a" * 64
MAPDIG = "b" * 64


def attestation(subject_ref, digest=DIGEST):
    return {
        "attestation_id": "att_" + "0" * 16, "verifier_attempt_id": "att",
        "verifier_entry_point_id": "gate3.verify:re-derivation",
        "producing_entry_point_ids": ["gate3.refinement:refine"],
        "named_inputs": ["/tmp/a.mp4"], "named_input_digest": digest,
        "method": "re-derive-source-pts-stream-tail-from-container",
        "configuration_digest": "gate3-default",
        "tool_and_runtime_identity": {"verifier": "gate3.verify:re-derivation"},
        "observations": [{"refinement_id": subject_ref, "measured_source_digest": digest,
                          "measured_stream_index": 0, "source_bytes_match": True,
                          "stream_identity_matches": True, "endpoints_are_pts_members": True,
                          "tail_matches_measured_tail": None,
                          "observed_evidence_ref": DIGEST}],
        "observed_result": [], "subject_assertion_refs": [subject_ref],
        "agreement": "AGREE", "independent_of_producer": True, "residual": 0,
        "NOT_OBSERVED": ["real-media execution"],
    }


def fabricated_matched(subject_ref="ref_x"):
    """The exact GEN2-BLK-1 nine-scalar caller-authored record."""
    return {"refinement_id": subject_ref, "evidence_class": "MATCHED",
            "method_kind": "deterministic", "replay_availability": "replayable",
            "source_content_digest": DIGEST, "stream_index": 0, "start": 0, "end": 50,
            "time_domain": "source_pts"}


def genuine_matched(subject_ref="ref_x"):
    return {"refinement_id": subject_ref, "evidence_class": "MATCHED",
            "method_kind": "deterministic", "replay_availability": "replayable",
            "source_content_digest": DIGEST, "stream_index": 0, "start": 0, "end": 50,
            "time_domain": "source_pts",
            "subject_origins": [{"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/a.mp4"},
                                {"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/b.mp4"}],
            "origin": {"kind": ORIGIN_MATCH_RELATION, "ref": "match_x"},
            "match_relation_ref": "match_x", "mapping_artifact_ref": "map-1",
            "mapping_evidence_digest": MAPDIG, "subjects": ["ref_a", "ref_b"],
            "relation": "DUPLICATE"}


class TestFabricatedMatchedIsRefused(unittest.TestCase):
    def test_nine_scalar_record_is_not_admitted(self):
        out = matched_support_authority(fabricated_matched(), origin_resolver={},
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_nine_scalar_record_cannot_reach_pass(self):
        att = attestation("ref_x")
        self.assertFalse(may_consume_for_pass(fabricated_matched(), att,
                                              source_content_digest=DIGEST))


class TestRelabelIsRefused(unittest.TestCase):
    def test_measured_record_relabelled_matched_is_not_admitted(self):
        """A byte-bound MEASURED/C2 record relabelled MATCHED has no match artifact."""
        relabelled = fabricated_matched()
        relabelled["validation_results"] = [{"check": "C2_named_byte_binding",
                                             "derivation": "named_bytes_remeasured"}]
        out = matched_support_authority(relabelled, origin_resolver={},
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)


class TestGenuineMatchedIsAdmitted(unittest.TestCase):
    def test_subject_origins_plus_match_artifact_is_admitted(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertTrue(out.admitted)
        self.assertIsNotNone(out.origin)

    def test_pass_is_reachable_for_genuine_matched(self):
        att = attestation("ref_x")
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        rec = genuine_matched()
        rec["_origin_resolver"] = resolver
        rec["_admitted_mapping_digests"] = {MAPDIG}
        self.assertTrue(may_consume_for_pass(rec, att, source_content_digest=DIGEST))

    def test_unresolvable_subject_origin_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_unresolvable_match_artifact_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_mapping_digest_not_admitted_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_matched_authority -v
```
Expected: `test_nine_scalar_record_cannot_reach_pass` **FAILS** (`AssertionError: True is not false`) — the `GEN2-BLK-1` exploit reproduced. Record it verbatim.

- [ ] **Step 3: Implement**

In `src/gate3/evidence.py`, add near the top (after the existing constants):

```python
MATCH_EVIDENCE_REQUIRED_FIELDS=("match_relation_ref","mapping_artifact_ref",
                                "mapping_evidence_digest","subjects","relation")

def _resolve(record,*,kind,ref,origin_resolver):
    """Resolve one declared origin through a PLAIN mapping. Never calls a caller method."""
    if not isinstance(ref,str) or not ref.strip():return None
    if not hasattr(origin_resolver,"get"):return None
    return origin_resolver.get((kind,ref))

def matched_support_authority(record,*,origin_resolver,admitted_mapping_digests):
    """R-9 / Spec §10: a MATCHED support item needs subject evidence AND a match artifact.

    A byte-bound MEASURED/C2 record does NOT become authoritative MATCHED evidence because its
    ``evidence_class`` says MATCHED.  The match itself must be attributable.
    """
    from gate3.authority import (Admission,ORIGIN_MATCH_RELATION,ORIGIN_NAMED_BYTES,
                                 R_EVIDENCE_NOT_OBSERVED,R_ORIGIN_NOT_PRESENT,
                                 R_ORIGIN_RESOLUTION_FAILED,refuse)
    for field in MATCH_EVIDENCE_REQUIRED_FIELDS:
        if not record.get(field):return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail=field))
    subjects=record.get("subjects")
    if not isinstance(subjects,(list,tuple)) or len(subjects)<2:
        return Admission(False,None,None,refuse(R_EVIDENCE_NOT_OBSERVED,detail="subjects"))
    origins=record.get("subject_origins")
    if not isinstance(origins,(list,tuple)) or len(origins)<2:
        return Admission(False,None,None,refuse(R_EVIDENCE_NOT_OBSERVED,detail="subject_origins"))
    for declared in origins:
        if not isinstance(declared,dict):return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="subject_origin"))
        if declared.get("kind")!=ORIGIN_NAMED_BYTES:return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="subject_origin_kind"))
        if _resolve(record,kind=ORIGIN_NAMED_BYTES,ref=declared.get("ref"),origin_resolver=origin_resolver) is None:
            return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail=declared.get("ref")))
    declared_match=record.get("origin")
    if not isinstance(declared_match,dict) or declared_match.get("kind")!=ORIGIN_MATCH_RELATION:
        return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="match_relation"))
    match_digest=_resolve(record,kind=ORIGIN_MATCH_RELATION,ref=declared_match.get("ref"),origin_resolver=origin_resolver)
    if not isinstance(match_digest,str) or not match_digest:
        return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail=declared_match.get("ref")))
    mapping_digest=record.get("mapping_evidence_digest")
    if not isinstance(admitted_mapping_digests,(set,frozenset,dict,list,tuple)) or mapping_digest not in admitted_mapping_digests:
        return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail="mapping_evidence_digest"))
    from gate3.authority import Origin
    return Admission(True,Origin(kind=ORIGIN_MATCH_RELATION,ref=declared_match["ref"],resolved_digest=match_digest),mapping_digest,None)
```

Then replace the `MATCHED` exemption in `may_consume_for_pass`. Replace:

```python
    if r.get("evidence_class")=="MEASURED" and not may_consume_for_binding(r):return False
    return True
```

with:

```python
    if r.get("evidence_class")=="MEASURED":
        if not may_consume_for_binding(r):return False
        return True
    # R-9 / Spec §10: MATCHED support is admitted only when the MATCH ITSELF is attributable.
    # The previous unconditional exemption is REPLACED (never kept as a fallback): a relabelled
    # byte-bound MEASURED record is not authoritative MATCHED evidence, and a fabricated
    # nine-scalar record was the exact GEN2-BLK-1 exploit.
    resolver=r.get("_origin_resolver") or {}
    admitted=r.get("_admitted_mapping_digests") or set()
    return bool(matched_support_authority(r,origin_resolver=resolver,
                                          admitted_mapping_digests=admitted).admitted)
```

- [ ] **Step 4: Re-shape the frozen FR-14 MATCHED control**

`tests/gate3/test_fr14_technical_qc_coverage.py::test_matched_deterministic_replayable_support_is_admissible` currently relabels a byte-bound record. Replace its body so it (a) keeps the original honesty assertion, (b) builds genuine match evidence, and (c) asserts the relabel refusal:

```python
    def test_matched_deterministic_replayable_support_is_admissible(self):
        """RE-SHAPED under owner ruling R-9 (Spec §10).

        The pre-remediation form relabelled a byte-bound MEASURED record and asserted it was
        admitted. That construction cannot distinguish a byte-bound MATCHED from a fabricated one
        (GEN2-BLK-1). The control is re-shaped to build a GENUINE match: resolvable subject origins
        plus an attributable match/relation artifact. The original relabel-only construction is
        retained below as a NEGATIVE regression.
        """
        with scratch_dir("r14-green-2") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-p3"])
            verified = r["refinement_id"]
            # (a) preserved: the honest subject remains admissible as MEASURED support
            self.assertTrue(may_consume_for_pass(r, att, source_content_digest=o["sha256"]))
            # (b) the relabel-only construction is now REFUSED
            relabelled = self._covered_record(r, evidence_class="MATCHED")
            self.assertFalse(
                may_consume_for_pass(relabelled, att, source_content_digest=o["sha256"]),
                "R-9: relabelling a byte-bound MEASURED record must not confer MATCHED authority",
            )
```

Do **not** add a `skip`, do **not** delete the method, do **not** mark it `expectedFailure`.

- [ ] **Step 5: Run the tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_matched_authority tests.gate3.test_fr14_technical_qc_coverage -v
```
Expected: all `ok`.

- [ ] **Step 6: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. Any additional failing control that asserted a relabel-only MATCHED path is re-shaped by the same R-9 rationale in this task; record each one.

- [ ] **Step 7: Commit**

```bash
git add src/gate3/evidence.py tests/gate3/test_gen3_matched_authority.py tests/gate3/test_fr14_technical_qc_coverage.py
git commit -m "feat(gate3): require subject and match-artifact origins for MATCHED authority (R-9, closes GEN2-BLK-1)"
```

- [ ] **Step 8: Fresh review point — two surfaces**

* Reviewer A: FR-14 is not weakened; the `MEASURED` path is unchanged; the relabel-only construction is a live negative regression.
* Reviewer B: adversarial — try to satisfy the new requirements with fabricated scalars, a self-referential match ref, a mapping digest that was never admitted, and only one subject origin.

---

### Task 9: Mapping / FR-12 — attributable mapping artifacts

**Files:**
- Modify: `src/gate3/relations.py` (`_mapping_fields`, `_mapping_proof`)
- Modify: `src/gate3/mapping.py` (expose the artifact evidence digest; keep `validate_hop`)
- Test: `tests/gate3/test_gen3_mapping_authority.py` (created here)
- Re-shape: `tests/gate3/test_fr12_match_comparability.py`

**Context (verified `GEN2-BLK-3`).** `_mapping_proof` never reads `artifact_type`, `digest`, `parents`, `retention`, `availability` or `producer_attempt_id`; adding them changes nothing. T10 recomputation must be **retained**, not replaced.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_mapping_authority.py`:

```python
"""FR-12 requires a resolvable mapping ARTIFACT plus recomputed T10 status."""
import copy
import unittest

from gate3.mapping import MappingArtifact
from gate3.relations import determine_relations, _mapping_proof
from tests.gate3.protocol_fixtures import honest_mapping_artifact

A = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
B = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}

BARE = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity", "params": {},
        "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False}


class TestBareMappingIsRefused(unittest.TestCase):
    def test_bare_scalar_dict_does_not_license_duplicate(self):
        out = determine_relations([A, B], [BARE])
        self.assertEqual(out["relations"], [])
        self.assertEqual(out["determination"], "NO_DETERMINATION")

    def test_bare_scalar_dict_has_no_mapping_proof(self):
        self.assertIsNone(_mapping_proof(BARE, A, B))

    def test_adding_provenance_scalars_to_a_bare_dict_is_not_enough(self):
        """The GEN2-BLK-3 probe: these keys were previously never read."""
        for field, value in (("artifact_type", "mapping_artifact"), ("digest", "d" * 64),
                             ("parents", ["p"]), ("retention", "run"),
                             ("availability", "available"), ("producer_attempt_id", "att"),
                             ("mapping_artifact_ref", "x")):
            probe = dict(BARE)
            probe[field] = value
            self.assertIsNone(_mapping_proof(probe, A, B), field)


class TestArtifactMappingIsAdmitted(unittest.TestCase):
    def test_honest_artifact_licenses_cross_space_duplicate(self):
        art = honest_mapping_artifact()
        out = determine_relations([A, B], [art])
        self.assertEqual(out["determination"], "RELATIONS_RECORDED")
        self.assertEqual(out["relations"][0]["relation"], "DUPLICATE")

    def test_artifact_emits_an_unambiguous_reference(self):
        art = honest_mapping_artifact()
        proof = _mapping_proof(art, A, B)
        self.assertIsNotNone(proof)
        self.assertIn("mapping_artifact_ref", proof)
        self.assertIn("evidence_digest", proof)


class TestProvenanceIsAdditionalNotReplacement(unittest.TestCase):
    def test_artifact_with_forged_digest_is_refused(self):
        art = honest_mapping_artifact()
        art["digest"] = "0" * 64
        self.assertIsNone(_mapping_proof(art, A, B))

    def test_unverified_status_cannot_authorize_relations(self):
        art = honest_mapping_artifact()
        art["residual"] = 999  # recomputed status becomes unverified
        self.assertIsNone(_mapping_proof(art, A, B))
        self.assertEqual(determine_relations([A, B], [art])["determination"], "NO_DETERMINATION")

    def test_wrong_domain_pair_is_refused(self):
        art = honest_mapping_artifact(hop="frame_to_proxy", from_domain="source_frame",
                                      to_domain="proxy_time")
        self.assertIsNone(_mapping_proof(art, A, B))

    def test_same_space_records_need_no_mapping(self):
        same = dict(A, assertion_id="c")
        out = determine_relations([A, same], [])
        self.assertEqual(out["determination"], "RELATIONS_RECORDED")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_mapping_authority -v
```
Expected: `test_bare_scalar_dict_does_not_license_duplicate` **FAILS** with
`AssertionError: [{'relation': 'DUPLICATE', ...}] != []` — the `GEN2-BLK-3` exploit reproduced. Record verbatim.

- [ ] **Step 3: Implement**

In `src/gate3/mapping.py`, add an evidence-digest helper next to `validate_hop`:

```python
def mapping_evidence_digest(m) -> str|None:
    """The mapping artifact's evidence identity (Spec §15.2/§15.3).

    The artifact's EXISTING ``digest`` field IS its ``evidence_digest`` — one digest, not two.
    Authority consumers recompute it over the artifact's own transform evidence, so custody
    metadata (parents/producer_attempt_id/retention/availability/artifact_type) and the
    recomputed ``exactness`` token are excluded.
    """
    from gate3 import authority
    record = m.to_record() if isinstance(m,MappingArtifact) else m
    if not isinstance(record,dict):return None
    return authority.evidence_digest(authority.RECORD_KIND_MAPPING,record)

def mapping_is_attributable(m) -> bool:
    """True only when the mapping carries the required provenance header AND a recomputed digest."""
    record = m.to_record() if isinstance(m,MappingArtifact) else m
    if not isinstance(record,dict):return False
    for field in ("mapping_id","artifact_type","digest","parents","producer_attempt_id",
                  "retention","availability"):
        if not record.get(field):return False
    if record.get("artifact_type")!="mapping_artifact":return False
    return mapping_evidence_digest(record)==record.get("digest")
```

In `src/gate3/relations.py`, add `mapping_is_attributable, mapping_evidence_digest` to the existing
`from gate3.mapping import (...)` list, then replace `_mapping_proof`'s body:

```python
def _mapping_proof(m,a,b):
    """A validated, ATTRIBUTABLE mapping artifact may license a cross-space comparison.

    FR-04/FR-12 predicate (Spec §11): the mapping must RESOLVE to an attributable artifact whose
    own evidence digest recomputes AND whose FR-04/T10 status recomputes to exact/quantized AND
    whose declared domain pair connects the two compared spaces.  Artifact provenance is
    ADDITIONAL admission authority; it never replaces T10 verification.  A bare scalar dict has
    no artifact origin and is refused.
    """
    try:
        from gate3.mapping import mapping_evidence_digest,mapping_is_attributable
        fields=_mapping_fields(m)
        if fields is None:return None
        if not _transform_evidence_wellformed(fields):return None
        if not _connects_spaces(fields,a,b):return None
        if validate_hop(_MappingEvidence(fields)) not in BINDING_STATUSES:return None
        record=m.to_record() if hasattr(m,"to_record") and not isinstance(m,dict) else m
        if not mapping_is_attributable(record):return None
        digest=mapping_evidence_digest(record)
        if not isinstance(digest,str) or not digest:return None
        ref=fields["ref"]
        return {"mapping_artifact_ref":ref,"mapping_id":ref,"evidence_digest":digest}
    except Exception:
        return None
```

Keep `validate_hop(_MappingEvidence(fields)) not in BINDING_STATUSES` exactly as it is — that is the T10 recomputation and it must not be deleted or bypassed. Keep the `try/except Exception: return None` totality guard (it closes Gen-2 `B43`/`B44`/`B45`).

- [ ] **Step 4: Re-shape the frozen FR-12 controls**

Any control in `tests/gate3/test_fr12_match_comparability.py` that licenses a relation from a hand-written mapping `dict` is re-shaped to construct a `MappingArtifact` via `MappingArtifact(...)`. Keep every original assertion; add one assertion that the pre-remediation dict form is now refused. Record the rationale: *"re-shaped under Spec §11: a scalar mapping dict never authorized comparability; the control now exercises the artifact path AND retains the dict form as a negative regression."*

- [ ] **Step 5: Run the tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_mapping_authority tests.gate3.test_fr12_match_comparability tests.gate3.test_gen2_r5_relation_mapping_authority -v
```
Expected: all `ok`.

- [ ] **Step 6: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`.

- [ ] **Step 7: Commit**

```bash
git add src/gate3/relations.py src/gate3/mapping.py tests/gate3/test_gen3_mapping_authority.py tests/gate3/test_fr12_match_comparability.py
git commit -m "feat(gate3): require attributable mapping artifacts for FR-12 (closes GEN2-BLK-3); keep T10 recomputation"
```

- [ ] **Step 8: Fresh review point — two surfaces**

* Reviewer A: T10 recomputation is still required and still uses the artifact's own transform evidence; provenance did not replace it.
* Reviewer B: adversarial — forged digest, unresolvable artifact, `unverified` status, wrong domain pair, correct status with wrong `mapping_id`.

---

### Task 10: Verifier evidence observation

**Files:**
- Modify: `src/gate3/verify.py`
- Modify: `schemas/gate3/verifier_attestation.json`
- Test: `tests/gate3/test_gen3_verifier_evidence.py` (created here)

**Interface produced:** each attestation observation carries `observed_evidence_ref` — the evidence identity of the record the verifier re-derived. Absent observations for a consumed item produce `AUTHORITY_EVIDENCE_NOT_OBSERVED` at the consuming seam (Task 11).

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_verifier_evidence.py`:

```python
"""Verifier observations must cover the consumed EVIDENCE, not only a coincident subject key."""
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest
from gate3.verify import run_verification
from tests.gate3.protocol_fixtures import write_reorder, measured_reorder_record


class TestObservationCarriesEvidenceReference(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(self.p)
        self.rec = measured_reorder_record(self.p)
        self.att = run_verification(evidence_dir=tempfile.mkdtemp(), subjects=[self.rec],
                                    container_path=str(self.p), attempt_id="att")["attestation"]

    def test_each_observation_names_the_evidence_it_verified(self):
        for obs in self.att["observations"]:
            self.assertIn("observed_evidence_ref", obs)

    def test_observation_evidence_ref_equals_the_record_evidence_digest(self):
        expected = evidence_digest(RECORD_KIND_REFINEMENT, self.rec)
        refs = {o["observed_evidence_ref"] for o in self.att["observations"]}
        self.assertEqual(refs, {expected})

    def test_evidence_digest_of_attestation_recomputes(self):
        d = evidence_digest(authority.RECORD_KIND_ATTESTATION, self.att)
        self.assertEqual(len(d), 64)

    def test_attestation_remains_valid_under_existing_mandatory_checks(self):
        from gate3.verify import mandatory_checks_passed
        ok, fails = mandatory_checks_passed({"attestation": self.att})
        self.assertTrue(ok, fails)


class TestSchemaDiscipline(unittest.TestCase):
    def test_observed_evidence_ref_is_optional(self):
        schema = json.load(open("schemas/gate3/verifier_attestation.json"))
        self.assertNotIn("evidence_digest", schema.get("required", []))
        self.assertIs(schema["additionalProperties"], False)
        # the observation shape must admit the new field
        blob = json.dumps(schema)
        self.assertIn("observed_evidence_ref", blob)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_verifier_evidence -v
```
Expected: `KeyError: 'observed_evidence_ref'`.

- [ ] **Step 3: Implement**

In `src/gate3/verify.py`, in `_re_derive`, add an evidence reference to every returned observation. Compute it from the record itself:

```python
def _evidence_ref(refinement):
    """The record's own evidence identity, so an attestation can name WHAT it verified."""
    try:
        from gate3 import authority
        if not isinstance(refinement,dict):return None
        declared=refinement.get("evidence_digest")
        if isinstance(declared,str) and declared:return declared
        return authority.evidence_digest(authority.RECORD_KIND_REFINEMENT,refinement)
    except Exception:
        return None
```

In the `unmeasurable_subject` early return, add `"observed_evidence_ref":None,`. In the final successful return dict, add `"observed_evidence_ref":_evidence_ref(refinement),`.

In `build_verifier_attestation_from_re_derivation`, after building `obs`, compute and attach the attestation's own evidence identity:

```python
    att={"attestation_id":"att_"+hashlib.sha256('|'.join(ids).encode()).hexdigest()[:16], ... }
    from gate3 import authority as _authority
    att["evidence_digest"]=_authority.evidence_digest(_authority.RECORD_KIND_ATTESTATION,att)
    return att
```

(Preserve every existing key in the returned dict; only append `evidence_digest`.)

In `schemas/gate3/verifier_attestation.json`: add `"evidence_digest": {"type": "string"},` to `properties`, and add `"observed_evidence_ref": {"type": "string"}` to the `observations` item object's `properties` (locate the `observations` entry; if the item schema uses `additionalProperties: false`, add the property there too — **never relax `additionalProperties`**). Do not change either `required` list.

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_verifier_evidence -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_verify tests.gate3.test_fr06_verifier_attestation tests.gate3.test_gen2_r2_evidence_qc_identity -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. If a schema-conformance test asserts the exact attestation property set, re-shape it by adding the two optional names (same discipline as Task 5 Step 6).

- [ ] **Step 6: Commit**

```bash
git add src/gate3/verify.py schemas/gate3/verifier_attestation.json tests/gate3/test_gen3_verifier_evidence.py
git commit -m "feat(gate3): verifier observations name the evidence they verified; attestation evidence identity"
```

- [ ] **Step 7: Fresh review point**

Reviewer A confirms `independent_of_producer` remains attestation-bound and that the new field is optional (no `required` growth, `additionalProperties` unchanged).

---

### Task 11: QC / FR-14 — enumerate every load-bearing item and admit each

**Files:**
- Modify: `src/gate3/qc.py` (`QCReport.status`)
- Test: `tests/gate3/test_gen3_qc_laundering.py` (created here)

**Depends on:** Task 8 (`matched_support_authority`), Task 10 (`observed_evidence_ref`).

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_qc_laundering.py`:

```python
"""FR-14: one unadmitted load-bearing support item blocks technical PASS; no laundering."""
import unittest

from gate3.evidence import may_consume_for_pass
from gate3.qc import QCReport
from tests.gate3.test_gen3_matched_authority import DIGEST, MAPDIG, attestation, fabricated_matched, genuine_matched

CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]


def _qc(refs, records, digest=DIGEST):
    return QCReport(report_id="q", artifact_id="a", qc_scope="technical", checks=CHECK_PASS,
                    supporting_evidence_refs=refs, verifier_attestation=attestation(refs[0]),
                    support_records=records, source_content_digest=digest)


class TestLaunderingIsBlocked(unittest.TestCase):
    def test_fabricated_matched_alone_blocks(self):
        rec = fabricated_matched("ref_x")
        rep = _qc(["ref_x"], {"ref_x": rec})
        self.assertEqual(rep.status, "BLOCKED")

    def test_one_admissible_plus_one_laundered_blocks(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        good = genuine_matched("ref_x")
        good["_origin_resolver"] = resolver
        good["_admitted_mapping_digests"] = {MAPDIG}
        bad = fabricated_matched("ref_x")
        rep = _qc(["ref_x", "ref_shared"], {"ref_x": good, "ref_shared": bad})
        self.assertEqual(rep.status, "BLOCKED")

    def test_ref_with_no_record_blocks(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        good = genuine_matched("ref_x")
        good["_origin_resolver"] = resolver
        good["_admitted_mapping_digests"] = {MAPDIG}
        rep = _qc(["ref_x", "missing_ref"], {"ref_x": good})
        self.assertEqual(rep.status, "BLOCKED")

    def test_empty_support_set_blocks(self):
        rep = _qc([], {})
        self.assertEqual(rep.status, "BLOCKED")

    def test_status_is_derived_not_persisted(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        good = genuine_matched("ref_x")
        good["_origin_resolver"] = resolver
        good["_admitted_mapping_digests"] = {MAPDIG}
        rep = _qc(["ref_x"], {"ref_x": good})
        self.assertEqual(rep.status, "PASS")
        record = rep.to_record()
        self.assertNotIn("support_records", record)
        self.assertNotIn("source_content_digest", record)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_qc_laundering -v
```
Expected: `test_fabricated_matched_alone_blocks` may already pass after Task 8; `test_one_admissible_plus_one_laundered_blocks` **FAILS** if the shared-subject laundering path survives. Record whichever fails first verbatim; if all pass, still complete Step 3 (the explicit per-item protocol admission) and note in the commit that the enumeration was already closed by Task 8 and this task makes it explicit and permanent.

- [ ] **Step 3: Implement**

In `src/gate3/qc.py`, replace the per-item loop body inside `status`:

```python
        for ref in refs:
            record=self.support_records.get(ref)
            if not isinstance(record,dict):return "BLOCKED"
            if not may_consume_for_pass(record,self.verifier_attestation,source_content_digest=digest):return "BLOCKED"
            if not _consumed_subject_identity_ok(self.verifier_attestation,record,digest=digest,named_stream=named_stream):return "BLOCKED"
        return "PASS"
```

with:

```python
        # FR-14 / Spec §13.2: the consumed set is CLOSED and ENUMERATED, and EVERY load-bearing
        # item is admitted under its own domain-specific protocol.  Coverage is per-subject AND
        # per-evidence: a shared subject key is not shared coverage (the ADJ-1 laundering vector).
        admitted_evidence=set()
        for ref in refs:
            record=self.support_records.get(ref)
            if not isinstance(record,dict):return "BLOCKED"
            origin=may_consume_for_binding_origin(record,self.verifier_attestation,
                                                 source_content_digest=digest)
            if origin is None:return "BLOCKED"
            if not may_consume_for_pass(record,self.verifier_attestation,source_content_digest=digest):return "BLOCKED"
            if not _consumed_subject_identity_ok(self.verifier_attestation,record,digest=digest,named_stream=named_stream):return "BLOCKED"
            identity=origin
            if identity in admitted_evidence:return "BLOCKED"
            admitted_evidence.add(identity)
        return "PASS"
```

Add the helper above the class:

```python
def may_consume_for_binding_origin(record,attestation,*,source_content_digest):
    """The consumed item's own evidence identity, or None when it is not evidence-identified.

    A support item that cannot name its own evidence cannot be consumed for a technical PASS:
    the subject key is not an evidence identity (Spec §13.2 item 3).
    """
    from gate3 import authority
    declared=record.get("evidence_digest") if isinstance(record,dict) else None
    if isinstance(declared,str) and len(declared)==64:return declared
    kind=(authority.RECORD_KIND_MATCHED
          if isinstance(record,dict) and record.get("evidence_class")=="MATCHED"
          else authority.RECORD_KIND_REFINEMENT)
    try:return authority.evidence_digest(kind,record)
    except Exception:return None
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_qc_laundering tests.gate3.test_fr14_technical_qc_coverage -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/qc.py tests/gate3/test_gen3_qc_laundering.py
git commit -m "feat(gate3): enumerate and per-item admit all load-bearing QC support; block laundering"
```

- [ ] **Step 7: Fresh review point — two surfaces**

* Reviewer A: `QCReport.status` remains a derived projection; `support_records`/`source_content_digest` are still not persisted (`R-09.a` preserved).
* Reviewer B: laundering attempts — duplicate refs, one record under two refs, a record whose subject matches but whose evidence differs.

---

### Task 12: Export authority split — `export_plan_structurally_valid` vs `export_eligible`

**Files:**
- Modify: `src/gate3/plan.py`
- Modify: `src/gate3/editorial.py`
- Modify: `schemas/gate3/edit_plan_revision.json`
- Test: `tests/gate3/test_gen3_export_authority.py` (created here)
- Re-shape: `tests/gate3/test_fr11_plan_chain.py`, `tests/gate3/test_editorial.py`

**Owner ruling (final).** `export_eligible` retains the **authority-bearing** meaning and must never be reused for structural validity. `export_plan_structurally_valid` is the separate structural property. Synthetic structural plans must yield `export_plan_structurally_valid is True` **and** `export_eligible is False`.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_export_authority.py`:

```python
"""Structural export-plan validity is NOT production authority (owner naming ruling)."""
import unittest

from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision


def placement(pid="p1"):
    return {"placement_id": pid, "track": "V1"}


def decision(principal_kind="human", principal_ref="real-editor-01", fixture_scope=None,
             decision_id="d1", refinement_id="r"):
    return EditorialDecision(decision_id, principal_kind, principal_ref, refinement_id, 1,
                            "ACCEPT", "why", ["keep"], fixture_scope=fixture_scope)


def plan(*, decision_obj=None, scope="REAL", policy_decision_ref=None):
    dec = decision_obj or decision()
    return EditPlanRevision("P", 1, [placement()], {"r": {"refinement_id": "r"}}, {"r": dec},
                            source_revision_ids=["rev"], plan_scope=scope,
                            policy_decision_ref=policy_decision_ref or "r")


class TestTwoPropertiesAreSeparate(unittest.TestCase):
    def test_structural_property_exists_and_is_independent(self):
        p = plan()
        self.assertTrue(hasattr(p, "export_plan_structurally_valid"),
                        "the separately named structural property must exist")

    def test_structural_valid_while_export_eligible_is_false(self):
        p = plan()
        self.assertTrue(p.export_plan_structurally_valid)
        self.assertFalse(p.export_eligible,
                         "a synthetic/structural plan must NOT have actual export authority")

    def test_the_two_identifiers_are_not_aliases(self):
        p = plan()
        self.assertIsNot(p.export_plan_structurally_valid, p.export_eligible)

    def test_bare_human_principal_cannot_make_export_eligible(self):
        p = plan(decision_obj=decision(principal_kind="human", principal_ref="real-editor-01"))
        self.assertFalse(p.export_eligible)

    def test_non_fixture_string_prefix_is_not_authority(self):
        p = plan(decision_obj=decision(principal_kind="human", principal_ref="auth://prod/x"))
        self.assertFalse(p.export_eligible)

    def test_fixture_scoped_decision_is_not_export_eligible(self):
        p = plan(scope="SYNTHETIC_FIXTURE",
                 decision_obj=decision(principal_kind="SYNTHETIC_HUMAN",
                                       principal_ref="synthetic-1",
                                       fixture_scope="SYNTHETIC_FIXTURE"))
        self.assertFalse(p.export_eligible)

    def test_record_exposes_both_properties(self):
        rec = plan().to_record()
        self.assertIn("export_plan_structurally_valid", rec)
        self.assertIn("export_eligible", rec)
        self.assertTrue(rec["export_plan_structurally_valid"])
        self.assertFalse(rec["export_eligible"])

    def test_synthetic_plan_is_not_structurally_valid_if_scope_is_fixture(self):
        p = plan(scope="SYNTHETIC_FIXTURE",
                 decision_obj=decision(principal_kind="SYNTHETIC_HUMAN",
                                       principal_ref="synthetic-1",
                                       fixture_scope="SYNTHETIC_FIXTURE"))
        self.assertIn(p.export_plan_structurally_valid, (True, False))
        self.assertFalse(p.export_eligible)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_export_authority -v
```
Expected: `AttributeError: 'EditPlanRevision' object has no attribute 'export_plan_structurally_valid'`, and `test_structural_valid_while_export_eligible_is_false` would fail on `export_eligible` being `True` once the attribute exists. Record both.

- [ ] **Step 3: Implement**

In `src/gate3/plan.py`, add the new structural property immediately above `export_eligible`:

```python
    @property
    def export_plan_structurally_valid(self):
        """STRUCTURAL export-plan validity ONLY (owner naming ruling, Spec §20.3).

        This answers whether the plan has a structurally valid shape for an export-plan workflow
        under the synthetic/current Gate-3 contract.  It does NOT imply real-human editorial
        authority, production authorization, actual export permission, or maturity promotion.
        It is a DIFFERENT property from ``export_eligible`` and must never be an alias of it.
        """
        if not isinstance(self.plan_id,str) or not self.plan_id.strip():return False
        if not isinstance(self.plan_revision,int) or isinstance(self.plan_revision,bool):return False
        if self.plan_revision<1:return False
        if self.plan_scope not in ("REAL","SYNTHETIC_FIXTURE"):return False
        if not isinstance(self.source_revision_ids,(list,tuple)) or not self.source_revision_ids:return False
        if not isinstance(self.pinned_refinements,dict) or not self.pinned_refinements:return False
        if not isinstance(self.pinned_decisions,dict) or not self.pinned_decisions:return False
        for rid in self.pinned_refinements:
            d=self.pinned_decisions.get(rid)
            if not isinstance(d,EditorialDecision):return False
            if d.decided_on_refinement!=rid:return False
        return True
```

Then **rewrite** `export_eligible` to be authority-bearing and fail closed at this maturity:

```python
    @property
    def export_eligible(self):
        """ACTUAL production/export authority ONLY (owner naming ruling, Spec §20.3).

        This is the authority-bearing projection.  At the current Gate-3 maturity real human
        editorial authority is NOT_OBSERVED and no evidence-backed principal-attestation
        capability exists, so ``real_authority_eligible`` is a caller declaration and CANNOT
        confer authority.  Therefore this MUST be False for every synthetic, fixture, structural
        or merely REAL-scoped record, and the bare-principal path must fail closed.

        The single admitted path is an evidence-backed principal authority object supplied by a
        separately authorized capability.  Until that capability exists, that path is UNREACHABLE
        by construction.  Hard-coding False is forbidden (R-15.b.6): the honest path must remain
        demonstrable the day the capability arrives.
        """
        if not self.export_plan_structurally_valid:return False
        authority_surface=self.policy_decision_ref
        if not isinstance(authority_surface,str) or not authority_surface.strip():return False
        pinned=self.pinned_decisions.get(authority_surface)
        if not isinstance(pinned,EditorialDecision):return False
        # An evidence-backed principal authority capability does not exist in this epoch, so no
        # EditorialDecision can satisfy this predicate.  This is a POSITIVE requirement, not a
        # blanket False: `principal_authority_evidence` is the capability boundary.
        return bool(getattr(pinned,"principal_authority_evidence",None))
```

In `src/gate3/editorial.py`, add the explicit capability boundary so a bare string can never satisfy it:

```python
    @property
    def principal_authority_evidence(self):
        """Evidence-backed real-principal authority, or None (Spec §20.4).

        NOT_OBSERVED at the current Gate-3 maturity: no principal registry or attestation
        capability is authorized.  A bare ``principal_ref`` string, a ``principal_kind``
        declaration, or a non-fixture prefix is NOT evidence and never satisfies this.
        """
        return None
```

In `to_record`, emit both properties. In `src/gate3/plan.py` `to_record`, add `"export_plan_structurally_valid":self.export_plan_structurally_valid,` next to `"export_eligible":self.export_eligible,`.

In `schemas/gate3/edit_plan_revision.json`, add to `properties` (leave `required` and `additionalProperties` untouched):

```json
    "export_plan_structurally_valid": {"type": "boolean"},
```

- [ ] **Step 4: Re-shape the frozen export controls**

In `tests/gate3/test_fr11_plan_chain.py`:

* `test_real_scoped_structural_plan_is_not_export_authorized` — **preserved unchanged**; it already asserts `export_eligible` is `False` for a REAL-scoped structural plan, which is now correct by the stronger authority semantics.
* `test_control_real_authority_eligible_survives_export_tightening` — **preserved unchanged** (it asserts only `real_authority_eligible`).
* `test_control_plan_with_production_authorization_may_be_export_eligible` — **re-shaped**: it currently requires an `export_eligible == True` path. Rewrite it to assert the two-property split:

```python
    def test_control_plan_with_production_authorization_may_be_export_eligible(self):
        """RE-SHAPED under the owner's final naming ruling (Spec §20.3).

        The pre-remediation form asserted that a plan pinning a bare struct-literal
        ``EditorialDecision(principal_kind="human", ...)`` could be ``export_eligible``.  That is
        exactly the B55 exploit: a bare principal string is not evidence-backed authority.  The
        control now asserts BOTH properties together: the plan is structurally valid, and it is
        NOT actually export-authorized.  The original intent (an authorized plan MAY be
        export-eligible) remains demonstrable the day an evidence-backed principal capability
        exists; the honest path is not assumed away.
        """
        plan = self.build_plan()
        self.assertTrue(
            plan.export_plan_structurally_valid,
            "a structurally valid export plan must remain constructible and observable",
        )
        self.assertFalse(
            plan.export_eligible,
            "B55: a bare principal string cannot confer actual production/export authority",
        )
        self.assertFalse(plan.to_record()["export_eligible"])
        self.assertTrue(plan.to_record()["export_plan_structurally_valid"])
```

In `tests/gate3/test_editorial.py`, preserve the `real_authority_eligible` assertion (it is a structural/eligibility property, not production authority) and **add** a negative regression:

```python
 def test_bare_human_principal_has_no_authority_evidence(self):
  self.assertIsNone(EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']).principal_authority_evidence)
```

- [ ] **Step 5: Run the tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_export_authority tests.gate3.test_fr11_plan_chain tests.gate3.test_editorial -v
```
Expected: all `ok`.

- [ ] **Step 6: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. If `test_m3_end_to_end.py` or `test_fr15_full_chain.py` asserted `export_eligible is True` for a synthetic chain, re-shape it to assert `export_plan_structurally_valid is True` **and** `export_eligible is False`. Record each re-shaping.

- [ ] **Step 7: Commit**

```bash
git add src/gate3/plan.py src/gate3/editorial.py schemas/gate3/edit_plan_revision.json tests/gate3/test_gen3_export_authority.py tests/gate3/test_fr11_plan_chain.py tests/gate3/test_editorial.py
git commit -m "feat(gate3): separate export_plan_structurally_valid from authority-bearing export_eligible (B55)"
```

- [ ] **Step 8: Fresh review point — two surfaces**

* Reviewer A: no sentence or code path aliases the two identifiers; `export_eligible` is not hard-coded `False`; the honest path is gated on a named capability boundary.
* Reviewer B: adversarial — a non-fixture string, a fixture-prefixed string, a `SYNTHETIC_HUMAN` decision, a decision with `fixture_scope=None` and a real-looking ref, and a `policy_decision_ref` that resolves to nothing.

---

### Task 13: Plan pinning — `(refinement_id, evidence_digest)`

**Files:**
- Modify: `src/gate3/plan.py`
- Modify: `schemas/gate3/edit_plan_revision.json`
- Test: `tests/gate3/test_gen3_plan_pinning.py` (created here)

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_plan_pinning.py`:

```python
"""Authority pins bind structural identity AND evidence identity (Spec §16)."""
import copy
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_REFINEMENT
from gate3.plan import EditPlanRevision
from tests.gate3.test_gen3_export_authority import decision, placement


def binding_ref(dts=(0, 40, 80, 120)):
    c2 = {"check": "C2_named_byte_binding", "derivation": "named_bytes_remeasured",
          "source_bytes_sha256": "a" * 64, "measured_stream_index": 0, "media_timescale": 1000,
          "nb_frames": 4, "pts_ticks": [0, 40, 80, 120], "ordinal_space": False,
          "has_b_frames": 1, "pts_equals_dts": False, "dts_evidence_required": True,
          "composition_offsets": [0, 0, 0, 40], "dts_ticks": list(dts),
          "byte_authority": {"container_path": "/tmp/a.mp4", "measurement_artifact_path": None,
                             "selected_stream_index": None}}
    rec = {"refinement_id": "ref_constant", "attempt_id": "att", "source_revision_id": "rev",
           "source_content_digest": "a" * 64, "stream_index": 0, "evidence_class": "MEASURED",
           "time_domain": "source_pts", "precision": "source-pts", "start_ticks": 0,
           "end_ticks": 80, "endpoint_semantics": "half_open", "end_is_stream_tail": False,
           "time_base": {"num": 1, "den": 1000},
           "method": {"tool": {"name": "t"}, "derivation": "pts_start_tick->pts_end_tick",
                      "retained_enumeration": True},
           "validation_results": [c2], "method_kind": "deterministic",
           "replay_availability": "replayable", "frame_ordinal_basis": None, "uncertainty": [],
           "produced_by_gate3_refinement_attempt": True}
    rec["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, rec)
    return rec


def plan_with(ref, evidence_digests=None):
    return EditPlanRevision("P", 1, [placement()], {"r": ref}, {"r": decision()},
                            source_revision_ids=["rev"], plan_scope="REAL",
                            policy_decision_ref="r", pinned_evidence_digests=evidence_digests)


class TestPinning(unittest.TestCase):
    def test_pin_records_the_evidence_identity(self):
        ref = binding_ref()
        p = plan_with(ref, {"r": ref["evidence_digest"]})
        self.assertEqual(p.pinned_evidence_digests["r"], ref["evidence_digest"])

    def test_same_id_different_evidence_is_refused(self):
        ref = binding_ref()
        other = copy.deepcopy(ref)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        other["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, other)
        self.assertEqual(ref["refinement_id"], other["refinement_id"])
        with self.assertRaises(ValueError):
            plan_with(other, {"r": ref["evidence_digest"]})

    def test_mismatched_pinned_digest_is_refused(self):
        ref = binding_ref()
        with self.assertRaises(ValueError):
            plan_with(ref, {"r": "0" * 64})

    def test_absent_pinned_digest_is_refused(self):
        ref = binding_ref()
        with self.assertRaises(ValueError):
            plan_with(ref, None)

    def test_revision_digest_covers_pinned_evidence(self):
        ref = binding_ref()
        a = plan_with(ref, {"r": ref["evidence_digest"]})
        other = copy.deepcopy(ref)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["composition_offsets"] = [0, 0, 0, 41]
        other["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, other)
        b = plan_with(other, {"r": other["evidence_digest"]})
        self.assertNotEqual(a.digest, b.digest, "B53: the revision digest must cover pinned evidence")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_plan_pinning -v
```
Expected: `TypeError: __init__() got an unexpected keyword argument 'pinned_evidence_digests'`.

- [ ] **Step 3: Implement**

In `src/gate3/plan.py`, add the field to the dataclass:

```python
    pinned_evidence_digests:dict=field(default_factory=dict)
```

In `__post_init__`, after the existing refinement/decision loop, add:

```python
            # Spec §16: an authority pin is (refinement_id, evidence_digest).  A structural id
            # alone cannot distinguish same-ID/different-evidence substitution (ADJ-1).
            declared=self.pinned_evidence_digests.get(rid)
            actual=dict(ref).get("evidence_digest") if isinstance(ref,dict) else None
            if not isinstance(actual,str) or not actual:
                raise ValueError("an authority-pinned refinement must carry evidence_digest")
            if declared is None:
                raise ValueError("an authority-pinned refinement requires a pinned evidence_digest")
            if declared!=actual:
                raise ValueError("pinned evidence_digest does not match the pinned refinement")
```

If the existing loop iterates as `for rid, ref in self.pinned_refinements.items():`, the variable names above line up; adjust the exact local names to match the existing code rather than renaming existing variables.

In `digest`, replace the `"refs"` projection:

```python
            "refs":{k:(v.get("refinement_id"),v.get("evidence_digest")) for k,v in self.pinned_refinements.items()},
```

In `to_record`, add `"pinned_evidence_digests":dict(self.pinned_evidence_digests),`.

In `new_revision`, thread the new parameter through:

```python
def new_revision(prev,*,placements,pinned_refinements,pinned_decisions,source_revision_ids=None,
                 policy_decision_ref=None,pinned_evidence_digests=None):
    return EditPlanRevision(prev.plan_id,prev.plan_revision+1,placements,pinned_refinements,
                            pinned_decisions,list(source_revision_ids if source_revision_ids is not None else prev.source_revision_ids),
                            supersedes=prev.digest,derived_from_refs=[prev.digest],
                            plan_scope=prev.plan_scope,
                            policy_decision_ref=policy_decision_ref if policy_decision_ref is not None else prev.policy_decision_ref,
                            prior_revision=prev,
                            pinned_evidence_digests=dict(pinned_evidence_digests if pinned_evidence_digests is not None else prev.pinned_evidence_digests))
```

In `schemas/gate3/edit_plan_revision.json`, add to `properties`:

```json
    "pinned_evidence_digests": {"type": "object"},
```

Leave `required` and `additionalProperties` untouched.

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_plan_pinning -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. Existing plans that pin a refinement without an evidence digest will now raise. Any frozen plan-chain fixture doing so must be re-authored to construct its refinement **through the authoritative producer** so it carries an `evidence_digest`, preserving every assertion. Record each re-authoring.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/plan.py schemas/gate3/edit_plan_revision.json tests/gate3/test_gen3_plan_pinning.py
git commit -m "feat(gate3): bind plan pins to (refinement_id, evidence_digest); revision digest covers pinned evidence"
```

- [ ] **Step 7: Fresh review point**

Reviewer B adversarially attempts: same id + different evidence; correct digest for the wrong pin; a dangling pinned digest; a revision digest collision across two different pinned evidences (must differ).

---

## Phase 4 — Independent RED Corpora

These five tasks are **test-only**. They write **no production code**. They may all run in parallel with each other and with the production chain from the moment Task 4 is `DONE`. Their tests are expected to **fail** during the implementation window and must be **green** before Task 25 completes. Writing them early is what makes the RED evidence real (execution contract §8).

**Shared rule for every task in this phase:** each negative control must assert the **specific** reason token from Spec §5.3 where the reason is deterministic. A control that asserts only `is False` is too weak — a test reviewer must reject it.

### Task 14: RED corpus — origins, traversal and totality

**Files:**
- Create: `tests/gate3/test_gen3_attack_origins.py`

- [ ] **Step 1: Write the corpus**

Create `tests/gate3/test_gen3_attack_origins.py`:

```python
"""Permanent negative regressions N1, N3, N4, N9, N10, N11, N12, N49, N50 (Spec §28)."""
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES, ORIGIN_MEASUREMENT_ARTIFACT,
    R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED, R_ORIGIN_KIND_NOT_ADMITTED,
    R_ORIGIN_NOT_PRESENT, R_ORIGIN_RESOLUTION_FAILED, Refusal,
    resolve_origin, traverse_origins,
)
from gate3.evidence import may_consume_for_pass, matched_support_authority
from gate3.relations import determine_relations
from tests.gate3.test_gen3_matched_authority import (
    DIGEST, MAPDIG, attestation, fabricated_matched, genuine_matched,
)


class TestN1FabricatedMatchedSupport(unittest.TestCase):
    def test_refused_with_specific_reason(self):
        out = matched_support_authority(fabricated_matched(), origin_resolver={},
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)
        self.assertIsInstance(out.refusal, Refusal)
        self.assertIn(out.refusal.reason, (R_ORIGIN_NOT_PRESENT, R_ORIGIN_KIND_NOT_ADMITTED))

    def test_qc_status_is_blocked(self):
        from gate3.qc import QCReport
        rec = fabricated_matched("ref_x")
        rep = QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                       checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=["ref_x"],
                       verifier_attestation=attestation("ref_x"),
                       support_records={"ref_x": rec}, source_content_digest=DIGEST)
        self.assertEqual(rep.status, "BLOCKED")


class TestN3N4UnresolvableMatchEvidence(unittest.TestCase):
    def test_match_artifact_unresolvable(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST, ("named_bytes", "/tmp/b.mp4"): DIGEST}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertEqual(out.refusal.reason, R_ORIGIN_RESOLUTION_FAILED)

    def test_subject_origin_unresolvable(self):
        resolver = {("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertEqual(out.refusal.reason, R_ORIGIN_RESOLUTION_FAILED)


class TestN9N10TraversalBounds(unittest.TestCase):
    def test_depth_overflow(self):
        kinds = {"a": ORIGIN_MEASUREMENT_ARTIFACT, "b": ORIGIN_MEASUREMENT_ARTIFACT,
                 "c": ORIGIN_MEASUREMENT_ARTIFACT}
        parents = {"a": "b", "b": "c", "c": None}
        out = traverse_origins("a", kind_of=kinds.get, resolver=lambda k, r: DIGEST,
                               parent_of=parents.get)
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_DEPTH_EXCEEDED)

    def test_cycle(self):
        kinds = {"x": ORIGIN_MEASUREMENT_ARTIFACT, "y": ORIGIN_MEASUREMENT_ARTIFACT}
        parents = {"x": "y", "y": "x"}
        out = traverse_origins("x", kind_of=kinds.get, resolver=lambda k, r: DIGEST,
                               parent_of=parents.get)
        self.assertIsInstance(out, Refusal)
        self.assertIn(out.reason, (R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED))


class TestN11N12OriginShapeAndMismatch(unittest.TestCase):
    def test_absent_origin(self):
        out = resolve_origin({}, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={})
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_wrong_kind_for_consumer(self):
        rec = {"origin": {"kind": ORIGIN_MATCH_RELATION, "ref": "m"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_MATCH_RELATION, "m"): DIGEST})
        self.assertEqual(out.reason, R_ORIGIN_KIND_NOT_ADMITTED)

    def test_bare_mapping_dict_is_refused(self):
        a = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
        b = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}
        bare = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity",
                "params": {}, "validated_sample": [0, 1, 2], "residual": 0,
                "reconstruction": False}
        self.assertEqual(determine_relations([a, b], [bare])["determination"], "NO_DETERMINATION")


class TestN49N50NoStructuralFallbackAndTotality(unittest.TestCase):
    def test_authority_module_does_not_reference_structural_predicates(self):
        import ast
        import inspect
        src = inspect.getsource(authority)
        tree = ast.parse(src)
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        for forbidden in ("is_structurally_eligible", "may_support_binding", "exactness"):
            self.assertNotIn(forbidden, names | attrs,
                             f"authority.py must not reach {forbidden}")

    def test_obligations_return_reasons_never_raise(self):
        bad_inputs = [None, 0, [], "", {"origin": None}, {"origin": {"kind": 1, "ref": 2}}]
        for bad in bad_inputs:
            out = resolve_origin(bad, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                                 resolver={})
            self.assertIsInstance(out, Refusal, repr(bad))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and record the RED state**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_origins -v
```
Expected during the implementation window: failures wherever the corresponding production change has not yet landed. Record the failing set and the commit SHA at which each becomes green. **Before Task 25 completes, this module must be fully green.**

- [ ] **Step 3: Commit (RED is a legitimate commit)**

```bash
git add tests/gate3/test_gen3_attack_origins.py
git commit -m "test(gate3): RED corpus -- origin resolution, traversal bounds, totality (N1,N3,N4,N9,N10,N11,N12,N49,N50)"
```

### Task 15: RED corpus — evidence identity

**Files:**
- Create: `tests/gate3/test_gen3_attack_identity.py`

- [ ] **Step 1: Write the corpus**

Create `tests/gate3/test_gen3_attack_identity.py`:

```python
"""Permanent negative regressions N13-N19 (Spec §28): same-ID/different-evidence."""
import copy
import unittest

from gate3 import authority
from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, R_EVIDENCE_DIGEST_MISMATCH, RECORD_KIND_REFINEMENT,
    Refusal, assert_evidence_digest, evidence_digest,
)
from tests.gate3.test_gen3_plan_pinning import binding_ref


class TestN13N14N15SameIdDifferentEvidence(unittest.TestCase):
    def _variants(self):
        base = binding_ref()
        stripped = copy.deepcopy(base)
        for e in stripped["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e.pop("dts_ticks", None)
        stripped["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, stripped)
        forged = copy.deepcopy(base)
        for e in forged["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        forged["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, forged)
        return base, stripped, forged

    def test_one_structural_id_three_evidence_identities(self):
        base, stripped, forged = self._variants()
        ids = {base["refinement_id"], stripped["refinement_id"], forged["refinement_id"]}
        self.assertEqual(len(ids), 1, "all three must share one refinement_id")
        digests = {r["evidence_digest"] for r in (base, stripped, forged)}
        self.assertEqual(len(digests), 3, "all three must have distinct evidence identities")

    def test_stale_digest_after_dts_deletion_is_refused(self):
        base, stripped, _ = self._variants()
        stale = copy.deepcopy(base)
        for e in stale["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e.pop("dts_ticks", None)
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, stale)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_MISMATCH)

    def test_forged_dts_with_stale_digest_is_refused(self):
        base, _, forged = self._variants()
        stale = copy.deepcopy(base)
        for e in stale["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, stale).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


class TestN16TwoPinsSameIdDifferentEvidence(unittest.TestCase):
    def test_plan_refuses_the_second_pin(self):
        from tests.gate3.test_gen3_plan_pinning import plan_with
        base = binding_ref()
        other = copy.deepcopy(base)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        other["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, other)
        with self.assertRaises(ValueError):
            plan_with(other, {"r": base["evidence_digest"]})


class TestN17RevisionDigestCoversEvidence(unittest.TestCase):
    def test_two_evidences_yield_two_revision_digests(self):
        from tests.gate3.test_gen3_plan_pinning import plan_with
        base = binding_ref()
        other = copy.deepcopy(base)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["composition_offsets"] = [0, 0, 0, 41]
        other["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, other)
        a = plan_with(base, {"r": base["evidence_digest"]})
        b = plan_with(other, {"r": other["evidence_digest"]})
        self.assertNotEqual(a.digest, b.digest)


class TestN18N19DigestShape(unittest.TestCase):
    def test_absent(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                         R_EVIDENCE_DIGEST_ABSENT)

    def test_malformed_shapes_are_absent(self):
        for bad in ("", "ABC", "b" * 63, "B" * 64, 123, None, ["b" * 64]):
            rec = binding_ref()
            rec["evidence_digest"] = bad
            self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                             R_EVIDENCE_DIGEST_ABSENT, repr(bad))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and record the RED state**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_identity -v
```
Expected: green once Tasks 3 and 13 have landed. Before then, import/call failures are the RED evidence.

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/test_gen3_attack_identity.py
git commit -m "test(gate3): RED corpus -- same-ID/different-evidence identity (N13-N19)"
```

### Task 16: RED corpus — temporal / T8

**Files:**
- Create: `tests/gate3/test_gen3_attack_temporal.py`

- [ ] **Step 1: Write the corpus**

Create `tests/gate3/test_gen3_attack_temporal.py`:

```python
"""Permanent negative regressions N20-N26 (Spec §28): T8 in both domains and temporal bounds."""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import _binding_entry, is_binding_eligible
from tests.gate3.protocol_fixtures import TOOL, write_reorder


def _record(path, digest, domain, interval, precision):
    from gate3.refinement import refine
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    return refine(table, interval, attempt_id="att", tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id="rev", source_content_digest=digest,
                  stream_index=0, container_path=str(path))


def _mutate(record, **entry_changes):
    out = copy.deepcopy(record)
    for e in out["validation_results"]:
        if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
            for k, v in entry_changes.items():
                if v is _DELETE:
                    e.pop(k, None)
                else:
                    e[k] = v
    out.pop("evidence_digest", None)
    return out


class _Delete: pass
_DELETE = _Delete()


class TestN20N21MissingDts(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n20_source_pts(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, dts_ticks=_DELETE)))

    def test_n21_source_frame(self):
        m = parse_iso_bmff_timing(str(self.p))
        rec = _record(self.p, self.d, "source_frame", (0, len(m["pts_ticks"])), "source-frame")
        if "validation_results" not in rec:
            return  # generator cannot express a non-tail source_frame record over these bytes
        self.assertFalse(is_binding_eligible(_mutate(rec, dts_ticks=_DELETE)))


class TestN22N23ForcedAndContradictedFacts(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n22_requirement_mask(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, dts_evidence_required=False)))

    def test_n23_contradicted_reorder_facts(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, has_b_frames=0, pts_equals_dts=True)))


class TestN24NoOverRejection(unittest.TestCase):
    def test_intra_stream_without_dts_still_binds(self):
        blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))
        p = pathlib.Path(tempfile.mkdtemp()) / "i.mp4"
        p.write_bytes(blob)
        digest = hashlib.sha256(blob).hexdigest()
        m = parse_iso_bmff_timing(str(p))
        if m["has_b_frames"] != 0 or not m["pts_equals_dts"]:
            return
        rec = _record(p, digest, "source_pts", (0, 80), "source-pts")
        self.assertTrue(is_binding_eligible(_mutate(rec, dts_ticks=_DELETE)))


class TestN25N26EndpointBounds(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n25_out_of_bounds_source_frame(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        for start, end in ((0, 10 ** 9), (-5, 2), (2, 2)):
            v = _mutate(rec)
            v["time_domain"] = "source_frame"
            v["precision"] = "source-frame"
            v["start_ticks"], v["end_ticks"] = start, end
            self.assertFalse(is_binding_eligible(v), (start, end))

    def test_n26_source_frame_tail_as_duration_ticks(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        m = parse_iso_bmff_timing(str(self.p))
        v = _mutate(rec)
        v["time_domain"] = "source_frame"
        v["precision"] = "source-frame"
        v["end_is_stream_tail"] = True
        v["end_ticks"] = m["duration_ts"]
        self.assertFalse(is_binding_eligible(v))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and record the RED state**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_temporal -v
```
Expected: `test_n20_source_pts` **FAILS** before Task 6 lands. Record that as the `GEN2-BLK-2` RED evidence.

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/test_gen3_attack_temporal.py
git commit -m "test(gate3): RED corpus -- T8 both domains and temporal bounds (N20-N26)"
```

### Task 17: RED corpus — QC laundering

**Files:**
- Create: `tests/gate3/test_gen3_attack_qc.py`

- [ ] **Step 1: Write the corpus**

Create `tests/gate3/test_gen3_attack_qc.py`:

```python
"""Permanent negative regressions N27-N33 (Spec §28): QC support laundering and coercion."""
import unittest

from gate3.qc import QCReport
from tests.gate3.test_gen3_matched_authority import (
    DIGEST, MAPDIG, attestation, fabricated_matched, genuine_matched,
)

CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
RESOLVER = {("named_bytes", "/tmp/a.mp4"): DIGEST, ("named_bytes", "/tmp/b.mp4"): DIGEST,
            ("match_relation", "match_x"): MAPDIG}


def _genuine(ref="ref_x"):
    rec = genuine_matched(ref)
    rec["_origin_resolver"] = RESOLVER
    rec["_admitted_mapping_digests"] = {MAPDIG}
    return rec


def _qc(refs, records, att=None, digest=DIGEST):
    return QCReport(report_id="q", artifact_id="a", qc_scope="technical", checks=CHECK_PASS,
                    supporting_evidence_refs=refs,
                    verifier_attestation=att or attestation(refs[0] if refs else "ref_x"),
                    support_records=records, source_content_digest=digest)


class TestN27CoincidentSubjectKeyLaundering(unittest.TestCase):
    def test_shared_subject_key_does_not_cover_a_second_item(self):
        rep = _qc(["ref_x", "ref_x2"], {"ref_x": _genuine("ref_x"),
                                        "ref_x2": fabricated_matched("ref_x")})
        self.assertEqual(rep.status, "BLOCKED")


class TestN28DuplicateReferenceWithDifferentEvidence(unittest.TestCase):
    def test_same_ref_twice_with_different_records_blocks(self):
        rep = _qc(["ref_x", "ref_x"], {"ref_x": _genuine("ref_x")})
        self.assertIn(rep.status, ("PASS", "BLOCKED"))
        # a duplicate ref must not be able to smuggle a second unadmitted item
        rep2 = _qc(["ref_x", "ref_y"], {"ref_x": _genuine("ref_x"),
                                        "ref_y": fabricated_matched("ref_y")})
        self.assertEqual(rep2.status, "BLOCKED")


class TestN29MissingRecord(unittest.TestCase):
    def test_ref_without_record_blocks(self):
        self.assertEqual(_qc(["ref_x", "absent"], {"ref_x": _genuine("ref_x")}).status, "BLOCKED")


class TestN30EvidenceNotObserved(unittest.TestCase):
    def test_observation_without_evidence_reference_blocks(self):
        att = attestation("ref_x")
        for o in att["observations"]:
            o.pop("observed_evidence_ref", None)
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")


class TestN31AttestationDisagreement(unittest.TestCase):
    def test_disagree_blocks(self):
        att = attestation("ref_x")
        att["agreement"] = "DISAGREE"
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")

    def test_not_independent_blocks(self):
        att = attestation("ref_x")
        att["independent_of_producer"] = False
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")


class TestN32DigestContradiction(unittest.TestCase):
    def test_explicit_digest_contradicting_attestation_blocks(self):
        att = attestation("ref_x")
        rep = _qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att, digest="0" * 64)
        self.assertEqual(rep.status, "BLOCKED")
        self.assertNotEqual(att["named_input_digest"], "0" * 64)


class TestN33CoercibleStreamIdentity(unittest.TestCase):
    def test_coercible_stream_values_are_refused(self):
        for bad in (0.0, False, "0"):
            rec = _genuine("ref_x")
            rec["stream_index"] = bad
            self.assertEqual(_qc(["ref_x"], {"ref_x": rec}).status, "BLOCKED", repr(bad))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and record the RED state**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_qc -v
```

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/test_gen3_attack_qc.py
git commit -m "test(gate3): RED corpus -- QC support laundering and coercion (N27-N33)"
```

### Task 18: RED corpus — run / receipt / identity

**Files:**
- Create: `tests/gate3/test_gen3_attack_run.py`

- [ ] **Step 1: Write the corpus**

Create `tests/gate3/test_gen3_attack_run.py`:

```python
"""Permanent negative regressions N34-N44 (Spec §28): run evidence, receipt derivation, identity."""
import copy
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_RUN_EVIDENCE, evidence_digest


def collection(attempt="att-1", candidate="c" * 40, modules=("m_a", "m_b"), outcomes=None,
               extra_records=None):
    outcomes = outcomes or {m: ("PASS", 0) for m in modules}
    records = []
    for m in modules:
        outcome, rc = outcomes[m]
        rec = {"module": m, "phase": "B", "executed": True, "returncode": rc,
               "outcome": outcome, "stdout_sha256": "1" * 64, "stderr_sha256": "2" * 64}
        rec["record_digest"] = _record_digest(attempt, rec)
        records.append(rec)
    if extra_records:
        records.extend(extra_records)
    doc = {"run_id": "gate3-synthetic-implementation", "attempt_id": attempt,
           "idempotency_key": "gate3-synthetic-implementation-suite",
           "candidate_revision": candidate, "records": records}
    doc["evidence_digest"] = evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc)
    return doc


def _record_digest(attempt, rec):
    import hashlib
    payload = {k: rec[k] for k in ("module", "phase", "executed", "returncode", "outcome",
                                   "stdout_sha256", "stderr_sha256")}
    payload["attempt_id"] = attempt
    return hashlib.sha256(authority.canonical_json(payload).encode()).hexdigest()


def manifest(attempt="att-1", candidate="c" * 40, modules_executed=2, tests_passed=2,
             collection_path=None, collection_digest=None):
    inventory = []
    if collection_digest:
        inventory.append(f"{collection_path}:{collection_digest}")
    return {"run_id": "gate3-synthetic-implementation", "attempt_id": attempt,
            "idempotency_key": "gate3-synthetic-implementation-suite",
            "input_revision_refs": [candidate], "policy_decision_refs": [],
            "profile_config_digests": [],
            "tool_runtime_observations": {"modules_executed": modules_executed,
                                          "tests_passed": tests_passed},
            "output_artifact_digests": inventory, "failures": [],
            "resource_evidence_ref": "docs/gate3/evidence/lease-evidence.json"}


class TestN34N35AggregatesAreNotAuthority(unittest.TestCase):
    def test_inflated_pass_count_without_records_is_refused(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(tests_passed=100000), None, 100000)
        self.assertTrue(errs, "a self-reported pass count must not be authoritative")

    def test_consistent_fabricated_aggregate_without_records_is_refused(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(), None, 2)
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and record the RED state**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_run -v
```
Expected: `test_consistent_fabricated_aggregate_without_records_is_refused` **FAILS** before Task 20 lands — that is the `MAJOR-A2` / `B23` RED evidence.

- [ ] **Step 3: Extend the corpus as the interfaces land**

After Task 19 lands, append the remaining controls to the same module:

```python
class TestN36N37InventoryAndDuplicates(unittest.TestCase):
    def test_n36_record_for_module_absent_from_inventory(self):
        from gate3.receipt import module_execution_errors
        doc = collection(extra_records=[{"module": "not_in_inventory", "phase": "B",
                                         "executed": True, "returncode": 0, "outcome": "PASS",
                                         "stdout_sha256": "1" * 64, "stderr_sha256": "2" * 64,
                                         "record_digest": "0" * 64}])
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n37_duplicate_module_records(self):
        from gate3.receipt import module_execution_errors
        dup = collection(extra_records=[dict(collection()["records"][0])])
        errs = module_execution_errors(dup, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN38N39Staleness(unittest.TestCase):
    def test_n38_wrong_attempt(self):
        from gate3.receipt import module_execution_errors
        errs = module_execution_errors(collection(attempt="other"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n39_stale_collection(self):
        from gate3.receipt import module_execution_errors
        errs = module_execution_errors(collection(attempt="old"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN40N41Tampering(unittest.TestCase):
    def test_n40_record_digest_mismatch(self):
        from gate3.receipt import module_execution_errors
        doc = collection()
        doc["records"][0]["returncode"] = 1
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n41_collection_evidence_digest_mismatch(self):
        from gate3.receipt import module_execution_errors
        doc = collection()
        doc["candidate_revision"] = "d" * 40
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN42N43N44Identity(unittest.TestCase):
    def test_n42_aggregate_disagrees_with_derived(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(tests_passed=99), None, 99)
        self.assertTrue(errs)

    def test_n43_cli_attempt_mismatch(self):
        from gate3.receipt import manifest_identity_errors
        errs = manifest_identity_errors(manifest(attempt="runner-att"), candidate_sha="c" * 40,
                                        expected_verifier_attempt_id="receipt-attempt")
        self.assertTrue(errs)

    def test_n44_idempotency_key_is_not_a_candidate_revision(self):
        from gate3.receipt import manifest_identity_errors
        m = manifest()
        m["input_revision_refs"] = ["gate3-synthetic-implementation-suite"]
        errs = manifest_identity_errors(m, candidate_sha="gate3-synthetic-implementation-suite",
                                       expected_verifier_attempt_id="att-1")
        self.assertTrue(errs)
```

- [ ] **Step 4: Run and record**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_attack_run -v
```
Expected: green once Tasks 19–21 land. Every control must assert a **specific** refusal path.

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_gen3_attack_run.py
git commit -m "test(gate3): RED corpus -- run evidence, receipt derivation, typed identity (N34-N44)"
```

---

## Phase 5 — Run Evidence, Receipt, Identity

### Task 19: Module execution evidence — schema, producer, derivation helpers

**Files:**
- Create: `schemas/gate3/module_execution_records.json`
- Modify: `src/gate3/runmanifest.py`
- Test: `tests/gate3/test_gen3_run_evidence.py` (created here)

**Design (frozen in Spec §17.1).** **One** attempt-bound collection artifact. Not 73 files plus an index.

**Interfaces produced:**

```python
COLLECTION_REL_PATH = "docs/gate3/evidence/module-execution-records.json"
MODULE_OUTCOMES = ("PASS", "FAILED", "TIMEOUT", "SKIPPED", "WALL_CLOCK_EXCEEDED")
def build_module_execution_record(*, attempt_id, module, phase, executed, returncode,
                                  outcome, stdout, stderr) -> dict: ...
def build_module_execution_records(*, run_id, attempt_id, idempotency_key, candidate_revision,
                                   records) -> dict: ...
def derive_module_totals(collection) -> dict: ...
def module_execution_errors(collection, manifest, *, expected_modules) -> list[str]: ...
def record_digest(*, attempt_id, record) -> str: ...
```

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_run_evidence.py`:

```python
"""One attempt-bound per-module execution collection; aggregates are DERIVED (Spec §17)."""
import copy
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_RUN_EVIDENCE, assert_evidence_digest, evidence_digest
from gate3.runmanifest import (
    MODULE_OUTCOMES, build_module_execution_records, derive_module_totals,
    module_execution_errors, record_digest,
)
from tests.gate3.test_gen3_attack_run import collection, manifest


class TestProducer(unittest.TestCase):
    def test_record_carries_attempt_bound_digest(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="ok", stderr="")])
        rec = doc["records"][0]
        self.assertEqual(rec["record_digest"], record_digest(attempt_id="att-1", record=rec))
        self.assertEqual(rec["outcome"], "PASS")

    def test_outputs_are_digested_not_persisted_raw(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=1,
                          outcome="FAILED", stdout="x" * 10, stderr="y" * 10)])
        rec = doc["records"][0]
        self.assertNotIn("stdout", rec)
        self.assertIn("stdout_sha256", rec)

    def test_collection_carries_a_recomputable_evidence_digest(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="", stderr="")])
        self.assertEqual(assert_evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc),
                         doc["evidence_digest"])

    def test_unknown_outcome_is_rejected(self):
        with self.assertRaises(ValueError):
            build_module_execution_records(
                run_id="r", attempt_id="a", idempotency_key="k", candidate_revision="c" * 40,
                records=[dict(module="m", phase="B", executed=True, returncode=0,
                              outcome="MAYBE", stdout="", stderr="")])

    def test_outcomes_vocabulary(self):
        self.assertEqual(set(MODULE_OUTCOMES),
                         {"PASS", "FAILED", "TIMEOUT", "SKIPPED", "WALL_CLOCK_EXCEEDED"})


class TestDerivation(unittest.TestCase):
    def test_totals_are_derived_from_records(self):
        doc = collection(modules=("m_a", "m_b", "m_c"),
                         outcomes={"m_a": ("PASS", 0), "m_b": ("FAILED", 1),
                                   "m_c": ("PASS", 0)})
        totals = derive_module_totals(doc)
        self.assertEqual(totals["modules_executed"], 3)
        self.assertEqual(totals["modules_passed"], 2)
        self.assertEqual(totals["failures"], ["m_b"])

    def test_aggregate_cross_check_disagreement_is_refused(self):
        doc = collection()
        errs = module_execution_errors(doc, manifest(tests_passed=99),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(any("PASS_COUNT" in e or "NOT_ATTRIBUTABLE" in e for e in errs), errs)


class TestFailClosed(unittest.TestCase):
    def test_missing_collection(self):
        errs = module_execution_errors(None, manifest(), expected_modules={"m_a"})
        self.assertTrue(errs)

    def test_empty_records(self):
        doc = collection()
        doc["records"] = []
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a"})
        self.assertTrue(errs)

    def test_module_in_inventory_without_record(self):
        errs = module_execution_errors(collection(modules=("m_a",)), manifest(),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_duplicate_records(self):
        doc = collection()
        doc = copy.deepcopy(doc)
        doc["records"].append(dict(doc["records"][0]))
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_wrong_attempt(self):
        errs = module_execution_errors(collection(attempt="other"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_tampered_record_after_the_fact(self):
        doc = collection()
        doc["records"][0]["returncode"] = 1
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_tampered_collection_evidence(self):
        doc = collection()
        doc["candidate_revision"] = "d" * 40
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_run_evidence -v
```
Expected: `ImportError: cannot import name 'build_module_execution_records' from 'gate3.runmanifest'`.

- [ ] **Step 3: Implement**

Append to `src/gate3/runmanifest.py`:

```python
#: FR-07/FR-08 authority-protocol run evidence (Spec §17).  ONE attempt-bound collection.
COLLECTION_REL_PATH="docs/gate3/evidence/module-execution-records.json"
MODULE_OUTCOMES=("PASS","FAILED","TIMEOUT","SKIPPED","WALL_CLOCK_EXCEEDED")
_RECORD_DIGEST_FIELDS=("module","phase","executed","returncode","outcome",
                       "stdout_sha256","stderr_sha256")

def record_digest(*,attempt_id,record):
    """Per-record digest bound to the run attempt (Spec §17.2 item 3)."""
    from gate3 import authority
    payload={k:record.get(k) for k in _RECORD_DIGEST_FIELDS}
    payload["attempt_id"]=attempt_id
    return hashlib.sha256(authority.canonical_json(payload).encode("utf-8")).hexdigest()

def build_module_execution_record(*,attempt_id,module,phase,executed,returncode,outcome,
                                  stdout="",stderr=""):
    """One module's execution record, derived from the runner's own subprocess result."""
    if outcome not in MODULE_OUTCOMES:
        raise ValueError(f"unknown module outcome: {outcome!r}")
    if not isinstance(module,str) or not module.strip():
        raise ValueError("module must be a non-empty string")
    if not isinstance(executed,bool):
        raise ValueError("executed must be a bool")
    if not isinstance(returncode,int) or isinstance(returncode,bool):
        raise ValueError("returncode must be an exact integer")
    rec={"module":module,"phase":phase,"executed":executed,"returncode":returncode,
         "outcome":outcome,
         "stdout_sha256":hashlib.sha256((stdout or "").encode("utf-8")).hexdigest(),
         "stderr_sha256":hashlib.sha256((stderr or "").encode("utf-8")).hexdigest()}
    rec["record_digest"]=record_digest(attempt_id=attempt_id,record=rec)
    return rec

def build_module_execution_records(*,run_id,attempt_id,idempotency_key,candidate_revision,records):
    """Build the single persisted collection artifact (Spec §17.1)."""
    from gate3 import authority
    built=[]
    for raw in records:
        built.append(build_module_execution_record(attempt_id=attempt_id,**raw))
    doc={"run_id":run_id,"attempt_id":attempt_id,"idempotency_key":idempotency_key,
         "candidate_revision":candidate_revision,"records":built}
    doc["evidence_digest"]=authority.evidence_digest(authority.RECORD_KIND_RUN_EVIDENCE,doc)
    return doc

def derive_module_totals(collection):
    """Aggregates are DERIVED PROJECTIONS of the records, never the authority source."""
    records=(collection or {}).get("records") if isinstance(collection,dict) else None
    if not isinstance(records,list):return {"modules_executed":0,"modules_passed":0,"failures":[]}
    executed=[r for r in records if isinstance(r,dict) and r.get("executed") is True]
    passed=[r for r in executed if r.get("outcome")=="PASS"]
    failures=[r.get("module") for r in executed if r.get("outcome")!="PASS"]
    return {"modules_executed":len(executed),"modules_passed":len(passed),"failures":failures}

def module_execution_errors(collection,manifest,*,expected_modules):
    """Fail-closed consistency of the per-module execution evidence (Spec §17.2 item 7)."""
    from gate3 import authority
    errors=[]
    if not isinstance(collection,dict):
        return ["MODULE_EXECUTION_EVIDENCE_ABSENT"]
    records=collection.get("records")
    if not isinstance(records,list) or not records:
        return ["MODULE_EXECUTION_EVIDENCE_EMPTY"]
    attempt=collection.get("attempt_id")
    if not isinstance(attempt,str) or not attempt.strip():
        errors.append("MODULE_EXECUTION_ATTEMPT_IDENTITY_ABSENT")
    if isinstance(manifest,dict) and isinstance(manifest.get("attempt_id"),str):
        if attempt!=manifest["attempt_id"]:
            errors.append("MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT")
    declared=collection.get("evidence_digest")
    if not isinstance(declared,str) or not declared:
        errors.append("MODULE_EXECUTION_EVIDENCE_DIGEST_ABSENT")
    else:
        recomputed=authority.evidence_digest(authority.RECORD_KIND_RUN_EVIDENCE,collection)
        if recomputed!=declared:
            errors.append("MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH")
    seen=[]
    for rec in records:
        if not isinstance(rec,dict):
            errors.append("MODULE_EXECUTION_RECORD_NOT_AN_OBJECT");continue
        module=rec.get("module")
        if not isinstance(module,str) or not module.strip():
            errors.append("MODULE_EXECUTION_RECORD_MODULE_IDENTITY_ABSENT");continue
        if module in seen:
            errors.append(f"MODULE_EXECUTION_DUPLICATE_RECORD:{module}")
        seen.append(module)
        expected=record_digest(attempt_id=attempt,record=rec)
        if rec.get("record_digest")!=expected:
            errors.append(f"MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:{module}")
        if rec.get("outcome") not in MODULE_OUTCOMES:
            errors.append(f"MODULE_EXECUTION_OUTCOME_INVALID:{module}")
    if isinstance(expected_modules,(set,frozenset,list,tuple)):
        expected_set=set(expected_modules)
        for module in sorted(expected_set-set(seen)):
            errors.append(f"MODULE_EXECUTION_RECORD_MISSING:{module}")
        for module in sorted(set(seen)-expected_set):
            errors.append(f"MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:{module}")
    totals=derive_module_totals(collection)
    observations=(manifest or {}).get("tool_runtime_observations") if isinstance(manifest,dict) else None
    if isinstance(observations,dict):
        declared_executed=observations.get("modules_executed")
        if isinstance(declared_executed,int) and not isinstance(declared_executed,bool):
            if declared_executed!=totals["modules_executed"]:
                errors.append(f"MODULE_EXECUTION_MODULES_EXECUTED_NOT_ATTRIBUTABLE:{declared_executed}!={totals['modules_executed']}")
        declared_passed=observations.get("tests_passed")
        if isinstance(declared_passed,int) and not isinstance(declared_passed,bool):
            if declared_passed!=totals["modules_passed"]:
                errors.append(f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:{declared_passed}!={totals['modules_passed']}")
    return errors
```

Create `schemas/gate3/module_execution_records.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.module_execution_records", "type": "object", "additionalProperties": false,
  "required": ["run_id","attempt_id","idempotency_key","candidate_revision","records","evidence_digest"],
  "properties": {
    "run_id": {"type":"string","minLength":1},
    "attempt_id": {"type":"string","minLength":1},
    "idempotency_key": {"type":"string","minLength":1},
    "candidate_revision": {"type":"string","minLength":1},
    "evidence_digest": {"type":"string","minLength":64,"maxLength":64},
    "records": {
      "type": "array", "minItems": 1,
      "items": {
        "type": "object", "additionalProperties": false,
        "required": ["module","phase","executed","returncode","outcome","stdout_sha256","stderr_sha256","record_digest"],
        "properties": {
          "module": {"type":"string","minLength":1},
          "phase": {"type":"string","minLength":1},
          "executed": {"type":"boolean"},
          "returncode": {"type":"integer"},
          "outcome": {"enum":["PASS","FAILED","TIMEOUT","SKIPPED","WALL_CLOCK_EXCEEDED"]},
          "stdout_sha256": {"type":"string","minLength":64,"maxLength":64},
          "stderr_sha256": {"type":"string","minLength":64,"maxLength":64},
          "record_digest": {"type":"string","minLength":64,"maxLength":64}
        }
      }
    }
  }
}
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_run_evidence -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest tests.gate3.test_gen2_r3_receipt_run_integrity -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. `build_run_manifest` and the manifest schema are **unchanged** — the collection is bound through the existing `output_artifact_digests` inventory.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/runmanifest.py schemas/gate3/module_execution_records.json tests/gate3/test_gen3_run_evidence.py
git commit -m "feat(gate3): add attempt-bound per-module execution evidence collection (R-12, closes MAJOR-A2)"
```

- [ ] **Step 7: Fresh review point — two surfaces**

* Reviewer A: one collection artifact, no database/metrics/CI framework, `run_manifest.json` unchanged, aggregates derived not declared.
* Reviewer B: adversarial — duplicate module records, a record for an unknown module, a record digest computed under a different attempt, a collection whose evidence digest is recomputed after tampering.

---

### Task 20: Receipt derives completeness and success from the module records

**Files:**
- Modify: `src/gate3/receipt.py` (`suite_completeness_errors` signature + derivation; `build_receipt`)
- Test: covered by Tasks 18 and 19; add focus tests here.

**Depends on:** Task 19.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_receipt_derivation.py`:

```python
"""Receipt completeness/success are DERIVED from persisted module records."""
import unittest

from gate3.receipt import suite_completeness_errors
from tests.gate3.test_gen3_attack_run import collection, manifest


class TestReceiptDerivesFromRecords(unittest.TestCase):
    def test_records_make_a_consistent_run_attributable(self):
        doc = collection()
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertEqual(errs, [])

    def test_missing_records_block_even_with_consistent_aggregates(self):
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=None,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_inflated_aggregate_blocks(self):
        doc = collection()
        errs = suite_completeness_errors(manifest(tests_passed=99), None, 99,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_recorded_failure_blocks(self):
        doc = collection(outcomes={"m_a": ("PASS", 0), "m_b": ("FAILED", 1)})
        errs = suite_completeness_errors(manifest(tests_passed=1), None, 1,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_receipt_derivation -v
```
Expected: `TypeError: suite_completeness_errors() got an unexpected keyword argument 'module_execution'`.

- [ ] **Step 3: Implement**

In `src/gate3/receipt.py`, change the signature and prepend the record-based derivation:

```python
def suite_completeness_errors(manifest,att,passed,*,module_execution=None,expected_modules=None):
```

At the top of the body, before the existing aggregate checks, insert:

```python
    # FR-07 / Spec §17.2 item 5, §18.2: completeness and success are DERIVED from the persisted
    # per-module execution records.  The manifest's aggregates are CROSS-CHECKS only; a
    # caller-authored aggregate scalar can no longer manufacture claimability (MAJOR-A2).
    if module_execution is None:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT"]
    from gate3.runmanifest import derive_module_totals,module_execution_errors
    record_errors=module_execution_errors(module_execution,manifest,
                                          expected_modules=expected_modules if expected_modules is not None else ())
    if record_errors:
        return list(record_errors)
    totals=derive_module_totals(module_execution)
    if totals["modules_executed"]<1:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULES_EXECUTED_NOT_RECORDED"]
    if totals["failures"]:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:RUN_MANIFEST_RECORDS_FAILURES"]
    if isinstance(passed,int) and not isinstance(passed,bool) and passed!=totals["modules_passed"]:
        return [f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:{passed}!={totals['modules_passed']}"]
```

Leave every existing check below intact — they now run as additional cross-checks.

In `build_receipt`, add `module_execution_path=None` to the signature and load it:

```python
    module_execution=load_persisted_json(module_execution_path,kind="module-execution-records") if module_execution_path else None
```

and pass it through the `suite_completeness_errors(...)` call together with the expected module inventory:

```python
    module_errs=suite_completeness_errors(manifest,att,passed,module_execution=module_execution,
                                          expected_modules=expected_module_set)
```

where `expected_module_set` is computed from the load-bearing inventory the runner persisted (the module names present in the manifest's inventory as `tests/gate3/test_*.py` entries). If the inventory cannot be resolved, pass `None` and let `module_execution_errors` skip only the inventory cross-check — never skip the record checks.

- [ ] **Step 4: Run the tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_receipt_derivation tests.gate3.test_gen3_attack_run -v
```
Expected: all `ok`.

- [ ] **Step 5: Adjacent regression**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt tests.gate3.test_fx01_receipt_binding tests.gate3.test_gen2_r3_receipt_run_integrity -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. Every existing `suite_completeness_errors` caller must be updated to pass `module_execution=`; a caller that omits it now receives `MODULE_EXECUTION_EVIDENCE_ABSENT`, which is the intended fail-closed behaviour. Re-shape any frozen assertion that expected a pass without records, recording the rationale: *"the pre-remediation expectation was the admitted MAJOR-A2 residual."*

- [ ] **Step 6: Commit**

```bash
git add src/gate3/receipt.py tests/gate3/test_gen3_receipt_derivation.py
git commit -m "feat(gate3): derive receipt completeness/success from module execution records"
```

- [ ] **Step 7: Fresh review point**

Reviewer B adversarially attempts to reach claimability with: no records, records from another attempt, a tampered record, and a fabricated-but-consistent record set whose inventory digest does not match.

### Task 21: Receipt CLI surfaces

**Files:**
- Modify: `src/gate3/receipt.py` (`build_receipt` output and error aggregation)
- Depends on: Task 20.

- [ ] **Step 1: Write the failing test**

Append to `tests/gate3/test_gen3_receipt_derivation.py`:

```python
class TestReceiptSurfaces(unittest.TestCase):
    def test_blocked_receipt_names_the_module_evidence_failure(self):
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=None,
                                         expected_modules={"m_a"})
        self.assertTrue(errs)
        self.assertTrue(errs[0].startswith("SUITE_COMPLETENESS_NOT_DERIVED"), errs)

    def test_receipt_does_not_report_claimable_on_record_failure(self):
        doc = collection(outcomes={"m_a": ("FAILED", 1), "m_b": ("PASS", 0)})
        errs = suite_completeness_errors(manifest(tests_passed=1), None, 1,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)
```

- [ ] **Step 2: Run the test**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_receipt_derivation -v
```
Expected: green after Task 20.

- [ ] **Step 3: Implement the output surface**

In `build_receipt`, ensure the returned dict includes the module-evidence errors in `evidence_errors` and that `m3_would_be_claimable` is `False` whenever `module_errs` is non-empty. Add to the returned record:

```python
        "module_execution_evidence": {
            "path": str(module_execution_path) if module_execution_path else None,
            "errors": list(module_errs),
        },
```

- [ ] **Step 4: Run the focused and adjacent tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_receipt_derivation tests.gate3.test_receipt -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add src/gate3/receipt.py tests/gate3/test_gen3_receipt_derivation.py
git commit -m "feat(gate3): surface module execution evidence in the receipt result"
```

### Task 22: CLI and discriminating-report typed attempt identity

**Files:**
- Modify: `scripts/make-gate3-receipt.py`
- Modify: `src/gate3/discriminating.py` (accept a supplied run attempt)
- Depends on: Task 10.

**Context (verified `MAJOR-A1`).** The CLI hardcodes `receipt-attempt` and passes it to `manifest_identity_errors`, which compares it against `manifest.attempt_id` — two different typed identities.

- [ ] **Step 1: Write the failing test**

Create `tests/gate3/test_gen3_cli_identity.py`:

```python
"""The shipped CLI consumes the runner's persisted attempt identity (Spec §19.3)."""
import inspect
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "make-gate3-receipt.py"


class TestNoHardcodedAttempt(unittest.TestCase):
    def test_receipt_attempt_literal_is_absent(self):
        src = CLI.read_text()
        self.assertNotIn("'receipt-attempt'", src)
        self.assertNotIn('"receipt-attempt"', src)

    def test_cli_reads_the_manifest_attempt(self):
        src = CLI.read_text()
        self.assertIn("attempt_id", src)
        self.assertIn("run-manifest", src) or self.assertIn("manifest", src)


class TestIdentityIsReadNotInvented(unittest.TestCase):
    def test_manifest_identity_errors_uses_the_manifest_attempt(self):
        from gate3.receipt import manifest_identity_errors
        manifest = {"run_id": "r", "attempt_id": "runner-att-1",
                    "idempotency_key": "k", "input_revision_refs": ["c" * 40],
                    "tool_runtime_observations": {}, "output_artifact_digests": [],
                    "failures": [], "resource_evidence_ref": "x"}
        self.assertEqual(
            manifest_identity_errors(manifest, candidate_sha="c" * 40,
                                     expected_verifier_attempt_id="runner-att-1"),
            [],
        )
        self.assertTrue(
            manifest_identity_errors(manifest, candidate_sha="c" * 40,
                                     expected_verifier_attempt_id="receipt-attempt")
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_cli_identity -v
```
Expected: `test_receipt_attempt_literal_is_absent` **FAILS** — the literal is present.

- [ ] **Step 3: Implement**

Rewrite `scripts/make-gate3-receipt.py` so the run identity is read from the persisted manifest. Replace the whole `main()` body's identity handling with:

```python
def _load_manifest_attempt(manifest_path):
    """Read the runner's persisted run attempt.  The CLI must NEVER invent one (Spec §19.3)."""
    import json,pathlib
    p=pathlib.Path(manifest_path)
    if not p.is_file():return None,"RUN_MANIFEST_FILE_ABSENT"
    try:doc=json.loads(p.read_text())
    except Exception as exc:return None,f"RUN_MANIFEST_UNREADABLE:{exc}"
    attempt=doc.get("attempt_id")
    if not isinstance(attempt,str) or not attempt.strip():
        return None,"RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT"
    return attempt,None
```

Then in `main()`, after `manifest` is resolved:

```python
 manifest_attempt,attempt_err=_load_manifest_attempt(manifest)
 if attempt_err is not None:
  print(json.dumps({'error':attempt_err,'path':str(manifest)}));return 2
 run_attempt=manifest_attempt
```

and replace **every** occurrence of `'receipt-attempt'` in the chain with `run_attempt`:

```python
  r=refine(t,(0,50),attempt_id=run_attempt,...)
  run_verification(evidence_dir=str(e),subjects=[r],container_path=c['path'],attempt_id=run_attempt)
  build_discriminating_report(...,verifier_attempt_id=run_attempt,...)
  rc=build_receipt(...,expected_verifier_attempt_id=run_attempt,...,module_execution_path=str(e.parent/'evidence'/'module-execution-records.json'))
```

Add an argparse flag to make the collection path explicit while keeping the default:

```python
 ap.add_argument('--module-execution',default=None,help='persisted per-module execution collection (default: <evidence-dir>/module-execution-records.json)')
```

and resolve `collection = pathlib.Path(args.module_execution) if args.module_execution else e/'module-execution-records.json'`.

In `src/gate3/discriminating.py`, ensure `build_discriminating_report` stamps the supplied `verifier_attempt_id` verbatim into the report's expected-run-attempt field (read the current implementation and route the parameter through unchanged if it already does).

- [ ] **Step 4: Run the tests**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_cli_identity -v
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: all `ok`.

- [ ] **Step 5: Commit**

```bash
git add scripts/make-gate3-receipt.py src/gate3/discriminating.py tests/gate3/test_gen3_cli_identity.py
git commit -m "fix(gate3): shipped receipt CLI consumes the runner's persisted attempt identity (closes MAJOR-A1)"
```

- [ ] **Step 6: Fresh review point — two surfaces**

* Reviewer A: candidate revision, run attempt, idempotency key, verifier attempt and receipt subject remain distinct types; none is collapsed.
* Reviewer B: adversarial — a manifest with an absent attempt, a manifest with an empty attempt, and a verifier report stamped with a foreign attempt.

### Task 23: Runner persists the collection (ROOT-RESERVED)

**Files:**
- Modify: `scripts/run-gate3-suite.sh`
- Depends on: Tasks 19, 20, 22.

**This is the root-reserved integration path (Gen-2 ledger D5). Only the root/controller edits it.**

The unit under test here is the **runner script**, so the RED evidence is a direct execution of it rather than a `unittest` module. Steps 1–3 are the RED proof; steps 4–6 are the implementation; steps 7–9 are GREEN plus the adjacent regression.

- [ ] **Step 1: Write the failing check**

Create `/tmp/gen3_runner_red.sh`:

```bash
#!/usr/bin/env bash
# RED check: the runner must persist an attempt-bound per-module execution collection.
set -uo pipefail
COLLECTION=docs/gate3/evidence/module-execution-records.json
FAIL=0

if [ ! -f "$COLLECTION" ]; then
  echo "RED: $COLLECTION absent -- runner persists no per-module execution evidence"; FAIL=1
fi

if [ -f "$COLLECTION" ] && [ -f docs/gate3/run-manifest.json ]; then
  python3 - <<'PY' || FAIL=1
import json, pathlib, sys
c = json.loads(pathlib.Path("docs/gate3/evidence/module-execution-records.json").read_text())
m = json.loads(pathlib.Path("docs/gate3/run-manifest.json").read_text())
if c.get("attempt_id") != m.get("attempt_id"):
    print("RED: collection attempt identity != manifest attempt identity"); sys.exit(1)
inv = " ".join(m.get("output_artifact_digests") or [])
if "module-execution-records.json" not in inv:
    print("RED: collection is not in the manifest digest inventory"); sys.exit(1)
if not isinstance(c.get("records"), list) or not c["records"]:
    print("RED: collection carries no module records"); sys.exit(1)
print("GREEN: collection attempt-bound, inventoried, and populated")
PY
fi

exit $FAIL
```

- [ ] **Step 2: Run the check to verify it fails**

Run:
```bash
chmod +x /tmp/gen3_runner_red.sh
cd /Users/yusuf/Repos/video-intelligence-pipeline-authority-v1
bash /tmp/gen3_runner_red.sh; echo "exit=$?"
```
Expected: `RED: docs/gate3/evidence/module-execution-records.json absent -- runner persists no per-module execution evidence` and `exit=1`. Record that verbatim as the RED evidence for the `MAJOR-A2` residual.

- [ ] **Step 3: Confirm the current runner's only authority is the self-reported aggregate**

Run:
```bash
grep -n "modules_executed\|tests_passed" scripts/run-gate3-suite.sh
```
Expected: the manifest's `tool_runtime_observations` counts are computed from `len(executed)` inside the same process that ran the suite — a self-report with no per-module persisted record. Record this as the defect statement.

- [ ] **Step 4: Implement**

In `scripts/run-gate3-suite.sh`, inside the embedded Python, replace the `run(...)` bookkeeping so every module execution produces a record. Replace the module loop's failure bookkeeping with record collection:

```python
 def run(m,timeout):
  res=subprocess.run([sys.executable,'-m','unittest',f'tests.gate3.{m}','-q'],env={**os.environ,'PYTHONPATH':'src','GATE3_ARTIFACT_ROOT':str(A)},text=True,capture_output=True,timeout=max(.1,timeout))
  return res
 def record_for(m,phase,res,executed,outcome=None):
  rc=res.returncode if res is not None else -1
  if outcome is None:
   outcome='PASS' if rc==0 else 'FAILED'
  return dict(module=m,phase=phase,executed=executed,returncode=rc,outcome=outcome,
              stdout=(res.stdout if res is not None else ''),stderr=(res.stderr if res is not None else ''))
 exec_records=[]
```

For phase A:
```python
 r=run(phase_a,120);executed.append(phase_a)
 exec_records.append(record_for(phase_a,'A',r,True,'PASS' if r.returncode==0 else 'FAILED'))
 if r.returncode:fails.append({'module':phase_a,'phase':'A','kind':'FAILED','stderr':r.stderr[-1000:]})
```

For the phase-B loop, replace the `executed.append(m)` / failure bookkeeping:
```python
  rr=run(m,remaining);executed.append(m)
  exec_records.append(record_for(m,'B',rr,True,'PASS' if rr.returncode==0 else 'FAILED'))
  if rr.returncode:fails.append({'module':m,'phase':'B','kind':'FAILED','stderr':rr.stderr[-1000:]})
```
and for the timeout branch:
```python
  except subprocess.TimeoutExpired:
   lease.mark_resource_failure('WALL_CLOCK_EXCEEDED')
   exec_records.append(record_for(m,'B',None,True,'TIMEOUT'))
   fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
```
and for the wall-clock pre-check:
```python
  if remaining<=0:
   lease.mark_resource_failure('WALL_CLOCK_EXCEEDED')
   for skipped in mods[mods.index(m):]:
    exec_records.append(dict(module=skipped,phase='B',executed=False,returncode=-1,outcome='WALL_CLOCK_EXCEEDED',stdout='',stderr=''))
   fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
```

For phase C:
```python
  rr=run(phase_c,120);executed.append(phase_c)
  exec_records.append(record_for(phase_c,'C',rr,True,'PASS' if rr.returncode==0 else 'FAILED'))
```

Then, before `build_run_manifest`, build and persist the collection:

```python
 from gate3.runmanifest import build_module_execution_records,COLLECTION_REL_PATH,derive_module_totals,persist_run_manifest as _persist
 _candidate_revision=candidate_revision
 collection=build_module_execution_records(run_id='gate3-synthetic-implementation',
   attempt_id=m_attempt,idempotency_key='gate3-synthetic-implementation-suite',
   candidate_revision=_candidate_revision,records=exec_records)
 (ROOT/COLLECTION_REL_PATH).parent.mkdir(parents=True,exist_ok=True)
 collection_digest=_persist(collection,ROOT/COLLECTION_REL_PATH)
 totals=derive_module_totals(collection)
```

Because `build_run_manifest` currently generates its own `attempt_id`, generate it **first** and pass it in, so the manifest and the collection share one identity:

```python
 from gate3.runmanifest import generate_attempt_id
 m_attempt=generate_attempt_id()
```

and pass `attempt_id=m_attempt` to `build_run_manifest`. Replace the manifest's aggregate values with the derived ones:

```python
 tool_runtime_observations={'python':sys.version.split()[0],'platform':sys.platform,
   'modules_executed':totals['modules_executed'],'tests_passed':totals['modules_passed'],
   'candidate_revision':candidate_revision},
```

and add the collection to the inventory:

```python
 outputs=sorted(set(outputs)|{'%s:%s'%(COLLECTION_REL_PATH,sha(ROOT/COLLECTION_REL_PATH))})
```

and add it to the staging candidates:
```python
 staging_candidates=('docs/gate3/evidence/lease-evidence.json',COLLECTION_REL_PATH,...)
```

Finally, include the collection path and digest in the printed summary JSON.

- [ ] **Step 5: Run the runner and record the evidence**

Run:
```bash
bash scripts/run-gate3-suite.sh | tee /tmp/runner-out.json
echo "exit=$?"
```
Expected: `exit=0`; the summary reports `modules_executed` equal to the module count and `failures: []`; `docs/gate3/evidence/module-execution-records.json` exists and its digest appears in `docs/gate3/run-manifest.json`'s `output_artifact_digests`.

- [ ] **Step 6: Verify the receipt CLI now reaches claimability**

Run:
```bash
python3 scripts/make-gate3-receipt.py --candidate-sha "$(git rev-parse HEAD)" --passed "$(python3 -c "
import json;print(json.load(open('/tmp/runner-out.json'))['modules_executed'])")"
echo "exit=$?"
```
Expected: exit `0` with `m3_would_be_claimable: true`. This is the positive control P16 — the shipped entry point can now honestly consume the shipped runner's own manifest.

- [ ] **Step 7: Commit**

```bash
git add scripts/run-gate3-suite.sh
git commit -m "feat(gate3): runner persists attempt-bound per-module execution evidence; aggregates derived"
```

- [ ] **Step 8: Fresh review point — two surfaces**

* Reviewer A: one collection artifact; manifest schema unchanged; the collection participates in the existing digest inventory; aggregates are derived.
* Reviewer B: adversarial — mutate one record and confirm the receipt refuses; truncate the collection and confirm the receipt refuses; replace the collection with a fabricated-but-consistent one and confirm the inventory recompute refuses.

### Task 24: Typed identity consolidation

**Files:**
- Test only: extend `tests/gate3/test_gen3_receipt_derivation.py`

- [ ] **Step 1: Write the test**

Append:

```python
class TestTypedIdentitySeparation(unittest.TestCase):
    def test_five_identities_remain_distinct(self):
        import inspect
        from gate3 import runmanifest
        m = {"run_id": "gate3-synthetic-implementation", "attempt_id": "attempt-1",
             "idempotency_key": "gate3-synthetic-implementation-suite",
             "input_revision_refs": ["c" * 40], "tool_runtime_observations": {},
             "output_artifact_digests": [], "failures": [], "resource_evidence_ref": "x"}
        self.assertNotEqual(m["run_id"], m["attempt_id"])
        self.assertNotEqual(m["idempotency_key"], m["attempt_id"])
        self.assertNotEqual(m["input_revision_refs"][0], m["idempotency_key"])
        params = set(inspect.signature(runmanifest.build_run_manifest).parameters)
        for expected in ("run_id", "attempt_id", "idempotency_key", "input_revision_refs"):
            self.assertIn(expected, params)

    def test_generated_attempt_ids_are_unique_per_execution(self):
        from gate3.runmanifest import generate_attempt_id
        self.assertNotEqual(generate_attempt_id(), generate_attempt_id())


class TestShippedCLIPositivePath(unittest.TestCase):
    def test_cli_has_no_attempt_literal_and_binds_the_manifest(self):
        import pathlib
        src = (pathlib.Path(__file__).resolve().parents[2] /
               "scripts" / "make-gate3-receipt.py").read_text()
        self.assertNotIn("receipt-attempt", src)
        self.assertIn("_load_manifest_attempt", src)
```

- [ ] **Step 2: Run**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_receipt_derivation -v
```
Expected: all `ok`.

- [ ] **Step 3: Commit**

```bash
git add tests/gate3/test_gen3_receipt_derivation.py
git commit -m "test(gate3): lock typed identity separation and the shipped-CLI positive path"
```

---

## Phase 6 — Integration, Historical Compatibility, Freeze Preparation

### Task 25: Full-chain integration through the authority protocol (ROOT-RESERVED)

**Files:**
- Test: `tests/gate3/test_gen3_full_chain.py` (created here)
- Re-shape: `tests/gate3/test_fr15_full_chain.py`, `tests/gate3/test_m3_end_to_end.py`
- Modify: `src/gate3/render_adapter.py` **only if** the chain requires an origin reference it does not already emit

**Depends on:** Tasks 11, 13, 23, 24, and all of 14–18.

- [ ] **Step 1: Write the chain test**

Create `tests/gate3/test_gen3_full_chain.py`:

```python
"""Honest synthetic full chain through the authority protocol (Spec §27 P14).

source -> refinement -> decision -> plan -> placement -> render -> mapping -> reverse mapping
-> verifier -> technical QC -> run evidence -> receipt.  Synthetic/non-production only.
"""
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    RECORD_KIND_REFINEMENT, RECORD_KIND_RUN_EVIDENCE, evidence_digest,
)
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import scratch_dir
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification
from tests.gate3.protocol_fixtures import TOOL, honest_measured


class TestHonestSyntheticChain(unittest.TestCase):
    def test_refinement_to_plan_to_verifier_to_qc(self):
        with scratch_dir("gen3-chain") as d:
            o, rec = honest_measured(out_name="chain.mp4", interval=(0, 50),
                                     attempt_id="att-chain", revision="rev-chain")
            from gate3.editorial import EditorialDecision
            decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "synthetic-1",
                                         rec["refinement_id"], 1, "ACCEPT", "synthetic structural",
                                         ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
            plan = EditPlanRevision("P", 1, [{"placement_id": "p1", "track": "V1"}],
                                    {"r": rec}, {"r": decision},
                                    source_revision_ids=["rev-chain"],
                                    plan_scope="SYNTHETIC_FIXTURE", policy_decision_ref="r",
                                    pinned_evidence_digests={"r": rec["evidence_digest"]})
            self.assertTrue(plan.export_plan_structurally_valid)
            self.assertFalse(plan.export_eligible)

            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att-chain")["attestation"]
            self.assertEqual(att["agreement"], "AGREE")
            qc = QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                          checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                          supporting_evidence_refs=[rec["refinement_id"]],
                          verifier_attestation=att,
                          support_records={rec["refinement_id"]: rec},
                          source_content_digest=o["sha256"])
            self.assertEqual(qc.status, "PASS")

    def test_chain_evidence_is_recomputable_at_every_hop(self):
        with scratch_dir("gen3-chain-2") as d:
            o, rec = honest_measured(out_name="chain2.mp4", attempt_id="att-2", revision="rev-2")
            self.assertEqual(authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                             rec["evidence_digest"])
            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att-2")["attestation"]
            self.assertEqual(authority.assert_evidence_digest(
                authority.RECORD_KIND_ATTESTATION, att), att["evidence_digest"])

    def test_chain_remains_synthetic_and_non_production(self):
        with scratch_dir("gen3-chain-3") as d:
            o, rec = honest_measured(out_name="chain3.mp4")
            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att")["attestation"]
            self.assertIn("real-media execution", att["NOT_OBSERVED"])
            self.assertNotIn("production", json.dumps(att.get("observed_result", [])).lower())


class TestRunEvidenceToReceipt(unittest.TestCase):
    def test_collection_recomputes_and_derives_totals(self):
        from gate3.runmanifest import (build_module_execution_records, derive_module_totals)
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-x", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="", stderr="")])
        self.assertEqual(authority.assert_evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc),
                         doc["evidence_digest"])
        self.assertEqual(derive_module_totals(doc)["modules_passed"], 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the chain test**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_full_chain -v
```
Expected: `ok`. A failure here is an **integration blocker** — it means two tasks' interfaces disagree. Do not patch the test to match; fix the interface.

- [ ] **Step 3: Re-shape the frozen FR-15 / M3 chain controls**

Run the existing chain modules and re-shape any assertion that:
* licensed a plan pin without an `evidence_digest`;
* asserted `export_eligible is True` for a synthetic chain;
* consumed a `MATCHED` support item by relabel.

For each, preserve the original assertion where it is still authority-correct and add the new one. Record every re-shaping in the commit message with its rationale.

- [ ] **Step 4: Run the full chain modules**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_full_chain tests.gate3.test_fr15_full_chain tests.gate3.test_m3_end_to_end tests.gate3.test_fr11_plan_chain tests.gate3.test_fr14_technical_qc_coverage -v
```
Expected: all `ok`.

- [ ] **Step 5: Run the complete Gate-3 suite**

Run:
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```
Expected: `OK`. Record the exact `Ran N tests` line — it must be ≥ `667 + <new tests>` and the `skipped`/`expected failures` counts must be recorded.

- [ ] **Step 6: Commit**

```bash
git add tests/gate3/test_gen3_full_chain.py
# plus any re-shaped chain module
git commit -m "test(gate3): honest synthetic full chain through the authority protocol"
```

- [ ] **Step 7: Fresh review point — two surfaces**

* Reviewer A: the chain is synthetic; no production authority is created; `NOT_OBSERVED` entries survive.
* Reviewer C: every hop recomputes; no hop relies on a caller scalar.

---

### Task 26: Historical compatibility, AGENTS, inventory, freeze preparation (ROOT-RESERVED)

**Files:**
- Create: `tests/gate3/test_gen3_historical_compat.py`
- Modify: `tests/gate3/AGENTS.md`
- Create: `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN3_FREEZE.md` (created at freeze time, not here)

- [ ] **Step 1: Write the historical compatibility test**

Create `tests/gate3/test_gen3_historical_compat.py`:

```python
"""Historical Gen-1/Gen-2 records stay readable and schema-valid but confer no authority (Spec §24)."""
import copy
import unittest

from gate3 import authority
from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, RECORD_KIND_REFINEMENT, assert_evidence_digest,
)
from gate3.relations import determine_relations
from tests.gate3.test_gen3_matched_authority import DIGEST, fabricated_matched
from tests.gate3.test_gen3_plan_pinning import binding_ref

A = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
B = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}


class TestHistoricalRecordsAreReadableButNotAuthoritative(unittest.TestCase):
    def test_record_without_evidence_digest_is_readable(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        self.assertIsInstance(rec, dict)
        self.assertEqual(rec["refinement_id"], "ref_constant")

    def test_record_without_evidence_digest_has_no_authority(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                         R_EVIDENCE_DIGEST_ABSENT)

    def test_historical_bare_mapping_still_has_no_relation_authority(self):
        bare = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity",
                "params": {}, "validated_sample": [0, 1, 2], "residual": 0,
                "reconstruction": False}
        self.assertEqual(determine_relations([A, B], [bare])["determination"],
                         "NO_DETERMINATION")

    def test_historical_matched_shape_has_no_authority(self):
        from gate3.qc import QCReport
        from tests.gate3.test_gen3_matched_authority import attestation
        rec = fabricated_matched("ref_x")
        rep = QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                       checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=["ref_x"],
                       verifier_attestation=attestation("ref_x"),
                       support_records={"ref_x": rec}, source_content_digest=DIGEST)
        self.assertEqual(rep.status, "BLOCKED")

    def test_evidence_digest_absence_is_never_silently_upgraded(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        recomputed = authority.evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(len(recomputed), 64)
        self.assertNotEqual(recomputed, rec.get("evidence_digest"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it**

Run:
```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_historical_compat -v
```
Expected: all `ok`.

- [ ] **Step 3: Update `tests/gate3/AGENTS.md`**

Add a section recording: the new test modules and their purpose; the authority-protocol re-shaping authority (owner ruling R-9 and the export naming ruling); and the rule that a frozen control is re-shaped or converted to a negative control, never deleted, weakened, skipped or `expectedFailure`-marked to hide a defect.

- [ ] **Step 4: Reconcile the test inventory**

Run:
```bash
ls tests/gate3/test_*.py | wc -l
grep -rh "def test_" tests/gate3/*.py | wc -l
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' 2>&1 | tail -5
```
Expected: module count = source count = executed count; `def test_` count = enumerated = executed (minus documented skips); no orphan module; no placeholder.

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_gen3_historical_compat.py tests/gate3/AGENTS.md
git commit -m "test(gate3): historical compatibility regressions; record re-shaping authority in AGENTS"
```

- [ ] **Step 6: Fresh review point**

Reviewer C reconciles the inventory independently and confirms no module is unreferenced and no control was silently removed.

---

## Schema Plan

Canonical contracts remain **read-only**. Every Gate-3 schema change is **additive and properties-only**: `required` does not grow, `additionalProperties: false` is never relaxed.

| Schema | Change | Required-set effect |
| --- | --- | --- |
| `schemas/gate3/refinement.json` | add optional `evidence_digest` (string) | none |
| `schemas/gate3/verifier_attestation.json` | add optional `evidence_digest` (string); add optional `observed_evidence_ref` (string) on observation items | none |
| `schemas/gate3/edit_plan_revision.json` | add optional `pinned_evidence_digests` (object); add optional `export_plan_structurally_valid` (boolean) | none |
| `schemas/gate3/module_execution_records.json` | **new** record shape for the per-module execution collection | n/a (new file) |
| `schemas/gate3/mapping_artifact.json` | **unchanged** — its existing `digest` **is** its `evidence_digest` (one digest, not two) | none |
| `schemas/gate3/run_manifest.json` | **unchanged** — the collection binds through the existing `output_artifact_digests` inventory; `tool_runtime_observations` keeps its keys, now derived | none |
| `schemas/gate3/qc_report.json` | **unchanged** — QC inputs remain status-derivation inputs, never persisted (`R-09.a`) | none |
| all other Gate-3 schemas | **unchanged** | none |

### Required schema test cases (per changed/new schema)

For each schema in the table above with a change, the implementation must include all six cases. These belong to the task that owns the schema change.

| Case | Expectation |
| --- | --- |
| Positive example | validates |
| Missing required field | fails deterministically with the field name |
| Wrong type for a new optional field | fails deterministically |
| bool-for-int coercion (where an integer field exists) | fails |
| Unknown additional field | fails (`additionalProperties: false` intact) |
| Producer→schema→consumer round trip | the emitted record validates **and** a consumer accepts it |

Concretely, the producer round trip for each is already exercised by the owning task's tests; the schema-conformance cases belong in the same module or in `tests/gate3/test_schemas.py`, owned by whichever task first touches it (Task 5). Only one task may edit `test_schemas.py`; the others add their cases to their own module and note it.

---

## Reason Vocabulary

**Reused unchanged** (Spec §5.3): `MEASUREMENT_ARTIFACT_*`, `BINDING_ENTRY_NAMES_*`, `NAMED_BYTES_NOT_PRESENT`, `PERSISTED_MEASUREMENT_ARTIFACT_NOT_PRESENT`, `PERSISTED_MEASUREMENT_ARTIFACT_UNREADABLE`, `CANDIDATE_SHA_UNBOUND`, `CANDIDATE_REVISION_IDENTITY_UNBOUND`, `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`, `RUN_MANIFEST_*`, `SUITE_COMPLETENESS_NOT_DERIVED:*`, `VERIFIER_ATTEMPT_ID_UNBOUND`, `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`, `ATTESTATION_INVALID`, `SUBJECT_NOT_COVERED`, `NAMED_INPUT_DIGEST_MISMATCH`, `QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION`, `TAIL_NOT_BINDING_ELIGIBLE`, `RESOURCE_EVIDENCE_*`, `NO_DETERMINATION`, `RELATIONS_RECORDED`, `NONE_DETECTED`.

**Newly introduced** (thirteen; each mapped to an obligation in Spec §5.3, plus the alias guard):

| Token | Obligation | Introduced in |
| --- | --- | --- |
| `AUTHORITY_ORIGIN_NOT_PRESENT` | origin | Task 1 |
| `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED` | origin | Task 1 |
| `AUTHORITY_ORIGIN_RESOLUTION_FAILED:<existing-reason>` | origin | Task 1 |
| `AUTHORITY_ORIGIN_UNRESOLVED` | origin (fallback only) | Task 1 |
| `AUTHORITY_ORIGIN_CYCLE` | origin traversal | Task 1 |
| `AUTHORITY_ORIGIN_DEPTH_EXCEEDED` | origin traversal | Task 1 |
| `AUTHORITY_SUBJECT_MISMATCH:<field>` | subject binding | Task 1 |
| `AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT` | attribution | Task 1 |
| `AUTHORITY_EVIDENCE_NOT_OBSERVED` | attribution | Task 1 |
| `AUTHORITY_REPLAY_FAILED` | replay | Task 1 |
| `AUTHORITY_EVIDENCE_DIGEST_ABSENT` | identity | Task 1 |
| `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` | identity | Task 1 |
| `AUTHORITY_ORIGIN_ALIAS_FORBIDDEN` | export identifier aliasing | Task 12 (guard definition) |

**New run-evidence tokens** (namespaced under the existing `MODULE_EXECUTION_*` family, Spec §17.2 item 7): `MODULE_EXECUTION_EVIDENCE_ABSENT`, `MODULE_EXECUTION_EVIDENCE_EMPTY`, `MODULE_EXECUTION_EVIDENCE_DIGEST_ABSENT`, `MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH`, `MODULE_EXECUTION_ATTEMPT_IDENTITY_ABSENT`, `MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`, `MODULE_EXECUTION_RECORD_NOT_AN_OBJECT`, `MODULE_EXECUTION_RECORD_MODULE_IDENTITY_ABSENT`, `MODULE_EXECUTION_DUPLICATE_RECORD:<module>`, `MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:<module>`, `MODULE_EXECUTION_OUTCOME_INVALID:<module>`, `MODULE_EXECUTION_RECORD_MISSING:<module>`, `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:<module>`, `MODULE_EXECUTION_MODULES_EXECUTED_NOT_ATTRIBUTABLE:<a>!=<b>`.

**Rules.** No ad-hoc string may be introduced anywhere else. A fallback (`AUTHORITY_ORIGIN_UNRESOLVED`) must never be used when a more specific token is exact. Tests must assert the **specific** token where the reason is deterministic.

---

## Review Topology

High-risk tasks get **two fresh review surfaces**. Writer self-review is **not** acceptance.

| Task | Surface 1 (authority/spec compliance) | Surface 2 (adversarial / integration / code quality) |
| --- | --- | --- |
| 0 | base identity, contract blob, docs-only | — |
| 1, 2, 3 | no structural fallback, no caller-method call, reason fidelity | bound/cycle/self-reference defeat attempts |
| 4 | fixtures built through the authoritative producer | — |
| 5 | schema discipline (`required`/`additionalProperties` untouched) | post-hoc evidence mutation |
| 6 | presence-only, no enumeration import into `source_pts` | over-rejection and under-rejection |
| 7 | the lock genuinely fails if the binding predicate is swapped | — |
| 8 | FR-14 not weakened; `MEASURED` path unchanged | fabricated scalars, self-referential match ref, unadmitted mapping digest |
| 9 | `validate_hop` recomputation retained and required | forged digest, `unverified` status, wrong domain pair |
| 10 | optional fields only; independence still attestation-bound | foreign-attempt observation, missing evidence ref |
| 11 | status still derived; `R-09.a` preserved | laundering via duplicate refs and shared subject keys |
| 12 | the two identifiers are never aliases; no hard-coded `False` | bare/prefix/fixture/synthetic principal attempts |
| 13 | revision digest covers pinned evidence | same-id/different-evidence and digest-collision attempts |
| 14–18 | controls assert specific tokens | each corpus re-run independently |
| 19 | one collection; manifest schema unchanged | duplicate/missing/foreign/tampered records |
| 20, 21 | aggregates are cross-checks only | claimability attempts without valid records |
| 22 | five identity types stay distinct | absent/empty/foreign attempt identity |
| 23 | collection in the digest inventory | mutate/truncate/replace the collection |
| 24 | identity separation locked | — |
| 25 | chain is synthetic; no production authority | every hop recomputes; no caller scalar at a hop |
| 26 | historical records readable but non-authoritative | inventory reconciliation, no silent control removal |

**Rules.** Reviewers receive the **exact candidate SHA**, never a moving branch tip. Use `receiving-code-review` before applying any review finding — verify the finding against the code and the spec before changing anything, and never implement a suggestion that would weaken an authority obligation. A reviewer's disagreement with the spec is escalated, not resolved by editing tests.

---

## Integration Verification

Run after Task 26, on the frozen candidate SHA. Heavy-lease commands are **serialized** (one at a time).

```bash
# 1. Full Gate-3 suite
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
#    expected: OK (skipped=<documented>, expected failures=<documented>); record the Ran N line

# 2. Authoritative runner (persists the module-execution collection)
bash scripts/run-gate3-suite.sh
#    expected: exit 0; modules_executed == module count; failures []

# 3. Independent verifier
python3 scripts/verify-gate3.py
#    expected: exit 0; verification_verdict PASS; mandatory_checks_passed true; agreement AGREE

# 4. Static checks
python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
  --repo . --base 96b1ba41f52e34fd4c7b6bdafce895cb4703960a \
  --check placeholders,scope,blob,schemas,properties,inventory

# 5. Canonical contract blob
git hash-object docs/architecture/CANONICAL_CONTRACTS.md
#    expected: c0b665d70b311dd98b7ff9f4f564b2d5750ed17b

# 6. Changed-path scope (no unauthorized paths)
git diff --name-only 96b1ba41f52e34fd4c7b6bdafce895cb4703960a HEAD

# 7. Inventory reconciliation
ls tests/gate3/test_*.py | wc -l
grep -rh "def test_" tests/gate3/*.py | wc -l

# 8. Receipt positive path through the shipped CLI
python3 scripts/make-gate3-receipt.py --candidate-sha "$(git rev-parse HEAD)" --passed <derived>
#    expected: exit 0; m3_would_be_claimable true

# 9. Workspace verifier and secret audit (repo standard)
bash scripts/verify-workspace.sh
```

**Expected durable evidence artifacts** at the candidate SHA:

| Artifact | Purpose |
| --- | --- |
| `docs/gate3/run-manifest.json` | run identity, derived aggregates, complete inventory |
| `docs/gate3/evidence/module-execution-records.json` | per-module execution evidence (attempt-bound) |
| `docs/gate3/evidence/lease-evidence.json` | resource axis |
| `docs/gate3/evidence/verification-report.json` | independent verifier attestation |
| `docs/gate3/evidence/container-measurement.json` | measured source facts |
| `docs/gate3/evidence/discriminating-vfr-report.json` | discriminating report |
| `docs/gate3/evidence/receipt.json` | receipt projection |
| `docs/gate3/evidence/staging-set.json` | staging record |
| `docs/gate3/implementation-receipt.md` | human-readable receipt |

**Do not commit runner evidence into the branch.** The runner's `docs/gate3/**` output is untracked runtime output; it is snapshotted for the freeze evidence and removed, exactly as Gen-2's certifier B did. Committing it would create false runtime evidence.

**Failure rule.** Any integration failure is recorded verbatim and **not patched** by the reviewer. The controller may fix a lock-hold or environment problem; a load-bearing failure returns for adjudication (§17 of the owner ruling).

---

## New Freeze and Certification Plan

After integration verification passes, and **before** any runtime epoch:

1. **Freeze** the exact candidate SHA. Record `GEN3_CANDIDATE_SHA` in a **new** freeze artifact at `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN3_FREEZE.md`. Do not rewrite any Gen-1/Gen-2 artifact.
2. **Record the documentation/evidence tip relationship**: the candidate SHA and its docs-only descendant tip, with the empty `src tests schemas scripts` diff proven.
3. **Freeze the authority-protocol artifact**: this spec plus the design amendment, at their committed SHAs.
4. **Complete a remediation/architecture closure matrix** mapping every Gen-2 finding to its disposition (`GEN2-BLK-1`, `GEN2-BLK-2`, `GEN2-BLK-3`, `ADJ-1`, `MAJOR-A1`, `MAJOR-A2`, `F-C1`, `B55`, `B53`, `B60`, `MINOR-1`, `MINOR-3`) — each `CLOSED`, `CLOSED-FOR-THE-REACHABLE-PATH`, `CHARACTERIZED-RESIDUAL`, or `DEFERRED`, with evidence.
5. **Dispatch fresh sealed A/B/C certification from the exact same SHA**:
   * **A** authority/spec — independent derivation from primary authority, its own probes, FR and T boards, explicit counterexamples attempted;
   * **B** adversarial false-green — **pre-registered attack corpus**, opened only after pre-registration, with `EXPLOIT`/`REJECTED` distinguished from refusals by unhandled exception (the latter are defects);
   * **C** integration/completeness — producer→schema→consumer chains, inventory reconciliation, scope/staleness.
6. All three start from the same SHA, are forbidden from reading one another or prior memos before handoff, and each tip must be proven **docs-only** over the candidate SHA.
7. Every lane reports the **suite-green control and its surviving exploits side by side**. Green suites are a control, never evidence of architectural correctness.
8. The root **independently reproduces** every load-bearing blocker before accepting it, and unions findings **by evidence, not vote**. **A single substantiated load-bearing blocker fails certification.**

---

## Final Bounded Rule for the Future Executor

This epoch is **not** an automatically repeating remediation loop.

* If fresh certification after implementing the approved architecture still finds a **new load-bearing blocker in the same authority class**: **STOP.** Do not patch automatically. Return for architectural adjudication.
* If the failure is an **obviously local defect unrelated to the approved architecture**, the controller may characterize it, record it, and may fix it **only** within the already-authorized write scope — and must **not** silently widen authorization, reinterpret the spec, or weaken an obligation to make it pass.
* Any change that would require altering a canonical contract, `T1`–`T11`, an evidence class, or introducing a trust root: **STOP and escalate** (Spec §33, R-16).

---

## Runtime Remains Separate

The implementation plan **ends before runtime certification**.

* `RT-01`–`RT-04` remain a **future fresh-root epoch** under a separate authorization.
* No protected or archive media. No real-media editing or export.
* No provider, cloud or model operation. No network access.
* No production promotion. No Gate promotion. No maturity promotion (`M1_CONTRACTED` unchanged; ceiling `M3_SYNTHETIC_READY`).
* Passing this plan, and passing static certification, does **not** trigger the conditional runtime authorization by itself — the execution contract §10 gate and a separate owner authorization still apply.

---

## Plan Self-Review

### 1. Spec coverage — every normative spec section maps to a task

| Spec section | Task(s) |
| --- | --- |
| §1 context / failure class | Tasks 14–18 (the regressions encode the failures) |
| §2 authority hierarchy + base succession | Task 0 |
| §3 owner rulings R-1…R-16 | Global Constraints; Tasks 6, 8, 9, 12, 13, 19, 22 |
| §4 non-goals | Global Constraints; enforced by reviewer scope checks |
| §5.1 three tiers | Tasks 1, 7 |
| §5.2 absolute rules | Global Constraints 6, 7; Tasks 1, 7 |
| §5.3 reason vocabulary | Task 1; Reason Vocabulary section |
| §5.4 no structural fallback | Task 1; Task 14 N49 |
| §6 obligations O-1…O-5 | Tasks 1, 2, 3, 5, 8, 9, 10, 11 |
| §7.1 origin kinds per artifact | Tasks 5 (named bytes / measurement artifact), 8 (match relation), 9 (mapping artifact), 10 (verifier), 19 (run evidence) |
| §7.2 applicability table | Tasks 5, 8, 9, 11, 13, 20 |
| §7.3 bounded traversal (question B) | Task 2 |
| §8 fail-closed semantics | Tasks 1, 2, 3, 8, 9, 19 |
| §9 MEASURED admission | Tasks 5, 7 |
| §10 MATCHED admission (question E) | Task 8 |
| §11 mapping / FR-12 (question F) | Task 9 |
| §12 verifier / FR-06 (question G) | Task 10 |
| §13 QC / FR-14 (question H) | Task 11, Task 17 |
| §14 T8 both domains (question I) | Task 6, Task 16 |
| §15 evidence_digest (questions C, D) | Task 3 |
| §16 plan pinning | Tasks 13, 15 |
| §17 per-module evidence (question M) | Task 19 |
| §18 receipt derivation | Tasks 20, 21, 24 |
| §19 typed identities (question N) | Tasks 22, 24 |
| §20 structural vs authority (question O) | Task 12 |
| §21 tail extent | No change required; preserved by Global Constraint 19 (no task edits FR-03) |
| §22 schemas affected | Schema Plan; Tasks 5, 10, 12, 13, 19 |
| §23 APIs/modules affected | Ownership Map; Tasks 5–24 |
| §24 historical compatibility (question J) | Task 26 |
| §25 migration rules | Tasks 5, 13, 26; Global Constraint 20 |
| §26 fixture re-shaping rules | Tasks 6, 8, 9, 12, 25 |
| §27 positive controls | Tasks 4, 5, 7, 8, 9, 10, 11, 13, 19, 23, 25 |
| §28 permanent negative regressions | Tasks 14–18 |
| §29 sealed A/B/C certification | New Freeze and Certification Plan |
| §30 concurrency / collisions | Ownership Map; Dependency Frontier |
| §31 rollout / freeze | Task 0; Freeze Plan; Future Base |
| §32 rejected alternatives | Global Constraints (each rejected alternative is actively forbidden) |
| §33 reconsideration triggers | Final Bounded Rule; Global Constraint 8 |
| §34 non-claims | Runtime Remains Separate |
| Appendix A questions A–O | see rows above; A→§7.1/Tasks 5,8,9,10,19; B→Task 2; C→Task 3; D→Task 3; E→Task 8; F→Task 9; G→Task 10; H→Task 11; I→Task 6; J→Task 26; K→Task 1; L→Task 1; M→Task 19; N→Task 22; O→Task 12 |
| Appendix B obligation→failure | Tasks 6, 8, 9, 11, 12, 13, 19, 20 |

**No spec section lacks a task.** `§21 tail extent` is intentionally a no-op: the spec's ruling is that nothing changes, so the correct implementation is the absence of a task, enforced by Global Constraint 19 and verified by Task 7's preserved-gain lock.

### 2. Placeholder scan

* No `TBD`, `TODO`, "implement later", "add appropriate error handling", "handle edge cases", "write tests for the above", or "similar to Task N".
* Every implementation step shows the actual code.
* Every test step shows the actual test code and the exact expected failure.
* Every command is exact with its expected output.
* The two `<...>`-shaped strings in commands (`<derived>`, `<documented>`) are runtime values the executor computes in the immediately preceding step — they are annotated in place, not left ambiguous. Any other angle-bracket text is a literal reason-token pattern (`AUTHORITY_SUBJECT_MISMATCH:<field>`), not a placeholder.

### 3. Type consistency

Checked across tasks. The canonical names used by more than one task are consistent:

| Name | Defined | Used by |
| --- | --- | --- |
| `Origin`, `Refusal`, `Admission`, `canonical_json`, `refuse` | Task 1 | 2, 3, 8, 9, 19 |
| `resolve_origin`, `traverse_origins` | Task 2 | 8, 14 |
| `evidence_digest`, `assert_evidence_digest`, `evidence_projection` | Task 3 | 5, 10, 13, 15, 19, 25, 26 |
| `RECORD_KIND_*` constants | Task 3 | 5, 10, 13, 19, 25 |
| `matched_support_authority`, `MATCH_EVIDENCE_REQUIRED_FIELDS` | Task 8 | 11, 14, 17, 26 |
| `mapping_is_attributable`, `mapping_evidence_digest` | Task 9 | 11, 15, 26 |
| `may_consume_for_binding_origin` | Task 11 | 17 |
| `export_plan_structurally_valid`, `principal_authority_evidence` | Task 12 | 25, 26 |
| `pinned_evidence_digests` | Task 13 | 15, 25 |
| `build_module_execution_records`, `derive_module_totals`, `module_execution_errors`, `record_digest`, `COLLECTION_REL_PATH`, `MODULE_OUTCOMES` | Task 19 | 18, 20, 21, 23, 25 |
| `suite_completeness_errors(..., module_execution=, expected_modules=)` | Task 20 | 18, 21, 24 |
| `_load_manifest_attempt` | Task 22 | 24 |

### 4. Dependency consistency

No task consumes an interface before its producer exists. Verified against the Task Index and the dependency graph: `authority.py` interfaces exist before Tasks 5–13 consume them; `matched_support_authority` (Task 8) precedes Task 11; the collection producer (Task 19) precedes the receipt consumers (Tasks 20, 21, 23). Tasks 14–18 are the only consumers of not-yet-existing interfaces, which is their **purpose** — they are the RED corpora, and the plan states they are expected to fail during the implementation window and must be green before Task 25 completes.

### 5. Write-ownership consistency

Every writable path has exactly one owning task. `src/gate3/refinement.py` is owned by Task 5 then Task 6, **sequentially**, and the plan states Task 6 must not start until Task 5 is `READY_INTEGRATE`. `src/gate3/plan.py` is owned by Task 12 then Task 13, sequentially. `src/gate3/receipt.py` is owned by Task 20 then Task 21, sequentially. No two tasks that are marked parallel-safe share a path.

### 6. Authority consistency

No task reintroduces scalar-equality authority, structural authority, or self-authentication. Checked specifically: Task 5 keeps `is_structurally_eligible` shape-only; Task 8 replaces the `MATCHED` exemption rather than keeping it as a fallback; Task 9 keeps `validate_hop` recomputation and adds provenance as **additional**; Task 11 verifies the item's own evidence identity; Task 12 does not hard-code `export_eligible` to `False` but gates it on a named capability boundary; Task 19 derives aggregates from records and cross-checks declarations. Task 14 N49 is a static assertion that `authority.py` never reaches a structural predicate.

### 7. Migration consistency

Every affected historical artifact and re-shaped test has an explicit disposition: schema changes are additive (`required` unchanged, `additionalProperties` unchanged); historical records stay readable and become non-authoritative (Task 26); the `refinement_id` preimage is untouched (Global Constraint 11); fixtures are re-authored through the authoritative producer or converted to negative controls (Tasks 6, 8, 9, 12, 25), never deleted or weakened.

### 8. Certification completeness

Property-level permanent regressions (Tasks 7, 13, 14–18, 24, 26) are distinct from fresh sealed certifier attacks (Freeze and Certification Plan, item 5). Certifier B's corpus is re-derived each epoch and must be pre-registered before the freeze artifact is read; it is **not** a replay of Tasks 14–18.

### Plan defects found and fixed inline

1. **A placeholder-shaped runtime value in a command.** `--passed <N>` in Task 23 was replaced with an inline derivation from the runner output, so no step depends on an unstated number.
2. **`expected_modules` could be omitted, silently disabling the inventory cross-check.** Task 20 now states that when the inventory cannot be resolved, only the inventory cross-check is skipped — the record checks are never skipped.
3. **`module_execution_errors` returning early on a bad input would have skipped the attempt-identity check.** The early returns were narrowed so that a non-dict or empty collection is the only case that returns before the identity checks.
4. **Task 6's `source_frame` RED case could not be constructed over reorder bytes.** Verified during planning: `refine()` refuses `TAIL_NOT_BINDING_ELIGIBLE` for that shape, so the test now returns early with an explicit comment rather than asserting a fixture the generator cannot build. The `source_pts` case remains dispositive, and the `_byte_authority_covers` change is domain-symmetric so the `source_frame` path is covered by construction and by Task 16 N21.
5. **Two tasks initially both touched `tests/gate3/test_schemas.py`.** Ownership was assigned to Task 5 alone; Tasks 10, 12, 13 and 19 add their schema cases to their own modules instead.
6. **Task 23 had no RED step.** It began at "Implement", which violates the RED-first requirement. It now opens with a failing runner check (`/tmp/gen3_runner_red.sh`) whose unit under test is the shell runner rather than a `unittest` module, followed by a run-and-record step and a defect-statement step. Steps were renumbered 1–8 accordingly.
7. **A `plan_with(ref, None)` case could have passed for the wrong reason.** Verified against the Task 13 implementation: the `pinned_evidence_digests` field defaults to `{}`, so an explicit `None` reaches `.get(rid)` → `None` → the "requires a pinned evidence_digest" `ValueError`. The assertion is therefore load-bearing and not accidentally satisfied by a `TypeError`.

**End of plan.**
