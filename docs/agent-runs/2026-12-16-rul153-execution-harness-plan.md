# VIP-RUL-153 — Bounded execution-harness remediation plan

**Base:** `5d0ef8f1ec7e4db8634dc3b4219f7a932c39b528`
**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`
**Branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`
**Stage 2 retry:** not authorized

## Root-cause findings before implementation

- **Observed F19:** the exact inline wrapper is recoverable from the execution tool call in this session. It used a JavaScript `String.raw` template and escaped `\${cap}` to prevent JavaScript interpolation. Because `String.raw` preserved the backslash, zsh later consumed the escape inside double quotes and passed the literal `${cap}s` to GNU `timeout`. The timeout command rejected the interval with exit `125` before `hdiutil` launched. No repository wrapper source existed to catch this transport boundary before dispatch.
- **Observed control gap:** no pure argv validator or fake-executor preflight checked the final argument vector before the first fixture-preparation command. The global monotonic values were recorded, but the malformed timeout argument was not rejected before dispatch.
- **Observed F20:** the first read-only post-abort inspection was performed after intervening investigation and reporting work. There was no bounded evidence-capture routine with its own deadline that stopped on expiry and marked remaining evidence `NOT_OBSERVED`.
- **Observed F21:** the inline wrapper placed its start marker at `/tmp/rul150-start-record` instead of deriving every output path from the authorized attempt root. No path-scope guard rejected the destination.
- **F22 chronology:** the parent symlink redirection to the CPython 3.13.18 directory had been observed before RUL-150. RUL-150 named the earlier escaped executable path and required stopping at a further redirection. RUL-151 later said to continue the previously authorized exact static inspection but did not name the resolved `.18` target. Inspection happened after RUL-151 and before RUL-152; RUL-152 determined no prior exact resolved-target grant was evidenced. The inspection is recorded as an authorization-boundary deviation, not retrospectively authorized.
- The exact wrapper is recoverable from the conversation tool call, not from a version-controlled source file. This plan will not invent a missing checked-in wrapper.
- Independent review identified that pure path inspection cannot prevent a parent replacement between check and later file open. This candidate only validates path construction; it does not claim race-resistant filesystem confinement or provide a concrete writer/process executor. Attempt identity is non-reusable only within one in-process registry; cross-process persistence is not claimed.

## Six-cycle refinement and execution plan

1. **Failure boundary:** preserve the raw attempt log and construct a deterministic fake-executor regression that observes the final argv before any dispatch.
2. **Argument integrity:** represent executable and arguments as separate fields; use a typed positive duration; reject placeholder, empty, zero, negative and malformed duration values before invoking a runner.
3. **Deadline accounting:** use one injected monotonic clock and fixed absolute deadlines for global, operational phase, evidence capture and optional detach. Compute each operation budget from the minimum of local and phase budgets and the global remainder after the stop/reap reserve. Never reset the clock.
4. **Write and attempt scope:** accept only safe relative evidence names under an explicit attempt root; reject absolute/traversal/symlink paths and existing targets. Record attempt consumption exclusively under that root; make reuse impossible in the same store.
5. **Abort and process facts:** abort the operation sequence on its first failed dispatch, preserve already-recorded evidence, and expose launch/termination/exit/reap/descendant observations as separate fields.
6. **Synthetic test boundary and finish gate:** use an in-memory fake clock, executor and filesystem in focused Swift tests. The tests must have no route to `hdiutil`, `diskutil`, network, app/helper/control, protected Python/model/runtime or real media. Review the candidate independently, then verify source and artifact identities and publish only signed, sanitized changes.

## Execution and review evidence

- Synthetic runner: 16 focused checks after the final changes; compile and execution commands and outcomes are recorded in the additive incident receipt.
- The observed RUL-150 malformed timeout invocation and missing evidence-scope guard are incident-derived behavioral failure evidence for F19/F20/F21. They predate the synthetic tests; no claim is made that the new tests were run against a preserved pre-fix harness implementation.
- F22 remains an authorization-boundary deviation and is not remediated by this harness work.
- Independent reviewer confirmed the test file uses only fake dependencies and has no operational command or external-service route. Reviewer also recorded the path-check TOCTOU limitation, which remains explicit and out of the candidate's claims.
- Stage 2 remains consumed. There was no Stage 2 retry, sandbox/app/helper/control execution, listener, mount/image/sentinel operation, protected runtime access, or Stage 1 artifact modification during this remediation.

## Planned file ownership

- `apps/macos/VIPSandboxQualification/Sources/Harness/Stage2ExecutionHarness.swift` — command arguments, typed budgets, path scope, attempt state, abort flow and lifecycle model.
- `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift` — deterministic synthetic regression runner using fakes only.
- `docs/agent-runs/2026-12-16-rul153-execution-harness-plan.md` — this bounded plan and observed root causes; the final incident record will add results without changing the accepted RUL-150 receipt.

No Stage 1 source, accepted executable, external marker or consumed-attempt record will be changed. No Stage 2 command will be scheduled or run.

## Methodology availability

The session skill catalog and inspected local skill paths did not contain Superpowers systematic-debugging, brainstorming, writing-plans, test-driven-development, code-review or verification-before-completion skills. They therefore cannot be claimed as invoked. This bounded plan applies their requested sequence manually: preserve evidence, isolate observed causes, write a narrow plan, obtain failing synthetic assertions before behavioral fixes, independently review the immutable candidate, and verify exact provenance and scope before publication.
