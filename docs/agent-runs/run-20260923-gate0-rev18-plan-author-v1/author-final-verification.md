# Gate-0 Revision-18 Successor Implementation Plan — Author Final Verification

Date: 2026-09-23

## Candidate plan

- branch: `planning/gate0-rev18-implementation-plan-v1`
- base design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- approved spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- final owner-approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner-approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`
- candidate plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md`
- candidate plan blob before this memo: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- historical frozen plan remains untouched: `827ad4e19f56812562dc93376a36f33204800a8d`

## Writing-plans self-review

### Spec coverage

All predicate identifiers P1–P25 appear in the plan's task/interface/test mapping. The implementation chain covers:

- verifier authority and generation identity;
- A2R/M1R Python/FFmpeg seed eligibility;
- total path canonicalization and stable two-census capture;
- M1R arbitrary-file classifier / native-parser layering;
- project-owned Mach-O container/Header64/load-command grammar;
- context-sensitive dependency closure and same-byte materialization;
- S1/S2/S3/S4 snapshots;
- S7 anchor;
- N4a capability boundary and private test oracle;
- S9 privacy-reduced seal;
- S8 exact retention and type-strict policy closure;
- P19/P20 references/retention;
- S11/S12/S10/S13;
- 21-row phase-aware Tier-1 gate;
- orchestration/CLI;
- static build-boundary integration;
- full synthetic regression and implementation receipt.

### Owner-approved nonblocking obligation

`RR18-2-N01` is explicitly converted into the mandatory parameterized synthetic test family:

`lengths = {0,1,2,3}`

Each case must return `NON_NATIVE` and native-parser invocation count exactly zero.

### Placeholder scan

No `TODO`, `TBD`, `FIXME`, `XXX` or angle-bracket placeholder remains in the plan.

### File ownership

No task owns the same create/modify path as another task. Shared downstream consumption is through declared interfaces.

### Type/interface consistency

The plan uses one spelling for each load-bearing new interface, including:

- `render_s2_from_s1`;
- `parse_native_container`;
- `m1r_native_candidate_classifier_v1`;
- `capture_stable_census`;
- `derive_authority_tuple`;
- `derive_generation_identity`;
- `evaluate_tier1_preentry`;
- `evaluate_tier1_generation`.

### Immutable authority

The plan pins the final approved Revision-18 subject/spec and owner-approval tuple. Static document-count tests are required to resolve spec bytes through immutable Git-object identity, not a mutable branch.

### Environment honesty

`requirements/gate0.lock` contains `pytest==8.3.3`. The plan authorizes no installation. A later implementation run must stop if an already-present compatible test environment cannot run the existing baseline.

The implementation test interpreter is explicitly separated from the A2R CPython 3.14.7 runtime subject.

### Runtime/evidence honesty

No implementation work, profile-freeze measurement, venv provisioning, dependency install/download, build/sign, Generation B, live Stage B, provider/model activity or protected-media activity was executed while authoring this plan.

The plan preserves:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

and:

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

## Author disposition

```
PLAN_AUTHOR_SELF_REVIEW                 = PASS
PLACEHOLDER_SCAN                         = PASS
P1_P25_PLAN_COVERAGE                     = PASS
RR18_2_N01_PLAN_TEST_OBLIGATION          = PRESENT
DUPLICATE_FILE_OWNERS                    = NONE
IMMUTABLE_SPEC_BINDING                   = PRESENT
HISTORICAL_FROZEN_PLAN_MUTATED           = NO

IMPLEMENTATION_AUTHORIZED                = NO
IMPLEMENTATION_EXECUTED                  = NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED      = NO
VENV_PROVISIONING_EXECUTED               = NO
DEPENDENCY_INSTALL_EXECUTED              = NO
BUILD_SIGN_EXECUTED                      = NO
GENERATION_B_EXECUTED                    = NO
LIVE_STAGE_B_EXECUTED                    = NO
PROVIDER_MODEL_ACTIVITY                  = NO
PROTECTED_MEDIA_TOUCHED                  = NO

TERMINAL_STATE                           = READY_FOR_INDEPENDENT_PLAN_REVIEW
```
