# Gate 3 ChatGPT Sandbox Candidate — Design Specification

**Date:** 2026-09-14  
**Status:** EXPERIMENT DESIGN — no Gate-3 implementation authority, maturity promotion, or canonical integration created  
**Experiment branch:** `experiment/gate3-chatgpt-sandbox-v1`  
**Experiment base:** `controller/gate3/portfolio-v1@50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Canonical main observed at design time:** `d7ad5a66dec14524de330384fba981b90d62e069`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  

## 1. Purpose

This experiment tests a lower-cost execution model for Gate 3. It does **not** restart Gate 3, redesign the approved architecture, or discard the existing R&D/prototyping work. Its purpose is to recover and materialize already-developed Gate-3 work as durable candidate code, let ChatGPT perform as much non-local implementation work as possible on an isolated branch, and reserve DeepSeek Harness primarily for local runtime execution, FFmpeg/FFprobe validation, integration diagnostics, and bounded repairs that genuinely require the user's machine.

The experiment exists because the controller branch has accumulated extensive design, plan, rehearsal, adversarial-review, and prototype evidence while durable `src/gate3`, `tests/gate3`, and `schemas/gate3` implementation remains absent. The desired correction is **reuse-first durable implementation**, not a second independent redesign.

## 2. Governing authority

The experiment inherits, without widening, the current Gate-3 authority and invariants from its exact base SHA. In particular:

- semantic/model/provider timestamps remain candidate evidence only;
- exact edit boundaries require source-native PTS/timebase evidence;
- VFR frame positions are never inferred by seconds multiplied by nominal FPS;
- source media remains immutable;
- evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` remains a state/availability marker, not an evidence class;
- protected/archive media, provider/cloud calls, model downloads, production promotion, real-media editing/export, and Gate promotion remain unauthorized;
- the approved Gate-3 design, owner resolutions, canonical contracts, and normative T1–T11 temporal decisions remain binding;
- the experiment may never silently upgrade Gate-3 maturity or claim that a sandbox result is a certified Gate milestone.

The authority order remains:

`explicit user authorization > governing specifications/design > implementation plan > sandbox candidate choices`.

When the existing 8,682-line implementation plan conflicts with the approved specification or a later verified owner resolution, the higher authority wins. The plan is implementation guidance, not a substitute for executable reality.

## 3. Core decision

Adopt a **three-role, two-branch-plus-local-runtime** experiment:

1. **Gate 3 Sandbox Builder — branched ChatGPT conversation**
   - writes only to `experiment/gate3-chatgpt-sandbox-v1` during its write epochs;
   - reuses existing Gate-3 plan/prototype/rehearsal material instead of re-researching solved questions;
   - materializes real candidate source/tests/schemas/scripts/docs;
   - applies already-proven residual repairs where they can be encoded without Mac-local runtime;
   - records exact commits and unresolved runtime-only work.

2. **Gate 3 Coordinator / Sandbox Auditor — this original conversation**
   - remains read-only with respect to the sandbox candidate branch during builder epochs;
   - independently reads the branch after each frozen milestone;
   - checks scope, authority, reuse fidelity, evidence semantics, omissions, and overclaims;
   - never approves a result merely because its branched replica produced it;
   - produces findings/rulings, not concurrent edits to the builder branch.

3. **DeepSeek Harness — local Runtime Validator / Integrator**
   - receives an exact frozen sandbox candidate SHA;
   - creates/uses an isolated local worktree or validation branch rather than co-writing the ChatGPT branch;
   - runs Python, filesystem, FFmpeg/FFprobe, full synthetic suite, adversarial probes, and local integration checks;
   - reports measured failures against exact commits;
   - performs only bounded local repairs when explicitly authorized, preferably on a separate DeepSeek candidate branch based on the frozen ChatGPT SHA.

This role separation is intentionally asymmetric. ChatGPT supplies code cheaply under the user's subscription; DeepSeek API expenditure is focused on the operations for which local execution and integration evidence are materially valuable.

## 4. Branch and writer model

### 4.1 Protected surfaces

The following remain untouched by the experiment unless a later explicit owner action authorizes integration:

