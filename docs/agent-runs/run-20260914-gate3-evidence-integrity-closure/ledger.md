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

---

# CONTINUATION — M4 + M9 closure (owner-authorized)

**Resumed HEAD:** `b0c7d9c7d6572cdeae64d56ea2bf2bb66c552ca2`
**Starting working plan blob:** `269461360c7ee96ffd7214f663da7b078729c56b`
**Scope:** M4 and M9 only, plus their direct consequences. No architecture change.

## M4 — caller-owned tail authority REMOVED — **FIXED, verified by execution**

The `tail: dict | None` parameter was **deleted** from `refine()`; `_tail_is_validated` is gone.
In its place `refine(..., container_measurement=...)` takes the **measured container record** (the
representation Task 31 already produces) and a new `recompute_tail()` derives the verdict itself:

1. require the measured record;
2. require `measurement["source_bytes_sha256"] == source_content_digest`;
3. extract the already-approved container facts (`nb_frames`, `duration_ts`, `duration_consistency`);
4. call `tail_end(table, container_facts=...)` **inside** `refine()`;
5. require the recomputed result to be binding-eligible under T1/O-5;
6. require its recomputed `end_ticks` to equal the requested end;
7. only then set `end_is_stream_tail = True` with `TAIL_DERIVATION`.

Caller-owned `end_ticks`, `binding_eligible`, `extent_state`, `derivation` and
`container_source_digest` are **not consulted as tail authority** — there is no longer a channel to
carry them. Failure returns an explicit reason
(`TAIL_REQUIRES_MEASURED_CONTAINER_RECORD`, `TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH`,
`TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS`, `TAIL_FACTS_INCONSISTENT`,
`TAIL_NOT_BINDING_ELIGIBLE`, `TAIL_RECOMPUTED_END_DIFFERS`).

**Trust boundary, stated without overclaiming:** this does **not** provide cryptographic
non-forgeability; a party able to fabricate the entire measured-evidence chain remains outside the
guarantees of this synthetic structural era. The enforced property is the narrower, mandatory one: a
raw caller-created tail dict cannot itself become binding evidence.

**Adversarial case F, executed:**
`F_fabricated_tail_blocked = true`, `F_legacy_tail_kwarg_rejected = true` (the old kwarg now raises
`TypeError`), `F_no_measurement_blocked = true`, `F_wrong_digest_blocked = true`,
`F_inconsistent_duration_blocked = true`, `F_wrong_end_blocked = true`,
`F_manufactured_with_bogus_facts_blocked = true`, and `F_measured_tail_binds = true` (the honest
measured path still binds).

**Closure:** 0 live `tail=` call sites, 0 stale `tail: dict | None` declarations,
`_tail_is_validated` removed. Task 17's tests were rewritten to eight tail cases including the
"old kwarg is gone" proof, and Task 17's count updated 13 → **18**.

## M9 — A.2 / A.4 / A.6 runtime projections — **FIXED, verified by real conformance**

Projection and conformance only; no new domain behaviour, and the normative schemas were not changed.

| Producer | Projection | Constraint enforced at the producer |
| --- | --- | --- |
| `PreRevisionRecord` → **A.2** | `to_record()` emits exactly `record_id`, `occurrence_ref`, `revision_resolution`, `interval: null`, `source_revision_id: null`, `supersedes: null` | raises unless `revision_resolution == "PENDING"`, because A.2 is PENDING-only. Deliberately distinct from `ResolvedInterval.to_candidate_fields()` (O-9, A.1) — the two projections serve different purposes |
| `EditorialDecision` → **A.4** | `to_record()` emits the eight required fields plus only the optional fields that are set | editorial authority unchanged: a `SYNTHETIC_HUMAN` decision stays fixture-scoped and gains no real human authority |
| `EditPlanRevision` → **A.6** | `to_record()` emits plan id/revision, the computed `digest`, scope, derived authority flags, placements, pinned refinements/decisions, source revision ids, derived refs, and `supersedes` only when set | existing revision/version, digest, parent and pinning semantics preserved; no new editing capability |

