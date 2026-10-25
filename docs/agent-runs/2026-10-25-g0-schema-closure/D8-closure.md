# D8 — Representation identity and ranked-candidate closure

- **Date:** 2026-10-25
- **PR:** #173
- **Base:** `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2`
- **Branch:** `implementation/g0-schema-media-closure-20261025`
- **Owner goal:** `VIP-G0-D8-SEMANTIC-IDENTITY-CLOSURE`
- **Authority:** adopted decision `D8-REPRESENTATION-IDENTITY`
  (`D8-representation-identity-decision.md`), inventory
  `D8-field-inventory.md` (§2 dispositions, §4 edit checklist)
- **Provenance class:** docs/contract text sync plus impl-lane code claims;
  no new runtime evidence is produced here.
- **Status:** contract text synced in `docs/implementation-spec-v1.1.md`; the
  linked code follow-through is **IMPLEMENTED** but is reported by the
  implementation lane and remains **pending final integrator verification** on
  the final candidate SHA.

This note records what D8 closed, what it deliberately did not close, and the
exact verification that an integrator still owes. It is not a Gate-0 PASS and
not an integration approval.

## 1. Contract dispositions (spec text sync)

All matrix/ownership text below is in `docs/implementation-spec-v1.1.md`.
Line numbers are post-edit.

| # | Spec location | Old → new | Class | Code/schema already agreed? |
|---|---|---|---|---|
| E1 | §9.2 legend, :335-339 | suffix legend adds `Z` signed integer | docs-only (needed by `dts_ticks`) | yes — `sample_target.dts_ticks` is integer in schema |
| E2 | §9.2 matrix, :341-359 | new `Canonical artifact` column maps all 17 record types to their one canonical file | decision-backed ownership sync | yes — matches the 13 emitted artifacts and producers |
| E3 | :344 discovery_authorization | appends `policy_decision_id S R` | docs-only (v1.1.1 erratum) | yes — schema already required it |
| E4 | :349 + :384-387 | gold_event row fields unchanged; footnote states gold_events.jsonl is the closed union `{gold_event, typed_interval}` and interval coordinates belong to typed_interval | decision-backed (union declared) | **not yet** — emitted record is still the merged gold_event shape (open D3) |
| E5 | :351 typed_interval | `precision E` → `precision S` | docs-only | schema branch exists; producer absent |
| E6 | :352 sample_target | appends `stream_index I O, mapping_ref O O, dts_ticks Z O, frame_index I O, source_frame_identity O O` | docs-only | yes — schema already had these five optionals |
| E7 | :353 attempt | appends `tool_environment_digest S R` | docs-only | yes — schema already required it |
| E8 | :355 + :398-401 | `model_identity O` → `R`; appends `representation_status S R` (E) plus `failure_reason`, `vector_digest_algorithm`, `vector_encoding`, `vector_length`, `accumulation_order`; frozen vocabulary note | decision-backed §D8-7 | yes — schema already required `model_identity`/`representation_status`; every emitted representation is embedding |
| E9 | :356 + :387-394 | ranked_candidate row becomes `candidate_id, query_id, arm_id, window_id, representation_id†, score, score_status, rank, tie_key, coverage_status, gold_accessed`; `†` = required iff arm kind is `embedding`, prohibited for `metadata_floor` | decision-backed §D8-2/§D8-3 | **partially** — schema has the 7 required + conditional `representation_id`; conditional is validator-enforced only |
| E10 | :357 + :394-397 | `reason E` → `reason S`; appends the nine egress fields; footnote makes them required for `event_type = EGRESS_BLOCKED` with `transmitted_bytes = 0`, `payload = null` | docs-only (fields already emitted) | **yes** — `schemas/gate0/runtime_and_failure_ledger.json` `$defs/event` `allOf` if/then requires all nine EGRESS_BLOCKED fields, `transmitted_bytes` `const: 0`, `payload` `type: null` |
| E11 | :358 + :401-403 | metric row unchanged; T08 dotted-id grammar `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$`, max 128, generic opaque-ID grammar excluded | docs-only | yes — schema `metric_id` already has pattern/maxLength |
| E12 | :375-383 | closed-union sentence per record-bearing file; precise "record" definition (JSONL line or `records[]` item; run_manifest nested arrays are typed document members) | decision-backed §D8-5 | **partially** — `gold_events` still merged; `window_sample_manifest` union branch unused |
| E13 | §9.1 :319-323 | record-collection artifacts are closed `{"records": [...]}`; source_manifest also carries bytewise-sorted unique `revision_ids`; each item carries the record envelope | docs-only | yes — source_manifest/split producers emit the wrapper |
| E14 | §3 :99-112 | adds canonical owner for split_allocation, query, gold_event, window_judgment, ranked_candidate, metric, policy_decision, discovery_authorization; optional projections such as run_manifest.windows are views, not owners | decision-backed §D8-8 (no relocation) | ownership agrees; `run_manifest.windows` projection still exists (open D2) |
| E15 | §5 :168-174 | source-frame identity fields present exactly when a frame was selected; absence explained by `coverage_status`/`duplicate_reason`; `precision` is a free descriptor | docs-only | yes — mirrors emitted sample_target rows |
| E16 | §7 :254-258 | cross-reference: egress fields are the `EGRESS_BLOCKED` conditional of the §9.2 failure/control event | docs-only | **yes** — schema-enforced by the ledger `$defs/event` `allOf` EGRESS_BLOCKED conditional (nine required fields, `transmitted_bytes` const 0, `payload` null) |
| E17 | §9.2 :370-373 | matrix is the implementation contract; uppercase snake case is the normative serialized spelling; `reason`/`precision` invent no new enum namespace | decision-backed §D8-10 | yes — emitted enums are uppercase |
| E18 | `docs/architecture/CANONICAL_CONTRACTS.md` | **deferred / not edited** (lowercase spellings there remain display aliases only) | deferred | n/a |
| E19 | §9.1 :325-331, §3 :109-112 | optional closed root `arms` = `{arm_id S R, representation_kind E R}`, enum `metadata_floor\|embedding`, unique ids, exactly the two D03 arms, `additionalProperties: false`; outside the 18 frozen keys, no `gate0.run_manifest.v2` bump; required by validator when ranked/window-judgment rows exist | decision-backed §D8-1 | yes — schema `$defs.arm` and producer `_arm_registry` agree |

