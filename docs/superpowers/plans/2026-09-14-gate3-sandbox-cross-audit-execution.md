# Gate 3 Sandbox Cross-Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans as appropriate. Every role must obey its branch ownership contract and freeze exact SHAs before audit/validation handoffs.

**Goal:** Produce a reuse-first Gate-3 candidate, an independent targeted challenger candidate, two sealed audit streams, one bounded reciprocal cross-audit, an evidence-based reconciliation, and then a finite DeepSeek Mac-local validation packet without touching the real Gate-3 controller branch.

**Architecture:** Four isolated working branches plus one planning branch. Builder A and Challenger B create independent candidate evidence. Master Auditor and Cold Code Auditor write only durable audit reports to their own branches. Candidate SHAs are frozen before audit. Auditor reports are sealed from one another until each auditor has completed A-only, B-only, and A-vs-B reports. DeepSeek begins only after reconciliation selects an exact candidate/hybrid SHA.

**Tech Stack:** Git/GitHub; Python 3.14 standard library; `unittest`; Gate-3 JSON schemas and scripts; FFmpeg/ffprobe 9.0.1 only during DeepSeek local validation; no package/network/provider/model installation.

**Spec:** `docs/superpowers/specs/2026-09-14-gate3-sandbox-cross-audit-design.md`

## Global Constraints

- Common authority base: `50fa58344c77188cb240b77e49a7c974c6a5b2cc`.
- Real Gate-3 controller, canonical `main`, other Gate controllers, and shared canonical contracts are not writable surfaces for this experiment.
- Gate-3 maturity remains `M1_CONTRACTED` unless separately promoted by authorized Gate process.
- Protected/archive media, provider/cloud calls, model downloads, production export, and real-media editing remain unauthorized.
- Candidate writers write only their own candidate branch.
- Auditors write only their own audit branch.
- Planning updates go only to the planning branch.
- Candidate and audit freezes are immutable references; later changes produce new SHAs.
- Sealed audit independence is mandatory before cross-audit.
- One reciprocal cross-audit round only by default.
- DeepSeek heavy/local FFmpeg execution concurrency remains 1.
- Runtime-dependent claims remain `NOT_OBSERVED` until fresh local evidence exists for the exact frozen SHA.
- Default post-validation repair budget: at most two targeted generations.

---

## Phase 0 — Orchestration setup

### Task 0.1: Freeze authority and branches

Required branches:

- `planning/gate3-sandbox-cross-audit-v1`
- `experiment/gate3-builder-a-reuse-v1`
- `experiment/gate3-challenger-b-v1`
- `audit/gate3-master-auditor-v1`
- `audit/gate3-cold-code-auditor-v1`

All candidate/auditor branches start from `50fa58344c77188cb240b77e49a7c974c6a5b2cc`.

The prior `experiment/gate3-chatgpt-sandbox-v1` is preserved as historical design/planning evidence and is not the active Builder branch.

### Task 0.2: Install role contracts

Each active branch receives `docs/experiments/gate3-cross-audit/ROLE_ASSIGNMENT.md` containing:

- role identity;
- branch ownership;
- allowed reads;
- forbidden writes;
- required outputs;
- freeze protocol;
- current authority SHA;
- no-maturity/no-protected-media constraints.

### Task 0.3: Create planning dashboard

Planning branch receives:

- `docs/experiments/gate3-cross-audit/STATUS.md`
- `docs/experiments/gate3-cross-audit/DECISION_LOG.md`

`STATUS.md` is the owner-facing progress surface. It records only verified stage transitions and exact SHAs.

---

## Phase 1 — Builder A: reuse-first materialization

### Task 1.1: Build reuse manifest

Builder A creates:

- `docs/experiments/gate3-cross-audit/BUILDER_A_REUSE_MANIFEST.md`
- `docs/experiments/gate3-cross-audit/BUILDER_A_PROGRESS.md`

For Gate-3 Tasks 1–38 classify each surface as:

- `REUSABLE_VERIFIED_REHEARSAL`
- `REUSABLE_WITH_KNOWN_PATCH`
- `SUPERSEDED`
- `RUNTIME_REVALIDATION_REQUIRED`
- `LOCAL_ONLY_PENDING`
- `NOT_READY`

No task is silently treated as reusable because a prose plan once said GREEN.

### Task 1.2: Materialize non-superseded prior work

