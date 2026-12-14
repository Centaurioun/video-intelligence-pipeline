# UNI-H3-C03 Final Convergence Run Record

## Disposition

The Principal Architect accepted the frozen source/test candidate for controlled integration under VIP-EX-090. C03 implementation is closed and the source/test identity is frozen. Controlled integration remains pending separate authority; this acceptance does not authorize a merge, canonical-main integration, or C05 release.

## Exact candidate and bundle

- Source/test commit: `a55a76eb6018aa8e0356b707b9c796469923ff9c` (signed; signature status `G`).
- Source/test tree: `f12a517fed0fbef87369b6341dd57756b2b7e9bd`.
- Parent: `13526a6f87ecf8a8887dca47cccee4c78233b7fb`.
- Branch: `codex/vip-c03-final-convergence-20261214`; final source/test commit is `a55a76eb6018aa8e0356b707b9c796469923ff9c` and final documentation checkpoint is `47849d92fefd4eaa3dfc71f7b2acbaa61e3656ec` before the PR-status synchronization below.
- Frozen source/test changed paths relative to the required base `2ba8454acb433821e5f4c6feb8038aab9631024f`: `BridgeTransport.swift`, `VIPDesktopApp.swift`, `BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift`, and `BridgeRecoveryTests.swift`.
- Test bundle SHA-256: `46bf6effc2c3b66ab84e5a7b78dc0d92699b812f7c8db157cd4211db7f892fa9`.
- Toolchain: Xcode 27.2, Swift 6.4.2.
- Qualification run ID: `vip-c03-final-qualification-a55a76eb-20261214`.

The source/test identity remained unchanged through all six cases. The executable used for qualification was built from that exact tree. No later source or test edits were made.

## Design and behavior

The final candidate retains Codex's typed request and lifecycle contracts, exact-generation ownership, startup custody, serialized exchanges, and retirement rules. `BridgeTransport.swift` uses descriptor-scoped `F_SETNOSIGPIPE`, advances partial writes by the reported byte count, retries only `EINTR`, and reports a typed uncertain transport result with submitted-byte context. It does not change process-wide SIGPIPE policy or retry a possibly submitted request. The existing bounded read, stderr drain, finite shutdown, exact-child interruption, and I/O-retirement ownership remain in place.

`VIPDesktopApp.swift` now submits the selected Library source's exact occurrence/revision pair and retains strict response identity checks. Synthetic production-path regressions cover a valid pair, missing/invalid identity, mismatched returned identity, and existing presentation/request safeguards. No media or AVPlayer playback was exercised.

The legacy real-`Process` reuse/replacement test was replaced with an injected `ControlledBridgeChild` test that verifies unchanged-configuration reuse and changed-configuration replacement without a physical child. The six qualification cases remain explicitly selected physical tests protected by per-case, one-use reservations.

## Chronological TDD and model-free verification

- Baseline behavioral RED: verified on test-only commit `1a3aef1775d8d7ec508afa87215bbb667b25fe5d`; its sole changed path was `BridgeProcessQualificationTests.swift`, while `BridgeTransport.swift` and `VIPDesktopApp.swift` have the exact same blob IDs as the immutable harness base `2ba8454acb433821e5f4c6feb8038aab9631024f`. The reserved fixture emitted readiness, consumed the exact submitted request, and flushed a complete response. The unchanged transport returned that response after `17,998.455625 ms`, after the fixture's 18-second alarm had ended the child; the under-1-second and child-alive assertions failed as expected, and exact-generation cleanup was reported retired. PID 24431 was recorded absent after the invocation. Restricted evidence: `/tmp/vip-c03-final-convergence-002/baseline-red.log` SHA-256 `c03f25d874475995cd8bfad7816ef63177bbdcf54376264b2eebc0238b4eb1fa`; `controller-evidence.jsonl` SHA-256 `2c1b29ff683a4309e5b572cad71e29b76d611abc1508385651572f6b3325c9f2`; `child-evidence.jsonl` SHA-256 `84297af5333f8c9fbf9d739607d0e67438275d822f6d938e9c4f194b0aeb203a`; consumed reservation SHA-256 `3864428ad001ade35170f9194bb586cea200858ea99e95a30dc536b23c49f5f9`. The earlier malformed guarded invocation is a separate charged start and is not counted as the RED.
- Transport GREEN: the focused same-production-transport response regression passed on candidate `dd205cde21e29ac60a05d5cfa70ca2d1894e657c` in 0.059 seconds with a complete flushed response while the child remained alive; bounded retirement was observed. Its raw restricted receipt is preserved under `/tmp/vip-c03-final-convergence-003/`.
- Library playback RED/GREEN: the test exposed the missing `source_revision_id`; the correction submits the selected source's exact occurrence/revision pair. Focused synthetic tests passed.
- Injected reuse/replacement regression: passed, 1 test, 0 failures.
- Full model-free macOS Swift suite on final source/test tree: 168 passed, 7 physical qualification selectors skipped in the unreserved suite, 0 failures.
- Focused `BridgeRecoveryTests`: 20 tests passed, 0 failures.
- Applicable model-free Python bridge wire-contract selection: 33 passed using the existing Python 3.13 test environment.
- `xcrun swift build --build-tests`: passed.
- Inert installed-runner compatibility check: the documented `xcrun xctest -XCTest <Class/testMethod> <.xctest bundle directory>` selector ran one harmless injected test successfully.
- Independent exact-candidate review of `a55a76eb6018aa8e0356b707b9c796469923ff9c`: PASS. Reviewer verified the two-path post-review write-safety correction and candidate identity; runtime qualification was reserved for this run.

