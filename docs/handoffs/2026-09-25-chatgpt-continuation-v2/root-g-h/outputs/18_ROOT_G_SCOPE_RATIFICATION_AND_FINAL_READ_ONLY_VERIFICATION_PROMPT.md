# DeepSeek Prompt — Root G Exact Scope Ratification and Final Read-Only Verification

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G implementation session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

**Sending this prompt directly constitutes explicit owner ratification of retaining exactly the two fixture changes identified below.**

This is a **READ-ONLY verification turn**.

NO code change.
NO test change.
NO docs change on Root G.
NO amend.
NO rebase.
NO reset.
NO cherry-pick.
NO force push.
NO history rewrite.
NO merge.
NO Gate promotion.
NO protected/archive media.
NO provider/model activity.
NO dependency install/download.

## 1. READ THE OWNER/COORDINATOR FINAL TECHNICAL REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_FINAL_TECHNICAL_REVIEW_SCOPE_RATIFICATION_REQUIRED.md`

Expected Root-G head at review time:

`3bd32ee2d4b61417ef5a401f1ba88e4004416c63`

Expected main:

`d3b477db97541d7cd2775e7c42381eb4875de519`

Expected admin:

`41b5db6e677787ec88e0355dd70ea8fff10177db`

## 2. OWNER RATIFICATION — EXACTLY TWO HISTORICAL FIXTURE DIFFS

The owner now explicitly ratifies **retaining the current contents** of exactly:

1. `tests/vip_fvs/integration/test_real_source_prepare.py`
2. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`

as they exist at Root-G head:

`3bd32ee2d4b61417ef5a401f1ba88e4004416c63`.

This ratification is intentionally narrow.

It does **not** assert that these writes were authorized at the time they were originally made under Prompt 16.

Historical fact remains:

`AT_TIME_OF_WRITE=OUTSIDE_PROMPT_16_EXACT_WRITE_SCOPE`.

This prompt only authorizes keeping the exact current fixture diffs as accepted project state from this point forward.

Do not rewrite history to make the earlier write appear authorized.

## 3. REQUIRED READ-ONLY VERIFICATION

Freshly fetch and verify:

1. Root-G remote head is exactly
   `3bd32ee2d4b61417ef5a401f1ba88e4004416c63`;
2. main and admin remain at the expected SHAs;
3. final remediation delta from
   `6b821a12bc27ebae7ffcc1641fa63fcb2a5b64ef`
   contains exactly:
   - `src/vip_fvs/real_source_service.py`
   - `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
   - `tests/vip_fvs/integration/test_real_source_prepare.py`
   - `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`;
4. the two ratified fixture diffs only replace placeholder evidence digests with Gate-3-derived evidence digests and do not weaken D-PROV-1 assertions;
5. `src/vip_fvs/real_plan.py`, `src/gate3/**`, schemas, scripts, Root-G approved spec and plan remain unchanged across the final remediation span;
6. no additional unratified Root-G path change exists;
7. worktree is clean;
8. no force push occurred.

Do not execute implementation work.

## 4. FROZEN TECHNICAL DISPOSITIONS

Do not reopen these owner/coordinator decisions:

```
D5_PERSISTED_EVIDENCE_DIGEST_REBINDING=CLOSED
D6=CLOSED
D7=ACCEPTED_RESIDUAL
D_D_REFUSAL_ORDERING=ACCEPT_CURRENT_DETERMINISTIC_FIRST_FAILURE

REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT=ACCEPTED_RELIABILITY_RESIDUAL
ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY
ROOT_G_BLOCKER=NO
```

No new remediation is authorized in this turn.

If read-only verification discovers a genuinely new mismatch, report it and STOP. Do not repair it.

## 5. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_G_SCOPE_DEVIATION_RATIFIED_AND_FINAL_STATE_VERIFIED

OWNER_RATIFICATION_SOURCE=THIS_OWNER_PROMPT
RATIFIED_ROOT_G_HEAD=3bd32ee2d4b61417ef5a401f1ba88e4004416c63

CURRENT_ROOT_G_SHA=
CURRENT_MAIN_SHA=
CURRENT_ADMIN_SHA=

RATIFIED_FIXTURE_PATH_1=tests/vip_fvs/integration/test_real_source_prepare.py
RATIFIED_FIXTURE_PATH_2=tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py

AT_TIME_OF_WRITE_AUTHORIZATION_STATUS=OUTSIDE_PROMPT_16_EXACT_WRITE_SCOPE
CURRENT_RETENTION_STATUS=OWNER_RATIFIED

FINAL_REMEDIATION_CHANGED_PATHS=
UNRATIFIED_EXTRA_PATHS=NONE/...

ROOT_G_TECHNICAL_BLOCKERS_REMAINING=
ROOT_G_GOVERNANCE_BLOCKERS_REMAINING=

ROOT_G_CODE_EVIDENCE_BOUNDARY_STATUS=
REMOTE_DURABILITY_VERIFIED=
WORKTREE_CLEAN=
FORCE_PUSH_USED=
MAIN_MUTATED=
ADMIN_MUTATED=
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected clean result:

```
ROOT_G_TECHNICAL_BLOCKERS_REMAINING=NONE
ROOT_G_GOVERNANCE_BLOCKERS_REMAINING=NONE
ROOT_G_CODE_EVIDENCE_BOUNDARY_STATUS=INTEGRATION_READY
```

Important:

`INTEGRATION_READY` here means **code/evidence-boundary readiness only**.

It does NOT authorize:

- merge to main;
- Gate promotion;
- provider/model use;
- protected-media execution;
- production execution/export.

STOP after the read-only report.
