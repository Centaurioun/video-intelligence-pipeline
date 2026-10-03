# Gate-0 Revision-11 Remediation — Checkpoint B

**Run:** `run-20260922-gate0-rev11-remediation-v1`  
**Role:** `G0_REV11_REMEDIATION_AUTHOR`  
**Parent checkpoint:** `b19e5f73312fcf13d578b900e0f4f9323ddca299`

## B.1 Specification remediation completed

The Revision-11 specification now identifies failed Revision 10
`47f4456ef813c081f26297237a0801358b5da7fe` /
`da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb` as its immediate historical predecessor and consumes the
new formal successor ruling rather than treating the failed Revision-10 ruling as current authority.

## B.2 RR10 closure mechanisms authored

- **RR10-1-F01:** new ruling carries formal `decision_record_id`, `record_class`, `authority`,
  `authority_evidence_class`, and `supersedes` naming the root decision-record id.
- **RR10-1-NB01:** candidate/review-time static authority verification is separated from future
  post-approval/post-integration `base_controller_commit` resolution. V-21 is a candidate-lineage
  `DOCUMENT_CHECK`, not `MACHINE_AVAILABLE_NOW`.
- **RR10-2-F01:** Tier-1 invokes the same production boundary entry point, exact governed measurement call
  site, exact immutable handoff object and same post-return code identity. Only the leaf measurement
  primitive may be substituted. Test/production split, post-return recomputation and alternate-scalar
  helper mutations must fail.
- **RR10-2-F02:** sentinel implementation is test-surface-only. Production CLI, environment,
  artifact/schema, runtime-policy, producer, build/runtime-adapter and production feature/config surfaces
  are enumerated and must expose no oracle/measurer selector.
- **RR10-2-NB01:** duplicate/current capability copy, second use after successful consumption and stale
  duplicate after original consumption are explicit fail-closed falsifiers.
- **RR10-3-F01:** `VERIFIER_DERIVED_DEPENDENCY_INVENTORY_V1` derives membership/cardinality/order from
  exact verifier-governed tool/runtime subjects before S1 freeze. S1 is verifier-produced. Extra, missing,
  reordered, duplicate, 1,000-entry expansion and producer-list mismatch fixtures fail.
- **RR10-3-NB-01:** plist semantic equality is type-strict; Boolean `true` is not numeric `1`; arrays
  remain arrays; coercion is forbidden; wrong-type fixtures are required.
- **RR10-3-NB-02:** frozen recovery implementation plan is unchanged and remains stale lower-authority
  material.

## B.3 Contract-preservation checks

Direct base-vs-candidate comparison established that the complete predicate rows for **P3a, P3b, P4,
P19 and P20 are byte-identical** to failed Revision 10. No new DAG node, retained witness, runtime nonce,
sixth primitive field, P19 class or P20 mode was introduced.

The future authority tuple retains the exact pre-existing C²-v3
`applicable_plan_blob` source:
`docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`.
An intermediate author draft that generalized that source was rejected before commit as unauthorized
architecture widening.

## B.4 Safety preservation

No implementation/code/schema/test path was edited. No build/sign, `codesign`, Generation B, live Stage
B, provider/model call, download, network egress, protected/archive media operation, runtime-policy
approval or Gate promotion occurred.

`CHECKPOINT_B_READY_FOR_COMMIT=YES`

This checkpoint is author-side evidence only and is not independent certification.
