# Gate-0 Revision-18 Implementation Plan v3 — Author Final Verification

Date: 2026-09-23

## Candidate identity

ROLE=G0_REV18_PLAN_V3_REMEDIATION_AUTHOR

BRANCH=planning/gate0-rev18-implementation-plan-v3

BASE_SHA=9062eb3309fd6286088731aa91dbf2fe05f639b8

FAILED_V2_PLAN_BLOB=e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2

NEW_PLAN_PATH=docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md

NEW_PLAN_BLOB=aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6

The review-subject SHA is the commit that adds this memo on top of the complete v3 plan candidate. It is recorded forward-only in the later candidate-freeze record. The later freeze commit is metadata only and is not the review subject.

## Authority verification

Verified exact immutable objects:

- Revision-18 spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c
- Revision-18 ruling blob: 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval commit: 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1
- final owner approval blob: 3f6230e8663e4267eddf7cada1608ea5396708b2
- moderator convergence commit: 7737e5ea00b587edfe6bb8d46f00cf72a182e334
- moderator convergence blob: f95b61637c80cb6048016ac35285e83417355a05
- P2R-1 blob: 1f4f1ca3cc718a968d12a2495ee7ee7766d9fb20
- P2R-2 blob: a5f202bff458a06646608599b0795f891f428f05
- P2R-3 blob: 0dd741de049ae51dfaa8ef528a3bc7458479dcaa
- failed v1 plan blob: 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
- failed v2 plan blob: e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2

Option-A, A2R and M1R remain the exact final owner-approved architecture families. C² amendment required remains NO.

## Mechanical branch verification before this memo

Comparison from required base 9062eb3309fd6286088731aa91dbf2fe05f639b8 to the completed v3-plan head showed exactly one changed path:

docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md

The plan blob was aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6 and contained 2641 added lines.

Historical v1 plan, failed v2 plan, Revision-18 spec and ruling remained byte-identical to their required blobs. Final owner approval and all three v2 reviewer memos were independently re-resolved at their pinned commits and matched their required blobs.

## Six-Cycle author refinement

### 1. FACTUAL

PASS.

The exact authority, failed-plan, moderator and source-reviewer objects were re-resolved. Current runtime/profile state remains:

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

No current profile digest/member count was invented.

### 2. CONSISTENCY

PASS.

V3-01 through V3-20 each appear in the plan closure map and are bound to concrete sections/tasks/tests. V2 closed surfaces are explicitly preserved. P1–P25 and Tier-1 rows 1–21 retain phase/capability/event separation.

### 3. CONTRACT

PASS.

The plan declares exact shared production types for failure codes, native classification, canonicalization, census rows, native manifests, filesystem protocol, Mach-O parser objects, frozen artifacts, authority/snapshot inputs, P19, P20, opaque N4a handles, S8, result/package and Tier-1 interfaces.

The plan contains no caller-supplied measurement_only_digest_keys or equivalent P20 closed-set input. Production MEASUREMENT_ONLY_DIGEST_KEYS is exactly the two Revision-18 members.

The retained N4a primitive is exactly five fields.

Production M1R_NATIVE_CANDIDATE_CLASSIFIER_V1 accepts bytes only.

### 4. EXECUTABILITY / TDD

PASS.

Tasks 1–15 each mechanically contain:

- exact files;
- dependency set;
- concrete RED content;
- exact RED command;
- expected RED reason;
- exact minimal implementation;
- exact GREEN command;
- expected GREEN result;
- exact git add;
- exact git commit.

Task 16 defines FV1 through FV8, independent code review, accepted-remediation rerun and post-receipt rerun.

### 5. SECURITY / PROVENANCE

PASS.

The plan includes:

- complete P2 pre-hash malformed/overflow rejection;
- exact 32-hop/cycle competing case;
- 21-case stable-census executable matrix;
- empty-origin build environment;
- exact S1 object to renderer to produced S2 object to signer chain;
- module-private verifier provenance guard for destination/signing/capability/application;
- exact-type forged/stale/replayed/substituted N5 handle rejection before leaf;
- path/symlink origin checks;
- complete A/B/C oracle-inspection manifest;
- production-call-site row-21 monkeypatching;
- exact two-member P20 Mode-B constant;
- 316 behavior-executing adversarial descriptors;
- positive side-effect/import/call-site allowlist;
- structural shell-contract proof with no shell execution.

