# Hierarchical Orchestration Refinement — Pass 2

**Status:** planning-only second refinement pass.  
**Branch:** `planning/superpowers-orchestration-v2`  
**Input design:** `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design.md`

This pass re-examines the first Superpowers-informed design specifically for failure containment, Git topology, controller coordination, local-resource interference, and pilot complexity.

## Executive delta

The largest new improvement is:

> **During the first multi-controller pilot, keep canonical `main` frozen at the verified pre-pilot SHA and integrate accepted controller milestones into a dedicated portfolio integration branch. Merge/promote that branch to `main` only after whole-portfolio certification and user-approved final integration.**

This is safer than continuously advancing `main` while several controllers are still active, and it makes rollback nearly trivial: abandon the integration branch and return to the immutable freeze point.

The second major improvement is:

> **Do not require a permanently running third “Portfolio Integrator Codex” in the first pilot. Start two maximally disjoint controllers from one frozen base, let them produce immutable milestones, then run one integration/certification session. Introduce a continuously active integrator only if the pilot proves the extra coordination is worth it.**

---

# Cycle 1 — Canonical-main churn vs integration-branch isolation

## Prior design

One Portfolio Integrator was the sole writer to canonical `main`, integrating milestones while controllers continued.

## Problem

Even with one writer, frequent main advancement causes active controllers to age against a moving base and increases stale revalidation. More importantly, a new orchestration experiment should not make the stable branch itself the experiment surface.

## Refinement

For the pilot:

```text
freeze/main-sha
      │
      ├── controller/g0/<run>
      ├── controller/g3-or-g1/<run>
      └── portfolio/integration/<run>
```

Rules:

- `main` remains unchanged during the bounded pilot except for unrelated emergency/user-directed work.
- Portfolio integration branch starts exactly from freeze SHA.
- Accepted controller milestone SHAs are integrated only into the portfolio integration branch.
- Whole-portfolio tests/certification run there.
- Final promotion to `main` is a separate explicit integration decision.
- If `main` advances externally during the pilot, record `BASE_MAIN_ADVANCED`; do not silently rebase the whole experiment.

## Result

The multi-controller experiment becomes a reversible branch experiment instead of a live-main migration.

---

# Cycle 2 — Pilot integrator complexity

## Prior design

Potentially run controller A, controller B, and a live Portfolio Integrator simultaneously.

## Problem

That introduces three new moving parts before we know whether two controllers themselves produce useful speedup.

## Refinement

Pilot 1 uses **deferred portfolio integration**:

1. freeze base;
2. launch exactly two disjoint controller sessions concurrently;
3. each pushes immutable milestone(s) to its own remote controller branch and issue;
4. when both reach terminal pilot milestone, launch one Portfolio Integrator session;
5. integrate into portfolio integration branch;
6. certify;
7. compare wall-clock/rework against baseline.

If controllers later need to consume each other's newly integrated outputs in real time, Phase 2 may introduce a continuously active Portfolio Integrator.

## Result

We test the minimum new topology that can demonstrate multi-Codex benefit.

---

# Cycle 3 — Git worktree lifecycle and protection

## Gap

Many controllers/children can create dozens of linked worktrees. Accidental prune/cleanup during a long run could destroy administrative linkage or uncommitted evidence.

## Refinement

Portfolio Integrator/controller setup records every active worktree in its manifest. Long-lived controller worktrees may be protected with Git's worktree lock mechanism where supported:

```text
git worktree lock --reason "active portfolio run <id> controller <id>"
```

Rules:

- worktrees are created outside the canonical source tree or in a verified ignored directory;
- active controller worktrees are never pruned/removed by another controller;
- `git worktree prune`, aggressive gc, reflog expiry, and branch deletion are Portfolio-level cleanup operations only after durable disposition;
- child worktrees are closed aggressively after evidence is integrated into controller branch;
- controller worktrees remain until portfolio disposition/final integration is complete.

Official Git documentation confirms linked worktrees have distinct administrative state and can be explicitly locked against pruning.

## Result

High controller count cannot turn cleanup into a competing destructive process.

---

# Cycle 4 — GitHub coordination without a shared-write hot spot

