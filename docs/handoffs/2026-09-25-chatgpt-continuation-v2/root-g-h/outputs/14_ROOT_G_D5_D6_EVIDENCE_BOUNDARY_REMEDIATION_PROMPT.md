# DeepSeek Prompt — Root G Bounded D5/D6 Evidence-Boundary Remediation

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G implementation session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This turn is a **bounded post-implementation remediation**.

It authorizes only the two owner-decided evidence-boundary fixes below.

NO architecture redesign.
NO spec rewrite.
NO implementation-plan rewrite.
NO admin rewrite.
NO Gate-3 edit.
NO real_plan edit.
NO fixture edits.
NO CLI edit.
NO README/docs edit.
NO main mutation.
NO merge.
NO Gate promotion.
NO provider/model activity.
NO protected/archive media.
NO dependency installation/download.
NO force push.
NO destructive Git.

## 1. READ OWNER/COORDINATOR ADJUDICATION

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_IMPLEMENTATION_OWNER_REVIEW_ADJUDICATION.md`

This owner prompt explicitly authorizes the bounded D5/D6 remediation defined there.

Use Superpowers methodology:

- test-driven-development;
- systematic-debugging on any unexpected RED/GREEN result;
- requesting-code-review before completion;
- verification-before-completion before any completion claim.

## 2. FROZEN START ANCHORS

Before any write, fetch and verify:

```
AUTHORIZED_REMEDIATION_START_SHA=7759b6861b63f9afb7b4d8608dc3498557264733
CURRENT_MAIN_SHA_EXPECTED=d3b477db97541d7cd2775e7c42381eb4875de519
CURRENT_ADMIN_SHA_EXPECTED=41b5db6e677787ec88e0355dd70ea8fff10177db

