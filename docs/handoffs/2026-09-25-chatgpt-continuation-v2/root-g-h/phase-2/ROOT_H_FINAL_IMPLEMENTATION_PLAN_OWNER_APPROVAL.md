# Root H Final Implementation Plan — Owner/Coordinator Approval

**Date:** 2026-09-25  
**Reviewed Root-H head:** `bb7a408fee14793f75e838283b15a3d4bdcc89be`  
**Approved spec blob:** `14a0419091a88282059b7e4fa345a13f2e91e0d8`  
**Approved plan blob:** `daa6ae659f7ed13c5af598e02474221a131cc65e`

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_APPROVED
DESIGN_STATUS=APPROVED
SPEC_STATUS=APPROVED
PLAN_STATUS=OWNER_COORDINATOR_APPROVED

IMPLEMENTATION_AUTHORIZED_BY_THIS_ADJUDICATION=false
NEXT_GATE=EXPLICIT_OWNER_IMPLEMENTATION_AUTHORIZATION
```

## 1. Fresh verification

Independently verified against GitHub:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H remote `=bb7a408fee14793f75e838283b15a3d4bdcc89be`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- V4 commit parent `=836c5f5b0d81a26d4909b61fc950eac9000ba82f`;
- V4 commit modifies exactly one documentation artifact:
  `docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`;
- frozen spec remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- frozen script remains `7b681fd60408b39b48f15f148e4247a142865b20`;
- Root-H exact future test allocation remains remotely durable at blob
  `2359336adb2e4b0f434a206edc16bcfd1897595f`;
- the implementation test file remains absent;
- no product/test implementation occurred.

## 2. Final mechanical review

A fresh checklist over the remote V4 plan verified:

- exactly one `write_tree_from_files(repo, files)` helper;
- exactly one `write_json_blob(repo, obj)` helper;
- no stale `write_json_blob(repo, content)` helper;
- `json_text(obj)` is shared by file and blob writers;
- no stale `citation_path_missing` negative fixture remains;
- missing-exact-blob logic uses `citation_blob_missing`;
- absent-object `cat-file -e` probes use `check=False`;
- path-change/path-removal remains a distinct positive exact-blob guard;
- a removed provenance path is dropped from `auth_paths`;
- the plan retains `IMPLEMENTATION_AUTHORIZED=false`;
- the exact implementation surfaces remain only:
  - `scripts/verify-workspace.sh`;
  - `tests/scripts/test_verify_workspace_source_authorization.py`;
- Task 0 is a read-only stale/authorization preflight;
- implementation delta audit uses the future owner-supplied
  `AUTHORIZED_IMPLEMENTATION_START_SHA`;
- test executions use a fake `gh`;
- the final execution order includes code review, fresh verification,
  normal non-force push, fetch, local/remote equality and remote blob read-back;
- no third product/test/helper path is contemplated.

The DeepSeek-reported execution of the extracted planned harness block (8/8 harness-construction cases) is recorded as execution evidence from the Root-H session. This coordinator independently verified the committed plan text and Git state; it did not independently rerun that local harness execution.

## 3. Previously identified blockers

The final V4 plan closes the bounded plan defects found across H-P1, H-P2 and H-P3:

- exact cited-blob consumption;
- source-local historical pairing;
- amendment record schema/type/status/base-link/record-id/ordinal binding;
- real positive current-authority chains;
- exact same-root/same-branch task-packet validation;
- exact owner-expansion root/branch witness;
- correct frozen baseline subtree identity;
- nested baseline fixture construction;
- valid exact-object path-advance/path-removal semantics;
- genuine missing-object fixture;
- untracked-denial precedence;
- empty-derived-authority denial;
- true RED→GREEN task ordering;
- no real `gh` / no test network;
- correct implementation audit base;
- correct review/remediation/push/durability ordering;
- one executable JSON serialization contract.

No further plan correction is required before explicit implementation authorization.

## 4. Exact implementation write scope

A future explicit owner implementation authorization may grant Root H writes only to:

1. `scripts/verify-workspace.sh`
2. `tests/scripts/test_verify_workspace_source_authorization.py`

Nothing else.

The test-path allocation is ownership evidence only and does not itself authorize creation. The product path reservation likewise does not itself authorize a write. The separate owner implementation authorization is the positive current authorization.

## 5. Non-authority

This approval record does **not** itself authorize implementation.

Until the owner sends the separate implementation-authorization prompt:

```
ROOT_H_IMPLEMENTATION_AUTHORIZED=false
PRODUCT_WRITE_AUTHORIZED=false
TEST_WRITE_AUTHORIZED=false
```

No implementation may start from this approval record alone.

## 6. Final disposition

```
ROOT_H_DESIGN_BLOCKERS_REMAINING=NONE
ROOT_H_SPEC_BLOCKERS_REMAINING=NONE
ROOT_H_PLAN_BLOCKERS_REMAINING=NONE

ROOT_H_IMPLEMENTATION_PLAN=APPROVED
ROOT_H_IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=OWNER_SENDS_EXPLICIT_ROOT_H_IMPLEMENTATION_AUTHORIZATION
```

The future owner authorization must bind:

- exact start SHA `bb7a408fee14793f75e838283b15a3d4bdcc89be`;
- approved spec blob `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- approved plan blob `daa6ae659f7ed13c5af598e02474221a131cc65e`;
- frozen script baseline `7b681fd60408b39b48f15f148e4247a142865b20`;
- exact test allocation blob `2359336adb2e4b0f434a206edc16bcfd1897595f`;
- exactly the two implementation paths above.

Merge, Gate promotion, provider/model activity and protected-media execution remain separately unauthorized.
