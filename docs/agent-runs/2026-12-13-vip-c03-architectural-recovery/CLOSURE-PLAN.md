# UNI-C03 Architectural Closure Plan

## Authority and custody

- Task: `UNI-C03-ARCHITECTURAL-CLOSURE-003`, resumed under VIP-EX-062.
- Base: `df0c5ce906b107e3419a2f65b4b8f7f5e6270f84`, tree `f3c87c2bb61c6653399572c7d8f48c0b63b9cce2`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip-c03-architectural-closure-20261214/video-intelligence-pipeline`.
- Branch: `codex/vip-c03-architectural-closure-20261214`; clean at preflight; base is ancestor; branch is registered in this one worktree.
- Owner granted this thread the sole writer lease for the exact path ceiling in VIP-EX-062. Every repository command must set this worktree as `workdir`.
- This is one final closure candidate, not a reset or extension of either prior remediation budget. Historical A08 chronological RED remains `NOT_ESTABLISHED`.
- `SharedRetrievalTests.swift` was present in the prior candidate despite its prior path allowlist discrepancy. It is included only under the prospective permission in VIP-EX-062; this does not retroactively authorize earlier edits.

## Finding map

| Architect finding | AR | Closure target |
| --- | --- | --- |
| A01 stale recovery/reconcile effects | AR-01 | Generation-bound recovery/effect ownership; stale exit or recovery cannot mutate a replacement generation. |
| A02 lifecycle admission and stop/start divergence | AR-01, AR-05 | One lifecycle authority; sticky stop and consistent transition, preflight, and stale dispositions. |
| A03 weak envelope/status and per-operation validation | AR-02, AR-03 | Typed operation contracts; require consistent status and validate success payload for every operation. |
| A04 semantic evidence/timebase/identity gaps and request validation | AR-02, AR-05 | Validate source-native coordinates, intervals, evidence, identities, request variants, and legacy continuity. |
| A05 transport custody, failed launch/close, exit delivery, blocking deinit | AR-03, AR-04 | Generation-owned physical session; observe exit, account for I/O, preserve uncertainty, and close only after custody. |
| A06 buffer grows before cap check | AR-03 | Enforce aggregate LF-framing budget before retaining bytes. |
| A07 stale search failure changes capability after mode change | AR-05 | Match presentation identity on success and failure; quarantine malformed transport only for its generation. |
| A08 historical RED evidence invalid | AR-06 | Preserve `NOT_ESTABLISHED`; establish chronological RED only for new changes. |
| A09 fake normalizes bytes and arbitrary IDs; flaky assertion/fixture gaps | AR-06 | Lossless explicit test seams, deterministic request-ID assertions, shared fixtures and interleavings. |
| A10 stale evidence and historical scope discrepancy | AR-06 | Bind receipts to final candidate; record `SharedRetrievalTests.swift` discrepancy and prospective authority; keep actual-process qualification held. |

## Path ceiling

Only the paths named in VIP-EX-062 may change: four listed VIPDesktop Swift sources; three listed VIPDesktop test files; `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py`; the existing three JSONL files plus `tests/contracts/bridge_wire/closure-cases.jsonl`; and `CLOSURE-PLAN.md`, `CLOSURE-TDD.md`, `CLOSURE-VERIFICATION.md`, `CLOSURE-REVIEW.md` in this directory. No Python production source, package/dependency files, C04 paths, or unrelated files.

## Execution and evidence sequence

1. Add focused synthetic regressions before each behavior change, run the narrow test on the unchanged implementation, and preserve command plus raw output digest. A failing assertion is RED; collection/build/runtime errors are not behavioral RED.
2. Correct shared lifecycle, contract, transport, framing, and presentation causes within the ceiling. Do not claim completion for requirements lacking an executable synthetic oracle; list them as open or unverified.
3. Expand common JSONL fixtures and both Swift/Python fixture consumers; preserve source-native PTS exactly, including negative and values above 2^53 where the contract allows them.
4. Run focused Swift and Python tests, the authorized synthetic Swift suite (skipping any real child-process invocation), build, workspace verifier, and secret audit. No actual child process, GUI, media, model/provider, install, or network qualification activity.
5. Record all receipts with exact HEAD/tree and command/output hashes in `CLOSURE-TDD.md` and `CLOSURE-VERIFICATION.md`. Never rewrite historical receipts or A08 disposition.
6. Commit the single final candidate on this branch. Verify exact changed-path ceiling, signature, verifier/secret audit, and remote parity before a fast-forward-safe push. Submit a separate DRAFT PR targeting accepted B02 `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`; preserve PR #361. Do not mark ready or merge.
7. Request one independent adversarial review bound to the exact final commit/tree; reviewer may write only `CLOSURE-REVIEW.md`. Actual-process qualification remains HELD pending separate Architect release. Return proposed actual-process packet and open risks.

## Explicit limits

No actual process launch or GUI/media/provider operation; no Python production edit, C04 work, dependency change, integration to canonical main, PR merge, or Gate/promotion claim. Passing synthetic checks cannot establish Darwin physical-I/O behavior or production readiness.
