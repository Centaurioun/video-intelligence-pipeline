# RR18-1 — Independent Authority / C² / Mechanical Preservation Review

Lane: RR18-1  
Role: AUTHORITY_C2_MECHANICAL_PRESERVATION  
Review subject: b4619eb4a9ea37d63ed3f1e459a690648a4c52cb  
Spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c  
Branch: review/gate0-rev18-r1-authority-c2-v1  
Mode: review-only; no implementation, remediation, runtime measurement, dependency activity, build/sign, Generation B, live Stage B, runtime-policy approval, or Gate promotion.

## Verdict

PASS. No MATERIAL_BLOCKER, NONBLOCKING, or NEEDS_ARCHITECTURE_DECISION finding was established.

RR18-2 owns detailed adversarial review of the new resolver/classifier semantics. This lane tested formal authority, C²/mechanical closure, evidence lifecycle, and preservation of already-passed RR17 surfaces.

## Frozen identities

The exact review-subject spec resolves to 21e651503bff6dc2b369ad45923d16a3af8adf1c. The Revision-18 ruling resolves to 97c8c7e0ebddad715bf1002a44d71720965735d9. Moderator intake resolves at c3e0791fe373d5186c9e985fc006dbfdf3dca602 to a1eaae88e176635f3b17cb0ea7a338274af74e44. Governing C² resolves to f0d070f6e34ca107c03c8cfd35b79b246110f4a0. The frozen recovery plan resolves to 827ad4e19f56812562dc93376a36f33204800a8d.

Before this memo write, the review branch was identical to the frozen subject: zero commits ahead/behind and the merge base was exactly b4619eb4a9ea37d63ed3f1e459a690648a4c52cb.

## Formal ruling projection

I independently parsed the normative ruling table and labelled canonical JSON projection.

- formal fields: 108
- JSON keys: 108
- formal-only fields: 0
- JSON-only fields: 0
- parse errors: 0
- value mismatches: 0
- type mismatches: 0

The root supersession id remains GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20; its root ruling independently resolves to blob 8259d48aac1bac40878a5288fc70e95f353431ac. The immediate predecessor is Revision 17 at dc861c25600335c5b23fc7b09ea4fec51ef34144, spec blob 6be127319148c38aa8ebcbeb07055eff932e96e4 and predecessor-ruling blob 2aaa56f0e3fc911321a558c36c00787d0e280a6b.

All execution/runtime authorization fields remain negative. Formal supersession and canonical projection are closed.

## Owner decisions and authority phases

The immutable owner tuples independently resolve exactly:

- Option A: 164bec97f720683504bc740c6b4a0abccc85def9 / 0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada / G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
- A2R: 3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd / 591c525ce8d517d8d44e2fa9f8803a19167c2102 / G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1
- M1R: e7c3bb00fe6133d709506ab441ea1489bc20eaa8 / ccd39d7f31241514e50156a8a68a4d7765d079d2 / G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1

Candidate-lineage objects, separately pinned owner/reviewer/moderator objects, and future integrated-controller authority remain distinct. P19(d) remains future-controller-bound. The current controller branch still exposes Revision 7 at this spec path, not Revision 18.

## C²

The C² blob is byte-identical between Revision 17 and Revision 18: f0d070f6e34ca107c03c8cfd35b79b246110f4a0. Its signing-identity policy, bundle-identifier policy, designated-requirement form, same-renderer entitlement policy, and no-network-entitlement-widening requirements are therefore unchanged. Revision 18 introduces no implementation delta and does not widen those boundaries.

C2_AMENDMENT_REQUIRED=NO.

## Fresh mechanical derivation

- nodes: 12
- conditional nodes: 0
- stages: 9
- sub-stages: 5
- rank groups: 10
- dependency edges: 28
- equal-rank non-edges: 3
- predicates: 29
- distinct failure codes: 29
- verification checks: 21
- Tier-1 gate rows: 21
- Tier-1 adversarial-matrix data rows: 316
- load-bearing tables: 14
- P19 classes: 4
- P20 modes: 2
- Mode-B keys: 2
- numeric load-command policy rows: 54
- accepted numeric commands: 43
- structural-validator rows: 43
- Header64 rows: 8

The 316 matrix count was independently derived across the full §14.2.1 heading-bounded matrix. A naive blank-line-terminated Markdown parser yields 172 and is wrong; the full region contains one header, one separator, and 316 data rows.

Graph checks: zero self edges, zero non-decreasing/future edges, zero rank-column mismatches, zero duplicate edges. The mechanically enumerated equal-rank pair set equals TABLE-NONEDGES exactly.

