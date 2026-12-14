# VIP-C03 Verification Receipts

## Candidate identity

- Implementation start: `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`, tree `40926d236c09ec751d6f327bc38078c7ce319cb1`.
- PR target checkpoint: `codex/vip-unified-integration-20261213` at `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` (must be rechecked immediately before publication).
- Candidate branch: `codex/vip-c03-architectural-recovery-20261213`.
- Latest committed candidate before final recovery edits: `699bae4f5fbf8176ae7e5651e6daecc6a18260be`. Final candidate SHA/tree and verifier result must be added after committing the recovery edits.

## Swift verification

- Toolchain: Xcode-selected `xcrun swift` 6.4.2, macOS SDK 27.2. The unqualified `swift` command is Swiftly 6.3.3 and is incompatible with this SDK configuration; use `xcrun swift`.
- `xcrun swift test --package-path apps/macos/VIPDesktop --skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`: 122 tests passed, 0 failures on 2026-12-14 after the generation-bound request-ID and session/lifecycle corrections. The actual-process case is skipped because its assignment limit was exhausted earlier.
- `xcrun swift build --package-path apps/macos/VIPDesktop`: passed on the current recovery edits (2026-12-14).
- Existing Swift 6 warnings in older tests include non-Sendable test case captures, captured mutable variables and an unused local; they predate this recovery work.

## Python verification

- `PYTHONPATH=src:experiments /tmp/vip-c03-test-venv/bin/pytest -q tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_bridge_personal_local_search.py tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py`: 28 passed.
- Task-local test environment: Python 3.14, `pytest==8.3.3`, `Pillow==13.0.0`, `numpy==2.5.5`, plus pytest transitive packages. Public package retrieval only; no model/provider runtime or archive execution.

## Bounded actual-process qualification

- Existing case: `BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`.
- Two invocations total, four `/usr/bin/python3` synthetic child launches total. Both passed. The standard-library fixture echoes JSONL and checks process reuse/restart; no descendants or network. The assignment's actual-process invocation budget is exhausted.
- These invocations predate the later `BridgeChildSession`/`BridgeTransport.swift` process-supervision rewrite. Do not treat them as qualification of that final transport implementation; rerunning is outside the authorized invocation budget. Final transport actual-process behavior is `NOT_OBSERVED`.

## Workspace and secret checks

- `scripts/verify-workspace.sh --feature-worktree --expected-head ced866a2e21c76144bb3fb0ffc0bf599806d1f27`: passed with one explicit skip / `NOT_OBSERVED` for reference source/map integrity because external reference sources are unavailable in the isolated worktree.
- The verifier's tracked-file credential checks and high-confidence secret scan passed with no matches. Development source-authorization enforcement reported `DISABLED_BY_OWNER`, as required.
