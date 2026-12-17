# VIP-FIN-26 E11 Receipt

- Task: inspect bounded MCP stdio startup and tool registration; generated-session integration scope only.
- Project/worktree: `/Users/yusuf/.codex/worktrees/ec26/video-intelligence-pipeline`
- Branch: `codex/vipfin26-e11-20261217`
- Assigned base: `f0f2238a063a93f9da214907b0abcf28aef00896`
- Base tree: `ce1215cff5d84610b30f021184eeadf0d40f01bb`
- Current source code remains at the assigned base; test-only regression assertion was added.

## Startup and capabilities observed

`python -m vip_fvs.mcp_server` parses the configured manifest/index and optional synthetic profile/session arguments, opens the selected local sessions, constructs handlers through `_build_server` / `build_product_handlers`, then serves through `stdio_server()`. Startup exceptions return exit code 2 with `MCP_SERVER_STARTUP_FAILED` on stderr. The MCP server registers only handlers constructed from trusted startup context; the integration test confirms search, terminology search, similarity, and candidate detail schemas are bounded and read-only.

MCP does not expose Bridge-owned UI actions such as preview/playback, save/reopen, or index management. The new assertion checks these are absent from the ordinary stdio tool list. Existing test coverage also checks refusal on invalid trust configuration and clean EOF shutdown. This is source/test evidence, not a GUI-closed client-operation observation.

## Verification

Attempted command: `pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_personal_local_mcp.py`

Result: did not start; shell reported `pytest: command not found`.

Follow-up: `python -m pytest --version` reported `No module named pytest` (system Python 3.14). No package was installed and no operational launcher was run. Generated synthetic tests therefore remain unexecuted; behavior is not runtime-qualified by this receipt.

## Changed paths

- `tests/vip_fvs/integration/test_mcp_server.py` — assertion that Bridge-owned actions are absent from MCP tool listing.
- `docs/agent-runs/2026-12-17-vip-fin-26/E11/RECEIPT.md` — this receipt.

No source changes were needed based on inspected startup registration path. No real/private media, model/provider, GUI, or Bridge action execution occurred.

## RUL182 task-local environment attempt

Interpreter check on `/tmp/vipfin26-a11-py313/bin/python`: Python `3.13.18`; pytest `9.2.0`. Importing `mcp` in that environment failed with `ModuleNotFoundError: No module named 'mcp'`.

Exact assigned invocation:

```text
PYTHONPATH=src:experiments:. /tmp/vipfin26-a11-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_personal_local_mcp.py
```

Result: collection stopped with `ModuleNotFoundError: No module named 'anyio'` while importing `test_personal_local_mcp.py`; `1 skipped, 1 error`. No test body ran. The A11 environment was not modified. No task-local environment recovery was attempted in this turn. Runtime behavior remains unqualified.

## RUL182 prerequisite recovery and diagnosed rerun

The task-local E11 environment was created at `/tmp/vipfin26-e11-py313` using Python 3.13.18. `uv` 0.13.6 installed from the public Python package registry (network use: public package retrieval only): pytest 9.2.0, mcp 2.3.0, anyio 4.16.0, numpy 2.5.5, pillow 13.0.0, jsonschema 4.26.0. A11 and shared/protected environments were not modified.

The first rerun after prerequisite installation used the requested command with `PYTHONPATH=src:experiments:.` and returned 5 passed / 3 failed. Diagnosis: `test_personal_local_mcp.py` imports helper modules by top-level name, while helper files live in `tests/vip_fvs/unit/`.

Full `tests/` search confirmed both helper modules exist in `tests/vip_fvs/unit/`, so this is a test-helper import-path issue, not absent fixtures. Rerun with only that helper path added:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:.:tests/vip_fvs/unit /tmp/vipfin26-e11-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_personal_local_mcp.py
```

Result: `2 failed, 6 passed in 7.96s`. The two remaining failures are stale test-helper API references: `tests/vip_fvs/unit/test_personal_local_search_session.py::_session_fixture` calls `search_contracts._completed_receipt`, but the resolved `test_personal_local_search` module has no `_completed_receipt` attribute (the function is defined in that test module's current checked-in source at line 438, indicating module import identity/path collision). No assigned test body otherwise failed. The packet assigns MCP source and integration test files; the test helper is outside E11's exclusive write paths, so no helper correction was made. This remains the exact blocker to a green combined test run.

## E11-C1 bounded helper import repair

Pre-fix reproduction: running `test_two_personal_local_searches_cross_mcp_boundary_and_shutdown_closes_session` with `PYTHONPATH=src:experiments:.:tests/vip_fvs/unit` failed at `tests/vip_fvs/unit/test_personal_local_search_session.py:131` with `AttributeError` for `_completed_receipt`. Direct import inspection showed the expected file path and function exist, but pytest's module import identity made the name-based sibling import resolve to a module object without that helper. Signature in source is `_completed_receipt(contracts, preview, consent, reservation, observed)`.

With the explicit RUL-196 exclusive lease, updated only the fixture import seam in `tests/vip_fvs/unit/test_personal_local_search_session.py` to load the sibling test helper by its adjacent file path. No validation or production behavior changed; no duplicate helper implementation was added.

Final assigned command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:.:tests/vip_fvs/unit /tmp/vipfin26-e11-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_personal_local_mcp.py
```

Result: `8 passed in 7.56s`. This is generated/model-free local integration evidence only. It does not establish hosted client compatibility, GUI/Bridge behavior, model/provider behavior, or real-media operation.

## E11 register accounting (generated/local only)

| Criterion | Evidence | Boundary |
|---|---|---|
| Ordinary stdio startup with GUI closed | `test_stdio_protocol_exposes_only_bounded_discovery_tools` starts `python -m vip_fvs.mcp_server` over stdio and initializes an MCP client. | Synthetic generated index; no desktop GUI is launched. |
| Admitted generated session | `test_personal_local_mcp.py` exercises a constructed generated Personal Local session and lists/calls its MCP tool. | Synthetic session fixture only. |
| Bounded search | Search schemas assert closed properties and top-k bounds; actual query returns candidates. Personal Local tests perform two bounded calls. | No retrieval quality claim. |
| Attributable details | Search result candidate reference is resolved by `candidate_detail`; profile test verifies reference equality and typed source-time fields. | Session-local transient reference. |
| Refusal | Bad arguments, invalid trust config, identity mismatch and Personal Local budget/refusal paths are exercised in these integration files. | Synthetic authorization/trust fixtures. |
| Clean exit | EOF subprocess test expects exit 0 and empty stdout; invalid startup expects exit 2 and safe stderr marker. | Local process only. |
| No hidden build | Ordinary stdio entrypoint consumes configured manifest/index and has no test-observed implicit index construction; tests prepare synthetic index before launching server. | Static/test-path evidence; no operational launcher inspection. |
| MCP vs Bridge actions | Tool inventory lists discovery tools and asserts preview/play/save/reopen/index/build_index absent. | Name-level capability inventory, no Bridge action execution. |

Deterministic import-seam check loaded the explicit sibling path and observed `_completed_receipt` signature `(contracts, preview, consent, reservation, observed)`. Final focused integration command: 8 passed in 7.57s. No GUI, Bridge action, model/provider, private/real media, or operational launcher was used.
