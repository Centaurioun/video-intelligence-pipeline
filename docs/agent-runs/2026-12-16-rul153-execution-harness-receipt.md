# VIP-RUL-153 — Execution harness remediation receipt

**Status:** BOUNDED REMEDIATION COMPLETE; STAGE 2 RETRY NOT AUTHORIZED
**Branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`
**Base:** `5d0ef8f1ec7e4db8634dc3b4219f7a932c39b528`
**Attempt:** `rul147-20261216-a` — consumed; no retry

## Root cause and incident reconciliation

- **F19 — wrapper argument failure:** the RUL-150 inline JavaScript `String.raw` wrapper escaped `${cap}` for JavaScript, preserving the backslash until zsh interpreted the quoted text and sent literal `${cap}s` to GNU `timeout`. It exited 125 before `hdiutil` launch. The wrapper was not a checked-in artifact. The new pure duration parser and invocation builder reject malformed values and construct argv without shell interpolation.
- **F20 — late evidence capture:** read-only post-abort inspection began after intervening investigation/reporting, outside the intended bounded capture interval. The new pure capture sequence has a monotonic deadline, stops at expiry, and reports successfully appended partial records, including an append that crosses the deadline. It does not enforce any particular filesystem writer's duration.
- **F21 — unauthorized marker path:** the inline wrapper wrote `/tmp/rul150-start-record` outside the attempt root. The path-scope validator now rejects absolute paths, traversal, symlink components, and existing targets. The existing marker and raw log remain preserved. No subsequent access to the marker was performed solely to duplicate evidence.
- **F22 — external Python inspection chronology:** the resolved CPython 3.13.18 executable was statically inspected following RUL-151's nonspecific continuation wording, although no prior grant naming that resolved target was evidenced. Architect RUL-152 classified this as an authorization-boundary deviation. This receipt records it; it does not retrospectively authorize or repeat the inspection.

F19-F22 history is additive. The RUL-150 receipt and all prior evidence remain unchanged.

## Implemented qualification-local harness slice

Files:

- `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift`
- `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift`
- `docs/agent-runs/2026-12-16-rul153-execution-harness-plan.md`

The code provides typed duration and explicit argv construction, absolute deadline budgeting with a stop/reap reserve, abort-on-first-failure sequencing, a process-lifecycle observation model, in-process attempt-ID nonreuse, path validation, and bounded partial evidence-capture semantics. Tests use only in-memory fake clock, executor, path inspector, and evidence sink.

This is a qualification-local pure harness layer, not a complete production executor. It does **not** include a concrete process executor or filesystem writer. Path inspection does not prevent a filesystem TOCTOU race between validation and a later open. Attempt-ID uniqueness is limited to the lifetime of one registry process; cross-process persistence is not claimed. It does not establish actual sandbox enforcement or operational qualification.

## Verification

Toolchain observed: Swift 6.4.4, target `arm64-apple-macosx13.0`, SDK `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk`.

Build command:

```sh
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 \
  apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift \
  apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift \
  -o apps/macos/VIPSandboxQualification/.build/rul153-harness-tests/Stage2ExecutionHarnessTests
```

Exit: `0`. The only output was a qualification-local test executable under ignored `.build/`.

Synthetic execution:

```sh
apps/macos/VIPSandboxQualification/.build/rul153-harness-tests/Stage2ExecutionHarnessTests
```

Exit: `0`; 16/16 checks passed. Coverage includes malformed/valid duration inputs, exact argv, invalid commands, deadline/reserve limits, exhausted-budget non-dispatch, abort-after-first-failure, budget recomputation, attempt-ID nonreuse, path traversal/symlink/existing-target rejection, bounded partial capture including a deadline-crossing append, descendant status remaining `NOT_OBSERVED`, and use of a fake executor only.

`git diff --check`: exit `0`.

Pre-publication workspace verifier: `scripts/verify-workspace.sh` exited `1` with two existing scope failures: `local branch is not main` (this qualification branch is intentionally isolated) and `reference-pack source/map integrity check failed` (referenced external sources are absent in canonical main). All other emitted checks passed, including high-confidence secret scan and the owner-disabled development source-auth control. No attempt was made to bypass or alter these checks.

Secret scan: Gitleaks 8.30.1 `detect --no-git --source` over both new Swift directories and both new documentation records found no leaks.

An initial compile without explicit SDK/target failed because Swift could not load the standard library for the host's default `macosx27.0.0` target. Re-running with the existing Xcode SDK and explicit deployment target succeeded. This was a toolchain invocation issue, not a behavioral test result.

Independent read-only review confirmed that the tests have no route to app/helper/control, `hdiutil`, `diskutil`, networking, external Python, protected runtime, model, or media execution. Review also identified the path TOCTOU and missing concrete writer/executor boundaries; those limits are recorded above and in the plan. The review did not run the tests; the primary controller ran them as recorded.

The actual RUL-150 failure is pre-existing behavioral failure evidence for the affected boundary. The synthetic tests were not run against a preserved pre-fix implementation; chronological pre-fix test results are therefore `NOT_OBSERVED`.

## Preservation and scope

- Accepted Stage 1 source and signed artifacts: unchanged.
- RUL-150 consumed-attempt log and prior receipts: unchanged.
- `/tmp/rul150-start-record`: preserved; no deletion or overwrite.
- No Stage 2 retry, app/helper/control launch, fixture recreation, image/mount, listener, sentinel, MPS operation, external Python inspection, protected runtime access, model/media/provider activity, engineering-branch change, or canonical-main change occurred in this remediation.
- Stage 2 sandbox outcomes remain `NOT_OBSERVED`; no containment claim follows from this synthetic suite.

## Methodology note

The required Superpowers workflows were unavailable in the session skill catalog and local skill paths. The sequence was applied manually as documented in the plan; no claim is made that those skills were invoked.

## Publication fields

Candidate source commit: `7a3b43e3f840ffea8c76f7a21bb160ce804945cc`
Candidate source tree: `c90e129b53bb39bb518fc675f851104680cc4d8b`
Independent review: complete; no material defect found.
Signed receipt publication commit: `3c45fec20b83e5f3e0041cef9696ffc9f5c4f023`
Qualification branch remote readback: verified at `3c45fec20b83e5f3e0041cef9696ffc9f5c4f023` after push.
Canonical main observation: local and remote `main` both `8b726fdb38835b808deddf6a654b22575abb3889`; unchanged.
