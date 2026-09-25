# DeepSeek Prompt — Root H Final Plan-Only Correction

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H session**.

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

This turn is **PLAN-ONLY DOCUMENTATION CORRECTION**.

NO SPEC EDIT.
NO PRODUCT CODE.
NO TEST CREATION OR EDIT.
NO `scripts/verify-workspace.sh` EDIT.
NO README EDIT.
NO CONFIG/SCHEMA/GOVERNANCE EDIT.
NO ADMIN/PORTFOLIO EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. READ THE FINAL V2 REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_IMPLEMENTATION_PLAN_V2_FINAL_REVIEW_ADJUDICATION.md`

Then freshly verify:

```
main=d3b477db97541d7cd2775e7c42381eb4875de519
Root-H=cd15ee87906297cad360900719cc8f78ab9760c2
admin=41b5db6e677787ec88e0355dd70ea8fff10177db
spec=14a0419091a88282059b7e4fa345a13f2e91e0d8
plan=0ff242fea719e288984de2de4e70198f64b50b0a
script=7b681fd60408b39b48f15f148e4247a142865b20
test-allocation=2359336adb2e4b0f434a206edc16bcfd1897595f
```

Do not assume these remain unchanged.

If the frozen spec or script changed materially, return:

`STATUS=ROOT_H_FINAL_PLAN_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE EVERYTHING ALREADY ACCEPTED

Do not reopen:

- frozen Root-H design;
- frozen spec;
- fixed canonical bootstrap/admin trust root;
- no caller/env authority injection;
- exact historical baseline semantics;
- exact cited-blob product design;
- source-local historical pairing;
- untracked absolute denial precedence;
- empty-derived-authority denial;
- fake-`gh` / no-real-network test rule;
- true RED→GREEN ordering;
- exact two implementation paths;
- implementation-only delta base;
- code-review/remediation/push/durability ordering;
- no implementation authority from this plan correction.

This turn changes only the implementation plan.

## 3. CORRECTION A — FIX THE FROZEN BASELINE TREE IDENTITY IN THE HARNESS

The current plan's helper:

`write_tree_from_files(repo, files)`

already returns the nested tree corresponding to the **contents of the future `src` subtree**.

Do NOT then attach that tree beneath another `src/` prefix and use the parent tree as:

`frozen_baseline.subtree_tree_sha`.

For the synthetic baseline authority fixture, use:

```python
tree = write_tree_from_files(repo, baseline_files)
```

as the exact `subtree_tree_sha`.

Then:

- `tree_listing(repo, tree)` must yield tree-relative names such as
  `gate0/a.py`;
- repo-relative form must prefix exactly one `src/`, yielding
  `src/gate0/a.py`;
- no `src/src/...` path may appear.

If `write_isolated_tree` remains for some other fixture purpose, it must not be used for the frozen `src` subtree identity.

Add explicit harness assertions/tests:

1. nested baseline file `gate0/a.py` appears tree-relative exactly as `gate0/a.py`;
2. repo-relative listing contains exactly `src/gate0/a.py`;
3. repo-relative listing contains no path beginning `src/src/`;
4. tracked `src/gate0/a.py` classifies `AUTHORIZED_HISTORICAL`;
5. the same baseline member when currently untracked still classifies `UNAUTHORIZED`.

Do not merely rely on parse checks; the plan must run these harness tests during implementation.

## 4. CORRECTION B — PRESERVE THE ORIGINAL CITED BLOB WHEN THE PATH CHANGES

The current `citation_path_changed=True` fixture mistakenly reassigns `dom_blob` to the changed path's blob.

Correct it.

Use distinct variables, e.g.:

```python
original_doc = {"values": domains}
cited_blob = write_json_blob(repo, canonical_original_bytes)

dom_path = ...
write_json_file(repo, dom_path, original_doc)
auth_paths.append(dom_path)

if citation_path_changed:
    write_json_file(repo, dom_path, {"values": ["src/__changed__/"]})
    current_path_blob = must(repo, "hash-object", "--", dom_path)
    assert current_path_blob != cited_blob

citation["blob_sha"] = cited_blob
```

The exact mechanics may vary, but the invariant is mandatory:

```
recorded_write_domain_citation.blob_sha == ORIGINAL_BLOB_SHA
current admin commit:path blob != ORIGINAL_BLOB_SHA
```

and the original blob remains in the local object database.

Update:

`test_exact_cited_blob_consumed_after_path_changed`

so it mechanically proves both:

- current path blob differs from cited blob;
- classification succeeds using the original cited blob.

Do not silently change `values_verbatim` to match the new path content.

## 5. CORRECTION C — BIND AMENDMENT RECORD IDENTITY AND ORDINAL EXACTLY

Current real admin amendment entries contain all of:

- `record_schema_version`;
- `record_type`;
- `record_id`;
- `status`;
- `amendment_ordinal`;
- `amends_record_blob_sha`.

Fail closed if any required manifest field is missing.

For each amendment manifest entry require exactly:

```python
entry["record_schema_version"] == AMEND_SCHEMA
entry["record_type"] == AMEND_TYPE
entry["status"] == BASE_STATUS
isinstance(entry["record_id"], str) and entry["record_id"]
type(entry["amendment_ordinal"]) is int and entry["amendment_ordinal"] >= 1
```

Then require the loaded amendment record to match exactly:

```python
loaded["schema_version"] == entry["record_schema_version"]
loaded["record_type"] == entry["record_type"]
loaded["status"] == entry["status"]
loaded["record_id"] == entry["record_id"]
loaded["amendment_ordinal"] == entry["amendment_ordinal"]
```

Retain the existing exact blob and base-link checks.

Also require:

- amendment ordinals unique;
- ordinals strictly increasing in manifest list order;
- current real manifest's ordinal sequence 1,2 is accepted.

Update the synthetic builder so manifest entries include the same real fields.

Add named RED tests for:

1. manifest/record `record_id` mismatch;
2. manifest/record ordinal mismatch;
3. missing manifest ordinal;
4. duplicate ordinal across two amendments;
5. non-monotonic ordinal across two amendments;
6. missing manifest schema/type/status denies.

Do not permit `None` as a substitute for required amendment metadata.

## 6. CORRECTION D — BIND POSITIVE CURRENT AUTHORITY TO THE SAME ROOT AND TASK PACKET

The frozen rule is:

**positive current owner/task-packet authority for that same resolved root and exact path.**

### D1. Validate task packet before using write domains

Create one helper that loads and validates the resolved root's task packet.

Require:

```python
packet["schema_version"] == "execution-root-task-packet.v1"
packet["root_id"] == root_id
packet["root_branch"] == slot["root_branch"]
```

For a positive current write claim additionally require:

`exclusive_write_paths_or_domains`

to be a non-empty list/tuple of non-empty strings.

Do not derive write domains from a task packet whose root identity disagrees with the resolved manifest slot.

Use this validated packet for both:

- positive witness checks;
- current write domains.

### D2. Gate-0 witness

The real Gate-0 archetype may remain:

- root-specific trusted manifest slot contains
  `gate0_authority.owner_implementation_authorization_blob`;
- blob resolves;
- process authority index contains that exact blob with
  `role=OWNER_IMPLEMENTATION_AUTHORIZATION`;
- validated same-root Gate-0 task packet supplies exact write domains.

Do not invent additional Gate-0 schema fields.

### D3. Owner-expansion witness

For the real Root-D-style archetype, do NOT return true merely because the referenced document has any non-empty `roots` list.

Require the referenced record to satisfy:

```python
schema_version == "portfolio-root-expansion-authorization.v1"
record_type == "OWNER_AUTHORIZED_ROOT_EXPANSION"
portfolio_id == "execution-portfolio-20260924-v1"
roots is a list
```

Then find an entry in `roots` matching the resolved root.

At minimum require:

```python
authorized_root["root_id"] == root_id
authorized_root["branch"] == slot["root_branch"]
```

and, where both sides carry it:

```python
authorized_root["goal_id"] == slot["goal_id"]
```

If no matching root exists, the witness is false.

A document authorizing only another root must never grant current write authority.

### D4. Required tests

Add named RED tests for:

