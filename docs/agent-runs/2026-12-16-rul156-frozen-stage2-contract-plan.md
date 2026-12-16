# VIP-RUL-156 — Frozen Stage 2 contract and inert rehearsal plan

**Authority:** RUL-156 bounded experiment preparation
**Qualification baseline:** `02d8a0b061da26acec0ae6ad980a9407dcef6c6d` / `e58814ff73ebec3a285727622d7c2ada41917807`
**Branch/worktree:** `codex/vip-rul145-sandbox-qualification-stage1-20261216` / `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
**Proposed operational identity:** `rul156-20261216-b` (`PROPOSED_ONLY`, no activation authority)
**Consumed identity:** `rul147-20261216-a` (`CONSUMED`, never reuse or touch)
**New ignored rehearsal root:** `apps/macos/VIPSandboxQualification/.build/rul156-harness-rehearsal/`

## Mission boundary

Prepare a frozen, reviewable command contract and run a full inert rehearsal. Operational command descriptors are immutable data only. The execution path accepts only the current test runner itself as its executable, prepends the explicit inert fixture mode, passes the descriptor argv as inert fixture data, and never dispatches the descriptor's executable. There is no operational activation mode in this implementation. Rehearsal, a synthetic attempt ID, an Architect decision, or a prior grant cannot authorize Stage 2 operations.

No real Stage 2 command, app/helper/control binary, shell, `hdiutil`, `diskutil`, listener, sentinel, MPS operation, protected runtime, model, media, provider or external network action may run. The proposed attempt's operational paths are recorded but never created. RUL-150 remains consumed and preserved. Accepted Stage 1 artifact files remain unchanged.

## Six-cycle refinement and ownership

1. **Define:** convert RUL-147/RUL-148 into a typed ordered manifest. Each descriptor names operation ID, prerequisites, exact absolute executable path, exact argv array, inputs/outputs, local cap, monotonic deadline offset, pass/fail/abort rules, evidence and mutation class. Unknown operations, shell dispatch, placeholders, duplicate IDs, inconsistent deadlines, the RUL-147 attempt ID and operational dispatch are rejected.
2. **Freeze interface:** add Codable manifest, explicit inert-only authorization, proposed-vs-synthetic attempt identity handling, and rehearsal result types in `Sources/Harness/Stage2ExecutionHarness.swift`. Track A owns this shared interface and manifest identity.
3. **Build the adapter:** add one inert rehearsal entrypoint that consumes only validated descriptors and uses an `InertProcessExecutor` allowlisting exactly the current test runner. It passes original operation argv as fixture data, never as an executable selection. Persistent listener, evidence, positive-control, lifecycle and detach states are represented separately; no socket or detach is performed.
4. **Exercise:** extend the existing harness runner tests. Run all 33 RUL-155 checks plus the RUL-156 manifest and failure-matrix tests. Use fake clocks for the 180-second/global-reserve contract and real bounded subprocesses only for the inert fixture boundary. Use fresh `rul156-test-<uuid>` identities and write only below the frozen RUL-156 root.
5. **Adversarial review:** require independent read-only review and independent suite reproduction of the immutable source candidate. Material defects trigger bounded correction and new candidate identity. No reviewers may run operational entries.
6. **Publish and adjudicate:** add the exact manifest digest, adapter source SHA/tree, rehearsal evidence summary and proposed Owner authorization packet to a sanitized receipt. Run secret checks, workspace verifier, signature verification and remote readback; sign and fast-forward publish only on the qualification branch.

Track A (manifest/interface), Track B (inert-only adapter), Track C (full inert rehearsal), and Track D (Owner packet) are dependency ordered as above. Source and tests are exclusive to the controller because they share one contract and test runner. Track D may be drafted as a separate documentation path after manifest freeze, then reconciled against final candidate IDs. Independent review is an immutable-candidate gate before publication. No other workers are dispatched until a compliant isolated native-root binding is positively available; current native `create_thread` API says it is only callable on explicit user request and no separate lane binding is presently established. This is not an execution blocker for the single-writer contract path.

## Frozen operational invariants

- Original `rul147-20261216-a` remains consumed; new proposal `rul156-20261216-b` is not authorized or consumed.
- One proposed future attempt only; 180 seconds monotonic globally; last 30 seconds reserved for TERM (at most 5 seconds), KILL of identified direct children if needed, and direct-child reap (at most 10 seconds); up to 30 additional seconds read-only evidence capture.
- Optional exact non-force detach: `/usr/bin/hdiutil detach /Volumes/VIPRUL142-rul156-20261216-b`, maximum 10 seconds, only if separately granted. Never scheduled or run here.
- Scratch image: nominal 256 MiB; requested logical write ceiling 257 MiB. Aggregate writable-state limit remains `NOT_ESTABLISHED`.
- Loopback endpoints remain `127.0.0.1:49152/TCP`, `[::1]:49153/TCP`, `127.0.0.1:49154/UDP` only.
- Exact accepted app/helper/control hashes, bundle manifest digest, entitlement digests and source commit/tree are carried forward verbatim; no rebuild, re-sign, or artifact read/launch is performed as part of RUL-156.
- Previous RUL-150/RUL-151/RUL-145 grants do not transfer to the proposed attempt. The final packet requests a new explicit Owner grant for exact identity, paths, executables, mutations, endpoints, limits, aborts, preservation and optional detach.

## Verification and reporting

Preserve test-runner binaries and logs beneath a unique run subdirectory in the new frozen output root. Never overwrite or clean them. Required rehearsal cases include: complete inert order; malformed duration; unknown operation; consumed and duplicate IDs; first and intermediate failure; late zero exit; global reserve; partial/late evidence; I/O failure; external marker and existing target refusal; operational executable refusal; positive-control evidence required before a denial claim; missing lifecycle as `NOT_OBSERVED`; detach omission without volume; and authorization state unchanged after rehearsal success.

Report `READY_FOR_ARCHITECT_AND_OWNER_AUTHORIZATION_REVIEW` only if the final manifest, inert adapter, full matrix, independent reproduction/review, signatures, scope and remote readback all pass. Otherwise report `BLOCKED_WITH_EXACT_MATERIAL_REASON`. Neither result authorizes an operational attempt.
