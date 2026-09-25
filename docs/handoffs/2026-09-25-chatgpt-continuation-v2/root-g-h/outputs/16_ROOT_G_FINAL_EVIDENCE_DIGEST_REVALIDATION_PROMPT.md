# DeepSeek Prompt — Root G Final Evidence-Digest Revalidation

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G implementation session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This turn is a **single final bounded remediation**.

It authorizes only evidence-digest revalidation of the normalized authoritative refinement before publication.

NO architecture redesign.
NO spec rewrite.
NO implementation-plan rewrite.
NO admin rewrite.
NO Gate-3 edit.
NO real_plan edit.
NO fixture edit.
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

## 1. READ OWNER/COORDINATOR FINAL REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_D5_D6_FINAL_OWNER_REVIEW_ADJUDICATION.md`

This owner prompt explicitly authorizes the one remaining two-path evidence-digest closure described there.

The following owner decisions are frozen and must not be reopened:

- D6 evidence-class seam is CLOSED;
- D7 diagnostic helper is an ACCEPTED_RESIDUAL;
- D-D refusal ordering is accepted as deterministic first failure;
- no multi-code collector;
- the additional fail-closed hardening already present at `6b821a12...` is RATIFIED and must remain.

## 2. FROZEN START ANCHORS

Before any write, fetch and verify:

```
AUTHORIZED_REMEDIATION_START_SHA=6b821a12bc27ebae7ffcc1641fa63fcb2a5b64ef
CURRENT_MAIN_SHA_EXPECTED=d3b477db97541d7cd2775e7c42381eb4875de519
CURRENT_ADMIN_SHA_EXPECTED=41b5db6e677787ec88e0355dd70ea8fff10177db

REAL_SOURCE_SERVICE_BLOB=ec192c56a00a9fd5c36fa10cf51ac358d97cf9c1
TEMPORAL_TEST_BLOB=805bbd4a23c72501e9a3043ce9ebab50bb305153
REAL_PLAN_BLOB_READ_ONLY=117d78eec5f01c315ba06a92e72ade8e4a917b9f

APPROVED_SPEC_BLOB=899a40a5fbf4d8195e883bf9b686fab596e80d4e
APPROVED_PLAN_BLOB=c02cc0f70975b50dab8fee9e168a3011bc5359d9
```

If any writable target or approved Root-G doc blob is stale, return:

`STATUS=ROOT_G_FINAL_DIGEST_REVALIDATION_BLOCKED_STALE_PRECONDITION`

with exact observed values and STOP.

Do not reset, rebase, cherry-pick, or rewrite history to force a match.

## 3. EXACT WRITE AUTHORITY

This prompt grants writes to exactly:

1. `src/vip_fvs/real_source_service.py`
2. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

Nothing else.

All other Root-G paths are read-only.

## 4. PROBLEM TO CLOSE

At the current head the service:

1. receives an authoritative Gate-3 refinement;
2. validates/normalizes its measured `time_base`;
3. constructs `refinement_record = dict(authoritative)`;
4. replaces `refinement_record["time_base"]` with the validated plain `{"num","den"}`;
5. persists the normalized record;
6. carries forward the producer-supplied `evidence_digest`.

Gate-3's refinement evidence projection includes `time_base`.

Downstream `real_plan._load_authoritative_refinement()` calls:

```python
_gate3_authority.assert_evidence_digest(
    _gate3_authority.RECORD_KIND_REFINEMENT,
    record,
)
```

and refuses a mismatch.

Therefore the service must never publish a normalized authoritative record whose persisted evidence projection no longer matches its declared `evidence_digest`.

## 5. REQUIRED PRODUCTION CHANGE

After all evidence-bearing normalization has been applied to `refinement_record`, but **before**:

- canonical serialization;
- directory creation;
- artifact write;
- ReviewBundle creation;

validate the record with the existing Gate-3 authority verifier.

Required logic, semantically:

```python
digest_check = _gate3_authority.assert_evidence_digest(
    _gate3_authority.RECORD_KIND_REFINEMENT,
    refinement_record,
)
if not isinstance(digest_check, str) or digest_check != evidence_digest:
    raise _refuse("AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH")
```

Do not recompute and replace the producer's digest.

A mismatch is a refusal.

Do not invent a second digest algorithm.

Use the existing Gate-3 authority function only.

The added:

- `source_probe_artifact_ref`;
- `source_probe_digest`

may remain in `refinement_record`; they are not part of the Gate-3 refinement evidence projection.

The normalized `time_base` must already be present before the digest check because it **is** evidence-bearing.

## 6. DIGEST SHAPE

The existing missing-digest refusal must remain.

Also fail closed for a syntactically invalid digest before publication.

A convenient rule is:

- first preserve the current explicit missing/empty check;
- then let `assert_evidence_digest` enforce Gate-3's 64-lowercase-hex digest shape and projection equality;
- map any non-admission result to:
  `AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH`.

Do not expose Gate-3 refusal objects through this product API.

## 7. TDD — REQUIRED RED TESTS

Use the existing generated-fixture seam.

### Test A — forged otherwise-valid digest

Create an otherwise valid MEASURED authoritative refinement, but set:

```python
"evidence_digest": "0" * 64
```

where that is not the true projection digest.

Expected pre-change:

- preparation can publish.

Required post-change:

- `RealSourcePreparationRefusal`;
- contains `AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH`;
- no authoritative refinement artifact;
- no `review-bundle.json`.

### Test B — invalid digest shape

Use an otherwise valid record with a non-64-hex digest such as:

`"not-a-digest"`.

Required:

- refusal before any artifact/bundle publication;
- named mismatch code above.

