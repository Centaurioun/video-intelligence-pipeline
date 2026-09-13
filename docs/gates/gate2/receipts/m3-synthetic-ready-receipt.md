# Gate-2 M3_SYNTHETIC_READY receipt

**`CERTIFIED_CANDIDATE_SHA`:** `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
**`APPROVED_DESIGN_BLOB_SHA`:** `0fee9ae94c1640e665edd98ac11305838fd099ec`
**`SHARED_CONTRACT_BLOB`:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

| Criterion | Derived evidence key | What actually decides it |
| --- | --- | --- |
| `M3-1` | `two_runs_identical` | two synthetic runs agree on all six identity surfaces with `N = 2` least |
| `M3-2` | `clean_negative_exercised` | a real synthetic run returns `BR-1 NO_DEFICIT_OBSERVED` (exercised, not declared) |
| `M3-3` | `conservation_fail_closed` | a ledger violating target conservation is detected |
| `M3-4` | `class_discrimination_complete` | the deficit class is **derived from the signals** by `decision.classify_signals`; every `C1`–`C7` case derives to its declared class and its false-suggestion set derives to a different one |
| `M3-5` | `dispositions_adoption_false` | nine mechanism rows, every `adoption` false |
| `M3-6` | `bounds_numeric_non_placeholder` | every experiment-local bound is numeric and labelled `SYNTHETIC_PROTOCOL_TEST` |
| `M3-7` | `scope_receipt_present` | the scope receipt states the required boundaries |
| `M3-8` | `no_forbidden_claim` | no forbidden production claim in the Gate-2 protocol and report artifacts |

**Distinction preserved:** this receipt names the **certified candidate** revision. `CERTIFIED_CANDIDATE_SHA` is the code revision that produced the verified
evidence. Any later documentation-only or bookkeeping commit has a different SHA and does not claim
that verification ran there. If a later commit changes implementation, tests, schemas, config or
verification behaviour, this receipt is stale and is re-issued.

**Maturity claim:** `M3_SYNTHETIC_READY` only. The reliability/scale deficit remains `NOT_OBSERVED`;
no mechanism is justified; `M4` is not claimed.
