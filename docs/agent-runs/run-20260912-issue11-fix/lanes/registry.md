# Issue 11 fix — registry lane

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11-fix` / `registry` |
| Branch/worktree | `agent/run-20260912-issue11-fix/registry` / `.worktrees/issue11-fix/registry` |
| Base SHA | `91237e483ebd32a1a970a822c8217a822ce97c96` |
| Effective model | VERIFIED `gpt-5.6-luna` / `medium` |
| Exclusive paths | `schemas/gate0/registry.json`; this memo |

## Scope and reconciliation

The authoritative registry was recovered read-only from
`codex/issue9-gate0:schemas/gate0/registry.json`. Its 13 artifact names and
`gate0.v1` version were reconciled against the frozen T01 artifact list in
`docs/agent-runs/run-20260912-issue11/lanes/t01-contract.md` and the current
schema directory. Every registry owner maps to the corresponding current
schema file; JSONL result names intentionally map to their JSON schema files,
and `gate_decision.md` maps to the current Markdown contract. The T00
`config.json` remains outside the registry and artifact count.

## TDD evidence

### RED

Before creating the registry, the authoritative focused command was run with
the repository's exact offline environment and `PYTHONPATH=src`:

```text
PYTHONPATH=src ./.venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_identity.py \
  tests/gate0/unit/test_canonical_json.py \
  tests/gate0/unit/test_schemas.py -q
```

It failed because `schemas/gate0/registry.json` was absent (the schema tests
reported `FileNotFoundError`; the pre-existing validator count assertion also
reported a non-`exactly 13` error before registry restoration). A preliminary
schema-only run showed the same missing-registry failure.

### GREEN / targeted verification

After adding the registry, the same authoritative command reached the
registry and passed 33 tests. Two failures remain outside this lane's
exclusive ownership: the existing `test_schemas.py` attempts to parse the
Markdown `gate_decision.md` as JSON, and its count test reaches a validator
error (`foreign-key validation requires typed candidate artifacts`) instead of
the expected `exactly 13` message.

The exact schema/verifier command passed independently:

```text
PYTHONPATH=src ./.venv-gate0/bin/python scripts/verify-gate0.py \
  --schemas --foreign-keys --artifact-count=13

artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS
exit=0
```

The passing schema results were 13/13 artifact-owner entries plus the
verifier wiring check; the two remaining failures are recorded for the main
agent's validator/test lanes and were not changed here.

## Disposition

`READY_FOR_INTEGRATION` — registry restored and committed; no files outside
the exclusive registry and lane memo were changed. The pre-existing ignored
worktree-local `.venv-gate0` remains untracked and untouched.

## Certification remediation follow-up

The certification audit found that the registry's `required_payload_fields`
metadata was stale relative to the executable schemas. The registry was
updated in the same exclusive path to align all 13 owners. In particular,
`discovery_authorizations.jsonl` now includes `policy_decision_id`;
`gold_events.jsonl` includes its evidence/time/refinement fields;
`run_manifest.json` includes its complete top-level required set;
`ranked_candidates.jsonl` uses the schema's score/coverage/gold fields;
`runtime_and_failure_ledger.json` uses the event definition fields; and
`metrics.json` uses the complete metric item fields.

A deterministic inline consistency check compared every registry list with
the corresponding executable schema location (top-level, `payload`, or
`$defs` item) and passed:

```text
registry_required_fields=PASS (13 owners; executable required sets aligned)
```

The focused suite was rerun on the current branch: `33 passed, 2 failed`.
The two failures are unchanged and outside this lane: the test attempts to
parse the Markdown `gate_decision.md` as JSON, and the count test reaches the
validator's existing `foreign-key validation requires typed candidate
artifacts` error rather than its expected `exactly 13` message. The verifier
still passes:

```text
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS
```

## Final certification closure

The final certification identified one remaining metadata mismatch: the
`gate_decision.md` registry list represented only three fields while the
artifact's closed logical-record prose defines nine. The registry-only fix
now records the complete ordered set:
`run_id`, `benchmark_status`, `gate_decision`, `stop_reason`,
`metrics_digest`, `threshold_digest`, `authority`, `reviewers`, and
`decided_at`. No schema, test, validator, or other path was changed.
