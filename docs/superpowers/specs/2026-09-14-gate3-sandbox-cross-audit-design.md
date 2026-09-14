# Gate 3 Sandbox Cross-Audit — Design Specification

**Date:** 2026-09-14  
**Status:** APPROVED EXPERIMENT DESIGN — candidate/audit orchestration only  
**Planning branch:** `planning/gate3-sandbox-cross-audit-v1`  
**Common Gate-3 authority base:** `controller/gate3/portfolio-v1@50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  

## 1. Purpose

This experiment reduces DeepSeek API cost without discarding the large body of Gate-3 R&D already performed. It does not restart Gate 3, create a new Gate, promote maturity, touch protected/archive media, or authorize production editing/export.

The experiment separates implementation, independent challenge, audit, reconciliation, and Mac-local runtime validation so that each role has exclusive write ownership and durable Git evidence.

## 2. Core principles

1. **Reuse first.** Previously materialized/proven Gate-3 work is source material; solved questions are not reopened without evidence of a defect.
2. **Candidates are isolated.** Each candidate writer writes only its own branch.
3. **Auditors are write-enabled only on their own audit branch.** They are read-only toward candidate branches and toward each other during the sealed phase.
4. **Audit findings are durable Git artifacts, not chat-only conclusions.**
5. **Sealed independence precedes cross-audit.** No auditor reads the other auditor's reports until both have completed their own A-only, B-only, and A-vs-B reports.
6. **Evidence, not voting, resolves disagreement.** Authoritative specifications, executable tests, measured runtime evidence, and provenance outrank majority opinion.
7. **Runtime validation is last.** DeepSeek is reserved primarily for the Mac-local work ChatGPT cannot perform: Python/local filesystem integration, FFmpeg/ffprobe, exact adversarial probes, full suite, and measured resource evidence.
8. **No endless review recursion.** Cross-audit is one bounded round followed by reconciliation.
9. **Gate maturity and engineering progress remain separate.** Sandbox success never silently promotes Gate 3.

## 3. Branch topology and ownership

| Role | Branch | Writes own branch | May write candidate A/B | Reads |
|---|---|---:|---:|---|
| Planning / coordination | `planning/gate3-sandbox-cross-audit-v1` | yes | no | all durable artifacts as needed |
| Builder A — reuse-first primary candidate | `experiment/gate3-builder-a-reuse-v1` | yes | A only | authority + prior Gate-3 R&D; not Challenger output before freeze |
| Challenger B — independent high-risk challenge | `experiment/gate3-challenger-b-v1` | yes | B only | frozen authority + targeted problem packet; not Builder A implementation before B freeze |
| Master Auditor — context-rich | `audit/gate3-master-auditor-v1` | yes | no | frozen A/B; later Cold reports only after sealed phase |
| Cold Code Auditor — fresh context | `audit/gate3-cold-code-auditor-v1` | yes | no | frozen A/B + authority packet; later Master reports only after sealed phase |
| Selected/hybrid integrator | **deferred branch** | later | never retroactively edits A/B | created only after reconciliation |
| DeepSeek runtime validator | **deferred validation/repair branch** | later | never edits frozen A/B | created from selected frozen candidate |

No force push, hard reset, branch rewriting, destructive cleanup, or writes to `controller/gate3/portfolio-v1`, canonical `main`, other Gate controllers, or shared canonical contracts are authorized by this experiment.

## 4. Role definitions

### 4.1 Builder A — Reuse-First Primary Candidate

Builder A is the main implementation writer. It receives the full project history available in the branched ChatGPT conversation and must exploit the existing Gate-3 design, implementation plan, disposable full-system rehearsal, B2 repair specification, M-8 repair evidence, and other verified residual fixes.

Builder A must not perform a fresh architectural redesign. It creates a durable candidate implementation under the existing approved design and records provenance for reused versus freshly authored surfaces.

Expected control artifacts include a reuse manifest, progress ledger, unresolved-local-runtime list, and a final frozen candidate SHA.

### 4.2 Challenger B — Fresh Targeted Challenger

Challenger B is not a second full Gate-3 reimplementation. Its value comes from independence on the highest-risk or unresolved surfaces.

It receives only the frozen authority/design packet and a targeted challenge scope. It should independently solve or test load-bearing areas such as B2 verifier authority, M-8 ingress constraints, receipt/verifier binding, stream-index binding, run-manifest persistence, and other residual findings identified in the latest certified record.

Before its first freeze it must not read Builder A implementation or audit reports. Its output may be code, adversarial tests, alternative interfaces where permitted by authority, and a concise rationale. It writes only Branch B.

### 4.3 Master Auditor — Context-Rich Auditor

This original Gate-3 coordinator conversation acts as Master Auditor. It knows the historical rationale and can detect regressions against prior rulings.

It writes only `audit/gate3-master-auditor-v1`. It never patches A or B.

Its sealed outputs are separate commits/reports:

1. `MASTER_AUDIT_A.md` — evaluate A without using B as a benchmark.
2. `MASTER_AUDIT_B.md` — evaluate B on its own merits.
3. `MASTER_A_VS_B.md` — compare after both single-candidate reports are frozen.

Only after the Cold Auditor freezes its three corresponding reports may Master read them and write:

4. `MASTER_REVIEW_OF_COLD_AUDIT.md`.
5. `FINAL_RECONCILIATION.md` after the reciprocal cross-audit is also available.

### 4.4 Cold Code Auditor — Fresh Independent Auditor

The Cold Code Auditor is a fresh ChatGPT session with no inherited conversation history. It receives a compact authority packet, exact frozen candidate SHAs, and a strict audit rubric.

It writes only `audit/gate3-cold-code-auditor-v1` and does not patch candidates.

Its sealed outputs mirror Master:

1. `COLD_AUDIT_A.md`
2. `COLD_AUDIT_B.md`
3. `COLD_A_VS_B.md`

It must not inspect Master audit reports until all three are committed. Then it writes one bounded cross-review:

4. `COLD_REVIEW_OF_MASTER_AUDIT.md`

No further auditor-of-auditor recursion is allowed without explicit owner authorization.

### 4.5 DeepSeek Harness — Runtime Validator

DeepSeek begins only after reconciliation identifies a selected candidate or selected hybrid composition and that candidate is frozen.

DeepSeek receives exact SHAs and a bounded validation matrix. It performs the local operations ChatGPT cannot prove remotely: Python execution, filesystem behavior, FFmpeg/ffprobe, synthetic media generation, exact B2 adversarial probes, full serial suite, integration, resource ceilings, and persisted receipt/run-manifest checks.

The validation branch is created only when the selected candidate base is known. DeepSeek never writes frozen A/B or auditor branches. If repairs are authorized, they occur on a dedicated validation/repair branch and are independently reviewed.

## 5. Sealed audit protocol

### Phase S0 — Candidate build

Builder A and Challenger B may work in parallel because branches and write paths are isolated. They do not inspect one another's candidate code before their first frozen SHA.

### Phase S1 — Candidate freeze

Each writer records:

- exact branch;
- exact candidate SHA;
- authority/base SHA;
- files changed;
- tests authored;
- runtime claims actually observed versus not observed;
- unresolved items;
- no maturity claim.

Candidate SHAs become immutable references for audit. Later repairs create new SHAs; old audited SHAs remain historical evidence.

### Phase S2 — Independent single-candidate audits

Master and Cold each receive Candidate A first and produce their A-only reports. Then they receive Candidate B and produce B-only reports. Separate prompts are used for each step.

A same-session auditor cannot literally forget the earlier candidate, so the A-only/B-only reports are not treated as statistically blind. Their value is structured separation. True perspective diversity comes from the independent Cold Auditor and Challenger B.

### Phase S3 — Independent comparison

Each auditor compares A and B only after its two single-candidate reports are frozen. Comparison must distinguish:

- mutually compatible improvements;
- contradictory implementations;
- authority violations;
- stronger adversarial coverage;
- unverified runtime assumptions;
- candidate surfaces that should not be combined.

### Phase S4 — Reciprocal cross-audit

After both auditors freeze A-only, B-only, and comparative reports:

- Master reads Cold's three reports and writes one review.
- Cold reads Master's three reports and writes one review.

These may occur independently. Neither edits the other's branch.

### Phase S5 — Reconciliation

Master writes `FINAL_RECONCILIATION.md` using candidate code, both audit sets, and both reciprocal reviews.

Reconciliation is evidence-weighted, not vote-weighted. Each disputed item must be classified as one of:

- `ACCEPT_A`
- `ACCEPT_B`
- `COMBINE_COMPATIBLE`
- `REJECT_BOTH`
- `RUNTIME_DECISION_REQUIRED`
- `OWNER_DECISION_REQUIRED`

The report must identify the exact candidate/hybrid construction to validate, unresolved risks, and the finite DeepSeek runtime test matrix.

## 6. Six-Cycle Iterative Refinement rubric

Every candidate and every final reconciliation is checked through all six cycles.

### Cycle 1 — Project state / authority / traceability

Verify exact SHA, branch ownership, authority order, scope boundaries, no Gate promotion, no protected-media/provider authorization, and provenance of reused work.

### Cycle 2 — Prototype / implementation quality

Verify code completeness, interface consistency, reuse fidelity, known repairs, failure handling, test specificity, and absence of stale/superseded authority channels.

### Cycle 3 — Verification / runtime evidence

Separate static claims from actually executed evidence. Require exact adversarial tests for known defeats. Mark FFmpeg/Mac-dependent claims `NOT_OBSERVED` until DeepSeek proves them on the frozen SHA.

### Cycle 4 — Architecture / integration

Check T1–T11, source-native binding, verifier independence, technical/editorial QC separation, mapping artifacts, immutable source rules, and no semantic timestamp promotion.

### Cycle 5 — Repository / execution readiness

Check tracked files, manifests, receipts, scripts, `.gitignore`, deterministic fixture recipes, no committed generated media, path correctness, bounded resource policy, and branch provenance.

### Cycle 6 — Strategic refinement / next frontier

Ask whether the next action reduces uncertainty at reasonable cost. Prefer a targeted challenge or local runtime probe over broad re-analysis. Stop if the experiment begins duplicating solved work or entering an unbounded repair loop.

## 7. Known high-risk checks

At minimum the experiment preserves the currently known Gate-3 risks and repairs:

- B2: verifier must re-measure named control/fixture bytes; caller-authored VFR classification is never decisive.
- B2 adversarial probes include tampered VFR strings with real digests, wrong bytes with expected classifications, invented digests, absent paths, honest chain, and mandatory discriminating fixture proof.
- M-8: constrained A.1 fields are enforced dependency-safely without causing the honest baseline to be rejected or raising a TypeError on malformed `config_digest`.
- Task-6-block placement/labeling issue.
- Section-2 interface/parameter drift.
- `.gitignore` prerequisite where required by Task 29.
- run-manifest persistence/staging.
- receipt measurement `stream_index` cross-check.

These are not permission to reopen approved architecture; they are regression targets.

## 8. Progress and status model

The planning branch contains the live experiment dashboard. Candidate/audit branches contain only role-specific durable outputs.

Engineering states:

`NOT_STARTED -> MATERIALIZED -> STATICALLY_REVIEWED -> LOCAL_UNIT_GREEN -> INTEGRATED_GREEN -> ADVERSARIAL_GREEN`

Audit states:

`NOT_STARTED -> A_ONLY_FROZEN -> B_ONLY_FROZEN -> COMPARISON_FROZEN -> CROSS_AUDIT_FROZEN -> RECONCILED`

Gate-3 maturity remains controlled separately and currently remains `M1_CONTRACTED`.

## 9. Deferred branches

Two branches are intentionally **not** created during setup because their correct base SHA is not yet knowable:

1. Selected/hybrid integration branch — created from the reconciliation-approved candidate base.
2. DeepSeek validation/repair branch — created from the exact selected/hybrid frozen SHA.

Creating either early would weaken provenance and invite accidental work against the wrong base.

## 10. Failure containment

- No candidate edits after its audit freeze without a new candidate SHA and explicit re-audit scope.
- No auditor writes code into A or B.
- No auditor reads the other auditor's sealed reports before its own three baseline reports are committed.
- One reciprocal cross-audit round only by default.
- After the first full DeepSeek local validation, no more than two targeted repair/validation generations by default.
- A remaining load-bearing blocker after the bounded repair budget yields `NEEDS_WORK`, not another broad redesign loop.

## 11. Success criteria

The experiment succeeds operationally if it produces:

1. a durable reuse-first Candidate A;
2. an independent targeted Candidate B on the load-bearing residuals;
3. two sealed audit triples;
4. one reciprocal cross-audit from each auditor;
5. an evidence-based reconciliation selecting an exact candidate/hybrid;
6. a bounded DeepSeek runtime validation packet;
7. fresh local runtime evidence tied to the selected SHA;
8. a clear accept/repair/reject disposition without modifying the real Gate-3 controller during the experiment.

It does not succeed merely because one model says the code is correct.

## 12. Reusable orchestration pattern

If this experiment performs well, the reusable project pattern is:

`Independent Candidate(s) -> Sealed Independent Audits -> Comparative Audit -> Reciprocal Cross-Audit -> Evidence-Based Reconciliation -> Runtime Validation -> Bounded Repair -> Integration Decision`

This pattern is retained as an experiment-derived orchestration candidate for later Gates or subsystems; adoption elsewhere requires separate authorization.