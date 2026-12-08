# VIP07-P6-TASK4-R119 Receipt

- **Run/lane:** `VIP07-P6-TASK4-R119`
- **Authority:** Architect Ruling 133 lane grant; Ruling 119 execution addendum, §4.3–4.4.
- **Base:** `974a0e3f06926d7d4287226c8a45304b8d3e1a56` (tree `467262446160fedacd8cb9b7430c3de589e1cb2c`)
- **Parent candidate:** `5abd46af249a80af43d82c509a43e8f2dc2cb670` (tree `01f05dd42d5b685fafbe4638df52d937287b33dc`)
- **Branch:** `codex/vip07-p6-task4-metrics-r119`
- **Write scope:** `src/vip_fvs/eval_metrics.py`, `tests/vip_fvs/unit/test_eval_metrics.py`, and this receipt only.

## Changes and traceability

- Added versioned evidence-qualified metric input `vip.eval.metric_input.v3` and immutable `RankPrefixSupport`. The support receipt records emitted candidates, complete prefix length, eligible-universe digest, and exhaustion verification. V3 input commitments bind both support and eligible universe.
- Added per-cutoff typed support reasons and kept emitted candidate count separate from unique mapped movement count. Failed and unexecuted results remain `NOT_OBSERVED` even when candidate and support fields are attached.
- Preserved the existing v2 synthetic behavior, including the historical empty `SUCCESS` result.
- Implements the Ruling 119 §4.3 T3.4 dependency slice: route result/support and independent cutoff availability. D103's T2 partition/crosswalk output is treated as an upstream dependency; this lane does not change or requalify T2. The exact T2 receipt records the partition/crosswalk ownership and open integration hold.
- Ruling 119 §4.4's serialized 4 → 5 → 6 order is respected: this lane implements Task 4 only. Aggregate/report integrity (Task 5), paired/bootstrap authority (Task 6), runner/integration work, P6 integration and T4 remain outside this receipt.

## Result/status/cutoff matrix

| Case | Evidence | Cutoff result |
|---|---|---|
| Legacy v2 empty `SUCCESS` | Historical synthetic schema | Observed zero retained |
| Evidence-qualified empty `SUCCESS` | No complete prefix or exhaustion | `NOT_OBSERVED` |
| `SUCCESS` with complete prefix P | P ≥ K | K independently supported |
| Short `SUCCESS_EXHAUSTED` | Receipt binds the committed eligible-universe digest | K supported despite fewer than K emitted candidates |
| `SUCCESS_EXHAUSTED` status only | No valid exhaustion receipt | `NOT_OBSERVED` |
| `SUCCESS_TRUNCATED` | Proven prefix P ≥ K | K supported |
| `SUCCESS_TRUNCATED` | P < K, including P=0 | K `NOT_OBSERVED`; supported smaller cutoffs remain observed |

`FAILED` and `UNEXECUTED` override attached candidates, prefix, or exhaustion evidence and leave every metric cutoff unavailable. Exhaustive Recall@K still requires complete eligible-gallery judgments and a known positive denominator; full search exhaustion is unnecessary when the prefix covers K.

## RED/GREEN verification

- Environment: preexisting cached `/Users/yusuf/.codex/envs/pr258-final-py314/bin/python`, Python 3.14.9, pytest 8.3.3, NumPy 2.5.4; `PYTHONPATH=src:experiments`. No installation, synchronization, or network activity.
- Initial command without the repository `PYTHONPATH` failed collection with `ModuleNotFoundError: vip_fvs`; this was environment setup, not behavioral RED.
- **Behavioral RED:** before source edits, the accepted Task 4 selector collected and ran 9 new tests; all 9 failed because `RankPrefixSupport` and evidence-qualified result fields were absent. The selector also included the reserved Task 5/6 filter terms, for which no tests were present in this owning file.
- **Focused GREEN:** the same accepted selector after implementation — 10 passed, 29 deselected.
- **Owning unit suite:** `PYTHONPATH=src:experiments /Users/yusuf/.codex/envs/pr258-final-py314/bin/python -m pytest -q tests/vip_fvs/unit/test_eval_metrics.py` — 39 passed.
- `git diff --check` — passed.

These are synthetic contract/control-flow results only. They do not qualify retrieval routes, ranking quality, human relevance, real data, production readiness, P6 integration, or any Gate.

## Open items

- No new Problem ID or blocker identified within Task 4 scope.
- P6 integration remains **HELD** and T4 remains **NOT ACTIVATED**. Tasks 5–6 and all later integration remain serialized downstream work.
