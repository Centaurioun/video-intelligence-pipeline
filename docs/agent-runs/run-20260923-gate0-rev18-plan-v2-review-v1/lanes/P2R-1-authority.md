# P2R-1 — Gate-0 Revision-18 Plan v2 Authority / Spec Traceability Review

Date: 2026-09-23

LANE=P2R-1  
ROLE=PLAN_V2_AUTHORITY_SPEC_TRACEABILITY

## 1. Review boundary

This lane is review-only. No implementation, plan remediation, specification/ruling edit, code/test/schema edit, profile-freeze measurement, environment provisioning, dependency installation/download, build/sign, Generation B, live Stage B, provider/model activity, protected-media access, runtime-policy approval, or Gate promotion was performed or authorized.

Frozen review subject:

- subject SHA: 9062eb3309fd6286088731aa91dbf2fe05f639b8
- plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md
- verified plan blob: e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2
- author verification path: docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v2/author-final-verification.md
- verified author-verification blob: 0acb93ccde067ce6f62f1f026fb6c62cb7baae60

The later metadata-only freeze a8ac7a75bf9bd961561e61531a640a2e5e7d43de was not substituted for the review subject.

## 2. Independent authority and successor verification

### 2.1 Failed-v1 successor relationship

Independent Git comparison from failed-v1 subject 483baf4bdb055111b9ff8e6f57b1a24106314a7e to the v2 review subject showed:

- status: ahead
- ahead_by: 4
- behind_by: 0
- merge base: exactly 483baf4bdb055111b9ff8e6f57b1a24106314a7e
- changed tracked paths across the comparison:
  - docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md
  - docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v2/author-final-verification.md

The failed-v1 plan remains present at the v2 subject with exact blob 18ba38319aa67ed0995cb2cc3f8d04937f188dcc. The v2 plan is therefore a forward successor file, not an in-place mutation of v1.

FAILED_V1_PRESERVED=YES.

### 2.2 Final Revision-18 authority

Independently resolved immutable authority:

- Revision-18 design subject: b4619eb4a9ea37d63ed3f1e459a690648a4c52cb
- spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c
- ruling blob: 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval commit: 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1
- final owner approval blob: 3f6230e8663e4267eddf7cada1608ea5396708b2

The owner-approval object is correctly treated as separately pinned immutable authority rather than falsely asserted to be candidate-lineage content at 9062eb....

The three preserved owner decisions independently resolve to their ruling-declared blobs:

- Option A: 164bec97f720683504bc740c6b4a0abccc85def9 / 0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada
- A2R: 3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd / 591c525ce8d517d8d44e2fa9f8803a19167c2102
- M1R: e7c3bb00fe6133d709506ab441ea1489bc20eaa8 / ccd39d7f31241514e50156a8a68a4d7765d079d2

The governing C² rev-6 file resolves to blob f0d070f6e34ca107c03c8cfd35b79b246110f4a0. Revision 18 and v2 preserve C² amendment required = NO.

The v2 plan also preserves the Revision-18 three-phase separation: candidate-lineage objects, separately pinned immutable authority/review objects, and future integrated-controller authority. Its P2 section says “At the future integrated controller evaluation” and does not claim that the current pre-integration Gate-0 controller already contains the future ruling.

FINAL_REV18_AUTHORITY_BOUND=YES.

### 2.3 Authorization and evidence-state boundary

The plan preserves:

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

Task 16 contains IMPLEMENTATION_AUTHORIZED=YES only as a required field of a future implementation receipt after separate authorization. This is not an authorization leak because Task 16 explicitly states at plan line 1993 that it “does not authorize itself” and “runs only after separate implementation authorization”; §17 lines 2447–2449 separately requires a future explicit implementation authorization naming the accepted plan subject/blob and implementation base.

No plan-review or owner-plan-acceptance wording authorizes profile freeze, venv provisioning, dependency install/download, host scan, build/sign, Generation B, live Stage B, provider/model activity, protected media, runtime policy, or Gate promotion.

BASELINE_NOT_OBSERVED_PRESERVED=YES.  
AUTHORIZATION_BOUNDARIES_PRESERVED=YES.

