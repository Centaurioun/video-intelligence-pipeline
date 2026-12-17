# VIP-RUL-164 — Exact Source Review Packet

**State:** `AWAITING_ARCHITECT_ADJUDICATION`
**Interruption cause:** `NOT_OBSERVED`
**Authority:** RUL-161, RUL-163, RUL-164 and the latest Principal Architect continuation directive
**Operational execution:** `NOT_AUTHORIZED`

## Frozen source candidate

- Repository: `Centaurioun/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
- Branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`
- Frozen implementation commit: `4897a17fbaa35c93c00fee25e6e9b516d8000d20` / tree `5c240a3f10ed314c080fe4ef8df397a5d6d79dd4`, parent `07f0a6b1b475c764019139230d3b5a183d07f8cb`.
- Current exact regression candidate: `c50f591454ec3317aa26b530921d74549950874c` / tree `90da1c21b0122227bceb0dc73ef409c884b3e882`, parent `4897a17fbaa35c93c00fee25e6e9b516d8000d20`.
- The current candidate changes only the legacy planner test fixture: it asserts that the v1 predecessor cannot build the v2-only app operation and excludes that app operation from the remaining v1 operation loop. The operational implementation is byte-for-byte unchanged from the independently reviewed implementation commit.
- Local `git verify-commit HEAD` succeeded for both signed commits; SSH-format signatures verified with the configured Git identity.
- Local `main` and `origin/main` observed unchanged at `8b726fdb38835b808deddf6a654b22575abb3889`.
- Qualification remote-tracking ref observed at `aea21c80365b2c0576dbe278f8c77058a4d55230`; no fetch, push or remote readback occurred in this continuation.
- Worktree after candidate freeze contains only the pre-existing untracked `docs/agent-runs/2026-12-17-rul157-final-activation-boundary-plan.md`; it was preserved unchanged and excluded from the candidate.

## Exact candidate files

1. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift`
2. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift`
3. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift`
4. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift`
5. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift`
6. `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift`
7. `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift`
8. `docs/agent-runs/2026-12-17-rul161-adapter-progress-checkpoint.md`
9. `docs/agent-runs/2026-12-17-rul161-track-p-reconciliation.md`
10. `docs/agent-runs/2026-12-17-rul164-stage2-activation-record.schema.json`
11. `docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json`

## Review focus and source changes

The candidate contains the successor-manifest and strict activation-record binding, compile-gated typed dispatcher, concrete Darwin effects driver for every action emitted by the closed plan builder, fail-fast/cleanup-only sequence behavior, no-follow identity capture, operation evidence validation and synthetic regressions. The original RUL-156 manifest was not modified.

Concrete effects include fixed utility commands; signature and artifact identity checks; path preflight; attempt evidence-root and APFS fixture setup; volume identity and capacity reads; exact sentinel parent/file creation and identity capture; loopback-control startup, readiness and positive control; one qualification app launch with evidence-bound arguments; bounded direct-child stop/reap; post-attempt evidence indexing; and a distinct activation-gated optional detach path.

The latest source correction makes the app operation fail unless the child exits within budget with status zero, requires that same zero status in stop/reap evidence, reserves timeout termination/reap time inside utility-operation budgets, shares the global cleanup deadline across identified direct children, and opens unexpected leaf files nonblocking to avoid hanging on a FIFO substitution.

## Verification evidence

After the latest source changes, these exact commands exited 0:

```text
xcrun swiftc -typecheck -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift
xcrun swiftc -typecheck -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 -D VIP_STAGE2_OPERATIONAL_BUILD apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ActivationRecord.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SentinelIdentityCapture.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2SystemToolIdentity.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2OperationalDispatcher.swift apps/macos/VIPSandboxQualification/Sources/Harness/Stage2DarwinOperationalEffects.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift
git diff --cached --check
```

The first full synthetic regression on implementation candidate `4897a17fbaa35c93c00fee25e6e9b516d8000d20` failed one legacy v1 planner test (`invalidArtifact`); six other selections passed. The v1 fixture was incorrectly asking the v2-only evidence-bound app operation to build. The corrected test selection passed on `c50f591454ec3317aa26b530921d74549950874c` using fresh binary `Stage2ExecutionHarnessTests-rul164-20261217-14` and run ID `rul159-run-68e2fa4b945f42979d8a50c95b6658d1` (`SYNTHETIC_TESTS_PASSED=1`).

Two independent source reviews returned `READY`: first for exact implementation candidate `4897a17fbaa35c93c00fee25e6e9b516d8000d20`, then for exact regression candidate `c50f591454ec3317aa26b530921d74549950874c`. The follow-up reviewer confirmed the test-only delta and that v2 app-plan coverage remains in the RUL-164 synthetic tests. No full regression has yet run on the current candidate.

## Independent review status

The exact current candidate passed independent static review. This `READY` authorizes the complete synthetic regression only; it does not authorize an operational run.

## Evidence limits and holds

- Typechecking proves compilation only; it does not establish operational handler correctness or runtime behavior.
- No operation method was invoked. No Stage 2 target, app/helper/control, process, fixture, listener, socket, sentinel, image, mount, protected runtime, model, media or provider was accessed or executed.
- No full regression, full workspace verifier, `shasum` invocation, GitHub metadata request, push, remote readback, publication, product acceptance or Gate promotion occurred.
- Python/PyTorch compatibility, sandbox enforcement, process descendants, actual filesystem/network denial, MPS behavior and all operational qualification remain `NOT_OBSERVED`.
- Independent regression reproduction and the consolidated publication-readiness/final Owner authorization packet remain outstanding.


## Exact-candidate regression disposition

- Implementation candidate `4897a17fbaa35c93c00fee25e6e9b516d8000d20`: independent static review `READY`. First complete suite failed one stale v1 planner fixture (exit 1; six passed, one failed). Root cause: v1 fixture requested v2-only app planning.
- Regression correction candidate `c50f591454ec3317aa26b530921d74549950874c` / `90da1c21b0122227bceb0dc73ef409c884b3e882`: signed, one test-file-only delta. Follow-up independent static review returned `READY` for exact HEAD/tree.
- Focused corrected test: `Stage2ExecutionHarnessTests-rul164-20261217-14`, run `rul159-run-68e2fa4b945f42979d8a50c95b6658d1`, exit 0, `SYNTHETIC_TESTS_PASSED=1`.
- Full root regression on exact `c50f591454ec3317aa26b530921d74549950874c`: `Stage2ExecutionHarnessTests-rul164-20261217-15`, run `rul159-run-9148d8d90d164ceca7a21c67f85240ba`, exit 0, 59 passed, 0 failed.
- Independent full reproduction on exact same SHA/tree in `/Users/yusuf/.codex/worktrees/1565/video-intelligence-pipeline`: binary `vip-rul164-rul159-run-797a353c9f84482bba131df5c8662189`, run `rul159-run-8b960a886e2a4c7a875986f63f6f218a`, exit 0, 59 passed, 0 failed. Its runner emits `SYNTHETIC_TESTS_PASSED=59`; no separate collected count is emitted.

The independent reproducer's initial no-`--run-id` invocation exited before tests; the compliant fresh-run invocation above is the reproduced evidence. A separate initial reviewer worktree attempt observed the primary checkout instead of the target; it was stopped before compile/test. The later independent reproduction verified its own worktree HEAD/tree before execution. No code was written by either independent thread.

**Current disposition:** independent exact-source review `READY`; full synthetic regression `PASS`; independent regression reproduction `PASS`. No Stage 2 operation or runtime qualification was performed. Publication, remote readback, final Owner authorization, product acceptance and Gate promotion remain pending/unauthorized. See [publication-readiness and Owner authorization packet](2026-12-17-rul164-publication-readiness-and-owner-authorization-packet.md) for the bounded next decision.
