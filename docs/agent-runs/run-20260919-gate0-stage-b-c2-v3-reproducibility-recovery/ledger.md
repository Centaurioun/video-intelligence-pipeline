# Run ledger — `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`

**Task:** Gate-0 Stage-B C² v3 reproducibility-recovery DESIGN + formal state reconciliation.
**Owner instruction:** design / debugging / reconciliation only. Not runtime implementation.
**Controller branch:** `controller/gate0/portfolio-v1`
**Frozen base SHA for the discovery wave:** `425d4b100d83ff42bac66817c7dc30ea0bbda78c`
**Controller worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
**Lane worktree root:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/`

## Start-of-turn synchronization (MAIN_AGENT_SYNC_PROTOCOL §3)

| Item | Observed value | Disposition |
|---|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | — |
| Current branch | `controller/gate0/portfolio-v1` | — |
| Local `HEAD` | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | — |
| `origin/controller/gate0/portfolio-v1` | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | MATCH |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — |
| `origin/main` after `git fetch --prune origin` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | MATCH |
| Ancestry `main` vs controller | merge-base `805e1e555185c3bde97e7a2cfe2b8efd31718465`; neither is ancestor of the other (53 / 167) | expected: controller is the Gate-0 portfolio branch, not a `main` derivative |
| Pre-existing tracked dirty state | none (only pre-existing untracked `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/`) | preserved, not modified |
| Sync disposition | canonical `main` == `origin/main`; controller branch == its remote | **SYNCED (start)** |

## Authority read at start

`AGENTS.md`, `docs/INDEX.md`, `docs/project/00_PROJECT_CHARTER.md`,
`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`,
`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`,
`docs/project/STATE_MAINTENANCE_PROTOCOL.md`,
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`,
`docs/gates/gate0/COORDINATOR_STATE.md`,
`docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`,
`docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`,
`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`.

## Executor model policy (this session)

Verified from `~/.dsh/settings.yaml` → `agent-default-model`:
`provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high`.

The harness `subagent` tool exposes **no** `provider` / `model` /
`reasoning_effort` override, so every child lane's effective model/reasoning is
determined by that same default and is recorded as
`deepseek-flash / high` unless a lane is explicitly dispatched with a lower
effort. `max` is not used and was not authorized.

## Lane registry

| Lane | Scope | Reasoning | Write mode | Branch | Base SHA | Status |
|---|---|---|---|---|---|---|
| A-authority-state | authority/state reconciliation | low | REVIEW_ONLY | `agent/<run>/A-authority-state` | `425d4b10` | PLANNED |
| B-tracked-history-forensics | Git-tracked Step-D forensics | high | REVIEW_ONLY | `agent/<run>/B-tracked-history-forensics` | `425d4b10` | PLANNED |
| C-local-artifact-inventory | mechanical local inventory | off | REVIEW_ONLY | `agent/<run>/C-local-artifact-inventory` | `425d4b10` | PLANNED |
| D-recovery-architecture | recovery architecture | high | REVIEW_ONLY | `agent/<run>/D-recovery-architecture` | `425d4b10` | PLANNED |
| E-authority-spec-impact | authority/spec/plan impact | high | REVIEW_ONLY | `agent/<run>/E-authority-spec-impact` | `425d4b10` | PLANNED |
| F-adversarial-security | adversarial/security review | high | REVIEW_ONLY | `agent/<run>/F-adversarial-security` | `425d4b10` | PLANNED |

## VERIFIED EFFECTIVE model/reasoning (AGENTS.md rule 21)

The harness exposes only a session-level default; there is **no per-child override** and no
child-scoped model/reasoning record. Verified from the active session record
`~/.dsh/storages/session_projcache/sessions/session-e0cc80c4-….json`:

```
modelSelection.lastUsed.provider        = deepseek-official
modelSelection.lastUsed.model           = deepseek-flash
modelSelection.lastUsed.reasoningEffort = high
```

**Disposition:** `deepseek-flash` is VERIFIED for both parent and children. Reasoning effort
is VERIFIED as the session default `high`; it is **not independently lowerable per child on
this harness**. The `off`/`low` assignments in the lane registry are therefore the
**declared task-proportional intent**, and each lane records
`effective_model_verification=NOT_OBSERVED_VIA_RUNTIME_SURFACE` for the *reasoning* component.
This is a harness-surface limitation, not a policy breach and not a blocker:
`max` was never requested or used, and every child ran at `deepseek-flash`, which satisfies
AGENTS.md rule 21's model requirement. Lanes assigned `high` are unaffected. Lanes assigned
`off`/`low` were deliberately given only mechanical or bounded-context scopes, and each was
instructed to stop with `ESCALATION_REQUIRED` rather than range beyond its assignment.

## Parent-side independent verification