## 3. Concrete H assessment for P2

Revision-18 P2 (spec line 462) fixes the semantic inputs to H as:

base_controller_commit || applicable_spec_blob || applicable_plan_blob || generation_ordinal

and §7.2 fixes their authoritative sources. The specification does not fix a digest algorithm or byte serialization for H. The v1 moderator classified M01 as plan-only closure with no architecture decision required.

The v2 choice at plan lines 646–660 fixes H as SHA-256 over one domain tag, one NUL, explicit u16 big-endian lengths for the three repository identities, their lowercase ASCII bytes, and a u64 big-endian ordinal. This introduces no producer-selected input, no optional seed, no fifth semantic P2 member, and no runtime selector. The design_record_blob remains in AuthorityTuple for P17/P19 purposes and is not added to the P2 hash preimage.

Assessment: the concrete length-delimited/domain-separated SHA-256 encoding is a lawful implementation closure of the specification-open H, not a Revision-18 architecture widening.

ARCHITECTURE_WIDENING from concrete H = NO.

## 4. Findings

### P2R1-F01 — MATERIAL_BLOCKER — M01/P2 negative test closure is incomplete

Challenged v2 claim:

M01 P2 generation identity is CLOSED_IN_CANDIDATE and the plan-review checklist can mechanically verify the complete exact P2 implementation contract.

Exact v2 plan evidence:

- §6 lines 639–668 correctly binds the four P2 inputs, fixed applicable-plan path, distinct-identity ordinal, concrete H, verifier derivation, lowercase-hex identities, u64 ordinal, and explicitly states at line 667 that overflow or malformed repository identity fails closed.
- Task 5 lines 1249–1291 supplies executable tests for:
  - independent mutation of each of the four normative inputs;
  - fixed applicable-plan source;
  - distinct reachable ordinal;
  - committed identity reuse.
- No Task-5 executable case tests a malformed repository identity.
- No Task-5 executable case tests generation_ordinal below 1, non-integer, u64 overflow, or length-prefix overflow. A full-plan search finds the P2 malformed/overflow rule at §6, but the only explicit P2 test cases are the four-input mutation, path, ordinal-count and reuse tests above. The other overflow tests in the plan concern native-manifest or Mach-O structures, not P2 identity encoding.
- Tier-1 row 3 is named test_tier1_row03_generation_identity_tuple_and_reuse; neither its name nor the Task-13 body adds malformed/overflow P2 cases.

Exact governing Revision-18 evidence:

- P2 at spec line 462 requires verifier-derived four-input identity, distinct reachable ordinal, echo-only S3, and fail-closed reuse.
- §7.2 fixes the exact source of applicable_plan_blob and the future-controller authority tuple.
- Tier-1 row 3 at spec line 2264 requires recomputation plus committed-identity reuse.
- The v2 plan itself adds the concrete H encoding and its malformed/overflow fail-closed preconditions. Once those lower-level constraints are made load-bearing implementation rules, they require executable falsification under this review mission.

Consequence:

The concrete H behavior is sufficiently specified, but M01 is not mechanically test-closed under the requested review criteria. A fresh implementer can implement the declared fail-closed checks without any dedicated RED/GREEN case proving them. P2 therefore lacks complete executable test traceability for the v2-selected encoding.

Repair-authority assessment:

PLAN_REMEDIATION_WITHIN_APPROVED_REV18. No new owner architecture decision and no Revision-18 change is required.

### P2R1-F02 — MATERIAL_BLOCKER — M02/P6 does not executable-test stale and wrong-generation transient handles before the operational leaf

Challenged v2 claim:

M02 positive P6/N5 extraction is fully CLOSED_IN_CANDIDATE, including fail-before-leaf authenticity/lifecycle enforcement for the verifier-owned transient application.

Exact v2 plan evidence:

- §5.7 lines 451–470 defines the correct one-argument production interface:
  extract_s8_from_n4a_application(application: N4ATransientApplication) -> bytes.
