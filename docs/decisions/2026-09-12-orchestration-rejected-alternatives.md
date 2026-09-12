# Orchestration Rejected Alternatives and Reconsideration Triggers

**Status:** planning history / decision memory.  
**Branch:** `planning/superpowers-orchestration-v2`

Purpose: preserve ideas that were considered and rejected so later sessions do not repeatedly rediscover and re-argue the same alternatives without new evidence.

A rejected option may be reconsidered only when its named trigger changes.

---

## R01 — “Always keep exactly 24 subagents active”

**Decision:** rejected.

**Why:** optimizes visible agent count rather than elapsed time; creates duplicate/conflicting work when the ready frontier is smaller than capacity.

**Replacement:** maximize **useful saturation** of authorized dependency-safe work.

**Reconsideration trigger:** none as a fixed quota. Higher ceilings remain valid when useful work exists.

---

## R02 — Coarse global waves as the default scheduler

**Decision:** rejected as default.

**Why:** one slow sibling can idle unrelated capacity and delay newly unblocked tasks.

**Replacement:** continuous rolling frontier with barriers only for real ALL_OF/shared-state/certification conditions.

**Reconsideration trigger:** use a wave/barrier locally when the downstream node truly requires the full preceding set or one frozen review SHA.

---

## R03 — Multiple top-level Codex instances all push canonical `main`

**Decision:** rejected.

**Why:** competing canonical integrators create race/divergence/stale validation hazards.

**Replacement:** controller branches + one Portfolio Integrator.

**Reconsideration trigger:** only if the repository moves to a transactional merge queue/CI integration system with equivalently strong ownership and conflict semantics; not currently planned.

---

## R04 — One Codex controller with a hard 50-child setting as the first scale-up

**Decision:** rejected for first experiment.

**Why:** per-session capacity is only one bottleneck; local test resource contention, integration backlog, harness/account throttling, and ready-frontier size may dominate.

**Replacement:** multiple controllers with adaptive global capacity; characterize runtime before limit changes.

**Reconsideration trigger:** pilot shows one controller is the dominant bottleneck and independent ready work regularly exceeds its verified capacity without integration/resource contention.

---

## R05 — Start immediately with 4 controllers × ~24 children

**Decision:** rejected.

**Why:** if the experiment fails, the cause would be difficult to isolate; too many simultaneous new mechanisms.

**Replacement:** 2-controller pilot → measure → 3-controller → 4-controller only if beneficial.

**Reconsideration trigger:** none for initial rollout; later 4-controller steady state remains possible after successful pilots.

---

## R06 — Treat all four Gates as symmetric parallel projects

**Decision:** rejected.

**Why:** Gate 1, Gate 2, and Gate 3 have different evidence dependencies and authorization boundaries.

**Replacement:** maturity states M0–M5 plus explicit `OUTCOME_GATED` nodes.

**Reconsideration trigger:** architecture decision register materially changes gate promotion semantics.

---

## R07 — “Finish Gate 1 before Gate 0 evidence by selecting a likely winner”

**Decision:** rejected.

**Why:** pre-decides evidence the benchmark is supposed to produce.

**Replacement:** prepare Gate 1 to `M4_OUTCOME_GATED_READY`; run/choose only after valid Gate-0 evidence + preregistration + explicit authorization.

**Reconsideration trigger:** none without architecture change.

---

## R08 — Build Gate-2 queue/vector/cache/scheduler infrastructure early because archive is large

**Decision:** rejected.

**Why:** Gate 2 exists specifically to add scale mechanisms only after measured need.

**Replacement:** prepare capacity/fault measurement harness and mechanism decision matrix first.

**Reconsideration trigger:** measured Gate-2 deficit satisfies a predefined mechanism trigger.

---

## R09 — Gate-specific custom skills for Gate 0/1/2/3

**Decision:** rejected for current design.

**Why:** largely project-specific conventions; duplicates spec/task authority; increases skill testing/versioning burden.

**Replacement:** Gate specs, plans, task packets, and controller Goals.

**Reconsideration trigger:** a Gate technique becomes reusable across multiple independent repositories and baseline skill testing demonstrates value beyond this project.

---

## R10 — Create several custom orchestration skills at once

**Decision:** rejected.

**Why:** Superpowers `writing-skills` requires RED/GREEN/REFACTOR testing per skill and explicitly rejects batching untested skills.

**Replacement:** at most one `rolling-frontier-orchestration` candidate after baseline failure evidence.

**Reconsideration trigger:** first custom skill is independently tested/deployed and a distinct second reusable failure pattern remains.

---

## R11 — Put backup/freeze procedure into a custom skill

**Decision:** rejected for now.

