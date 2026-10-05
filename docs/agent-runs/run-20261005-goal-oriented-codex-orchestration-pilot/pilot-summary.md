# Goal-Oriented Codex Orchestration Pilot

- **Status:** PARTIAL
- **Planning base:** `47176e1305719a235e62691ce0d21f30cf179cd6` (tree `deac2b7648120c949ff0fe4944048588ba7854e4`)
- **Evidence branch:** `experiment/goal-oriented-codex-orchestration-pilot-20261005`
- **Worker mode:** peer/top-level Codex threads, requested `gpt-6-luna` + Medium
- **Model routing:** NOT_OBSERVED (effective model/reasoning were not exposed)
- **User intervention count:** 0

## Result

The controller successfully submitted all three independent read-only probes as peer-thread creation requests in one batch. A and C completed; B produced a file-backed `NEEDS_CONTEXT` report for the planned harmless missing-token condition. Reports were written to separate temporary paths, and the controller reconciled their structured contents against the planning baseline without modifying VIP state. Each original report is bound by SHA-256, size, and UTC modification time in the durable evidence. Compact conversational worker returns were **NOT_OBSERVED**; the controller did not infer or claim them.

The pilot is PARTIAL because the asynchronous create calls returned only `clientThreadId` values. `list_threads` did not expose matching pilot thread records or real thread IDs, while `send_message_to_thread` requires `threadId`. The controller therefore could not safely send the recovery context to the same Worker B. It did not substitute a replacement worker or edit the worker report. The app also did not expose actual thread status or close/archive handles, so terminal lifecycle state is `NOT_OBSERVED`.

## Reconciliation

Worker A and C both found Atlas/progress E02=READY, while current run-level E02 evidence records a blocked preflight and an open bootstrap Problem. The pilot preserves the explicitly directed current disposition as READY and records this internal evidence mismatch without trying to resolve it. Worker C also distinguished the ordinary E-chain from the separately governed B-Minimal+ E02-vNext authority sequence; the controller kept them separate.

## Next architecture step

Make async peer-thread creation return or resolve a durable thread ID usable by status and follow-up APIs. Add observable effective model/reasoning metadata so Luna Medium routing can be verified. Rerun only the narrow recovery and model-observability probes after that bridge is available.

Detailed machine-readable evidence: `capability-census.json`, `worker-outcomes.json`, and `pilot-receipt.json`. The six-cycle refinement application is recorded in the receipt.

## Verification and review

- Durable JSON parsing and `git diff --check`: PASS.
- `bash scripts/verify-workspace.sh`: exit 1 for two repository/environment conditions: this evidence branch is not `main`, and reference-pack source/map integrity is `INPUT_NOT_AVAILABLE`. The high-confidence tracked-file secret scan passed with no matches. These unrelated verifier findings were preserved.
- First fresh review: REQUEST CHANGES for the compact-return/report-identity evidence gap. The correction explicitly downgrades compact returns to `NOT_OBSERVED` and binds each imported report to a digest, size, and timestamp. The final fresh review approved the evidence and PARTIAL classification. The reviewer requested that the receipt label the first REQUEST_CHANGES review as history; the receipt now records it under `review_history` and marks `final_review` as APPROVE.