Use the approved design, current Gate-3 plan, disposable full-system rehearsal, certified findings, B2 repair specification, M-8 proof, and later mechanical fixes.

Default action for previously materialized valid code: adapt/transcribe into durable `src/gate3`, `tests/gate3`, `schemas/gate3`, and declared scripts rather than redesign.

### Task 1.3: Apply known repairs while materializing

Mandatory regression surfaces include B2, M-8, Task-6-block, section-2 drift, `.gitignore`, run-manifest persistence, and receipt/measurement `stream_index` binding.

For B2, encode the exact defeating attacks, not weaker proxy tests.

### Task 1.4: Static Six-Cycle self-review

Builder A reviews its candidate through all six cycles and records unresolved local-runtime items without claiming they pass.

### Task 1.5: Freeze Candidate A

Create `BUILDER_A_FREEZE.md` recording:

- exact candidate SHA;
- base SHA;
- changed files;
- reused sources/provenance;
- authored tests;
- observed versus unobserved verification;
- unresolved risks;
- no Gate promotion claim.

Stop writing Candidate A until audit results authorize a new generation.

---

## Phase 2 — Challenger B: independent targeted challenge

### Task 2.1: Receive only the targeted authority packet

Before first freeze, Challenger B must not inspect Builder A implementation or auditor reports.

It reads the frozen Gate-3 authority/design, current certified blocker/material findings, B2 repair requirements, M-8 requirements, and canonical contracts needed to evaluate the targeted surfaces.

### Task 2.2: Independently attack the highest-risk surfaces

At minimum inspect/implement adversarial alternatives for:

- B2 discriminating-VFR authority and byte remeasurement;
- receipt/verifier binding;
- M-8 ingress constraints;
- measurement `stream_index` binding;
- run-manifest persistence;
- any other latest certified residual that remains load-bearing.

Challenger B is not required to duplicate the entire 38-task implementation.

### Task 2.3: Write challenger candidate artifacts

Create code/tests only where independent implementation adds information. Create:

- `CHALLENGER_B_SCOPE.md`
- `CHALLENGER_B_FINDINGS.md`
- `CHALLENGER_B_FREEZE.md`

Every proposed patch must state what defect or uncertainty it addresses and what evidence would falsify it.

### Task 2.4: Freeze Candidate B

Record exact SHA and stop writing pending audits.

---

## Phase 3 — Sealed Master Auditor baseline reports

### Task 3.1: Master A-only audit

Input: authority packet + frozen Candidate A SHA only.

Output on Master branch:

`docs/experiments/gate3-cross-audit/MASTER_AUDIT_A.md`

Required sections:

- authority/scope;
- Six-Cycle results;
- correctness findings by severity;
- reuse fidelity;
- known-repair coverage;
- runtime-dependent `NOT_OBSERVED` items;
- candidate disposition: `ACCEPT_FOR_COMPARISON`, `NEEDS_TARGETED_REPAIR`, or `REJECT_FOR_COMPARISON`.

Do not use Candidate B or Cold Auditor reports as evidence.

### Task 3.2: Master B-only audit

Input: authority packet + frozen Candidate B SHA only.

Output:

`MASTER_AUDIT_B.md`

Use the same rubric and do not rewrite A findings.

### Task 3.3: Master A-vs-B comparison

Only after 3.1 and 3.2 are committed.

Output:

`MASTER_A_VS_B.md`

Classify each material difference as:

- `A_STRONGER`
- `B_STRONGER`
- `COMPATIBLE_COMBINATION`
- `CONFLICT_REQUIRES_RUNTIME`
- `BOTH_DEFECTIVE`
- `NO_MATERIAL_DIFFERENCE`

Freeze the report. Master must still not read Cold reports.

---

## Phase 4 — Sealed Cold Code Auditor baseline reports

### Task 4.1: Cold A-only audit

Fresh ChatGPT receives compact authority packet + Candidate A frozen SHA. It must not receive Master reports or prior chat history.

Output:

`COLD_AUDIT_A.md`

### Task 4.2: Cold B-only audit

Separate prompt; compact authority packet + Candidate B frozen SHA. No Master reports.

Output:

`COLD_AUDIT_B.md`

### Task 4.3: Cold A-vs-B comparison

Only after 4.1 and 4.2 are committed.

Output:

`COLD_A_VS_B.md`

Freeze all three before cross-audit.

---

## Phase 5 — Reciprocal cross-audit

### Task 5.1: Master reviews Cold reports

