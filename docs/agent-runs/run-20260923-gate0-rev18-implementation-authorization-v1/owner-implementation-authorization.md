# Gate-0 Revision-18 V7 — Owner Implementation Authorization

Date: 2026-09-23

## Owner authorization

The owner explicitly stated:

```
IMPLEMENTATION AUTHORIZATION: APPROVED

G0_REV18_IMPLEMENTATION_BASE=bd8ddce2eb024d927b2c8715d8545105479ae01c
G0_REV18_APPROVED_PLAN_BLOB=aad90adfedd616eee25b8302ce4f937130462bd6
```

This is the separate implementation authorization required after final
implementation-plan approval.

## Exact authorized scope

`IMPLEMENTATION_AUTHORIZED = YES`

Authorized implementation base:

`bd8ddce2eb024d927b2c8715d8545105479ae01c`

Authorized V7 plan blob:

`aad90adfedd616eee25b8302ce4f937130462bd6`

Authorized plan path:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`

Authorized work:

- execute V7 implementation Tasks 1–16 only;
- use the exact V7 plan/spec/ruling/owner-decision authority chain;
- use isolated implementation worktree/branch rooted at the exact implementation base;
- perform the plan's TDD, static/unit verification, controlled PRE/POST verification and implementation receipt work to the extent those operations remain inside the explicit non-restricted scope below;
- request code review and perform verification-before-completion.

This authorization does not widen any architecture, evidence, runtime,
provider, protected-media, Gate-promotion or destructive-cleanup authority.

## Explicitly NOT authorized

The following remain unauthorized:

- profile-freeze measurement;
- dependency provisioning/download or installation;
- Homebrew/pip activity;
- `otool`, `file`, or host scan used to manufacture profile-freeze evidence;
- build/sign execution;
- Generation B;
- live Stage B;
- provider/model/network activity;
- protected/archive media access;
- runtime-policy approval;
- Gate promotion;
- destructive cleanup;
- force push;
- mutation of canonical `main`.

If an implementation-plan step would require one of those activities, stop
at that authority boundary and report the exact blocked step rather than
silently widening authorization.

## Preserved state

```
FINAL_IMPLEMENTATION_PLAN_APPROVED          = YES
IMPLEMENTATION_AUTHORIZED                   = YES

G0_REV18_IMPLEMENTATION_BASE                = bd8ddce2eb024d927b2c8715d8545105479ae01c
G0_REV18_APPROVED_PLAN_BLOB                 = aad90adfedd616eee25b8302ce4f937130462bd6

PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
DEPENDENCY_PROVISIONING_AUTHORIZED          = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO
GATE_PROMOTION_AUTHORIZED                   = NO
CANONICAL_MAIN_MUTATION_AUTHORIZED          = NO
```

## Important lineage rule

The authorization record itself is metadata and is **not** the implementation
base.

The implementation branch/worktree must root from:

`bd8ddce2eb024d927b2c8715d8545105479ae01c`

so the V7 PRE/POST changed-path verifier is evaluated against the exact
authorized implementation base rather than against this later metadata
authorization commit.
