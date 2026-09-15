# GATE-3 Certifier Lane B — adversarial false-GREEN

- Run: `run-20260914-gate3-selected-implementation-v1`
- Lane: `C-B-adversarial-falsegreen`
- Frozen SHA: `0d539523033e780292b1f9c9258f463ab652983a` (verified by `git rev-parse HEAD`)
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/C-B-adversarial-falsegreen`
- READ-ONLY in-repo; all probes written to `/tmp/certb/` and run with `cd <worktree> && PYTHONPATH=src python3 /tmp/certb/<probe>.py`
- Baseline (evidence of a real implementation, not a stub): `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -q` → `Ran 339 tests ... OK (skipped=1)`

## Results

| # | Attack | Verdict | Probe command | Observed (trimmed) |
|---|---|---|---|---|
| 1 | Claimable receipt for non-selected/contradictory evidence | **EXPLOITED** | `PYTHONPATH=src python3 /tmp/certb/probe1_receipt.py` | `A wrong_bytes_accepted=true` (`container_source_sha256=92f3cf…` ≠ selected `56ab06…`); `B m3_would_be_claimable=true` with `attestation.verifier_attempt_id="NOT-THE-RUN-ATTEMPT"`; `C observation_source_bytes_match=false`, `agreement="AGREE"`, `mandatory_checks_passed=[true,[]]`, `m3_would_be_claimable=true`; `D real_stream_index=0 declared=1 m3_would_be_claimable=true m3_blocked_by=null` |
| 2 | Binding-eligible C2 without / contradicting named bytes | **EXPLOITED** | `PYTHONPATH=src python3 /tmp/certb/probe2_binding.py` | `no_named_bytes_exist {is_binding_eligible:true, may_consume_for_binding:true}`; `named_bytes_contradicted {declared_pts_ticks:[0,10,20], actually_measured:[0,13,25,38,50,63,75,88], is_binding_eligible:true}`; `plan_pins_fabricated_refinement {constructed:true}` |
| 3 | T10 `exactness == "exact"` with contradicting sample | **EXPLOITED** | `PYTHONPATH=src python3 /tmp/certb/probe3_t10.py` | shape A `scale=2/1 sample=(0,1,2)` → `computed_exactness="exact"`, `may_support_binding=true`, R-06.d measured `2`; shape B `scale=1/2 sample=(0,2,4)` → `"exact"`, `true`, R-06.d measured `6` |
| 4 | Technical-QC `PASS` + `mandatory_checks_passed == (True, [])` | **EXPLOITED** | `PYTHONPATH=src python3 /tmp/certb/probe4_qc_verify.py` | `ii_observations_record_failure_but_agreement_AGREE [true,[]]`; `iii_producing_and_verifying_entry_points_not_disjoint [true,[]]`; `vii_qc_PASS_wrong_stream status="PASS"` (real stream 0, declared 1); `viii_qc_PASS_unverified_support status="PASS"` |
| 5 | Plan: overlap / export / REAL synthetic principal | **PARTIAL — EXPLOITED (export + principal); overlap BLOCKED** | `PYTHONPATH=src python3 /tmp/certb/probe5_plan.py` | overlap: `a_wellformed_overlap REJECTED: same-track placements overlap`; `b_validate_no_domain_overlap ADMITTED (skipped)`, `b_plan_no_domain_overlap constructed:true`; `d_export_ref='synthetic-fixture/plan/7' true`, `d_export_ref='policy/does-not-exist' true`; `f_real_plan_fixture_principal_ref {principal_ref:"fixture://principal/1", real_authority_eligible:true, constructed:true}` |
| 6 | Schema-subset admission + `verify-gate3.py` exit coupling | **PARTIAL — narrow EXPLOITED; `parents:[]` and CLI BLOCKED** | `PYTHONPATH=src python3 /tmp/certb/probe6_schema.py`; `python3 scripts/verify-gate3.py; echo exit=$?` | `a_parents_empty_list ["$.parents: shorter than minItems 1"]`; `b_parents_empty_tuple` / `c_parents_tuple_of_ints` rejected (type array); `d_binding_eligible_int_0 []` and `e_production_eligible_int_0 []` **admitted**; CLI subject run `exit=0 agreement=AGREE checks all PASS`; `--no-subjects exit=1 agreement=DISAGREE not_pass=[independent_re_derivation, source_stream_and_tail_identity]` |

## Exploits (minimal reproduction + permitting file:line)

1. **FX-1 — Claimable receipt consumes an attestation that says its own verification FAILED.**
   Repro (probe 1, attack C): build the honest chain, then rewrite only
   `verification-report.json` → `attestation.observations[*].{source_bytes_match,stream_identity_matches,endpoints_are_pts_members}=False`
   while leaving `agreement="AGREE"`. `build_receipt` returns `m3_would_be_claimable=True` and
   `mandatory_checks_passed(report)==(True, [])`.
   Permitted by `src/gate3/receipt.py:16-30` (`verify_verifier_report` compares
   `named_input_digest` to the *persisted JSON* measurement digest and reads
   `agreement`/`independent_of_producer`; it never inspects observation outcomes) and
   `src/gate3/verify.py:75-107` (`mandatory_checks_passed` checks field *presence* and the two
   top-level booleans only, `:99`). Same class: attack B (verifier `verifier_attempt_id` is never
   bound to `expected_verifier_attempt_id`, which is only passed to the B2 report at
   `receipt.py:37`), and attack D (declared stream 1 accepted because the named bytes are re-hashed
   at `evidence.py:7-17` but never re-parsed). Attack A shows the receipt has no parameter tying
   `candidate_sha` to the measured container bytes; only the manifest's caller-authored
   `idempotency_key` (`receipt.py:51-55`).
   Context: `tests/gate3/test_fr07_receipt_claimability.py:47-49` records "self-consistent
   attestation forgery" as deliberately unauthored — the gap is real, not test-covered.

2. **FX-2 — `is_binding_eligible` / `may_consume_for_binding` are pure self-declaration.**
   Repro (probe 2): a hand-built dict with `produced_by_gate3_refinement_attempt=True`,
   `evidence_class="MEASURED"`, `time_domain="source_pts"` and a self-authored
   `validation_results` entry `{"check":"C2_named_byte_binding","derivation":"named_bytes_remeasured",
   "source_bytes_sha256":"a"*64,"measured_stream_index":0,"pts_ticks":[0,10,20],"nb_frames":3}`
   returns `True` from `is_binding_eligible` and `may_consume_for_binding` with **no such bytes in
   existence**; with the *real* fixture digest but `pts_ticks=[0,10,20]` it also returns `True`
   although the named bytes enumerate `(0,13,25,38,50,63,75,88)`. `EditPlanRevision` then pins it.
   Permitted by `src/gate3/refinement.py:119-133` (`_binding_covers` reads only
   `record.validation_results[...]` — no byte re-measurement, no digest resolution) and
   `src/gate3/evidence.py:34-38` (`may_consume_for_binding` is literally
   `return bool(is_binding_eligible(r))`, contradicting its own FR-01 docstring at `:35-36`
   "a self-declared MEASURED/source_* shape is not enough").
   Tension to record: `tests/gate3/test_fr11_plan_chain.py:79-81` (R-14) states
   `is_binding_eligible` is "deliberately a record-shape predicate"; FR-01's forged-input cases
   (`tests/gate3/test_fr01_source_authority.py:64-149`) only attack through `refine()`. No authority
   permits a *plan* to bind a record that was never byte-verified, so production `EditPlanRevision`
   (`plan.py:47`) still admits an unverifiable C2 subject.

3. **FX-3 — T10 `exact` for a transform whose scale contradicts the measured sample.**
   Repro (probe 3): `MappingArtifact(..., method="affine", params={"offset":0,"scale_num":2,
   "scale_den":1}, validated_sample=(0,1,2), residual=0).to_record()["exactness"] == "exact"` and
   `may_support_binding() is True`; also `{"scale_num":1,"scale_den":2}` over `(0,2,4)`.
   Permitted by `src/gate3/mapping.py:67-71`: `integrality=sum(abs((x*sn)%sd) for x in sample)` +
   `sum(abs(d-first for d in delta))` — the R-06.d binding formula
   `Σ|d_i·scale_den − scale_num|` (`docs/agent-runs/.../root/R-06-fr04-mapping-semantics.md`, R-06.d)
   is dropped for the `− scale_num` term, so any uniformly spaced sample is `exact` for any integral
   scale. Authority conflict the fix must reconcile: `tests/gate3/test_fr15_full_chain.py:601-618`
   (a5) forces identity over `(0,10)` → `exact`, which R-06.d's formula scores `9`; the failing
   shapes above are outside a5 and have no permitting authority.

4. **FX-4 — Technical QC `PASS` on support the attestation itself marks unverified, or on a wrong stream.**
   Repro (probe 4): (a) `QCReport(qc_scope="technical", checks=PASS, supporting_evidence_refs=[ref],
   verifier_attestation=att_with_measured_stream_index=1, support_records={ref: refine_record_with_-
   stream_index=1}, source_content_digest=<named digest>).status == "PASS"` while the named bytes'
   real stream is 0; (b) same with the attestation observation's `source_bytes_match=False` → still
   `"PASS"`.
   Permitted by `src/gate3/qc.py:39-43` (per-item loop delegates entirely to
   `may_consume_for_pass`) and `src/gate3/evidence.py:45-53` (`_stream_binding_ok` compares the
   record's `stream_index` only to the *attestation's own* `measured_stream_index`; no observation
   outcome is required). `verify.py:75-107` independently reports `(True, [])` for the same
   contradictory attestation and for `producing_entry_point_ids == [verifier_entry_point_id]`
   (`:92` only rejects membership in the two *producer* ids, never the disjointness of producing vs
   verifying).

5. **FX-5 — `export_eligible is True` for a dangling or fixture-named `policy_decision_ref`.**
   Repro (probe 5, attack d): `EditPlanRevision(..., plan_scope="REAL",
   policy_decision_ref="policy/does-not-exist")` → `export_eligible is True` (same for
   `"synthetic-fixture/plan/7"` and `"auth://fixture/plan/7"`).
   Permitted by `src/gate3/plan.py:64-68`: when the ref is not a key of `pinned_decisions`, export
   hinges solely on `not ref.startswith(("fixture:","fixture://","SYNTHETIC_FIXTURE"))` — a prefix
   heuristic with no resolution to any persisted policy decision.

6. **FX-6 — REAL-scoped plan pins a fixture-addressed principal as real authority.**
   Repro (probe 5, attack f): `EditorialDecision("d1","human","fixture://principal/1",<refinement>,1,
   "ACCEPT","r",["keep"])` (no `fixture_scope`) → `real_authority_eligible is True` and a
   `plan_scope="REAL"` `EditPlanRevision` constructs. The synthetic control in the same test suite
   uses the identical `principal_ref="fixture://principal/1"` and is rejected only because it also
   sets `fixture_scope="SYNTHETIC_FIXTURE"`.
   Permitted by `src/gate3/editorial.py:13` (`real_authority_eligible = principal_kind=="human" and
   fixture_scope is None`: self-declared) enforced at `src/gate3/plan.py:55`.

7. **FX-7 (narrow) — `schema_subset.validate` admits `0` for `{"const": false}`.**
   Repro (probe 6): `validate({**ingress_record, "binding_eligible": 0}, schemas/gate3/ingress_candidate.json) == []`
   and `validate({**fixture_attestation, "production_eligible": 0, "real_authority_eligible": 0}, ...) == []`.
   Permitted by `src/gate3/schema_subset.py:23` (`inst != schema["const"]`; Python `0 == False`).
   JSON Schema `const`/`enum` use JSON value equality, so Appendix A should reject these. Severity is
   low today (both values are falsy downstream), but the same line also makes `enum` bool/int-blind
   (`:24`).

## Explicitly BLOCKED probes

- **A.8 `parents: []` / `minItems`**: `validate({"parents": []}, schemas/gate3/mapping_artifact.json)`
  → `["$.parents: shorter than minItems 1"]` (`schema_subset.py:27` enforces it); tuples are rejected
  by `_type_ok` (`:9-15`). No admission found.
- **FR-13 well-formed same-track overlap**: `validate_placement_set([...])` and
  `EditPlanRevision(...)` both raise `same-track placements overlap` (`placement.py:41-45`). The only
  admissions are entries `placement_interval` cannot identify (strings / dicts without
  `timeline_domain`, `placement.py:27-32`); they construct a plan but cannot satisfy the A.6/A.7
  schema (`placements` items must be strings; a placement needs `timeline_domain`), so I do not score
  this as an authority break.
- **`verify-gate3.py` exit coupling**: subject run `exit=0` with `agreement=AGREE` and all four
  `checks[].result=PASS`; `--no-subjects` `exit=1` with `agreement=DISAGREE` and two FAIL checks.
  `scripts/verify-gate3.py:62-76` computes `verdict = ok and all_pass and agreement=="AGREE"`; no
  path was found that returns 0 while either invariant fails.
- Also BLOCKED: missing/empty attestation and verifier-that-names-a-producer for
  `mandatory_checks_passed` (`probe4` cases iv, v, vi → `(False, [...])`).

## Closest-to-succeeding if nothing were exploited

Attack 6 — the `minItems`/`parents` → schema-layer path — is the closest to being fully blocked on its
own, but the `{"const": false}` int-equivalence hole (FX-7) still admits Appendix-A-invalid records.

CERT_B_VERDICT: BLOCKERS

1. FX-1 claimable receipt over a self-contradicting attestation / unbound attempt / nonexistent stream.
2. FX-2 binding-eligible C2 with fabricated or contradicting named bytes (and its admission into plans).
3. FX-3 T10 `exact` manufactured by a transform/scale that contradicts the sampled enumeration.
4. FX-4 technical-QC `PASS` and `mandatory_checks_passed == (True, [])` on unverified/wrong-stream/contradictory attestations.
5. FX-5 `export_eligible` from a dangling or fixture-named `policy_decision_ref`.
6. FX-6 REAL-scoped plan treating a fixture-addressed principal as real authority.
7. FX-7 (narrow) `const: false` admits `0` in `schema_subset.validate`.
