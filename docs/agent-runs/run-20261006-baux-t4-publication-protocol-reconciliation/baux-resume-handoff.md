# B-AUX Resume Handoff — Manifest-v2 T4R

## Purpose

Resume the already claimed `B-AUX MAIN` controller after approval/finalization of the Manifest-v2 T4 publication protocol reconciliation.

Do not restart the controller and do not relinquish `controller/area/B-AUX`.

## Reconciliation authority

Fresh-fetch:

`planning/baux-manifest-v2-t4-publication-protocol-reconciliation-20261006`

Read:

- `docs/superpowers/specs/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-design.md`
- `docs/superpowers/plans/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-plan.md`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/authority-map.json`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/historical-candidate-disposition.json`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/publication-state-machine.md`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/test-matrix-amendment.json`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/task-dag-amendment.json`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/t4-execution-packet.json`
- `docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/reconciliation-receipt.json`

Also fresh-fetch the Area Controller runtime policy package:

`implementation/area-controller-v1-rollout-20261005@1c0070525142fb18cb14c95e10a0823e3c95a4af`

and obey from that exact runtime package:

- `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`
- `docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`

This runtime package is operational policy only; it is not project/Atlas authority.

## State transition

The existing B-AUX terminal state `AREA_BLOCKED_INTERNAL` was correct under the old T4 publication contract.

After the reconciliation package is final and reviewed:

1. record the reconciliation package as the newly approved T4R task authority on B-AUX's own non-authoritative coordination ref;
2. preserve all prior B-AUX receipts/history;
3. move the operational area state back to `RUNNING` only for the newly authorized T4R execution;
4. do not claim old T4 completion.

No canonical Atlas/controller state changes are authorized by this handoff.

## Exact T4R dispatch

Dispatch exactly one substantial writer for:

`B-AUX-MANIFEST-V2-T4R`

Execution mode:

- peer/top-level worker thread;
- model family: Luna;
- reasoning: Medium;
- Peer Worker Lifecycle v2;
- no native-subagent writer fallback.

Exact base:

- SHA: `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- tree: `c57351ad26ecf23f111ac0924f28b3ea27e75b29`

Exact write domain:

- `experiments/persistent_local_index/protected_model_release.py`
- `scripts/verify-protected-model-release.py`
- `experiments/persistent_local_index/tests/test_protected_model_release.py`
- `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`

Use the exact task packet in:

`docs/agent-runs/run-20261006-baux-t4-publication-protocol-reconciliation/t4-execution-packet.json`

## Failed candidate prohibition

Do not use as implementation base:

- `44133305a852ddb4be4896f5d209409347feb37a`
- `5e39e91baf3fa07073b74f9fcab21c32ba929e68`
- `11d392b7e152c792670abf1fcac4d0258bf70108`
- `c3c35bdf197524032963f12d18f13e58b5b92173`

They are read-only diagnostic evidence.

The new implementer may inspect their diffs/tests, but may not cherry-pick them wholesale or treat them as accepted lineage.

## Required implementation discipline

The T4R peer must:

1. use TDD from exact F3;
2. implement the reconciled publication state machine;
3. complete all fallible staged content verification before visibility;
4. use atomic no-replace rename as the final publication commit point;
5. perform no content writes after commit;
6. never attempt automatic post-commit withdrawal;
7. emit `PUBLISHED_DIAGNOSTIC_FAILURE` if a post-commit diagnostic fails;
8. keep final-path existence separate from downstream admission;
9. include required machine-readable digest outputs;
10. commit and non-force push the candidate and unique terminal receipt.

## Gating

If the T4R writer returns `DONE`:

1. freeze the exact candidate SHA/tree as the proposed `F4R`;
2. dispatch an independent peer Luna Medium reviewer against that exact candidate;
3. dispatch an independent peer Luna Medium exact verifier against that exact candidate;
4. require both:
   - review = `APPROVE`;
   - verification = `VERIFIED_PASS`.

Only then may B-AUX record `F4R` as locally verified and prepare any separately authorized adoption proposal.

T5 remains locked until those gates pass.

## Stop conditions

Stop T4R and return to reconciliation rather than widening authority if:

- the four-path write domain proves insufficient;
- the supported atomic primitive/filesystem guarantee cannot be established pre-commit;
- a new contract contradiction appears;
- implementation requires schema/runtime-reader/Atlas/controller/protected/provider/Gate authority not granted here.

Do not perform a fourth repair of the superseded old T4 transaction contract.

## Other B-AUX substreams

This handoff changes only Manifest-v2 T4 publication semantics.

It does not settle or widen:

- B-Minimal+ P0a;
- processor-binding;
- candidate identity;
- trust/license;
- model acquisition;
- admission authority.

Continue those substreams only when independently dependency-safe and authorized.