If current code already refuses for another explicit evidence-digest code, classify honestly as GUARD; do not manufacture RED.

### Test C — normalization invalidates producer digest

Construct an injected authoritative record whose incoming `time_base` object normalizes to a plain `{"num":1,"den":1000}` but whose declared evidence digest corresponds to a materially different pre-normalized evidence projection.

Required:

- the normalized record is **not** published with the stale digest;
- refusal `AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH`;
- no partial artifact/bundle.

The test must prove the mismatch is caused by evidence-projection disagreement, not by the earlier timebase validity predicate.

### Test D — positive end-to-end digest compatibility guard

Prepare a normal valid generated MEASURED refinement with a **real correct Gate-3 evidence digest**.

After success:

1. load the emitted authoritative refinement JSON;
2. call:

```python
_gate3_authority.assert_evidence_digest(
    _gate3_authority.RECORD_KIND_REFINEMENT,
    artifact,
)
```

3. assert the returned digest equals:
   - `artifact["evidence_digest"]`;
   - `result.bundle.payload["refinement"]["evidence_digest"]`.

This test is the mechanical guarantee that a service-published artifact will not later fail `real_plan` solely because its evidence digest disagrees with the persisted evidence projection.

### Test E — current D5/D6/D7 and hardening regressions remain green

Do not remove or weaken:

- standard extra-key timebase refusal;
- weaker/missing evidence-class refusals;
- positive MEASURED guard;
- D7 non-use guard;
- pre-serialization/no-partial-write guards;
- unsafe refinement-id guards;
- artifact-ref length guard;
- exact-typed source/digest/interval guards.

## 8. IMPORTANT TEST FIXTURE RULE

Existing helper records that currently use placeholder:

`"evidence_digest": "d" * 64`

must not be silently treated as valid positive records for tests that expect successful publication after this change.

For success-path fixtures, compute a real Gate-3 refinement evidence digest using:

```python
_gate3_authority.evidence_digest(
    _gate3_authority.RECORD_KIND_REFINEMENT,
    record_without_or_with_declared_digest,
)
```

as appropriate.

Negative tests may deliberately forge the digest.

Do not weaken the production digest verifier merely to preserve placeholder-positive fixtures.

## 9. MINIMAL GREEN

Modify only `real_source_service.py`.

Expected bounded product change:

- one evidence-digest revalidation after normalized evidence-bearing record construction;
- before serialization and any write.

No refactor of unrelated behavior.

No D-D ordering change.

No D7 removal.

No changes to `real_plan.py` or Gate-3.

## 10. FOCUSED VERIFICATION

Freshly run at minimum:

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_source_temporal_authority.py -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/gate3 -q -p no:cacheprovider
git diff --check
```

No dependency install/download.

The workspace verifier may be run read-only as part of the existing completion protocol; do not edit it and do not repair Root-H failures.

## 11. CODE REVIEW

Before completion, run an independent bounded review over the two-path delta.

The reviewer must attempt to falsify:

1. normalized persisted refinement can carry a stale/forged digest;
2. invalid digest shape can publish;
3. digest is recomputed and silently replaced instead of refused;
4. digest check happens after first artifact write;
5. normal valid Gate-3 refinement is incorrectly refused;
6. emitted normal artifact fails Gate-3 `assert_evidence_digest`;
7. D5/D6/D7 protections regressed;
8. any path outside the two authorized paths changed.

If a defect is found, remediate only inside the two authorized paths using TDD.

## 12. VERIFICATION BEFORE COMPLETION

After review remediation is closed, freshly rerun:

- focused temporal suite;
- full `tests/vip_fvs`;
- `tests/gate3`;
- `git diff --check`;
- implementation delta from `6b821a12...`.

Require the remediation delta to contain exactly the two authorized paths or a subset thereof.

Do not rely on previous 56/350/1 output.

## 13. PUSH / DURABILITY

Only after fresh verification:

1. commit;
2. normal non-force push Root-G branch;
3. fetch;
4. verify local HEAD == remote Root-G HEAD;
5. independently read back the final service/test blobs;
6. verify `main`, admin, Root-G spec/plan, `real_plan.py`, Gate-3 and fixtures unchanged;
7. only then make a completion claim.

No merge.

No Gate promotion.

## 14. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_G_FINAL_DIGEST_REVALIDATION_COMPLETE_FOR_OWNER_REVIEW

OWNER_REMEDIATION_AUTHORIZATION_SOURCE=THIS_OWNER_PROMPT
AUTHORIZED_REMEDIATION_START_SHA=6b821a12bc27ebae7ffcc1641fa63fcb2a5b64ef

START_ROOT_G_SHA=
FINAL_REMOTE_ROOT_G_SHA=
CURRENT_MAIN_SHA=
CURRENT_ADMIN_SHA=

CHANGED_PATHS=

FORGED_DIGEST_RED=
INVALID_DIGEST_SHAPE_TEST=
NORMALIZATION_STALE_DIGEST_RED=
VALID_DIGEST_END_TO_END_GUARD=

FOCUSED_TEMPORAL_RESULT=
VIP_FVS_SUITE_RESULT=
GATE3_SUITE_RESULT=
CODE_REVIEW_STATUS=
VERIFICATION_BEFORE_COMPLETION_STATUS=

D6_STATUS=CLOSED
D7_STATUS=ACCEPTED_RESIDUAL
D_D_REFUSAL_ORDERING=ACCEPT_CURRENT_DETERMINISTIC_FIRST_FAILURE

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

- owner/coordinator performs final Root-G review;
- Root G can then be considered integration-ready at the code/evidence-boundary level;
- merge and Gate promotion remain separate owner decisions.

STOP.
