# G0-R2 Independent Review Summary

Reviewer: **G0-R2**
Focus: **EXECUTABILITY / TDD / INTERFACES**
Candidate: `1cf72c581286f3555a45b0ec2deda597d030ee42`
Frozen plan blob: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
Governing design: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`

## Disposition

`G0_PLAN_REVIEW_STATUS=BLOCKED`

`TASK_EXECUTABILITY=FAIL`
`TDD_VALIDITY=FAIL`
`INTERFACE_OWNERSHIP=FAIL`
`PLAN_ARITHMETIC=PASS`

`VERDICT=NEEDS_WORK`

The author's `PLAN_LINT=PASS` is falsified.

## Why the plan is blocked

The plan has correct-looking task decomposition, file ownership, recursive Git-tree plumbing, hash-domain separation, additivity logic, and nominal test arithmetic. Those strengths do not make the plan executable.

Thirteen blocking findings remain:

- **R2-B01:** Task 7 contains two post-implementation test failures: `kinds[-2]` indexes a member the implementation never creates, and `member` is referenced outside a generator expression.
- **R2-B02:** Task 8's P5b self-identity negative test changes the subject commit after embedding the old SHA, so the proposed evaluator cannot produce the expected failure.
- **R2-B03:** P11 verifies bundle identifier only; signing-policy drift is untested and unimplemented.
- **R2-B04:** P5a does not prove parent/exact-additions topology and P5b never validates S10 against the actual seal identities.
- **R2-B05:** P3b ignores provenance/unique-root evidence and P24 substitutes presence checks for governing envelope acceptance.
- **R2-B06:** P20 is evaluated over a caller-selected value list rather than every recorded value; its object reachability and P12 Mode-B binding are also not derived.
- **R2-B07:** Task 11 uses nonexistent `RecordedValue(digest=...)`, making its GREEN run unreachable.
- **R2-B08:** Task 12's sole S11 builder omits the B1 application record required by Task 9/P9 and omits certified `tier1_gate_state`.
- **R2-B09:** P25 silently treats an absent tracked ledger as empty/clean and no task establishes the ledger as a mandatory scan subject.
- **R2-B10:** Tier-1 can be passed by caller-authored `("SATISFIED", ...)` tuples; the named machine checks are not executed to derive row outcomes.
- **R2-B11:** Tier-1 row 21 depends on caller-supplied `SignedExecutableImage` and expected S8 digest instead of rederiving from B/S13 retained evidence alone.
- **R2-B12:** No task owns the real N4a destination → N4b bundle reread/projection/seal → N5 post-seal extraction seam. Task 16 performs entitlement extraction before N4b, while Task 15 accepts caller projection/capture bytes.
- **R2-B13:** `EvidenceDagRun` operation methods do not enforce the stage/substage state; `package()` can create S13 without the N7 gate and without P19/P20 closure.

## What independently passed

### Input/freeze integrity

- Gate-0 controller base reverified at `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.
- Candidate head reverified at `1cf72c581286f3555a45b0ec2deda597d030ee42`.
- Plan freeze reverified at `372557d1b6632453f5d6590c84e68fac92aa111b`.
- Plan blob is exactly `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7` at both plan freeze and candidate head.
- Candidate head is one commit after plan freeze and that commit only adds author review/lint artifacts; no post-freeze plan edit was observed.

### File/commit ownership

Every Task 1-17 declared Create/Modify/Test path matches its `git add` boundary after normalizing Task 16's prose suffixes. Create paths are absent at base; Modify paths exist; the shared Task-3 fixture is introduced before consumption. No ownership collision blocks execution.

### Test arithmetic

Independent count:
`11+8+8+4+9+5+11+6+7+5+9+4+6+7+7+3+7 = 117`.

All 117 planned test-function names are unique and there is no planned pytest parameterization. The plan correctly describes `1028 + 117 = 1145` as nominal and leaves future collection/output authoritative.

### High-risk surfaces that are materially improved

- Task 2's recursive Git tree algorithm is genuinely recursive/bottom-up.
- Content SHA-256 is not silently compared with Git object IDs in the repaired plumbing.
- The synthetic signed fixture repairs the predecessor offset/width issue.
- Generation identity uses a shared derivation rather than two incompatible derivations.
- P21 permits lawful additions and rejects MDRT mutations.
- Task 16's **unit-test** path uses injected executable shims and does not need to invoke literal `/usr/bin/codesign`.

## Six-cycle result

| Lens | Result |
|---|---|
| Current accuracy | PASS |
| Cross-task consistency | FAIL |
| Interface/contract integrity | FAIL |
| TDD falsifiability | FAIL |
| Provenance/safety | FAIL |
| Fresh-agent executability | FAIL |

## Owner-readiness ruling

`PLAN_OWNER_REVIEW_READY_FROM_R2=NO`.

This is a plan-revision problem, not a request for implementation. The bounded corrections are recorded in `r2-executability-tdd-interfaces.md` and `r2-task-interface-audit.md`. No candidate file was modified and no Gate-0 implementation/runtime action was performed.
