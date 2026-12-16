# RUL-158 F32 — Synthetic Setup Utility Authority Deviation

**Status:** Confirmed authority-boundary deviation; preserved as an additive record  
**Adjudication:** VIP-RUL-158, Principal Architect  
**Affected worktree:** `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`  
**Branch / HEAD at adjudication:** `codex/vip-rul145-sandbox-qualification-stage1-20261216` / `54f69ad0cc47e67cb5f5db0453877c9722f90e3d`

## Adjudication

- `F32_AUTHORIZATION_BOUNDARY_DEVIATION`: **CONFIRMED**.
- Synthetic setup purpose: authorized.
- Invocation authority for `/bin/mkdir` and `/usr/bin/stat`: insufficient under RUL-157's exact utility restriction.
- Architect directive ambiguity: contributing factor.
- Intentional violation: not established.
- Retrospective authorization: not granted.
- Swift compilation purpose: authorized.
- Real Stage 2 execution: not reported.
- Proposed Stage 2 attempt consumption: not established.
- Incident-associated artifacts must be preserved.

## Preserved command evidence

The recorded compound command was:

```sh
/bin/mkdir -m 700 apps/macos/VIPSandboxQualification/.build/rul157-activation-tests && /usr/bin/stat -f '%Sp %Su %N' apps/macos/VIPSandboxQualification/.build/rul157-activation-tests && /usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests
```

Recorded combined output:

```text
drwx------ yusuf apps/macos/VIPSandboxQualification/.build/rul157-activation-tests
```

Recorded compound-command exit status: `0`. Because the shell used `&&`, the successful final status establishes that each preceding command returned zero. No test runner was invoked by this command. The output is the `stat` line; the mkdir and compiler emitted no recorded text.

## Compilation chronology reconciliation

The execution handoff reports an earlier standalone Swift compilation that failed after the new manifest code was added, due to a missing `try` at `digest(bytes(rootPath: rootPath))`. The source was changed to `digest(try bytes(rootPath: rootPath))`. The later compound command above then completed with exit status zero.

The earlier invocation's exact full command, raw compiler output, and exit status are not present in the durable execution evidence available for this record. Its failure is therefore retained as reported chronology, while those exact details remain **UNRESOLVED / NOT_OBSERVED**. No command was rerun to reconstruct it. The later successful compilation is a distinct invocation and does not erase the earlier failure.

## Preserved state and stop chronology

- The synthetic directory was reported as mode `0700`, owned by user `yusuf`; the recorded `stat` output is preserved above.
- Source changes already present at the time of the stop are preserved in `Stage2ExecutionHarness.swift`; the then-current diff is not rewritten or backdated.
- The existing output path `apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests` is incident-associated and must not be overwritten, executed, or deleted while its exact source/build identity remains unresolved.
- After recognizing that the command invoked two restricted utilities, the Controller disclosed the deviation to the Principal Architect and stopped further work pending adjudication.
- RUL-158 now prospectively authorizes bounded synthetic RUL-157 work in this exact root. That prospective grant does not authorize the past invocations.

## Prospective boundary

Continue RUL-157 using the RUL-158-authorized qualification-local Foundation/Darwin APIs and fresh uniquely named build outputs. Do not execute any of the eight restricted system utilities, directly or indirectly. Preserve this incident record and the incident-associated binary. No real Stage 2 marker, fixture, app/helper/control launch, image, listener, network probe, sentinel, MPS operation, or detach is authorized by RUL-158.