- It forbids caller paths/selectors, fixes the private future codesign argv, requires byte-exact stdout, forbids B as subject, and states at line 468 that wrong-generation, consumed/stale/forged handles or subject substitution raise SIGNED_BYTES_NOT_VERIFIER_DERIVED.
- Task 10 lines 1579–1617 provides:
  - one positive exact-S8 test;
  - a forged_application rejection test that proves the private leaf is not called;
  - a commit-B type rejection test.
- Task 10 lines 1620–1632 adds signature, CLI-retargeting, fixed-argv and policy tests, but adds no stale N4ATransientApplication case and no wrong-generation N4ATransientApplication case.
- Task 8 mentions replay/current-copy/second-use/stale-copy cases for the N4A seal capability, which is a different object and different boundary from the N5 N4ATransientApplication subject.

Exact governing Revision-18 evidence:

- P6 at spec line 468 requires the N5 codesign subject to be exactly the verifier-owned, generation-scoped transient sealed application produced by this generation’s N4a; no alternate/caller/producer/B subject may select it.
- Tier-1 row 6 requires substituted/retargeted event-time subjects to fail with SIGNED_BYTES_NOT_VERIFIER_DERIVED and forbids codesign-on-B claims.

Consequence:

The positive interface and no-retarget architecture are closed, but the v2-specific stale/wrong-generation fail-before-leaf promises are not executable-tested. The required generation-scoped property can therefore regress while the concrete Task-10 tests still pass.

Repair-authority assessment:

PLAN_REMEDIATION_WITHIN_APPROVED_REV18. No architecture decision is required.

### P2R1-F03 — MATERIAL_BLOCKER — M03 row-21 prose is semantically correct, but the concrete negative re-observation test is not mechanically bound to production call sites

Challenged v2 claim:

M03 Tier-1 row 21 is CLOSED_IN_CANDIDATE as a dedicated executable retained-evidence-only contract.

Exact v2 plan evidence:

- §11 lines 941–953 states the correct row-21 semantic obligations: B remeasurement, exact S8 from S13, exact verifier-produced S1 from parent S7, §10.3 policy reconstruction, type-strict P7/P8, retained event-time provenance as a record, no host/census/otool/live-build/codesign invocation, B1 metadata only, B never a codesign subject, and no historical N5 re-observation claim.
- Task 13 lines 1813–1825 supplies the concrete row-21 RED test.
- That test monkeypatches attributes named host_dependency_observer and codesign_leaf on retained_row21_fixture, but calls evaluate_row21_retained_reverification with only retained_row21_fixture.subject. The plan defines no load-bearing interface connecting those fixture attributes to the production evaluator call graph.
- The concrete test does not instrument the actual production host/census/otool/live-build/codesign call sites named by §11 item 8.
- The concrete test also has no explicit assertion that the retained event-time provenance result was read and preserved as a record; §11 item 7 exists only as prose.
- Making the repository-retained subject itself carry test callbacks would contradict §11’s requirement that row 21 construct only repository-retained subjects, so the missing call-site binding cannot be presumed from the fixture name.

Exact governing Revision-18 evidence:

- Tier-1 row 21 at spec line 2282 requires repository-only B/S13/parent-S7 remeasurement, exact P7/P8 re-evaluation, confirmation of the retained event-time provenance result, and zero historical host re-observation, B1-as-gate, or codesign re-execution claims.
- §14.2 makes row 21 a mandatory re-verification row outside P22, not optional commentary.
- §8.7/I-9 distinguishes retained arithmetic re-evaluation from physical re-observation of historical N4a/N5 events.

Consequence:

The semantic design is preserved, but the explicit executable test shown by the plan can pass without proving that production row-21 evaluation cannot invoke the forbidden observation/operational surfaces. The previously failed-v1 M03 mechanical closure is therefore not fully closed.

Repair-authority assessment:

PLAN_REMEDIATION_WITHIN_APPROVED_REV18. No architecture decision is required.

## 5. P1–P25 implementation/test traceability

The table below is an independent review of the owning task body and executable test surface, not acceptance of token occurrence.

