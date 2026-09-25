# DeepSeek Prompt — Root H Final Harness-Only Plan Correction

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

## 1. READ THE OWNER/COORDINATOR V3 REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_IMPLEMENTATION_PLAN_V3_FINAL_REVIEW_ADJUDICATION.md`

Freshly verify:

```
main=d3b477db97541d7cd2775e7c42381eb4875de519
Root-H=836c5f5b0d81a26d4909b61fc950eac9000ba82f
admin=41b5db6e677787ec88e0355dd70ea8fff10177db
spec=14a0419091a88282059b7e4fa345a13f2e91e0d8
plan=31b9f7cb5d45f029e6e9a677828d730a5619a757
script=7b681fd60408b39b48f15f148e4247a142865b20
```

If frozen spec or script changed materially, return:

`STATUS=ROOT_H_FINAL_HARNESS_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE ALL ACCEPTED V3 DESIGN

Do not reopen:

- frozen design/spec;
- exact baseline subtree identity;
- exact cited-blob authority semantics;
- source-local historical pairing;
- amendment schema/type/status/record_id/ordinal binding;
- same-root/same-branch task-packet validation;
- exact owner-expansion root+branch witness;
- Gate-0 witness archetype;
- untracked absolute denial;
- empty-derived-authority denial;
- no authority-ref seam;
- fake-gh/no-real-network rule;
- TDD ordering;
- implementation delta base;
- review/remediation/push/durability order;
- exact two implementation paths.

This turn fixes only the executable test-harness text inside the plan.

## 3. CORRECTION A — ONE JSON SERIALIZATION CONTRACT

The current plan advertises conflicting `write_json_blob` signatures and implements:

```python
def write_json_blob(repo, content):
    return write_blob(repo, content)
```

while callers now pass dictionaries.

Replace this with exactly one JSON serialization contract.

Recommended shape:

```python
def json_text(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def write_json_file(repo, relpath, obj):
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(json_text(obj))


def write_json_blob(repo, obj):
    return write_blob(repo, json_text(obj))
```

Requirements:

- `write_json_blob` accepts JSON-compatible Python objects, not pre-serialized strings;
- `write_json_file` and `write_json_blob` use the exact same bytes;
- all existing dict call sites remain valid;
- remove duplicate/conflicting interface bullets.

Add a harness self-test:

```python
def test_json_blob_helper_matches_file_bytes():
    repo = make_repo()
    obj = {"a": 1, "b": ["x"]}
    sha = write_json_blob(repo, obj)
    rel = f"{AUTH_DIR}/same.json"
    write_json_file(repo, rel, obj)
    file_sha = must(repo, "hash-object", "--", rel)
    assert file_sha == sha
    assert run(repo, "cat-file", "-e", sha + "^{blob}").returncode == 0
    assert run(repo, "cat-file", "blob", sha).stdout == json_text(obj)
```

Equivalent executable test is acceptable.

## 4. CORRECTION B — TEST MISSING EXACT BLOB, NOT MISSING PATH

Remove or rename the misleading:

`citation_path_missing`

fixture switch.

The frozen design says citation `path` is provenance only. Deleting/changing the path while the exact cited blob remains available must not simulate a missing cited preimage.

Introduce:

`citation_blob_missing=True`

or equivalent.

For this case:

1. choose a syntactically valid lowercase-hex Git object id;
2. confirm it is absent in that temporary repository;
3. set:
   `recorded_write_domain_citation["blob_sha"] = missing_sha`;
4. do not write that object with `hash-object -w`;
5. the authority commit must still be constructed successfully;
6. the product resolver must reach `blob_exists(missing_sha) == False` and DENY.

Recommended helper logic:

```python
if citation_blob_missing:
    cited_blob = "f" * 40
    assert run(repo, "cat-file", "-e", cited_blob + "^{blob}").returncode != 0
else:
    cited_blob = write_json_blob(repo, domain_doc)
```

Use any valid absent object id, but verify absence dynamically.

The provenance path may still contain a normal JSON document; that path must not rescue the missing exact blob.

Replace the test with:

`test_cited_blob_object_missing_denies`.

Required assertions:

- `build_authority(...)` succeeds;
- resolver execution returns non-zero;
- refusal mentions cited blob/preimage not resolvable;
- failure occurs in resolver behavior, not fixture commit construction.

## 5. CORRECTION C — DISTINCT POSITIVE PATH-ADVANCE/PATH-REMOVAL GUARD

Keep the existing exact-blob path-change test and make its semantics explicit.

It must prove:

- original cited blob exists;
- canonical admin commit's provenance path resolves to a different blob **or is absent**;
- citation still points to the original blob;
- historical classification succeeds.

If you add a path-removal variant, ensure the removed path is not left in `auth_paths` passed to `commit_isolated`.

Path removal/change is a **positive exact-blob GUARD**, not the missing-blob negative test.

## 6. CORRECTION D — REMOVE DUPLICATE HELPERS / INTERFACE DECLARATIONS

The V3 plan contains two consecutive definitions of:

`write_tree_from_files(repo, files)`.

Keep exactly one canonical corrected version.

Also keep exactly one interface declaration each for:

- `temp_index`;
- `write_json_blob`.

The generated test-file block should contain one implementation of each helper.

## 7. EXECUTABLE HARNESS CHECK

Before committing the corrected plan, extract the complete planned Task-1 Python test-file block to a temporary file and actually execute at least the harness-only tests that do not depend on the future product behavior.

At minimum execute and report:

- JSON blob/file byte identity helper;
- nested baseline tree construction;
- original cited blob survives changed provenance path;
- missing exact cited blob fixture builds successfully;
- amendment 1,2 happy-path fixture builds;
- valid Gate-0 fixture builds;
- valid Root-D expansion fixture builds.

The purpose is to verify the **plan text itself**, not an external scratch model with subtly different helper code.

Do not claim executable validation from a model that is not byte-equivalent to the planned block.

## 8. SELF-REVIEW

Mechanically confirm:

- one `write_tree_from_files` definition;
- one `write_json_blob` definition;
- `write_json_blob` receives dict/object and serializes it;
- `write_json_file` uses identical serialization;
- no `citation_path_missing` negative test remains;
- missing-blob test uses a truly absent object id;
- missing-blob fixture reaches resolver, not Git-add failure;
- changed/removed provenance path remains a separate positive exact-blob guard;
- all prior H-P1/H-P2 corrections remain present;
- exactly two future implementation paths remain writable;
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
- re-read remote plan blob;
- verify spec remains
  `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- verify script remains
  `7b681fd60408b39b48f15f148e4247a142865b20`;
- verify implementation test file remains absent;
- verify main/admin unchanged.

STOP after documentation durability.

## 11. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_V4_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=

SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8
PLAN_BLOB_SHA=

JSON_BLOB_HELPER_CONTRACT=FIXED
MISSING_EXACT_BLOB_FIXTURE=FIXED
PATH_ADVANCE_POSITIVE_GUARD=FIXED
DUPLICATE_HELPERS_REMOVED=YES

PLANNED_HARNESS_EXECUTION=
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

Expected next action if clean:

- owner/coordinator performs final Root-H plan review;
- only then may a separate explicit Root-H implementation authorization bind:
  - exact final Root-H start SHA;
  - approved spec blob;
  - approved final plan blob;
  - exactly:
    - `scripts/verify-workspace.sh`
    - `tests/scripts/test_verify_workspace_source_authorization.py`.

STOP.
