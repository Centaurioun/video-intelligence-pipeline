# T09 review lane memo

## Handoff identity

- Run/lane: `run-20260912-issue12` / `t09-review`
- Branch: `agent/run-20260912-issue12/t09-review`
- Base SHA: `df3b03d534ce6fc129c773a98455dd952aae2921`
- Candidate SHA: `fdb2060db59f2a109271971fb555a096d414dbca`
- Effective model: `gpt-5.6-luna` / `medium` (verified by parent handoff)
- Write mode: review-only; this memo is the only changed path

## Verification evidence

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_failure_retention.py tests/gate0/unit/test_rollback.py -q` → `5 passed`.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `115 passed`.
- `git diff --check df3b03d..fdb2060db59f2a109271971fb555a096d414dbca` reports whitespace-at-EOF warnings in the candidate implementation/tests (non-blocking quality issue).
- Targeted probes against the candidate show retry attempts receive the same `attempt_id`, and two identical terminal calls receive the same `transition_id` while both are emitted.

## Findings

### 🔴 SPEC blocker — retry attempts are not immutable/distinct

`src/gate0/failure.py:63-67` derives the default `attempt_id` solely from the idempotency key. A retry intentionally retains the same idempotency inputs, so `AttemptRecord.create(..., retry_of=first.attempt_id, ...)` produces the exact same ID as the sealed predecessor. Observed: `retry IDs equal: True`. The T09 contract requires a new immutable attempt with `retry_of`; this collision makes the retry self-referential and overwrites/aliases the prior attempt in any manifest or ledger keyed by ID. Generate an attempt identity that includes a retry/attempt nonce or otherwise guarantees a distinct deterministic attempt ID while leaving the idempotency key unchanged, and add a regression assertion.

### 🔴 SPEC blocker — lifecycle controller permits duplicate terminal transitions

`src/gate0/stages/lifecycle.py:31-34` validates only the supplied `expected_predecessor` string and returns a record; it does not retain/validate current attempt state or reject a second terminal transition. Two identical `RUNNING → SUCCEEDED` calls emit records with the same deterministic `transition_id` (observed: `duplicate terminal transitions emitted: True`). This violates the required exactly-one terminal transition and append-only lifecycle semantics. The controller needs state/transition-sequence validation (or an explicit attempt-state input) so terminal states cannot be emitted again and predecessor order cannot be skipped.

### 🔴 SPEC blocker — rollback/invalidation event contract is incomplete

The plan/spec require rollback/invalidation events to carry actor/authority, trigger, closed affected-membership digest, before/after state, quarantine destination, timestamps, errors, and an idempotency key. `FailureEvent` at `src/gate0/failure.py:73-89` has no quarantine destination, trigger/actor, or error field; `invalidation_event` at lines 92-95 hard-codes only `AVAILABLE → QUARANTINED` and never sets `idempotency_key`; there is no rollback event constructor at all. `rollback_status` is only a state string helper and cannot create the required auditable event or enforce dependent-artifact cleanup before `QUARANTINED → CLEANUP_PENDING`. This leaves rollback/invalidation records unable to satisfy the failure-ledger contract or prove idempotence.

### 🔴 SPEC blocker — tombstone record omits required schema/provenance and does not model policy-permitted privacy

`Tombstone` at `src/gate0/failure.py:113-140` has no `schema_version` (required by the implementation spec) and no explicit producer-attempt/provenance field beyond the run/attempt pair. Its API unconditionally rejects every locator, while the contract is policy-controlled (“unless policy permits”), and it accepts unrestricted `reason`/`policy_ref` strings without guarding query text, credentials, or other sensitive content. The serialized tombstone therefore cannot be validated against the closed tombstone contract or policy-specific permitted post-expiry fields.

## Positive observations

- `membership_digest` sorts and rejects duplicates before SHA-256 over LF-joined IDs, matching the closed-membership encoding.
- `can_retry` correctly limits retry eligibility to a sealed first attempt, `TRANSIENT_IO`, unchanged input/config/tool/target digests, and `retry_of`.
- `rollback_status` preserves `CLEANUP_PENDING` on cleanup failure and is idempotent for terminal states.
- Tombstones default to `searchable=False` and reject raw media/locators; source comparison is explicitly guarded by `preserve_source`.
- The focused and full `tests/gate0` suites are green, but the current tests do not exercise the blockers above.

## Verdict

- SPEC: **FAIL** — four load-bearing blockers above.
- QUALITY: **FAIL** — current tests are too shallow to catch attempt/transition identity collisions and the required failure-ledger/tombstone fields; unused `replace` import and EOF whitespace are minor.
- Disposition: **NEEDS_WORK**. Do not integrate this candidate until the blockers are fixed with TDD regressions and the T09 verifier/manifest-closure checks pass.

## Compact handoff

Status: `NEEDS_WORK`; lane `t09-review`; base `df3b03d`; candidate `fdb2060`; memo path `docs/agent-runs/run-20260912-issue12/lanes/t09-review.md`; blockers: retry attempt-ID collision, duplicate terminal transition emission, incomplete rollback/invalidation event schema, incomplete tombstone contract; tests: `5 passed` focused and `115 passed` full `tests/gate0`; no production files modified by this review lane.
