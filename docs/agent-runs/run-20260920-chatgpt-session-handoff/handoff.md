# Fresh ChatGPT Session Handoff — Gate-0 Evidence-DAG / Codex Workflow Transition

**Purpose:** durable handoff for the next ChatGPT instance.  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Branch carrying this handoff:** `controller/gate0/portfolio-v1`  
**Created:** 2026-09-20  
**Authority:** explicit current user authorization + verified repository state > this handoff. Verify mutable claims against GitHub before acting.

---

## 1. User intent for the next session

The user is intentionally ending a very long ChatGPT conversation and wants the next ChatGPT instance to continue from repository state rather than from copied conversational history.

Two immediate goals:

1. Continue Gate-0 work from the current plan-remediation boundary.
2. Redesign the ChatGPT → executor workflow so future executor prompts are short and context-efficient, especially for Codex's ~256K context window.

The user wants to pause DeepSeek Harness for now and continue execution with Codex.

The user does **not** want ChatGPT to paste large handoffs or giant executor prompts into chat when GitHub can carry the durable detail.

---

## 2. Current verified repository state at handoff creation

Verified immediately before this handoff was written:

- `controller/gate0/portfolio-v1` = `3b6541b7c569adcbd8ad5447fcc9ab556ca0ca19`
- canonical `main` = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`
- canonical `main` was not modified by the recent Gate-0 spec/plan work.

Current formal Gate-0 state remains:

- maturity: `M3_SYNTHETIC_READY`
- Stage B: `NEEDS_WORK`
- C12: `NOT_OBSERVED`
- live v3 probe: `NOT_EXECUTED`
- runtime `CERTIFIED_CANDIDATE_SHA`: none
- promotion: `NOT_PROMOTED`

No live probe, Generation-B execution, provider activity, model download, protected/archive media use, Gate promotion, or runtime implementation has been authorized by the recent design/planning turns.

---

## 3. Certified design authority

The Gate-0 Recovery Evidence-DAG design eventually reached clean certification.

Certified / owner-approved Revision-7 spec:

- path: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- certified subject commit: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- SHA-256: `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b`
- lines: 1494

Certification result:

`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`

All four Revision-7 certifier lanes passed against the same immutable freeze and the parent independent check passed.

The user then explicitly reviewed/approved the actual frozen Revision-7 artifact, satisfying the Superpowers owner-review gate for transition to `writing-plans`.

### Stable architecture facts

A′ remains selected:

privacy-reduced, content-addressed, CodeDirectory-anchored signed-build-output evidence projection absorbed by existing `S9`.

Key invariants include:

- path != object identity;
- producer-authored path may not select the exact measurement subject;
- exact timing/media work is unrelated to this Stage-B evidence task;
- `S7 -> S9 -> S13` additive topology;
- `S9` is verifier-owned lawful measurement subject;
- full signed `.app` is **not** retained;
- Requirements and CMS bytes are intentionally unretained;
- their seal-time digests are retained;
- exact `S8_VERIFIER_EXTRACTION_BYTES` are retained;
- B1 hashes exact retained S8 bytes;
- payload reserialization is non-load-bearing;
- special slots -4 and -6 are all-zero unbound structural state in the supported schema;
- P20 has exactly two evidence retention modes;
- no producer-selected security/retention branch;
- Generation B must not execute before Tier-1 is implemented and passes;
- no procedural Tier-0 Generation-B path.

Do not reopen architecture merely because an implementation plan is defective.

---

## 4. Failed first implementation-plan generation

After owner approval of Revision 7, Superpowers `writing-plans` was invoked.

Candidate plan:

- path: `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`
- failed plan freeze: `7e849a4f76060b05961c2b6041a267db6fb0f6bf`
- blob: `827ad4e19f56812562dc93376a36f33204800a8d`
- SHA-256: `2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d`
- lines: 4763
- task count: 17
- traceability rows: 65

Final disposition:

`GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`

All three independent plan-review lanes returned BLOCKED and the parent independently reproduced the defects. The plan was not edited after freeze.

Planning evidence:

- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/ledger.md`
- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/planning-closeout.md`
- PR1 / PR2 / PR3 memos under that run's `lanes/`.

Current controller after that closeout:

`3b6541b7c569adcbd8ad5447fcc9ab556ca0ca19`

---

## 5. Parent-confirmed plan blockers PB-1 ... PB-12

The first plan failed at the plan level; no spec reconsideration was required.

### PB-1 — nested Git tree creation invalid

The proposed `GitObjectStore.create_tree` passed slash-containing paths directly to `git mktree`, which rejects them.

This was reproduced by execution.

Required correction direction: recursive bottom-up tree creation (or another real nested-tree-safe Git plumbing strategy), with actual scratch proof before the next plan freeze.

### PB-2 — predicate count wrong

The certified spec contains exactly 29 predicate IDs, not 31.

### PB-3 — malformed synthetic CodeDirectory fixture

The plan wrote 64-byte ASCII hex digests into 32-byte digest slots, collided identifier/team offsets, and patched `nSpecialSlots` at the wrong offset.

### PB-4 — P2 derivation inconsistent with itself

Generation ordinal / generation identity was computed through inconsistent formulas in creation vs verification.

### PB-5 — content SHA-256 vs Git object ID conflation

The plan compared content digests with Git blob IDs, invalidating P18b/P20 reasoning and making the Mode-B absent-preimage check vacuous.

### PB-6 — P13 privacy scan domain wrong

The plan scanned opaque CodeDirectory bytes even though they are excluded from P13, while failing to scan retained textual `identity.json`. It also modeled -4/-6 inconsistently.

### PB-7 — S8 / B1 plan code could not prove its own claims

The extraction/retention tests were unreachable or semantically wrong, and the supposedly inert transform changed the payload.

### PB-8 — package/additivity mechanics wrong

New blobs were referenced without `git hash-object -w`. P21 used the wrong diff semantics instead of the certified `--diff-filter=MDRT` mutation check. Addition-set expectations also conflicted.

### PB-9 — predicate/gate registry incomplete

Only 25/29 predicates were registered. P10 had no implementation. P22/P23/P24 registration/coverage was incomplete. P23 only looked at capability rows, so it incorrectly treated P22 as unguarded.

### PB-10 — Task 16 violated its own no-build/sign boundary

The test shimmed `codesign` on PATH but the script invoked `/usr/bin/codesign`, so the test could execute real codesign. The proposed line-range replacement also removed `BUILD_ROOT` while later shell lines still used it.

### PB-11 — load-bearing coverage gaps

P10 missing; P24 unregistered; V-18 Class A had no implementation/test; some static/document requirements were statement-only or incorrectly treated in traceability.

### PB-12 — plan interface/record-honesty defects

Undefined `EvidenceDagRun` methods, undefined fixtures, mis-cited traceability rows, impossible Task-17 commit boundary, contradictory path ownership and manually wrong test-count arithmetic.

---

## 6. Immediate technical next action

The next Gate-0 technical task is still:

**Implementation-plan Revision 2 only.**

No product implementation yet.

The failed plan itself recommended one bounded plan-revision generation followed by a fresh three-lane review.

The most recent ChatGPT message before this handoff already developed a detailed Revision-2 plan-remediation prompt around these principles:

- reproduce PB-1...PB-12 first;
- fix root classes, not append errata;
- recursive nested Git tree builder;
- exact 29-predicate registry;
- P10 implementation/test;
- correct P22/P23 model;
- one canonical P2 generation-identity derivation;
- distinct content SHA-256 vs Git object-id types;
- real finite retained-preimage index for P20 Mode B;
- corrected synthetic CodeDirectory builder/parser;
- correct P13 domain and -4/-6 structural state;
- exact fail-closed S8/B1 interfaces;
- `hash-object -w` and correct P21 diff filters;
- Task 16 static-only/no real build or signing;
- single verifier-owned destination creation;
- remove undefined interfaces/placeholders;
- define every pytest fixture;
- explicit V-18 A+B tests;
- ensure P24 exists, is registered and tested;
- classify document/static/planning requirements explicitly;
- final integration task may not repair earlier modules;
- no hand-maintained pytest pass-count echoes;
- planning-only mechanical validator;
- safe scratch executable probes A-H before plan freeze;
- fresh PR1-R2/PR2-R2/PR3-R2 review from one immutable plan freeze.

If the next ChatGPT instance needs the exact long-form prompt, reconstruct it from this blocker set plus the failed plan/closeout rather than trusting conversation memory.

---

## 7. User's requested workflow change: move execution to Codex

The user now wants DeepSeek Harness parked for the moment and wants future executor turns to use Codex.

Repository model policy already supports this:

- Codex child lanes: `gpt-5.6-luna`
- reasoning: `medium`
- effective model/reasoning must be verified.

Do not carry DeepSeek-specific parent/child wording into Codex task packets unless it is actually relevant.

Use executor-neutral repository instructions wherever possible and keep executor-specific model policy in repository process contracts / packet metadata.

---

## 8. New context-efficiency problem the user wants brainstormed

The user observes that very long executor prompts are mostly repeated boilerplate:

- read these files;
- use these Superpowers skills;
- do not perform forbidden operations;
- model/subagent rules;
- sync/isolation rules;
- write boundaries;
- verification requirements;
- final report format.

Only a minority of each prompt is task-specific.

This was tolerable with DeepSeek's ~1M context, but the user does not want to consume Codex's ~256K context by pasting giant prompts every turn.

The user wants a GitHub-backed indirection workflow.

Desired interaction:

1. ChatGPT reasons/brainstorms with the user.
2. Once the next executor task is defined, ChatGPT writes the **full durable task packet** into GitHub.
3. ChatGPT gives the user only a **very short Codex launcher prompt** containing:
   - repository;
   - branch/worktree if needed;
   - exact packet path/commit or immutable SHA;
   - instruction to read and execute that packet;
   - perhaps one compact current authorization statement.
4. Codex retrieves the packet and governing repository protocols itself.
5. Codex writes detailed work/evidence back to GitHub.
6. User returns only the compact terminal envelope/result to ChatGPT.
7. ChatGPT independently verifies GitHub and prepares the next packet.

The user explicitly prefers **GitHub as prompt memory** rather than copying the same 80% boilerplate into every prompt.

---

## 9. Brainstorming status for that workflow

This workflow design is **not yet approved/frozen**.

Treat it as an architectural/process brainstorming topic in the next ChatGPT instance.

Strong repository support already exists:

- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` explicitly says future execution should use durable task packets rather than giant conversational prompts;
- `SUBAGENT_LANE_PROTOCOL.md` already requires detailed work in Git-backed memos and compact pointer handoffs;
- `AGENTS.md` already centralizes model policy, lane isolation, parallelism, verification and bounded convergence;
- `MAIN_AGENT_SYNC_PROTOCOL.md` already centralizes repo sync rules;
- Superpowers skills are trigger-based and should not all be copied into every packet.

