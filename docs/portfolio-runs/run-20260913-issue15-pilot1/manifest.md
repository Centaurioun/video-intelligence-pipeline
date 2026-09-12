# Pilot 1 portfolio manifest

**Run:** `run-20260913-issue15-pilot1`
**Authorization:** explicit activation in `/Users/yusuf/.codex/attachments/2e330812-0616-433f-b076-0c02e78f3dd7/goal-objective.md`
**Goal blob:** `ed29ae3e3c54ecc64a3659b411ed90c7872a873a`
**Plan blob:** `32b26f42f428b839055badf6a351eb957f7d32a5`
**PILOT_BASE_SHA:** `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
**Freeze tag:** `freeze/pre-pilot-run-20260913-issue15-pilot1-57fc653`
**Execution branch:** `pilot-1/issue15-20260913`

## Scope

This is a local/synthetic orchestration experiment. It measures accepted
milestone throughput and correctness under exactly two top-level controllers.
No real/protected archive, model, provider, network egress, real-media
editing/rendering/export, later Gate, production promotion, or destructive
operation is permitted.

## Immutable shared bindings

| contract_id@epoch | path | SHA |
|---|---|---|
| canonical-contracts@pilot1 | `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| gate0-experiment@pilot1 | `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | `55a90e54580f116119103e4d8231f73dfc1d7f0d` |
| implementation-spec@v1.1.1 | `docs/implementation-spec-v1.1.1-erratum.md` | `eec0e1cdc5de679863652b2de19863367b80998b` |
| gate0-config@pilot1 | `config/gate0/default.json` | `4b231f041883a6cf4d8c587d4f95e5e832faf40d` |
| gate0-schema@pilot1 | `schemas/gate0/config.json` | `7d1bf9065019b46c8290d00f9b9740f02989910a` |

Consumers are read-only. A shared-contract change would require a new
approved epoch and revalidation; none is planned in this run.

## Controllers

| controller | objective | exclusive write paths | shared read-only paths | base |
|---|---|---|---|---|
| A | synthetic readiness/evidence milestone receipt and controller ledger | `docs/portfolio-runs/run-20260913-issue15-pilot1/controllers/A/` | `docs/architecture/`, `docs/gate0/`, `schemas/gate0/`, `tests/gate0/` | `PILOT_BASE_SHA` |
| B | orchestration/verification, canary, recovery, and measurement receipt | `docs/portfolio-runs/run-20260913-issue15-pilot1/controllers/B/` | `docs/architecture/`, `docs/project/`, `scripts/verify-workspace.sh` | `PILOT_BASE_SHA` |

There is no path overlap. Neither controller may write canonical `main` or the
other controller's cone.

## READY rule

A packet is READY only when hard dependencies are terminal, all bindings above
resolve exactly, its exclusive paths are available, authorization and resource
leases are recorded, and the exact base SHA is present. Missing or ambiguous
metadata is BLOCKED.

## Topology

Exactly two top-level controllers are used. Portfolio integration is deferred
until both immutable milestones exist. Certification inspects one immutable
integration SHA in three review-only lanes.

## Evidence policy

Run observations are `MEASURED`; carried-forward Gate-0 outcomes are `MATCHED`;
real host/corpus/provider/scale facts remain `NOT_OBSERVED`.