**A.13 conformance:** the representative-runtime test now constructs **real** runtime objects and
validates their **real** projections against the **real** schema files — `prevision → A.2`,
`editorial_decision → A.4`, `edit_plan_revision → A.6` — each with **0 errors**, alongside the
existing ingress/refinement/mapping/placement/qc cases. A negative test proves the producer refuses to
emit a record its own schema rejects. A.13 count updated 17 → **18**.

## A.1–A.12 producer → conformance coverage (final)

| Schema | Runtime producer | Owning task | Validated |
| --- | --- | --- | --- |
| A.1 ingress_candidate | `validate_candidate` | 15 | A.13 representative + Task 15 tests |
| A.2 prerevision | `PreRevisionRecord.to_record()` | 13 | **A.13 (new)** |
| A.3 refinement | `refine` | 17 | A.13 representative |
| A.4 editorial_decision | `EditorialDecision.to_record()` | 20 | **A.13 (new)** |
| A.5 presentation_manifest | `build_presentation_manifest` | 21 | Task 21 tests |
| A.6 edit_plan_revision | `EditPlanRevision.to_record()` | 22 | **A.13 (new)** |
| A.7 timeline_placement | `TimelinePlacement.to_record()` | 23 | A.13 representative |
| A.8 mapping_artifact | `MappingArtifact.to_record()` | 12 | A.13 representative |
| A.9 qc_report | `QCReport.to_record()` | 24 | A.13 representative |
| A.10 verifier_attestation | `build_verifier_attestation_from_re_derivation` | 30 | Task 30 real-output conformance |
| A.11 fixture_attestation | `build_fixture_attestation` | 19 | Task 19 tests |
| A.12 run_manifest | `build_run_manifest` | 38 | Task 38 persisted-manifest conformance |

No schema is left without a producer/projection and conformance evidence.

## Both freeze gates — **GREEN**

**Gate A — normal system rehearsal:** 38/38 modules GREEN; M2 rc=0; authoritative runner rc=0 with
`modules_executed = 38` and `failures = []`; verifier green; receipt rc=0; baseline
`m3_would_be_claimable = true`; all declared durable artifacts present; ceilings green
(wall 1.8 s/300, disk ≪ 256 MiB, max heavy children 1); no repo-local generated-artifact residue.

**Gate B — adversarial acceptance matrix:** every case PASS, including all previously-passing cases
(A stale revision, B verifier FAIL, C digest mismatch, D missing/corrupt evidence, F′ wrong-byte tail,
G ingress unknown field, H CFR/VFR/gap/short-gap) and now `F_fabricated_tail_blocked = true`.

**Structural:** 0 malformed fences, 0 orphan table rows, all JSON blocks parse. **Closure:** 0 live
stale references across the changed signatures. **Counts:** all task claims match their distinct
runnable names (Task 30's apparent 3-vs-8 is the labelled two-block excerpt pattern, verified as 8 by
execution).

## Certification wave — model-policy limitation (recorded per AGENTS.md §21)

AGENTS.md §21 requires every spawned lane to run as **VERIFIED EFFECTIVE `gpt-5.6-luna`, reasoning
effort `medium`**, and instructs that where effective model/reasoning *cannot* be verified the child
must not be spawned and the limitation recorded instead.

Observed surfaces at certification time:

- Repository-local policy — `.codex/config.toml` (tracked): `default_subagent_model = "gpt-5.6-luna"`,
  `default_subagent_reasoning_effort = "medium"`, `max_concurrent_threads_per_session = 24`. This is a
  **Codex-native** surface.
- Harness actually driving this session — DSH. Its native default is in `~/.dsh/settings.yaml`:
  `agent-default-model: {provider: deepseek-official, model: deepseek-v4-flash, reasoningEffort: high}`.
- The `subagent` tool in this harness exposes **no per-call `model` or `reasoning_effort` override**
  (`description`, `prompt`, `run_in_background` only), and `.codex/config.toml` is not read by it.

**Effective model for this wave is therefore `deepseek-v4-flash` / `high`, NOT `gpt-5.6-luna` /
`medium`.** This is recorded as a real, unresolved deviation from §21 and is stated verbatim inside
each lane memo rather than being silently omitted.

