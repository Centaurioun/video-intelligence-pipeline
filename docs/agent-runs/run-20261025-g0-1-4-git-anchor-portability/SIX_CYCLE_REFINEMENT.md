# G0.1.4 Git Anchor Identity — Six-Cycle Iterative Refinement Record

- **Run ID:** `2026-10-25-g0-1-4-git-anchor-portability`
- **Goal:** `VIP-WBS-G0-1-4-GIT-ANCHOR-PORTABILITY-DESIGN-20261025`
- **Baseline:** `078fd6f4b25cc1f684b16e249700e241b79cbe1c`
- **Status:** `REFINEMENT_RECORDED` — each cycle records what the previous draft got wrong and what replaced it.
- **Not a promotion:** this is a design/authority record only. No cycle implemented product code, changed a contract, or created evidence.

Six axes per `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` §2; ledger lineage `docs/audits/ASTRA_SIX_CYCLE_LEDGER.md`. Deliverable: `docs/superpowers/specs/2026-10-25-g0-stageb-git-anchor-identity-portability-design.md`.

---

## Cycle 1 — Product scope

**Draft:** "Fix the scrubbed-environment Git identity so Linux CI stops failing" — a test-infrastructure repair framing inherited from PR #194 R3.

**Refinement:** R3's fixture repair already exists; the remaining item is a **product** portability question with evidence-authority consequences, not a CI cleanup. Splitting it exposed three separable decisions: (P1a) deterministic identity/encoding in the private Git leaf; (P1b) failure-class conformance (N3 code); and timestamp determinism, which the contract never required and which would be a semantic change rather than a repair.

**Result:** scope fixed as *smallest safe, contract-compatible design for deterministic anchor identity and failure reporting*, with P1a/P1b explicitly separable and timestamp pinning moved to a recorded rejected alternative (E) with trigger T2.

## Cycle 2 — Repository evidence

**Draft:** assumed (a) the V7 Task-7 test file exists somewhere on main and simply does not cover identity; (b) the V7 FV5 changed-path equality rule is a standing lock that would forbid touching `anchor.py`; (c) some committed artifact or test records a real S7 anchor SHA.

**Refinement:** measurement reversed all three. (a) `tests/gate0/unit/test_evidence_anchor.py` was **never committed to the canonical lineage** (absent at `078fd6f4b`, `3598c8e4f`, `1bdf57b42`; no deletion commit in `--all` history; present only on `agent/*` branches). (b) `PRE_RECEIPT_REQUIRED_CHANGED_PATHS` is plan text plus an unrelated receipt-authorization parser — no live script or test enforces FV5 against the tree; FV5 is epoch-scoped receipt validity. (c) 0 anchor-message commits among 9,473 commits (80,826-object DB) and 0 anchor SHAs among 3,270 unique 40-hex tokens in `docs/` and 95 in `tests/` (probe scenario h).

**Result:** the design doc cites measured absence instead of assuming presence, the authority assessment distinguishes historical FV5 validity from a live lock, and the "no historical artifact can change" claim is measured rather than argued.

**Additional refinement:** the locally observed `.git/config` `user.name = "Disposable Test"` was caught as an *untracked local mutation*, not base state; all reproductions therefore moved to fresh temporary repositories with explicit config.

## Cycle 3 — Dependencies and authorization

**Draft:** "This is a small behavior repair inside G0.1.4; the V7 Task-7 ownership row covers the file, so it can proceed."

**Refinement:** ownership by a closed phase-exact task is not live authorization. The current successor authorization (`OWNER-AUTHORIZATION-G0-SUCCESSOR-2026-10-03`, H3-A02…A07) enumerates write paths that **exclude** `macos_stage_b_evidence_anchor.py` ("No additional product or test paths are proposed", successor spec §11, blob `d3d7a46…`); the 2026-09-23 V7 authorization was consumed by the implementation chain that landed as `3598c8e4f`; `AGENTS.md` line 14 requires separate explicit approval for unrelated changes. Two additional dependencies emerged: the missing Task-7 test file sits inside the open `H3-G02-A07-BASE-003` closure-Problem family, and the N3/N7 failure-code collapse is an independent unasserted deviation.