**Why:** largely deterministic mechanical procedure; better implemented as script/checklist/verifier.

**Replacement:** SHA + freeze tag + verified off-repo Git bundle + checksum manifest.

**Reconsideration trigger:** backup process develops non-obvious cross-project judgment that cannot be reliably automated.

---

## R12 — Use `subagent-driven-development` as the global multi-writer scheduler

**Decision:** rejected.

**Why:** current SDD workflow explicitly assumes one implementation subagent at a time; this conflicts with disjoint-writer rolling frontier.

**Replacement:** `dispatching-parallel-agents` + repository lane protocol for independent packets; SDD only for one focused/coupled packet.

**Reconsideration trigger:** Superpowers SDD itself changes to support explicit safe parallel candidate writers, or the controller segment is intentionally serial.

---

## R13 — Invoke every Superpowers skill in every Goal

**Decision:** rejected.

**Why:** creates conflicting process instructions and unnecessary context; skill triggers should route method by lifecycle state.

**Replacement:** skill routing matrix.

**Reconsideration trigger:** none; a skill should activate when its trigger applies.

---

## R14 — Split one shared source file among many concurrent writers

**Decision:** rejected.

**Why:** merge conflicts and semantic races exceed any agent-count speedup.

**Replacement:** split by independent ownership/evidence surfaces; serialize shared file ownership.

**Reconsideration trigger:** source is mechanically generated from independent source-of-truth fragments with deterministic merge tooling and tests.

---

## R15 — Treat Git branch isolation as sufficient cross-controller isolation

**Decision:** rejected.

**Why:** branches can merge cleanly while shared interfaces are semantically incompatible; local temp/cache/ports can also collide outside Git.

**Replacement:** shared-contract owner/epoch + dependency-path checks + non-file resource leases.

**Reconsideration trigger:** none while controllers share architecture and one local host.

---

## R16 — Check stale candidates only for overlapping write paths

**Decision:** rejected.

**Why:** a dependency/interface may change even when candidate writes a different file.

**Replacement:** check both `write_paths` and `dependency_paths` plus shared-contract epochs.

**Reconsideration trigger:** dependency graph becomes fully generated and exact semantic dependencies are proven another way.

---

## R17 — Let controller branches hand off “latest branch HEAD”

**Decision:** rejected.

**Why:** moving branches create TOCTOU ambiguity while controllers continue work.

**Replacement:** immutable candidate milestone SHA + receipt.

**Reconsideration trigger:** none; immutable handoffs remain preferable.

---

## R18 — Push every child subagent branch to GitHub

**Decision:** rejected by default.

**Why:** remote branch explosion and cleanup overhead; controller branch is the durable integration surface.

**Replacement:** child evidence committed locally then integrated into/preserved on controller branch; top-level controller branches are remote-durable.

**Reconsideration trigger:** a specific unresolved candidate must be remotely preserved independently from its controller branch.

---

## R19 — Merge all raw brainstorming/research history into canonical `main`

**Decision:** rejected.

**Why:** useful history can overwhelm the canonical project surface.

**Replacement:** preserve full raw planning on `planning/*` branches; merge only accepted design/process contracts and concise decision history after reconciliation.

**Reconsideration trigger:** a raw artifact becomes necessary operational authority or a required audit record.

---

## R20 — Treat per-session Codex configuration syntax as proof of effective concurrency

**Decision:** rejected.

**Why:** actual backend/account/runtime behavior may differ; public V2 counting/precedence is not sufficiently clear for assumptions.

**Replacement:** read-only concurrency characterization canaries before tuning.

**Reconsideration trigger:** authoritative product documentation and runtime behavior become unambiguous and still match local observed configuration.

---

## R21 — Equate 48 reasoning agents with 48 safe local test/FFmpeg workers

**Decision:** rejected.

**Why:** remote cognition and local CPU/RAM/IO are different resources.

**Replacement:** separate agent-thread, writer, heavy-local-exec, FFmpeg, Git mutation, and integration budgets.

**Reconsideration trigger:** execution moves to isolated distributed compute with explicit per-worker resource allocation.

---

## R22 — Let a Gate controller automatically run `finishing-a-development-branch` and merge itself

**Decision:** rejected.

**Why:** Gate controller does not own canonical integration decision.

**Replacement:** immutable candidate receipt → Portfolio Integrator/user integration decision.

**Reconsideration trigger:** controller is operating as a standalone non-portfolio task with explicit integration authority.

---

# Decision-log maintenance rule

When a future planning pass rejects another plausible approach, add a numbered entry with:

```text
idea
decision
why
replacement
reconsideration trigger
```

Do not erase old rejected ideas merely because later work chooses a different path; append a superseding decision and explain the changed evidence.
