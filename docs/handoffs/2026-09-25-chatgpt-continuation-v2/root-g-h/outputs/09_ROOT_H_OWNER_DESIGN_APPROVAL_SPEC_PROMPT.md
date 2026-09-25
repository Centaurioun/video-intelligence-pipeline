# DeepSeek Prompt — Root H Owner Design Approval → Frozen Spec Only

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H design session** that produced:

`STATUS=ROOT_H_CORRECTED_DESIGN_V2_READY_FOR_OWNER_REVIEW`

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

**Important:** when the owner sends this prompt directly, that act is the explicit owner approval of the frozen Root-H design below.

This turn authorizes **one documentation artifact only: the frozen Root-H design spec**.

It does NOT authorize an implementation plan.
It does NOT authorize product or test implementation.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-H CONTROLLER.

The owner now explicitly APPROVES the corrected Root-H V2 design, as finalized by the continuation coordinator after the Root-H test-path admin allocation became durable.

This turn is:

OWNER DESIGN APPROVAL MATERIALIZATION
→ WRITE FROZEN ROOT-H SPEC
→ SELF-REVIEW SPEC
→ COMMIT/PUSH SPEC ONLY
→ STOP FOR OWNER/COORDINATOR SPEC REVIEW

NO IMPLEMENTATION PLAN.
NO PRODUCT CODE.
NO TEST CREATION.
NO `scripts/verify-workspace.sh` EDIT.
NO README EDIT.
NO CONFIG/SCHEMA/GOVERNANCE EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. FRESH RE-VERIFICATION

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Before any write, fetch and verify:

- canonical main;
- Root H branch/head;
- bootstrap/admin branch/head;
- continuation handoff branch/head;
- current Root-H task packet;
- base normalization;
- Root-G amendment;
- Root-H exact test-path allocation;
- current `scripts/verify-workspace.sh` blob.

At coordinator review time:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root H `=d3b477db97541d7cd2775e7c42381eb4875de519`
- admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`
- script blob `=7b681fd60408b39b48f15f148e4247a142865b20`.

Do not assume these remain unchanged.

Read from:

`handoff/chatgpt-continuation-20260925-v2`

the final coordinator adjudication:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_V2_POST_ADMIN_FINAL_ADJUDICATION.md`

Also read the prior adjudication for historical context only:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_CORRECTED_DESIGN_ADJUDICATION.md`

If `scripts/verify-workspace.sh` materially changed from blob
`7b681fd60408b39b48f15f148e4247a142865b20`,
return:

`STATUS=ROOT_H_SPEC_BLOCKED_STALE_TARGET`

with exact SHAs and STOP without writing.

## 2. ADMIN ALLOCATION IS NOW DURABLE

Consume and verify the current admin record:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-h-test-path-allocation-20260925-v1.json`

Expected blob at coordinator review:

`2359336adb2e4b0f434a206edc16bcfd1897595f`

It allocates exactly:

`tests/scripts/test_verify_workspace_source_authorization.py`

as a future Root-H test path.

It does NOT grant current write authority.

Preserve:

```
ROOT_H_IMPLEMENTATION_AUTHORIZED=false
ROOT_G_IMPLEMENTATION_AUTHORIZED=false
```

Do not ask admin for this allocation again.

## 3. OWNER-APPROVED DESIGN CORE

Freeze the spec around these predicates.

### 3.1 Two separate questions

Never collapse:

- `HISTORICAL_SOURCE_PRESENCE_AUTHORIZED`
- `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED`

Historical presence never grants current write authority.

### 3.2 Operational authority trust root

Normal verifier execution resolves exactly the local Git ref:

`execution/execution-portfolio-20260924-v1/bootstrap`

The ref name is a stable trust-anchor/parser constant.

No public or environment-selectable:

- `--authority-ref`;
- root-id override;
- manifest override;
- authority-file/record override;
- external freshness-evidence input.

Missing/unresolvable canonical admin ref fails closed.

Report exact resolved local admin commit SHA.

### 3.3 Frozen source baseline

Historical baseline acceptance is exact membership in the owner-authorized frozen `src` Git tree:

- commit `d3b477db97541d7cd2775e7c42381eb4875de519`;
- subtree SHA `581fea73d4fc772e2f3a11d5e450951cbe2793ed`.

Never infer from:

- `src/**`;
- current path existence;
- directory existence;
- current branch presence;
- current tracked status alone.

### 3.4 Post-baseline historical source presence

Require ALL:

1. path is tracked;
2. exact string member of the relevant owner-recorded `observed_src_paths_beyond_baseline`;
3. corresponding positive `recorded_write_domain_citation` exists;
4. citation blob SHA resolves exactly;
5. cited JSON pointer resolves exactly to `values_verbatim`;
6. exact path lies inside the cited positive domain.

Domain-only matching is forbidden.

A newly staged path inside an old broad domain remains unauthorized unless owner authority explicitly records that exact path.

### 3.5 Dynamic digest enforcement

Do not embed a frozen full mutable owner-state digest into product source.

Do enforce every digest/identity declared by the authority artifacts consumed at runtime:

- manifest base normalization record blob;
- manifest-listed amendment blobs;
- amendment → base link;
- cited write-domain blob;
- cited JSON pointer/value;
- frozen subtree/listing identities.

Mismatch/missing/unsupported/inconsistent → DENY.

### 3.6 Current root identity

Derive only from actual checked-out Git branch → exact unique owner/admin root entry.

- one exact match -> RESOLVED(root_id);
- zero -> NOT_OBSERVED;
- multiple -> AMBIGUOUS;
- canonical main -> no active execution-root identity.

NOT_OBSERVED/AMBIGUOUS cannot yield `AUTHORIZED_CURRENT`.

No caller/env root-id injection.

Existing branch/main verifier failure remains independent and unchanged.

### 3.7 Untracked source

```
ANY_UNTRACKED_PATH_UNDER_SRC = UNAUTHORIZED
```

No exception.

### 3.8 Remote freshness

Inside the offline verifier:

```
REMOTE_FRESHNESS=NOT_OBSERVED
```

always.

Remote equality/freshness may only be established by a separate synchronization observation outside this verifier.

### 3.9 Complete deterministic enumeration

Replace first-hit behavior with complete source discovery.

Requirements:

- enumerate every relevant tracked source path;
- enumerate every relevant untracked source path;
- deterministic normalized ordering;
- no silent truncation;
- NUL-safe Git/shell handling;
- filenames with spaces/newlines/globs/leading dashes cannot bypass classification;
- no authorization of the entire `src` tree.

### 3.10 Result vocabulary

Per path:

- `AUTHORIZED_HISTORICAL`
- `AUTHORIZED_CURRENT`
- `UNAUTHORIZED`

Overall only:

- PASS
- FAIL

These are authorization/provenance states, not scientific evidence classes.

### 3.11 Preserve unrelated verifier behavior

Do not weaken, delete, bypass, or reinterpret:

- branch/main check;
- reference-pack integrity/materialization;
- prototype env check;
- secret handling/scans;
- gh/network/auth check;
- any other existing independent verifier check.

The Root-H goal is to make the source-authorization check truthful and fail-closed, not to engineer EXIT 0.

### 3.12 README

README drift remains a separate reconciliation/enable concern.

Root H receives no README write authority.

## 4. FUTURE HISTORICAL-SOURCE EXTENSION CLARIFICATION

Do NOT invent a new source-history extension field in the existing amendment schema.

Current implementation supports only authority semantics actually defined by supported authority records.

A future source-history expansion may be consumed without a product source edit when the admin manifest points to a new owner-authorized base normalization record using an already-supported normalization schema and exact preimages.

Any future:

- new schema version;
- novel amendment-carried historical-source extension shape;
- unsupported authority record type;

must fail closed and is a reconsideration trigger requiring explicit owner support.

This rule supersedes any V2 wording that left amendment-carried historical-source extension semantics open.

## 5. EXACT FUTURE IMPLEMENTATION SURFACES

Product:

`scripts/verify-workspace.sh`

Test:

`tests/scripts/test_verify_workspace_source_authorization.py`

