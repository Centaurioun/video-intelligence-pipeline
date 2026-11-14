# VIP — Owner Alpha Feature Freeze and Release Boundary

**Decision date:** 2026-11-14  
**Decision authority:** Explicit Repository Owner instruction (2026-11-14)  
**Source-of-truth anchor at drafting:** `main@1ee07c65215aa94e1ca0e236597fc6aaa00b662b`  
**Status:** `OWNER_DIRECTION_RECORDED` — documentation decision; **NOT** alpha acceptance, an implementation grant, a Gate promotion, or authorization for protected operations  
**Companion:** [14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md](14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md)

## 1. Owner directive: STOP adding features

Effective immediately, **freeze all new product features** until the first usable alpha is finished and presented to the Owner. Pause other product work, old drafts and optional work; do not automatically merge, close, delete or rewrite historical branches/PRs. No new capabilities, broad architecture rewrites, infrastructure projects or Gate expansion may be launched merely because they would be beneficial.

**Single alpha finish line:** the existing local-first VIP codebase, using **authentic SigLIP2 Base** (`google/siglip2-base-patch16-224`), can index **one explicitly authorized real local video**, persist its index, reopen that index from a **fresh process without reprocessing the video**, accept a natural-language query, and return attributable relevant **POINT** candidates with source-native PTS/timebase evidence. The owner can run and understand this through a minimal supported command-line workflow and an honest acceptance receipt.

This is **an Owner-facing, local, single-video technical alpha**, **not** a public SaaS/web launch, production archive run, finished video editor, exact-cut system, full four-Gate outcome, or model benchmark. A CLI is sufficient; no new UI is required. Alpha completion must not be claimed until the actual exact-SHA runtime has demonstrated the full chain. Passing synthetic CI alone is insufficient.

