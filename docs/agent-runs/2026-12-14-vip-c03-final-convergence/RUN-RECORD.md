# UNI-H3-C03 Final Convergence Run Record

## Current disposition

Candidate work is limited to UNI-H3-C03. Physical final qualification has **not** run. The cumulative physical-start charge is seven against the amended ceiling of fourteen; the seven remaining starts are reserved for the six final cases (case 6 uses two). No diagnostic or other physical starts are authorized. Final qualification remains pending independent review and the Orchestrator's release.

## Frozen source and test change

Starting harness base: `2ba8454acb433821e5f4c6feb8038aab9631024f` (tree `480d95b6dbfbe00baff256deffa87b73b5724973`). Production transport and Library playback changes are in `BridgeTransport.swift` and `VIPDesktopApp.swift`. The legacy `testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`, which constructed the real `ProcessBridgeChildController`, is replaced by `testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange` using `ControlledBridgeChild`; it still verifies configuration reuse and replacement without a physical child.

The signed source/test candidate commit is `6091aae4656dfb74468f6040f065c240d257fa88` (tree `a2422589f32f0c700da13423d87aac78355cc1c4`). Its changed paths are the two production files, `BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift`, and this run record. The test bundle built from that source/test candidate has SHA-256 `ad05e860c23b5f0fc776bf666574cf743cbf7c12c48101edbeda06f285f8641b`. This record is subsequently updated in a documentation-only commit; that does not change the source/test candidate or bundle digest.

## Model-free verification

- Injected legacy reuse/replacement regression: passed, 1 test, 0 failures.
- Full macOS Swift suite: passed, 165 tests, 7 skipped, 0 failures. All seven `BridgeProcessQualificationTests` physical selectors skipped because no one-use reservation was present. The injected legacy test passed; it did not instantiate `ProcessBridgeChildController`.
- Model-free Python bridge contract selection: passed, 33 tests, using the existing Python 3.13 test environment and `PYTHONPATH=src:experiments`.
- Exact Python test command: `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py tests/vip_fvs/unit/test_personal_local_search_transport.py tests/vip_fvs/unit/test_bridge_personal_local_search.py`.
- Exact package build: `xcrun swift build --build-tests` passed.
- Static C03 test-path inspection found the only `ProcessBridgeChildController` construction in `BridgeProcessQualificationTests`, whose physical starts are behind the per-case reservation guard. The `Process()` in `BridgeRecoveryTests` is a test-double value. No Python, XCTest, or VIPDesktop test process remained after the checks.
- Swift warning output includes pre-existing Swift 6 sendability warnings in `BridgeEnvelopeTests`; no build/test errors occurred.

## Physical launch ledger and custody

The cumulative charge is seven:

1. Initial malformed guarded baseline attempt: one start; exact-generation interrupt and cleanup retirement were recorded.
2. Corrected baseline RED: one start; readiness, request consumption, response flush, 17,998.455625 ms blocked response, exact-generation interrupt, cleanup retirement, and PID absence were recorded.
3. Transport GREEN: one start; child readiness, request/response event joins, response read, exact-generation interrupt, cleanup retirement, and PID absence were recorded.
4. Timing-evidence follow-up: one start; response envelope validation, monotonic elapsed time, live-child observation, exact-generation retirement, and PID absence were recorded.
5. First accidental ordinary full Swift suite: one real `/usr/bin/python3` child from the legacy process test; it failed on an invalid synthetic response. The failed runner log is preserved at `/tmp/vip-c03-final-convergence-004/model-free-swift-suite.log`; no child remained afterward. The log does not contain a positive controller retirement receipt for this direct process test.
6. Reported passing full-suite rerun: conservatively charged two starts based on the legacy test sequence (initial `cfg1`, unchanged `cfg1` reuse, then changed `cfg2`). `/tmp/vip-c03-final-convergence-004/model-free-swift-suite-rerun.log` shows that test passed in 0.105 seconds, but independent child-start/PID/retirement receipts for that invocation are unavailable. No child process remains now. Keep this custody evidence limitation explicit.

The initial failed full-suite log and the reported passing rerun log are preserved. The subsequent ordinary suite run after replacing the legacy test used `ControlledBridgeChild`; its seven physical qualification cases skipped, so it contributes zero physical starts. Do not reconstruct missing receipts or consume any more diagnostic allocation.

## Publication checks

- `git verify-commit` passed for source/test candidate `6091aae4656dfb74468f6040f065c240d257fa88`.
- `scripts/verify-workspace.sh --feature-worktree --expected-head 6091aae4656dfb74468f6040f065c240d257fa88` passed. Reference-pack source/map integrity was skipped / not observed because external sources are unavailable in the isolated worktree. The verifier's tracked-file high-confidence secret scan passed; development source authorization is `DISABLED_BY_OWNER`.
- Canonical `main` and `origin/main` were both `8b726fdb38835b808deddf6a654b22575abb3889`. The new execution branch was absent remotely before publication and was pushed non-force after fetch.

## Remaining gates

Independent review must inspect the exact final signed candidate and the no-physical-launch closure. If accepted and the Orchestrator releases final qualification, run exactly the six cases in sequence on that frozen source/test identity, using the seven reserved starts. Stop on any failed predicate, missing evidence, timeout, unexpected launch, or unresolved custody. No C03 acceptance or closure is asserted here; Architect acceptance remains pending.
