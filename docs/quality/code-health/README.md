# VIP Code Health portfolio

This directory contains immutable, scan-specific CodeScene evidence and the
single-writer triage backlog. Scores are maintainability signals, not runtime
measurements, test results, security findings, or authorization to edit code.

## Evidence

- `snapshots/8440649-96e14fd6.json` preserves six historical target scores from
  analysis 8440649. The values were relayed from an earlier owner-supplied
  Brave review and are not a fresh scan of current `main`.
- `snapshots/pr295-ce78d713.json` preserves four scores from PR #295's
  four-file CodeScene delta. It is not comparable as a trend with the historical
  full-scope selection.
- `backlog.json` is a triage view, not score history. Snapshot files remain
  unchanged; Git history records backlog decisions.

`NOT_OBSERVED` means the source did not establish a value. Do not fill it with
an estimate. Comparisons require matching scan kind, declared scope and file
coverage. Priority bands only queue assessment; severity and work admission
require separate evidence about impact, defects, tests and ownership.

## Querying

Codex or ChatGPT can read the JSON snapshots and backlog directly from the
repository. Use `validate_snapshot` and `classify_scope` in
`scripts/vip_controller/code_health_portfolio.py` before relying on a snapshot
or score comparison. Only the quality portfolio owner may apply a backlog
proposal against its current base SHA.

## Limitations

- Historical analysis 8440649 is represented by six official selected targets,
  not a complete export; its source was documented as an owner-relayed Brave
  observation, not independently reproduced here.
- PR #295 analysis 8460374 is a four-file new-code delta. Its timestamp is
  `NOT_OBSERVED`, and its scope differs from the older historical record.
- No new CodeScene scan, runtime profile, test-coverage measurement, current
  path ownership, or product-impact assessment is included.