- `controller/gate3/portfolio-v1`;
- canonical `main`;
- other Gate controller branches;
- shared canonical contracts.

### 4.2 Sandbox branch

`experiment/gate3-chatgpt-sandbox-v1`

The branch started exactly from Gate-3 controller SHA `50fa58344c77188cb240b77e49a7c974c6a5b2cc`.

The branch is an **experimental candidate surface**, not a new Gate and not a maturity-bearing controller.

### 4.3 Write epochs

To avoid simultaneous-writer ambiguity:

**Epoch C — ChatGPT build**

- Sandbox Builder is sole writer to the sandbox branch.
- Auditor is read-only.
- DeepSeek may inspect only if useful; it does not write this branch.

**Freeze**

- Builder records an exact candidate SHA.
- Builder stops writing.

**Epoch D — DeepSeek validation**

- DeepSeek validates the frozen SHA locally.
- If repairs are needed and authorized, they go to a separate validation/fix branch or isolated worktree commit series, not directly onto the frozen ChatGPT branch.
- Auditor compares the frozen candidate, measured DeepSeek results, and any DeepSeek repair branch.

**Next ChatGPT epoch**

- Starts only after an explicit handoff/ruling identifies what, if anything, should be integrated into a new sandbox candidate commit.

No force push, hard reset, destructive cleanup, or hidden rewriting of prior experiment history is authorized.

## 5. Reuse-first rule

The sandbox must not treat the existing Gate-3 work as disposable. Before writing implementation, it creates a reuse manifest mapping each relevant task/file/interface to one of these states:

- `REUSABLE_VERIFIED_REHEARSAL` — materialized previously and passed the relevant rehearsal/test, with no later finding invalidating that behavior;
- `REUSABLE_WITH_KNOWN_PATCH` — prior implementation is usable only with a specific later verified repair;
- `SUPERSEDED` — a later owner ruling, repair spec, or adversarial finding invalidates the earlier form;
- `RUNTIME_REVALIDATION_REQUIRED` — code can be materialized by ChatGPT but its acceptance requires local execution;
- `LOCAL_ONLY_PENDING` — meaningful implementation or verification cannot be completed from GitHub-only ChatGPT access;
- `NOT_READY` — unresolved authority/spec ambiguity makes implementation unsafe.

The Sandbox Builder must prefer transcription/adaptation of `REUSABLE_VERIFIED_REHEARSAL` material over fresh invention. A fresh design is justified only when the existing material is `SUPERSEDED`, `NOT_READY`, or demonstrably incomplete.

## 6. Existing evidence to preserve and exploit

The sandbox begins from these verified facts recorded on the Gate-3 controller branch:

- a prior disposable system rehearsal materialized the full Gate-3 plan and reported all 38 task modules green at that generation;
- the same rehearsal produced a green M2 exit, green authoritative runner, green receipt production, and persisted synthetic evidence in the disposable tree;
- later adversarial certification found that some apparent green evidence was insufficient, most importantly B2 in the discriminating-VFR verifier path;
- B1 survived later adversarial review;
- B2's root cause is known: decisive VFR authority remained caller-authored rather than re-derived from named bytes;
- the B2 repair design has been prototyped against the exact defeating attack and the honest chain;
- the dependency-safe M-8 ingress fix has also been prototyped and shown not to reject the honest baseline;
- Task-6-block, section-2 drift, M-A, M-B, and M-6-res have reproduced mechanical fixes;
- authoritative durable Gate-3 implementation remains absent on the real controller branch.

The experiment therefore treats the prior R&D as a source of candidate implementation and regression tests, **not** as certification of the final sandbox code.

## 7. Implementation decomposition

The Sandbox Builder will materialize the real candidate in coherent clusters rather than re-run 38 rounds of broad design review.

### Cluster A — Core temporal primitives and mappings

Covers the responsibilities represented by Tasks 1–12:

- package/schema subset foundation;
- exact rational/timebase arithmetic;
- PTS presentation table;
- snapping;
- precision;
- T7 VFR classification;
- tail semantics;
- duration;
- discontinuity;
- ordinal/DTS;
- timeline domain;
- mapping/T10 validation.