`parent-verification.md` (this run directory) records the evidence the coordinator verified
directly: authority blobs, the renderer/discovery input surface read from source, script
identity across `9a76dcd`…`425d4b10`, a full-input-surface render falsification experiment, the
Homebrew formula-install-time check, and the staged-package inventory. It is parent-attributable
evidence and is deliberately separate from every lane memo.

## Lane dispositions

| Lane | Head SHA | Memo commit | Changed paths | Disposition |
|---|---|---|---|---|
| A-authority-state | `82947c9146dce04c75551889facae79d307f2796` | `82947c9` | lane memo only | **INTEGRATED** — 9 stale clauses reconciled into `COORDINATOR_STATE.md`, history preserved verbatim (verified: 0 HEAD lines missing) |
| B-tracked-history-forensics | `5a2b371a7dcc74369fa4e373f0f8899077e66afc` | `5a2b371` | lane memo only | **INTEGRATED** — all nine prior-run claims CONFIRMED; `NOT_RECONSTRUCTIBLE` for the renderer-output artifact; new defect D-4 |
| C-local-artifact-inventory | `c1d1b5eaafd817daf3aea476503b369a5b600891` | `c1d1b5e` | lane memo only | **INTEGRATED** — 48-row mechanical inventory; only 3 rows tracked; corroborates untracked staged state |
| D-recovery-architecture | `5670f2af057565ae479b5d2a2f7c63dc5cc93073` | `5670f2a` | lane memo only | **INTEGRATED (one conclusion PARTIALLY SUPERSEDED)** — capture design adopted; its "baseline unsatisfiable by any honest means" holds for the *renderer output* only, refuted for the *codesign extraction* by F + parent re-measurement |
| E-authority-spec-impact | `8233be04ea9b730ba0087f58196d246ef23ce552` | `8233be0` | lane memo only | **INTEGRATED** — plan-layer-only minimum change adopted; owner decisions OD-1…OD-3 derived from E-2/E-3 + F's identity question |
| F-adversarial-security | `1dbdd042f9a4fddc4e747a90cbcb494bdc9c9f73` | `1dbdd04` | lane memo only | **INTEGRATED** — decisive artifact-identity finding independently reproduced by the parent; V1/V2 safeguards adopted as non-weakening strengthenings; one arithmetical slip corrected (`5` → `4` read-only paths) |

**Preflight verification performed by the parent for all six lanes:**
`git diff --name-only 425d4b10 <head>` returns **exactly** the lane's own memo path for every lane,
and every lane worktree has an empty untracked listing. All six recorded matching preflight tuples
(`HEAD == base_sha`, branch exact match, clean tree).

## Contradiction resolution

Two lanes reached materially different conclusions about the baseline:

- **Lane B:** `NOT_RECONSTRUCTIBLE` — the two environment-versioned Cellar strings were never tracked.
- **Lane D:** the plan-time literal "stays unsatisfiable by any honest means".
- **Lane F:** the baseline **is** reproducible today, byte-exactly, as the `codesign` extraction of
  the signed bundle; the ledger's render variants were a category error.