**Result:** authority assessment now states `REQUIRES_BOUNDED_OWNER_AUTHORIZATION=YES`, `ARCHITECTURE_DECISION_REQUIRED=NO`, with blockers B1–B5, and the packet in §10.4 is written as a dispatchable authorization instrument rather than an assumed work item.

## Cycle 4 — Parallelism and ownership

**Draft:** one author reading contracts, running probes, designing tests, and writing the assessment sequentially.

**Refinement:** the work splits cleanly into read-only lanes with disjoint writes: empirical probe (temp repos only), independent authority/frozen-contract audit, RED/GREEN test-matrix design, and adversarial review of the finished draft. The Lead is sole integrator and the only writer of the design doc and run record; no lane may edit product, tests, fixtures, or contracts.

**Result:** four shared tasks with explicit write scopes and a dependency edge (review blocked on probe + audit + matrix); docs-only branch; integration performed by the Lead; `task-1` completed and verified before the draft was finalized.

## Cycle 5 — Failure/safety

**Drafts removed:**
1. *Write repo-local `user.name`/`user.email` from the product* — mutates host repository state, races, and changes the authorship of later unrelated commits.
2. *Add a caller-supplied sealed identity parameter* — breaks the frozen public signature and creates an authority-bypass input.
3. *Pin author/committer timestamps to make S7 SHAs reproducible* — silently promises a reproducibility contract the spec never made and interacts with uniqueness/collision assumptions.
4. *Fail-closed preflight only* — detects the dependency without removing it.
5. *Use ambient identity when present* — host-dependent by construction.

**Refinements retained:** fixed synthetic non-personal identity in the **private replacement env** (no host/user state read or written), explicit `i18n.commitEncoding=UTF-8` so repo-local config cannot alter commit bytes, real timestamps kept (unprotected metadata), and a separate failure-classification commit so a reviewer can reject P1b without rejecting P1a.

**Result:** no repo mutation, no interface change, no evidence-seal weakening, no timestamp semantics invented; the only write path proposed is one private module plus one new test file.

## Cycle 6 — Execution simulation

**Simulated sequence (if and only if the Owner issues the bounded packet):** synchronize base → dispatch with the exact two-path write set → write RED tests first and capture them failing on the current code (`user.useConfigOnly` identity-absence proxy, divergent repo identity, encoding leak, failure-code assertion) → apply P1a → focused test file green → broad `tests/gate0/unit` no regression versus the recorded 814-passed base → P1b + P1c → Linux broad CI green with the #194 fixture identity left in place → verify changed-path set is exactly two paths, `.git/config` unchanged, anchored bytes unchanged → merge under controller rules → docs-only WBS reconciliation afterwards.

**Findings from the simulation:**
1. P1a removes the product's latent identity dependence — it does not repair a currently failing test, because #194 already repaired the fixtures and base-main CI is green; P1b is independently rejectable and currently invisible to CI, so it must be called out in the packet acceptance rather than assumed.
2. The missing Task-7 test file must be created by this packet **or** materialized first by the A07 closure reconciliation; the packet must not claim to close the A07 problem it does not address.
3. The exact observer that failed in #194 is the Linux broad workflow — the packet's acceptance must include that run, not only local macOS green.
4. Rollback is safe at any point: no existing evidence depends on the new identity, and verification is byte-based, so reverting cannot invalidate a forward-recorded anchor.
5. Failure mode to watch: a reviewer or editor treating this design PR as authorization, or marking WBS G0.1.4 `[x]` because the design exists. Both are explicitly not permitted by the design doc (§0, §10.5).

**Net effect of six cycles:** the deliverable moved from "make CI green" to a bounded, contract-compatible, evidence-preserving packet with explicit authority blockers, measured historical-safety evidence, and a rejection rationale for five larger alternatives.

6. Independent-review correction (PARTIALLY_VERIFIED): the claim that P1a alone removes an *observed* CI failure was over-attributed and is restated as latent-dependence removal; the identity-grep citation was made exact (two patterns, both return codes); the P1b route was narrowed to an S7-only wrap so the shared N4B leaf keeps its frozen `EVIDENCE_REFERENCE_UNRESOLVED` behaviour.
