# VIP-UI04-D6-RUL-120 — bounded qualification recovery

Date: 2026-12-16 (Europe/Istanbul)

## Binding state

- Principal Architect disposition: `T10_A_FAILED_INCOMPLETE / TARGETED_DIAGNOSIS_AND_FIXTURE_RECOVERY_RELEASED / NATIVE_QUALIFICATION_HELD`.
- Frozen integrated source: `dbd74a99593c9ffa1d34419f22a549c67de37741`; tree `5252ad1c0b142876311cb46f2a43e49ec3aa3ef5`.
- Execution branch: `codex/vip-ui-04-native-visual-media-20261215`; local HEAD `c42066f08802ae2bdc091db24a386554e37ea3dc`; remote was fetched to `193a05f2579a8736d15885ceb873189a60427ae1` before worker activation. The local RUL-119 ledger commit is one known commit ahead. Canonical `main` and `origin/main` are both `8b726fdb38835b808deddf6a654b22575abb3889`.
- Existing Orchestrator: `01a274f7-d43d-7682-b447-848ef17494a0` (GPT-6 Luna / Medium).
- Existing Goal artifacts were already dirty/untracked before this checkpoint and remain preserved. This record is a separate new file; it does not rewrite those artifacts.

## RUL-119 evidence retained

- Swift command `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip-ui04-rul119-swift-full-20261215 --parallel` exited 1. XCTest enumerated 310 methods but executed only 1: 0 passed, 1 failed, 0 skipped. Failure: `BridgeEnvelopeTests.testStaleAggregateCompletionCannotPromoteAndDuplicateCompletionIsIgnored`, assertion at `BridgeEnvelopeTests.swift:2676`. It expected `.configured(config)` but observed `.operationallyAccepted` with the second request's query digest `16367aacb67a4a017c8da8ab95682ccb390863780f7114dda0a0e0c55644c7c4`. Raw log remains `/private/tmp/vip-ui04-rul119-swift-full-20261215.log`; no retry was performed.
- Separate release build exited 0. Binary: `/private/tmp/vip-ui04-rul119-swift-release-20261215/out/Products/Release/VIPDesktop`, SHA-256 `9d709acd61913899c06e924cddf77e94a585008af90e007f80290411f45fd894`. This establishes executor-reported buildability only.
- Python original inventory: combined collection failed before tests from same-basename import collision; separate runs reported 282 unit tests (236 pass, 46 fail) and 33 integration tests (29 pass, 4 fail), total 265/315 pass and 50 fail, no skips. Raw logs/JUnit remain under `/tmp/vip-rul119-t10-a2.EfaEoz/`. Architect classified the 50 failures into 30 unsafe temporary-root refusals, 14 expired positive synthetic fixtures, 3 PyTorch-dependent cases, and 3 unresolved Bridge/MCP `ERROR` cases. Do not overwrite these initial results.

## Active recovery assignments

Both assignments were sent to the existing clean, isolated workers on GPT-6 Luna / Medium; no new worker was created.