**Resolution by repository evidence (not by vote).** The coordinator re-measured F's claim directly:
three independent `codesign -d --entitlements :-` invocations produced
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` — the exact Step-D baseline — and
the parsed content is identical to the renderer output `3a2c93d0…` (differing only in
serialization). Provenance is corroborated by the tracked v2 receipt (`:54–59`, `:75`, `:117`).

**Disposition:** F is **CORRECT** about artifact identity. B and D are **CORRECT about their own
subject**: the *renderer output* cannot be reconstructed (`NOT_RECONSTRUCTIBLE`), and the *render
input* was never retained. The three findings are compatible once the two artifacts are separated.
`parent-verification.md` §4 records the coordinator's independent reproduction; the design's §2.4
records the reconciliation. **The historical failure is not rewritten and the blocker token is not
erased** — its *scope* is corrected and re-scoped explicitly, which is itself an owner-visible
change (OD-1).

## Deterministic/static checks (before the certification wave)

| Check | Result |
|---|---|
| Every path referenced by the design exists | **FAILED as written** — the check passed 15/15 for the authority/source paths it enumerated but did **not** include the run's own `lanes/` memos, which were not in the frozen tree. Independently caught by C1 (B-1) and C3 (B4). Corrected by integrating all nine memos; see the remediation record below |
| Plan `:71` "(Task 3 step 7)" dangling cross-reference | **CONFIRMED DANGLING** — Task 3 Step 7 is the commit step; zero `entitle` hits in the Task-3 body |
| `COORDINATOR_STATE.md` diagnostic pointer absent on the controller branch | **CONFIRMED** — tracked on `origin/main` only (blob `3c94c42ca9c4141dce0bb663fed34ba09aff7b46`); annotated |
| History preservation of `COORDINATOR_STATE.md` | PASS — 0 of 41 pre-turn non-empty lines missing; insertions only |
| Placeholder/TODO scan on all new artifacts | PASS — 0 executable placeholders (the single grep hit is this table's own row label) |
| Duplicate headings in the design | PASS — none |
| Referenced owner-fix commit `53b9087` (Package 1+) | VERIFIED |
| Python suite at controller head | `1028 passed, 2 deselected, 0 failed` (reproduced independently by C2) |
| v3 falsifier + verdict slice | `55 passed` (reproduced independently by C2; not previously in a tracked artifact — see design §13 E-9) |
| `scripts/verify-workspace.sh` | exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; **no new failure** |

## Certification generation 1

**Frozen SHA:** `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`
(commit `docs(gate0): reconcile stale coordinator state and record the v3 reproducibility-recovery design`).

| Certifier | Reasoning | Branch | Base SHA | Head SHA | Memo commit | Verdict |
|---|---|---|---|---|---|---|
| C1-authority-conformance | high | `cert/<run>/C1-authority-conformance` | `958fc4f6` | `282355bd6315047d8188d0e9e1d7ec364360a329` | `282355b` | **NOT_CERTIFIED** |
| C2-reproducibility-evidence | high | `cert/<run>/C2-reproducibility-evidence` | `958fc4f6` | `151e26cdca272b4ba9ad8f1184db492c2c315dde` | `151e26c` | **CERTIFIED_WITH_COMMENTS** |
| C3-security-nonweakening | high | `cert/<run>/C3-security-nonweakening` | `958fc4f6` | `428a7e00849f5cda862d92d7034175e3314ef147` | `428a7e0` | **NOT_CERTIFIED** |

All three independently reproduced the decisive identity measurement
(`codesign` extraction = `c6e5d058…`; renderer output = `3a2c93d0…`; parsed-equal, raw-distinct).
All three preflights matched `958fc4f6` with clean trees and memo-only diffs.

**Union of justified blockers (parent-resolved once):**

| Blocker | Raised by | Verified by parent | Resolution |
|---|---|---|---|
| B-1/B4 — the six discovery lane memos cited throughout the design are absent from the frozen tree; the ledger's "paths exist 15/15" is false | C1, C3 | **CONFIRMED mechanically** — `git ls-tree -r 958fc4f6 -- <run>/lanes` returned 0 entries; all nine memo commits were non-ancestors of the freeze | FIXED — nine memos cherry-picked into the controller branch |
| B-2 — V1/V2 declared "required additions" but granted by no owner decision, and arguably excluded by OD-3's "no v3 predicate change" clause | C1 | CONFIRMED as an internal authorization gap | FIXED — explicit layer distinction in §6, scope clarification in OD-3, new **OD-8** grant/decline |
| B1 (C3) — declared strengthenings/guards exist only as §8 failure codes, unbound to any step or artifact | C3 | CONFIRMED | FIXED — §5.2 gains C7a/C9a/C9b; §8 fully bound step-by-step; §5.6 allowlist |
| B2 (C3) — V1 has no host surface; the measured bundle has no durable home, violating the design's own §5.1 | C3 | CONFIRMED (verifier walk is a `NEEDS_WORK` stub; A13 is a digest only) | FIXED as disclosure + decision — §6 disclosure, §9 R9/R10, new **OD-9**; generation-B wording no longer claims V1 protection |
| B3 (C3) — C9's allowlist undefined and the generation-B discovery argv unspecified, so read-scope widening is undetectable | C3 | CONFIRMED | FIXED — §5.6 permitted/forbidden key sets with allowlist closure; A5 records the exact argv and output-root source |
| B5 (C3) — Tier 0's `BASELINE_INPUT_EXISTS` is unenforceable by the unchanged tools | C3 | **CONFIRMED mechanically** — `discover-host.py:126` `write_text` and `render-entitlements.py:26` `write_bytes` both truncate, no `O_EXCL` | FIXED — §5.7 states the limitation and re-scopes the property as procedural at Tier 0, machine-enforced at Tier 1 |
| G-1 (C2, highest) — §5 never bound the **signed** entitlement bytes to the frozen render | C2 | CONFIRMED (`build-app.sh:11–12` re-renders into `$ENTITLEMENTS`, then `:19` signs it) | FIXED — normative **C7a pre-sign byte binding** + `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| G-2…G-8 (C2) — wiring, control-specification and enforcement gaps | C2 | CONFIRMED | FIXED — see design §14 |
| "9 entries" → 8; `hosts_digest`/bundle-id attribution; `:75` vs `:117`; plan line drift; plan rev-1–3 under-claim | C2 | CONFIRMED | FIXED — design §13 E-1…E-6 |
| Process concern: the design author also reconciled the global state surface it authors | C1 | RECORDED | NOT self-cleared — recorded as a residual process item in both the design (§14) and `COORDINATOR_STATE.md`; an independent reconciliation pass remains recommended |

**Remediation generation:** 1 of the protocol maximum of 2.

<!-- MAIN-AGENT SECTION: dispositions, synthesis, certification wave, final report
     are appended below as the run progresses. Child lanes must not edit this file. -->
