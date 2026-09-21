# Master Remaining-Work Graph — Design View

## Current anchor

Canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`

Verified current bounded product milestone on main:
`REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS`

## Graph

```text
P0 owner review of this orchestration design
  |
  +--> P1A ChatGPT A — Gate 0 preparation
  +--> P1B ChatGPT B — Gate 1 preparation
  +--> P1C ChatGPT C — Gate 2 preparation
  +--> P1D ChatGPT D — Gate 3 preparation
  +--> P1E ChatGPT E — cross-cutting portable verification
              |
              +------------------------------+
                                             v
                                 P2 ChatGPT F — fresh synthesis
                                             |
                                             v
                                 P3 fresh Sol cold review
                                             |
                                             v
                           P4 owner approves/revises residual plan
                                             |
                         +-------------------+-------------------+
                         v                                       v
                ChatGPT-executable work                     Codex residual
                 completed first                          Mac/local/runtime
                         |                                       |
                         +-------------------+-------------------+
                                             v
                                   P5 integration/reconciliation
                                             |
                                             v
                                   P6 terminal Sol cold review
```

## Gate-specific current design assumptions to be reverified by lanes

- Gate 0: `M3_SYNTHETIC_READY`; Stage B remains `NEEDS_WORK`; live v3 probe not executed; reproducibility-recovery/design state is historically complex and must be freshly reconciled before any next-step claim.
- Gate 1: `M3_SYNTHETIC_READY`; real benchmark/winner remains `NOT_OBSERVED`; parked on an exact validity-bearing Gate-0 terminal milestone/receipt.
- Gate 2: `M3_SYNTHETIC_READY`; real reliability/scale deficit remains `NOT_OBSERVED`; parked on exact real/Gate-0/runtime dependencies.
- Gate 3: functional prototype independently accepted; current maturity remains `M1_CONTRACTED`; real/protected-media validation and promotion remain separate owner gates. The new mainline FVS milestone is relevant evidence but is not automatically Gate-3 promotion evidence.

## Design principle

The graph is capability-partitioned, not percentage-partitioned. No claim such as "80% complete" is used as project authority.
