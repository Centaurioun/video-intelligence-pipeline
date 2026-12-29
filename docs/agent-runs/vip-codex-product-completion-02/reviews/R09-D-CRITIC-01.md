# R09-D independent critic review

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**Disposition:** NEEDS_CORRECTION
**Reviewed candidate:** `3489772d27efec0f9bbc57624c7ffeca65799476`
**Tree:** `7a21203e8b47d7101b21f18428bf07956bfbe63b`
**Parent:** `973fed094fd4e5bde239e4162d0ec9cb86b90540`
**Worktree:** `<review-worktree>`
**Changed path:** this review memo only

## Scope and verification

Verified the repository root and exact HEAD, tree, and parent above after Worktree Admin bound the worktree to branch `codex/vip-r09d-critic`. The worktree was clean before review; the exact requested candidate identities match. The package itself names parent `973fed094fd4e5bde239e4162d0ec9cb86b90540` as its base.

Reviewed `R09-D-SYNTHETIC-ACCEPTANCE-PACKAGE.md`, governing H3 F24 in `docs/superpowers/plans/2026-12-17-vip-discovery-packets.md`, `PREPUSH-R09-CRITIC-01.md`, and the linked R09-A, R06 and R08 evidence. No tests, GUI, MCP, model, provider, media, library, or production operations were run.

## Finding

### Medium — R07-B disposition omits the supplied RUL-015 acceptance

**Locations:** package lines 29, 49, and 74.

The R07-B walkthrough and assembled-delivery matrix treat the R07-B execution outcome as wholly `NOT_OBSERVED`, and the closing ambiguity says an accepted runtime result may exist only conditionally. The R09-D lane packet explicitly supplies that Architect RUL-015 accepted R07-B behavioral qualification based on a reported end-to-end stdio sequence and stated six observed cases; it also says the test change still required independent source review before publication. The packet further states RUL-016 now calls for synthetic integration verification. The package should account for those supplied rulings instead of framing RUL-015 as hypothetical or absent.

The repository evidence supports a narrower distinction: `PREPUSH-R09-CRITIC-01.md` describes the lifecycle cases visible in test source (same-session reference retention, fresh-process refusal of old references, reacquisition and detail resolution) and explicitly says that critic did not execute the test. Thus the source review is not an execution receipt. Per the lane packet, the end-to-end execution is Architect-accepted reported evidence; this R09-D review did not rerun it, and the checked-in records do not independently establish the six-case runtime sequence or its exact candidate binding. Preserve that provenance and limitation, while recording RUL-015 acceptance and RUL-016's integration-verification scope. Do not relabel source review as runtime evidence or imply that this package performed the integration verification.

Suggested correction: update the step 9 and F24 assembled-delivery rows to distinguish (a) RUL-015-accepted, controller-reported R07-B sequence, (b) independently reviewed test source, and (c) R09-D/current-candidate execution `NOT_OBSERVED`. Replace the conditional wording at line 74 with the actual supplied ruling provenance. Keep F24 partial and R03-B incomplete unless the required integration and other F24 joins are independently evidenced.

## Other acceptance rows and limits

The package's overall `F24 PARTIALLY_SATISFIED` and `R03-B` incomplete dispositions are consistent with the governing packet and linked receipts. The matrix correctly keeps combined-candidate revalidation, complete D24/E21 parity, positive C24, representative F22 scope, full install/client setup, Owner measured-scope decision, archive delta, CodeScene closure, and production/integration decisions open or separately held. It does not turn inherited R06 native Workspace evidence, R09-A headless tests, fake-embedder output, or test-source review into a single end-to-end current-candidate run.

The assertion-class rules are sound: `NOT_OBSERVED` is an availability status, not a class; `MEASURED`, `MATCHED`, and `VISUALLY_OBSERVED` are used in line with the cited evidence descriptions. The package's explicit limits around Personal Local, real/protected media, semantic utility, playback frame correspondence, scale, and production remain appropriate.

## Evidence limits

This review relied on the RUL-015 and RUL-016 descriptions supplied in the R09-D lane packet; their full ruling text is not present in the reviewed repository snapshot. The review does not independently verify the Architect-reported execution or its six observations. The package base is `973fed094fd4e5bde239e4162d0ec9cb86b90540`; the reviewed document snapshot is candidate `3489772d27efec0f9bbc57624c7ffeca65799476` / tree `7a21203e8b47d7101b21f18428bf07956bfbe63b`. No runtime or hosted evidence was refreshed.
