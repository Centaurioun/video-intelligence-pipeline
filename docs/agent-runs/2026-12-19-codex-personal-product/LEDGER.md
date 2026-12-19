# Codex Personal Product Campaign Ledger

| Package | Authorization | Status | Evidence pointer |
|---|---|---|---|
| CP00 — Bootstrap, preservation and repository succession | `VIP-RUL-385`, accepted by `VIP-RUL-386` | Closed | [RECOVERY_AND_BASELINE.md](RECOVERY_AND_BASELINE.md), local preservation checkpoint recorded there |
| CP01 — Personal-use authority simplification | `VIP-RUL-386` through `VIP-RUL-392` | F02 supervised model worker implementation active; real EG2 runtime intentionally NOT_OBSERVED; no additional live model use authorized | [CP01 plan](../../superpowers/plans/2026-12-19-cp01-personal-runtime-authority.md), [acceptance matrix](CP01_ACCEPTANCE_MATRIX.md), [CP01-DEV-001](CP01-DEV-001_LIVE_SESSION_BUDGET_EXCEEDED.md), [CP01-DEV-002](CP01-DEV-002_UNAPPROVED_TEST_DEPENDENCY_NETWORK_ACCESS.md) |
| CP02 — Durable runtime independence | `VIP-RUL-386` and `VIP-RUL-392` | Bounded source-release architecture design recorded; implementation pending design review | [CP02/CP03 preparation](CP02_CP03_PREPARATION.md), [RUL-392 evidence](CP01_F02_AND_CP02_DESIGN.md) |
| CP03 — Baseline regression remediation | `VIP-RUL-391` and `VIP-RUL-392` | Closed by `VIP-RUL-392`: exact eight 8/8, selected baseline comparison 28F/36P, candidate targeted selection 68/68 with documented `--import-mode=importlib` | [CP02/CP03 preparation](CP02_CP03_PREPARATION.md) |
| CP04 — Concurrent Desktop and MCP | Future ruling required | Not started | — |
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

RUL-392 approved process-isolated PERSONAL_LOCAL model execution using existing session worker teardown; CP03 was explicitly closed; CP02 bounded runtime design was released. The source-release recommendation and detailed requirements are in `CP02_CP03_PREPARATION.md`. F02 implementation is underway and not yet accepted. Generated tests currently exercise worker dispatch, blocked construction/inference termination, resident worker reuse and crash failure. The actual EG2 loader is intentionally not executed. No actual model execution or package downloads are authorized.
