# Gate-0 Revision-18 Implementation Plan v2 — Author Final Verification

Date: 2026-09-23

## Candidate identity

- role: G0_REV18_PLAN_V2_REMEDIATION_AUTHOR
- branch: planning/gate0-rev18-implementation-plan-v2
- base SHA: 483baf4bdb055111b9ff8e6f57b1a24106314a7e
- failed v1 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md
- failed v1 plan blob: 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
- v2 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md
- v2 plan blob: e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2

The review-subject SHA is the commit that adds this memo on top of the v2 plan candidate. It is recorded exactly in the later candidate-freeze record. The later freeze commit is not the review subject.

## Authority verification

Verified exact immutable objects:

- Revision-18 spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c
- Revision-18 ruling blob: 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval commit: 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1
- final owner approval blob: 3f6230e8663e4267eddf7cada1608ea5396708b2
- moderator convergence commit: 6628877f406dce17faf6c55bdf9069822b8a148e
- moderator convergence blob: aa1c5c52086a1841dbbca49e5a4da36990091365
- PR18-1 blob: e0f7ae1a1c3f4476732a7a8eae21f74cf5c5e831
- PR18-2 blob: 732e15a5365efa693b9cd2ab53fa7a0120507666
- PR18-3 blob: 2221c27daf6f430638177dc11c639a8f48e670a1

The owner approval is correctly treated as separately pinned authority rather than assumed to exist at the candidate branch HEAD.

Before this memo, comparison from the required base to the v2 branch showed one changed path only: the new v2 plan. The historical v1 plan, Revision-18 spec and ruling remained byte-identical to their declared blobs.

## Mechanical plan verification

Fresh machine checks over the exact v2 plan blob reported:

- unresolved work-marker scan: PASS
- unresolved interface-placeholder scan: PASS
- M01–M16 mapping present: PASS
- N01–N02 mapping present: PASS
- predicate owner/test rows: 29, PASS
- P1–P25 token coverage: PASS
- Tier-1 named executable rows: 21, PASS
- 316-row normative/mapped/unique/no-extra matrix obligations present: PASS
- duplicate writer ownership: NONE
- task count in dependency graph: 16
- dependency graph acyclic: YES
- Task 5 depends on Task 4 Git plumbing: YES
- Task 9 depends on Task 7 S7 anchor: YES
- Task 12 depends on Task 13: NO
- Task 13 depends on Task 12: YES
- Task-12/Task-13 cycle: ABSENT
- required cross-task signatures/types present: PASS
- behavior tasks 1–15 each have RED content, exact RED command, expected RED reason, minimal implementation step, exact GREEN command, expected GREEN result, exact git add and exact commit command: PASS
- final verification command closure FV1–FV8 present: PASS
- post-review full verification rerun present: PASS

## Accepted material blocker closure

### M01 — P2 generation identity

CLOSED_IN_CANDIDATE.

The plan binds generation identity to exactly base_controller_commit, applicable_spec_blob, applicable_plan_blob and generation_ordinal; applicable_plan_blob is resolved only from docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md at the future integrated controller commit; ordinal is one plus distinct committed reachable generation identities. H is fixed as SHA-256 over a completely specified length-delimited/domain-separated encoding. Independent input falsification and committed-identity reuse tests are required. Producer echoes define no tuple member.

### M02 — positive P6/N5 extraction

CLOSED_IN_CANDIDATE.

The exact production API extract_s8_from_n4a_application(application) accepts only the verifier-owned N4ATransientApplication. It accepts no app/bundle path. The fixed private production leaf performs the future codesign -d --entitlements :- extraction; tests instrument only that leaf in-process and do not execute real codesign. Positive subject binding, substituted-subject rejection, no CLI retargeting, exact S8 bytes and B-is-not-subject are explicit tests.

### M03 — Tier-1 row 21

CLOSED_IN_CANDIDATE.

A dedicated named row-21 test remeasures retained B subjects, reads exact S8 from S13, reads exact verifier-produced S1 from parent S7, reconstructs the §10.3 policy and reruns type-strict P7/P8. It forbids historical host dependency re-observation, historical B1 as a current gate, codesign re-execution against B and historical N5 event re-observation.

### M04 — make_thin_arm64

CLOSED_IN_CANDIDATE.

The helper is defined before first use with exact signature and exact 32-byte little-endian Header64 layout followed by the supplied command region.

### M05 — Task 4 / Task 5 dependency

CLOSED_IN_CANDIDATE.

Git plumbing is Task 4 and is an explicit predecessor of Task 5 authority/P2.

### M06 — Task 9 requires S7

CLOSED_IN_CANDIDATE.

Task 9 explicitly depends on Task 7.

### M07 — Task12/Task13 cycle

CLOSED_IN_CANDIDATE.

Tier1 row/result types are Task-1-owned. Task 12 serializes an already-computed typed result and tests with synthetic typed gate states. Task 13 later implements the evaluator. Task 14 wires the actual verifier result into S11. The graph is acyclic.

