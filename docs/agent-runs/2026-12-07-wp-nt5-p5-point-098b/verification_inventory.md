# P5 Verification Inventory

## Expanded formal qualification

- Environment: cached CPython 3.13.18; pytest/NumPy/Pillow from the existing uv archive; MCP 2.3.0 and `mcp_types` 2.3.0 from the same cache. No install, resolver or network operation occurred.
- Command:
  `PYTHONPATH=src:experiments:.:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_reference_e2e_qualification.py`
- Result: **15 passed in 0.38s**, exit `0`; stdout and exit: `formal_focused.log`, `formal_focused.exit`.
- Frozen node list: `collected_test_inventory.txt` (15 tests collected, exit 0).

## Exact adjacent regressions

- Command:
  `PYTHONPATH=src:experiments:.:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/unit/test_image_reference_retrieval.py tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_reference_interfaces_supplementary.py tests/vip_fvs/integration/test_p4_ruling_095_regressions.py`
- Result: **71 passed in 1.58s**, exit `0`; stdout and exit: `p2_p4_regressions.log`, `p2_p4_regressions.exit`.
- `git diff --check`: exit `0`.

## Coverage and authoring history

- Initial 10-node pass: **pilot coverage only**, 10 passed/exit 0. Retained in `pilot_ac98_initial.log`, `.exit`; it was not complete enough for formal acceptance.
- PATH invocation: shell could not find `pytest` (exit `127`); no tests ran.
- Python 3.14.9 with installed MCP 1.30 produced test-fixture setup errors and later exposed an API version mismatch: the repository MCP server requires the MCP 2.3 `Server(on_list_tools=...)` API. No production defect was inferred from that environment. Exact iteration counts are recorded in the former pre-expansion inventory; the final matching MCP 2.3 run used the cached CPython 3.13.18 environment.
- Expanded formal iteration 01: **13 passed, 2 failed**, exit `1`; the failures were a misplaced test assertion and expected public `ValueError` being asserted as `PermissionError`. Raw output and exit are retained in `formal_iteration_01.log`, `.exit`.
- Expanded formal iteration 02: **14 passed, 1 failed**, exit `1`; a second misplaced assertion remained. Raw output and exit are retained in `formal_iteration_02.log`, `.exit`.
- These failures were test authoring issues, not production RED evidence. No intentional failure was manufactured; no production change was made.
