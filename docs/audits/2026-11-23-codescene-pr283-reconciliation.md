# PR #283 CodeScene audit reconciliation — 2026-11-23

> **Status:** CURRENT_STATE_RECONCILIATION / TRACKED_MAINTAINABILITY_DEBT / NO_REFACTOR_AUTHORIZATION. This addendum preserves the historical report and its original scan claims. It records later repository and GitHub evidence; it is not a new CodeScene scan, functional certification, debt waiver, or authorization to change architecture or refactor.

## Scope and evidence anchors

- The original audit remains byte-for-byte as published in PR #283 at source commit `047959f09a772e089ebe110c60bb366a15e7444d`. Its source blob is `2723527fa7d9b88d6818e7d9844473c41e1cf996` (SHA-256 `d953769c85440c91a0f3587af4fff13c9d462acf09ce8681f99d041c261b3f97`). Its original date, scan identities, metric qualifications, and decisions have not been re-dated or rewritten.
- This reconciliation candidate is based on assigned local main anchor `4e5537b05870c869a34432f987f4e39cbae1af16`. At that anchor the audit is not part of main. At the assigned anchor, PR #314 has merged as `4e5537b05870c869a34432f987f4e39cbae1af16` and PR #313 is closed as superseded. PR #309 remains merged as `c6c1d040d13a84e88067a66ec6530fb8a9bff797`. The `21a4fbb9283f420d50d0e67f5e9d1956af9607b5` value is the earlier PR #310 merge and PR #314 base, not a later main; the dated handoff snapshot still records statuses from before #314 merged and #313 closed. This addendum uses the assigned current-main anchor and does not treat that older handoff snapshot as a current PR-status readback.
- PR #283 remains open at the recorded source HEAD, with one unique path: the historical audit above. Its body records 8439487 on `main@21fa1dc6d15ccfb0e7b4dad666be9e1cff21e4a7`, 8440649 on `main@96e14fd69ce464f7fd621bea3d46556f0f09568b`, and follow-up scan/sample 8442316 whose full-scan SHA and Goal definitions were explicitly `NOT_OBSERVED`.
- The committed 8440649 snapshot at `docs/quality/code-health/snapshots/8440649-96e14fd6.json` classifies the six target scores as historical recorded values derived from owner-relayed Brave observations, not a complete CodeScene export or fresh scan of current main. It explicitly disclaims bug severity, runtime profiling, and trend claims absent comparable scans.

## Current PR #309 and Issue #312 disposition

PR #309 merged at `c6c1d040d13a84e88067a66ec6530fb8a9bff797` from candidate head `9abcede0250ca2c85574bfd101ea466f0e5b7446`. Its PR record describes M0–M8 synthetic-only product work, reports selected synthetic test suites and a smoke run, and states that real/protected media, production rendering/export, authentic external evaluation, and Gate promotion were not observed or authorized. Those implementation and test claims are PR-record evidence; this document does not independently rerun or certify them.

The separate CodeScene evidence for #309 is delta result 8549743 and GitHub check 137512277733: a failed Code Health Review with four hotspot declines, 21 new files below its configured 10.00 threshold, critical rules in 14 files, and advisory rules in 27. Open Issue #312 classifies the result as `TRACKED_DEBT / OWNER RISK-ACCEPTANCE PENDING / NO AUTOMATIC REFACTOR`, states it does not itself demonstrate a functional or security defect, and records that #311 triage found no verified correctness defect or small contract-safe pre-merge refactor. The seven PyTorch-dependent persistent-index tests remain `NOT_REPRODUCED`; real-data performance and actual OTIO/NLE import remain `NOT_OBSERVED`.

Accordingly, the demonstrated work in #309 is the synthetic implementation and its reported bounded verification. CodeScene signals maintainability risk and module-boundary debt; it is not proof that this work contains a functional defect, nor proof that every flagged file needs refactoring before its synthetic-only integration. Owner acceptance of the scoped risk for #309 integration is not a green CodeScene result, a general waiver, or authorization for cleanup.

## Keep the #266 exception separate

The frozen alpha backlog and post-#266 handoff describe the older 17-file / 23-finding CodeScene debt as a one-time exception for PR #266 head `3449bf699c2561ab6eabbf15fbc6853204bd7f05`; its historical CodeScene check remains failed and its debt remains tracked. That exception is not a blanket waiver and does not cover PR #309. Conversely, #309's owner risk acceptance and Issue #312 do not settle or rewrite the #266 debt. The historical #283 report's three filename overlaps with the #266 list do not establish that findings are identical, resolved, or accepted under the same decision.

## Claims and decisions still pending

- No CodeScene full scan at the current merged main SHA is evidenced here. Do not present 8439487, 8440649, 8442316, or PR delta 8549743 as a current-main full-scan baseline or comparable trend series.
- The exact source SHA / Goal configuration for 8442316, independently recaptured historical panel deltas, full findings-to-file mapping for #309, and independent reproduction of the #283 owner-relayed panel readings remain `NOT_OBSERVED` in the cited record.
- Issue #312's risk-acceptance status is explicitly pending; the opened issue does not itself prove a separately completed owner decision. Follow-up priorities in #312 are governed work proposals, not approved architecture changes or refactoring assignments.
- No evidence reviewed demonstrates a specific functional or security defect that turns the #283 hotspots into a required alpha fix. No architecture decision or automatic refactor is approved by this reconciliation.

## Disposition

Retain the dated #283 audit unchanged as historical evidence and this file as its dated state reconciliation. Keep #309 maintainability findings tracked under Issue #312, separately from #266's narrow historical exception. Any new scan, debt acceptance, architecture change, or refactoring requires its own scoped evidence and decision. No scan, test, source edit, provider/model activity, media operation, or Gate promotion was performed for this docs-only reconciliation.
