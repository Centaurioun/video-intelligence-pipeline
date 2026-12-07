# P4-POINT 094E execution ledger

## Candidate binding

All final regression groups below were run against the production source tree at commit `397bd6c98fb7f0ba663c76d55555e02ade652c9a`, tree `207ff377cd7d712ef4cd406f4fe1cac68fd28cbe`. The candidate includes the signed implementation commit `f9748ac9` and a signed reconciliation merge containing engineering base `19b155a48a5875152f78c4403a4538cc3ac60b18`. `git verify-commit` succeeded for both signed commits. Frozen AC94 test blob: `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`.

## Passing final-candidate verification groups

1. **AC94 + F94:** cached uv-managed CPython 3.13.18; pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, MCP 2.3.0, mcp-types 2.3.0, Pydantic 2.14.4. Command:

   `PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_reference_interfaces_supplementary.py`

   Result: **31 passed, exit 0** (`ac94_f94_py313_mcp23.log`, `.exit`). MCP matches the repository pin; complete lock parity is not established. The earlier uv environment population/install event was disclosed; no further resolver or package operation occurred. Registry egress was not logged and remains `NOT_OBSERVED`.

2. **CLI/MCP/Bridge and text/hybrid/video/visual compatibility:** same cached CPython 3.13.18 environment. Command:

   `PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/unit/test_mcp_tools.py tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_bridge_discovery.py tests/vip_fvs/integration/test_mcp_shared_parity.py -k 'not persistent_process_uses_shared_discovery_and_invalidates_refs_on_restart'`

   Result: **36 passed, 1 deselected, exit 0** (`compat_py313_mcp23.log`, `.exit`). The deselected persistent subprocess test was run separately below.

3. **P1/P2 core contract regressions:** qualification CPython 3.14.9 environment (pytest 9.2.0, NumPy 2.5.5, Pillow 13.0.0, MCP 1.30.0, no mcp-types, Pydantic 2.14.4). These tests do not use MCP server APIs. Command:

   `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest -q tests/vip_fvs/unit/test_image_reference_retrieval.py tests/vip_fvs/unit/test_semantic_index.py tests/vip_fvs/unit/test_point_metadata_snapshot.py tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_hybrid_retrieval.py`

   Result: **40 passed, exit 0** (`p1_p2_py314.log`, `.exit`).

4. **Persistent Bridge subprocess:** qualification CPython 3.14.9, where NumPy 2.5.5 is installed. Command:

   `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest -q tests/vip_fvs/integration/test_bridge_discovery.py::test_persistent_process_uses_shared_discovery_and_invalidates_refs_on_restart`

   Result: **1 passed, exit 0** (`bridge_py314.log`, `.exit`).

These passing groups total 108 distinct passing tests across their stated environments; they do not claim one unified, lock-synchronized environment.

## Retained environment diagnostics

- Qualification interpreter: CPython 3.14.9, pytest 9.2.0, NumPy 2.5.5, Pillow 13.0.0, MCP 1.30.0, `mcp-types` absent, Pydantic 2.14.4. Repository lock declares MCP 2.3.0, mcp-types 2.3.0 and Pydantic 2.14.4. No packages were installed or upgraded.
- Qualification AC94+F94 run: **28 passed, 3 failed, exit 1**. The failures are MCP SDK 1.30 API mismatches (`Tool.input_schema` is absent and `Server.__init__` rejects `on_list_tools`); full output is in `ac94_f94_py314_incompatible.log.gz`.
- Qualification compatibility run: **64 passed, 6 subtests passed, 3 failed, exit 1**. Failures are MCP 1.30 stdio startup/API incompatibilities; full output is in `compat_py314_incompatible.log.gz`.
- The cached CPython 3.13.18 parent sees NumPy 2.5.5 through its uv package archive. The existing Bridge test launcher explicitly replaces child `PYTHONPATH` with `<repo>/src:<repo>/experiments`, so the child cannot see the cached archive. Reproducing the exact Bridge test in that environment yielded **1 failed, exit 1**, with child `ModuleNotFoundError: No module named 'numpy'` in `bridge_py313_missing_numpy.log.gz`. The same exact test passed in the existing Python 3.14.9 qualification environment, without source/test edits or installations.
- Prior uv package population reported 34 packages installed in 41 ms with no package download lines; cached wheels were present. Registry metadata egress was not instrumented. Lock file `requirements/vip04-mcp.lock` SHA-256: `f2fe9da2cb86c87b1efa610d5f088bcb50e5fc2ee975a2f4c6fefb8578bd53ef`. Full lock parity: `NOT_ESTABLISHED`; earlier network egress: `NOT_OBSERVED`; MCP 1.30 compatibility: `NOT_QUALIFIED`.

## Trust-boundary and provenance review

The CLI request parser accepts only `--reference-id` and `--top-k`. Trusted startup configuration is transported by `VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON`; this is operator-process configuration, not authentication, and does not protect against a caller who controls the entire process environment. MCP and Bridge callers cannot select or mutate their startup image configuration through retrieval arguments. The configuration loader uses bounded no-follow file reading, rejects duplicate keys and invalid schema/shape, requires `SYNTHETIC_ONLY`, recomputes the registry commitment, binds the P1 Point snapshot, expected attestation and runtime profile, and passes those trusted bindings into P2. P2 performs admission/commitment checks when invoked. Missing/disabled configuration leaves the capability unavailable; tests exercise missing CLI configuration, disabled Bridge capability, invalid attestation refusal, successful result serialization, and one P2 call.

Session history preserves full candidate Point identity and source-native PTS/rational timebase; both timebase naming pairs derive from the same P2 fields. `rrf_score: null` is explicit and `original_query: null` denotes absence, not observed query text. Visual-evidence identity matching remains strict.

No P2 acceptance changes, P5 qualification, provider/model calls, protected archive access, production media execution, canonical-main integration or Gate promotion occurred.