### M08 — exact interfaces

CLOSED_IN_CANDIDATE.

The plan gives exact callable/type/error contracts for S7 create/verify, Git primitives, P19, P20, Tier-1 row/state/result types and evaluators, N4a capability/transient application, N4a-to-shell adapter, positive N5 extraction, seal, S8 and result/package boundaries.

### M09 — N4a-to-shell adapter

CLOSED_IN_CANDIDATE.

The owning module, exact signature, exact S2 object, verifier-owned destination, verifier-owned signing identity, environment sanitization/injection rule, subprocess invocation rule, returned transient type and failure behavior are specified. Static/in-process tests do not execute Swift or codesign.

### M10 — task-local TDD closure

CLOSED_IN_CANDIDATE.

Every behavior-changing Task 1–15 has the complete RED/GREEN/commit sequence required by writing-plans.

### M11 — final verification commands

CLOSED_IN_CANDIDATE.

Task 16 contains one exact fail-fast G0_REV18_VERIFY block covering the new suite, full Gate-0 regression, static forbidden-side-effect scan, runtime-claim honesty scan, exact changed-path comparison, immutable protected surface/blob checks, shell syntax, placeholder/interface scan, plus mandatory post-review and post-receipt reruns.

### M12 — no parser injection

CLOSED_IN_CANDIDATE.

Production M1R_NATIVE_CANDIDATE_CLASSIFIER_V1 accepts bytes only. Supported magic calls exactly MACHO_NATIVE_CONTAINER_PARSE_V1. RR18-2-N01 contains lengths 0,1,2,3 with NON_NATIVE and parser-call count zero via test-process instrumentation of the fixed call site.

### M13 — exact native manifest serialization

CLOSED_IN_CANDIDATE.

The plan copies the exact NUL/u64/u16/u32/raw-digest serialization and explicitly requires no separator and no newline. Overflow, duplicate-row and traversal-order invariance tests are required.

### M14 — exact 32-hop semantics

CLOSED_IN_CANDIDATE.

The plan encodes the exact counter/check/increment/repeat order and explicit 31/32/attempted-33rd, cycle-precedence, fresh-path, stricter-host and looser-host assertions.

### M15 — complete N4a oracle isolation

CLOSED_IN_CANDIDATE.

All Revision-18 A/B/C domains are enumerated without shortening. Required measurer-parameter, setter and registry falsifiers are retained. Test oracle/sentinel evidence is explicitly non-retained and non-event evidence.

### M16 — row-preserving 316 matrix

CLOSED_IN_CANDIDATE.

The frozen spec table is parsed through immutable Git object identity; rows receive deterministic REV18-ADV-001 through REV18-ADV-316 pytest identities. Normative count, mapping count, uniqueness, no-unmapped and no-extraneous assertions are mandatory. Accepted command structural malformed variants remain row-preserving rather than collapsing to one valid fixture.

## Nonblocking closure

### N01 — .gitignore

CLOSED_IN_CANDIDATE.

Task 15 unconditionally adds exactly .stage-b-build/.

### N02 — N4a primitive wording

CLOSED_IN_CANDIDATE.

The retained primitive is exactly format plus four measured scalar fields. Same-invocation continuity is transient/private state, not a retained sixth field. The ambiguous retained-continuity-metadata wording is absent.

## Preserved authority/evidence state

- C² amendment required: NO
- Option A: PRESERVED
- A2R: PRESERVED
- M1R: PRESERVED
- P19 reference classes: exactly 4
- P20 retention modes: exactly 2
- Tier-1 rows 1–21: covered
- adversarial matrix rows: 316
- RR18-2-N01: explicitly covered
- target-safety predicate resurrection: NO

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

## Activity honesty

IMPLEMENTATION_AUTHORIZED=NO

IMPLEMENTATION_EXECUTED=NO

PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO

VENV_PROVISIONING_EXECUTED=NO

DEPENDENCY_INSTALL_EXECUTED=NO

BUILD_SIGN_EXECUTED=NO

GENERATION_B_EXECUTED=NO

LIVE_STAGE_B_EXECUTED=NO

PROVIDER_MODEL_ACTIVITY=NO

PROTECTED_MEDIA_TOUCHED=NO

INDEPENDENT_CERTIFICATION_CLAIMED=NO

## Author disposition

M01_M16_STATUS=CLOSED_IN_CANDIDATE

N01_N02_STATUS=CLOSED_IN_CANDIDATE

TASK_GRAPH_ACYCLIC=YES

P1_P25_PLAN_COVERAGE=CLOSED

TIER1_ROWS_1_21_PLAN_COVERAGE=CLOSED

ADVERSARIAL_MATRIX_ROWS=316

ADVERSARIAL_MATRIX_MAPPING=CLOSED

RR18_2_N01_TEST_OBLIGATION=CLOSED

TERMINAL_STATE=READY_FOR_INDEPENDENT_PLAN_REVIEW