The model sequence remains **preserved SigLIP1 V1 → SigLIP2 Base alpha → later SigLIP2 SO400M → later three-way benchmark**. The existing SigLIP1 V1 local-first engineering acceptance (PR #57, 2026-10-08; preservation ref `3586eeaa904fc5a2e6a2745078611886f482f3de`) is historical **completed-scope** evidence, not a mandate to re-build V1. PR #266/267 and M3 SigLIP1 single-video acceptance (`PASS_WITH_LIMITATIONS`, executed SHA `5e5006f628569a79bbef6a972f2e8ffe77e3a6c3`) are preserved evidence, **not** SigLIP2 real acceptance. Do not attempt to convert or re-use SigLIP1 vectors as SigLIP2 embeddings. No large SigLIP1 archive has been asserted by this decision; existing pilot indexes are disposable **only if** separately safe and explicitly approved—never delete automatically.

## 2. Strict acceptance contract: what MUST be true

| ID | Alpha acceptance criterion | What would fail it |
|---|---|---|
| `AC-01` | Authentic offline/local SigLIP2 Base model, processor and tokenizer open with exact pinned identity, independently justified text/image preprocessing and pooling; real finite embeddings with checked dimension/normalization, stable paired image-text alignment | Fake/double session, guessing token semantics or simply producing vectors |
| `AC-02` | The one authorized local source is sampled and indexed without mutating source; sample/source/model provenance and PTS/timebase are attributable | Source alteration, unverifiable sample/source identity or nominal-FPS fabrication |
| `AC-03` | Persisted SigLIP2 generation is valid and can be reopened after terminating the initial process | Index exists only in memory or is silently rebuilt for every query |
| `AC-04` | A fresh process searches that generation using natural-language text without decoding/re-embedding source video; returns deterministic, attributable ranked matches and a readable report | Query must re-index source, wrong-model cross-space contamination or lost ranks |
| `AC-05` | Minimal **single-video** meaningfulness test: a few predeclared, visually verifiable positive moments are retrieved; false/empty/uncertain results are reported without invented relevance judgments | Numerical sanity mistaken for semantic relevance, or fabricated human review |
| `AC-06` | Fail-closed on absent/incorrect model assets, authorization, corrupted/incompatible generation, changed source identity, and invalid output paths; no protected media, provider/cloud or egress fallback | Silent substitution, false success, unsafe source/index mutation |
| `AC-07` | Owner receives reproducible Mac/offline CLI invocation, inputs/outputs, limitations, exact accepted Git SHA, test and real-run receipts, and clear restart/requery instructions | Agent-only demo with no Owner-operable handoff or unbound acceptance claim |

**Clarifications:** semantic matches are **POINT candidates**, **not** exact edit start/end boundaries. Respect VFR source PTS/timebase and the five canonical evidence classes: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`; `NOT_OBSERVED` remains a state marker. A human/editorial assessment beyond bounded known-moment alpha smoke, exact cut decisions, rendering and QC are **out of alpha scope**. Repeated application launch and index reuse are mandatory; crash-resume at sub-video checkpoint granularity is **not**.

## 3. Non-negotiable work classification

For every newly discovered action, apply this **in order** before dispatch:

1. **`MUST_FOR_ALPHA`** — prove which exact `AC-01…AC-07` is impossible without it; identify minimum repair, explicit existing dependency, owner, acceptance test and source evidence. Then add to the rolling critical path and implement **only under applicable current code/operation authority**. An agent cannot self-authorize restricted work.
2. **`OWNER_BLOCKED_MUST`** — same genuinely necessary condition, but requires previously absent owner decision, changed frozen contract, authentic model assets/download/load, real/protected source, privileged operation, or other restricted scope. Create a bounded decision packet and STOP that branch; do not turn missing permission into a test PASS or silently bypass a Gate.
3. **`DEFERRED_COMMITTED`** — work already approved/committed in an existing ADR/spec/Owner decision, but not essential for the defined alpha. Keep its original authority/evidence and scheduling trigger; do **not** implement it now. Defer its *execution*, not erase the commitment.
4. **`SUGGESTED_NOT_APPROVED`** — newly noticed possible improvements or features with **no** current Owner commitment. Record as suggestion with benefit/risk; no task launch, deadline, promotion to DEFERRED, or source changes.
5. **`REJECTED_OUT_OF_SCOPE`** — duplicates, optional rewrites or ideas contradicted by this freeze. Document briefly if the rejection prevents recurrence.

Decision test: **If omitted, can AC-01…07 still pass honestly on the one video?** If yes, not MUST. A task is not MUST merely because a Gate document mentions it, a reviewer proposes it, a quality tool fails, or a possible future archive workload needs it. Genuine safety/integrity guards required by the selected path remain MUST; historical security protections must not be removed.

A MUST discovered while implementing another MUST **may be incorporated dynamically within the alpha task packet**, with its evidence, scope and acceptance test logged *before coding*. A deferred or suggested item may **never** be smuggled into that dependency. If the minimum necessary repair materially changes architecture, authority, or frozen contracts, mark `OWNER_BLOCKED_MUST` and request a scoped ruling.

## 4. Authorization and canonical Git boundaries

- This instruction **authorizes the documentation/scope-freeze classification and planning**. It does **not** authorize installing/downloading SigLIP2 model weights, opening protected/real media, running MPS inference, provider/cloud requests, production render/export, Gate promotions, destructive cleanup, or changing repo policy. Each such operation still requires precise current authorization and legitimate governing Gate disposition.
- Current ADR-0002, its staged post-V1 migration, the existing Task-0/Gate-B `NO_GO_BLOCKED` disposition, preserved model identities and 56-predicate evidence **remain factual and unaltered**. The Owner now prioritizes a bounded SigLIP2 Base alpha ahead of SO400M/benchmark. If a governing clause prevents execution, surface the exact clause and request the *minimal explicit successor ruling*; never silently waive, reinterpret or falsely satisfy it.
- A successful SigLIP1 or synthetic SigLIP2 test is not authentic SigLIP2 alpha acceptance. Historical acceptance and `NOT_OBSERVED` remain distinct.
- Repo ruleset `protect-main-canonical` currently requires pull-request integration with **standard merge commit only**, 0 formal approvals, and resolved review threads. Owner preference for direct `main` documentation commits does **not** itself disable GitHub enforcement. Never use admin bypass/force to make documentation appear on `main`. The compliant fallback is **one minimal documentation PR only with Owner authorization**, or a staged branch pending Owner decision.
- Keep `main` and preserved V1 history safe. Read-only or isolated feature worktrees, exclusive writers and current-base SHA checks are required. Agent/subagent count serves real dependencies; do not manufacture tasks to keep workers busy.
- Existing GitGuardian `ADVISORY_NON_BLOCKING` Owner decision and PR #266 one-time CodeScene exception are historical. They do not waive actual vulnerability investigation or grant future PR-wide exemptions. Do not start a new GitGuardian investigation solely for its old false positive.

## 5. Six-cycle scope refinement (2026-11-14 design exercise)

| Cycle | Stress test | Decision / surviving requirement |
|---|---|---|
| 1 — Goal | Can a user finish one useful end-to-end job? | One offline real video → persistent SigLIP2 Base index → fresh-process query → attributable output; no beta ambitions |
| 2 — Existing work | Is it already built? | Reuse V1 indexing, SQLite/query/provenance and SigLIP2 synthetic profile; do not rebuild proven foundations |
| 3 — Dependency | Does one capability truly block another? | Native Base model + semantic validity → product binding → persistence/requery → alpha evidence; add ONLY demonstrated missing dependencies |
| 4 — Adversarial | Can a fake PASS, invalid time or unauthorized work masquerade as completion? | Require exact SHA, real native receipt, offline and integrity checks, clear refusal semantics; guarded Owner stop points |
| 5 — Counterfactual | If optional Gate/scale/quality work were omitted, could alpha still work? | Yes: defer all broad benchmarks, many-video, queue, crash-resume optimization, SO400M, cut/edit/render/QC, unrelated refactors |
| 6 — Release audit | Could the Owner personally reproduce the flow and identify known limitations? | Minimal CLI/runbook + cold index/restart/requery acceptance + traceable artifacts; hard STOP after alpha scope |

**Options considered:** (A) all four Gates/full archive as alpha — rejected (unbounded scope); (B) SigLIP1-only alpha — rejected for present objective (already historical V1; Owner wants SigLIP2); **(C) one-video SigLIP2 Base alpha — selected Owner direction**. An independent artifact review may identify a demonstrably missing MUST; it must not broaden the deliverable.

## 6. Stop line / alpha handoff

`ALPHA_READY` only if **all AC-01…AC-07 have fresh exact-SHA evidence** and no `OWNER_BLOCKED_MUST` remains. An alpha may carry documented `DEFERRED_COMMITTED` and `SUGGESTED_NOT_APPROVED` items; those are **not** alpha failures. Freeze the accepted implementation SHA and preserve the tested model/source/release identities without uploading weights or media to Git.

**Stop after Owner-facing alpha handoff.** Do not automatically start SO400M, three-arm benchmark, Gate promotion, multi-video indexing, editor UI, render, cloud, large refactor or another product milestone. A fresh Owner decision is required to move to beta or change this scope.

## 7. Authority and provenance references

- `AGENTS.md`; `docs/INDEX.md`; `docs/project/STATE_MAINTENANCE_PROTOCOL.md`.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (dated overlays are historical; live GitHub SHA wins).
- `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md` (accepted migration + later three-way benchmark; no implicit runtime grant).
- `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md` and `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md` (existing approved-for-planning path; not automatically authorized source execution).
- `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` (four-Gate product truth, separate from single-video alpha milestone).
- `src/vip_fvs/{cli.py,core_analysis.py,core_report.py,semantic_index.py}`; `experiments/persistent_local_index/{indexer.py,search.py,storage.py,siglip2_native.py}`.
- `docs/audits/2026-11-13-m3-analyze-local-real-acceptance-reconciliation.md` and PRs #57, #266, #267.

**Scope ownership:** Owner-approved priorities described here supersede older *scheduling preferences*, but historical records, actual Gate authority, evidence claims and safety invariants are not silently rewritten.
## 8. Owner ratification and next-phase authorization (2026-11-14)

The Owner explicitly **approves the scope/refinement recommendations and considered alternatives as written guidance**, including the choice of the narrow single-video SigLIP2 Base alpha, the strict MUST/deferred/suggestion classifications, and the feature freeze. Alternative approaches are retained as historical analysis, **not** as competing deliverables. This adoption does **not** approve implementation of a suggested feature or upgrade a `SUGGESTED_NOT_APPROVED` idea into a committed beta task. The explicit prior Owner instruction forbids any feature expansion before alpha acceptance.

The Owner explicitly authorizes integrating **these documentation-only scope/ledger/index/handoff changes** to canonical `main` and then opening a **separate timestamped implementation-task design branch** to describe `A00`–`A06` in detail. Respect enforced GitHub PR/standard-merge rules; authorization does not waive repository protections. The task-design branch is a **review-first handoff**, not authority for Antigravity to begin coding, model/download access, real media reads, provider/cloud operations, Gate promotion or alpha certification. Antigravity must first synchronize its local workspace safely to the verified remote SHA, review the written task packet, and return proposed agent allocation, blockers and focused questions for Owner review before executing.