After both baseline audit triples are frozen, Master may read the Cold triple and write:

`MASTER_REVIEW_OF_COLD_AUDIT.md`

It must identify:

- findings it agrees with and evidence;
- findings it rejects and evidence;
- findings Cold caught that Master missed;
- findings Master believes remain unresolved;
- any bias/assumption exposed by the independent review.

### Task 5.2: Cold reviews Master reports

Cold independently reads the Master triple and writes:

`COLD_REVIEW_OF_MASTER_AUDIT.md`

Same structure.

### Task 5.3: Stop recursive review

No automatic reply-to-reply audit. Any further review requires owner authorization because additional recursion has declining information value and rising token/context cost.

---

## Phase 6 — Evidence-based reconciliation

### Task 6.1: Master reconciliation

Master reads:

- frozen A and B;
- both baseline audit triples;
- both reciprocal cross-reviews.

Output:

`FINAL_RECONCILIATION.md`

For every material disputed surface choose exactly one:

- `ACCEPT_A`
- `ACCEPT_B`
- `COMBINE_COMPATIBLE`
- `REJECT_BOTH`
- `RUNTIME_DECISION_REQUIRED`
- `OWNER_DECISION_REQUIRED`

No majority-vote rule is allowed. Cite governing spec/test/evidence for every load-bearing choice.

### Task 6.2: Define selected candidate construction

Reconciliation identifies:

- selected base candidate SHA;
- exact Challenger commits/files to integrate, if any;
- files that must remain from A;
- files that must remain from B;
- unresolved runtime questions;
- exact local test matrix.

### Task 6.3: Owner checkpoint

The user reviews reconciliation before any hybrid/integration or DeepSeek validation branch is created.

---

## Phase 7 — Selected/hybrid candidate construction (deferred until owner checkpoint)

Create a new branch from the reconciliation-selected base only after Task 6.3.

The branch name is assigned at that time, for example:

`experiment/gate3-selected-candidate-v1`

A designated integrator applies only reconciliation-approved changes. Candidate A/B remain untouched historical evidence.

Freeze selected candidate SHA.

---

## Phase 8 — DeepSeek runtime validation (deferred until selected SHA exists)

Create a dedicated validation branch/worktree from the exact selected candidate SHA.

DeepSeek receives a bounded prompt that says, in substance:

- do not redesign Gate 3;
- do not reopen solved architecture;
- run the supplied validation matrix against exact SHA;
- execute Python/local filesystem/FFmpeg/ffprobe/full suite;
- reproduce exact B2 adversarial probes;
- check manifests/receipts/persisted artifacts/resource ceilings;
- distinguish measured failures from editorial inference;
- if repair is authorized, commit only to the validation/repair branch;
- do not write A/B/auditor/controller/main branches.

Heavy execution concurrency remains 1.

---

## Phase 9 — Bounded repair and final experiment disposition

After first full local validation:

1. classify failures by root cause;
2. permit at most two targeted repair/validation generations by default;
3. re-run the exact affected tests plus the full serial suite;
4. preserve every prior frozen SHA/report;
5. stop with `NEEDS_WORK` if a load-bearing blocker remains after the bounded budget.

The experiment ends with an `INTEGRATION_DECISION.md` on the planning branch summarizing verified candidate state and whether a separate authorized Gate-3 backport/integration action is justified.

---

## Status transitions

The owner-facing `STATUS.md` follows this sequence:

- [x] Architecture brainstorm approved
- [x] Planning branch established
- [x] Active role branches established
- [ ] Role contracts committed
- [ ] Builder A candidate frozen
- [ ] Challenger B candidate frozen
- [ ] Master A-only audit frozen
- [ ] Master B-only audit frozen
- [ ] Master comparison frozen
- [ ] Cold A-only audit frozen
- [ ] Cold B-only audit frozen
- [ ] Cold comparison frozen
- [ ] Reciprocal cross-audits frozen
- [ ] Final reconciliation frozen
- [ ] Owner selects candidate/hybrid path
- [ ] Selected candidate frozen
- [ ] DeepSeek local validation complete
- [ ] Bounded repair complete or stopped
- [ ] Experiment integration decision recorded

## Completion rule

No phase is marked complete because an agent says it is complete. The coordinator verifies the exact Git branch/SHA/file evidence first. Runtime GREEN requires fresh local execution evidence. Gate-3 completion/promotion remains outside this sandbox plan.