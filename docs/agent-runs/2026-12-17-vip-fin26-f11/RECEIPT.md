# VIP-FIN-26 F11 bounded receipt

## Binding

- Project/worktree: `/Users/yusuf/.codex/worktrees/eb3b/video-intelligence-pipeline`
- Branch: `codex/vipfin26-f11-20261217`
- Frozen source base / HEAD before edits: `b3d5c2cdb3ea210851365660933b4b358dd98bdb`
- Base tree: `d14c9f4d7c634862b942f5efa095fb17bcee3d9c`
- Signed successor commit: `eb107a1c49cd0d72289d71b59c54162d33459704`
- Successor tree: `f7afa34f9745290980cc2face7b26f52d94f0582`
- Parent: `b3d5c2cdb3ea210851365660933b4b358dd98bdb`
- Commit signature status reported by Git: `G` (good signature).
- Changed paths in successor commit: `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift`; `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift`.
- No push or integration made. This receipt remains a separate local worktree artifact and is not included in the signed source commit.
- Relevant reviewed evidence: successor handoff and Route B packet in preserved predecessor worktree; F11 row from plan commit `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`.

## Changes

- `Sources/Harness/Stage2DarwinOperationalEffects.swift`: TERM output drain now receives `termEnd`; reap drain receives `reapEnd`, each still capped by `absoluteDeadline`.
- `Tests/Harness/Stage2ExecutionHarnessTests.swift`: retained-writer expectation requires `deadlineExpired` and independently `channelStillOpen`; test/build root is derived beneath the active checkout at `apps/macos/VIPSandboxQualification/.build/vip-fin26-f11`; accepted run IDs use `vipfin26-f11-<32 hex>`.
- The signed source delta is limited to the two authorized source/test paths above. The source commit is immutable at the recorded SHA.

## Test-root custody and evidence

- Fresh root: `/Users/yusuf/.codex/worktrees/eb3b/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11`, owner UID 501, directory, mode `0700`.
- Binary and Swift module cache were placed inside that root. Both run directories were created beneath it with owner UID 501 and mode `0700`.
- Compile omitted `-D VIP_STAGE2_OPERATIONAL_BUILD`; test startup was constrained to explicit root/run ID and filtered only named synthetic tests. No operational launcher, app/helper, host probe, protected media, provider, or model command was invoked.
- Compile command: `xcrun swiftc -module-cache-path apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/module-cache apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/Stage2ExecutionHarnessTests` — exit 0.
- `VIP_SYNTHETIC_TEST_FILTER=RUL173 .../Stage2ExecutionHarnessTests --test-root <same absolute root> --run-id vipfin26-f11-5fb5bde0118d4eed9f01cc0c7ac8a5d1` — 2 synthetic tests passed (retained writer; no late EOF read).
- `VIP_SYNTHETIC_TEST_FILTER=RUL171 .../Stage2ExecutionHarnessTests --test-root <same absolute root> --run-id vipfin26-f11-a986b2566c9740339b1ba3518bc74a20` — 3 synthetic tests passed (separate channels, overflow attribution, deadline partial evidence).
- One invocation was rejected before admission because its run ID had only 24 hex characters; it created no run directory and ran no tests. Retry with the valid 32-hex ID above passed.
- `git diff --check` passed. No operational typecheck, broader suite, independent reproduction, publish, or integration was performed.
- Authorization basis for the compile and focused synthetic runs: parent F11 delegation explicitly permitted bounded generated/synthetic tests after proving the fresh-root, unique-run-ID and operational-launcher exclusions. The RUL-181 hold arrived after those commands had already run. These checks occurred before hold reconciliation and are not retroactively authorized by the later disposition; no held checks were run after the hold.

## Open findings / limits

- F37-E corrected and covered by the focused retained-writer synthetic test.
- F37-F corrected for the authorized runner: fresh checkout-local root, build/module artifacts inside it, unique F11 IDs, and owner/type/mode/path checks. Test-root isolation is not an independent review or certification.
- F37-A TERM/reap phase deadline correction is source-reviewed only; no behavioral phase-budget test was added or run. No hard real-time guarantee is claimed.
- F37-B and F37-D remain as reviewed in the Route B packet; this task did not reopen them.
- Standalone RUL-175 ruling was not read; its disposition is referenced only as summarized in the authorized successor handoff and Route B packet. Independent review completed under RUL-182 with NEEDS_CHANGES for adjudication evidence only and no code finding; independent reproduction remains outstanding.
- `git diff --check` and two synthetic test groups are verification evidence, not operational qualification, Gate promotion, or production acceptance.

## Remaining bounded work (paused)