No other path.

The exact test allocation is remotely durable, but allocation/reservation remains not write authority.

Separate explicit implementation authorization is still required later.

## 6. SPEC ARTIFACT

Create exactly:

`docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`

No other repository file.

The spec must include:

- authority and non-authority;
- current repository anchors;
- exact two-predicate model;
- frozen baseline semantics;
- post-baseline exact-membership + cited-preimage rule;
- dynamic digest enforcement;
- operational admin trust-root rule;
- current-root derivation;
- untracked-source rule;
- complete deterministic enumeration requirements;
- remote freshness semantics;
- result vocabulary;
- fail-closed taxonomy;
- exact two future implementation paths;
- admin test allocation status;
- unrelated-check preservation;
- README disposition;
- no duplicated product-side governance manifest;
- future historical-source extension clarification;
- explicit rejected alternatives;
- reconsideration triggers;
- no Gate promotion / no implementation authority.

Do not turn arbitrary helper names or a specific shell implementation into normative architecture unless the behavior depends on it.

## 7. REQUIRED ADVERSARIAL CONTRACT CASES IN THE SPEC

At minimum record these normative cases:

1. exact frozen baseline path -> historical;
2. merely current/tracked path absent from frozen/observed preimages -> unauthorized;
3. exact post-baseline observed path + valid cited preimage -> historical;
4. new tracked path inside old broad domain but absent from observed set -> unauthorized;
5. untracked source path under any domain -> unauthorized;
6. forged caller authority-ref attempt -> no operational surface exists;
7. canonical admin ref missing -> deny;
8. base-record digest mismatch -> deny;
9. amendment digest/base-link mismatch -> deny;
10. cited pointer/value mismatch -> deny;
11. cited exact blob still valid while branch-relative path advanced -> consume exact cited blob;
12. unsupported schema/type -> deny;
13. unique branch→root + positive current chain -> current authorization may exist;
14. zero/ambiguous root match -> no current authorization;
15. canonical main -> no active current-root identity;
16. remote freshness -> NOT_OBSERVED;
17. two unauthorized paths -> both deterministically reported;
18. hostile filenames -> no bypass;
19. unrelated verifier failures remain independent;
20. future unsupported historical-source amendment shape -> deny until explicit owner support.

## 8. SELF-REVIEW BEFORE COMMIT

Before committing:

- no TBD/TODO/placeholders;
- no conflict between historical and current write semantics;
- no caller-selectable trust input reintroduced;
- no future wildcard/prefix historical grant;
- all runtime-declared digests are enforcement anchors;
- unknown schema is fail-closed;
- exact two future implementation paths only;
- implementation remains unauthorized;
- no implementation-plan content is written in this turn;
- `git diff --check`;
- changed path set is exactly the one spec file.

## 9. COMMIT / PUSH

If checks pass:

- commit only the spec on the Root-H branch;
- push normally;
- never force push;
- fetch/re-read remote branch;
- verify exact remote spec blob;
- verify `main`, admin, script, and product/test paths remain unmodified by Root H.

STOP after the spec.

## 10. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_FROZEN_SPEC_READY_FOR_OWNER_REVIEW

OWNER_DESIGN_APPROVAL_SOURCE=THIS_OWNER_PROMPT

CURRENT_MAIN_SHA=
START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=

SPEC_PATH=docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md
SPEC_BLOB_SHA=

ROOT_H_TEST_PATH_ALLOCATION_STATUS=DURABLE
ROOT_H_TEST_PATH_ALLOCATION_BLOB=2359336adb2e4b0f434a206edc16bcfd1897595f

DESIGN_STATUS=APPROVED
SPEC_STATUS=READY_FOR_OWNER_REVIEW
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false

CHANGED_PATHS=
REMOTE_DURABILITY_VERIFIED=YES/NO
PRODUCT_OR_TEST_PATHS_MUTATED=NO
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action:

- owner/coordinator reviews the frozen Root-H spec;
- only after that review may a separate prompt authorize writing the detailed TDD implementation plan;
- implementation remains separately unauthorized.

STOP.
