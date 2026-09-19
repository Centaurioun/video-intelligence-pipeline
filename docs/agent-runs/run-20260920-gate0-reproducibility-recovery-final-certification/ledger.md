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

## 6. Parent independent checks (`§8` of the owner instruction)

| Check | Result |
|---|---|
| Controller frozen SHA | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `7be6105dd7d89627006805ae371f3178f49a95ec` at wave start — **PASS**, no `FINAL_CERTIFICATION_BLOCKED_BASE_MOVED` |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, equal to local `main` — **PASS** |
| Design blob / sha256 | `de0e1ebabad696593421105972db8c959ec7c1d5` / `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`, 932 lines — **PASS** |
| Spec blob (C² revision 6) | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` — **PASS** |
| Plan blob (revision 9) | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f`; unchanged from `7de380f` through `7be6105d` — the final remediation did not rewrite the frozen plan — **PASS** |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — **PASS** |
| Recovery ledger / memo ancestry | ledger + `parent-verification.md` introduced at `958fc4f`; 9 memos at `44c33c4`; 12 memos at `7be6105d`. Each memo's bytes at HEAD are identical to its own lane commit (12/12) — **PASS (content-preserving integration; the lane commits themselves are not ancestors of HEAD and that is recorded, not glossed)** |
| All expected lane evidence present | 6 discovery + 3 gen-1 + 3 gen-2 memos + ledger + `parent-verification.md` — **PASS** |
| No runtime-code change `425d4b10`→`7be6105d` | `git diff 425d4b1 7be6105d -- src/ scripts/ tests/ schemas/ macos/` empty — **PASS** |
| No canonical-main modification | `main` == `origin/main` == `e551bec…`; no commit of this turn touches `main` — **PASS** |
| No live-run artifact | `docs/gate0/macos-stage-b-c2-v3-receipt.md` absent at every commit; `git ls-files docs/gate0/runs` empty; `.stage-b-build/output/` empty; `live_v3_probe_executed: False` — **PASS** |
| No Gate promotion | spec §51 `:1779/:1781/:1783`; maturity `M3_SYNTHETIC_READY`; Stage B `NEEDS_WORK` — **PASS** |
| No Stage-B `CERTIFIED_CANDIDATE_SHA` | absent from spec, code and artifacts — **PASS** |
| Test-evidence claims correctly attributed | parent reproduced `1028 passed, 2 deselected`, the v3 falsifier+verdict slice `55 passed`, the three historical workspace-verifier `FAIL` lines and `PASS high-confidence secret scan` — **PASS with one qualification (non-blocking comment NB-1 in `closeout.md`)** |
| OD-1…OD-9 present and non-contradictory | all nine present and typed — **PRESENT: PASS. NON-CONTRADICTORY: FAIL** (`OD-3`'s M1 mechanism contradicts §5.7b/§7; blocker MB-6) |
| Design states it is not implementation authority | `:3–4`, `:34–35` — **PASS** |
| Parent reproduction of the decisive measurement | `codesign -d --entitlements :-` on the pre-existing bundle = `c6e5d058…` 2/2; renderer output = `3a2c93d0…`; parsed-equal, raw-distinct; keys exactly the three allowed; 4 read-only + 1 read-write; `https://` vs `http://` headers — **PASS** |
| **PARENT_INDEPENDENT_CHECK overall** | **FAIL** — MB-1, MB-2, MB-6 and MB-7 are parent-confirmed material defects |

Full detail: `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`.

## 7. VERIFIED EFFECTIVE model/reasoning (AGENTS.md rule 21)

Verified by the parent from the runtime surface available to this harness:

```
~/.dsh/settings.yaml            agent-default-model: provider=deepseek-official
                                                     model=deepseek-flash
                                                     reasoningEffort=high
session record (DSH_SESSION_ID=session-3013e07e-…)
  record.rows.modelSelection.val.lastUsed  = deepseek-official / deepseek-flash / high
  record.rows.subagentModelSelectionPolicy = null
  record.rows.subagentCatalog              = childId, createdAt, mode, label only
```

**Disposition.** `deepseek-flash` is **VERIFIED** for the parent and, because
`subagentModelSelectionPolicy` is `null` and no per-child model field exists, for every child lane.
`deepseek-max` was never requested and appears as no executed model value. **Per-child reasoning is
`NOT_OBSERVED`:** the runtime exposes no child-scoped model/reasoning attribute, so the declared
`high` for each certifier is the session default applied to the children, not an independently
observed per-child record. This limitation is recorded honestly rather than asserted away. No lane
reported `ESCALATION_REQUIRED`, and no lane was assigned `off`/`low`.

## 8. Certification wave results

| Lane | Reasoning (declared = session default) | Base SHA | Head SHA | Memo commit | Verdict |
|---|---|---|---|---|---|
| `FC1-authority-spec-conformance` | `high` | `7be6105d` | `8577bd050262b60c959e7b39776272a0179bb356` | `8577bd0` | **NOT_CERTIFIED** |
| `FC2-reproducibility-evidence` | `high` | `7be6105d` | `002a6148a159e0f5cab3f9ce50c56f4c4120f6f5` | `002a614` | **NOT_CERTIFIED** |
| `FC3-security-nonweakening` | `high` | `7be6105d` | `222815f9b62c3d0a9f75fab86d984330b9fd4eef` | `222815f` | **NOT_CERTIFIED** |
| `FC4-state-process-reconciliation` | `high` | `7be6105d` | `ee1dd92033dda1792a81069c943b593fcd927405` | `ee1dd92` | **STATE_RECONCILIATION_NOT_ATTESTED** |

**Parent verification of every preflight.** For each lane,
`git diff --name-only 7be6105d..<head>` returned **exactly** that lane's own memo path, the untracked
listing was empty, the tracked-dirty listing was empty, the branch was the assigned lane branch, and
the worktree was never the canonical controller worktree nor `main`. All four lattice preflight
tuples matched. All four memo commits are single-parent children of `7be6105d`.

**Integration disposition.** All four lanes: **INTEGRATED**. Memo bytes at the controller branch are
byte-identical to each lane's own memo commit (verified 4/4). No lane proposed a candidate change, so
no candidate disposition was required. No majority vote was taken; blocker materiality was verified
by the parent against repository evidence. **No blocker was repaired.**

**Union of justified material blockers (7):** MB-1 false design-integrity anchor in
`COORDINATOR_STATE.md:58` plus a `FIXED` declaration for a condition that remains open; MB-2 the
design's self-represented certification provenance is wrong and its own uncertified status is not
reachable from it; MB-3 §2.4's OD-1(a) corroboration is contradicted by the plan revisions it cites
and by its own §13 E-5; MB-4 §5.7 C7a's `EVIDENCE_NOT_RETAINED` row is unsatisfiable at C7a and is
bound to C7a by §5.7 but to C12 by §8; MB-5 the pre-build anchor's anti-laundering property is
asserted but not delivered; MB-6 OD-3/M1 still authorizes superseding the only baseline-relative
anti-widening predicate that §5.7b requires be retained; MB-7 the new load-bearing A16 contradicts
§5.5's generation-separation rule. Each is stated with its evidence in `closeout.md`.

## 9. Closeout

**PRIMARY_DISPOSITION: `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`**

The rule is `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_CERTIFIED` only if all four lanes certify and the
parent's independent checks find no material blocker. FC1, FC2 and FC3 returned `NOT_CERTIFIED`,
FC4 returned `STATE_RECONCILIATION_NOT_ATTESTED`, and the parent check returned `FAIL`. No
intermediate label is used.

**Write scope actually used (certification-only).** On `controller/gate0/portfolio-v1` this run added
only: this ledger; the four `lanes/FC*.md` memos; and `closeout.md`. **Not modified:** the recovery
design under certification, `COORDINATOR_STATE.md`, any specification, any implementation plan,
runtime code, scripts, tests, schemas, or canonical `main`.

**No remediation generation was opened.** The blocker set is recorded and preserved for a later,
separately authorized turn.

**Owner decisions still required:** `OD-1`…`OD-9` (all nine). `OD-3`'s mechanism framing needs
correction before it is put to the owner (MB-6). `IMPLEMENTATION_AUTHORIZED = NO`;
`LIVE_PROBE_AUTHORIZED = NO`.

**End sync (`MAIN_AGENT_SYNC_PROTOCOL.md` §5/§9).** Recorded as observed facts at each step, not as
claims about the current branch tip (a commit cannot record its own hash; asserting an unrecorded
anchor is exactly defect MB-1):

| Item | Observed value |
|---|---|
| Start local SHA / remote (controller) | `7be6105dd7d89627006805ae371f3178f49a95ec` / `7be6105d…` — MATCH; disposition `SYNCED (start)` |
| Start local `main` / `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` / `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — MATCH |
| Pre-existing dirty state | no tracked modifications; pre-existing untracked `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` preserved untouched |
| Certification-only commits added on `controller/gate0/portfolio-v1` | `32d5875` (run ledger opened), `6e478e1` (FC3/FC4 memos), `5a488bd` (FC1/FC2 memos), `e14cae6` (closeout + finalized ledger) |
| Closeout-bearing commit SHA | `e14cae605db89a575109c2b105528fc2d637194d` |
| Post-push equality after `e14cae6` | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `e14cae6` — verified by `git fetch --prune origin` + `git rev-parse` |
| Canonical `main` after all commits | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, equal to `origin/main`, **unchanged** — no commit of this turn touches `main` |
| Pre-push verifier | `scripts/verify-workspace.sh` — exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; **no new failure** |
| Pushed-state verifier | `scripts/verify-workspace.sh --require-pushed` — same three historical `FAIL` lines + secret-scan `PASS`; no new failure |
| Secret audit | tracked-file high-confidence scan empty |
| Push | fast-forward, non-force (`7be6105..e14cae6  controller/gate0/portfolio-v1`) |
| Final sync state | `SYNCED` (controller branch local == remote); canonical `main` local == remote, untouched. Lane branches are local-only by policy and were deleted after evidence integration. |

**Lane lifecycle and closure (`SUBAGENT_LANE_PROTOCOL.md` §8).** All four lanes reached
`HANDOFF_READY` → `INTEGRATED` and are **`CLOSED` / `COMPLETED_INACTIVE`**: each returned a terminal
handoff, each memo was verified and integrated (bytes identical to the lane commit), and no lane was
reused. The four transient lane worktrees were removed and the four local lane branches deleted only
**after** the memos were confirmed durable on `origin/controller/gate0/portfolio-v1`. No lane proposed
a candidate change. No blocker was repaired.
