# Future Test and Acceptance Matrix

**Information state:** `INFERRED_DESIGN` + `SNAPSHOT` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`  
**Repository snapshot:** `main@34106df55fc07a18fd8594f379cd143710ad0127`

## Purpose

Define what future migration work must prove without editing current tests now.

The actual implementation remains subject to Superpowers TDD: each behavior change begins with a failing test, then the minimal implementation, then full relevant regression verification.

## Existing Test Families to Preserve

Current migration-relevant test areas include:

- `experiments/persistent_local_index/tests/test_model_space.py`;
- `experiments/persistent_local_index/tests/test_local_model.py`;
- `experiments/persistent_local_index/tests/test_storage.py`;
- `experiments/persistent_local_index/tests/test_indexer.py`;
- `experiments/persistent_local_index/tests/test_search.py`;
- `experiments/persistent_local_index/tests/test_search_materialization.py`;
- `experiments/persistent_local_index/tests/test_source_lifecycle.py`;
- `experiments/persistent_local_index/tests/test_cli_e2e.py`;
- `tests/vip_fvs/unit/test_local_semantic.py`;
- `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`;
- relevant real-mode authorization tests under `tests/vip_fvs/`.

Paths are snapshots and must be refreshed at V1 completion.

## Matrix

| ID | Behavior to prove | V2 Base | So400m | Preferred test level | Acceptance |
|---|---|---:|---:|---|---|
| T001 | V1 profile reproduces preserved V1 semantic-space contract | Required | Preserve | Unit | exact expected identity/fields |
| T002 | V2 Base is a distinct semantic space from V1 despite 768 width | Required | Preserve | Unit/adversarial | mixing fails closed |
| T003 | So400m is distinct from V2 Base | N/A | Required | Unit/adversarial | mixing fails closed |
| T004 | unresolved revision/hash/digest cannot open runtime | Required | Required | Unit | explicit failure |
| T005 | processor digest change changes semantic-space identity | Required | Required | Unit/adversarial | IDs differ |
| T006 | text preprocessing contract change changes semantic-space identity | Required | Required | Unit/adversarial | IDs differ |
| T007 | loader is local-only and remote fallback is absent | Required | Required | Unit/integration | no network fallback path |
| T008 | remote code remains disabled | Required | Required | Unit/integration | `trust_remote_code=False` or equivalent |
| T009 | requested MPS unavailable fails closed | Required | Required | Unit | no CPU fallback |
| T010 | session output width equals profile width | 768 | 1152 | Unit/integration | mismatch fails |
| T011 | float32 row width derives from profile | 3072 | 4608 | Unit | exact byte width |
| T012 | append/committed-byte accounting handles profile width | Required | Required | Storage integration | counts exact |
| T013 | crash-tail reconciliation uses profile row width | Required | Required | Storage integration | tail recovered safely |
| T014 | search opens matrix with profile column count | 768 | 1152 | Search integration | expected shape |
| T015 | query vector wrong width fails | Required | Required | Search unit | explicit mismatch |
| T016 | fake vectors deterministic for requested dimension | 768 | 1152 | Unit | repeated bytes/values stable |
| T017 | V1 fixed 768 fixtures remain valid regression coverage | Required | Preserve | Regression | V1 tests remain green |
| T018 | exact same source can exist independently in different semantic spaces | Required | Required | Integration | no cross-space collision |
| T019 | index root does not silently adopt sibling incompatible space | Required | Required | Storage/index integration | explicit mismatch |
| T020 | real-mode authorization is checked before runtime/model use | Required | Required | Adversarial/integration | unauthorized request stops first |
| T021 | source PTS/timebase/refinement behavior unchanged | Required | Required | Regression | exact prior behavior |
| T022 | semantic timestamp remains candidate evidence | Required | Required | Regression/audit | no evidence upgrade |
| T023 | V2 text preprocessing matches frozen processor contract | Required | Required | Unit/integration | exact tokenization parameters/identity |
| T024 | image preprocessing matches frozen processor contract | Required | Required | Unit/integration | exact attributable config |
| T025 | local model identity is revalidated after open | Required | Required | Unit/integration | mutation fails closed |
| T026 | benchmark candidate records exact code/model/runtime identity | Required | Required | Manifest/schema | complete provenance |

## V2 Base Acceptance Gate

V2 Base migration is not complete merely because one embedding call works.

Minimum acceptance:

1. completed V1 remains reproducible;
2. V2 Base profile has immutable model revision and exact digests;
3. V2 Base semantic-space ID differs from V1;
4. full SigLIP2 preprocessing contract is attributable;
5. local loader is offline/fail-closed;
6. model/session output dimension is verified;
7. generic storage/index/search regression suite is green;
8. V1 regression suite remains green;
9. relevant VIP FVS authorization/provenance tests remain green;
10. a bounded local V2 Base smoke is recorded if execution was authorized;
11. no full-archive index was required;
12. no retrieval-winner claim is made.

Freeze the V2 Base candidate only after this gate.

## So400m Acceptance Gate

Minimum acceptance:

1. V2 Base remains independently reproducible;
2. exact So400m revision/digests are frozen;
3. profile records 384 / patch14 / 1152 from the frozen checkpoint;
4. 1152-D synthetic write/recovery/query path passes;
5. no generic production path remains coupled to `768 * 4`;
6. 384-pixel preprocessing contract is attributable;
7. local model smoke confirms 1152-D output if execution is authorized;
8. runtime memory/performance observations are recorded without extrapolating full archive;
9. V1 and V2 Base regression coverage remains green;
10. no cross-space vector reuse is possible;
11. no benchmark-winner claim is made.

Freeze the So400m candidate only after this gate.

## Tests That Should Remain Separate

Do not collapse all candidate behavior into one parameterized test if doing so would hide historical regressions.

Keep explicit coverage for:

- preserved V1 behavior;
- V2 Base behavior;
- So400m 1152-D behavior;
- cross-space rejection.

Parameterization is appropriate for generic storage/search behavior only after candidate-specific identity tests exist.

## Benchmark Tests Are Different

Migration acceptance tests answer:

“Does this candidate run correctly and reproducibly?”

The later benchmark answers:

“Which candidate retrieves useful moments better for this archive, at what cost?”

Passing this matrix is therefore a prerequisite for benchmark eligibility, not evidence of benchmark superiority.

## Required V1-Completion Refresh

Before turning this matrix into implementation tasks:

- map every behavior to the final current test file/function;
- remove tests already satisfied by final V1;
- add missing RED tests to the future migration plan;
- update command lines to the final project test runner;
- identify any changed authorization boundary;
- verify the final suite’s baseline status before migration work begins.
