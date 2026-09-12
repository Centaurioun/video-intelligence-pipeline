# T09 re-review lane handoff

## Handoff identity

- Run/lane: `run-20260912-issue12` / `t09-rereview`
- Branch: `agent/run-20260912-issue12/t09-rereview`
- Base reviewed: `fdb2060`
- Fix head reviewed: `71ed5b599b3d640c75421f1c89221dffc7423e1c`
- Effective model: `gpt-5.6-luna` / `medium` (verified by parent handoff)
- Write mode: review-only; this memo is the only lane artifact

## Verification

- Preflight: `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json` → `ok: true`; worktree clean at review start.
- Focused: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_failure_retention.py tests/gate0/unit/test_rollback.py -q` → `6 passed`.
- Full synthetic unit/integration suite: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `116 passed`.
- Direct probes below are negative review evidence; no production files were changed.

## Scoped review result

`NOT_READY` — the prior review gaps for retry identity, duplicate terminal rejection, and presence of rollback/invalidation receipt fields are addressed in the fix range. Two load-bearing gaps remain:

1. 🔴 **Rollback constructor accepts illegal state transitions** (`src/gate0/failure.py:103-108`). `rollback_event()` rejects only `before_status == "AVAILABLE"`; it does not validate `before_status -> after_status` with `retention_transition()` or otherwise constrain both statuses. Direct calls accepted `QUARANTINED -> TOMBSTONED` and `CLEANED -> CLEANUP_PENDING`, violating the required `AVAILABLE → QUARANTINED → CLEANUP_PENDING → CLEANED|TOMBSTONED` state machine. The constructor must fail closed for illegal transitions (and tests should cover invalid pairs).

2. 🔴 **Tombstone provenance privacy is not enforced** (`src/gate0/failure.py:142-158`). `provenance_ref` is accepted without validation or a permitted-field gate and is emitted verbatim by `to_dict()`. A direct call with `provenance_ref="/secret/query.txt"` serialized that value, despite the contract requiring no query text/credentials/unauthorized locator and only permitted provenance/digest metadata. Require an explicit policy-permitted provenance field (or sanitize/reject the value) before serialization; add a regression test for unauthorized provenance.

## Evidence probes

```text
rollback_event(... before_status="QUARANTINED", after_status="TOMBSTONED")
  -> ILLEGAL_ACCEPTED
rollback_event(... before_status="CLEANED", after_status="CLEANUP_PENDING")
  -> ILLEGAL_ACCEPTED
Tombstone.create(... provenance_ref="/secret/query.txt").to_dict()["provenance_ref"]
  -> /secret/query.txt
```

## Handoff

- Verdict: `NEEDS_WORK`
- Blockers: the two findings above require a bounded fix and scoped re-review.
- No commit yet; parent should not integrate this review as acceptance.
