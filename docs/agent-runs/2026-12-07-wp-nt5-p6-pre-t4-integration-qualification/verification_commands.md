# Task 080 Verification Commands

- **Baseline Collection:** `185 tests collected` (`exit 0`)
- **T1 RED:** `test_eval_contracts.py` -> `exit 1` (`F76-01` reproduced)
- **T2 RED:** `test_eval_partitions.py` -> `exit 1` (`F78-01`, `F78-03` reproduced)
- **T3 RED:** `test_eval_metrics.py` -> `exit 1` (`F80-01`, `F80-02` reproduced)
- **Focused Unit GREEN (`test_eval_contracts.py` + `test_eval_partitions.py` + `test_eval_metrics.py`):** `141 passed in 0.12s` (`exit 0`)
- **Integration (`test_eval_p6_contract_integration.py`):** `2 passed` (`exit 0`)
- **Full Regression:** `194 passed in 0.15s` (`exit 0`)
