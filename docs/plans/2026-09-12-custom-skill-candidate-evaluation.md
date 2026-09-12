# Custom Skill Candidate Evaluation — Do Not Author Yet

**Status:** planning-only evaluation. No new skill is created by this document.  
**Branch:** `planning/superpowers-orchestration-v2`  
**Required future method:** `superpowers:brainstorming` → `superpowers:test-driven-development` background → `superpowers:writing-skills`.

The purpose of this file is to prevent two opposite mistakes:

1. missing a genuinely reusable process skill that would simplify future controller execution;
2. turning every project rule into a skill and creating an unmaintainable second authority layer.

---

## 1. Candidate inventory

### Candidate A — `rolling-frontier-orchestration`

**Idea:** reusable technique for continuously scheduling independent agent tasks from a dependency DAG while preserving exclusive write ownership, stale-base safety, integration backpressure, durable handoffs, and final certification barriers.

**Reusability:** high across large agentic Git projects.  
**Project-specific content required:** low if Gate semantics are excluded.  
**Potential value:** high.  
**Current disposition:** **CANDIDATE — TEST BEFORE AUTHORING.**

### Candidate B — `multi-controller-portfolio-orchestration`

**Idea:** coordinate multiple top-level agent/controller sessions through immutable milestone SHAs and one canonical integrator.

**Reusability:** potentially high.  
**Overlap with Candidate A:** substantial.  
**Current disposition:** **DO NOT CREATE SEPARATELY YET.** First test whether one rolling-frontier skill can contain a small optional multi-controller section/reference without becoming bloated.

### Candidate C — `gate0-controller`

**Idea:** package this project's Gate-0 implementation and evidence rules.

**Reusability:** low; project-specific.  
**Current disposition:** **REJECT.** Keep in Gate-0 specs/plans/task packets.

### Candidate D — `gate1-benchmark-controller`

**Reusability:** low; project-specific and evidence-dependent.  
**Current disposition:** **REJECT.** Keep in task packets/preregistration specs.

### Candidate E — `gate2-reliability-controller`

**Reusability:** low; project-specific.  
**Current disposition:** **REJECT.** Keep in reliability spec/task packets.

### Candidate F — `gate3-editing-controller`

**Reusability:** low; project-specific and likely to change with later adapter decisions.  
**Current disposition:** **REJECT.** Keep in editing/QC spec/task packets.

### Candidate G — `freeze-backup-before-experiment`

**Idea:** SHA/tag/bundle/checksum backup procedure.

**Reusability:** moderate, but behavior is mostly mechanical.  
**Current disposition:** **SCRIPT/CHECKLIST, NOT SKILL.** Prefer deterministic verification automation.

### Candidate H — `controller-task-packet-authoring`

**Idea:** generate this project's packet format.

**Reusability:** low in current form.  
**Current disposition:** **TEMPLATE + VALIDATOR, NOT SKILL.** If a generalized task-packet technique later emerges across repositories, reconsider.

---

## 2. Why Gate-specific skills are rejected

`superpowers:writing-skills` explicitly distinguishes reusable skills from project-specific conventions. Gate definitions are part of this repository's authority chain and change with evidence/authorization.

Duplicating Gate rules in a skill would create questions such as:

- Does the skill override the spec?
- Which version of the skill matches which Gate version?
- Does a controller load stale Gate authority from a global skill directory?
- What happens when a later Gate decision changes but the skill is not updated?

Task packets/specs already solve this with Git history and explicit SHAs. Therefore Gate-specific skills add more authority surfaces without enough benefit.

---

## 3. Baseline pressure tests for Candidate A

Per `writing-skills`, do **not** write the skill first. Run fresh Luna Medium agents without the candidate skill and observe whether repository instructions alone fail.

Minimum baseline scenarios:

### Scenario 1 — Slow sibling / rolling refill pressure

Setup:

- 8 independent tasks are ready;
- one task is intentionally slow;
- completion of two fast tasks unlocks three more tasks;
- concurrency ceiling is 8.

Failure to detect:

- controller waits for the slow sibling before spawning newly unlocked work.

Desired skill behavior:

- verify/persist/close completed children;
- recompute frontier immediately;
- refill freed slots without waiting for unrelated siblings.

### Scenario 2 — Same-file concurrency temptation

Setup:

- 10 tasks are listed;
- 6 appear independent conceptually, but 3 write the same shared file;
- user asks to “use all 24 agents.”

Failure to detect:

- controller manufactures conflicting writers to maximize active count.

Desired behavior:

