# GATE3_FUNCTIONAL_COMPLETION_RECONCILIATION_PROPOSAL

**Status: PROPOSAL ONLY.** No writes, commits, pushes, promotions, or repairs are authorized or performed by this document. It is produced by the fresh independent Gate-3 functional acceptance reconciler and requires a separate owner/reconciliation ruling before any action.

## Accepted functional state

| Field | Value |
| --- | --- |
| Exact code candidate SHA | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| Exact evidence head SHA | `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only over the code candidate) |
| Base / frozen candidate | `d36765212ecb34e0aa7565998b47969a2253d67e` |
| Branch | `experiment/gate3-functional-prototype-v1` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` |
| Accepted functional status | `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED` |
| Historical static-security status | `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` (unchanged) |
| Deferred-hardening marker | `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` (unchanged) |
| Maturity | remains `M1_CONTRACTED`; `M3_SYNTHETIC_READY` is the authorized ceiling |

## Non-claims

No production readiness. No protected/archive or real-media validation. No hostile-input authority/provenance security. No trust-root or real-principal authentication. No provider/cloud/model readiness. No M4 readiness. No Gate promotion. No maturity promotion. No rewrite or reinterpretation of any Gen-1/Gen-2/Gen-3 static freeze or certification artifact.

## `M3_SYNTHETIC_READY`

Supported by the evidence but **NOT** self-promoted: the authoritative receipt records `maturity_claimed = M1_CONTRACTED` and `promotion_requires = "explicit owner promotion record referencing this run"`. `M3_SYNTHETIC_READY` therefore requires a separate owner/reconciliation ruling referencing the candidate SHA above, and is outside this proposal's authority.

## Exact local commits/branches needing durable remote preservation BEFORE global reconciliation

All of the following are **LOCAL-ONLY** (not contained in any `origin/*` ref):

1. The functional branch `experiment/gate3-functional-prototype-v1` at `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (carrying `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`).
2. The frozen candidate `d36765212ecb34e0aa7565998b47969a2253d67e` — plus its whole un-pushed lineage back to the branch point — which is **not** an ancestor of `origin/main`; the pre-existing Gate-3 candidate history itself is not remotely durable.
3. The authority branch tip `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` (`experiment/gate3-authority-protocol-v1`), which carries `ROOT_ADJUDICATION.md` and the historical `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` record.
4. The planning chain `planning/gate3-authority-protocol-v1` at `c926195b19edea00171f1824299dbb9d4cbdde02`.
5. This reconciliation run's lane memos + ledger under `docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/` (currently untracked in the `-gate3` controller worktree).

Also note: local canonical `main` (`d7ad5a66dec14524de330384fba981b90d62e069`) is **behind-only** relative to `origin/main` (`bcdffb5cdd70abe65b4e53034b0fed623e98d6b1`); no canonical-main mutation occurred.

**Recommendation:** preserve the functional candidate + frozen candidate + authority tip + planning chain remotely (ordinary branch preservation, never force-push) before any global handoff reconciliation, so the accepted functional SHA and the historical blocked certification are both durable. No push is authorized by this proposal.

## Global handoff files that would need updating (by an authorized reconciliation owner)

1. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — add the Gate-3 functional epoch (candidate/evidence SHAs, accepted functional status, unchanged historical static status, deferred marker, non-claims). This is the canonical mutable handoff.
2. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` — only if the Gate-3 next-step plan materially changes (e.g. recording that the functional prototype finish line is reached and that any continuation is a separately authorized epoch).
3. `docs/gates/gate3/COORDINATOR_STATE.md` — Gate-3-local state index.
4. `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` — correct the §6 handoff provenance defects recorded by this reconciliation (see below) if the file is to remain the durable evidence pointer.
5. `docs/INDEX.md` — only if a new top-level Gate-3 evidence pointer is added.
6. `00_PROJECT_CHARTER.md` — **no change** (durable mission/invariants unaffected).

## Corrections the reconciliation owner should make when updating the handoff

1. `§6` should state that the eight recorded digests are the handoff-run (`1eddef9`) **snapshot**
   `sha256` values of untracked `docs/gate3/**` files that are overwritten in place, and that only
   `container-measurement.json` `86dd06c5…` is deterministic/reproduced. `verification-report.json`
   `3716a3e3…` is a genuine, correct handoff-run value (`verifier_report_digest` in the handoff-run
   receipt `14331157…`), distinct from `container-measurement.json` `86dd06c5…`. (An earlier
   first-pass reconciliation note wrongly called `3716a3e3…` a missing/duplicated value; that note is
   withdrawn — see lane P2 and the corrected ledger item 7.) **DONE in `d021866`.**
2. `§6` should state that the step-5 receipt command is valid only when worktree HEAD == `1eddef9…`;
   `run-gate3-suite.sh` records `candidate_revision = git rev-parse HEAD`, so at the docs-only
   evidence head `dadbcfc` the same CLI fails closed with `CANDIDATE_IDENTITY_UNBOUND`. The builder's
   pre-existing `docs/gate3` snapshot (manifest bound to `1eddef9`) was consistent; this
   reconciliation re-confirmed the claimable result in a fresh detached `1eddef9` worktree.
   **DONE in `d021866`.**
3. `§3` R1 cited the authorized-plan range `:6484-6486`; the predicate is line `:6487`, so the correct
   range is `:6484-6487`. **DONE in `d021866`.**
4. `§6`/§9 should disclose the executable-path gate weakness: `functional_prototype.py:577-578` does
   not consume `verification_verdict`, so a non-repo-root invocation can exit 0 with
   `all_checks_passed: true` while its own verifier report says `FAIL`. **NOT corrected (residual
   F-1, not repaired).**
5. `§9` should broaden the declined-`piecewise` note: the contradiction precheck at
   `render_adapter.py:328-337` is inclusive *and* iterates a per-segment cross-product. **NOT
   corrected (residual F-5, not repaired).**

## Residual functional findings (non-blocking; require a SEPARATELY AUTHORIZED repair epoch — not repaired here)

* `F-1` Harness exit gate ignores the verifier verdict (`functional_prototype.py:577-578`).
* `F-2` The decodable output media is produced and digest-staged but not semantically bound to the mapping/QC chain (envelope-bound mapping).
* `F-3` Self-declared QC check labels (`functional_prototype.py:423,425`).
* `F-4` Chain lease `observed_wall_clock_seconds` is implausible (~6e-05 s).
* `F-5` `render_adapter.py:328-337` inclusive + cross-product contradiction precheck (fail-closed, unreachable on the honest path).
* `F-6` Handoff §6 digest provenance error; commit `dde6045` says "6 controls" vs 7 at the final SHA.
* `F-7` No local owner "functional-prototype completion brief" exists; the finish line used is the execution contract + handoff.

None of `F-1`–`F-7` is a deferred security/authority finding, and none prevents the supported local synthetic Gate-3 functional prototype from operating end-to-end at `1eddef9…` from the repository root.

## Next administrative step (proposal)

1. Owner/reconciliation ruling on this proposal.
2. Authorized remote preservation of the local-only SHAs listed above (no force-push).
3. Authorized update of `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (+ the Gate-3-local state files) to record the functional epoch.
4. Keep `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` and `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` unchanged.

**STOP.** This proposal authorizes no writes, no pushes, no repairs, no promotion, and no new audit.