## 2. Implemented code follow-through (reported by the D8 impl lane)

These are claims made by the implementation lane against the dirty worktree.
The docs lane did not author or re-run them; an integrator must re-verify on the
final candidate SHA before treating any of it as accepted.

- **`run_manifest.json` optional closed `arms`.** Schema adds `$defs.arm`
  (`arm_id`, `representation_kind` with enum `["metadata_floor","embedding"]`,
  `additionalProperties: false`); root required list is unchanged at 18 keys.
  `_stage_prepare` emits `arms: _arm_registry(config)`; `_arm_registry` raises
  `SEMANTIC_ARM_ID_MISMATCH:<id>` when `config.model.semantic_arm_id` differs
  from the producer constant.
- **ranked_candidate conditional `representation_id`.** `ranked_candidates.json`
  now requires 7 fields and exposes `representation_id` as an optional `id`-typed
  property; the duplicate coordinate fields (`revision_id`, `start`, `end`,
  `mapping_ref`, `origin`, `time_base`, `input_artifact_refs`) and `interval_ref`
  are gone from the schema. Producers emit `representation_id` only on the
  embedding arm.
- **Semantic candidate identity separation.** Both arms now compute
  `candidate_id = opaque_id("candidate", {query_id, arm, window_id})` instead of
  reusing the representation identity, so candidate identity no longer collides
  with representation identity.
- **Validator closure.** `_validate_arm_registry` rejects non-arrays, unknown
  kinds, and duplicate arm ids; per-candidate checks resolve the arm kind,
  require a representation that exists by id and matches `window_id`, require
  `representation_status == SUCCEEDED` when the candidate's `score_status` is
  `FINITE` (non-FINITE status rows may reference a non-SUCCEEDED
  representation), and reject `representation_id` on `metadata_floor`. Candidate ids are unique. Tombstones are validated through
  the ranked artifact envelope's `input_artifact_refs` rather than a tautology.
  The former `if rep.get("representation_id") in ranked_ids or reps:` check is
  replaced.
