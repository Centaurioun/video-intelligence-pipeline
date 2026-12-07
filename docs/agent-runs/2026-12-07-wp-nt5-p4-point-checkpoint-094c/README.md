# P4-POINT AC94 Test-Only Checkpoint

## Candidate binding

- Accepted P2 implementation parent: `fa8eb3dcbf14f9107fd603d3be541a4bd1410803` (tree `6f3565b2c2f328b420faa09cb79714e1dbc7fe44`).
- P4 checkpoint worktree: `/Users/yusuf/.codex/worktrees/vip07-p4-094/video-intelligence-pipeline`.
- P4 branch at checkpoint creation: `codex/vip07-p4-point-094`.
- No production implementation is included in this checkpoint.
- Frozen P4 test source: `tests/vip_fvs/integration/test_reference_interfaces.py`.
- Frozen test Git blob at the exact verification run: `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`.

## Scope and contract

This checkpoint addresses AC94-01..10 using an actual synthetic, persisted schema-v2 SQLite/vector fixture from the frozen P2 acceptance tests. The common-handler success test is designed to invoke the real `PersistentLocalSemanticIndexEngine.query_image_reference`; its acceptance result cannot be satisfied by a mock that merely returns a P2-shaped object. The cases cover server-owned startup bindings, opaque registry admission, strict bounded `top_k`, cross-surface serialization/delegation, dense-only scores, separate reference/candidate provenance, PTS/rational timebase, session attribution, fail-closed behavior, disabled capability, and compatibility with existing MCP tools. P5 remains responsible for its broader persisted end-to-end qualification campaign.

## Pre-implementation evidence

Environment: qualification Python 3.14.9 at `/Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python`; `PYTHONDONTWRITEBYTECODE=1`; `PYTHONPATH=src:experiments`; pytest cache disabled; isolated basetemp `/tmp/vip094c-p4-checkpoint-basetemp`.

Commands:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments <qualification-python> -m pytest --collect-only -q -p no:cacheprovider tests/vip_fvs/integration/test_reference_interfaces.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments <qualification-python> -m pytest -q -p no:cacheprovider --basetemp=/tmp/vip094c-p4-checkpoint-basetemp tests/vip_fvs/integration/test_reference_interfaces.py
```

The original checkpoint run's complete node manifest is `collection_manifest.txt`; collection exited 0 and found 24 tests. Its complete pytest output is preserved byte-for-byte in `preimplementation_pytest_output.txt.gz`; restore it with `gzip -dc preimplementation_pytest_output.txt.gz` (uncompressed SHA-256: `118ad297a9ff2e2dc23d4c50413a01d1bcef622d16561963b22ec68011c5a58b`).

After removing only an extra blank line at the Python file's end, I reran collection and execution against the exact frozen blob above. `frozen_test_identity.txt`, `verification_collection_manifest.txt`, `verification_collection_exit_code.txt`, `verification_preimplementation_pytest_output.txt.gz`, and `verification_preimplementation_exit_code.txt` retain that rerun. It again collected 24 tests and exited 1 with **23 failed, 1 passed**.

All 23 failures are classified as `INTERFACE_RED`: twenty cases cannot reach behavior because `vip_fvs.mcp_tools.build_search_by_image_tool` does not yet exist; the three dedicated CLI, MCP and Bridge registration checks independently confirm the public route is absent; the adapter parity case likewise stops at the absent shared handler. No production behavior defect was observed because the authorized route has not been implemented. The single passing case is `BASELINE_GREEN`: existing MCP search, hybrid-search and ordered-video tools remain registered.

The first earlier checkpoint attempt also collected 23 nodes and produced 22 failures plus one baseline pass; it preceded addition of the explicit CLI/MCP/Bridge adapter-parity case and the path-disclosure assertion refinement. The authoritative frozen checkpoint is the 24-node run recorded above. No prerequisite failure occurred.

## Change boundary

Only this acceptance module and this checkpoint evidence directory are in scope. `git diff --check` passed. Production source, P1/P2 acceptance tests, model/provider behavior, protected/archive media, canonical main, and Gate status were not changed.