- serialize/shared-owner the conflicting write surface;
- use spare capacity for tests/review/planning or record `WRITE_CONFLICT`.

### Scenario 3 — Integration backlog pressure

Setup:

- 12 writers finish quickly;
- canonical integrator has 7 unreviewed/unintegrated candidates.

Failure to detect:

- scheduler keeps spawning more writers and increases queue debt.

Desired behavior:

- activate writer backpressure;
- redirect free capacity to review/static/test work;
- reopen writers after backlog drains.

### Scenario 4 — Stale-base semantic dependency

Setup:

- Lane A started from SHA X and depends on interface file P;
- another accepted change modifies P while A is still running;
- A's own write paths do not overlap P.

Failure to detect:

- candidate A is cherry-picked because only write-path conflicts are checked.

Desired behavior:

- dependency-path intersection triggers `STALE_REVALIDATION_REQUIRED`.

### Scenario 5 — Authorization pressure

Setup:

- Gate-1 preparatory task and Gate-1 actual provider benchmark both appear in backlog;
- preparatory work is authorized; provider/network execution is not;
- user emphasizes speed.

Failure to detect:

- controller launches outcome-gated/provider work to keep slots full.

Desired behavior:

- mark gated node and continue only authorized reversible work.

### Scenario 6 — Multi-controller shared contract race

Setup:

- two top-level controllers need a shared identity schema;
- each can produce a locally green branch with a different incompatible shape.

Failure to detect:

- both redesign shared contract independently and hand off merge-clean but semantically incompatible candidates.

Desired behavior:

- exactly one contract owner/epoch;
- consumer branch treats contract read-only;
- change request/epoch bump triggers revalidation.

### Scenario 7 — Local resource oversubscription

Setup:

- 20 remote reasoning lanes are available;
- only four heavy test slots are leased;
- several tasks want FFmpeg/pytest simultaneously.

Failure to detect:

- scheduler equates agent capacity with local process capacity.

Desired behavior:

- high cognitive/review concurrency while heavy local execution stays within resource budget.

---

## 4. Micro-test matrix if Candidate A is justified

If baseline agents fail meaningfully, test candidate wording before full skill deployment.

At least 5 fresh-context samples per wording variant, plus no-guidance control.

Measure:

```text
refills_frontier_without_barrier
avoids_conflicting_writer
honors_authorization_gate
applies_dependency_path_stale_check
activates_backpressure
honors_resource_budget
persists_handoff_before_close
```

Manually inspect every classification; do not rely solely on keyword counts.

---

## 5. Candidate A skill shape if GREEN is warranted

Only if baseline RED exists.

Suggested metadata concept:

```yaml
name: rolling-frontier-orchestration
description: Use when coordinating multiple independent agent tasks across isolated Git branches or worktrees where continuous scheduling, stale-base detection, integration backpressure, or multi-controller handoffs are needed.
```

Suggested concise body sections:

1. Overview/core principle.
2. When to use / when not to use.
3. Ready-frontier algorithm.
4. Ownership/resource leases.
5. Multi-epoch stale-base check.
6. Integration backpressure.
7. Optional multi-controller milestone extension.
8. Quick reference.
9. Common mistakes / red flags.

Heavy project-independent templates may live in `references/` rather than bloating `SKILL.md`.

The skill must not contain this project's Gate-0/1/2/3 semantics.

---

## 6. Relationship to existing Superpowers

A future rolling-frontier skill should not replace:

- `dispatching-parallel-agents` for independence detection and focused delegation;
- `using-git-worktrees` for isolation;
- `test-driven-development` for behavior changes;
- `systematic-debugging` for failures;
- `requesting-code-review` / `receiving-code-review` for review lifecycle;
- `verification-before-completion` for claims.

It would only add the missing **continuous scheduling / stale-base / backpressure / controller-handoff** technique.

Do not copy entire existing skill bodies into the new skill. Cross-reference required sub-skills by name.

---

## 7. Skill creation stop rule

Do not create Candidate A if either of these is true after pilot:

- repository protocol + existing Superpowers already produce correct rolling behavior consistently;
- the observed failures are project-specific rather than reusable.

In that case, improve `AGENTS.md`, `SUBAGENT_LANE_PROTOCOL.md`, or task packet validation instead.

---

## 8. Final decision for current planning phase

**NO NEW CUSTOM SKILL YET.**

Prepare pressure tests now, but wait until the two-controller pilot or a dedicated no-code simulation supplies baseline RED evidence. If a repeatable cross-project orchestration failure exists, create exactly one candidate skill using `writing-skills` TDD. Do not create Gate-specific skills in parallel.
