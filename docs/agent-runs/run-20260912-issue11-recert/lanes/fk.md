# Issue 11 recertification — FK/policy lane

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11-recert` / `fk` |
| Mode | `REVIEW_ONLY` |
| Worktree/branch | `.worktrees/issue11-recert/fk` / `agent/run-20260912-issue11-recert/fk` |
| Frozen base | `ec6dafdc23ccc6bf131104f0fee8725fdb300505` |
| Effective model | `VERIFIED gpt-5.6-luna / medium` |
| Allowed write | this memo only |

## Scope and verdict

`PASS` for the typed discovery/policy FK graph and the requested Issue 11
recertification surface. The implementation consumes the complete candidate
artifact mapping, requires exactly the closed 13-file set, resolves the scalar
authorization `policy_decision_id` against one serialized policy row, and
fail-closes on cardinality, scope, purpose, expiry, revocation, embedded
decision, and operation/purpose violations. No source implementation was
modified in this review lane.

## Evidence

Commands run from the frozen worktree:

```text
PYTHONPATH=src .venv-gate0/bin/python -m pytest -q tests/gate0/unit
41 passed in 0.05s

.venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS

python3 -m py_compile src/gate0/contracts/validator.py
PASS

git diff --check
PASS
```

The direct validator oracle used a complete 13-name candidate with a
two-revision discovery scope and one scalar policy ID. It accepted the valid
multi-revision case and rejected each of: per-row decision set, unknown FK,
scope mismatch, embedded decision, expired policy, revoked policy, and
processing-purpose discovery decision. It also accepted the six closed
operation/purpose mappings (`DISCOVER`, `HASH`, `PROBE` to discovery;
`PROCESS`, `CACHE_READ`, `PROJECTION_READ` to their matching purposes) and
rejected a discovery purpose presented for each of the three non-discovery
operations. Result: `DIRECT_ORACLE=PASS`.

## Workspace verifier note

`bash scripts/verify-workspace.sh` was run and reported three expected
worktree/environment failures unrelated to this lane: branch is not `main`,
reference-pack source/map integrity, and prototype `.env.local` absence/ignore
state. All other checks passed. This review lane does not alter those paths.

## Handoff

Status: `COMPLETE`; lane: `fk`; base/head recorded by commit; changed paths:
this memo only; verdict: `PASS`; blockers: none for FK/policy recertification.
