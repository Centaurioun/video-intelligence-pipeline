# ADR-007 and ADR-008: T5 recovery source reconciliation

**Scope:** T5 recovery only. This record applies to the isolated candidate based on `137fb38de6527ddfda81a7fef52f3676560322a2`; it does not authorize publication or production operations.

## Ruling

The authoritative baseline already contains `src/vip_fvs/multi_source_recovery.py`, its `multi_source_lifecycle.py` planner, and canonical recovery tests. Their earlier absence was a partial source-snapshot acquisition gap. The separately developed recovery replacement is not canonical and must not replace those modules.

## Applied reconciliation

- Rehydrated the exact pinned recovery module (blob `ee841f26b53a6fff66eb8adac814d45716fd343c`), lifecycle planner (`96ed5a2f109f24572a24f96701a57054e70a41de`), recovery integration test (`f6bf58afccd3f2e74a09b27650533ea718686911`) and corpus-admission test fixture (`dd89d98043ee872900f191c69c3c7fd1c1a86bea`). The prior replacement and its tests are preserved under `the separately preserved candidate area`.
- Retained only justified service checks: the one-entry writer result must match manifest, generation and semantic-space identities; contain exactly one row; and use one of the canonical success dispositions `INDEXED`, `SKIPPED_UNCHANGED`, or `REUSED_DUPLICATE`. Unknown or failed dispositions prevent later removal and final binding.
- Hardened journal failure records to persist only the disposition or exception class. The original callback exception still propagates to the caller; raw exception details are not written into the journal.
- Preserved canonical restart behavior, including skipping operations already marked complete and rerunning synthetic preflight checks. The replacement candidate's alternate operation plan was not adopted.

## Verification and limits

- Exact canonical recovery integration tests plus two new regressions: **10 passed, 2 deselected**. The two deselected preflight tests import `test_corpus_separation`, which requires missing `jsonschema`; no dependency was installed.
- Before deselection, the canonical test file produced **8 passed, 2 failed**; both failures were the same missing `jsonschema` prerequisite, not recovery assertions.
- `.github/workflows/python-synthetic-smoke.yml` at the pinned base selected only two recovery preflight tests. The isolated workflow copy now also selects the two new recovery regressions. No hosted workflow was run.
- The pinned generated operator-journey test file is absent from this partial snapshot; an attempted combined command collected no tests. Its exact workflow selector was observed at the pinned tree, but its dependency closure was not rehydrated here.
- No real media, model inference, dependency installation, remote mutation or publication occurred.

**Status:** ACCEPTED_CONTINUE; source reconciliation is corrected locally. Independent review of the canonical-base hardening and hosted CI remain pending.

## P1 follow-up: unchanged entries and missing generation coverage

Independent review found that the canonical planner emits `UNCHANGED` operations, but the journal had marked them complete without calling the index writer. That could bind an identical manifest to an empty generation. The correction keeps the canonical operation plan and state model: pending `UNCHANGED` operations now call the same idempotent writer as additions and changes, and `UNCHANGED` entries count as successful replacements for removal deferral. Already-COMPLETE operations remain skipped on restart.

The existing persistent-index integration test now starts with `previous_manifest == current_manifest` and an empty index, then verifies SQLite tail reconciliation and retrieval of both synthetic sources. Its selector was added to the isolated pinned `python-synthetic-smoke.yml` copy. The focused canonical recovery run remains **10 passed, 2 deselected**; the two exclusions still require unavailable `jsonschema`. Compileall passed. Independent review of this P1 correction is pending; hosted CI remains unrun.

## Independent review disposition

The read-only reviewer confirmed the unchanged-entry coverage gap is closed with no actionable findings. It verified the test uses an empty index and identical previous/current manifests, observes SQLite tail reconciliation and retrieves both source revisions. Remaining test limitation: crash-after-side-effect replay is covered generically for added entries, not separately for unchanged entries. The reviewer did not run tests.
