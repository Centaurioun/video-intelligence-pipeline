# Run Reference Snapshots (READ-ONLY, NON-AUTHORITATIVE)

These files are **byte-exact read-only snapshots** materialized into the run directory so that
child lanes and any replacement root can read governing external/tree-external authority without
network access or SHA reconstruction.

They are **not** a second canonical authority path. Canonical authority remains at the source
ref/SHA recorded below and in `docs/INDEX.md`. If a snapshot and its source ever disagree, the
source wins.

| Snapshot file | Source ref | Source path | Source SHA |
| --- | --- | --- | --- |
| `FINAL_RECONCILIATION.79b8b526.md` | `79b8b5262d0aeee26944e651832eac31c7457765` | `docs/experiments/gate3-cross-audit/FINAL_RECONCILIATION.md` | audit/gate3-master-auditor-v1 |
| `MASTER_AUDIT_A.79b8b526.md` | `79b8b5262d0aeee26944e651832eac31c7457765` | `docs/experiments/gate3-cross-audit/MASTER_AUDIT_A.md` | audit/gate3-master-auditor-v1 |
| `MASTER_AUDIT_B.79b8b526.md` | `79b8b5262d0aeee26944e651832eac31c7457765` | `docs/experiments/gate3-cross-audit/MASTER_AUDIT_B.md` | audit/gate3-master-auditor-v1 |
| `DEEPSEEK_HARNESS_FOUR_GATE_EXECUTOR_AMENDMENT.origin-main.md` | `origin/main` | `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` | `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1` |
| `DEEPSEEK_HARNESS_CONTROLLER_PROFILE.origin-main.md` | `origin/main` | `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md` | `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1` |
| `resource-policy-v2.origin-main.yaml` | `origin/main` | `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` | `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1` |

Snapshot materialized by Gate-3 Root Epoch 1 (`run-20260914-gate3-selected-implementation-v1`).

The older eight audit reports are intentionally **not** snapshotted here; per mission instruction
they are read on demand only when a repair decision cannot be resolved from the final
reconciliation plus the selected execution contract.