REAL_SOURCE_SERVICE_BLOB=7a44b5bdf7ea8a843ad983f73cd3ddd985b5d2f9
TEMPORAL_TEST_BLOB=6a541199510a039df9f025282372a5b034aab23e
REAL_PLAN_BLOB_READ_ONLY=117d78eec5f01c315ba06a92e72ade8e4a917b9f
```

Also verify approved Root-G spec/plan blobs remain:

```
SPEC=899a40a5fbf4d8195e883bf9b686fab596e80d4e
PLAN=c02cc0f70975b50dab8fee9e168a3011bc5359d9
```

If any writable target or approved doc blob is stale, return:

`STATUS=ROOT_G_D5_D6_REMEDIATION_BLOCKED_STALE_PRECONDITION`

with exact observed values and STOP.

Do not reset/rebase/cherry-pick to force a match.

## 3. EXACT WRITE AUTHORITY

This prompt grants writes to exactly:

1. `src/vip_fvs/real_source_service.py`
2. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

Nothing else.

All other Root-G paths are read-only.

In particular do not edit:

- `src/vip_fvs/real_plan.py`;
- any existing fixture;
- `src/gate3/**`;
- `src/vip_fvs/refinement_adapter.py`;
- CLI;
- schemas;
- docs;
- admin/portfolio files.

## 4. OWNER DECISION D5 — EXACT time_base SHAPE

The service must accept an authoritative measured timebase only when:

```python
isinstance(time_base, Mapping)
set(time_base.keys()) == {"num", "den"}
num and den are exact non-boolean positive integers
```

An authoritative timebase with extra keys must fail closed before any artifact or ReviewBundle publication.

Use the existing refusal token:

`AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`.

Do not relax `real_plan.py`.

Do not normalize/drop extra keys and continue.

This intentionally makes future timebase schema expansion an explicit compatibility decision.

## 5. REQUIRED D5 RED TEST

Add a RED test in:

`tests/vip_fvs/unit/test_real_source_temporal_authority.py`

using the existing generated-fixture preparation seam.

Construct an otherwise valid authoritative measured record with:

```python
"time_base": {"num": 1, "den": 1000, "display_rate": "25"}
```

Expected:

- `RealSourcePreparationRefusal`;
- message contains `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`;
- no `review-bundle.json`;
- no persisted authoritative refinement artifact.

Run it against the start SHA first and record genuine RED behavior.

## 6. OWNER DECISION D6 — NEVER UPGRADE EVIDENCE CLASS

Before publication, the service must require:

```python
authoritative.get("evidence_class") == "MEASURED"
```

If absent or any other value:

`AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`.

This check must occur before:

- refinement artifact write;
- compact refinement construction;
- ReviewBundle publication.

The compact ReviewBundle refinement must then source:

```python
"evidence_class": authoritative["evidence_class"]
```

rather than independently hard-code the class.

`status="MEASURED"` may remain only after the authoritative class has been validated as exactly MEASURED.

Do not broaden accepted classes.

Do not convert `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE` into MEASURED.

## 7. REQUIRED D6 RED TESTS

Add at least:

### D6-A — explicit weaker class

Authoritative record:

```python
"evidence_class": "EDITORIAL_INFERENCE"
```

and injected adapter wrapper still claims:

`binding_eligible=True`.

Expected:

- refusal `AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`;
- no refinement artifact;
- no ReviewBundle.

This is the exact regression that proves the service does not trust the wrapper flag to upgrade evidence class.

### D6-B — missing class

Remove `evidence_class`.

Same expected refusal and no publication.

### D6-C — positive guard

With authoritative `evidence_class="MEASURED"`, successful preparation remains possible and compact refinement class equals the authoritative value.

Label this a positive guard if it already passes pre-change; do not manufacture RED.

## 8. D7 — RETAIN DIAGNOSTIC HELPER, ADD REGRESSION GUARD ONLY

Do not delete or rewrite `_observed_pts`.

Add a test proving exact endpoint selection does not call it.

Recommended structure:

- build a normal selected-stream frame probe;
- monkeypatch `vip_fvs.real_source_service._observed_pts` to raise `AssertionError` if called;
- call `_source_pts_interval(...)`;
- assert the expected frame-derived interval succeeds.

This test is a GUARD, not a behavior-changing RED requirement.

Do not export `_observed_pts`.

## 9. MINIMAL GREEN

Modify only `real_source_service.py`.

The expected bounded implementation is:

1. tighten `_measured_timebase()` to exact keys;
2. add one explicit authoritative evidence-class validation before publication;
3. source compact refinement `evidence_class` from the validated authoritative record.

Do not refactor unrelated logic.

Do not change refusal ordering outside what is necessary for these two predicates.

## 10. FOCUSED VERIFICATION

At minimum freshly run:

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_source_temporal_authority.py -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/gate3 -q -p no:cacheprovider
git diff --check
```

Use the same already-resolved interpreter approach as the completed Root-G run.

No dependency install.

Run the workspace verifier only as a read-only independent check if required by the existing Root-G completion protocol; do not edit it and do not repair Root-H failures.

## 11. CODE REVIEW

Before completion, run an independent bounded review of the two-path remediation.

The reviewer must attempt to falsify:

1. extra-key timebase can still be published;
2. missing/non-MEASURED authoritative class can still publish;
3. wrapper `binding_eligible=True` can upgrade a weaker class;
4. successful MEASURED record loses or changes its class;
5. publication happens before refusal;
6. real_plan/Gate-3/fixtures were modified;
7. endpoint selection accidentally depends on `_observed_pts`.

Any defect found must be remediated only inside the two authorized paths using TDD.

## 12. VERIFICATION BEFORE COMPLETION

After review remediation is closed:

- freshly rerun focused temporal tests;
- freshly rerun full `tests/vip_fvs`;
- freshly rerun `tests/gate3`;
- `git diff --check`;
- verify implementation delta from `7759b686...` contains exactly the two authorized paths.

Do not rely on earlier Root-G test output.

## 13. PUSH / REMOTE DURABILITY

Only after fresh verification:

1. commit bounded remediation;
2. normal non-force push Root-G branch;
3. fetch;
4. confirm local HEAD == remote Root-G HEAD;
5. independently read back both final blobs;
6. confirm main/admin unchanged;
7. confirm no other Root-G path changed in this remediation.

No merge.

No Gate promotion.

## 14. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_G_D5_D6_REMEDIATION_COMPLETE_FOR_OWNER_REVIEW

OWNER_REMEDIATION_AUTHORIZATION_SOURCE=THIS_OWNER_PROMPT
AUTHORIZED_REMEDIATION_START_SHA=7759b6861b63f9afb7b4d8608dc3498557264733

START_ROOT_G_SHA=
FINAL_REMOTE_ROOT_G_SHA=
CURRENT_MAIN_SHA=
CURRENT_ADMIN_SHA=

CHANGED_PATHS=

D5_EXTRA_KEY_TIMEBASE_RED=
D5_EXACT_SHAPE_GREEN=

D6_WEAKER_CLASS_RED=
D6_MISSING_CLASS_RED=
D6_MEASURED_POSITIVE_GUARD=
D6_GREEN=

D7_DIAGNOSTIC_NONAUTHORITY_GUARD=

FOCUSED_TEMPORAL_RESULT=
VIP_FVS_SUITE_RESULT=
GATE3_SUITE_RESULT=
CODE_REVIEW_STATUS=
VERIFICATION_BEFORE_COMPLETION_STATUS=

REMOTE_DURABILITY_VERIFIED=
MAIN_MUTATED=NO
ADMIN_MUTATED=NO
OTHER_ROOT_G_PATHS_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action if clean:

- owner/coordinator performs final Root-G post-remediation review;
- Root G may then be considered integration-ready **only at the code/evidence-boundary level**;
- merge and Gate promotion remain separate owner decisions.

STOP.
