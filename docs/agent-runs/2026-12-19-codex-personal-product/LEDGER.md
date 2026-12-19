# Codex Personal Product Campaign Ledger

| Package | Authorization | Status | Evidence pointer |
|---|---|---|---|
| CP00 — Bootstrap, preservation and repository succession | `VIP-RUL-385`, accepted by `VIP-RUL-386` | Closed | [RECOVERY_AND_BASELINE.md](RECOVERY_AND_BASELINE.md), local preservation checkpoint recorded there |
| CP01 — Personal-use authority simplification | `VIP-RUL-386` through `VIP-RUL-394` | Closed for engineering scheduling with permanent deviations and transferred reliability requirements; real EG2 runtime remains NOT_OBSERVED | [CP01 plan](../../superpowers/plans/2026-12-19-cp01-personal-runtime-authority.md), [acceptance matrix](CP01_ACCEPTANCE_MATRIX.md), [CP01 F02/CP02 checkpoint](CP01_F02_AND_CP02_DESIGN.md), [CP01-DEV-001](CP01-DEV-001_LIVE_SESSION_BUDGET_EXCEEDED.md), [CP01-DEV-002](CP01-DEV-002_UNAPPROVED_TEST_DEPENDENCY_NETWORK_ACCESS.md) |
| CP02 — Durable runtime independence | `VIP-RUL-393` and `VIP-RUL-394` | Implementation authorized; interrupted work preserved and being reconciled against CP02-A–E and CP02-T01–T25; CP02-F01 lock investigation active | [CP02 implementation plan](../../superpowers/plans/2026-12-19-vip-cp02-versioned-runtime-implementation.md), [CP02/CP03 preparation](CP02_CP03_PREPARATION.md), [progress matrix](CP02_IMPLEMENTATION_PROGRESS.md) |
| CP03 — Baseline regression remediation | `VIP-RUL-391` and `VIP-RUL-392` | Closed by `VIP-RUL-392`: exact eight 8/8, selected baseline comparison 28F/36P, candidate targeted selection 68/68 with documented `--import-mode=importlib` | [CP02/CP03 preparation](CP02_CP03_PREPARATION.md) |
| CP04 — Concurrent Desktop and MCP | Read-only investigation under `VIP-RUL-393/394` | Preliminary architecture investigated; no service implementation authorized | [CP04 preliminary architecture](CP04_PRELIMINARY_ARCHITECTURE.md) |
| CP05 — General-purpose library management | Future ruling required | Not started | — |
| CP06 — Durable application delivery | Future ruling required | Not started | — |
| CP07 — Comprehensive audit | Future ruling required | Not started | — |
| CP08 — Remediation and integrated qualification | Future ruling required | Not started | — |

## Branch anchors