| Predicate | Implementation owner | Concrete executable test owner | P2R-1 assessment |
|---|---|---|---|
| P1 | Task 5 authority | test_evidence_authority.py + row 1 | CLOSED |
| P2 | Task 5 authority | test_evidence_authority.py + row 3 | BLOCKED — P2R1-F01 |
| P3a | Task 8 boundary + Task 13 gate | test_evidence_boundary.py + row 2 | CLOSED |
| P3b | Task 6 snapshot + Task 13 gate | test_evidence_snapshot.py + row 2 | CLOSED |
| P4 | Task 8 boundary + Task 13 gate | test_evidence_boundary.py + row 4 | CLOSED |
| P5a | Task 9 seal | test_evidence_seal.py + row 5 | CLOSED |
| P5b | Task 9 seal + Task 12 results | test_evidence_seal.py + test_evidence_results.py | CLOSED |
| P6 | Task 10 N5 extractor | test_evidence_s8.py + row 6 | BLOCKED — P2R1-F02 |
| P7 | Task 10 policy | test_evidence_s8.py + rows 7/21 | Core predicate owner/test CLOSED; retained row-21 audit blocked by P2R1-F03 |
| P8 | Task 10 exact S8 + Task 12 package | test_evidence_s8.py + rows 7/21 | Core predicate owner/test CLOSED; retained row-21 audit blocked by P2R1-F03 |
| P9 | Task 12 S11 | test_evidence_results.py + row 8 | CLOSED |
| P10 | Task 10 policy | test_evidence_s8.py + row 9 | CLOSED |
| P11 | Task 9 projection/seal | test_evidence_projection.py + row 10 | CLOSED |
| P12 | Task 9 projection | test_evidence_projection.py + row 11 | CLOSED |
| P13 | Task 9 privacy | test_evidence_projection.py + row 11 | CLOSED |
| P14 | Task 12 reproducibility | test_evidence_results.py + row 12 | CLOSED |
| P15 | Task 12 reproducibility | test_evidence_results.py + row 12 | CLOSED |
| P16 | Task 12 result order | test_evidence_results.py + row 13 | CLOSED |
| P17 | Task 11 arm d + Task 12 record | test_evidence_references.py + test_evidence_results.py + row 13 | CLOSED |
| P18a | Task 7 anchor | test_evidence_anchor.py + row 14 | CLOSED |
| P18b | Task 7 anchor | test_evidence_anchor.py + row 14 | CLOSED |
| P18c | Task 7 anchor + Task 12 S11 | test_evidence_anchor.py + test_evidence_results.py + row 14 | CLOSED |
| P19 | Task 11 references | test_evidence_references.py + row 15 | CLOSED |
| P20 | Task 11 retention | test_evidence_retention.py + row 16 | CLOSED |
| P21 | Task 12 package | test_evidence_package.py + row 16 | CLOSED |
| P22 | Task 13 gate | test_evidence_gate.py + row 19 | CLOSED |
| P23 | Task 13 coverage | test_evidence_gate.py + row 20 | CLOSED |
| P24 | Task 6 snapshot | test_evidence_snapshot.py + row 17 | CLOSED |
| P25 | Tasks 2, 3, 6, 13 | Mach-O/runtime/snapshot/adversarial tests + row 18 | CLOSED |

Because P2 and P6 have material executable-test gaps, P1_P25_COVERAGE_CLOSED=NO.

## 6. Tier-1 rows 1–21 traceability

The v2 plan names all 21 test contracts and Task 13 owns their executable gate surface. Rows 1–18 are declared CAPABILITY; row 19 AGGREGATE/P22; row 20 CLOSURE/P23; row 21 REVERIFICATION with no predicate id and outside P22. Rows 2/4 explicitly distinguish pre-entry capability from generation/later retained S9 + parent-S7 event evidence.

