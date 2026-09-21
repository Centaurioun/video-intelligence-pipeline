# ChatGPT-First Remaining-Work Master Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use the approved ChatGPT-first orchestration design. Fresh ChatGPT/Sol/High instances execute lanes A–E in parallel on isolated branches; lane F starts only after A–E are durable and reviewed. Codex is reserved for residual Mac-local/runtime work after synthesis.

**Goal:** Exhaust all repository/static/portable work that GPT-5.6 Sol/High can responsibly complete before spending Codex allowance on exact Mac-local/runtime gaps.

**Architecture:** Five parallel ChatGPT workstreams (A–E) start from freshly verified canonical main, produce isolated Git-backed artifacts, and receive fresh Sol/High cold review. A sixth fresh synthesis workstream (F) consumes only the durable outputs of A–E plus their reviews, builds the remaining-work dependency DAG, classifies each node by executor capability, and emits the exact residual Codex/owner queue.

**Tech Stack:** GitHub repository APIs, GPT-5.6 Sol/High, Python/Linux sandbox where portable, uploaded FFmpeg artifacts where useful, existing repository tests/specs/contracts.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Global Constraints

- Canonical planning base at design approval: `main@12e3b199591511f46c9e885008ad69237f462fb7`; every execution lane re-fetches current main and mutable Gate refs before substantive work.
- A–E run on separate branches; no concurrent writes to one branch.
- F is downstream of A–E and must not start early.
- ChatGPT Linux evidence never silently becomes macOS evidence.
- Existing evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` remains a state marker.
- No real/protected-media execution, provider/model inference/API calls, model downloads/changes, Gate promotion, production/export, destructive Git, or canonical-main mutation. GitHub repository access and Project-file access required by the plan are allowed.
- Large binaries, media, weights, venvs, caches, secrets and credentials stay out of Git.
- Raw lane findings and cold-review findings remain durable even when rejected.
- Candidate code/tests written by ChatGPT remain candidate work until reviewed and, where environment-specific, Mac-validated.
- Codex residual Goals must be milestone-sized and use bounded autonomous failure remediation.

## Review Focus

1. **Executor misclassification:** a task marked ChatGPT-complete may secretly depend on Mac-local behavior; every lane must identify environment-sensitive assumptions.
2. **Dependency hallucination:** Gate-1/2/3 work must not treat an upstream Gate milestone as closed merely because preparation exists.
3. **Evidence upgrade:** portable/static findings must retain their observation limits.
4. **Branch integration ambiguity:** no lane output is canonical merely because it exists; F must classify accepted/rejected/parked work explicitly.
5. **Owner-boundary leakage:** real media, Gate promotion, provider/model changes, production/export and new architecture authority remain explicit owner decisions.

---

### Task 1: Freeze the approved orchestration design and execution metadata

**Files:**
- Read: `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`
- Read: `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-design-v1/*`
- Create after plan approval: `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/manifest.md`

**Interfaces:**
- Consumes: owner-approved design.
- Produces: one immutable execution manifest naming A–F branches, base SHAs, plan paths, review requirements and status vocabulary.

- [ ] Re-fetch canonical `main` and record exact SHA.
- [ ] Re-fetch Gate-0/1/2/3 controller refs and record exact observed SHAs or explicit `NOT_OBSERVED` if the connector cannot expose a ref SHA directly.
- [ ] Record A–F branch names and corresponding plan paths.
- [ ] Record environment/tooling assets available to ChatGPT, including exact uploaded archive hashes already measured.
- [ ] Commit the launch manifest on the planning branch before launching A–E. The launch manifest is written by one coordinator only and pins the immutable planning ref consumed by all five lanes.

### Task 2: Launch A–E as five independent fresh ChatGPT/Sol/High workstreams

**Plans:**
- `docs/superpowers/plans/2026-09-22-chatgpt-a-gate0-preparation-plan.md`
- `docs/superpowers/plans/2026-09-22-chatgpt-b-gate1-preparation-plan.md`
- `docs/superpowers/plans/2026-09-22-chatgpt-c-gate2-preparation-plan.md`
- `docs/superpowers/plans/2026-09-22-chatgpt-d-gate3-preparation-plan.md`
- `docs/superpowers/plans/2026-09-22-chatgpt-e-portable-verification-plan.md`

**Interfaces:**
- Consumes: execution manifest + each lane plan.
- Produces: five isolated durable candidate packages.

- [ ] Start five fresh GPT-5.6 Sol/High sessions.
- [ ] Give each only its plan, approved design, exact branch/base identity and required authority refs.
- [ ] Require each lane to write durable outputs to its own branch and return a compact terminal summary.
- [ ] Do not start F while any A–E lane is incomplete or lacks required cold review.

### Task 3: Cold-review A–E outputs

**Branches:**
- Fresh reviewer R1: `review/chatgpt-a-c-e-v1`
- Fresh reviewer R2: `review/chatgpt-b-d-v1`

**Files:**
- Each reviewer creates separate per-lane review memos under `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/reviews/` on its own review branch.

**Interfaces:**
- Consumes: frozen terminal head from one A–E lane.
- Produces: independent PASS / PASS_WITH_FINDINGS / NEEDS_WORK review.

- [ ] Freeze each lane head before review.
- [ ] Use fresh Sol/High reviewers that did not author the reviewed lanes. R1 and R2 may each review multiple lanes to reduce coordination overhead while preserving independence.
- [ ] Check authority, factual currentness, environment labeling, evidence strength, dependency claims and branch scope.
- [ ] Persist review findings in Git.
- [ ] If findings are bounded and within lane authority, return them to the original lane for one correction generation.
- [ ] Re-freeze corrected head and perform targeted re-review.
- [ ] Park unresolved findings rather than silently downgrading them.

### Task 4: Launch fresh ChatGPT F synthesis

**Plan:**
- `docs/superpowers/plans/2026-09-22-chatgpt-f-portfolio-synthesis-plan.md`

**Interfaces:**
- Consumes: final A–E heads + cold reviews.
- Produces: remaining-work DAG, executor partition, owner queue, residual Codex queue and integration proposal.

- [ ] Start F only when A–E terminal heads and review memos are durable.
- [ ] Require F to read raw lane outputs as needed, not only terminal summaries.
- [ ] Require contradiction preservation and explicit adjudication.
- [ ] Require node-by-node classification as `CHATGPT_NATIVE`, `CHATGPT_PORTABLE_EXECUTABLE`, `CODEX_MAC_LOCAL_REQUIRED`, or `OWNER_REQUIRED`.
- [ ] Require a proposed integration ordering rather than automatic merge instructions.

### Task 5: Fresh Sol/High synthesis challenge

**Branch:**
- `review/chatgpt-f-synthesis-v1`

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/reviews/portfolio-synthesis-cold-review.md`

- [ ] Freeze F head.
- [ ] Use a fresh Sol/High reviewer with no prior lane context.
- [ ] Challenge dependency closure, environment claims, evidence upgrades, owner boundaries and omitted lane findings.
- [ ] Preserve all material disagreements.
- [ ] Allow one bounded F correction generation if justified.
- [ ] Re-freeze F after correction.

### Task 6: Owner review of the synthesized remaining-work graph

**Interfaces:**
- Consumes: reviewed F package.
- Produces: owner approval/revision of the residual execution graph.

- [ ] Present owner with the exact remaining-work DAG and executor allocation.
- [ ] Identify all `OWNER_REQUIRED` nodes separately.
- [ ] Identify all residual Codex Goals separately.
- [ ] Do not infer owner approval for any execution surface not explicitly approved.

### Task 7: Generate residual Codex Goals only after owner approval

**Files:**
- Create later under: `docs/superpowers/plans/residual-codex/`

- [ ] Group residual Mac-local nodes into milestone-sized Goals, not micro-prompts.
- [ ] Each Goal consumes reviewed ChatGPT candidate branches/evidence.
- [ ] Each Goal independently verifies ChatGPT work before integrating it.
- [ ] Each Goal uses the repository bounded autonomous remediation loop.
- [ ] Each Goal records exact local environment and attempt identity.
- [ ] Real-media, provider/model, Gate-promotion and production/export nodes remain separately owner-gated.

### Task 8: Final integration and reconciliation

- [ ] Integrate only owner-approved/reviewed ChatGPT artifacts and Codex-validated runtime work.
- [ ] Preserve rejected/parked branches and review evidence.
- [ ] Reconcile current-state/handoff docs.
- [ ] Run final fresh Sol/High cold reconciliation.
- [ ] Only then consider canonical-main integration under existing sync/promotion rules.

## Execution Handoff

Execution method is already supplied by the owner:

1. fresh ChatGPT/Sol/High A–E in parallel;
2. two fresh Sol/High cold-review workstreams covering A–E;
3. fresh F synthesis;
4. one fresh synthesis cold review;
5. owner approval;
6. residual Codex milestone Goals;
7. final Sol reconciliation.

Do not begin execution until the owner approves this plan package.