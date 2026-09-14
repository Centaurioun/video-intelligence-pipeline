# Gate-3 evidence-integrity closure — ledger

**Run id:** `run-20260914-gate3-evidence-integrity-closure`
**Gate:** GATE 3 — EDITING / QC
**Status:** **REPAIR IN PROGRESS — NOT FROZEN, NOT CERTIFIED**
**Starting HEAD:** `db44e940c8cb1bc2e7617671290caa3328f036f4`
**Failed certified predecessor:** `b6524a6a3726d753bc82680543895e6c0250f858` / plan blob
`f48d73a08cc283baa7c75b3311f4fc541f5d797f`
**Gate-3 maturity:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

## Why this run did NOT freeze

The owner's freeze rule (section 14) requires **BOTH** the normal system rehearsal **and** the
adversarial acceptance matrix to be GREEN. At the point this ledger was written:

- **NORMAL SYSTEM REHEARSAL: GREEN** (38/38 modules; M2 rc=0; runner rc=0 with `failures=[]` and
  `modules_executed=38`; receipt rc=0; all durable artifacts present).
- **ADVERSARIAL ACCEPTANCE MATRIX: 1 RED** — case **F (fabricated tail)** still binds.

Accordingly the plan was **not** committed as a frozen certification candidate, **no**
`G3_EVIDENCE_CLOSURE_CERTIFICATION_SHA` was bound, **no** certification wave was launched, and
`G3_PLAN_EXECUTION_SHA` is **NOT BOUND**. The verified repairs below are committed as work in
progress.

---

## 1. Starting authority (verified, not assumed)

| Check | Result |
| --- | --- |
| local HEAD == remote | **YES** — `db44e940…` |
| `b6524a6a…`, `1dac6418…` | both ancestors |
| Plan blob at start | `f48d73a08cc283baa7c75b3311f4fc541f5d797f` |
| `origin/main` | `d7ad5a66dec14524de330384fba981b90d62e069` |
| Canonical contract / design / proposal blobs | `c0b665d7…` / `0e2a5a2b…` / `351a03d8…` — all unchanged |
| `src/gate3`, `tests/gate3`, `schemas/gate3` | all absent |
| Concurrent writer / lease lock | none |

---

## 2. Blocker dispositions — all three repaired and verified by execution

### B1 — stale-revision cross-binding: **FIXED**

`parse_iso_bmff_timing` already measured `source_bytes_sha256`; nothing compared it to the subject's
declared digest. The verifier now requires **both** endpoint membership **and** source-byte identity:
`_re_derive` returns `source_bytes_match = (refinement["source_content_digest"] == measured digest)`,
and `agreement` is AGREE only when both hold. `verify_verifier_report` binds the attestation to the
digest **derived from the persisted measurement**, never to a caller scalar.

Task 33's tautological test was replaced with a **real end-to-end negative**: two revisions with
identical PTS but different bytes, refine A, verify against B.

**Adversarial case A (executed):** `A_same_pts_different_bytes = true`,
`A_stale_revision_agreement = "DISAGREE"`, `A_receipt_claimable = false`. **FAIL-CLOSED.**

### B2 — verifier self-checks inert: **FIXED**

Two defects, both repaired.

1. `_check_gate_ownership` substring-scanned `src/gate3/*.py` **including its own source**, so it could
   never PASS. A single shared Gate-3-local helper, `src/gate3/gate_guard.py`
   (`find_forbidden_gate_imports`), now performs AST import analysis and is used by **both** the Task-29
   contract test and the Task-30 verifier — one implementation, not two subtly different ones. The
   forbidden literals were **not** obfuscated.
2. The receipt never inspected `report["checks"]`. `run_verification` now emits every check with an
   explicit `result`, exposes `mandatory_checks_passed`, and `verify_verifier_report` rejects any
   report with a missing or non-PASS mandatory check (`canonical_contract_blob_unchanged`,
   `gate3_does_not_import_other_gates`, `independent_re_derivation`).

**Adversarial case B (executed):** injecting `result: "FAIL"` into the ownership check gives
`B_mandatory_passed = false` and `B_receipt_claimable = false`. The FAIL propagates all the way to
non-claimability. **FAIL-CLOSED.**

### B3 — durable manifest under-reported failures: **FIXED**

