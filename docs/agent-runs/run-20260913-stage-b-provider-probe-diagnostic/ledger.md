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
| data-flow | unique diagnostic memo only | COMPLETE; integrated `e8fef72a8f52818c6c8f5a7fbb8939a61968c292` |
| os-diagnostics | unique diagnostic memo only | COMPLETE; integrated `3a5f93731078bbd522617dab48e7ab323ba91d2f` |
| dns-independent | unique diagnostic memo only | COMPLETE; integrated `9aa209b33be207e9164800117eab74319d4ac147` |
| contract-semantics | unique diagnostic memo only | COMPLETE; integrated `38e5407468e8cd0c609a050cf78f7ee17a337cae` |

## Terminal disposition

`STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

The hostname path fails during name resolution (`socket.gaierror`, `errno=8`)
before an attributable transport connect result. PID-correlated macOS logs
show sandbox denials for the signed child and resolver support path, but do
not identify `api.openai.com` or the `provider_shaped` probe. A fixed numeric
synthetic target yields direct generic TCP denial only; attaching a provider
label would be metadata/inference and would not be equivalent to hostname
evidence. H3 is not proven redundant, but satisfying the literal
provider-specific denial requirement would require an explicit architecture /
evidence-semantics review. No production changes are permitted in this run.

Child lanes are completed-inactive after memo integration; no lane owns
production paths.

## Scope incident

An inline host-side trace accidentally invoked the existing provider hostname
TCP helper once. It established a TCP connection to the resolved provider
address but sent no application payload and used no credentials. This violated
the task's explicit prohibition on provider transport. All further provider
transport was stopped immediately; remaining evidence collection is restricted
to DNS-only/static analysis and existing signed-run logs. The incident is
reported explicitly in the terminal diagnostic artifact.
