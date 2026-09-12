# Issue 11 recertification — schema lane

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11-recert` / `schema` |
| Branch/worktree | `agent/run-20260912-issue11-recert/schema` / `.worktrees/issue11-recert/schema` |
| Frozen base | `ec6dafdc23ccc6bf131104f0fee8725fdb300505` |
| Effective model | VERIFIED `gpt-5.6-luna` / `medium` |
| Mode | `REVIEW_ONLY`; memo-only write scope |

## Scope and verdict

`BLOCKED`: the executable JSON schemas and registry metadata are consistent
for 12 owners, but `gate_decision.md` is inconsistent. The registry declares
only `run_id`, `metrics_digest`, and `gate_decision`; the Markdown schema's
closed logical record declares nine required fields:
`run_id`, `benchmark_status`, `gate_decision`, `stop_reason`,
`metrics_digest`, `threshold_digest`, `authority`, `reviewers`, and
`decided_at`. No shared schema or registry file was modified in this review
lane.

## Deterministic consistency evidence

An inline check loaded all 13 registry owners, resolved JSON payload/event/
metric required sets from their executable schemas, and parsed the exact
logical field list from the Markdown schema. Result:

```text
registry_required_fields: FAIL (13 owners)
PASS source_manifest.json
PASS discovery_authorizations.jsonl
PASS policy_decisions.jsonl
PASS split_manifest.json
PASS queries.jsonl
PASS gold_events.jsonl
PASS window_judgments.jsonl
PASS window_sample_manifest.jsonl
PASS run_manifest.json
PASS ranked_candidates.jsonl
PASS runtime_and_failure_ledger.json
PASS metrics.json
FAIL gate_decision.md
MISMATCH gate_decision.md registry=['run_id', 'metrics_digest', 'gate_decision'] schema=['run_id', 'benchmark_status', 'gate_decision', 'stop_reason', 'metrics_digest', 'threshold_digest', 'authority', 'reviewers', 'decided_at']
```

The remaining checks passed from the frozen base:

```text
PYTHONPATH=src ./.venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_identity.py \
  tests/gate0/unit/test_canonical_json.py \
  tests/gate0/unit/test_schemas.py -q
35 passed in 0.05s

PYTHONPATH=src ./.venv-gate0/bin/python scripts/verify-gate0.py \
  --schemas --foreign-keys --artifact-count=13
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS
```

## Required disposition

The main integrator should reconcile `registry.json`'s
`required_payload_fields["gate_decision.md"]` with the nine-field Markdown
logical record, then rerun this consistency check and the focused suite.

## Changed paths

Only this lane memo was added. The pre-existing ignored `.venv-gate0` remains
untouched.
