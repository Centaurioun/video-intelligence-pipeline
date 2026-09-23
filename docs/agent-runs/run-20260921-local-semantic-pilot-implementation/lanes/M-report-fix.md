# Lane M-report-fix

- Status: COMPLETE
- Lane: `M-report-fix`
- Branch: `agent/run-20260921-local-semantic-pilot-implementation/M-report-fix`
- Base SHA: `12bc6ba994253b59159c437ae2fa334b25dd9c3a`
- Effective model/reasoning: `gpt-5.6-luna / medium`

## Scope and result

Updated `src/vip_fvs/pilot_report.py` to provide the approved bounded local/synthetic
report envelope. `build_pilot_report` now accepts run/source/generation identity,
raw observations, measurements, and an explicit synthetic flag; it retains raw
observations, computes the denominator from observed rows only, preserves null
measurements as `NOT_OBSERVED`, emits the five approved evidence classes, and adds
the `SYNTHETIC_PLUMBING_ONLY` label plus explicit non-claims. No gate decision,
promotion decision, model/media/network execution, or quality metric is emitted.

The returned mapping also preserves the prior typed `Observation`/`PilotReport`
surface (`quality`, `performance`, `to_dict`, and `to_json`) for compatibility.

## Verification

- `PYTHONPATH=src python3 -m compileall -q src/vip_fvs/pilot_report.py` — PASS
- Manual local construction asserted observed count/denominator and null
  measurement `NOT_OBSERVED` handling — PASS
- `pytest` unavailable in lane runtime (`python3 -m pytest`: module not found).

## Changed paths

- `src/vip_fvs/pilot_report.py`
- `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/M-report-fix.md`

## Verdict

`INTEGRATION_CANDIDATE` — parent should verify against the full suite and integrate
the lane commit at `HEAD`.
