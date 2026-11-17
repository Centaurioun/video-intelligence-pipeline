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
- `snapshots/8461996-4c69c388.json` records the GitHub check-run summary for
  PR #297's delta. It contains the two reported file scores and rule groups;
  the full CodeScene result JSON was not available through the connected account.
- `snapshots/8462917-4b566c3e.json` records a later GitHub check-run summary for
  PR #297 at exact head `4b566c3e80953d22ea8c79d7256abc714f3d2bca`. It reports
  three files and the gates that failed; the full CodeScene result JSON was not
  available through the connected account.
- `snapshots/8463065-ffbacddf.json` records the next GitHub check-run summary
  for PR #297 at exact head `ffbacddf139bac1d937c4848edaf7a45d23be079`. It
  reports the same three files, scores, and rule groups as analysis 8462917;
  this repeated evidence does not create duplicate triage findings. The full
  CodeScene result JSON was not available through the connected account.
- `snapshots/8463858-0797934ef.json` records the PR #297 CodeScene failure at
  exact head `0797934efaab8649c17c841be62e0d45f6b5405d`. It reports the same
  three paths and rule groups already represented in the backlog; its
  `codex_registry_hook.py` score differs from analysis 8463065. The scan does
  not establish matching project, configuration, baseline, or delta-base
  identities, so it supports neither a score trend nor new triage findings.
- `snapshots/8463959-48f673a8.json` records the PR #297 CodeScene failure at
  exact head `48f673a80dd70e6fbaf7de2b6487fedcf1066b7d`. It reports the same
  three paths and adds Brain Method and Large Method findings for registry
  reconciliation. Project, configuration, baseline, and delta-base identities
  are `NOT_OBSERVED`; it is not a score trend. A behavior-preserving extraction
  was then reviewed READY at a later source head.
- `backlog.json` is a triage view, not score history. Snapshot files remain
  unchanged; Git history records backlog decisions.

`NOT_OBSERVED` means the source did not establish a value. Do not fill it with
an estimate. Score comparisons require matching scan kind, exact scanned branch
and commit, declared scope and file coverage, plus matching CodeScene project,
configuration and baseline identities. The preserved scans do not establish
those identities, so they are not score-comparable. Priority bands only queue
assessment; severity and work admission require separate evidence about impact,
defects, tests and ownership.

## Querying

Codex or ChatGPT can read the JSON snapshots and backlog directly from the
repository. Use `validate_snapshot` and `classify_scope` in
`scripts/vip_controller/code_health_portfolio.py` before relying on a snapshot
or score comparison. `apply_backlog_proposal` is a pure deterministic merge
helper. Its expected-base and writer arguments are caller assertions; it does
not provide a lock, lease, or compare-and-swap guarantee. Backlog writes must
be admitted by the shared H0 scheduler with
`docs/quality/code-health/backlog.json` as an exclusively owned path, then
published through the serialized H0 integration route. The quality disposition
values are `DISCOVERY_READY`, `REFRACTOR_CANDIDATE`, `WRITE_READY`,
`BLOCKED_OWNERSHIP`, `PARKED`, and `ACCEPTED`; only `WRITE_READY` tasks can
enter the scheduler's existing exclusive-path admission transition. This
adapter does not authenticate a caller or persist scheduler state.

## Limitations

- Historical analysis 8440649 is represented by six official selected targets,
  not a complete export; its source was documented as an owner-relayed Brave
  observation, not independently reproduced here.
- PR #295 analysis 8460374 is a four-file new-code delta. Its timestamp is
  `NOT_OBSERVED`, and its scope differs from the older historical record.
- PR #297 analysis 8461996 is a two-file PR delta from the GitHub check summary.
  Its CodeScene project, configuration, and baseline identities are
  `NOT_OBSERVED`, so it is not comparable with the preserved scans.
- PR #297 analysis 8462917 is a three-file PR delta at a later exact head. Its
  project, configuration, and baseline identities are `NOT_OBSERVED`; the
  reported Code Health values are not a trend comparison with analysis 8461996.
- PR #297 analysis 8463065 is a three-file delta at a later exact head with the
  same reported files, scores, and rule groups as 8462917. Its project,
  configuration, and baseline identities are `NOT_OBSERVED`; it repeats that
  evidence and does not establish a score trend or a new defect.
- PR #297 analysis 8463858 is a three-file delta at exact head
  `0797934efaab8649c17c841be62e0d45f6b5405d`. The paths and rule groups match
  earlier PR #297 scans, while the `codex_registry_hook.py` score is 7.54.
  Project, configuration, baseline, and delta-base identities are
  `NOT_OBSERVED`; the changed score does not establish a trend or authorize a
  refactor.
- PR #297 analysis 8463959 is a three-file delta at exact head
  `48f673a80dd70e6fbaf7de2b6487fedcf1066b7d`. It identified Brain Method and
  Large Method findings in registry reconciliation. A two-helper,
  behavior-preserving extraction retained the surrounding single transaction;
  its exact-head independent review reported READY and the full controller
  suite passed 106 tests. The scan's project, configuration, baseline, and
  delta-base identities remain `NOT_OBSERVED`, and its scores are not a trend.
- No runtime profile, test-coverage measurement, current path ownership, or
  product-impact assessment is included.