- **Registry sync.** `schemas/gate0/registry.json` `required_payload_fields`
  covers all 13 artifacts and the ranked/run_manifest entries match the updated
  schemas; a Gate-0 test asserts registry/inventory equality.
- **Frozen constants unchanged.** 24+8 queries, 2 FPS target ticks, 4 s
  half-open windows, T08 metric formulas, thresholds 20/24, 5/24, 3/6, review
  isolation, and the `NOT_RUN`/exit-20 boundary are untouched.

## 3. Open implementation deltas (not closed by D8)

D8's matrix sync is text-only. The following remain open, each with its owning
authority and disposition.

1. **`relation` record type is absent.** `source_manifest.json` still constrains
   `record_type` to `occurrence_revision`, and no producer emits a relation
   record. The matrix row and the canonical owner now exist in text.
   Authority: inventory D8-06 (`CODE-CHANGE`, open). Not closed by D8.
2. **No `typed_interval` producer; technical windows are duplicated.** Emitted
   technical windows live in the `run_manifest.windows` projection; the
   `window_sample_manifest.jsonl` typed_interval branch exists in schema but is
   unused. Q3=A retained the projection, so union closure is declared but not
   materialized. Authority: decision §D8-8, inventory D8-02/D8-07; removal is
   owner decision **D2**. Not closed by D8.
3. **`gold_events.jsonl` is still a merged `gold_event` record.** The closed
   union `{gold_event, typed_interval}` is now stated in the matrix, but the
   emitted row keeps interval coordinates on the same object and `record_type`
   never equals `typed_interval`. Authority: inventory D8-22; split is owner
   decision **D3**. Not closed by D8.
4. **Registry does not express the second union member.**
   `required_payload_fields` lists one payload shape per artifact, so
   `window_sample_manifest.jsonl`'s `typed_interval` member has no registry
   entry. Authority: inventory D8-23 residual. Not closed by D8.
5. **`gate_decision.md` has no machine-readable schema.** It is prose-only
   Markdown with a documented field list; no JSON Schema exists and none is
   added here. Authority: inventory §2/§5. Not closed by D8.
6. **Evaluation matching still consumes `run_manifest.windows`.** `_stage_evaluate`
   re-joins candidates from the manifest projection and returns
   `INVALID_PROTOCOL / WINDOW_EVIDENCE_MISSING` on absence. This is the accepted
   residual until D2 relocates canonical windows to
   `window_sample_manifest.jsonl`. Authority: decision §D8-8 / Q3=A. Not closed
   by D8.
7. **Config-mismatch path is tested (not an open delta).**
   `SEMANTIC_ARM_ID_MISMATCH` is exercised by
   `tests/gate0/unit/test_ranking.py::test_semantic_arm_id_mismatch_is_refused`;
   the earlier "untested" claim is corrected. Authority: impl-lane tests.

## 4. Verification

Integrator record (2026-10-25). The final candidate content was verified after
the round-2 F1 fix, on base HEAD `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2` with
tracked-diff sha256 `3fb6d423e3d8db2c19e773fd0c13d1151cc33cae3a19937cdcaee7d44148a5e6`.
The independent verifier (`D8-verification.md` §Round-2 re-verification,
`evidence/d8-verification-round2/`) and the independent reviewer
(`D8-independent-review.md` §Round-2 delta review) both reproduced the
fingerprint and found no drift:

- Full Gate-0 regression: **779 passed, 0 failed, 0 skipped** (`pytest tests/gate0
  -q`, Python 3.11.9, rc 0).
- Actual generated synthetic media: 10-stage chain rc 0, report exit **20**,
  artifact count **13**, schema payloads **13/13**, `foreign_keys=PASS`,
  `manifest_closure=PASS` (combined `--manifest-closure --foreign-keys`; see F4
  for why the bare flags are not cited), `gate_decision=NOT_RUN`,
  `corpus_kind=generated_synthetic_media_not_experiment_evidence`,
  `media_measurement_origin=LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`.
- Negative provenance: 16/16 mutations rejected with no bypass (13
  validator-only, 3 schema+validator), plus F1 positive/negative controls
  (failed-vector status row joining a FAILED representation accepted; FINITE row
  rejected with the unchanged message). Frozen thresholds 20/24, 5/24, 3/6 and
  the 13 dotted metric ids unchanged.
