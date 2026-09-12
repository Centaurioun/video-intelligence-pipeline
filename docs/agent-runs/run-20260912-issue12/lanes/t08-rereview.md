# T08 scoped fix rereview

run_id=run-20260912-issue12  
lane_id=t08-rereview  
model=gpt-5.6-luna  
reasoning_effort=medium  
review_mode=SCOPED_FINAL_FIX_REVIEW  
write_mode=REVIEW_ONLY  
base_sha=7c03ac7  
fix_head=ed7e3138021f67d52b69dab1822a4c894f85b14b  
review_range=7c03ac7..ed7e313  

## Scope and evidence

Reviewed only the T08 fix range and its changed evaluation/report tests and
lane evidence. The fix does address the requested validation paths for
recomputed input/blinding digests, final reviewer status, six-query positive
family cardinality, aggregate target coverage conservation, rank-at-most-10
candidate filtering, query/window/arm/revision joins, half-open interval
intersection, required primary metrics, run-owner binding, policy binding,
and repeatability/decision precedence states.

Observed commands:

- `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json` — `ok: true`; clean linked worktree at the requested fix head. The lane-local skill path is absent in the isolated worktree, so the canonical repository path was used for this read-only preflight.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_metrics_decision.py -q` — `6 passed`.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` — `73 passed`.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q` — `108 passed`.
- `git diff --check 7c03ac7..ed7e313` — no whitespace errors.

## Findings

### 🔴 Blocker — missing family metrics can still produce `PASS`

`src/gate0/stages/report.py:decide_gate` requires only the three primary
metrics in `REQUIRED_METRICS`. It then computes:

```python
families = all(metric.numerator >= t["family_num"]
               for key, metric in result.metrics.items()
               if key.startswith("family_hit_at_10.semantic."))
```

When all semantic family metrics are absent, `all(...)` is true. Therefore a
result containing only `hit_at_10.metadata`, `hit_at_10.semantic`, and
`paired_lift.semantic_minus_metadata` can return `PASS` at 20/24 and 5/24.
That violates the T08 contract that the gate decision reads every frozen
positive family metric and makes incomplete evaluation data appear valid.
The following direct probe at the reviewed head prints `PASS`:

```python
from gate0.evaluation import EvaluationResult, Metric
from gate0.stages.report import decide_gate
kw = dict(population_id="evaluation_positive_24", benchmark_status="VALID",
          validity="VALID", query_version_digest="q", gold_version_digest="g",
          judgment_version_digest="j", ranking_digest="r", baseline_digest="b",
          calculation_version="v")
metrics = {
    "hit_at_10.semantic": Metric("hit_at_10.semantic", 20, 24, **kw),
    "hit_at_10.metadata": Metric("hit_at_10.metadata", 20, 24, **kw),
    "paired_lift.semantic_minus_metadata": Metric(
        "paired_lift.semantic_minus_metadata", 5, 24, **kw),
}
print(decide_gate(EvaluationResult(metrics, "j", "VALID", {}),
                  validity="VALID", policy_status="ALLOW", repeat_status="EQUAL"))
```

**Required disposition:** require all four semantic family metric IDs before
the family threshold check (and ensure the negative path is covered by the
T08 test). This is a protocol-validity/decision-integrity blocker, not a
quality-threshold miss.

### 🟡 Spec gap — uncertainty/mapping requirements are not represented by the
optional typed join

The new `_intersects` join checks only direct `window_id` equality or raw
`start`/`end` overlap. The implementation-spec contract requires the typed
candidate interval under the declared mapping and expansion of the grade-2
gold interval by its exact uncertainty before half-open intersection; missing
mapping/origin/time-base/uncertainty conversion is `INVALID_PROTOCOL`, not a
zero hit. The reviewed optional path has no uncertainty or mapping fields and
silently yields zero on absent/malformed interval data. This remains relevant
to the previously requested typed top-10/interval verification and should not
be treated as complete runtime contract coverage until the typed mapping seam
is wired or the unsupported state is explicitly surfaced.

## Verdict

`T08_REREVIEW_NEEDS_WORK`: the requested fix range has no new test regressions,
but the family-metric omission permits an invalid incomplete result to PASS.
The uncertainty/mapping issue is additionally recorded as a contract gap for
the typed gold join. No production files were modified in this review lane.
