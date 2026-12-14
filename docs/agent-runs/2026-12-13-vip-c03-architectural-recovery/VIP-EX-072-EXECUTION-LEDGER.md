# VIP-EX-072 Execution Ledger

**Updated:** 2026-12-14
**Authority:** Principal Architect, VIP-EX-072 through VIP-EX-074
**Scope:** C03 recovery reconciliation, draft publication, and process qualification preparation

## Decisions and current dispositions

| Work item | Disposition | Evidence / boundary |
| --- | --- | --- |
| C03 source correction | `ACCEPTED_SYNTHETIC — OPERATIONAL_QUALIFICATION_PENDING`; frozen | Candidate `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0`, tree `3acfc6112d6a82794cf420efadfbcaaced4029c8`; no further correction authorized or performed. |
| C03 candidate PR | Open, Draft, not merged | [PR #367](https://github.com/Centaurioun/video-intelligence-pipeline/pull/367); head `codex/vip-c03-unified-startup-custody-20261214` at b39f993; base `codex/vip-unified-integration-20261213` at `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`. |
| Original independent review | Historical NEEDS WORK record preserved | Commit `934ecb8baede2a24a1040a9609a0a7cc72531045`; do not rewrite. |
| Final independent review | Static ACCEPT, no blocking finding; no tests rerun | Commit `f089c28e53a3d0ddf8b18e773f3ca0a98a97e61e`; published at [review memo](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f089c28e53a3d0ddf8b18e773f3ca0a98a97e61e/docs/agent-runs/2026-12-13-vip-c03-architectural-recovery/UNIFIED-STARTUP-CUSTODY-REVIEW-EX071.md). Historical memo wording is preserved. |
| Synthetic test evidence | Executor-reported | 154 passed/0 failed and focused 21/21 reported; named actual-process test excluded. macOS package build reported PASS. Workspace verifier reported PASS with one external reference-pack integrity check `SKIPPED/NOT_OBSERVED`; development source authorization enforcement `DISABLED_BY_OWNER`. |
| Actual-process qualification | Prepared; execution held | Packet: `UNI-C03-PROCESS-QUALIFICATION-PREP-001.md`. No actual child or app process launched by EX-072. Requires separate Architect release. |
| Qualification harness | EX-074 correction required; acceptance withheld | Original candidate `632cbbf1fc4029705a308b27d96f158ff4a9c5ab`, tree `60cbc4b6984c6379450817b00663b94c8f97a4c6`; PR #369 remains open/draft/unmerged. One successor correction is released on a separate branch with the same one-file test-only ceiling; no test or child process is authorized. |
| C04 | Accepted/frozen | Preserve existing C04 candidate and its lease/disposition; do not reopen. |
| C05 | Waiting | Remains dependent on C03 operational adjudication. |
| PR #364 and PR #365 | Preserve unchanged | No edit, retarget, merge, close, or readiness transition under EX-072. |

## Qualification preparation scope

The packet covers startup/stop overlap; blocked I/O interruption and unwind; process exit after request submission; exact-generation process and pipe retirement; shutdown/deinitialization; and safe restart after confirmed retirement. VIP-EX-073 independently found the historical process test unsuitable: its fixture response omits the current required `candidates` array and it lacks explicit final bridge shutdown. Do not run it for qualification; this is a test-fixture limitation, not a demonstrated production defect.

VIP-EX-073 released one isolated test-only file `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift`, based on accepted candidate b39f993. Exact harness candidate `632cbbf1fc4029705a308b27d96f158ff4a9c5ab` passed compile-only `swift build --build-tests` and an independent static ACCEPT review at memo commit `54c157549f78922d8c638017d397bf14d672bdbf`. Draft PR #369 contains the harness only. Six test names and scenario mapping are recorded in the qualification packet.

For a later separate operational release, VIP-EX-073 approved provisional ceilings: one concurrent fixture child, exactly seven planned launches across six individual cases (1 each in cases 1–5 and 2 for restart), zero retries absent separate approval, 30 seconds per case, five seconds per individual wait, and five minutes total. Cases must run individually and sequentially and stop at first failure, timeout, unexpected launch, or unresolved retirement. No process launch, app/GUI operation, unverified PID termination, or automatic force-kill fallback is currently authorized. Compile-only `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-process-qualification-build --build-tests` passed; local SwiftPM help reports that it builds both source and test targets. No XCTest test body was run; the authorized compile-only build was the only build action, and no app or child process was launched.

## Historical limitations retained

- The historical A08 RED limitation remains recorded and is not silently converted to a pass.
- The documented cross-language coverage limitation remains open as an evidence limitation.
- Neither item reopens C03 source work absent material new evidence.
- Synthetic tests do not establish Darwin process behavior. Actual process start, interruption, exit, pipe retirement, shutdown, restart, and product runtime status remain `NOT_OBSERVED` pending separate qualification.
- Reviewer status and executor-reported test/build results remain distinct evidence classes.

## Portfolio and governance state

- No further C03 source remediation is authorized or underway.
- No Owner action is currently required.
- No canonical-main integration, merge, PR readiness promotion, Gate promotion, production activation, or N4 operation was performed.
- Execution continues after this ledger update; no `END_TURN_AUTHORIZED` directive was issued.
- VIP-EX-073 accepted PRs #367 and #368 in scope, accepted PR #368's packet with amendments, and released the isolated harness task. PR #369 is open/draft/unmerged. The exact harness candidate has independent static ACCEPT and is remotely published. Actual process execution stays held until a separate Architect operational directive.
- The EX-073 amendments are reflected in the qualification packet: six exact test identities, seven-launch mapping, and explicit held-execution boundary. The harness candidate `632cbbf1fc4029705a308b27d96f158ff4a9c5ab` is compile-verified and statically accepted; PR #369 remains open/draft/unmerged. No test method or child process has executed.
- VIP-EX-074 withheld acceptance of original harness `632cbbf1fc4029705a308b27d96f158ff4a9c5ab` after H01–H04 and released one bounded test-only successor. Candidate `045fade9f517f0f969c880d1a676d48c0685a63d` (tree `a3d91c9477a099add3459c26c70b0968d6acafe3`) remains a one-file delta. Compile-only Xcode build-for-testing passed; no XCTest method or child process ran. Independent static memo `29f678391afab56f43eeabddcf56ce6f0cd96dd3` returned NEEDS WORK on two H03 points: typed transport error lacks exact request-ID linkage, and restart fails to assert different PIDs. The one-candidate correction grant is exhausted; no further correction or process execution without a new Architect directive. Seven-launch ceiling and six cases remain unchanged.
