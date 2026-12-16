# VIP-RUL-159 — F33 Isolation Correction and Synthetic Regression Receipt

**Status:** `F33_ISOLATION_SOURCE_REVIEW_READY`; isolation check `PASS`; synthetic regression `PASS`  
**Branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`  
**Base:** `54f69ad0cc47e67cb5f5db0453877c9722f90e3d`  
**Reviewed source candidate:** `8ef698d2fa6b1be02c989ab7b1c1f4d8c023a3ca`  
**Reviewed tree:** `587648799814f685e9daa09d927d1c1c6c52ceed`

## Scope and limits

This receipt records the prospective RUL-159 test-root isolation fix and its synthetic verification. It does not retrospectively authorize the RUL-155/RUL-156 accesses documented in [the F33 incident record](2026-12-17-rul159-f33-incident-record.md), resolve historical-root integrity, qualify Stage 2, or establish app/helper sandbox behavior. No Stage 2 operation, app/helper, protected runtime, media, model, provider, network probe, or banned RUL-158 system utility was executed.

The source-level independent review returned `READY` for the exact candidate SHA above. The reviewer did not execute binaries or inspect historical roots. The reviewed contract requires the exact authorized RUL-157 root and a `rul159-run-<32 lowercase hex>` identity, checks every root component using descriptor-relative `O_NOFOLLOW` opens, requires a fresh owner-only `0700` child, rejects existing children, and forwards the same contract to fixture children. All test/rehearsal writer roots derive from that admitted child. Historical, Stage 2, external, malformed, and ambiguous roots are rejected before root filesystem traversal.

## Build evidence

The final reviewed source candidate was compiled to a new ignored output path. No prior runner was overwritten.

```sh
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-11
```

Exit status: `0`; compiler output: none. The resulting runner was invoked by its absolute path from the authorized qualification worktree.

## Isolation contract check

Command (binary compiled from candidate `52b711e450d18a7a8e05c5ec4f34dbaede57e842`; the subsequent source change only corrected the RUL-157 fixture dispatch route, which the final full suite exercises):

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-07 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-0db54bd2b32f4fdc8ac4af740e0b37a1 --rul159-isolation-tests-only
```

Exit status: `0`. Output: `RUL159_ISOLATION_CONTRACT_CHECKS_PASSED`. This mode exercised rejected missing/malformed/duplicate and non-authorized roots, the symlink-component check, existing-child rejection, fresh-child identity, and child-process argument propagation. It created only the uniquely named run child under the authorized RUL-157 root; no cleanup was performed.

An earlier isolation invocation against the then-current runner exposed a defect in the test helper: expected root-rejection errors were represented as `TestFailure`, so `expectThrows` treated the expected rejection as an assertion failure. Exact command:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-06 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-7a2c0155e3c548e5ab1070706d6529bb --rul159-isolation-tests-only
```

It exited `133` with:

```text
Swift/ErrorType.swift:254: Fatal error: Error raised at top level: main.(unknown context at $100167d7c).TestFailure.assertion("accepted missing run id")
```

The correction introduced a separate `TestRootContractFailure` error type. The failed run used `rul159-run-7a2c0155e3c548e5ab1070706d6529bb`; the runner was not retried, and its run directory and binaries were preserved.

## Full synthetic regression evidence

### Failed pre-remediation run

Command, run from the authorized qualification worktree against runner output `-08`, compiled before the dispatch correction from source candidate `d43878869fe1bc7b1e365bf2ddf7637df1aa9558`:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-08 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-6823a468f28a4787a3f861d298390409
```

Exit status: `1`. Twenty-five checks printed `PASS`; the next check failed:

```text
FAIL RUL157 output capture is byte bounded and classifies truncation: assertion("synthetic output fixture failed")
```

The runner stopped at that first failure; later checks and the final summary were not observed. No skipped count was reported. Systematic debugging traced the failure to `main` dropping the `--rul157-fixture` selector before dispatch, so `runFixture` received the wrong mode. The bounded correction preserves that selector for the fixture handler. The failed run directory and runner were preserved and not inspected or reused.

### No-start command error

The attempted command was:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-10 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-7c434fe05821474582e64d3be672f3ce
```

It was issued from the primary checkout, where that relative executable path did not exist. The shell returned `127` with `zsh:1: no such file or directory`. The runner did not start, no run child was created, and no test was collected. A new binary and run ID were used for the successful invocation.

### Successful final-candidate run

```sh
/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-20261217-11 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-19ad1c26e5b84b4f8a2b3960d3f1ca21
```

Exit status: `0`; `42` checks passed, `0` failed, `0` skipped. The runner emitted `SYNTHETIC_TESTS_PASSED=42`. The successful run used a new binary output and a distinct private child run directory. It preserved the prior failed run and did not access either historical root.

## Evidence classification and remaining state

- RUL-159 root-contract behavior: source-level review `READY`; focused isolation-mode execution `PASS`.
- RUL-157 synthetic suite on the exact reviewed source: `42/42 PASS`.
- F33 historical RUL-155 write scope: reported by the adjudicated incident; exact changed paths remain `NOT_OBSERVED`.
- F33 historical RUL-156 write scope: `NOT_OBSERVED`.
- Historical root integrity: `UNRESOLVED`; no historical-root inspection was repeated.
- Stage 2 operational execution, protected runtime access, and app/helper sandbox qualification: `NOT_AUTHORIZED` / `NOT_ESTABLISHED` under RUL-159.
- The synthetic suite does not establish OS sandbox enforcement, operational qualification, aggregate write quotas, or Gate acceptance.
