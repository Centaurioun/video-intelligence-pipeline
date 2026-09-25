# Root H Implementation Plan V3 — Owner/Coordinator Final Review

**Date:** 2026-09-25
**Reviewed Root-H head:** `836c5f5b0d81a26d4909b61fc950eac9000ba82f`
**Approved spec blob:** `14a0419091a88282059b7e4fa345a13f2e91e0d8`
**Reviewed plan blob:** `31b9f7cb5d45f029e6e9a677828d730a5619a757`

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_V3_NEEDS_ONE_FINAL_HARNESS_CORRECTION
DESIGN_STATUS=APPROVED
SPEC_STATUS=APPROVED
PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh repository verification

Independently verified:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H remote `=836c5f5b0d81a26d4909b61fc950eac9000ba82f`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- V3 correction commit parent `=cd15ee87906297cad360900719cc8f78ab9760c2`;
- the V3 commit modifies exactly the implementation-plan document;
- frozen spec remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- `scripts/verify-workspace.sh` remains `7b681fd60408b39b48f15f148e4247a142865b20`;
- no product/test implementation occurred.

The four H-P2 design corrections are present and directionally correct. Two executable harness defects remain.

## 2. H-P3-1 — write_json_blob signature/implementation is inconsistent with every corrected call site

The plan advertises both:

- `write_json_blob(repo, obj) -> str`;
- `write_json_blob(repo, content: str) -> str`.

The actual helper is:

```python
def write_json_blob(repo, content):
    return write_blob(repo, content)
```

but V3 now calls it with dictionaries:

```python
write_json_blob(repo, domain_doc)
write_json_blob(repo, changed_doc)
write_json_blob(repo, base_record)
write_json_blob(repo, record)
```

`write_blob()` passes the value to:

`subprocess.run(..., text=True, input=content)`.

A Python `dict` is not valid text input. The generated test file would fail in the harness before exercising the resolver.

### Required correction

Define exactly one JSON helper with one contract:

```python
def json_bytes_text(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"

def write_json_blob(repo, obj):
    return write_blob(repo, json_bytes_text(obj))
```

and make `write_json_file()` use the same serialization helper so:

`hash(blob bytes) == hash(committed file bytes)`

whenever the same object is represented both ways.

Remove the duplicate interface declaration.

Add a harness self-test proving:

1. `write_json_blob(repo, {"a": 1})` succeeds;
2. `git cat-file blob <sha>` equals the bytes written by `write_json_file(..., {"a":1})`;
3. the blob is actually present via `cat-file -e <sha>^{blob}`.

## 3. H-P3-2 — cited-blob-missing fixture tests the wrong condition and may fail before the resolver

The test is named:

`test_cited_blob_missing_denies`

but the builder currently:

1. writes the cited JSON blob with `-w`, so the exact blob **exists** in the object database;
2. writes the provenance path;
3. appends that path to `auth_paths`;
4. deletes only the worktree path;
5. leaves the deleted path in `auth_paths`.

This has two problems.

### Semantic defect

Under the frozen exact-blob design, a missing/changed provenance path does **not** make a valid cited blob unavailable. If the exact cited blob exists, path disappearance alone must not trigger the "cited blob missing" refusal.

### Harness defect

`commit_isolated()` starts from an empty index and executes:

`git add -- <all auth_paths>`.

A deleted path that remains in `auth_paths` can make the fixture fail during commit construction before the product resolver runs.

### Required correction

Replace the misleading `citation_path_missing` mechanism with an exact-object-missing mechanism, e.g.:

```
citation_blob_missing=True
```

For that case:

- do not create/write the cited blob object;
- put a syntactically valid but nonexistent object id in `recorded_write_domain_citation.blob_sha`;
- the provenance `path` may exist or not; it is not authority;
- the authority commit itself must build successfully;
- the resolver must then deny because `blob_exists(cited_sha)` is false.

Use a valid-length lowercase-hex SHA which is confirmed absent in that temporary repository.

Keep the distinct exact-blob/path-advanced test that proves a changed path does not invalidate an existing cited blob.

Add two separate tests:

1. `test_cited_blob_object_missing_denies`;
2. `test_cited_blob_survives_provenance_path_removal_or_change` (GUARD/positive exact-blob behavior).

Do not conflate missing path with missing blob.

## 4. Minor mechanical cleanup required with the same correction

The V3 test block contains two consecutive definitions of:

`write_tree_from_files(repo, files)`.

The second overrides the first, so this is not a behavior blocker by itself, but an implementation plan that says "create exactly this content" should not carry duplicate helper definitions.

Remove the duplicate and retain one canonical helper.

Also remove the duplicate `write_json_blob` interface bullet.

## 5. Accepted V3 corrections

Do not reopen:

- baseline subtree identity;
- original cited blob preserved across path change;
- amendment schema/type/status/record_id/ordinal binding;
- unique/strictly increasing amendment ordinals;
- same-root/same-branch task-packet validation;
- owner-expansion exact root+branch witness;
- Gate-0 witness archetype;
- source-local historical pairing;
- untracked absolute denial;
- empty-derived-authority denial;
- no alternate authority-ref seam;
- fake-`gh` requirement;
- RED→GREEN task ordering;
- implementation-delta base;
- review/remediation/push/durability ordering;
- exact two future implementation paths.

## 6. Final disposition

```
ROOT_H_DESIGN=APPROVED
ROOT_H_SPEC=APPROVED
ROOT_H_PLAN_OWNER_APPROVAL=NO

BLOCKERS=
  H-P3-1_JSON_BLOB_HELPER_CONTRACT
  H-P3-2_MISSING_BLOB_FIXTURE_SEMANTICS

MECHANICAL_CLEANUP=
  REMOVE_DUPLICATE_WRITE_TREE_HELPER
  REMOVE_DUPLICATE_WRITE_JSON_BLOB_INTERFACE

SPEC_CHANGE_REQUIRED=NO
ADMIN_CHANGE_REQUIRED=NO
IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=SAME_ROOT_H_SESSION_ONE_FINAL_PLAN_ONLY_HARNESS_CORRECTION
```
