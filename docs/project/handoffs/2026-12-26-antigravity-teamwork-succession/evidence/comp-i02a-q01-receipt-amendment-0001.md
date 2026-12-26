# COMP-I02A Q01 receipt amendment 0001

**Original receipt:** `comp-i02a-q01-receipt-0001.md`  
**Independent re-review:** native thread `01a2b2ba-c6fe-7693-9c28-9f8c58138cbe` returned `NEEDS_CORRECTION`  
**Correction:** distinguish the Controller-recorded command from the pytest stdout capture.

The original receipt contains the command text recorded by the Controller from the execution tool invocation, including RUL-013's GNU timeout wrapper. The file `q01-run-0001.stdout.txt` preserves the observed pytest stdout/stderr plus the subsequent zsh `status` diagnostic; it does not include the command itself or wrapper invocation evidence. Therefore the word “exact” describes the command recorded in the receipt, not an independently preserved execution trace. Independent review could verify the candidate and result, but could not prove which command was actually invoked from the output file alone. No shell audit record was retained.

The pytest result remains an import/dependency collection failure: `ModuleNotFoundError: persistent_local_index`; 0 collected, 0 passed, 0 failed test cases, 1 collection error, exit 1, and one attempt consumed. No retry is authorized under Q01. This amendment does not alter the observed result, candidate identity, or attempt count.
