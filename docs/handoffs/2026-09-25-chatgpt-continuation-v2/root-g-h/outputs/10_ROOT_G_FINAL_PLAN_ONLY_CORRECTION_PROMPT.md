# DeepSeek Prompt — Root G Final Plan-Only Correction

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This is a **plan-only documentation correction**.

NO SPEC EDIT.
NO PRODUCT CODE.
NO TEST CREATION OR EDIT.
NO CLI/GATE3/HUMAN-DECISION/SCHEMA EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO REAL-MEDIA EXECUTION.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. READ FINAL OWNER-REVIEW ADJUDICATION

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_PLAN_V2_FINAL_OWNER_REVIEW_ADJUDICATION.md`

Then independently re-verify:

- canonical main;
- Root G;
- admin;
- current spec blob;
- current plan blob;
- frozen product target blobs.

At coordinator review time:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root G `=71d4027bc32a6afdc039ead1247240ba6ea16626`
- admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`
- spec blob `=899a40a5fbf4d8195e883bf9b686fab596e80d4e`
- plan blob `=2eed35a17b40f01bad071583c9ea8dcb26b8c883`
- `real_source_service.py=7840268a5cd7775aeb7c64d09cbdd9a1cfe66058`
- `real_plan.py=02a5798d97b4133f82b69183137fd052f9717bc6`.

Do not assume these remain unchanged.

If the spec or either product target changed materially, return:

`STATUS=ROOT_G_FINAL_PLAN_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE EVERYTHING ALREADY ACCEPTED

Do not reopen:

- Root-G architecture;
- spec;
- public interface delta;
- Task-0 three-anchor model;
- temporal predicates;
- duplicate projection semantics;
- exact five test paths;
- D-PROV-1.C negative RED coverage;
- immediate-prior lineage;
- load-then-extend;
- exact `derived_from_refs == [supersedes]`;
- CLI limitation;
- admin allocation;
- no implementation authority.

This turn modifies only the implementation plan.

## 3. CORRECTION A — VALIDATE RAW SEALED LINEAGE BEFORE GATE3 CONSTRUCTION

The current Task 5 ordering is wrong for malformed `supersedes`.

`EditPlanRevision.__post_init__` already validates `supersedes`. If malformed raw lineage is passed into `_construct_real_plan` first, Gate-3 can raise a generic constructor error before Root G emits:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Update Task 5 load steps to this exact order:

1. after canonical envelope and outer `record_digest` validation, obtain raw `pr = record["plan"]`;
2. read raw:
   - `plan_revision`
   - `supersedes`
   - `derived_from_refs`;
3. validate raw Root-G lineage **before** calling `_construct_real_plan`:
   - revision 1: `supersedes is None/absent` AND `derived_from_refs == []`;
   - revision >1: `supersedes` is a lowercase-hex string AND `derived_from_refs == [supersedes]` exactly;
   - otherwise raise `REAL_PLAN_LINEAGE_READBACK_MISMATCH`;
4. only after that construct the `EditPlanRevision`;
5. then verify `plan.to_record() == record["plan"]`;
6. then verify `record["plan_digest"] == plan.digest`;
7. retain all other existing readback/link checks.

Do not catch and relabel arbitrary Gate-3 constructor failures. Validate Root-G raw lineage before construction instead.

## 4. CORRECTION B — ADD MALFORMED/MISSING SUPERSEDES RED TESTS

In Task 4's planned new file:

`tests/vip_fvs/unit/test_real_plan_revision_binding.py`

add concrete RED tests for revision >1 sealed records:

### B1. missing supersedes

Starting from a valid saved revision 2:

- remove `record["plan"]["supersedes"]`;
- leave the existing derived list;
- recompute only outer `record_digest`;
- canonical re-seal.

Expected:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

### B2. malformed supersedes

Starting from a valid saved revision 2:

- set `record["plan"]["supersedes"]` to a malformed value such as `"NOT-LOWERCASE-HEX"`;
- set `derived_from_refs` consistently to `["NOT-LOWERCASE-HEX"]` so the failure is specifically digest-shape validity, not missing-list equality;
- recompute only outer `record_digest`;
- canonical re-seal.

Expected:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Do NOT recompute `plan_digest`.

These tests prove that raw lineage classification runs before both Gate-3 construction and plan-digest comparison.

Retain the existing forged tests for:

- extra unrelated derived ref;
- missing supersedes link in derived list;
- revision-1 carrying lineage.

## 5. CORRECTION C — ADD INVALID prior_revision TYPE RED TEST

Task 5 introduces:

`PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION`.

Task 4 must pin it.

Add:

```python
def test_invalid_prior_revision_type_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION"):
        build_real_edit_plan(
            bundle,
            _accept(bundle, 2),
            plan_id="plan-1",
            plan_revision=2,
            prior_revision=object(),
        )