| Row | Contract | Assessment |
|---|---|---|
| 1 | test_tier1_row01_authority_echo_coherence | CLOSED |
| 2 | test_tier1_row02_phase_aware_s1_binding | CLOSED |
| 3 | test_tier1_row03_generation_identity_tuple_and_reuse | BLOCKED by P2R1-F01 for full v2 P2 encoding falsification |
| 4 | test_tier1_row04_phase_aware_s2_signer_binding | CLOSED |
| 5 | test_tier1_row05_n4a_n4b_continuity_and_oracle_isolation | CLOSED |
| 6 | test_tier1_row06_n5_subject_is_exact_n4a_transient_application | BLOCKED by P2R1-F02 for stale/wrong-generation fail-before-leaf closure |
| 7 | test_tier1_row07_exact_s8_and_type_strict_policy | CLOSED |
| 8 | test_tier1_row08_s11_policy_result_record | CLOSED |
| 9 | test_tier1_row09_entitlement_key_closure | CLOSED |
| 10 | test_tier1_row10_signing_identity_drift | CLOSED |
| 11 | test_tier1_row11_projection_elision_and_privacy | CLOSED |
| 12 | test_tier1_row12_reproducibility_and_nonvacuity | CLOSED |
| 13 | test_tier1_row13_result_order_and_design_record | CLOSED |
| 14 | test_tier1_row14_anchor_bytes_immutability_digests | CLOSED |
| 15 | test_tier1_row15_p19_four_reference_arms | CLOSED |
| 16 | test_tier1_row16_p20_p21_retention_and_additivity | CLOSED |
| 17 | test_tier1_row17_c2_envelope_acceptance | CLOSED |
| 18 | test_tier1_row18_p25_and_all_316_adversarial_rows | CLOSED |
| 19 | test_tier1_row19_phase_aware_p22_conjunction | CLOSED |
| 20 | test_tier1_row20_p23_self_excluding_coverage | CLOSED |
| 21 | test_tier1_row21_retained_evidence_reverification_only | BLOCKED — P2R1-F03 |

TIER1_ROWS_1_21_CLOSED=NO.

## 7. No architecture widening

No prohibited widening was found.

Verified v2 boundaries:

- no new evidence class;
- no new DAG node;
- N4ABoundaryPrimitive remains exactly five retained fields;
- P19 remains exactly four ReferenceClass values;
- P20 remains exactly two RetentionMode values;
- all-zero -4/-6 remain structural state outside P20, not a third mode;
- OPTIONAL_TOOL_SEED_REGISTRY_V1 remains empty;
- no new native format;
- M1R production classifier remains bytes-only with no parser selector;
- no runtime baseline selector;
- no target-safety predicate resurrection;
- no expanded raw-census/host-discovery retention;
- C² amendment remains NO.

ARCHITECTURE_WIDENING=NO.

## 8. Lane verdict

The authority/successor/evidence/authorization surfaces pass, and the concrete H choice is a lawful implementation closure. However, three plan-level mechanical test-closure defects remain on exactly the surfaces this lane was asked to falsify: P2 malformed/overflow behavior, P6 stale/wrong-generation transient handles, and row-21 no-reobservation/provenance instrumentation.

These findings require no architecture decision and do not justify changing Revision 18. They prevent this lane from certifying the v2 plan as mechanically closed.

LANE_VERDICT=BLOCKED.

## 9. Terminal state

LANE=P2R-1  
ROLE=PLAN_V2_AUTHORITY_SPEC_TRACEABILITY  
PLAN_REVIEW_SUBJECT_SHA=9062eb3309fd6286088731aa91dbf2fe05f639b8  
PLAN_BLOB=e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2  
BRANCH=review/gate0-rev18-plan-v2-r1-authority-v1  
BASE_VERIFIED=YES  
LANE_VERDICT=BLOCKED  
MATERIAL_FINDINGS=P2R1-F01,P2R1-F02,P2R1-F03  
NONBLOCKING_FINDINGS=NONE  
ARCHITECTURE_DECISION_FINDINGS=NONE  
FINAL_REV18_AUTHORITY_BOUND=YES  
FAILED_V1_PRESERVED=YES  
M01_P2_CLOSED=NO  
M02_P6_CLOSED=NO  
M03_ROW21_CLOSED=NO  
P1_P25_COVERAGE_CLOSED=NO  
TIER1_ROWS_1_21_CLOSED=NO  
BASELINE_NOT_OBSERVED_PRESERVED=YES  
AUTHORIZATION_BOUNDARIES_PRESERVED=YES  
ARCHITECTURE_WIDENING=NO  
PLAN_MUTATED=NO  
SPEC_MUTATED=NO  
IMPLEMENTATION_AUTHORIZED=NO
