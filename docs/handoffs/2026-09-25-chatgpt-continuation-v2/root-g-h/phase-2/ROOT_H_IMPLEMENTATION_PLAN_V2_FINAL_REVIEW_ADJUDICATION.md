# Root H Implementation Plan V2 — Final Owner/Coordinator Review Adjudication

**Date:** 2026-09-25
**Reviewed Root-H head:** `cd15ee87906297cad360900719cc8f78ab9760c2`
**Approved spec blob:** `14a0419091a88282059b7e4fa345a13f2e91e0d8`
**Reviewed plan blob:** `0ff242fea719e288984de2de4e70198f64b50b0a`

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_V2_NEEDS_FINAL_BOUNDED_CORRECTION
DESIGN_STATUS=APPROVED
SPEC_STATUS=APPROVED
PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh repository verification

Independently verified:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H remote `=cd15ee87906297cad360900719cc8f78ab9760c2`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- correction commit parent `=0f7e351491eb684ccbb8a13a026897b1777fbd70`;
- correction commit modifies exactly the Root-H implementation-plan document;
- frozen spec remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- `scripts/verify-workspace.sh` remains `7b681fd60408b39b48f15f148e4247a142865b20`;
- no product/test implementation occurred.

The prior H-P1-1 through H-P1-10 findings are substantively addressed in the plan's intended design. The remaining findings below are defects in the executable plan/harness itself.

## 2. H-P2-1 — baseline harness returns the wrong tree identity

The plan defines:

`write_tree_from_files(repo, files)`

which already creates the nested tree corresponding to the contents of the future `src` subtree.

It then defines:

`write_isolated_tree(repo, "src", files)`

which attaches that subtree under a new `src/` prefix and returns the *repository-root-style* tree containing `src`.

But the frozen authority field is:

`frozen_baseline.subtree_tree_sha`

for the `src` subtree itself.

The rest of the plan treats the returned value as the subtree:

- `tree_listing()` reads it as tree-relative;
- `baseline()` later prepends `src/` to each entry.

With the current helper, a file intended as `src/gate0/a.py` becomes tree-relative `src/gate0/a.py`, and the classifier reconstructs `src/src/gate0/a.py`.

### Required correction

For the frozen baseline, store the **actual contents tree of `src`**, not a parent tree containing an `src` entry.

Simplest supported implementation:

- build the subtree directly with `write_tree_from_files(repo, baseline_files)`;
- use that returned tree as `subtree_tree_sha`;
- derive `tree_relative_form` from that tree;
- derive `repo_relative_form` by prefixing exactly one `src/`.

If `write_isolated_tree` remains for another purpose, it must not be used as the frozen `src` subtree identity.

Add/retain executable harness assertions proving:

- nested `gate0/a.py` exists as tree-relative `gate0/a.py`;
- repo-relative form is exactly `src/gate0/a.py`, never `src/src/gate0/a.py`;
- baseline classification recognizes the tracked `src/gate0/a.py` path.

## 3. H-P2-2 — exact-cited-blob path-change fixture overwrites the blob it is supposed to preserve

The plan's `build_authority(..., citation_path_changed=True)` currently:

1. creates the original domain document;
2. records its blob SHA;
3. overwrites the branch-relative path with different content;
4. **reassigns `dom_blob` to the changed path's blob SHA**;
5. stores that new SHA in `recorded_write_domain_citation.blob_sha`.

That does not test frozen spec §6.2 / case 11. It cites the changed blob rather than preserving the original exact cited preimage.

With the corrected resolver, the test can fail on pointer/value mismatch instead of proving that the original cited blob survives path advancement.

### Required correction

Keep two identities:

- `cited_blob` = original domain document blob;
- `current_path_blob` = later changed branch-relative path blob.

When `citation_path_changed=True`:

- mutate/commit the path content;
- preserve `recorded_write_domain_citation.blob_sha = cited_blob`;
- ensure `current_path_blob != cited_blob`;
- canonical admin ref points at the later commit/tree;
- test asserts classification still succeeds from `cited_blob`.

Add an explicit harness assertion that the path's current blob differs from the citation blob.

## 4. H-P2-3 — amendment record identity/ordinal binding is still incomplete

The prior correction required amendment record schema/type/status plus sufficient ID/ordinal consistency to prevent manifest/record substitution.

The proposed resolver currently validates:

- actual blob;
- schema;
- record type;
- status;
- base links.

But for identity/ordinal it only checks:

```python
ordinal = loaded.get("amendment_ordinal")
if ordinal is not None and not isinstance(ordinal, int):
    raise Deny(...)
```

It does not require the record's:

- `record_id`;
- `amendment_ordinal`

to match the manifest entry.

It also permits manifest amendment schema/type/status metadata to be absent via `(..., None)`, although current owner/admin records supply those fields and the prior review required supported manifest declarations.

### Required correction

For every amendment, fail closed unless the manifest entry has and exactly matches:

- `record_schema_version == AMEND_SCHEMA`;
- `record_type == AMEND_TYPE`;
- `status == OWNER_AUTHORIZED`;
- non-empty `record_id`;
- exact positive integer `amendment_ordinal`.

Then require the loaded record to match:

- `schema_version`;
- `record_type`;
- `status`;
- `record_id`;
- `amendment_ordinal`.

Also require ordinals to be unique and consistent with manifest ordering; for the current manifest, ordinal 1 then ordinal 2.

Add RED tests for at least:

- manifest/record `record_id` mismatch;
- manifest/record ordinal mismatch;
- missing manifest ordinal;
- duplicate/non-monotonic ordinal when multiple amendments exist.

## 5. H-P2-4 — positive current authorization is not fully bound to the resolved root/task packet

The Gate-0 archetype is rooted in real authority data, but the second supported archetype is fail-open.

Current proposed logic for a task packet with:

- `authorized_by_owner_on`;
- `authorization_ref`;

loads the referenced document and returns true whenever:

`refdoc.get("roots")`

is non-empty.

It does **not** require that the authorization document contains the current `root_id`.

Therefore a task packet for root X can reference an owner expansion record authorizing only unrelated root Y and still satisfy `positive_current_witness()`.

The plan also derives write domains from a task packet without requiring the packet's own:

- supported schema;
- `root_id == resolved root_id`;
- `root_branch == resolved slot root_branch`.

Frozen spec §9.2 requires a positive owner/task-packet chain **for that root and that exact path**.

### Required correction — task packet consistency

Before domains or positive witness are used, require:

- `schema_version == execution-root-task-packet.v1`;
- packet `root_id == resolved root_id`;
- packet `root_branch == resolved root slot root_branch`;
- `exclusive_write_paths_or_domains` is a non-empty list/tuple of strings for a positive current claim.

Any mismatch -> no current authority / fail closed.

### Required correction — owner expansion witness

For the `authorized_by_owner_on + authorization_ref` archetype require the referenced record to be exactly the supported owner-expansion shape:

- `schema_version == portfolio-root-expansion-authorization.v1`;
- `record_type == OWNER_AUTHORIZED_ROOT_EXPANSION`;
- correct `portfolio_id`;
- `roots` list contains exactly a matching entry for the resolved root sufficient to bind:
  - `root_id == current root_id`;
  - `branch == current root_branch`;
  - compatible goal identity where available.

A record whose `roots` list authorizes only another root must not grant `AUTHORIZED_CURRENT`.

### Gate-0 witness

The Gate-0 `gate0_authority.owner_implementation_authorization_blob` plus process-index role may remain the supported Gate-0 positive witness because the trusted manifest attaches it to the specific root slot. The task-packet root/branch/schema checks above still apply before its write domains can be used.

Add RED tests for:

- task packet root-id mismatch;
- task packet root-branch mismatch;
- owner expansion record contains roots but not the resolved root;
- owner expansion record has wrong schema/type;
- valid real-shaped Root-D-style expansion still reaches `AUTHORIZED_CURRENT`.

## 6. Accepted parts of V2

Do not reopen:

- exact blob consumption in product logic;
- source-local historical pairing design;
- amendment schema/type/status/base-link concept;
- no alternate authority-ref seam;
- untracked absolute precedence;
- empty-derived-authority denial;
- fake-`gh` safety;
- implementation delta base;
- review/remediation/push/durability ordering;
- exact two implementation paths;
- frozen spec;
- admin allocation.

## 7. Final disposition

```
ROOT_H_DESIGN=APPROVED
ROOT_H_SPEC=APPROVED
ROOT_H_PLAN_OWNER_APPROVAL=NO

BLOCKERS=
  H-P2-1_BASELINE_SUBTREE_IDENTITY
  H-P2-2_PATH_CHANGED_FIXTURE_PRESERVES_WRONG_BLOB
  H-P2-3_AMENDMENT_ID_ORDINAL_BINDING
  H-P2-4_CURRENT_AUTHORITY_ROOT_PACKET_BINDING

SPEC_CHANGE_REQUIRED=NO
ADMIN_CHANGE_REQUIRED=NO
IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=SAME_ROOT_H_SESSION_FINAL_PLAN_ONLY_CORRECTION
```

No architecture restart, new allocation, new implementation path, or spec rewrite is required.