1. task packet `root_id` mismatch -> no `AUTHORIZED_CURRENT`;
2. task packet `root_branch` mismatch -> no `AUTHORIZED_CURRENT`;
3. task packet unsupported schema -> no `AUTHORIZED_CURRENT`;
4. owner expansion has a non-empty `roots` list but only an unrelated root -> no current authority;
5. owner expansion wrong schema -> no current authority;
6. owner expansion wrong record type -> no current authority;
7. owner expansion matching root but wrong branch -> no current authority;
8. valid real-shaped Root-D witness still reaches `AUTHORIZED_CURRENT`;
9. valid real-shaped Gate-0 witness still reaches `AUTHORIZED_CURRENT`;
10. path outside validated task-packet domains remains `UNAUTHORIZED`.

Update the real-data guard to verify the actual Root-D authorization record:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-expansion-authorization-20260924-v1.json`

has:

- schema `portfolio-root-expansion-authorization.v1`;
- record type `OWNER_AUTHORIZED_ROOT_EXPANSION`;
- a Root-D entry matching the real manifest slot's root id + branch.

## 7. TRUE TDD ORDER MUST REMAIN TRUE

Integrate these corrected tests into the existing TDD ordering.

Do not move product GREEN before the new RED tests.

In particular:

- baseline/citation/amendment identity tests must be RED before their GREEN implementation;
- current-root/task-packet/witness binding tests must be RED before current-write GREEN.

Any test that already passes against the preceding production state must be labeled GUARD rather than RED.

## 8. SELF-REVIEW REQUIREMENTS

Before committing the plan, mechanically confirm:

- frozen baseline `subtree_tree_sha` helper does not create an extra `src/` parent;
- no planned baseline path can become `src/src/...`;
- path-change fixture preserves the original cited blob SHA;
- test asserts current path blob != cited blob;
- manifest amendment metadata is required, not optional;
- manifest/record record_id equality is enforced;
- manifest/record ordinal equality is enforced;
- amendment ordinals are unique + strictly increasing;
- validated task packet is same root + same branch;
- owner-expansion witness searches for the exact current root;
- unrelated-root owner-expansion test exists;
- wrong-branch owner-expansion test exists;
- valid Gate-0 and valid Root-D positive tests both exist;
- no invented permissive current-authority schema remains;
- prior ten corrections remain present;
- only two future implementation paths remain writable;
- implementation remains unauthorized;
- all Python/Bash blocks parse;
- no placeholder/TODO remains;
- `git diff --check`;
- changed path for this turn is exactly the plan file.

## 9. AUTHORIZED WRITE THIS TURN

Modify exactly:

`docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`

No other file.

## 10. COMMIT / PUSH

If self-review passes:

- commit only the corrected plan;
- normal non-force push Root-H branch;
- re-read the remote plan;
- verify frozen spec remains
  `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- verify script remains
  `7b681fd60408b39b48f15f148e4247a142865b20`;
- verify test file remains absent;
- verify main/admin unchanged.

STOP after documentation durability.

## 11. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_V3_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=

SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8
PLAN_BLOB_SHA=

BASELINE_SUBTREE_IDENTITY=FIXED
EXACT_CITED_BLOB_PATH_CHANGE_FIXTURE=FIXED
AMENDMENT_ID_ORDINAL_BINDING=FIXED
CURRENT_AUTHORITY_ROOT_PACKET_BINDING=FIXED

PLAN_SELF_REVIEW_COVERAGE=
CODE_BLOCK_PARSE_CHECK=
CHANGED_PATHS=

SPEC_STATUS=APPROVED
PLAN_STATUS=READY_FOR_OWNER_REVIEW
IMPLEMENTATION_AUTHORIZED=false

PRODUCT_OR_TEST_PATHS_MUTATED=NO
SPEC_MUTATED=NO
MAIN_MUTATED=NO
ADMIN_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE
REMOTE_DURABILITY_VERIFIED=YES/NO

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action if clean:

- owner/coordinator performs final Root-H plan review;
- only then may a separate explicit Root-H implementation authorization bind:
  - exact final Root-H start SHA;
  - approved spec blob;
  - approved final plan blob;
  - exactly:
    - `scripts/verify-workspace.sh`
    - `tests/scripts/test_verify_workspace_source_authorization.py`.

STOP.