## Gap

If all controllers update one shared portfolio ledger or coordination branch, the coordination mechanism itself becomes a write-conflict hot spot.

## Refinement

Use **mailbox-style ownership**:

### Controller owns

- its remote controller branch;
- its own GitHub controller issue;
- its controller ledger/receipts under its assigned path.

### Portfolio Integrator owns

- portfolio issue;
- integration branch;
- portfolio manifest/integration ledger;
- shared-contract registry.

Controllers never edit Portfolio-owned files. They publish status through their own issue comments and immutable milestone commits.

Portfolio Integrator reads controller mailboxes/issues and records decisions centrally.

## Result

GitHub becomes durable coordination memory without multi-writer coordination files.

---

# Cycle 5 — Resource scheduling as leases, not advice

## Gap

The first design introduced separate resource budgets but did not define how controllers avoid racing for those resources.

## Refinement

Portfolio manifest assigns **resource lease ranges** per controller for the pilot:

```text
controller_child_ceiling
candidate_writer_ceiling
heavy_test_slots
ffmpeg_slots
temp_root
output_root
cache_root
port_range (if any)
```

Controllers may subdivide their allocation among children but cannot exceed it.

If a controller has unused heavy-test capacity, another controller does not automatically take it during Pilot 1. Dynamic lease borrowing is deferred until after the simple static-allocation pilot proves stable.

Why: static leases are easier to reason about and attribute during the first experiment.

## Result

Pilot performance problems can be attributed to known allocations rather than dynamic hidden contention.

---

# Cycle 6 — What gets integrated into main after planning

## Gap

The user wants all good/bad research preserved, but canonical main should remain operationally clear.

## Refinement

Use three persistence tiers:

### Tier A — canonical authority (eventual `main`)

Only accepted live process contracts:

- revised `AGENTS.md` sections;
- revised `SUBAGENT_LANE_PROTOCOL.md`;
- task-packet contract/template;
- accepted Portfolio Controller Protocol;
- concise decision register/rejected-alternative summary as needed.

### Tier B — durable planning history (`planning/*` branches)

Full brainstorming, six-cycle audits, comparative approaches, raw research notes, superseded drafts.

### Tier C — run evidence (controller/integration branches + GitHub issues)

Actual pilot manifests, receipts, lane memos, metrics, canary evidence.

Do not merge every exploratory note to `main`; preserve it on planning branches and reference exact SHAs when needed.

## Result

Nothing useful is lost, but `main` does not become a notebook dump.

---

# Revised Pilot 1 topology

```text
                       frozen main SHA + freeze tag + bundle
                                      │
              ┌───────────────────────┴────────────────────────┐
              │                                                │
              ▼                                                ▼
     Controller A worktree                           Controller B worktree
     controller/<scopeA>/<run>                       controller/<scopeB>/<run>
        8–12 useful children                            8–12 useful children
              │                                                │
      immutable milestone A                           immutable milestone B
              │                                                │
              └───────────────────────┬────────────────────────┘
                                      ▼
                        Portfolio Integrator session
                        portfolio/integration/<run>
                                      │
                      whole-portfolio tests/certifiers
                                      │
                         user integration decision
                                      │
                                    main
```

Pilot 1 does **not** need a permanently running third controller.

---

# Updated final recommendation

1. Finish planning while Issue #12 runs.
2. Wait for Issue #12 terminal state.
3. Reconcile planning branch to actual terminal repository.
4. Freeze/backup.
5. Characterize actual concurrency.
6. Explicitly authorize selected preparatory packets.
7. Start **two-controller, frozen-main, deferred-integration pilot**.
8. Integrate/certify on dedicated portfolio integration branch.
9. Measure net speedup/rework.
10. Only then decide whether to:
   - raise child limits;
   - add a third/fourth controller;
   - introduce live continuous Portfolio Integrator;
   - create a reusable rolling-frontier skill.

## Pass-2 verdict

**IMPROVED — prefer frozen-main + integration-branch pilot over live-main integration.**

This reduces both rollback risk and stale-base churn while still testing the user's core idea: multiple Codex controllers and many subagents doing broad independent work simultaneously.
