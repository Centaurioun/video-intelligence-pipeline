# FK/cardinality/discovery-policy certification

- Run: `run-20260912-issue11-cert`
- Lane: `fk-cert`
- Mode: `REVIEW_ONLY`
- Effective model: `gpt-5.6-luna`, reasoning `medium` (Luna Medium)
- Frozen base: `496551c04c2c5fcd64f740f88de28ff3aea1fe7c`
- Branch: `agent/run-20260912-issue11-cert/fk-cert`

## Scope certified

The frozen implementation in `src/gate0/contracts/validator.py` enforces the
typed cross-artifact graph rather than trusting caller-supplied ID lists:

- The artifact set is closed to exactly the 13 registered filenames. A
  missing, unknown, or fourteenth artifact fails before discovery validation.
- Discovery authorization rows own only scalar `policy_decision_id`; embedded
  or copied decision objects are rejected.
- All authorization rows in one candidate must reference one decision ID, and
  that ID must resolve exactly once in the serialized policy-decision payload:
  one decision to many authorization rows is accepted.
- The decision must be `purpose=DISCOVER`, `decision=ALLOW`, and
  `allowed_artifact_types` exactly `("source_manifest",
  `"discovery_authorization")`.
- The decision `revision_scope` must exactly equal the ordered, non-empty
  revision tuple from `source_manifest.json`, including order.
- Expired and revoked decisions fail closed.
- When envelopes are present, both discovery envelopes must carry the same
  scalar decision ID and typed artifact references are resolved against the
  candidate envelope graph.

## Evidence

Direct validator oracle (ephemeral in-memory candidates; no repository files
were changed) produced:

```text
one-revision one-decision-many-auth accepted
multi-revision ordered scope accepted
per-row decisions accepted
unknown FK rejected: discovery policy foreign key must resolve exactly once
ordered scope mismatch rejected: discovery policy revision scope mismatch
expired rejected: discovery policy is expired
revoked rejected: discovery policy is revoked
wrong purpose rejected: discovery policy must be DISCOVER/ALLOW
wrong allowed types rejected: discovery policy allowed artifact types mismatch
embedded duplicate decision rejected: embedded policy decision in discovery authorization
fourteenth artifact rejected: artifact set must contain exactly 13 named files
```

Exact commands and results:

```text
PYTHONPATH=src .venv-gate0/bin/python -m pytest -q
41 passed in 0.08s

PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS
```

## Certification disposition

`PASS` for the requested FK/cardinality/discovery-policy behavior at the
frozen base. No implementation files were edited.

Qualification: the CLI `--foreign-keys` result is explicitly a structural
registry/wiring check; it does not itself invoke `validate_artifact_set`.
Semantic FK/cardinality evidence above comes from direct execution of the
validator plus the 41-test suite. This is an evidence boundary, not a failure
of the frozen validator behavior.

