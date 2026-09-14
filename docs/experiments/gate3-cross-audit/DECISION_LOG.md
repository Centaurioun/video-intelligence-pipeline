# Gate 3 Sandbox Cross-Audit — Decision Log

**Date:** 2026-09-14  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`

## D-01 — Preserve prior Gate-3 R&D

**Decision:** Do not restart Gate 3 or perform a second full independent implementation by default.

**Reason:** Prior work already includes a full disposable materialization, green rehearsal at one generation, later adversarial findings, and proven repairs. The experiment exists to convert that work into durable code and reduce repeated DeepSeek reasoning cost.

## D-02 — Separate planning from execution branches

**Decision:** Use a dedicated planning branch as the owner-facing control plane. Candidate/auditor branches hold only role-specific work.

**Reason:** Keeps status, decisions, and orchestration durable without contaminating implementation/audit surfaces.

## D-03 — Builder A is reuse-first

**Decision:** Builder A is the primary full candidate writer and receives rich prior context.

**Reason:** Maximizes reuse of already-paid R&D and avoids redundant redesign.

## D-04 — Challenger B is targeted, not a second full Gate-3 rewrite

**Decision:** Challenger B independently attacks load-bearing residuals and high-risk surfaces only.

**Reason:** Independence has highest value where uncertainty remains. Duplicating all solved work would increase integration cost without proportional information gain.

## D-05 — Auditors write reports to their own branches

**Decision:** Master Auditor and Cold Code Auditor are read-only toward candidate branches but write durable reports to dedicated audit branches.

**Reason:** Chat-only findings are fragile and hard to compare. Git-backed audit artifacts are attributable, reviewable, and reusable later.

## D-06 — Use sealed baseline audits

**Decision:** Each auditor completes A-only, B-only, and A-vs-B reports before reading the other auditor's reports.

**Reason:** Preserves meaningful perspective diversity and prevents early convergence/copying.

## D-07 — Single-candidate reports use separate prompts

**Decision:** A-only and B-only audits are requested separately and committed separately.

**Caveat:** A same-session auditor cannot literally forget Candidate A before reviewing B. Therefore these reports are structured separation, not statistical blindness. True perspective diversity comes from the fresh Cold Auditor and fresh Challenger.

## D-08 — One bounded reciprocal cross-audit round

**Decision:** Master reviews Cold's baseline triple once; Cold reviews Master's baseline triple once; no default reply-to-reply recursion.

**Reason:** Captures missed findings and exposed assumptions while preventing an endless auditor-audits-auditor loop.

## D-09 — Evidence-weighted reconciliation, not voting

**Decision:** Final reconciliation uses governing authority, executable tests, provenance, and measured evidence. A 2–1 or 3–1 model majority is not dispositive.

**Reason:** Multiple models can share the same systematic error.

## D-10 — DeepSeek is runtime validator after reconciliation

**Decision:** Reserve DeepSeek primarily for local Python/filesystem/FFmpeg/ffprobe/full-suite/adversarial execution after a selected candidate is identified.

**Reason:** This targets API expenditure at capabilities ChatGPT cannot independently prove in this environment.

## D-11 — Defer selected-candidate and DeepSeek branches

**Decision:** Do not create those branches during setup.

**Reason:** Their correct base SHA depends on future reconciliation. Early creation would create provenance ambiguity and tempt work against the wrong base.

## D-12 — Preserve immutable audit references

**Decision:** Candidate/audit freezes are never rewritten. Later fixes produce new SHAs and, when material, new scoped audit evidence.

**Reason:** Historical comparability and evidence integrity.

## D-13 — Separate engineering progress from Gate maturity

**Decision:** Candidate progress can advance substantially while authoritative Gate-3 maturity remains `M1_CONTRACTED`.

**Reason:** Prevents the prior all-or-nothing process from hiding real engineering progress while preserving hard maturity gates.

## D-14 — Bounded repair budget

**Decision:** After first full DeepSeek validation, default maximum is two targeted repair/validation generations.

**Reason:** Prevents the sandbox itself from becoming another unbounded certification/research loop.

## D-15 — Potential reusable project pattern

**Candidate pattern:**

`Independent Candidate(s) -> Sealed Independent Audits -> Comparative Audit -> Reciprocal Cross-Audit -> Evidence-Based Reconciliation -> Runtime Validation -> Bounded Repair -> Integration Decision`

**Status:** Experimental. Success in Gate 3 may justify proposing this pattern elsewhere, but does not automatically make it project-wide policy.

## D-16 — Split Builder A publication from freeze

**Decision:** After two Builder A turns produced a tested disposable full candidate but failed to attach the complete candidate tree to the owned Git branch before turn completion, split the remaining handoff into two atomic phases: (1) durable publication of the implementation commit only; (2) independent coordinator verification followed by a separate documentation-only freeze turn.

**Reason:** The repeated failure is orchestration/tool-call overhead, not an unresolved Gate-3 design or implementation problem. Re-running research, tests, Six-Cycle analysis, and freeze creation in the same publication turn wastes context and increases the chance that already-created Git blobs/trees remain unreachable. Atomic publication preserves the tested bytes and makes each evidence boundary independently verifiable.

**Constraint:** Builder A remains sealed from Challenger B until the documentation-only freeze is complete. Cold Auditor remains waiting; its existing fresh instance is still valid because it has not inspected either candidate or Master Auditor reports.
