# Task 076 Verification Commands

- **Baseline Collection:**
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_visual_rag_contracts.py tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_split_labels.py --collect-only -q` -> `exit 0` (`95 tests collected`)
- **Focused RED:**
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py -v` -> `exit 2` (`ModuleNotFoundError: No module named 'vip_fvs.eval_partitions'`)
- **Focused GREEN:**
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py -v` -> `exit 0` (`49 passed`)
- **Full Regression Collection & Execution:**
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_visual_rag_contracts.py tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_split_labels.py -v` -> `exit 0` (`144 passed in 0.13s`)
