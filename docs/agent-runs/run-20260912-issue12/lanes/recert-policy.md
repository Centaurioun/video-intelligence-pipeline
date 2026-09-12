# Whole-branch recertification — policy/security

## Handoff

- status: `HANDOFF_READY`
- lane: `recert-policy`
- branch: `agent/run-20260912-issue12/recert-policy`
- base SHA: `c5fbb68e257d9ee15312d7bc57d2e104e81da6e1`
- head SHA: recorded after this memo commit
- verdict: `PASS` (policy/security scope)
- blockers: none for this lane

## Scope reviewed

The whole branch was reviewed against the v1.1/v1.1.1 local-only boundary and the requested policy/security surfaces: discovery/process authorization, no-egress, provenance, retention/rollback, source preservation, secrets, and Gate-0 scope containment.

## Evidence

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → **143 passed**.
- The synthetic verifier with `--synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider --repeatability --repeat-comparison-closure` passed every requested check, including `secrets=PASS`, `no_provider=PASS`, `deny_network=PASS`, and `prohibited_artifacts=PASS`.
- A tracked-file high-confidence secret scan found no matches. No `models`, `vectors`, `indexes`, or `runtime_artifacts` directory exists in the lane.
- `src/gate0/policy.py` remains fail-closed: missing, expired, revoked, mismatched-scope, mismatched-purpose/artifact, provider-boundary, retention, or egress-manifest decisions deny use. `src/gate0/egress.py` records deny-by-default, zero-byte, payload-free events and exercises DNS, proxy, provider, and loopback sentinel routes without transmission.
- Inventory/source handling retains source digest, revision/occurrence identity, custody state, policy references, and `PRESERVED` status. No implementation path was found that canonicalizes, deletes, excludes, or demotes source media from a match result.
- `src/gate0/failure.py` retains append-only failure/rollback records and digest-only tombstones; raw media, locators, and unsafe provenance fields are rejected. Retention and rollback transitions are explicit and covered by tests.
- The receipt explicitly marks real archive/media execution, model/provider inference, cloud calls, external egress, archive scale, and host sandbox enforcement as `NOT_OBSERVED`; no such observation is promoted to a claim.

## Limitation / interpretation

The lane host does not provide `/usr/bin/bwrap` and `/usr/bin/python3.11`, so actual launcher host enforcement is `NOT_OBSERVED`; this is a runtime availability limitation, not evidence of a policy bypass. The launcher still contains the required `bwrap --die-with-parent --unshare-net --clearenv` boundary and the verifier confirms the static no-network contract. No network or provider request was made during this review.

## Conclusion

`PASS` for policy/security recertification. No policy or scope blocker was identified. The main agent must retain the explicit `NOT_OBSERVED` wording and must not claim host enforcement or real-runtime/provider feasibility from this synthetic evidence.