The manifest was persisted **before** the ceiling checks and phase C. The runner now runs phases A/B/C
and every ceiling check first, accumulates all failures, and writes the durable A.12 manifest **once**,
afterwards, from the same accumulated set that determines the exit status. Phase C is now included in
the executed count (`modules_executed = 38`, closing M-4).

---

## 3. Material dispositions

| # | Finding | Disposition |
| --- | --- | --- |
| **R1** | Appendix D's F1–F19 table orphaned by the inserted paragraph | **FIXED** — the paragraph moved after the table; a structural table parse now shows ONE contiguous run of 21 rows (header + separator + F1–F19), zero orphans. A **table validator was added to the harness** alongside the fence validator |
| **R2** | Task 37 Step 4 claimed 10 tests, module defines 12 | **FIXED** — states 12 |
| **M-1** | Task 38 Step 2 claimed an impossible GREEN | **FIXED** — now states the honest, reachable `FileNotFoundError: 'scripts/run-gate3-suite.sh'` (created by Step 3) |
| **M-3** | Task 9's quoted RED named the wrong symbol | **FIXED** — now names `DISCONTINUITY_GAP_MULTIPLE`, the first missing binding |
| **M-4** | `modules_executed` reported 37 while 38 ran | **FIXED** — phase C is appended; runner reports 38 |
| **M1/M3** | `refine()` emitted A.3-invalid records as binding-eligible (`stream_index=-1`, `tool_identity=None`) | **FIXED** — `refine()` blocks `STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` and `TOOL_IDENTITY_REQUIRED`; negative tests added |
| **M5** | T9 detector used the global mean, hiding real gaps on short sequences | **FIXED** — the reference is now the **median** of the interval's deltas (robust to the outlier's magnitude) and the tick filter is **inclusive** of `end_ticks`. Adversarial case H: CFR false, VFR true, VFR not split, gap6/gap7 detected, **short 500-tick gap detected** |
| **M6** | `NO_DISCRIMINATING_VFR` was a constant | **FIXED** — the production script now generates **both** a CFR control and the non-uniform fixture, compares their measured verdicts (`control_vfr == "false" and fixture_vfr == "true"`), and persists `discriminating-vfr.json`. Adversarial run shows `control_vfr: "false"`, `discriminating_fixture_vfr: "true"` |
| **M7** | A.12 digest fields were module labels/literals | **FIXED** — `output_artifact_digests` are real SHA-256 content digests of every source/test/schema file; `profile_config_digests` are the real schema digests; `idempotency_key`/`attempt_id`/`input_revision_refs` derive from the plan digest |
| **M8** | Ingress could ADMIT an A.1-invalid record (unknown upstream keys leaked) | **FIXED** — the normalized record is built from the A.1-admitted key set only; every other upstream key is preserved verbatim in `original_claim`. Adversarial case G: `G_unknown_leaked = false`, `G_raw_preserved = true` |
| **M10** | A.8/A.9 producers did not enforce their own vocabularies | **FIXED** — `MappingArtifact` enforces a module-level `METHOD_TOKENS`, integer `validated_sample` items and an integer-or-None `residual`; `QCReport` enforces each check's `result`, canonical `evidence_class`, and rejects extra check keys |
| **M11** | Runner created a repo-root `.gate3-artifacts/` outside the authorized paths | **FIXED** — the default watched root is now `tempfile.gettempdir()/gate3-synthetic-artifacts`, outside the repository |
| **F1** | Appendix C's producer→consumer row contradicted the bodies on six counts while marked PASS | **FIXED** — recomputed **mechanically** from the final task bodies and restated |
| **M4** | A caller-manufactured tail dict can create a binding endpoint | **NOT FIXED — see section 5** |
| **M9** | A.2/A.4/A.6 have no runtime producer projection; A.13 binds only 5/12 schemas | **NOT FIXED — see section 5** |

### F2 — correction of the previous run's false causal claim

The closed `EXECUTION_LEDGER.md` asserted that evidence forgery "is defeated at the receipt boundary
because the receipt accepts paths, not objects." **That statement is false and is corrected here.**
Path indirection does **not** defeat forgery: the only cross-check compares two files an attacker who
can author the evidence directory controls. The certification's own executed forgery (three
attacker-authored files → `m3_would_be_claimable=true`) stands as the refutation. The closed ledger is
**not** rewritten; this is the correction of record.

**The exact trust boundary, stated plainly:**