Primary rule: reuse the already specified interfaces and proven rehearsal behavior; do not reopen T1–T11.

### Cluster B — Ingress, revision, refinement, and evidence

Covers Tasks 13–19:

- pre-revision;
- refinement request;
- ingress;
- match relations;
- deterministic source-native refinement;
- emission/consumption rules;
- fixture attestation.

Mandatory known patch: incorporate the dependency-safe M-8 enforcement and preserve the existing A.1 projection ruling.

### Cluster C — Editorial decision, planning, placement, QC, and resource lease

Covers Tasks 20–25:

- human editorial decision typing;
- presentation manifest;
- versioned edit plan;
- timeline placement;
- technical/editorial QC separation;
- heavy-execution lease and resource ceilings.

Synthetic-human structural tests remain non-authoritative for real editorial status.

### Cluster D — Schemas, fixture generator/catalog, contract guard

Covers Tasks 26–29:

- the 12 Gate-3 schemas;
- schema-conformance coverage, including M-8 negative mutations;
- pure in-repo synthetic generator;
- fixture catalog/oracles;
- contract-compatibility guard;
- explicit `.gitignore` precondition handling where required by the plan's guard.

This cluster forms the durable M2 candidate surface but does not promote maturity.

### Cluster E — M3 verifier/render/receipt/suite candidate

Covers the source/script/test work represented by Tasks 30–38, respecting the known `31 before 30` dependency where actual measurement is required.

ChatGPT may write the static implementation, tests, scripts, adapters, receipt logic, and persisted-artifact wiring. Acceptance of container measurement, render round-trip, full synthetic execution, and resource evidence is deferred to DeepSeek's Mac-local validation epoch.

Mandatory known patches include:

- B2 remeasurement of named control/fixture bytes;
- fail-closed absent container paths;
- reported-versus-measured comparison;
- measured CFR/VFR contrast;
- mandatory `fixture_is_discriminating` check;
- receipt paths and production caller wiring;
- measurement/verifier stream-index cross-check;
- run-manifest staging;
- Task-6 test placement correction where still relevant after materialization;
- section-2/runtime interface drift elimination.

## 8. TDD and proof model

The experiment separates **code authored by ChatGPT** from **runtime proof**.

For ordinary pure-Python behavior, candidate commits should preserve test-first intent wherever practical. For bugs already known from adversarial review, the sandbox must include regression tests that encode the exact known failure, not a weaker proxy.

For B2 specifically, the required local validation sequence is:

1. establish a candidate state where the exact defeating attack is represented as a regression test;
2. on the local validator, demonstrate that the pre-fix behavior fails the security/evidence expectation when a suitable historical/pre-fix commit is available;
3. run the fixed candidate and show the attack is rejected;
4. show the honest chain remains accepted;
5. show absent paths and invented digests fail closed;
6. show the real discriminating fixture satisfies the mandatory discriminator.

If Git history cannot conveniently reproduce the RED state without fabricating it, record that limitation rather than inventing a false TDD claim.

No ChatGPT-authored assertion that a Mac/FFmpeg-dependent test "passes" is accepted without fresh local execution evidence.

## 9. Six-Cycle Builder–Critic framework

Every frozen sandbox milestone is reviewed through six explicit cycles.

### Cycle 1 — Authority / traceability

Check:

- exact base and candidate SHA;
- no writes to controller/main/other Gates;
- approved design and owner resolutions preserved;
- every reused component classified in the reuse manifest;
- no maturity or real-media claim introduced.

### Cycle 2 — Implementation correctness

Check:

- file/interface consistency;
- known residual fixes actually encoded;
- no stale superseded parameter or authority channel;
- no accidental duplication of plan text instead of executable code;
- imports and dependency order coherent.

### Cycle 3 — Verification / adversarial evidence

Check:

- regression tests target the exact prior defeats;
- fail-closed behavior for absent/corrupt/mismatched evidence;
- no caller-authored field can silently substitute for independently measured authority;
- DeepSeek local runtime evidence is tied to the exact frozen SHA.