## Final six-case physical qualification

The restricted run directory is `/tmp/vip-c03-final-qualification-a55a76eb-20261214` (mode `0700`); each case directory and evidence JSONL is restricted. The manifest binds the run ID, source/test candidate, tree, test-bundle digest, toolchain, concurrency of one, 18-second child alarm, 30-second case deadline, zero automatic retries, and the 14-start cumulative ceiling.

| Case | Actual fixture starts | Result and directly observed predicates | Restricted evidence |
| --- | ---: | --- | --- |
| 1. Stop during startup before lifecycle installation | 1 | Passed. Child-authored readiness observed; lifecycle installation barrier entered/released; exact generation interrupted and cleanup reported retired. PID 53433 was absent afterward. | `case-1-startup/controller.jsonl` SHA-256 `1905c1f8866fdd8299be34e2b3ced7ac2c5e68dfbb5a9f48a54d97112edb5890`; `child.jsonl` SHA-256 `aeb3ce1a8653ec2e778e762eb43f52b5a081f14caf6fd8ab79a42cfc01ee5690`. |
| 2. Blocked child I/O interruption and caller unwind | 1 | Passed. Read entered; request was consumed; interruption yielded an empty read result; exact cleanup reported retired; caller returned. PID 54005 was absent afterward. | `case-2-blocked-io/controller.jsonl` SHA-256 `09e9523a17b31174a16efaa576c806a6931e97f20a5391377d5e3f0e6692e11a`; `child.jsonl` SHA-256 `ff50153a15ca1b6ef063672912dc53c77dee6ea6c700c2b94c9c7e8986e0824f`. |
| 3. Child exit after exact request submission | 1 | Passed. Child readiness and matching request consumption observed; the same invocation returned `BridgeError.transportUncertain`; `Process.isRunning` became false and exact-generation retirement was reported. PID 54366 was absent afterward. | `case-3-child-exit/controller.jsonl` SHA-256 `a9377045d0fe7ed950a4f985df3be950aced78684fd4a82c369e65dc68d9e02b`; `child.jsonl` SHA-256 `52ca5d901af9fcc4f561ba7232eb0e2730dc6669c86358500b4a15ee1b6b2bf0`. |
| 4. Wrong-generation cleanup rejection and matching-generation retirement | 1 | Passed. Wrong-generation cleanup reported `false`; matching-generation cleanup reported `true`; interruption and retirement completed. PID 54442 was absent afterward. | `case-4-generation-fencing/controller.jsonl` SHA-256 `fbdaa3a68e606cdf1b56c73b7823fe7dd4d4312c9131ccb6ccb8a8b2a582a12d`; `child.jsonl` SHA-256 `5430b1490a2e432c723848ba99b95244bcc25d5e33692dad15332bd81250c9c4`. |
| 5. DiscoveryModel deinit after child readiness | 1 | Passed. Child readiness was recorded before deinit; shutdown interrupted the exact child and cleanup reported retired. PID 54527 was absent afterward. | `case-5-model-deinit/controller.jsonl` SHA-256 `37552b380f2b484a656b54bd688f7da67ef84aa45c6358a73cd3b52653bd88cd`; `child.jsonl` SHA-256 `f7a5fd5a05f5d3913c59d17f7d6fcc0b05a91db302685961ad67695458280bdd`. |
| 6. Replacement after exact prior retirement | 2 | Passed. Generation A readiness, consumed request, flushed response, and live-child predicate passed before replacement admission. A's interruption and reported retirement precede B's child creation in controller event order. B used a distinct generation/PID, consumed its matching request and flushed a successful response. Both PIDs (54610, 54611) were absent afterward. | `case-6-replacement/controller.jsonl` SHA-256 `8a49299ef70b76efd46a593f89e597059043dd477b5f9dc571a1f458b5c1449f`; `child.jsonl` SHA-256 `ceb309b405bf98235c6b03edbc4b71a83af75ee9c8d60158eb1a966db5117065`. |