- **Enforced:** internal digest/subject/source consistency; actual runtime chain linkage (refinement →
  real verifier run → persisted report → measurement → receipt); fail-closed on missing, corrupt,
  mismatched or wrong-subject evidence; verifier self-check propagation; stale-revision byte identity.
- **NOT provided:** cryptographic authorship or non-forgeability. A party able to write arbitrary bytes
  into the evidence directory can construct an internally consistent forged set. The plan and the
  receipt's `provenance_scope` state this; the implementation does not claim otherwise.

---

## 4. Acceptance results at this revision

### Normal system rehearsal — GREEN

| Gate | Result |
| --- | --- |
| Per-module | **38/38 GREEN** |
| M2 exit | **rc = 0** |
| Authoritative runner | **rc = 0**, `modules_executed = 38`, `failures = []`, wall 1.6 s, disk 0.044 MiB, max heavy children 1 |
| Receipt | **rc = 0** |
| Durable artifacts | all present |

### Adversarial acceptance matrix — 1 RED

| Case | Result |
| --- | --- |
| baseline | `claimable = true` (expected) |
| **A** stale revision (same PTS, different bytes) | `DISAGREE`, `not claimable` — **PASS** |
| **B** verifier mandatory check FAIL injected | `not claimable` — **PASS** |
| **C** source-digest mismatch | `not claimable` — **PASS** |
| **D** report missing / corrupt / measurement missing / corrupt / resource corrupt / resource failure | all `not claimable` — **PASS** |
| **F** fabricated tail | `F_fabricated_tail_blocked = false` — **RED** (M4) |
| **F′** tail naming different bytes | blocked — PASS |
| **G** unknown ingress field | not leaked, raw preserved — **PASS** |
| **H** CFR / VFR / gap6 / gap7 / short-500 | `false` / `true` / gap / gap / gap — **PASS** |

### Structural validation

- Fences: **0 malformed**, balanced.
- Tables: **0 orphan rows**; Appendix D is one contiguous 21-row table.
- JSON blocks: all parse. Python blocks: parse except the 3 explicitly labelled excerpts.

---

## 5. EXACT REMAINING WORK (why this is not certifiable yet)

### M4 — fabricated tail (adversarial case F, the only RED)

`_tail_is_validated` still gates on a **caller-owned** `container_source_digest` string, so a caller who
sets that string to match the refinement's own `source_content_digest` can bind an arbitrary
non-PTS end. The required repair is to stop accepting a tail **dict** at all: have `refine()` accept the
**measured container record** and recompute the tail itself via `tail_end` from
`{nb_frames, duration_ts, duration_consistency}`, requiring the recomputed `end_ticks` to equal the
requested end. That makes the tail chain derive from the same measured identity the
refinement/verifier/measurement use, rather than from caller-owned fields. Task 17's tail fixtures and
its documented count must be updated with it.

### M9 — A.2/A.4/A.6 producer coverage

`PreRevisionRecord`, `EditorialDecision` and `EditPlanRevision` have no `to_record()`/serializer, so
their normative schemas are satisfiable but never produced or exercised; Appendix A.13 binds only 5 of
12 schemas. The repair is to add the missing projections and bind them to their schemas in A.13 — **no
new domain behaviour**, only projection plus conformance tests.

### Also to record before freeze

- Re-run **both** gates; the freeze requires both GREEN.
- Re-run the changed-interface closure matrix for `refine`, `run_verification`, `verify_verifier_report`,
  `build_receipt`, `build_run_manifest`, `gate_guard`, `MappingArtifact`, `QCReport`, `ingress`.
- Then, and only then, commit / push / freeze `G3_EVIDENCE_CLOSURE_CERTIFICATION_SHA` and run the one
  authorized three-lane certification wave.

## 6. NOT_OBSERVED

- No implementation exists in the real repository; every run was in a disposable `/tmp` tree.
- Gate-0's pytest suite cannot run here; non-regression is structural only.
- Effective child model/reasoning identity is not verifiable on this harness's subagent surface.
- The M9 schemas' runtime agreement is unprovable today because no projection exists.

## 7. Non-claims

Gate-3 maturity remains **`M1_CONTRACTED`**. No certification wave was run. `G3_PLAN_EXECUTION_SHA` is
**NOT BOUND**. No implementation run ledger exists. Nothing here is a maturity promotion.
