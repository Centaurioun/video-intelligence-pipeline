# Pilot-1 certification lane C

## Identity and preflight

```text
run_id=run-20260913-issue15-pilot1
lane_id=cert-c
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/pilot1-cert-c
branch=agent/pilot1-cert-c
base_sha=db0f357dd2fff05018543094bf9719ffeb7fed57
head_sha_at_preflight=db0f357dd2fff05018543094bf9719ffeb7fed57
write_mode=REVIEW_ONLY
allowed_write_paths=docs/portfolio-runs/run-20260913-issue15-pilot1/certifiers/cert-c.md
model/reasoning=gpt-5.6-luna / medium
```

The preflight passed: this is the assigned isolated worktree and non-`main`
branch, and the observed head equals the immutable certification SHA. The
goal objective file was read before substantive review. No child was spawned.

## Review scope and evidence

Reviewed the complete Pilot-1 run cone at `db0f357`, including the manifest,
backup/recovery records, frozen shared-contract registry, authorization matrix,
both controller packets/memos/receipts, deferred integration ledger/intake,
and measurement table. Also inspected the B synthetic fixture and commit
ancestry. The run remains documentation-only/local-synthetic; forbidden
archive/media/model/provider/network/destructive surfaces are not evidenced as
used.

Evidence classification is generally disciplined: local checks and synthetic
timings are `MEASURED`, carried-forward M3 is `MATCHED`, and unavailable real
runtime/corpus/provider/scale facts are `NOT_OBSERVED`. No `VISUALLY_OBSERVED`,
`AUDIO_OBSERVED`, or unsupported product-capability claim was found.

## Checks run

| check | result | observation |
|---|---|---|
| `git diff --check db0f357^ db0f357` | PASS | no whitespace errors |
| `python3 -m py_compile docs/portfolio-runs/run-20260913-issue15-pilot1/controllers/B/synthetic_characterization.py` | PASS | fixture compiles |
| frozen base/object checks | PASS | `57fc653…`, both candidate objects, and `db0f357…` exist; frozen base is an ancestor of integration |
| exclusive changed-path audit | PASS | all changes are in the declared portfolio/controller cones |
| tracked-secret scan of run cone | PASS | no high-confidence credential/private-key match |
| `bash scripts/verify-workspace.sh` | FAIL, baseline | same three failures at frozen base and candidate: non-main lane, reference-pack source/map integrity, prototype `.env.local`; these are not introduced by this candidate |
| forbidden-operation review | PASS/NOT_OBSERVED | no network/provider/model/archive/media/destructive operation in the fixture or receipts; real surfaces remain `NOT_OBSERVED` |

## Findings / blockers

### C-01 — Controller B misbinds the `PILOT_BASE_SHA` field (blocking)

The immutable manifest and shared-contract registry define
`PILOT_BASE_SHA=57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`, and the manifest
declares both controllers against that base. Controller B’s milestone receipt,
however, labels `abb3af7928466ab434ecbedcf2bd12a93fa4d13e` as
`PILOT_BASE_SHA`; its lane memo likewise records that execution-branch SHA as
the lane base. `abb3af7` is the bootstrap commit after the frozen base, not the
frozen portfolio base. The A receipt keeps these identities separate. This
violates the run’s immutable identity/binding contract and must be corrected or
explicitly reconciled before closeout; certification must not silently accept
the mislabeled SHA.

### C-02 — “Two-controller overlap” is not implemented by the fixture (blocking)

`controllers/B/synthetic_characterization.py::run_two()` executes one sleep,
then the recovery sleep, then two more sleeps in a single process/thread. It
does not start concurrent controller streams or measure overlap; the comment
claiming that streams “overlap” is contradicted by the implementation. The
reported doubled child count and 6.4% wall-clock comparison therefore support
only a sequential synthetic accounting fixture, not the stated bounded
concurrency characterization. The run should either implement/test genuine
bounded concurrency (with deterministic task accounting and recovery) or
downgrade the claim and topology inference before accepting the measured
disposition.

## Recovery, handoff, and disposition assessment

The freeze tag, bundle reference, recovery procedure, controller milestone
receipts, and integration ledger provide a durable recovery narrative. No
interruption was injected into bootstrap, while B records a synthetic recovery
interval; actual host/process-boundary recovery remains `NOT_OBSERVED`. The
candidate is isolated and no direct canonical-main write is evidenced.

Because C-01 is an identity/binding defect and C-02 undermines the central
concurrency measurement, the final measured topology disposition is not
supported by this immutable candidate. No topology expansion should be
authorized from this evidence. A corrected candidate should be re-certified
from one fresh immutable SHA.

**VERDICT: NEEDS_WORK**

**BLOCKERS:** C-01 misbound `PILOT_BASE_SHA`; C-02 sequential fixture presented
as concurrency characterization; workspace verifier baseline failures remain
`NOT_OBSERVED`/environmental and are not candidate-caused.

**CANDIDATE CHANGES:** none; review memo only.
