# Gate-2 M3_SYNTHETIC_READY receipt

**Design authority blob:** `APPROVED_DESIGN_BLOB_SHA` = `0fee9ae94c1640e665edd98ac11305838fd099ec`
**Shared contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

| Criterion | Derived evidence key |
| --- | --- |
| `M3-1` | `two_runs_identical` |
| `M3-2` | `clean_negative_exercised` (a real run returns `BR-1`) |
| `M3-3` | `conservation_fail_closed` |
| `M3-4` | `class_discrimination_complete` (`C1`–`C7`, positive and false-suggestion) |
| `M3-5` | `dispositions_adoption_false` |
| `M3-6` | `bounds_numeric_non_placeholder` |
| `M3-7` | `scope_receipt_present` |
| `M3-8` | `no_forbidden_claim` |

**Distinction preserved:** this receipt records the **certified candidate** code revision that
produced the evidence. Any later documentation or bookkeeping commit has a different SHA and does
not claim that verification ran there.

**Maturity claim:** `M3_SYNTHETIC_READY` only. The reliability/scale deficit remains `NOT_OBSERVED`;
no mechanism is justified; `M4` is not claimed.
