# 096A verification inventory

All commands ran from the published 096A source candidate `cb1df19182c1e1ff18697dadd548ccae33cf008b` except the explicit RED baseline, which used source files archived from parent `e7c600a0cdc9fd49a8f54c1cd21e6fe8d6e27a12`. Python 3.13 commands used the existing cached Python 3.13.18 / MCP 2.3.0 environment; Python 3.14 commands used the existing VIP qualification environment. No dependency installation or test-network access occurred.

## 096A RED and GREEN

RED baseline command:

```sh
PYTHONPATH=/tmp/vip096a-red.Y3bcZZ/archive/src:src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_p4_ruling_096_coexistence.py
```

Exit 1; **8 failed, 2 passed** against the archived e7 production source. Byte-preserved compressed raw output: `096a-baseline-red.txt.gz`; exit record: `096a-baseline-red.exit`.

GREEN command:

```sh
PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_p4_ruling_096_coexistence.py
```

Exit 0; **10 passed**. Raw output: `096a-coexistence-green.txt.gz`; exit record: `096a-coexistence-green.exit`.

## Visual-interface harness closure

SDK field confirmation command:

```sh
PYTHONPATH=/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -c 'import mcp.types as t; print("CallToolResult:", tuple(t.CallToolResult.model_fields)); print("ImageContent:", tuple(t.ImageContent.model_fields)); print("is_error default:", t.CallToolResult.model_fields["is_error"].default); print("mime_type default:", t.ImageContent.model_fields["mime_type"].default)'
```

Observed `CallToolResult` fields include `is_error`; `ImageContent` fields include `mime_type`.

Before correction:

```sh
PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_visual_rag_interfaces.py
```

Exit 1; **3 passed, 2 failed**. Byte-preserved compressed raw output: `visual-interfaces-red.txt.gz`; exit record: `visual-interfaces-red.exit`.

After test-only attribute correction (`isError` → `is_error`, `mimeType` → `mime_type`): same complete command, no exclusions. Exit 0; **5 passed**. Raw output: `visual-interfaces-green.txt.gz`; exit record: `visual-interfaces-green.exit`.

## Reused 096A regression inventory

| Group | Exact command tail | Result | Exit |
|---|---|---:|---:|
| AC94/F94 | `-m pytest -q tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_reference_interfaces_supplementary.py` (cached Python 3.13.18) | 31 passed | 0 |
| CLI/MCP/Bridge text, hybrid, video compatibility | `-m pytest -q tests/vip_fvs/unit/test_mcp_tools.py tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_bridge_discovery.py tests/vip_fvs/integration/test_mcp_shared_parity.py -k 'not persistent_process_uses_shared_discovery_and_invalidates_refs_on_restart'` (cached Python 3.13.18) | 36 passed, 1 deselected | 0 |
| F95 | `-m pytest -q tests/vip_fvs/integration/test_p4_ruling_095_regressions.py` (cached Python 3.13.18) | 10 passed | 0 |
| P1/P2 contract | `-m pytest -q tests/vip_fvs/integration/test_reference_consumption_integration.py tests/vip_fvs/unit/test_image_reference_retrieval.py` (existing Python 3.14.9 qualification environment) | 58 passed | 0 |
| Bridge subprocess | `-m pytest -q tests/vip_fvs/integration/test_bridge_discovery.py` (existing Python 3.14.9 qualification environment) | 1 passed | 0 |
| Visual evidence units | `-m pytest -q tests/vip_fvs/unit/test_visual_rag_contracts.py tests/vip_fvs/unit/test_visual_rag_grounding.py tests/vip_fvs/unit/test_visual_rag_evidence.py` (cached Python 3.13.18) | 11 passed | 0 |

The full command strings for the first five inventory groups are retained in `docs/agent-runs/2026-12-07-wp-nt5-p4-point-094e/execution_ledger.md` and `docs/agent-runs/2026-12-07-wp-nt5-p4-corrective-095/evidence/final-rerun.txt`. Current-candidate observed summaries and exit codes above are from the 096A execution session. The 096A source did not change after those executions; this 097A closure changes only visual-interface test field access and adds evidence files.

## Workspace, publication and immutability

- `scripts/verify-workspace.sh --feature-worktree --expected-head cb1df19182c1e1ff18697dadd548ccae33cf008b`: exit 0; one external reference-pack source/map check skipped / `NOT_OBSERVED`; high-confidence secret scan found no tracked-file matches; development source authorization `DISABLED_BY_OWNER`.
- `git diff --check`: exit 0 before the signed 096A commit.
- Signed 096A candidate `cb1df19182c1e1ff18697dadd548ccae33cf008b` verified with `git verify-commit`; published by normal fast-forward to `codex/vip07-p4-point-094`.
- At 096A publication, local HEAD and remote candidate were `cb1df19182c1e1ff18697dadd548ccae33cf008b`; canonical main remained `92788977033515770c58444592dbcc65fde31ae6`; established Antigravity branch remained `19b155a48a5875152f78c4403a4538cc3ac60b18`.
