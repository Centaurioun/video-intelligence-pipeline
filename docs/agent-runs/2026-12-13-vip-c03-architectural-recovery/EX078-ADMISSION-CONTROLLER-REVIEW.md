# EX-078 Admission Controller Static Review

- Review lane: `codex/vip-c03-ex078-admission-review-20261214`
- Candidate: `4d2b2be2193308f137b983cfb8fbb17572f81c5d`
- Tree: `60cd9a67d3f7fcd0d8cf05c71d5f06497949bef0`
- Parent/base: `2ba8454acb433821e5f4c6feb8038aab9631024f`
- Identity preflight: matched after parent-admin branch binding; clean worktree; two-file delta only.
- Disposition: **NEEDS_WORK**
- Scope: static review of the admission controller and its tests. No test/build or fixture/process activity was performed.

## Findings

### Blocking

1. **Timeout can leave an active runner/child, with no operationally safe retirement path.** `scripts/vip_c03_physical_read_admission.py:154-165` loops with bounded `wait()` calls, but when the diagnostic-body deadline expires it raises while leaving the child and descendants running. The comment explicitly declines to signal any process. `cleanup_is_safe()` at lines 121-124 only compares caller-supplied strings and a boolean; it does not discover a process, prove generation ownership, or retire anything. A parent could implement exact-generation handling, but no such handoff protocol or receipt field here supplies a generation/process identity. Consequently timeout does not guarantee the fixture/runner is stopped before later work or a second launch. This violates safe timeout and exact-generation cleanup requirements.

2. **The advertised generation and fixture deadlines are receipt metadata, not enforced execution limits.** Lines 21-25 define the 18s fixture lifetime and 30s generation deadline, but `run_admitted()` only computes and checks the 60s body and 90s invocation deadlines (lines 146-165). A command/child can exceed both the fixture and generation budgets while the controller continues waiting, and the timeout path above leaves it alive. The inert deadline test checks constants, not enforcement.

### Limitations / nonblocking observations

1. **Identity binds the source tree and a lock-file digest, not the effective runtime/toolchain.** `validate_identity()` checks HEAD, tree, branch, cleanliness, and the digest of an absolute non-symlink file (lines 51-76), but does not establish that the lock is tracked/in the candidate, that the actual executable/tool versions match it, or that the command will use that toolchain. A correctly matching but unrelated lock file is accepted.

2. **Receipt is durable and write-ahead under ordinary filesystem semantics, but has crash residue and privacy considerations.** `_atomic_receipt()` fsyncs the temp payload and parent directory after replace (lines 79-118), then invocation follows (145-151), which establishes write-ahead ordering. A crash after exclusive `.lock` creation can leave a permanent lock requiring manual reconciliation; this is fail-closed. Receipt records resolved absolute worktree and lock paths (75-76), which may disclose local filesystem layout. The payload does not include the command, child PID, generation ID, final outcome, or actual retirement evidence.

3. **The two-launch budget is reservation-only; the controller performs one command invocation.** The full planned count is reserved before invocation (137-145), and `RETRIES=0`; `runner()` is called once (151). This is consistent with one invocation/no retries, but the controller itself does not schedule one or two fixture launches or record per-launch outcomes. The caller/command semantics must define what each reserved slot represents. `planned_launches=0` still invokes one command.

4. **Failure after reservation leaves an intentionally stale receipt without outcome reconciliation.** Start failure and nonzero exit raise (152-153, 162-164) while retaining the reservation, which prevents unsafe automatic retry. The receipt is not updated with failure state, so recovery must infer failure externally and manually reconcile. This is conservative but limits evidence sufficiency.

5. **Inert tests assert predicates and synthetic behavior, not real cleanup or fixture safety.** The test file includes assertions for write-ahead reservation, duplicate receipt refusal, over-budget rejection, selected identity mismatches, dirty tree, lock digest mismatch, one runner invocation, expired reservation, bounded waits, and the pure cleanup predicate (31-153). It has no test demonstrating that a timed-out real child or descendant is retired, no test for generation/fixture deadline enforcement, no malformed/duplicate identity matrix beyond selected cases, and no runtime/toolchain correspondence validation. Reported test names/results were not independently checked; tests were not run.

## EX-078 conditional predicate matrix

| Predicate | Static status | Evidence / limit |
|---|---|---|
| No fixture/process launch before preconditions and durable reservation | **Partial pass** | Identity, budget and command validation precede receipt creation; receipt write precedes the single `Popen` call (127-151). Filesystem error can escape as `OSError`, still before invocation. |
| Malformed, duplicate, stale, expired, over-budget identity rejection | **Partial** | Exact key/type/nonempty checks and selected mismatch checks exist (51-76); duplicate/stale receipt and launch-budget bounds fail closed (79-89, 131-145); expiration checked immediately before invocation (146-149). Tests cover selected cases only. |
| Exact candidate/worktree/toolchain identity | **Partial** | HEAD/tree/branch/clean root and lock digest checked (57-76); actual toolchain use and lock provenance are not bound. |
| Atomic/durable write-ahead reservation | **Pass with crash limitation** | Exclusive lock, temp file, file fsync, atomic replace, directory fsync precede invocation (79-105, 145-151). Crash residue fails closed. |
| One invocation, zero retries, conditional one/two launch reservation | **Partial** | One runner call and `RETRIES=0`; reservations record planned count but do not execute or track per-slot outcomes (137-145, 150-164). |
| Deadline and <=5s wait bound | **Fail** | Wait calls are capped at five seconds, but only 60s body/90s invocation deadlines are used; 18s/30s budgets are metadata and timeout leaves child active (21-25, 146-165). |
| Failure/timeout semantics and exact-generation cleanup | **Fail** | Failures retain reservation, but timeout raises without retirement. Cleanup helper is only a boolean predicate and cannot safely identify/retire a process (121-124, 154-165). |
| Receipt privacy/evidence sufficiency | **Partial** | No command or secret is serialized, but absolute paths are; no process/generation identity or outcome/retirement evidence is present (75-76, 137-145). |
| Inert-test coverage | **Partial** | Useful checks exist for several admission predicates; tests do not establish operational timeout cleanup, real generation-bound handling, or actual toolchain identity (tests lines 31-153). |

## Verification

- Tests/build: **NOT_RUN** (per review instruction).
- Fixture, app, Xcode, launch, or cleanup process activity: **NONE**.
- Source changes: none. This memo is the only review-lane write.