This means the new design should probably **reference existing authority instead of duplicating it**.

Candidate design direction to brainstorm:

### Layer 1 — stable executor contract

A small repository document, executor-neutral where possible, containing the recurring top-level task-packet contract:

- bootstrap files;
- authority order;
- how to resolve current repo state;
- task-packet semantics;
- stop-on-base-move rule;
- Git write boundary conventions;
- final compact result envelope;
- explicit rule that referenced AGENTS/protocols are authoritative rather than copied into packets.

Avoid duplicating rules that are already in `AGENTS.md`, `MAIN_AGENT_SYNC_PROTOCOL.md`, or `SUBAGENT_LANE_PROTOCOL.md`.

### Layer 2 — per-task packet

A durable file such as:

`docs/task-packets/<gate>/<run-id>.md`

or a task-local equivalent under `docs/agent-runs/<run-id>/TASK_PACKET.md`.

It should contain only task-specific material plus exact immutable authority bindings:

- packet ID;
- executor;
- objective / non-objectives;
- exact base SHA;
- exact governing spec/plan SHAs;
- current authorization;
- required Superpowers routing for this task;
- task-specific analysis/remediation requirements;
- allowed writes;
- acceptance checks;
- terminal verdicts;
- compact output envelope.

Do not repeat generic repo rules verbatim; link/reference them.

