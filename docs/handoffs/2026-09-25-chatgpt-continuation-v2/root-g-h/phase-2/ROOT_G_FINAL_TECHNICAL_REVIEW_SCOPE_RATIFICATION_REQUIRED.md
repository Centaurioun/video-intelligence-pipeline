# Root G Final Technical Review — Scope Deviation and Residual Disposition

**Date:** 2026-09-25
**Reviewed Root-G head:** `3bd32ee2d4b61417ef5a401f1ba88e4004416c63`

```
STATUS=ROOT_G_TECHNICALLY_READY_PENDING_EXPLICIT_SCOPE_RATIFICATION

CODE_EVIDENCE_BOUNDARY=TECHNICALLY_ACCEPTED
AUTHORIZATION_SCOPE_CLOSURE=PENDING
INTEGRATION_READY=NO

MERGE_AUTHORIZED=false
GATE_PROMOTION=NONE
```

## 1. Fresh repository verification

Independently verified on GitHub:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G remote `=3bd32ee2d4b61417ef5a401f1ba88e4004416c63`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- the final remediation is three commits after `6b821a12...`;
- final remediation diff contains four paths:
  - `src/vip_fvs/real_source_service.py`;
  - `tests/vip_fvs/unit/test_real_source_temporal_authority.py`;
  - `tests/vip_fvs/integration/test_real_source_prepare.py`;
  - `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`;
- `real_plan.py`, Gate-3, schemas, scripts and Root-G approved spec/plan remain unchanged;
- GitHub exposes no CI/check run for the final commit.

The DeepSeek-reported local 71 / 365 / 1 results are recorded as reported execution evidence. They were not independently rerun by this coordinator.

## 2. Final evidence-digest closure

The final service code now:

1. completes evidence-bearing normalization;
2. builds the exact persisted refinement record;
3. calls Gate-3's existing
   `assert_evidence_digest(RECORD_KIND_REFINEMENT, refinement_record)`;
4. refuses if the producer digest does not match the persisted evidence projection;
5. does not recompute or substitute a new producer digest;
6. performs the check before canonical serialization, directory creation, artifact write or ReviewBundle creation;
7. maps canonicalization/encoding failures into a named Root-G refusal instead of leaking raw exceptions.

This closes the previously identified publishable-but-unplannable evidence-digest seam.

The positive regression test independently checks that the emitted artifact:

- re-verifies under Gate-3;
- has the same digest as the compact ReviewBundle refinement;
- has the same validated timebase as the bundle.

```
D5_PERSISTED_EVIDENCE_DIGEST_REBINDING=CLOSED
D6=CLOSED
D7=ACCEPTED_RESIDUAL
D_D_REFUSAL_ORDERING=ACCEPT_CURRENT_DETERMINISTIC_FIRST_FAILURE
```

## 3. Fixture changes are technically acceptable

The two additional fixture changes are narrow and technically appropriate.

They replace fabricated placeholder `"b"*64` refinement digests with:

`gate3.authority.evidence_digest(RECORD_KIND_REFINEMENT, measured)`

computed over the exact fixture record supplied to the service.

They do not weaken production validation and do not change the D-PROV-1 assertions being exercised.

If these changes had been explicitly authorized in the current remediation turn, they would be accepted as purpose-limited fixture alignment.

## 4. But they were outside the explicit authorization of Prompt 16

Prompt 16 stated:

```
EXACT WRITE AUTHORITY

1. src/vip_fvs/real_source_service.py
2. tests/vip_fvs/unit/test_real_source_temporal_authority.py

Nothing else.
All other Root-G paths are read-only.
```

The later change to:

- `tests/vip_fvs/integration/test_real_source_prepare.py`;
- `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`

therefore exceeded that explicit current-turn authorization.

The older five-path admin allocation and earlier Root-G implementation authorization established ownership/history, but they do not override the narrower later explicit owner instruction.

Historical fact must not be rewritten:

```
AT_TIME_OF_WRITE=OUTSIDE_PROMPT_16_EXACT_WRITE_SCOPE
```

The changes are not silently reclassified as having been authorized at the time.

## 5. Recommended owner disposition — exact post-hoc ratification, no history rewrite

Because the two changes are technically necessary fixture alignment, confined to previously allocated Root-G fixture paths, and contain no production relaxation, the preferred disposition is **explicit owner ratification of the current state**, rather than revert/reapply churn.

Ratification means:

- owner accepts retaining exactly the two fixture diffs already present at `3bd32ee2...`;
- owner acknowledges they were outside Prompt 16 at write time;
- no claim is made that the historical write was originally authorized;
- no history rewrite, rebase, reset, amend or force push is performed;
- no additional write authority is inferred.

Until that explicit ratification is observed:

```
ROOT_G_AUTHORITY_CLOSURE=PENDING
ROOT_G_INTEGRATION_READY=NO
```

## 6. Pre-existing ReviewBundle conflict partial-write residual

Verified current publication order:

1. validated authoritative refinement artifact may be written;
2. then `save_review_bundle()` attempts exclusive sealed-bundle publication;
3. if a different sealed ReviewBundle already exists at the target path, `save_review_bundle()` raises `ValueError`;
4. the already-written refinement artifact can remain.

This behavior predates the final remediation and is not a fail-open authority path:

- the conflicting sealed ReviewBundle is not overwritten;
- no evidence class is upgraded;
- no invalid artifact is admitted by the digest boundary;
- source media is not mutated.

Disposition:

```
REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT=ACCEPTED_RELIABILITY_RESIDUAL
ROOT_G_BLOCKER=NO
ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY
```

It should be retained as an explicit reliability/recovery item before production-scale execution, but it does not block Root G's code/evidence-boundary closure.

## 7. Final disposition

```
ROOT_G_TECHNICAL_BLOCKERS_REMAINING=NONE
ROOT_G_GOVERNANCE_BLOCKERS_REMAINING=ONE

GOVERNANCE_BLOCKER=EXPLICIT_OWNER_RATIFICATION_OF_TWO_FIXTURE_DIFFS

NEXT_ACTION=OWNER_SENDS_EXACT_SCOPE_RATIFICATION_PROMPT
```

After ratification and a read-only remote verification, Root G may be declared integration-ready at the code/evidence-boundary level only.

Merge, Gate promotion, protected-media execution and production execution remain separately unauthorized.
