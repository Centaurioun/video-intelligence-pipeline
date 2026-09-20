# Run ledger — `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`

**Task:** ONE independent final recertification generation of the **remediated** Gate-0 Stage-B C² v3
reproducibility-recovery design, frozen at
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`.

**Owner authorization:** certification-only. Authorized: independent review, local evidence
verification, certification memos, certification ledger/closeout documentation. **Not** authorized:
remediation, design edits, implementation, implementation planning, live Stage-B execution,
provider/network activity, model download, dependency installation, entitlement/signing widening,
Gate promotion, protected/archive media. **If a blocker is found: record it and stop. Do not fix it.**

**Controller branch:** `controller/gate0/portfolio-v1`
**Controller worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
**Lane worktree root:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/`

## 1. Start-of-turn synchronization (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed value | Disposition |
|---|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | — |
| Current branch | `controller/gate0/portfolio-v1` | — |
| Local `HEAD` at turn start | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | — |
| `origin/controller/gate0/portfolio-v1` after `git fetch --prune origin` (fetch exit 0) | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | **MATCH** |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — |
| `origin/main` after fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| Pre-existing tracked dirty state | none (`git status --porcelain -uno` empty) | preserved |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` | preserved, not modified |
| Sync disposition | controller == its remote; canonical `main` == `origin/main` | **SYNCED (start)** |

**No `FINAL_RECERTIFICATION_BLOCKED_BASE_MOVED` condition.** The controller branch had not moved
before this certification began.

**Frozen certification base (immutable object under review):**
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`. Every certifier lane starts from exactly this SHA.

## 2. Subject of certification (parent-verified at the frozen base)

| Item | Expected | Observed | Result |
|---|---|---|---|
| Design path | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` | present | **PASS** |
| Design git blob | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | **PASS** |
| Design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` (worktree and `git show HEAD:`) | **PASS** |
| Design line count | 1593 (remediation ledger §10) | 1593 | **PASS** |
| Design size | — | 162597 bytes | recorded |
| Governing C² spec blob (rev 6) | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | **PASS** |
| Frozen v3 plan blob (rev 9) | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` | **PASS** |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | **PASS** |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **PASS** |

## 3. Executor model policy (this session)

Declared intent: parent/coordinator `deepseek-flash` / reasoning `high`; **every certifier lane**
`deepseek-flash` / reasoning `high` (certification is an explicitly `high` class under
`AGENTS.md` rule 21 and `SUBAGENT_LANE_PROTOCOL.md` §2). `deepseek-max` is **not** authorized and is
**not** used. Effective values are recorded in §7.

## 4. Lane registry (frozen wave base = `e241d4ee`)

Each lane is `REVIEW_ONLY`: it may write **only** its own memo path
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/<lane_id>.md`.
No lane may edit the recovery design, `COORDINATOR_STATE.md`, the spec, the plan, runtime code, tests,
schemas, or scripts.

| Lane | Question | Reasoning | Write mode | Branch | Base SHA |
|---|---|---|---|---|---|
| `RC1-authority-provenance-owner-decision` | Do MB-1, MB-2, MB-3, MB-6, MB-7 close — authority, provenance, integrity anchor, OD-1(a)/(b) and A16 semantics? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC1-authority-provenance-owner-decision` | `e241d4ee` |
| `RC2-evidence-lifecycle-reproducibility` | Do MB-4, MB-5 and the related RD findings close — is the normative capture→`S`→build→C7c→`E`→C12 lifecycle executable and non-launderable? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC2-evidence-lifecycle-reproducibility` | `e241d4ee` |
| `RC3-security-adversarial-nonweakening` | Can the remediated design be attacked — laundering, entitlement widening, OD-1(a)+OD-3/M1, caller-authored truth, V1/V2 overclaim? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC3-security-adversarial-nonweakening` | `e241d4ee` |
| `RC4-state-review-completeness` | Is the state surface reconciled, the remediation chronology correct, and is every MB/NB/O/RD item genuinely closed or genuinely non-material? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC4-state-review-completeness` | `e241d4ee` |

## 5. Allowed writes for this turn

The parent may write only, on `controller/gate0/portfolio-v1`:

- this run ledger;
- `lanes/RC1-*.md`, `lanes/RC2-*.md`, `lanes/RC3-*.md`, `lanes/RC4-*.md` (lane-owned, integrated
  byte-identically by the parent);
- a final recertification closeout.

**Not modified by this turn:** the design under review, `COORDINATOR_STATE.md`, the C² spec, the v3
plan, runtime code (`src/`, `scripts/`, `tests/`, `schemas/`, `macos/`), canonical `main`.

<!-- MAIN-AGENT SECTION: lane verification, parent independent verification, deterministic regression
     checks, final disposition and closeout are appended below as the run progresses. Child lanes must
     not edit this file. -->