### Layer 3 — user-facing launcher

Target size: perhaps 5–12 lines rather than thousands of words.

Example shape only:

```
Continue Video Intelligence Pipeline Gate-0 in Codex.

Repo: Centaurioun/video-intelligence-pipeline
Branch/worktree: <...>
Task packet: <repo path>
Packet commit/blob: <immutable identity>

Read AGENTS.md and the packet, verify its base bindings, invoke the
Superpowers skills named by the packet, and execute only that packet.
Stop if the packet/base has moved or any authority conflicts.
```

This launcher is deliberately not the authority itself.

### Layer 4 — ChatGPT orchestration rule

The future ChatGPT instance should use Superpowers itself for its own work:

- `brainstorming` when designing architecture/process/behavior;
- `writing-plans` only after approved design/spec;
- `receiving-code-review` on executor findings;
- `systematic-debugging` on failures;
- `verification-before-completion` before success claims.

When writing a Codex task packet, ChatGPT should also include a **task-specific Superpowers routing section** telling Codex which skills trigger for that task.

Do not simply list every skill every time.

---

## 10. Important design question for next ChatGPT brainstorming

The main decision still to make with the user is how much of the repeated executor contract should be moved into a new reusable repository protocol.

Three likely approaches:

A. **Minimal packet indirection**
- no new reusable protocol;
- packet references AGENTS + existing sync/lane protocols;
- ChatGPT writes a full task-specific packet;
- shortest implementation effort.

