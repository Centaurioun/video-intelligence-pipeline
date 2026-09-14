# Root Ruling R-10 — pre-computed producer/schema conformance prediction for W1

**Owner:** Gate-3 root controller (Root Epoch 1)
**Purpose:** independent root prediction, recorded **before** W1 reports, so W1's "which producers break"
report can be falsified rather than trusted. Root ruling R-03.1.4 requires W1 to report every producer
the verbatim Appendix-A restoration breaks; this artifact states what the root expects and why.

## Method

The root read each of the twelve **frozen Appendix A bodies** (implementation plan lines 7761-8128) and
compared their declared `properties` against the actual keys each Candidate-A producer emits
(by reading `src/gate3/*.py` at the RED freeze `f6b4df2`).

## Predicted result: NO producer is broken by the restoration

| Producer | Emitted keys | Verdict |
| --- | --- | --- |
| `refinement.refine()` | `refinement_id, attempt_id, source_revision_id, source_content_digest, stream_index, evidence_class, time_domain, precision, start_ticks, end_ticks, endpoint_semantics, end_is_stream_tail, time_base, method{tool,derivation,retained_enumeration}, validation_results, method_kind, replay_availability, frame_ordinal_basis, produced_by_gate3_refinement_attempt` | **conforms** to A.3 — every key declared; A.3's closed `method` requires exactly the three sub-keys emitted |
| `ingress.validate_candidate()` | all `A1_REQUIRED_FIELDS ∪ A1_OPTIONAL_FIELDS` | **conforms** to A.1 — every admitted key is declared, including `invocation_provenance`, `original_claim`, `asserts_policy_authorization` |
| `mapping.MappingArtifact.to_record()` | `mapping_id, artifact_type, digest, parents, producer_attempt_id, retention, availability, hop, method, mapping_form, exactness, validated_sample, residual, reconstruction` | **conforms** to A.8. A.8 additionally declares `params`, `digest_algorithm`, `parent_artifact_digest`, `from_domain`, `to_domain` — omission of an optional property is not a violation (the FR-04 gap is that `params` cannot be *persisted*, not that a record is invalid) |
| `plan.EditPlanRevision.to_record()` | `plan_id, plan_revision, digest, plan_scope, real_authority_eligible, export_eligible, placements, pinned_refinements, pinned_decisions, source_revision_ids, derived_from_refs[, supersedes]` | **conforms** to A.6. Notably A.6 **already declares** `real_authority_eligible`, `export_eligible`, `producer_attempt_ref` and `policy_decision_ref`, which **confirms R-09.c**: the FR-11 export-authorization surface needs no schema change |
| `editorial.EditorialDecision.to_record()` | the eight required keys + optional `presentation_manifest_ref, accepted_sub_interval_ref, requested_modification, fixture_scope` | **conforms** to A.4 (which also declares `decision_wall_clock_utc`, `supersedes`, `superseded_by` as optional) |
| `prerevision.PreRevisionRecord.to_record()` | `record_id, occurrence_ref, revision_resolution, interval=None, source_revision_id=None, supersedes=None` | **conforms** to A.2, whose `revision_resolution` is `{"const":"PENDING"}` and whose `interval`/`source_revision_id`/`supersedes` are `{"type":"null"}` |
| `placement.TimelinePlacement.to_record()` | 13 required keys + `endpoint_semantics` | **conforms** to A.7, including A.7's closed nested `timeline_domain{domain_id,time_base{num,den}}` |
| `qc.QCReport.to_record()` | `report_id, artifact_id, qc_scope, edit_qc_status, checks, supporting_evidence_refs[, verifier_attestation_ref]` | **conforms** to A.9. A.9 additionally declares `render_artifact_ref` — which is why **R-09.a** is safe: FR-14 needs no new property and FR-15 has a sanctioned hook |
| `presentation.build_presentation_manifest()` | `shown, order, visible_scores, ordering_policy, tie_break_policy, scores_authority="NONE", derived_evidence_class="EDITORIAL_INFERENCE"` | **conforms** to A.5 (both consts match) |
| `runmanifest.build_run_manifest()` | 9 required keys + `resource_evidence_ref, declared_determinism_scope, NOT_OBSERVED` | **conforms** to A.12 |
| `attestation.build_fixture_attestation()` | 9 required keys | **conforms** to A.11 |
| `verify.build_verifier_attestation_from_re_derivation()` | A.10's 13 required keys + `observations, expected_total_tests` | **conforms** to A.10. A.10 also declares `residual` and `tool_and_runtime_identity` — which is exactly why **R-03** removed the FR-06/FR-10 deadlock |

## Therefore the expected W1 delta set is only

1. the twelve schema files restored verbatim;
2. `src/gate3/schema_subset.py` gaining the keywords the normative bodies need — at minimum
   `minItems` (A.8 `parents`), plus whatever the negative matrix proves is required;
3. `tests/gate3/test_schemas.py` replaced by the verbatim A.13 module;
4. **newly-enforced** negative cases that Appendix A always forbade but the shallow validator
   previously admitted (R10 measured 25 false-accepts). These are *weaknesses closed*, not
   *producer regressions*, and A.13's nested-shape checks may surface records that were previously
   accepted only because validation was shallow.

## Falsification criterion

If W1 reports a producer broken by a **missing property declaration**, the root treats that as
evidence that my Appendix-A reading or the restoration is incomplete, and re-reads the relevant A.x
body before accepting any fix. If W1 reports only (1)–(4) above, the restoration is confirmed
non-breaking and W1 is accepted on that axis.

Non-claims: this is a prediction, not authority. It does not close FR-10 and it does not substitute
for W1's own evidence.
