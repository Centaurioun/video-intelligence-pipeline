# Root H Corrected Design V2 — Post-Admin Final Adjudication

**Date:** 2026-09-25
**Role:** continuation coordinator
**Disposition:** independent owner-review adjudication; no implementation authority

```
STATUS=ROOT_H_DESIGN_V2_READY_FOR_EXPLICIT_OWNER_APPROVAL
ARCHITECTURE_CLASSIFICATION=AUTHORITY_SENSITIVE_BOUNDED

ROOT_H_DESIGN_BLOCKERS_REMAINING=NONE
ROOT_H_TEST_PATH_ADMIN_ALLOCATION=VERIFIED_DURABLE
ROOT_H_IMPLEMENTATION_AUTHORIZED=false
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
```

## 1. Fresh repository state

Independently verified after the user supplied the Root-H V2 report:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H `=d3b477db97541d7cd2775e7c42381eb4875de519`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- continuation handoff `=8132b0e02281ac22137be989695c8d3844a73f94`;
- `scripts/verify-workspace.sh` remains blob `7b681fd60408b39b48f15f148e4247a142865b20`.

The user-supplied Root-H V2 report was produced before admin advanced from `fc21dc58...` to `41b5db6e...`. That does not stale the design target: the script and Root-H branch did not change.

## 2. Admin blocker H-R2-5 is now closed