- Base commit/tree: `f2829156b3250fdd2138636664ad9a2f1377114d` / `cdf07bf0da9504242c6af73e6abfb31cf20b080c`.
- Campaign branch: `codex/vip-personal-product-completion-20261219`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip-personal-product-completion-20261219`.
- No production changes are included in CP00.

## CP00 durability receipt

- Bootstrap commit/tree: `e9af58b4b4248d35b44f4e6a2b4af354e06d7896` / `4d59c64ab470f859acb8afea076d0d37ef7aa9e1`.
- Pushed branch: `origin/codex/vip-personal-product-completion-20261219`.
- Post-push fetch observed the exact same commit and tree on the remote.
- `origin/main` and local `main` remained `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` / `149c5ecf218c331f9f3bc3bc8aad684727208475`.
- Antigravity and backup refs both remained `f2829156b3250fdd2138636664ad9a2f1377114d` / `cdf07bf0da9504242c6af73e6abfb31cf20b080c`.
- Feature-worktree verifier: PASS with one unrelated `reference-pack` source/map `NOT_OBSERVED` skip; source-authorization enforcement reported `DISABLED_BY_OWNER` as required.
- High-confidence staged secret scan: no matches. Tests were not run for this documentation-only package.

## Verification and durability

CP00 is documentation-only on the campaign branch. Before push, the main-agent sync, workspace verifier, secret audit and non-force fast-forward push checks are recorded in [RECOVERY_AND_BASELINE.md](RECOVERY_AND_BASELINE.md). Remote branch identity is recorded there after push.

## Open blockers and questions

- No implementation blocker is currently known. CP01 implementation scope and acceptance criteria await the Principal Architect's ruling.
- Native independent-thread launch could not be confirmed as compatible with the repository's required exact project/worktree/base binding. CP00 investigations were performed read-only by the controller; no subagent was substituted for a native Portfolio root.
- The local RC01 launcher currently refers to the historical Antigravity worktree. This is a confirmed CP02 target, not a production change authorized by CP00.

## VIP-RUL-386 disposition

CP00 accepted and closed. CP01 is authorized under an explicit `PERSONAL_LOCAL` mode, preserving historical contracts; RUL-388 extended acceptance through T30 and RUL-389 through T38. RUL-390 recorded `CP01-DEV-001`: 5 session attempts (maximum 3), 4 model loads (maximum 3), 5 text embeddings (maximum 12), 3 successful sessions, 2 failed sessions. RUL-391 requires and records `CP01-DEV-002` for the prior public test-dependency registry request. CP01 T01–T17 now match the Architect's exact map; generated subprocess tests exercise the registered-worker stop path; integrated blocked-native execution remains NOT_OBSERVED because the production personal opener has no registered worker. Focused Python tests now pass 134, selected integration Python tests pass 68, and `xcrun swift test` passes 347 with 7 skipped. CP01 remains active pending Architect review of the integrated stop gap and final packet. No further real-model sessions or package downloads are authorized. CP03-A/B/C test-only fixes are authorized and verified. CP02 remains at design preparation only.

## VIP-RUL-392 continuation

RUL-392 approved process-isolated PERSONAL_LOCAL model execution using existing session worker teardown; CP03 was explicitly closed; CP02 bounded runtime design was released. This status was superseded by RUL-393/394 below.

## VIP-RUL-393 disposition

RUL-393 closed CP01 for engineering scheduling with CP01-DEV-001 and CP01-DEV-002 retained permanently. F02 core process-isolation architecture was accepted; abrupt parent death/orphan prevention and continuous resource enforcement transferred to CP04, installed-runtime integration to CP02, network containment to integrated qualification, transient concurrent-budget test failure to CP07, and actual supervised EG2/MPS qualification to CP08. The versioned user-owned source-release architecture was approved and CP02-A through CP02-E plus CP02-T01–T25 were authorized. Read-only CP04 architecture investigation was also authorized. No live model execution, downloads, privileged install, RC01 activation, destructive cleanup or canonical-main change was authorized.

## VIP-RUL-394 disposition and recovery checkpoint

RUL-394 accepted `c63c8e6c64120e06713d5d023ed7efbd0546b52a` / tree `cd7b9c3a17aa215a1dbabbcbc6bc8e3da7b0a476` as the campaign anchor, confirmed CP01/CP03 closed and CP02 implementation authorization active. The additional production-opener generated worker test was accepted as supplementary F02-R03 evidence. It did not close transferred CP04/CP02/CP07/CP08 reliability and qualification requirements.

Before continuing CP02, the interrupted uncommitted work was preserved outside the checkout (excluding `.build`, `__pycache__`, and `.pyc` generated output):

- `/tmp/vip-cp02-recovery-c63c8e6/tracked.patch` SHA-256 `0d96463631321ad55e3d5e5522ff775159b457e4d590dcc3274419db6c4f3dd6`.
- `/tmp/vip-cp02-recovery-c63c8e6/untracked.tar.gz` SHA-256 `05c9f3c80065b45395b1282ad4374587283af63c97880808efb077e5c1f07af9`.
- The archive includes the untracked builder/resolver/launcher source, generated tests, implementation plan, progress matrix and CP04 preliminary analysis. The tracked patch captures the two Desktop Swift files. No credential/private-key matches were found; the literal `sk-...` in the generated test is a fake secret fixture used to assert rejection.

The CP02 files remain in the worktree and have not been certified. Their inventory and contract reconciliation are in the next checkpoint section of this ledger. No hard reset, worktree removal, force push, real model call or package installation occurred.

## Controller state — VIP-RUL-394

```yaml
latest_principal_architect_ruling: VIP-RUL-394
accepted_engineering_anchor: c63c8e6c64120e06713d5d023ed7efbd0546b52a
closed_packages: [CP00, CP01, CP03]
active_implementation: [CP02]
active_read_only_investigation: [CP04]
pending_packages: [CP05, CP06, CP07, CP08]
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
```

On every resume, reconcile this record with the live Architect conversation and remote Git checkpoint before proceeding.