Predicate/failure closure: 29 predicate failure codes and 29 TABLE-CODES values have exact set equality; no duplicates or unmapped codes. Tier-1 coverage has no unguarded predicate; row 19 names P22, row 20 names P23, and row 21 intentionally carries no predicate. S5/S6 remain absent, OD-1(a) is not live, and historical B1 is not a future pass condition.

## RR17-3 and parser preservation

The accepted numeric-policy set and structural-validator set are each 43 unique values with exact set equality. Header64 has 8 rows.

Revision-17 to Revision-18 byte comparison shows these blocks unchanged: Header64 table, complete FAT outer grammar, numeric load-command policy, structural command table, and context-sensitive deterministic fixed point. Thus the 32-byte Header64 layout, CPU type/subtype requirements, offset-32 load-command origin, FAT grammar, 54/43/43 closure, accepted/structure bijection, and same-byte/context surfaces passed by RR17-3 are preserved. The new M1R ordinary-file wrapper alters entry layering only.

RR17_3_PASS_PRESERVED=YES.

## P19 / P20, lifecycle, privacy

P19 remains exactly four classes. P20 remains exactly two verifier-assigned modes. The Mode-B key set remains exactly requirements_blob_sha256 and cms_signature_blob_sha256. No producer/runtime retention selector is introduced.

Current state remains PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED and GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE. No lock digest, synthetic fixture, static verification, or reviewer result is promoted to baseline. A future profile-freeze still requires separate owner authorization, and measured digest/count still requires later narrow owner pinning before seed authority.

Revision 17 and Revision 18 carry the same privacy rule that Census-A/B namespace rows, raw symlink targets, absolute Python roots, traversal state, ordinary non-native content, and Census-A native byte images are transient and not retained evidence/DAG/P19 surfaces. No new DAG node or retention class appears.

The frozen recovery plan is byte-identical across Revision 17 and Revision 18 and remains stale lower-authority material.

## Findings

MATERIAL_BLOCKER: NONE  
NONBLOCKING: NONE  
NEEDS_ARCHITECTURE_DECISION: NONE

## Terminal state

LANE=RR18-1  
ROLE=AUTHORITY_C2_MECHANICAL_PRESERVATION  
REVIEW_SUBJECT_SHA=b4619eb4a9ea37d63ed3f1e459a690648a4c52cb  
REVIEW_SUBJECT_BLOB=21e651503bff6dc2b369ad45923d16a3af8adf1c  
BRANCH=review/gate0-rev18-r1-authority-c2-v1  
BASE_VERIFIED=YES  
LANE_VERDICT=PASS  
MATERIAL_FINDINGS=NONE  
NONBLOCKING_FINDINGS=NONE  
ARCHITECTURE_DECISION_FINDINGS=NONE  
FORMAL_SUPERSESSION_CLOSED=YES  
CANONICAL_PROJECTION_CLOSED=YES  
AUTHORITY_PHASE_SEPARATION_CLOSED=YES  
OWNER_DECISION_FIDELITY=YES  
C2_AMENDMENT_REQUIRED=NO  
DERIVED_NODE_COUNT=12  
DERIVED_EDGE_COUNT=28  
DERIVED_PREDICATE_COUNT=29  
DERIVED_FAILURE_CODE_COUNT=29  
DERIVED_VERIFICATION_CHECK_COUNT=21  
DERIVED_TIER1_GATE_ROW_COUNT=21  
DERIVED_TIER1_ADVERSARIAL_ROW_COUNT=316  
NUMERIC_LOAD_COMMAND_POLICY_ROW_COUNT=54  
ACCEPTED_LOAD_COMMAND_COUNT=43  
LOAD_COMMAND_STRUCTURE_ROW_COUNT=43  
MACHO_HEADER_TABLE_ROW_COUNT=8  
ACCEPTED_STRUCTURE_SET_BIJECTION=CLOSED  
P19_CLASS_COUNT=4  
P20_MODE_COUNT=2  
NOT_OBSERVED_DISCIPLINE_CLOSED=YES  
PROFILE_FREEZE_AUTHORITY_SEPARATE=YES  
LATER_OWNER_PINNING_REQUIRED=YES  
GENERATION_B_BLOCKED_STATE_CLOSED=YES  
RR17_3_PASS_PRESERVED=YES  
PRIVACY_RETENTION_CLOSED=YES  
MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-independent-review-v1/lanes/RR18-1-authority-c2-mechanical.md  
SPEC_MUTATED=NO  
RULING_MUTATED=NO  
PLAN_MUTATED=NO  
IMPLEMENTATION_AUTHORIZED=NO  
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED=NO  
GENERATION_B_EXECUTED=NO  
LIVE_STAGE_B_EXECUTED=NO

Memo commit/blob are forward identities and are reported after this file is committed.