### Cycle 4 — Architecture / integration

Check:

- source-native refinement remains the only binding-eligible producer;
- editorial/technical QC separation remains intact;
- mapping artifacts remain separate canonical derived artifacts;
- no M3 convenience shortcut weakens T1–T11 or verifier independence.

### Cycle 5 — Repository / operational readiness

Check:

- expected files are tracked;
- no generated media, secrets, caches, or large binary fixtures committed;
- scripts reference real paths and declared interfaces;
- run manifest, receipt, verifier evidence paths are stageable/persistable;
- local resource ceilings and concurrency-one heavy execution can be measured.

### Cycle 6 — Strategic value / next frontier

Check:

- what percentage of candidate code is durable and validated;
- which residuals genuinely require DeepSeek/local execution;
- whether another ChatGPT repair epoch is cheaper than another DeepSeek implementation cycle;
- whether the candidate has reached the point where selective backport/integration review is justified;
- whether continuing the sandbox is still saving cost or has begun duplicating effort.

## 10. Iterative refinement record

The design was deliberately refined in multiple passes before execution.

### Refinement 1 — Feasibility and cost

Initial idea: let ChatGPT write a separate Gate-3 candidate and let DeepSeek test it.

Problem found: if treated as an independent reimplementation, it would duplicate the large prior R&D investment.

Change: make the experiment **reuse-first**. The existing plan, rehearsal, repair specs, and green materialized behavior are inputs; fresh invention is exceptional.

### Refinement 2 — Independence and writer safety

Problem found: the user plans to branch the ChatGPT conversation, so builder and reviewer share a common historical context and model family. They are not statistically independent. Concurrent ChatGPT/DeepSeek writes to one branch would also weaken provenance.

Change:

- separate roles: Builder vs Auditor vs DeepSeek Runtime Validator;
- auditor stays read-only;
- exact SHA freeze between ChatGPT and DeepSeek epochs;
- any DeepSeek repair goes to a separate branch/worktree, never silently onto the frozen ChatGPT branch.

### Refinement 3 — Prevent another all-or-nothing stall

Problem found: reproducing the old rule "nothing durable until all 38 are perfect" would recreate the current failure mode.

Change: durable progress is tracked per cluster and per evidence state. A blocker in Cluster E/M3 does not erase or forbid durable, correctly tested Cluster A–D work. Gate maturity remains separate from implementation progress.

### Refinement 4 — Quality control without expensive broad re-review

Problem found: lowering DeepSeek use could accidentally lower adversarial quality.

Change: reserve DeepSeek for the highest-value checks: actual local runtime, FFmpeg/FFprobe, exact known adversarial probes, full integration, and measured resource evidence. Use the Auditor chat for low-cost independent repository review before and after those local runs.

### Refinement 5 — Failure containment and exit discipline

Problem found: an experiment can itself become another endless repair loop.

Change: sandbox remediation is bounded. Default maximum after the first full local validation is two targeted repair/validation generations. If a load-bearing blocker remains, stop and report it; do not silently begin another broad redesign or certification loop.

## 11. Progress model

Do not report only `0/38` or a maturity token. Track two orthogonal states.

### Engineering progress

For each cluster/task/file:

`NOT_MATERIALIZED -> MATERIALIZED -> REVIEWED_STATICALLY -> LOCAL_UNIT_GREEN -> INTEGRATED_GREEN -> ADVERSARIAL_GREEN`

A state is reported only with the evidence appropriate to it.

### Gate maturity

Remains independently controlled by the authoritative Gate process. This experiment does not change `M1_CONTRACTED`.

A possible sandbox report may therefore honestly say:

> `31/38 task surfaces materialized; 27 locally green; 4 awaiting FFmpeg validation; 3 blocked; authoritative Gate-3 maturity remains M1_CONTRACTED.`

## 12. Promotion/backport rule

No sandbox commit is merged into the real Gate-3 controller automatically.

A successful experiment produces a **candidate integration package** containing:

- frozen ChatGPT candidate SHA;
- any DeepSeek repair SHA(s);
- exact local commands and outputs tied to those SHAs;
- Six-Cycle Auditor verdict;
- changed-path inventory;
- unresolved `NOT_OBSERVED`/blocked items;
- recommendation: `REJECT`, `PARTIAL_BACKPORT`, or `CANDIDATE_FOR_GATE3_INTEGRATION_REVIEW`.

Actual Gate-3 integration requires a separate explicit owner authorization and an integration procedure that preserves the controller's history and authority.

## 13. Advantages

- Reuses rather than discards the existing Gate-3 R&D investment.
- Moves progress from disposable `/tmp` rehearsal into durable candidate code.
- Shifts routine code production away from metered DeepSeek API use.
- Reserves DeepSeek for local capabilities ChatGPT cannot prove remotely.
- Keeps the real Gate-3 controller uncontaminated by an experiment.
- Gives the original coordinator a separate audit role with cleaner context.
- Makes partial progress visible without falsely promoting the Gate.
- Converts known adversarial findings into concrete regression tests instead of another broad prose-certification cycle.

## 14. Risks and mitigations

### Risk: same-model self-review correlation

The Builder and Auditor are branched from the same prior conversation/model family.

**Mitigation:** distinct role prompts, auditor read-only discipline, exact-SHA review, evidence-first rulings, and DeepSeek as a third independent runtime validator.

### Risk: sandbox drifts from real Gate-3 controller

**Mitigation:** bind exact base SHA; never silently rebase. If the real controller advances materially, perform a deliberate stale-base review before any backport.

### Risk: ChatGPT writes code that cannot run on the user's Mac

**Mitigation:** classify such work `RUNTIME_REVALIDATION_REQUIRED`; DeepSeek performs the local execution before acceptance.

### Risk: plan bugs are copied into source

**Mitigation:** reuse manifest distinguishes verified rehearsal material from superseded/known-patch material; known B2/M-8/material findings must be applied at materialization time.

### Risk: cost-saving experiment becomes duplicate full implementation

**Mitigation:** no fresh broad architecture research; no second 8,000-line plan; use existing interfaces and snippets; stop when work becomes local-runtime-dominant and hand to DeepSeek.

### Risk: experimental success is confused with Gate completion

**Mitigation:** every milestone explicitly states `SANDBOX CANDIDATE ONLY`; maturity remains `M1_CONTRACTED`; no automatic merge/promotion.

## 15. Stop conditions

Stop the sandbox and report rather than continue when any of the following occurs:

- approved design/spec authority is genuinely ambiguous on a load-bearing behavior;
- the real Gate-3 controller advances in a way that invalidates the experiment base;
- completing the next step requires protected media, provider/cloud access, model download, production export, or other unauthorized action;
- a necessary local runtime failure cannot be diagnosed from the evidence DeepSeek can provide;
- two targeted sandbox repair generations fail to close a load-bearing blocker;
- the sandbox begins requiring wholesale reimplementation of already-proven areas rather than reuse;
- expected cost advantage disappears because nearly all remaining work is local-runtime/DeepSeek-only.

## 16. Success criteria for the experiment

The experiment is successful if it demonstrates, without touching the real Gate-3 controller, that:

1. a substantial fraction of the previously disposable Gate-3 implementation can be recovered into durable source/tests/schemas without reopening settled architecture;
2. the known B2 and material residual repairs can be represented in executable candidate code and exact regression tests;
3. DeepSeek can take a frozen ChatGPT candidate and spend its effort primarily on local validation/integration rather than rediscovering the implementation;
4. the original Gate-3 coordinator can independently audit the result from repository evidence;
5. the resulting integration package is materially cheaper and clearer than another broad plan-repair/certification loop.

Success of the experiment is **not** itself success or completion of Gate 3.

## 17. Conversation roles after ChatGPT branching

Recommended chat names:

- **Current/original chat:** `Gate 3 Coordinator — Sandbox Auditor`
- **Branched implementation chat:** `Gate 3 Sandbox Builder`

The branched Builder receives an execution prompt only after this design and its accompanying implementation plan are reviewed. The original chat remains the checker of Builder output and later DeepSeek runtime evidence.