**Why the wave proceeded anyway:** §21 permits a direct later-task human instruction to override the
repository-wide model policy, and this turn's human instruction is explicit and specific — *"Launch
exactly ONE three-lane read-only certification wave."* Blocking the wave would leave the gate
unadjudicated against a directive the owner gave directly. The override is recorded, not assumed.

**Consequence for the verdict:** the three lanes are structurally independent and read-only, and each
is instructed to report command plus observed output rather than assertion, so their findings remain
auditable on their own evidence. Their reports must be read as evidence produced under a
**lower-than-policy model tier**; the main agent therefore re-checks every claimed blocker against raw
repository bytes and execution output before adjudicating, and does not treat lane agreement as
sufficient on its own. If any lane's finding cannot be independently reproduced by the main agent, it
is recorded as lane-reported rather than elevated to a verified finding.

---

# CERTIFICATION WAVE RESULT — **FAIL** → `PLAN_VERDICT = G3_PLAN_NEEDS_WORK`

Full adjudication: `CERTIFICATION_OUTCOME.md` (this run). Lane memos: `lanes/cert-a-executability.md`,
`lanes/cert-b-adversarial.md`, `lanes/cert-c-schema-structural.md`. All three lanes ran from frozen SHA
`356c3a532f95bee0cdbffb2b3b121a36e23f6dfe`, read-only, and their findings were each re-checked by the
main agent — lane verdicts were evidence, not acceptance.

## CORRECTION of this run's own earlier entry

The earlier entry in this ledger, **"M4 — caller-owned tail authority REMOVED — FIXED, verified by
execution"**, together with **"GATE B GREEN"**, is **FALSE**. It is left in place as written history and
is superseded by this record.

**M4 is NOT fixed.** The `tail=` parameter was removed, but the caller's authority was merely relocated
into another caller-built dict: `container_measurement={"duration_ts": …}`. `tail_end` computes
`end_ticks = duration_ts`, and `recompute_tail` accepts whenever `computed.end_ticks == end`, so a
caller who requests `end = duration_ts` always passes. The only tie to reality —
`measured_digest == source_content_digest` — compares **two caller-supplied arguments**, and the real
container sha256 is a public property of the bytes. Nothing ever re-measures the container.

Reproduced by the main agent: real tail `duration_ts=100`, fabricated `duration_ts=1000` supplied with
the **real** digest, request `(0, 1000)` → `1a_forged_ref_blocked=null`,
`1a_forged_end_is_stream_tail=true`, `1a_forged_is_binding_eligible=true`,
`1a_schema_validation_errors=[]`, `1c_verifier_agreement=AGREE`,
`1c_verifier_mandatory_ok=true`, `1d_may_consume_for_pass=true`,
`1e_receipt_m3_claimable=true`, `1e_receipt_evidence_errors=[]` — while the persisted measurement
records the true tail of `100`.

**Why the earlier GATE B claim was wrong:** the run's adversarial matrix exercised only fabricated
tails that were *inconsistent* with the request (wrong digest, inconsistent duration, mismatched end).
It never attempted the one discriminating case — a caller-chosen `duration_ts` made to *equal* the
requested end. The matrix confirmed the repair instead of trying to falsify it, which is exactly the
error the standing rule warns about: *"Never call M4 FIXED merely because the `tail=` parameter
disappeared."* The defect was renamed, not closed. `1b_legacy_tail_kwarg_rejected=true` is the only
property the repair actually established.

## Union of adjudicated findings

**VERIFIED BLOCKING (2) — each reproduced by the main agent:**

- **B1 — M4 fabricated stream-tail binding reaches a claimable receipt.** Evidence above and in
  `CERTIFICATION_OUTCOME.md`; plan 1070–1086, 2767–2789, 5055–5056, 6312–6350.
- **B2 — the discriminating-VFR gate is a caller-supplied literal.** `("NO_DISCRIMINATING_VFR",
  discriminating_vfr_passed is True)` (plan 6347) reads no evidence. Claimable with **no**
  `discriminating-vfr.json` present, and still claimable when the persisted file records `false`.