```

This is a genuine RED against current code because the keyword itself is not yet accepted.

## 6. CORRECTION D — HONESTLY CLASSIFY THE MATCHING MEASURED-TIMEBASE TEST

Keep:

`test_matching_measured_timebase_is_published_as_authority`

but do NOT label it RED.

Against current code, when measured and probe are both `1/1000`, the output values already match because current code publishes the probe tuple.

Classify it as:

`POSITIVE_GUARD`

Its role is to ensure GREEN preserves successful publication and output equality.

The genuine D-PROV-1.C RED cases are:

- missing measured timebase;
- invalid measured timebase;
- measured/probe mismatch;
- all refusal paths publish no review bundle.

Add an explicit code-review item in Task 7:

- verify the GREEN implementation assigns the published `tb` from the validated authoritative measured record after exact tuple equality is proven, rather than continuing to source it from the probe.

Do not invent a brittle source-string test just to manufacture RED.

## 7. UPDATE SELF-REVIEW

Update the mechanical self-review so it includes:

- invalid `prior_revision` type RED test;
- missing `supersedes` RED test;
- malformed `supersedes` RED test;
- raw lineage validation occurs before `_construct_real_plan`;
- matching measured-timebase test is a positive guard, not RED.

Do not claim every new refusal path is covered unless these names are present.

## 8. AUTHORIZED WRITE

Modify exactly:

`docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

No spec edit.
No other file.

## 9. VERIFICATION

Before commit:

- parse every Python code block;
- verify new forged-lineage skeletons are syntactically valid;
- verify `EditPlanRevision.__post_init__` still validates malformed `supersedes` as assumed;
- verify no test/product path is written;
- verify plan still names exact two product + five test surfaces;
- `git diff --check`;
- changed-path set exactly one plan file.

Then:

- commit plan-only correction;
- normal push;
- independently re-read remote plan blob;
- verify spec blob remains `899a40a5fbf4d8195e883bf9b686fab596e80d4e`;
- verify main/product/test paths unchanged.

## 10. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_G_FINAL_PLAN_READY_FOR_OWNER_APPROVAL

CURRENT_MAIN_SHA=
START_ROOT_G_SHA=
FINAL_REMOTE_ROOT_G_SHA=
CURRENT_ADMIN_SHA=

SPEC_BLOB_SHA=899a40a5fbf4d8195e883bf9b686fab596e80d4e
PLAN_BLOB_SHA=

RAW_LINEAGE_PRECONSTRUCTION_VALIDATION=FIXED
MISSING_SUPERSEDES_RED_TEST=ADDED
MALFORMED_SUPERSEDES_RED_TEST=ADDED
INVALID_PRIOR_TYPE_RED_TEST=ADDED
MATCHING_MEASURED_TEST_CLASSIFICATION=POSITIVE_GUARD

PLAN_SELF_REVIEW_COVERAGE=
CODE_BLOCK_PARSE_CHECK=
CHANGED_PATHS=

IMPLEMENTATION_AUTHORIZED=false
PRODUCT_OR_TEST_PATHS_MUTATED=NO
SPEC_MUTATED=NO
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE
REMOTE_DURABILITY_VERIFIED=YES/NO

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action if this passes:

- owner/coordinator performs one final plan approval;
- then a separate explicit owner implementation authorization may name:
  - exact final Root-G start SHA;
  - exact approved spec blob;
  - exact approved plan blob.

STOP.