All seven final-sequence reservations were consumed exactly once: cases 1–5 used one each, and case 6 used two. The physical sequence therefore used 7 starts. With the 7 conservatively charged earlier starts, cumulative consumption is 14/14. No diagnostic starts were used in the final sequence. The case 3 admission-mismatch invocation was skipped before child creation and did not consume a reservation; its log is preserved as `case-3-child-exit/runner-admission-mismatch-no-launch.log`. Two case-1 preflight attempts also started no child; their logs and mismatched reservation evidence remain preserved. The case 2 and case 3 reservation fields were corrected before their successful runs; no fixture started under the mismatched reservation values.

Fixture evidence reports PIDs and readiness; controller evidence reports generation, request, interruption, ordering, and retirement. PID absence was checked after each run. These records do not assert unobserved private pipe closure or additional OS-level guarantees.

## Publication and external state

- Final source/test commit remains signed commit `a55a76eb6018aa8e0356b707b9c796469923ff9c`; this run record was committed separately as documentation-only at `47849d92fefd4eaa3dfc71f7b2acbaa61e3656ec`, with a PR-status synchronization following.
- Final feature worktree was clean at the candidate source/test identity before this documentation update. Build output in the separate qualification worktree is retained and untracked; it was not promoted.
- Canonical `main` and `origin/main` remain `8b726fdb38835b808deddf6a654b22575abb3889`.
- Draft PR [#372](https://github.com/Centaurioun/video-intelligence-pipeline/pull/372) was created from `codex/vip-c03-final-convergence-20261214` against `codex/vip-unified-integration-20261213` at base `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`. It remains open, draft, and unmerged. The baseline behavioral RED is established and its exact evidence is recorded in the chronological TDD section above.
- Existing PRs #363, #367, #368, #369, #370, and #371 were not modified. No merge or canonical-main integration occurred.
- Workspace verifier passed with the external reference-pack source/map integrity check skipped / `NOT_OBSERVED`; tracked-file high-confidence secret scan passed. Development source authorization remains `DISABLED_BY_OWNER`.

## Remaining adjudication

VIP-EX-090 records `ACCEPTED_FOR_CONTROLLED_INTEGRATION` for source/test commit `a55a76eb6018aa8e0356b707b9c796469923ff9c` / tree `f12a517fed0fbef87369b6341dd57756b2b7e9bd`. The final exact-candidate review returned PASS in completed native thread `01a27467-cee4-7902-a400-2b72427d0d7e`; it was a static review, not a runtime rerun. Architect acceptance considered the recorded six-case qualification and cumulative budget of 14/14 consumed; no additional fixture launch is authorized or needed. The raw physical runs were reported with restricted evidence and were not independently reproduced by the Architect. The workspace verifier's external reference-pack source/map integrity check remains `SKIPPED / NOT_OBSERVED`.

There is no unresolved blocker within the bounded C03 implementation and qualification scope. C03 source/test remains frozen and accepted for controlled integration, which is pending a separate integration directive. PR #372 remains open/draft/unmerged; canonical main is unchanged; C05 and all other work packages remain held. No further C03 correction, fixture launch, merge, or unrelated package execution is authorized by this record.
