# VIP-RUL-155 — Concrete execution boundary plan

**Frozen base:** `6bf4ad2453954e32de0900d96c434d5535dbe08d`
**Qualification branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`
**RUL-150 attempt:** consumed; retry forbidden
**Synthetic output root:** `apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/`
**Synthetic runner output:** `apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/Stage2ExecutionHarnessTests`
**Fixture:** the same allowlisted test executable in an explicit fixture mode; no shell

## Scope and ownership

One controlled writer owns the existing harness source and test files. Work proceeds in dependency order: Track A pure contract corrections, Track B descriptor-relative evidence and durable consumption against the frozen scope, Track C allowlisted inert subprocess adapter, then Track D additive RUL-154 authority record. The Architect's cross-track task boundaries are retained; no overlapping writer is introduced.

Allowed changes remain limited to `apps/macos/VIPSandboxQualification/Sources/Harness/`, `apps/macos/VIPSandboxQualification/Tests/Harness/`, and sanitized `docs/agent-runs/` records. No Stage 1 source/artifact, operational Stage 2 launcher, engineering branch, or canonical main change.

## Six-cycle refinement

1. Capture F23–F27 as failing regressions against immutable RUL-153 HEAD before each correction; record exact source SHA, command, and result. Existing RUL-153 suite remains included.
2. Correct post-executor deadline classification and validate deadline ordering.
3. Give evidence append a typed completion/failure/partial/deadline result.
4. Implement descriptor-relative exclusive file creation rooted at the frozen synthetic directory, then durable attempt consumption using fresh `rul155-*` identities only.
5. Add a minimal process adapter restricted to the current synthetic test executable, with explicit argv and bounded TERM/KILL/direct-child reap handling; descendants remain `NOT_OBSERVED`.
6. Run the exact synthetic suite, independent review/reproduction where available, verify preserved Stage 1 and RUL-150 state, and publish signed commits by fast-forward only.

## Required RED/GREEN trace

RED must be produced before each behavior correction by executing the focused harness tests against the incomplete candidate at that point. A test merely written but not executed is not RED evidence. Store test process logs only in the frozen ignored output root. Never run an app/helper/control, real Stage 2 utility, shell interpreter, Python runtime, model, network or media operation.

Observed red/green checkpoints so far:

- **F23 RED:** at the RUL-153 pure implementation, final fake-executor success advanced the fake clock past its budget; `ExecutionSequence.run` returned `aborted == false`. Captured at `f23-red.log`. **GREEN:** post-return deadline classification added; final and nonfinal late-success tests now report late and stop dispatch.
- **F24 RED:** before typed sink outcomes, a fake sink returned `false` with a live deadline; capture marked deadline exhaustion. Captured at `f24-red.log`. **GREEN:** typed append outcome distinguishes I/O failure, partial write, deadline exhaustion, on-time completion and completion after deadline.
- **F25 RED:** at the RUL-153 in-process registry, a fresh registry admitted the same ID. Captured at `f25-red.log`. **GREEN:** descriptor-backed exclusive marker rejects reuse after registry construction and a separately launched fixture process.
- **F26 RED:** an isolated probe compiled against source from frozen base `6bf4ad2` validated a destination, moved its parent, inserted a symlink to an alternate directory inside the authorized synthetic root, then performed a normal path-based write. The write followed the replacement symlink and printed `PATH_CHECK_THEN_PATH_WRITE_DIVERTED=true`; exit 1 is preserved in `f26-red.log`. No path outside `.build/rul155-harness-tests/` was written. **GREEN:** controlled replacement test confirms descriptor-relative output remains attached to the opened directory, and root/nested symlinks are rejected.
- **F27:** `NOT_OBSERVED` as a pre-fix behavioral RED. The RUL-153 implementation had only a `CommandExecutor` protocol and a fake executor; it had no concrete launch boundary whose failure could be behaviorally exercised. The pre-fix 16-case run was fake-only. New qualification-local tests now exercise real argv, success/nonzero exit, bounded timeout, TERM/KILL and direct-child reap with the inert allowlisted fixture. This limitation is not represented as pre-fix behavioral RED.
- **Repeatability follow-up:** a second suite run initially collided with a fixed `evidence-000000.record` left by the first run. The failing rerun log is retained as `rul155-verify-tests.log` from before correction. Evidence filenames now carry a per-sink UUID prefix; the collision path is still tested with an explicitly shared prefix. The output root is owner-only mode `0700`; prior outputs are preserved.

Final compile and rerun:

```text
/usr/bin/swiftc -sdk /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk -target arm64-apple-macosx13.0 apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift -o apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/Stage2ExecutionHarnessTests
apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/Stage2ExecutionHarnessTests
```

Observed final result: exit `0`, `SYNTHETIC_TESTS_PASSED=33`; compiler and runner logs remain under the ignored frozen output root. This verifies the synthetic harness only.

## Explicit limitations

This remediation qualifies only an inert synthetic execution boundary. Attempt admission records consumption; it does not grant authorization. The concrete writer may establish descriptor-relative no-follow/exclusive behavior within its test root, but must not claim universal OS confinement. The inert subprocess has no descendants; production descendant containment is outside the evidence. If bounded direct-child termination/reap cannot be reliably provided by the existing toolchain, stop and report the exact gap.

The ignored `.build/rul155-harness-tests/` directory and its test binaries, logs, synthetic marker files and race fixtures are local evidence and are intentionally preserved; they are not Git publication content.

## Skill availability

Superpowers skills remain unavailable in the session skill catalog and inspected local skill paths. Systematic debugging, narrow brainstorming, writing-plans, TDD, independent review and verification are applied manually; invocation is not claimed.
