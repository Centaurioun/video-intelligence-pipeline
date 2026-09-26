# Root-O R2 / Gate-2 001 Adjudication

## Subject

R2 branch:
`execution/software-architecture-completion-20260925-v1/root-o-remediation-gate2-001`

Original base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

R2 product terminal:
`4cc4f376736609e3df090953a58decf185194bc6`

R2 final evidence head:
`59309b8ad5c1854fdd78320ec1c1f88c558f1a3e`

Reported terminal state:
`BLOCKED_VERIFICATION`

## Independent adjudication

### Product remediation

**ACCEPTED AS REMEDIATION CANDIDATE.**

The product/test mutation is bounded to:
- `src/gate2/artifacts.py`;
- `src/gate2/verify.py`;
- `tests/gate2/unit/test_artifacts.py`;
- `tests/gate2/integration/test_bundle_verifier.py`.

Authorized-but-unused:
- `src/gate2/workload.py`;
- `tests/gate2/unit/test_workload.py`.

The shipped workload schema remains unchanged. `PROB-ROOT-O-007` remains out of scope.

Producer validation reuses the existing canonical workload derivation and refuses semantic drift before publication.

Verifier validation independently owns workload constants/derivation and does not rely on producer reducers/builders. The integration test includes static/runtime independence oracles.

The original Root-O semantic-forgery reproducer is recorded RED before the repair and refused after the repair.

### Reported blocker 1 — AUTHORIZED_HISTORICAL versus AUTHORIZED_CURRENT

**REJECTED AS A BLOCKER.**

The canonical SOURCE-AUTH resolver intentionally evaluates historical presence before current-root write authority:

```text
elif path in frozen or path in post:
    AUTHORIZED_HISTORICAL
elif current_authorized(...):
    AUTHORIZED_CURRENT
```

The Root-H design defines both classes as informational provenance labels; `AUTHORIZED_HISTORICAL` does not itself cause aggregate failure.

For the R2 modified paths:
- current task-packet write authority exists independently;
- current root identity resolves;
- `unauthorized-count=0`;
- no SOURCE-AUTH DENY occurs.

Therefore the historical printed class is compatible with current authorized mutation and must not be "fixed" by deleting historical presence or weakening the resolver.

The R2 launcher requirement that these overlapping paths print specifically `AUTHORIZED_CURRENT` was over-constrained.

### Reported blocker 2 — SOURCE-AUTH contract 66/67

**UPHELD, EXTERNAL TO R2 PRODUCT REPAIR.**

The real-manifest contract test contains a stale hard-coded final assertion:

`seen == [1, 2]`

while current authorized admin authority carries ordinals `[1, 2, 3]`.

A separate test-only remediation root is authorized for this shared contract-test defect.

R2 product code should not be changed to address it.

### Reported blocker 3 — Codex managed worktree path

**NON-BLOCKING OPERATIONAL DEVIATION.**

Codex native worktree tooling used:
`/Users/yusuf/.codex/worktrees/root-o-remediation-gate2-001/video-intelligence-pipeline`

instead of the preferred task-packet filesystem location.

Exact base SHA, exact execution branch, isolated checkout, write-surface constraints, remote durability, and canonical-main immutability were preserved.

Future Codex launchers treat a native managed worktree path as acceptable when these identity/scope conditions are met and require the actual path to be recorded.

## Verification evidence retained

Recorded R2 evidence includes:
- focused Gate-2: 59 passed;
- full Gate-2: 256 passed;
- exploit/schema/binding checks: 25 passed;
- persistent local index: 329 passed, 10 skipped;
- VIP-FVS: 726 passed, 11 xfailed;
- K digest: `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`;
- `MISSING_SYMBOLS=none`;
- fresh non-author review with no actionable finding;
- canonical main unchanged.

These recorded counts are evidence from the R2 run and must be freshly re-proved at convergence/re-certification before a final completion claim.

## Current disposition

```text
R2_PRODUCT_REMEDIATION = ACCEPTED_AS_CANDIDATE
PROB-ROOT-O-001_PRODUCT_FIX = PROVISIONALLY_CLOSED_PENDING_CONVERGED_RECERTIFICATION
R2_PRODUCT_REWRITE_REQUIRED = NO
R2_SHARED_VERIFICATION_BLOCKER = SOURCE_AUTH_CONTRACT_ORDINAL_TEST
```

R2 may enter remediation convergence once the separate SOURCE-AUTH contract-test remediation is accepted.

No canonical-main integration or Gate promotion is implied.
