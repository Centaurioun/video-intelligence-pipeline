# Run ledger — `run-20260920-gate0-reproducibility-recovery-final-certification`

**Task:** independent FINAL certification of the Gate-0 Stage-B C² v3 reproducibility-recovery
design at the frozen revision `7be6105dd7d89627006805ae371f3178f49a95ec`.

**Owner authorization (extra generation).** The owner explicitly authorized ONE additional
independent final certification generation beyond the normal two-remediation-generation budget in
`SUBAGENT_LANE_PROTOCOL.md` §10.4. The authorization is **strictly** for: independent review;
evidence verification; durable certification memos; certification ledger/closeout documentation.
It does **not** authorize remediation, editing the recovery design, implementation,
implementation planning, live Stage-B execution, provider/network activity, model download,
dependency installation, entitlement/signing widening, or Gate promotion.

**Repository root (controller worktree):** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
**Controller branch:** `controller/gate0/portfolio-v1`
**Lane worktree root:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/`

## 1. Object under review

| Item | Value |
|---|---|
| `CERTIFIED_FROZEN_SHA` | `7be6105dd7d89627006805ae371f3178f49a95ec` |
| Design file | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| Design git blob | `de0e1ebabad696593421105972db8c959ec7c1d5` |
| Design sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` |
| Design revision commit | `7be6105` — `docs(gate0): apply final certification remediation to the reproducibility-recovery design` |
| Governing C² spec blob | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` (revision 6) |
| v3 implementation plan blob | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` (revision 9) |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| `COORDINATOR_STATE.md` blob at freeze | `7b1880e5dbd8444b9761c7487074fac6fe855e92` |
| Recovery run ledger blob | `a113465d457389702d63f13b555c28d562d819c6` |
| Recovery `parent-verification.md` blob | `985c4269db45ca7f36acd01bc80db10a1f5e90e5` |

## 2. Start-of-turn synchronization (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed value | Disposition |
|---|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | — |
| Current branch | `controller/gate0/portfolio-v1` | — |
| Local `HEAD` | `7be6105dd7d89627006805ae371f3178f49a95ec` | — |
| `origin/controller/gate0/portfolio-v1` after `git fetch --prune origin` | `7be6105dd7d89627006805ae371f3178f49a95ec` | **MATCH** |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — |
| `origin/main` after fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| Pre-existing tracked dirty state | none (`git status --porcelain -uno` empty) | preserved |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` | preserved, not modified |
| Sync disposition | canonical `main` == `origin/main`; controller branch == its remote | **SYNCED (start)** |

**Base-move check (§2 of the owner instruction).** At the start of this certification the Gate-0
controller had **not** advanced beyond the frozen SHA: local `HEAD` and
`origin/controller/gate0/portfolio-v1` were both exactly
`7be6105dd7d89627006805ae371f3178f49a95ec`. No `FINAL_CERTIFICATION_BLOCKED_BASE_MOVED` condition
exists. The only commits this run adds to the controller branch are certification-only commits
created **after** the frozen base was recorded (this ledger and the lane memos).

## 3. Executor model policy (this session)

Intended (declared): parent `deepseek-flash` / reasoning `high`; certifier children
`deepseek-flash` / reasoning `high`. `deepseek-max` is **not** used and was **not** authorized.

Effective values are established below in §7 ("VERIFIED EFFECTIVE model/reasoning").

## 4. Lane registry (frozen wave base = `7be6105d`)

| Lane | Question | Reasoning | Write mode | Branch | Base SHA |
|---|---|---|---|---|---|
| `FC1-authority-spec-conformance` | Is the final design legitimate under the actual authority stack? | high | REVIEW_ONLY | `cert/run-20260920-.../FC1-authority-spec-conformance` | `7be6105d` |
| `FC2-reproducibility-evidence` | Are the factual/procedural claims behind the final design reproducible and non-vacuous? | high | REVIEW_ONLY | `cert/run-20260920-.../FC2-reproducibility-evidence` | `7be6105d` |
| `FC3-security-nonweakening` | Does the recovery avoid laundering Generation A or weakening any predicate? | high | REVIEW_ONLY | `cert/run-20260920-.../FC3-security-nonweakening` | `7be6105d` |
| `FC4-state-process-reconciliation` | Is the formal Gate-0 state honestly and independently represented? | high | REVIEW_ONLY | `cert/run-20260920-.../FC4-state-process-reconciliation` | `7be6105d` |

Each lane is permitted to write **only** its own memo path
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/<lane_id>.md`.
No lane may edit the recovery design, the specification, the implementation plan,
`COORDINATOR_STATE.md`, runtime code, tests, schemas, or scripts.

## 5. Allowed writes for this certification turn

The parent may write **only** certification documentation on the Gate-0 controller branch:

- this run ledger (`docs/agent-runs/<run_id>/ledger.md`);
- `lanes/FC1-authority-spec-conformance.md`, `lanes/FC2-reproducibility-evidence.md`,
  `lanes/FC3-security-nonweakening.md`, `lanes/FC4-state-process-reconciliation.md`;
- the final certification closeout record.

The parent must **not** modify the recovery design, `COORDINATOR_STATE.md`, any spec, any
implementation plan, runtime code, scripts, tests, schemas, or canonical main.

## 6. Parent independent checks

*(completed at closeout — see §9)*

## 7. VERIFIED EFFECTIVE model/reasoning (AGENTS.md rule 21)

*(completed at closeout — see §9)*

## 8. Certification wave results

*(completed at closeout — see §9)*

## 9. Closeout

*(completed at closeout — see §9)*
