# Root H Frozen Spec — Owner/Coordinator Review Adjudication

**Date:** 2026-09-25  
**Reviewed Root-H head:** `c87dcbeb598ed8df6f1e8f964e5bd42781073a9c`  
**Reviewed spec blob:** `14a0419091a88282059b7e4fa345a13f2e91e0d8`

```
STATUS=ROOT_H_FROZEN_SPEC_APPROVED_FOR_PLAN_WRITING
ARCHITECTURE_CLASSIFICATION=AUTHORITY_SENSITIVE_BOUNDED

DESIGN_STATUS=APPROVED
SPEC_STATUS=OWNER_COORDINATOR_APPROVED
IMPLEMENTATION_PLAN_WRITING_AUTHORIZED=true
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh verification

Independently verified:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H remote `=c87dcbeb598ed8df6f1e8f964e5bd42781073a9c`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- Root-H commit parent `=d3b477db97541d7cd2775e7c42381eb4875de519`;
- commit adds exactly one documentation artifact;
- spec blob `=14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- `scripts/verify-workspace.sh` remains blob `7b681fd60408b39b48f15f148e4247a142865b20`;
- Root-H future test allocation remains durable at blob `2359336adb2e4b0f434a206edc16bcfd1897595f`;
- no product/test/main mutation occurred.

## 2. Spec coverage accepted

The frozen spec correctly materializes the owner-approved design:

1. historical presence and current write authority remain separate predicates;
2. baseline authority is exact frozen-tree membership;
3. post-baseline historical presence requires tracked status + exact observed membership + exact cited positive preimage;
4. broad domain membership alone is insufficient;
5. runtime-declared digests are enforcement anchors;
6. canonical bootstrap/admin ref is the fixed operational trust root;
7. no caller/env authority-ref/root-id/manifest/freshness injection surface is permitted;
8. current root identity derives from the actual checked-out branch and unique admin mapping;
9. complete deterministic tracked + untracked enumeration is required;
10. hostile filenames must be handled safely;
11. remote freshness is always `NOT_OBSERVED` inside the offline verifier;
12. per-path vocabulary and overall PASS/FAIL remain separate from scientific evidence classes;
13. unrelated verifier checks remain independent;
14. exactly two future implementation paths are in scope;
15. future unknown historical-source authority shapes fail closed as reconsideration triggers;
16. implementation remains unauthorized.

The 20 normative adversarial cases are sufficient as design-level acceptance cases.

## 3. Planning clarification H-P0-1 — untracked denial has precedence

The spec's normative case 5 and accepted design require:

```
ANY_UNTRACKED_PATH_UNDER_SRC = UNAUTHORIZED
```

The implementation plan must make this evaluation order explicit:

1. enumerate tracked and untracked paths separately;
2. every untracked `src` path is classified `UNAUTHORIZED` immediately;
3. an untracked path must never be rescued by baseline-name equality, a historical domain, an observed-path list, or current-write domain membership;
4. historical/current predicates are evaluated only for tracked paths.

This is not a spec correction; it is the required mechanical realization of the frozen normative case.

## 4. Planning clarification H-P0-2 — current-write authority must be positively proven

Do not infer current authority from:

- an absent `implementation_authorized` field;
- historical acceptance;
- a reservation/allocation;
- a branch being active;
- a write-domain string alone;
- a stale controller/manifest head snapshot.

For current writes, an implementation plan must resolve a **positive current owner/task-packet authority chain** for the uniquely resolved root and the candidate path/domain.

An explicit `implementation_authorized=false` is a hard denial.

If the current authority generation lacks sufficient positive proof, the result is no `AUTHORIZED_CURRENT`.

The schema-evolution rule preserves historical legitimacy only; it does not manufacture present-tense write authority.

## 5. Planning clarification H-P0-3 — prefer no alternate authority-ref seam

The spec permits alternate refs only through an internal test seam unreachable from normal argv/env.

The safer implementation-plan default is stronger:

- introduce **no alternate authority-ref seam at all**;
- tests create temporary Git repositories whose canonical ref is literally
  `execution/execution-portfolio-20260924-v1/bootstrap`;
- operational code and tests therefore exercise the same fixed trust-root name.

If the plan chooses an internal alternate-ref seam instead, it must justify why temporary canonical refs are insufficient and must include explicit argv/env non-injectability tests.

## 6. Implementation-plan scope

The plan may contemplate writes only to:

- `scripts/verify-workspace.sh`;
- `tests/scripts/test_verify_workspace_source_authorization.py`.

The plan itself must be written to:

`docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`

Writing that plan is now authorized.

Writing product or test implementation is not.

## 7. Plan quality requirements

The implementation plan must:

- follow Superpowers writing-plans/TDD methodology;
- contain a read-only preflight task;
- use RED → minimal GREEN cycles;
- give exact test bodies or executable skeletons, not prose placeholders;
- prove the fixed trust root cannot be changed via argv/env;
- validate base-record and amendment blob identities dynamically;
- validate baseline tree/path-count/listing digests;
- resolve cited preimages by exact blob SHA;
- implement exact observed-path + cited-domain historical matching;
- prove domain-only future grants fail;
- prove untracked paths always fail;
- prove current-root zero/ambiguous/main cases cannot create current authority;
- prove current authority requires positive current evidence;
- enumerate all violations deterministically;
- include hostile filename cases;
- preserve normal CLI syntax `[--require-pushed]` only;
- preserve all unrelated checks semantically;
- report resolved admin commit, consumed digests, and `REMOTE_FRESHNESS=NOT_OBSERVED`;
- test unsupported future schema/record types fail closed;
- run the real verifier at the end and report unrelated failures truthfully;
- request code review and perform verification-before-completion before any success claim;
- never infer merge/Gate promotion authority.

## 8. Final disposition

```
ROOT_H_SPEC_BLOCKERS_REMAINING=NONE
ROOT_H_ADMIN_TEST_ALLOCATION=SATISFIED

NEXT_ACTION=WRITE_DETAILED_TDD_IMPLEMENTATION_PLAN_ONLY

IMPLEMENTATION_PLAN_WRITING_AUTHORIZED=true
IMPLEMENTATION_AUTHORIZED=false
PRODUCT_WRITE_AUTHORIZED=false
TEST_WRITE_AUTHORIZED=false
MAIN_MERGE_AUTHORIZED=false
GATE_PROMOTION=NONE
```