Verified durable record:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-h-test-path-allocation-20260925-v1.json`

Blob:

`2359336adb2e4b0f434a206edc16bcfd1897595f`

Manifest blob:

`0081d29dc19b4fb58ef21dc63f279aa13534c85c`

The allocation is exactly:

`tests/scripts/test_verify_workspace_source_authorization.py`

and is a closed exact-path future allocation only.

It creates:

- no `tests/**` glob;
- no `tests/scripts/**` directory grant;
- no other Root-H test allocation;
- no current write authority;
- no design approval;
- no implementation authorization.

The base normalization and Root-G five-path amendment are preserved byte-identically.

Therefore the Root-H V2 report's `H_TEST_PATH_ADMIN_ALLOCATION_STATUS=NOT_ALLOCATED` and OP-3 are stale status observations only; they are externally closed by the later owner/admin record.

## 3. Accepted Root-H V2 design

The following are accepted as the frozen owner-review design core.

### 3.1 Two distinct predicates

Never collapse:

- `HISTORICAL_SOURCE_PRESENCE_AUTHORIZED`
- `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED`

Historical provenance never grants current write authority.

### 3.2 Operational trust root

Normal verifier execution resolves exactly the locally present canonical admin ref:

`execution/execution-portfolio-20260924-v1/bootstrap`

No public `--authority-ref`, environment override, root-id override, manifest override, or authority-file override is permitted.

The exact resolved local commit is reported.

Missing/unresolvable canonical admin ref fails closed.

Remote freshness remains separate and is never inferred from the local ref.

### 3.3 Frozen baseline historical presence

A baseline source path is historical only by exact membership in the owner-authorized frozen `src` Git tree:

- baseline commit `d3b477db97541d7cd2775e7c42381eb4875de519`;
- subtree SHA `581fea73d4fc772e2f3a11d5e450951cbe2793ed`.

No `src/**` wildcard and no current-existence inference.

### 3.4 Post-baseline historical presence

A post-baseline source path is historical only when all are true:

1. tracked in the index;
2. exact member of the relevant owner-recorded `observed_src_paths_beyond_baseline`;
3. corresponding positive `recorded_write_domain_citation` exists;
4. cited blob SHA resolves exactly;
5. cited JSON pointer resolves exactly to recorded `values_verbatim`;
6. exact path lies inside that positively cited domain.

Domain membership alone is insufficient.

A newly staged path under an old broad domain is unauthorized.

### 3.5 Dynamic digest enforcement

The verifier must not hard-code the entire mutable owner-state snapshot into product source.

It must enforce every digest/identity declared by the dynamically consumed authority state, including:

- manifest base-normalization record blob;
- every manifest-listed amendment blob;
- amendment/base linkage;
- cited write-domain blob;
- cited pointer/value;
- frozen subtree/listing identities.

Mismatch, absence, unsupported schema, or internal inconsistency fails closed.

### 3.6 Current root identity

No caller injection.

Current root identity is derived from the actual checked-out branch and must match exactly one owner/admin root entry.

- one exact match -> resolved root;
- zero -> `NOT_OBSERVED`;
- multiple -> `AMBIGUOUS`;
- main -> no active execution root.

Only a uniquely resolved root plus positive current authority may produce `AUTHORIZED_CURRENT`.

Existing independent branch/main checks are not weakened.

### 3.7 Untracked source rule

```
ANY_UNTRACKED_PATH_UNDER_SRC = UNAUTHORIZED
```

No exception based on historical/current domain strings.

### 3.8 Remote freshness

Inside the offline verifier:

```
REMOTE_FRESHNESS=NOT_OBSERVED
```

always.

No caller-provided freshness-evidence input is accepted.

External fetch/sync evidence belongs to a separate owner/controller synchronization step.

### 3.9 Complete deterministic enumeration

The source boundary must inspect every relevant tracked and untracked `src` path, deterministically and without first-hit truncation.

Implementation must preserve hostile filenames safely with NUL-delimited Git/shell handling and no accidental word splitting/globbing.

### 3.10 Result semantics

Per path:

- `AUTHORIZED_HISTORICAL`
- `AUTHORIZED_CURRENT`
- `UNAUTHORIZED`

Overall only:

- PASS
- FAIL

These are authorization/provenance states, not new scientific evidence classes.

### 3.11 Scope

Future implementation surfaces are exactly:

- product: `scripts/verify-workspace.sh`;
- test: `tests/scripts/test_verify_workspace_source_authorization.py`.

No README, `src/**`, schema, config, governance, or other test path.

All unrelated verifier checks remain semantically unchanged.

## 4. Coordinator clarification — future historical-source extensions

The V2 report leaves a residual question about how a future amendment could extend the historical observed-source set.

Freeze the current design as follows:

1. The current implementation does **not** invent or interpret a new historical-source-extension field in `portfolio-authority-normalization-amendment.v1`.
2. Current amendments are consumed only according to authority semantics actually defined by their supported records.
3. A future owner-authorized expansion of historical source presence can be consumed without a product-source path grant edit when the admin manifest points to a new valid base normalization record using an already-supported normalization schema and exact preimages.
4. A future new/changed schema or a novel amendment-carried historical-source extension is a reconsideration trigger and fails closed until explicitly owner-approved/supported.

This resolves V2 OP-1/OP-4 without allowing Root H to manufacture future authority semantics.

## 5. V2 open-problem disposition

- former OP-1 future amendment source-history shape -> **RESOLVED AS RECONSIDERATION TRIGGER**, not implementation requirement;
- OP-2 internal test seam non-injectability -> **IMPLEMENTATION/TEST REQUIREMENT**, not design blocker;
- OP-3 H test allocation -> **CLOSED** by admin `41b5db6e...`;
- former OP-4 future unknown source-history amendment shape -> **RECONSIDERATION TRIGGER / FAIL CLOSED**;
- OP-5 shell-level realization/determinism -> **IMPLEMENTATION VERIFICATION REQUIREMENT**, not design blocker.

## 6. Owner-approval state

The user has supplied the V2 result for review but has not yet explicitly approved the design.

Therefore:

```
OWNER_DESIGN_APPROVAL_OBSERVED=NO
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false
```

No further Root-H correction turn is required.

## 7. Next gate

Next action is explicit owner approval of this frozen design.

Because Root H changes a repository authority/trust boundary, use the architectural approval ratchet:

1. owner explicitly approves the frozen design;
2. Root H writes the frozen spec only;
3. owner/coordinator reviews that written spec;
4. only then write the detailed TDD implementation plan;
5. owner reviews that plan;
6. only then may a separate explicit implementation authorization be issued.

The durable test-path allocation is already satisfied and need not be repeated.
