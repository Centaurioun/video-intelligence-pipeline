# RUL-159 F33 — Historical Synthetic Test-Root Isolation Failure

**Status:** Confirmed authority-boundary deviation; local integrity remains unresolved  
**Adjudication:** VIP-RUL-159, Principal Architect  
**Qualification branch / pre-remediation HEAD:** `codex/vip-rul145-sandbox-qualification-stage1-20261216` / `54f69ad0cc47e67cb5f5db0453877c9722f90e3d`

## Adjudication

- `F33_AUTHORIZATION_BOUNDARY_DEVIATION`: confirmed.
- Runner compilation: authorized.
- Runner execution purpose: authorized.
- Historical RUL-155-root writes: reported.
- Historical RUL-156-root writes: `NOT_OBSERVED`.
- Historical runner read: outside authorized scope.
- Historical runner execution: not reported.
- Test exit status: `1`.
- Exact terminal failure: `NOT_OBSERVED`.
- Historical evidence integrity: unresolved.
- Intentional violation: not established.
- Retrospective authorization: not granted.
- Real Stage 2 execution: not reported.

Do not infer that historical evidence was overwritten, corrupted, destroyed, or entirely unchanged.

## Exact execution record available

The fresh runner was compiled with:

```sh
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul158-1
```

Compile exit status: `0`; no compiler output.

The exact runner command was:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul158-1
```

Runner exit status: `1`. The tool output was truncated at 19,691 tokens. It contained the test's synthetic-root inspection output, numerous historical root entry names, and passing checks through `concrete inert process preserves actual argv and exits successfully`. The terminal failure text and any later test output are `NOT_OBSERVED`; no failure category is asserted. The runner is preserved at the exact path above, was newly built from the then-current modified source/test files, and must not be executed again.

## Root references and observed access

The then-current test source still defined:

- `testRootPath` as `<checkout>/apps/macos/VIPSandboxQualification/.build/rul155-harness-tests`.
- `rehearsalRootPath` as `<checkout>/apps/macos/VIPSandboxQualification/.build/rul156-harness-rehearsal`.

Several test cases and `runFixture` passed those globals to `DescriptorRelativeWriter`, `AttemptRegistry`, or fixture operations. The test runner therefore wrote fresh synthetic files/markers under the historical RUL-155 root before exit `1`. It also performed a directory listing of that RUL-155 root and read the specific historical runner at:

`apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/Stage2ExecutionHarnessTests`

Reported size: `426968` bytes. Reported SHA-256: `5409e4eed013dd90aaf1f0c40500f5487608779f0189256a0b328d441256d2b3`. The test read and hashed this binary but did not execute it. The listing was excessively broad; it will not be repeated. No RUL-156 write was observed in the captured output, consistent with the runner stopping before the later manifest rehearsal test; RUL-156 integrity remains `NOT_OBSERVED`, not verified.

The captured output does not identify every RUL-155 file changed by the runner. No later historical-root inspection, mutation, restoration, deletion, rename, move, or cleanup has been performed. Exact historical integrity remains `UNRESOLVED` pending any future Architect-approved narrow inspection.

## Stop chronology and prospective boundary

The Controller identified that the current test-root defaults referenced historical RUL-155/RUL-156 paths, stopped execution, disclosed the observed test invocation and side effects in the designated Architect conversation, and preserved all artifacts. RUL-159 prospectively authorizes a narrowly scoped F33 incident record and test isolation correction under the exact RUL-157 synthetic root. It does not retrospectively authorize the historical-root writes or binary read.

No historical-root inspection is authorized by this record. Reconciliation must first use the captured command/output, this test source, immutable repository versions, and prior inventories. If an exact affected historical path cannot be established without inspecting the roots, retain integrity as `UNRESOLVED` and submit a path-specific inspection request before access.
