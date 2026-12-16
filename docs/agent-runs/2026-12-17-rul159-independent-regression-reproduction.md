# VIP-RUL-159 — Independent Synthetic Regression Reproduction

**Status:** `PASS`  
**Executor:** independent test lane  
**Branch / source checkout:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`  
**HEAD:** `0480c1ac0c1ea4604cc08d532e3e587b6e541e98`  
**Tree:** `91946fe738217e0b89df04671bf2937f8aba1bb2`

The independent executor verified the exact branch, HEAD and tree before compilation. It made no source or documentation edits. It used a fresh runner output and an independent fresh run-specific child directory, distinct from the primary successful regression run.

Working directory:

```text
/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline
```

Compile command:

```sh
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-independent-20261217-01
```

Compile exit status: `0`. Compiler output and warnings: none observed.

Full runner invocation:

```sh
apps/macos/VIPSandboxQualification/.build/rul157-activation-tests/Stage2ExecutionHarnessTests-rul159-independent-20261217-01 --test-root /Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul157-activation-tests --run-id rul159-run-5d82a70b13064bd6bf0edfb887dbda13
```

Runner exit status: `0`; `SYNTHETIC_TESTS_PASSED=42`; 42 passed, 0 failed, 0 skipped. No operational Stage 2, app/helper/control, runtime, model, media, provider, network, or restricted system utility was used. The runner and run-specific directory are preserved; no cleanup was performed.

This reproduction establishes repeatability of the synthetic regression result for this exact committed source checkout. It does not establish operational sandbox enforcement, real runtime/model compatibility, product acceptance, or Gate promotion.
