# Integration inventory

The authoritative candidate was assembled from current `origin/main` using a
bounded accepted-tree/hybrid reconciliation. Current-main-only governance and
handoff work was preserved; the remediation branch was not merged wholesale.

| Surface | Disposition | Evidence |
|---|---|---|
| `src/vip_fvs/**` | integrated | 2026-09-22 implementation audit and final certifiers |
| `src/gate3/**` | integrated | surface-selection memo; Gate-0/Gate-3 tests |
| `experiments/persistent_local_index/**` | integrated | test matrix and final certifiers |
| `schemas/vip_fvs/**`, `tests/vip_fvs/**` | integrated | focused suite: 265 passed |
| policy files | selectively reconciled | `AGENTS.md`, remote-durability protocol, next-plan document |
| current-main handoff/audit files | preserved and overlaid | project handoff overlay and reconciliation audit |
| generated media, model/cache/venv, credentials | excluded | forbidden-artifact and secret checks |

Detailed source-SHA and semantic-reconciliation notes remain in the 2026-09-22
run ledger and lane memos.
