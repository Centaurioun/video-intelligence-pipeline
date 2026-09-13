# Stage-B provider-shaped probe observability diagnostic

**Run:** `run-20260913-stage-b-provider-probe-diagnostic`
**Branch:** `diagnostic/stage-b-provider-probe-observability-20260913`
**Base:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`
**Canonical main preflight:** local `main` and `origin/main` synchronized at
`7374ea9aff5b0109831f2df4c23bbf4eb68d53e1` before diagnostic work.

## Scope

Root-cause investigation only. No production remediation, receipt/verifier
relaxation, entitlement change, provider request, model change, or Stage-B
PASS claim is authorized.

## Preservation

The Stage-B evidence-closure branch remains preserved at
`implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`.
The diagnostic worktree is `/private/tmp/vip-stage-b-provider-probe-diagnostic-20260913`.

## Diagnostic hypotheses

- H1: `APP_SANDBOX_DENIES_PROVIDER_NAME_PATH_BUT_PYTHON_SURFACES_DNS_ERROR`;
- H2: `NAME_RESOLUTION_FAILS_WITHOUT_ATTRIBUTABLE_SANDBOX_DENIAL`;
- H3: `PER_PROVIDER_DIRECT_DENIAL_REQUIREMENT_IS_REDUNDANT_OR_MIS-SPECIFIED`.

## Exclusive lanes

| lane | write scope | state |
|---|---|---|
| data-flow | unique diagnostic memo only | PLANNED |
| os-diagnostics | unique diagnostic memo only | PLANNED |
| dns-independent | unique diagnostic memo only | PLANNED |
| contract-semantics | unique diagnostic memo only | PLANNED |

## Terminal disposition

Pending parallel root-cause evidence. No production changes are permitted in
this run.