B. **Reusable executor/task-packet protocol + thin packets** — likely best
- add one stable executor-neutral task-packet protocol;
- existing AGENTS/sync/lane docs remain authority for their domains;
- per-task packets become substantially shorter;
- launcher remains tiny;
- avoids modifying skills merely to store project rules.

C. **Custom project Superpowers skill**
- package task-packet execution as a new skill.
- likely premature and contrary to current project guidance unless repeated pressure tests show a real trigger-based workflow not expressible through protocols/packets.
- do not choose this merely to reduce prompt text.

Initial recommendation to discuss with user: **B**, while keeping the stable protocol deliberately small and non-duplicative.

---

## 11. User UX target

The user wants the normal future loop to feel roughly like:

**ChatGPT side**

User: executor result

ChatGPT:
- independently verifies repository;
- reasons with Superpowers;
- writes next task packet to GitHub;
- responds with a short explanation + tiny Codex launcher.

**Codex side**

User pastes tiny launcher.

Codex:
- bootstraps from repo;
- reads immutable packet;
- uses packet-declared Superpowers skills;
- executes;
- persists detailed evidence in repo;
- returns compact final report.

The user should not manually maintain handoffs, SHAs, giant prompts, or repeated policy text.

---

## 12. Fresh-session bootstrap for the next ChatGPT instance

At session start:

1. use Project instructions / uploaded charter only as bootstrap;
2. verify GitHub;
3. read:
   - `AGENTS.md`
   - `docs/INDEX.md`
   - `docs/project/00_PROJECT_CHARTER.md`
   - `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
   - `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
   - `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
   - this handoff;
4. verify `controller/gate0/portfolio-v1` and `main`;
5. read the certified Revision-7 spec and the failed plan closeout if continuing Gate 0;
6. do not trust stale global handoff claims where current controller evidence differs;
7. continue the user's **Codex prompt-compression brainstorming** before creating a reusable workflow artifact.

---

## 13. Authorization boundary at handoff

Authorized now:

- repository read/review;
- ChatGPT brainstorming/design of the Codex task-packet workflow;
- planning-only Revision-2 work when the user chooses to proceed;
- repo-local documentation/task-packet work after the applicable brainstorming approval gate.

Not authorized merely by this handoff:

- product/runtime implementation;
- build/sign;
- live Stage-B probe;
- Generation-B execution;
- provider/cloud calls;
- external network egress beyond normal repository synchronization;
- model download;
- dependency install;
- protected/archive/scored media;
- Gate promotion;
- destructive Git.

---

## 14. Do not lose these process lessons

1. GitHub is durable memory; chat context is disposable.
2. A task packet should bind immutable SHAs and authorization, not rely on "latest".
3. The user's launcher should be a pointer, not a duplicate of the packet.
4. Existing `AGENTS.md` and protocols should absorb recurring rules before inventing more prompt boilerplate.
5. Superpowers routing should be task-triggered, not a checklist copied into every prompt.
6. For Codex, context budget matters: retrieve detail on demand from the repo.
7. Long agent outputs should persist in repo; chat responses should be compact envelopes/pointers.
8. Never sacrifice hard authorization boundaries or verification discipline merely to shorten prompts.
