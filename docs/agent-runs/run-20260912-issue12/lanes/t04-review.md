# T04 review — preflight and policy/egress boundary

repository_root=/private/tmp/issue12-t04-review
worktree_path=/private/tmp/issue12-t04-review
branch=agent/run-20260912-issue12/t04-review
base_sha=6118d752a18385802b84d39d1968176ca4ce233e
head_sha=3d2e6e625fe7f682f6f060a417a382f5585d2af0
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue12/lanes/t04-review.md

## Scope and authority

Reviewed the T04 candidate against `docs/plans/2026-09-12-gate0-implementation.md`
T04 and the v1.1/v1.1.1 policy, purpose-mapping, egress, and literal bwrap
launcher clauses. No canonical source files were modified.

## Checks run

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q`
  — **PASS**, 5 passed.
- `git diff --check 6118d75..3d2e6e6` — **PASS**.
- Full `tests/gate0` was not rerun by this review; the candidate lane memo
  reports 63 passed for its regression run.
- Real launcher execution was **NOT_OBSERVED**: this host has neither
  `/usr/bin/bwrap` nor `/usr/bin/python3.11`. No network/provider access was
  attempted.

## Findings

### 🔴 Blocker — launcher does not implement the required attestation and fail-closed validation

`scripts/gate0-run.sh:11-13` checks only executability of bwrap and
`/usr/bin/python3.11`, then immediately executes bwrap. The specification
requires resolving and recording bwrap path/version/digest, interpreter path,
version/digest, exact read-only/writable mount lists, argv and mount-policy
digests, and child-boundary sentinel into `run_manifest.json`, with exact
config-bound equality checks. Missing/mismatched values must emit one redacted
control event and exit 20. `SandboxAttestation` is only a synthetic data class
(`src/gate0/stages/preflight.py:15-41`); `preflight()` checks three booleans
(`preflight.py:68`) and never computes or compares any configured attestation,
nor writes the run manifest. The textual launcher test (`test_preflight_egress.py:71-78`)
cannot detect this absence. This leaves the required sandbox guarantee
unimplemented and allows a changed runtime/config to proceed.

### 🔴 Blocker — T04 does not exercise or attest child DNS/proxy/loopback/provider denial

The T04 card requires every DNS, proxy, provider, and loopback attempt to pass
through an `EgressRequestContext` and publish a joinable receipt, and the
launcher sentinel must attempt child DNS and HTTP proxy resolution. The
candidate's `EgressGuard` is an in-memory caller seam only
(`src/gate0/egress.py:83-112`); `preflight()` never invokes it and the shell
launcher starts no sentinel. The test only searches for launcher substrings
and constructs one synthetic DNS receipt; it does not spawn a child or assert
DNS/proxy/loopback denial. Thus the no-egress boundary is not observed or
connected to the actual process boundary.

### 🔴 Blocker — expiry parsing can escape as a non-policy exception instead of failing closed

`PolicyDecision.__post_init__` and `_expired` accept a naive ISO timestamp
(`src/gate0/policy.py:42,62-63`). With a naive `expires_at` and aware `now`,
`require_allow()` raises Python `TypeError` during comparison rather than
`PolicyDenied`/a named blocked result. Invalid `now` similarly raises a raw
`ValueError`. The contract says missing/inconsistent policy values and expired
or revoked decisions fail closed with a named denial. Add timezone-aware
canonical timestamp validation and convert malformed temporal inputs to the
policy/preflight denial path; add tests for naive and malformed timestamps.

### 🟡 Suggestion — secret-bearing destinations are only partially redacted

`_redact_destination()` removes URL user/password but preserves query and
fragment (`src/gate0/egress.py:70-80`). A destination such as
`https://example.invalid/?token=secret` is persisted verbatim in the receipt.
The T04 “secret surface” test covers only URL basic-auth credentials
(`test_preflight_egress.py:38-46`). Consider a strict destination policy or
redaction of query/fragment values so egress receipts cannot become a secret
surface.

### 🟡 Suggestion — denied-event invariants are incomplete

`EgressDecision.__post_init__` enforces zero transmitted bytes for `DENY`, but
does not require `outcome == BLOCKED` for DENY or `outcome == TRANSMITTED` and
positive/consistent byte accounting for ALLOW (`src/gate0/egress.py:45-58`).
Although the current guard always emits DENY/BLOCKED/zero, the public frozen
record can represent contradictory states. Add closed invariant checks and
tests for malformed decision construction.

## Spec verdict

**SPEC: FAIL.** The two-authorization routing, basic purpose mapping,
zero-byte/payload-free deny receipt, and literal bwrap argv substrings are
present. However, the required runtime attestation/manifest binding and child
network-denial sentinel are absent, and malformed policy time values do not
fail closed. The blockers must be addressed before T04 acceptance.

## Quality verdict

**QUALITY: FAIL (blocking).** The focused tests are small and deterministic and
the candidate reports RED→GREEN plus a 63-test regression run, but the tests
assert mostly object-level seams/text tokens rather than process-boundary
behavior. They do not cover expiry/revocation/scope/provider/egress mismatch
matrices, all three cache/projection operations, attestation mismatch, or the
child DNS/proxy sentinel. The implementation also contains unused imports and
an unused `output_root`, `run_id` is not carried by `EgressDecision`, and no
durable append/publication path is shown for egress receipts.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t04-review
BRANCH: agent/run-20260912-issue12/t04-review
BASE_SHA: 6118d752a18385802b84d39d1968176ca4ce233e
HEAD_SHA: 3d2e6e625fe7f682f6f060a417a382f5585d2af0
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t04-review.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t04-review.md
VERDICT: SPEC FAIL; QUALITY FAIL; three blockers require remediation.
BLOCKERS: missing sandbox attestation/manifest binding; unobserved child network sentinel; malformed timestamp not fail-closed
DETAILS_PERSISTED: YES