### 6. HANDOFF / CONVERGENCE

PASS.

The plan remains inside approved Revision 18. No architecture reconsideration trigger was found. The task graph is explicitly topologically ordered and every dependency points to an earlier task. Exclusive writer table contains no intended duplicate writer path. Historical tests/gate0/conftest.py is not a write path.

## V3-01 through V3-20 author disposition

V3-01=CLOSED_IN_CANDIDATE
V3-02=CLOSED_IN_CANDIDATE
V3-03=CLOSED_IN_CANDIDATE
V3-04=CLOSED_IN_CANDIDATE
V3-05=CLOSED_IN_CANDIDATE
V3-06=CLOSED_IN_CANDIDATE
V3-07=CLOSED_IN_CANDIDATE
V3-08=CLOSED_IN_CANDIDATE
V3-09=CLOSED_IN_CANDIDATE
V3-10=CLOSED_IN_CANDIDATE
V3-11=CLOSED_IN_CANDIDATE
V3-12=CLOSED_IN_CANDIDATE
V3-13=CLOSED_IN_CANDIDATE
V3-14=CLOSED_IN_CANDIDATE
V3-15=CLOSED_IN_CANDIDATE
V3-16=CLOSED_IN_CANDIDATE
V3-17=CLOSED_IN_CANDIDATE
V3-18=CLOSED_IN_CANDIDATE
V3-19=CLOSED_IN_CANDIDATE
V3-20=CLOSED_IN_CANDIDATE

## Specific v3 closures

### P2 negative closure

CLOSED_IN_CANDIDATE.

Repository identity empty/uppercase/non-hex/wrong-length/u16-overflow and ordinal 0/negative/non-integer/2**64/larger-than-u64 are exact tests. Each proves the private hash primitive is not called and fails with the governed P2 failure code before identity production. Four-input mutation and committed reuse remain separate tests.

### N5 exact-type forgery closure

CLOSED_IN_CANDIDATE.

Wrong generation, stale, consumed, replayed, hand-constructed exact type, substituted private subject and commit-B subject are exact-type fixtures and each requires private codesign leaf count zero.

### Row-21 production call-site proof

CLOSED_IN_CANDIDATE.

The plan fixes actual production call sites for host dependency derivation, stable census, host native-image reread, live build and N5 codesign extraction. Dedicated row-21 test patches those exact module attributes, invokes the real retained-evidence evaluator and requires zero invocation. It loads retained RESULT provenance, exact S8 and parent-S7 S1, reruns P7/P8, keeps B1 metadata-only and makes no historical N5 re-observation claim.

### Historical fixture collision

CLOSED_IN_CANDIDATE.

tests/gate0/conftest.py is not modified. Existing verifier_identity remains historical Stage-B v3 infrastructure. New fixtures use evidence_dag_ prefix and live in tests/gate0/unit/evidence_dag_fixtures.py.

A repository search for the planned evidence_dag_* fixture names found zero prior occurrences before plan finalization.

### Helper/type closure

CLOSED_IN_CANDIDATE.

Every required helper family has owning file, signature, return type and minimum semantics. No load-bearing cross-task interface uses bare object or tuple[object,...].

### Build origin/environment/path closure

CLOSED_IN_CANDIDATE.

Production environment starts from empty mapping and adds only seven fixed verifier-owned values. S1 and renderer-produced S2 object identity continuity is explicit. Verifier-owned destination/signing/application/capability handles require module-private provenance. Path/symlink origin tests include scratch-root symlink, private-S2 replacement, destination symlink, escape and replacement checkpoint.

### Shell proof

CLOSED_IN_CANDIDATE.

Task 15 uses a bounded structural shell parser plus bash -n only. It checks actual variable-to-command argument binding and no alternate output path; raw substring presence alone is insufficient.