1. `T10-A1-R`, thread `01a278b6-c6b4-7d93-89e0-07d4ea58cdd4`, worktree `/Users/yusuf/.codex/worktrees/aca6/video-intelligence-pipeline`, branch `codex/vip-ui04-d6-t10-a1-verify-20261215`, frozen HEAD/tree verified. Test-only lease: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`. Assignment: make the second exchange demonstrably remain blocked while the first completes; prove configured state remains, then accept only the second request identity and reject duplicate/obsolete completion. No product-source modification, arbitrary sleeps/yields, app launch or full-suite rerun at this stage.
2. `T10-A2-R`, thread `01a27a2d-6931-7660-95fc-c35a8fb22af2`, worktree `/Users/yusuf/.codex/worktrees/4a6f/video-intelligence-pipeline`, branch `codex/vip-ui04-d6-t10-a2-binding-check-20261215`, frozen HEAD/tree verified. Initial test-only write lease: `tests/vip_fvs/unit/test_personal_local_library_session.py`. Assignment: validate a fresh private `--basetemp` root without changing `/tmp`; keep unit/integration invocations separate; update the shared positive synthetic timestamp fixture and recompute dependent digests while preserving denial cases; re-run P-R1–P-R4, diagnose the three `ERROR` tests individually with reservation/gate/executor/nested-exception evidence, then replay the original inventory with denominator 315 and only three exact PyTorch-dependent exclusions (312 eligible). No dependency install, real inference, app, provider, archive, production or product-source work.

## Next gates and limits

- Preserve the exact frozen source identity and original failure artifacts. Any new results must identify the precise test candidate SHA.
- After focused recovery and independent review, the Architect authorized one nonparallel full Swift package run and one bounded Python replay as defined in RUL-120. The Python rerun must report the original 315 denominator and explicit three-test exclusion.
- Test-only successor commits must be signed after focused verification and independent review. Conditional non-force candidate publication is authorized after required checks and fresh remote verification. Integration into the execution branch remains held for Architect source adjudication.
- Native mounted qualification remains held. The next eligible lane is T10-B SOURCE. T10-C WINDOW remains blocked. `NATIVE_RECOVERY_STARTUP_BINDING_NOT_ESTABLISHED`, unresolved WINDOW save/reopen, incomplete native scope filtering, historical RUL-059/060 limitations, and real MCP qualification remain open.
- No canonical-main mutation, Gate promotion, real archive/media, model/provider operation, VM, cleanup or broad forensic replay is authorized.

## Activation checkpoint

At the time of this record both workers had acknowledged the assignment and were independently checking their existing worktree and leased paths. No RUL-120 source edit or test result had yet been reported.

## T10-A1-R outcome — 2026-12-16

- Parent independent static review of exact candidate `9d60f59e3ab17ae6c10e88eb7c44719491010e71` / tree `62034ffd58429a733f1f62d8885c2bcf088e91d2` passed. Signature is valid, parent is the frozen source SHA, and the sole changed path is `BridgeEnvelopeTests.swift`.
- Deterministic focused test passed 1/1; combined focused related regressions passed 4/4. The barriers prove request one completes while request two is at its separate blocked-read boundary. Capability remained `.configured` until request two was released, then its request ID, startup context and query digest were asserted. No product defect reproduced. The original RUL-119 failure was not rerun or overwritten.
- Per RUL-120, the single nonparallel full-package run on the reviewed candidate exited 0: **310 executed, 303 passed, 0 failed, 7 skipped**. All 14 test suites passed. Skips are the physical Bridge-process qualification tests listed in the worker's raw report; they are not counted as passes. Full output: `/private/tmp/vip-ui04-rul120-swift-full-reviewed-20261216.log`. The run emitted CoreData diagnostics about connecting to `com.apple.contactsd.persistence`; XCTest still reported all suites passed.
- The release executable from T10-A remains unchanged and its successful release build remains buildability evidence only.
- Exact candidate signature and parent were reverified. Feature-worktree verifier passed with one reference-pack source/map check `SKIPPED / NOT_OBSERVED` and development source authorization `DISABLED_BY_OWNER`; Gitleaks 8.30.1 found no leaks in the candidate commit. After fresh remote verification, candidate branch `codex/vip-ui04-d6-t10-a1-verify-20261215` was non-force published and read back at exact SHA `9d60f59e3ab17ae6c10e88eb7c44719491010e71`. Canonical main remains `8b726fdb38835b808deddf6a654b22575abb3889`.
- Worker `01a278b6-c6b4-7d93-89e0-07d4ea58cdd4` is terminal/idle with no write lease, no dirty/untracked state and no further commands active. Ignored caches were preserved. No app, Bridge, fixture or operational process was launched.

## T10-A2-R status at update

- Existing backend worker `01a27a2d-6931-7660-95fc-c35a8fb22af2` remains active on the exact frozen base and one-path test-only lease.
- Its focused fixture/security suite currently reports 15 passed, including positive session creation, canonical/digest checks, malformed/expired denial, not-yet-valid denial and unsafe-root refusal. Three formerly `ERROR` cases are being executed individually with reservation/gate/executor/exception diagnostics before the bounded 315-test replay.
- No A2 terminal result, candidate, push, integration or production-source delta is claimed in this update.