- Keep all held synthetic checks paused under RUL-181. Do not run more tests or operational commands until a new explicit release.
- Proposed next reproducer setup after release: an isolated reviewer checkout bound to exact commit `eb107a1c49cd0d72289d71b59c54162d33459704`, a separate reviewer-owned private root beneath that checkout, a new unique run ID, build/module artifacts confined to that root, and the same two focused synthetic filters. Require independent review of the exact source commit before executing. No operational typecheck or Stage 2 operation is part of this proposal.
- First source-review disposition: the two corrections match the F11 packet scope; the subsequent RUL-182 review returned NEEDS_CHANGES for adjudication evidence only and reported no code finding. This is not formal acceptance.

## Independent review supplement (RUL-182)

- Disposition: **NEEDS_CHANGES for Architect adjudication evidence only**; reviewer reported no code finding in the reviewed diff.
- Parent-verified reviewer binding: native thread `01a283fe-e576-78d2-83d4-540bf2d97cb1` on host `local`; branch `codex/vipfin26-f11-review-20261217`; worktree `/Users/yusuf/.codex/worktrees/d1fc/video-intelligence-pipeline`; commit `eb107a1c49cd0d72289d71b59c54162d33459704`; tree `f7afa34f9745290980cc2face7b26f52d94f0582`; parent `b3d5c2cdb3ea210851365660933b4b358dd98bdb`. Parent reports the reviewer worktree was clean at review start and end.
- Reviewed evidence locations: `Stage2DarwinOperationalEffects.swift` near lines 670 and 678; `Stage2ExecutionHarnessTests.swift` near lines 5, 25–26, 336–344, and 1367–1368.
- Reviewer reported no source changes and no tests. This disposition is not code acceptance or qualification.
- The malformed earlier run-ID token is `NOT_OBSERVED` exactly; the recorded outcome remains rejection before admission, no run directory, and no tests.
- The pre-RUL-181 compilation and synthetic results above occurred before hold reconciliation. They are not retroactively authorized; the current hold remains in force. No subsequent builds, tests, or operational commands were run.

### Proposed independent verification commands (not authorized while hold is active)

After explicit release only, use a fresh isolated reviewer checkout at exact commit `eb107a1c49cd0d72289d71b59c54162d33459704`. Set `REVIEW_ROOT` to that checkout's absolute path. Create `apps/macos/VIPSandboxQualification/.build/vip-fin26-f11` inside it as a new owner-only `0700` directory; this exact path matches the candidate's fixed `authorizedOuterRoot`. Keep the executable, module cache, and both run roots there. Compile without `-D VIP_STAGE2_OPERATIONAL_BUILD`:

```sh
xcrun swiftc -module-cache-path "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/module-cache" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift" \
  "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift" \
  -o "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/Stage2ExecutionHarnessTests"
```

If separately released, run the focused filters with distinct fresh 32-hex IDs:

```sh
VIP_SYNTHETIC_TEST_FILTER=RUL173 "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/Stage2ExecutionHarnessTests" --test-root "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11" --run-id vipfin26-f11-7caa19dbb0954a21a6c1f9e4d005cb31
VIP_SYNTHETIC_TEST_FILTER=RUL171 "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11/Stage2ExecutionHarnessTests" --test-root "$REVIEW_ROOT/apps/macos/VIPSandboxQualification/.build/vip-fin26-f11" --run-id vipfin26-f11-41b8e762c0154e00a8e9a572b7a3f16c
```

These are proposals only. The RUL-181 hold prevents their execution until a new explicit release; no operational command is proposed.

## VIP-RUL-220 delegated acceptance

- **Exact accepted source candidate:** `eb107a1c49cd0d72289d71b59c54162d33459704`; tree `f7afa34f9745290980cc2face7b26f52d94f0582`.
- **Independent existing-binary execution:** unfiltered generated suite passed **64 tests**, exit 0. A later authorized, single focused isolation invocation using the existing verified binary and a fresh compliant private root returned exit 0 and `RUL159_ISOLATION_CONTRACT_CHECKS_PASSED`. No rebuild or unfiltered rerun occurred. Earlier filtered RUL173/RUL171 results are supporting evidence, not additional unique tests. The pre-RUL-181 compile-custody deficiency and invalid-ID attempt remain preserved above.
- **Frozen contract reconciliation:** static exact-candidate comparison against the frozen v2 manifest confirms application, helper and control argv plus event contracts. The existing isolation contract checks missing, malformed, duplicate, historical and external roots/run IDs. The 64-test result maps deadline behavior, separate output channels, aggregate limits, retained-writer finalization and durable incomplete evidence (including the RUL173/RUL171 focused assertions).
- **Disposition:** F11 `COMPONENT_VERIFIED`; VF11 `SATISFIED`; F38–F41 acceptance requirements `CLOSED`. This is delegated component acceptance only. Operational Stage 2 remains `HELD`; no host sandbox behavior, real media, model/provider behavior, app/Bridge launch, production operation, or Gate promotion is claimed.