### FV1/FV2/FV3/FV8

CLOSED_IN_CANDIDATE.

FV1 checks exact new node-id collection plus zero skip/xfail/xpass and PASS.

FV2 compares full current collection/status surface to a frozen pre-change JSON baseline and permits only the exact additive node-id set.

FV3 is a positive exact call-site allowlist and separately inspects shell.

FV8 uses one static plan-owned interface manifest and checks full callable/dataclass/enum shape.

### Stable census

CLOSED_IN_CANDIDATE.

Twenty-one explicit named cases cover full enumeration, lstat-before-follow, real-directory recursion, directory-symlink failure, raw target bytes, canonical target, target-owned scope, namespace grammar, independent Census B, set equality, same classifier, native digest stability, Census-A byte ownership, lawful NON_NATIVE content mutation, both classification transitions, native mutation, symlink retarget, insert/remove/rename/kind mutation, transient-state non-retention and no atomic-snapshot claim.

### Oracle A/B/C

CLOSED_IN_CANDIDATE.

A01–A07, B01–B16 and C01–C07 are exact inspection records with production path, mechanism, forbidden form and expected result. Explicit measurer parameter, setter and registry attacks remain.

### P20 closed Mode-B set

CLOSED_IN_CANDIDATE.

MEASUREMENT_ONLY_DIGEST_KEYS is production-owned and exactly:

requirements_blob_sha256
cms_signature_blob_sha256

No caller/context/config input can replace or widen it. Foreign digest Mode-B assignment must fail EVIDENCE_NOT_RETAINED.

### 316-row behavior execution

CLOSED_IN_CANDIDATE.

Every normative row has exactly one AdversarialExecutableCase carrying normalized domain/case/outcome hashes, executor id, fixture builder id, mutation/action id and exact expected result/failure. Tests build, mutate, invoke the governing production callable and observe a real result. Count-only/no-op/unconditional-pass/catch-all execution is forbidden and meta-tested.

## Self-verification checklist

1. failed v1 unchanged: PASS
2. failed v2 unchanged: PASS
3. Rev18 spec/ruling unchanged: PASS
4. owner record unchanged: PASS
5. V3-01 through V3-20 mapped: PASS
6. P1–P25 implementation + executable test owner: PASS
7. Tier-1 rows 1–21 named: PASS
8. 316 descriptor mapping contract present: PASS
9. new fixture prefix collision found: NO
10. load-bearing bare placeholder interface: NONE DECLARED
11. caller-selectable P20 digest set: ABSENT
12. caller-selectable parser: ABSENT
13. build environment origin empty: YES
14. exact S1-renderer-S2-signer chain: YES
15. exact-type forged N4a/N5 handles pre-leaf failure: YES
16. stable-census matrix complete: YES
17. row-21 instruments production call sites: YES
18. hop-limit/cycle competing case: YES
19. Tasks 1–15 TDD-complete: YES
20. Task 16 verification surfaces executable by plan contract: YES
21. dependency graph acyclic: YES
22. duplicate writer paths: 0
23. unresolved standard work-marker literals in plan: 0
24. architecture widening: NO
25. implementation activity in this planning turn: NO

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

V3_01_V3_20_STATUS=CLOSED_IN_CANDIDATE

P1_P25_PLAN_COVERAGE=CLOSED

TIER1_ROWS_1_21_PLAN_COVERAGE=CLOSED

ADVERSARIAL_MATRIX_ROWS=316

ADVERSARIAL_BEHAVIOR_MAPPING=CLOSED

STABLE_CENSUS_EXECUTABLE_MATRIX=CLOSED

ORACLE_ABC_INSPECTION=CLOSED

BUILD_ORIGIN_BINDING=CLOSED

P20_CLOSED_SET_NONSELECTION=CLOSED

ROW21_PRODUCTION_CALLSITE_PROOF=CLOSED

TASK_GRAPH_ACYCLIC=YES

DUPLICATE_WRITER_PATHS=0

TERMINAL_STATE=READY_FOR_INDEPENDENT_PLAN_REVIEW
