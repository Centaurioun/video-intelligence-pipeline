# T09 scoped re-review memo

## Handoff identity

- Run/lane: `run-20260912-issue12` / `t09-rereview2`
- Branch: `agent/run-20260912-issue12/t09-rereview2`
- Base reviewed: `71ed5b5`
- Head reviewed: `b012f2c`
- Effective model: `gpt-5.6-luna` / `medium` (verified by parent handoff)
- Review mode: read-only review; this memo is the sole lane write

## Scope

Re-reviewed the bounded remediation range for exact rollback transition legality,
strict tombstone provenance sanitization, and new breakage only.

## Evidence

- The rollback event implementation admits exactly these four transitions:
  `AVAILABLE -> QUARANTINED`, `QUARANTINED -> CLEANUP_PENDING`,
  `CLEANUP_PENDING -> CLEANED`, and `CLEANUP_PENDING -> TOMBSTONED`.
  An exhaustive 5-state x 5-state probe admitted exactly four pairs and
  rejected the remaining 21 pairs.
- The focused rollback/retention suite passed: `10 passed`.
- The full Gate-0 suite passed: `120 passed`.
- `sanitize_provenance()` rejects undeclared fields, path separators, empty
  values, and query/password/secret/credential/token-like values; valid
  declared digest and opaque parent-reference values are accepted. Direct
  `Tombstone.create()` guards still reject raw media, unauthorized locators,
  and path-like provenance references, and tombstones serialize no raw
  `provenance_fields` payload.
- `git diff --check 71ed5b5..b012f2c` passed.

## Findings

No new breakage was introduced in the reviewed range. The requested exact
rollback transitions and provenance-sanitization checks are covered by the
remediation and pass the focused and full synthetic suites.

Out-of-scope observation (not raised as a new-breakage finding): the separate
`provenance_ref=` argument has a narrower path/space check than the
`provenance_fields` sanitizer; the reviewed fix range did not regress its
existing behavior.

## Verdict

- SPEC: PASS for the scoped remediation requirements.
- QUALITY: PASS; no new breakage found.

## Compact handoff

Status: `PASS`
Base/head: `71ed5b5..b012f2c`
Memo: `docs/agent-runs/run-20260912-issue12/lanes/t09-rereview2.md`
Tests: focused `10 passed`; full Gate-0 `120 passed`; diff check passed
Blockers: none for this scoped re-review
