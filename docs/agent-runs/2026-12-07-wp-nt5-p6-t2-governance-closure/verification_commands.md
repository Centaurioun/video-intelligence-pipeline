# Task 077 Verification Commands

- **Baseline Collection:** `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest ... --collect-only -q` -> `exit 0` (`144 tests collected`)
- **Behavior-Specific RED (on unchanged Task 076):** `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py -v` -> `exit 1` (`5 failed, 49 passed in 0.13s`)
- **Focused GREEN:** `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py -v` -> `exit 0` (`63 passed`)
- **Full Regression:** `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_visual_rag_contracts.py tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_split_labels.py -v` -> `exit 0` (`158 passed in 0.14s`)