- Independent review verdict: `ACCEPT_WITH_FINDINGS`, 0 blocking; F1 resolved,
  F5/F6 corrected, F2/F3/F4 recorded OPEN. The commit carrying this file records
  the exact final SHA in the PR #173 resolution comment.

The historical note below is retained as history. Specifically:

- The historical `task7-final-verification.md` numbers (13/13 schema payloads,
  foreign keys PASS, 750-test suite, 10-stage chain, exit-20 report) were
  produced at head `11132ffee0c20314355ba307ca2781502e70cdca`, which is **prior
  evidence**, not evidence for the current D8 worktree.
- `task7-final-verification.md` predates the D8 edits and its D8 row was
  `BLOCKED`; its PASS-WITH-FINDINGS disposition is context only.

Integrator must independently establish, on the final candidate SHA: the
13/13 schema-payload pass, foreign-key pass, full test suite, negative
provenance/egress behaviour, and unchanged frozen constants.

## 5. Deferred

- **E18 — `docs/architecture/CANONICAL_CONTRACTS.md` alpha-form sync is
  deferred.** The spec now states that uppercase snake case is the serialized
  spelling and lowercase forms are display aliases; editing the architecture
  document was outside this lane's authority and is recorded here instead of
  being silently done.

## 6. Non-claims

- Synthetic/local corpus only.
- Report exit code 20, `benchmark_status = NOT_RUN`, gate decision `NOT_RUN`,
  `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`.
- No provider/model execution, no model download, no real-media or
  protected/archive access, no cloud egress.
- Not a Gate-0 PASS; not a merge; not acceptance of the impl-lane claims.

## 7. Independent review findings disposition

Source: `D8-independent-review.md` (same directory). Round-2 docs disposition;
history above is preserved and corrected only where F5/F6 identify doc defects.

| ID | Severity | Disposition | Where |
|---|---|---|---|
| F1 | MAJOR | **Resolved** (docs half plus impl validator change, pending integrator re-verification). §9.2 vocabulary now includes `FAILED`; footnote † states every embedding-arm candidate, including non-FINITE status rows with no primary score/rank, has a required window-matched `representation_id`, that `representation_status` MUST be `SUCCEEDED` when candidate `score_status` is `FINITE`, and that non-FINITE status rows may reference a non-`SUCCEEDED` representation. The impl lane is changing the validator to enforce the FINITE-only `SUCCEEDED` rule; that code claim is not re-verified here. | spec §9.2 :387-401; impl `src/gate0/contracts/validator.py` |
| F2 | MINOR | **OPEN** — no cross-artifact join from ranked-candidate/window-judgment `window_id` to `window_sample_manifest.jsonl` (or the `run_manifest.windows` projection); D2 residual. | review F2; spec §3 :98-112 |
| F3 | MINOR | **OPEN** — registry closedness is enforced as a kind multiset only; a run may declare both arms and publish ranked rows for one arm. D2 candidate. | review F3; decision §D8-1 |
| F4 | MINOR | **OPEN, pre-existing** — `scripts/verify-gate0.py` `--schema-payloads` and bare `--manifest-closure` bypass `validate_artifact_set`; evidence for D8 semantics must cite `--foreign-keys` or the combined run, not a bare 13/13 line. Script file is outside the candidate diff. | review F4; evidence boundary |
| F5 | MINOR | **Fixed here** — E10 and E16 now state the `EGRESS_BLOCKED` fields are schema-enforced by `runtime_and_failure_ledger.json` `$defs/event` `allOf` (nine required fields, `transmitted_bytes` const 0, `payload` null); §3.7 corrected — `SEMANTIC_ARM_ID_MISMATCH` is covered by `tests/gate0/unit/test_ranking.py::test_semantic_arm_id_mismatch_is_refused`. | this file E10/E16/§3.7 |
| F6 | NIT | **Fixed here** — E8 range corrected to `:355 + :398-401`; E13 range corrected to `§9.1 :319-323` so it no longer overlaps E19's `arms` paragraph `:325-331`. | this file E8/E13 |