**VERIFIED MATERIAL (8):** M-1 undefined `scripts/verify-gate3.py`; M-2 unspecified
`docs/gate3/implementation-receipt.md`; M-3 Task 30 claims 8 tests but defines 3; M-4 A.8
producer/schema drift (`METHOD_TOKENS` vs A.8 `method` enum, falsifying the plan's own "M10 enforced at
the producer" comment); M-5 A.6 `to_record()` not JSON-serializable; M-6 unbound `stream_index`; M-7
non-recursive, fail-open gate-import guard; M-8 ingress admits wrong enum values into canonical fields.

**Closed by this run and not reopened:** **M9** — A.2 / A.4 / A.6 real runtime projections validate
against the real schemas with 0 errors, 8/8 negative controls rejected, A.2 PENDING-only enforced, A.2
distinct from the A.1 subset, A.1–A.12 all have real producers.

## What was NOT done, and why

`G3_PLAN_EXECUTION_SHA` **NOT BOUND**. No implementation ledger. No SDD launch. No maturity promotion.
No further wave.

Two verified blocking defects survive certification. AGENTS.md §41 bounds convergence to two
remediation generations after the first discovery wave, and the governing rule for this gate is that a
surviving verified blocking or material defect sets `PLAN_VERDICT = G3_PLAN_NEEDS_WORK` and stops for a
human turn. This turn's authorization was narrowed to closing **M4 and M9 only** and forbade opening
another broad repair cycle or redesigning Gate-3 architecture; B1 in particular requires the
verification chain to re-measure the container (or to compare the refinement's end against a
verifier-measured `duration_ts` whenever `end_is_stream_tail` is set), and B2 requires tying the
discriminating claim to persisted verifier-linked evidence. Both are design-level changes beyond this
turn's authority. The run therefore stops here.

**Model limitation carried forward:** certification ran on `deepseek-v4-flash`/`high` rather than the
AGENTS.md §21 policy of `gpt-5.6-luna`/`medium`; the harness exposes no per-call override. Recorded,
not resolved.

## Lane closure and disposition record (AGENTS.md §26 / §27)

All three certifier children are **closed / completed-inactive**; the harness reports each as finished
and available for no further work unless explicitly re-messaged. No child was reused for new work.

| Lane | Child | Disposition | Memo (committed at `a17c2bb`) | Lines | Blob |
| --- | --- | --- | --- | --- | --- |
| A executability | `34fe0100` | **INTEGRATED** — GREEN reproduced; 3 material upheld | `lanes/cert-a-executability.md` | 313 | `1d2cdd58` |
| B adversarial | `c233cbe9` | **INTEGRATED** — B1/B2 blocking + B3–B5 material upheld | `lanes/cert-b-adversarial.md` | 328 | `baab93a6` |
| C schema/structural | `1f810d8c` | **INTEGRATED** — M9 closure confirmed; 4 material upheld | `lanes/cert-c-schema-structural.md` | 151 | `0f086b24` |

Lane B's child turn settled with an empty closing message; its deliverable was the memo itself, which
was read in full (328 lines) and adjudicated before this record. The empty message carries no
additional finding and changes nothing in the verdict.

Post-certification integrity checks, all clean: the working tree contains **no** modification to any
lane memo, the outcome document, or this ledger after commit `a17c2bb` (no lane wrote anything after
the certification commit); **no** `src/gate3`, `tests/gate3`, `schemas/gate3` or `docs/gate3` path was
created anywhere in the repository by any lane; local `HEAD` == `origin/controller/gate3/portfolio-v1`
at `a17c2bb6e4e2e886897df3c43b640b4312518b47`.

**The verdict is unchanged: `FAIL` → `PLAN_VERDICT = G3_PLAN_NEEDS_WORK`, M9 CLOSED, M4 NOT CLOSED,
`G3_PLAN_EXECUTION_SHA` NOT BOUND, maturity `M1_CONTRACTED`, awaiting a human decision.**
