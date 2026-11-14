# SigLIP2 Base Single-Video Alpha — Narrow Product Design

**Date:** 2026-11-14  
**Authority:** Owner-approved alpha scope and planning alternatives, `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` and `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` on canonical `main@7d906c92993a51592d60467db7bfd3d215d1b3d9`.  
**Status:** `OWNER_ALPHA_SCOPE_ADOPTED / TEAMWORK_PREFLIGHT_REQUIRED / NO_IMPLEMENTATION_AUTHORITY`  
**Not a claim of:** Gate-B readiness, authentic SigLIP2 acceptance, model/media authorization, Gate promotion, or release acceptance.

## 1. User outcome and release shape

Deliver the first **Owner-operable offline/local technical alpha** on the existing VIP Python codebase. On one explicitly approved video: use authentic `google/siglip2-base-patch16-224` to generate image embeddings; persist an attributable local semantic index; end the process; reopen that exact generation in a **new process**; encode a natural-language query without decoding/re-embedding the video; return ranked `POINT` candidates with original source identity, source-native integer PTS/timebase and a readable result/report. The Owner must be able to reproduce this via a small documented CLI procedure.

The release is **not** a browser app, multi-video/archive rollout, benchmark, crash-resumable distributed pipeline, semantic event segmentation, frame-exact editor, edit-plan, renderer, QC suite, cloud service, or SO400M model integration. Such work remains deferred per the ledger. The historical SigLIP1 V1 is a preserved baseline; do **not** create V1/V2 embedding conversion or repeat the finished V1 campaign.

## 2. Adopted approach and rejected alternatives

**Chosen: minimal native SigLIP2 Base adapter within canonical VIP**, reuse existing checked model/profile, SQLite generation, index/search, CLI, source provenance and report boundaries. A single profile-specific image/text encoder is validated and delivered to the existing callable interfaces; no independent second video-indexing application.

- **Rejected for alpha:** replace VIP with a new SigLIP2 pipeline, wholesale import browser/ONNX/SO400M spike, build a new web/desktop UI, or complete all Gates before issuing an Owner-facing local alpha.
- **Deferred, not cancelled:** existing ADR-0002 SO400M and three-way benchmark commitments and all other D01–D09 work. Do not remove accepted ADRs; if necessary record a **scoped successor alpha sequencing decision** while keeping real Gate B's status honest.
- **Suggestions S01–S04:** Owner approved **recording and consideration**, not development before alpha. No feature work is authorized through this design.
- **Alternative if the main CLI cannot serve restart/requery without changing a frozen contract:** reuse the already present `persistent_local_index index/query` CLI as the thin alpha entrypoint, after independently validating native profile/authorization and report/PTS contracts. This is a conditional minimal implementation choice for Teamwork review, **not** a second product.

## 3. Stable interfaces and likely minimal deltas

| Component | Current evidenced code | Alpha design obligation |
|---|---|---|
| Profile and semantic-space identity | `experiments/persistent_local_index/model_profile.py`, `model_space.py` | Reuse V2 Base profile (`vip-v2-siglip2-base-224`); pin revision, digest, processor/preprocessing, float32/L2, expected 768-D **verify actual**; never alias V1 embeddings. |
| Real native session | `siglip2_native.py` (injected non-authentic only), `embedding.py`, `local_model.py` | Thin authentic Base-only loader and encoder, local model/processor/tokenizer verified; retain fake guards; no silent CPU or network fallback. Existing `open_siglip2_session(... loader=...)` intentionally refuses `authentic=True` doubles, so design a separately reviewed authenticated handoff rather than disabling its guard. |
| Existing index | `indexer.py`, `storage.py`, `semantic_index.py` | Reuse committed generation/SQLite and source snapshot logic; no new database technology; persist correct model-specific space, vector width, source digest and integer PTS/timebase. |
| Query and reporting | `search.py`, `src/vip_fvs/{cli.py,core_analysis.py,core_report.py}` | Query existing generation from new process without index_source or video decode; model/space mismatch refuses; ranks/PTS/report preserve evidence classes. Distinguish `analyze-local` (currently indexes then queries) from dedicated persisted `query-local` path. |
| Safety/provenance | `query_analysis_authorization.py`, `source_snapshot.py`, existing CLI refusal tests | Require exact current authorization before any applicable real-model/source operation; keep sources immutable, local-only execution and source-native timing; refuse invalid report outputs/index identities. |

**Implementation file selection is provisional.** Teamwork must inspect exact post-merge code and tests before assigning exclusive writers; never edit all listed paths merely because listed here.

## 4. Acceptance criteria (binding AC-01..07)

- `AC-01` Authentic pinned offline SigLIP2 Base model+processor+tokenizer, observed image and text inference, justified padding/mask/special tokens/pooling, finite nonzero normalized vectors, exact observed width/device/precision. Synthetic shape tests alone do not count.
- `AC-02` One explicitly authorized immutable source sampled and indexed; source snapshot/probe digest, stream selection, actual source PTS/timebase; no FPS-to-frame shortcut.
- `AC-03` Valid committed generation survives process exit and is re-opened from disk in a different process; no implicit reindex.
- `AC-04` Fresh-process natural-language search consumes only existing persisted vectors plus real query text encoding; deterministic attributable ranks/POINTs and readable report; mismatched model-space refuses.
- `AC-05` Small *predeclared* known-moment retrieval check on that same one video with real visual evidence or explicit unobserved limitations; no invented editorial grade or broad benchmark claim.
- `AC-06` Fail-closed negative tests: model asset substitution, source identity changed, authorization missing, corrupt/incompatible generation, invalid output, unauthorized network/provider/fallback. Existing meaningful security guards preserved.
- `AC-07` Owner receives exact-SHA offline Mac commands and prerequisites, cold index, terminate, reopen/requery, artifacts/limits, runtime receipts, independent review and honest alpha verdict. No product GUI/installer.

Only `ACCEPTED` after fresh exact candidate SHA evidence for all seven criteria and separate explicit Owner approval of the final release.

## 5. Execution authority and mandatory decision gate

**Existing `ADR-0002` sequencing is not secretly superseded.** Historical SigLIP1 V1 completion/preservation is recorded; the 56-condition full SigLIP2 Gate B currently remains `NO_GO_BLOCKED`. A bounded alpha must **not** smuggle real model/media operations through synthetic-only permissions. At `A00`, Teamwork must identify the exact governing clauses and prepare the smallest coherent Owner amendment/exception **if genuinely required**, preserving original intent and safety. Obtain explicit current grants for checkpoint acquisition/download if needed, native model load/inference, and specified local real-video/source access before performing them. An approval to draft/read this plan is NOT those grants.

One controller, isolated worktrees, exact frozen base SHA, exclusive writers, bounded rolling frontier, TDD, systematic debugging on actual failure, independent code review, and verification-before-completion. No force push, hard reset, git clean, branch deletion, destructive archive operation, provider/cloud egress, or Gate promotion. Do not change canonical `main` during task review.

## 6. Six-cycle iterative refinement — challenged assumptions

| Cycle | Challenge | Resolution |
|---|---|---|
| 1 — Outcome | Would a green test suite alone give Owner a working product? | No: actual cold index + fresh-process query + result evidence required. |
| 2 — Existing work | Are we recreating already completed V1/index? | No: verify/reuse profile geometry, SQLite, index/query and V1 receipts. |
| 3 — Critical dependencies | Does 'native loader works' prove text semantic retrieval works? | No: actual tokenizer/pad/mask/pooling pairing and known-moment checks. |
| 4 — Safety adversarial | Could injected fake, stale SHA or cross-space reuse appear real? | Require authentic vs synthetic distinction, exact asset/source/generation binding and refusal tests. |
| 5 — Scope discipline | Does failure to benchmark, build UI or crash-resume block AC-01..07? | No. Defer; only causally proven MUST joins alpha work. |
| 6 — Ship/stop | Can Owner run it, and can Teamwork stop afterward? | A06 needs reproducible command/receipt and explicit stop; beta never autostarts. |

## 7. Dynamic findings and Teamwork review-first stop

At each newly discovered requirement, before implementation record: observation, exact source SHA/paths, linked failed `AC-*` and causal proof, minimal corrective action, test, authority, exclusive path owner and disposition. Classify `MUST_FOR_ALPHA`, `OWNER_BLOCKED_MUST`, `DEFERRED_COMMITTED`, `SUGGESTED_NOT_APPROVED`, or `REJECTED_OUT_OF_SCOPE`. If alpha could pass without it, it is not MUST. The Owner approved the **suggestion registry**, not S01–S04 feature implementation.

**Current phase ends at the review-first proposal.** Antigravity must first sync local repo safely, inspect this design and implementation-plan draft, report code/contract deltas and Teamwork lane proposal, request truly missing Owner decisions, then STOP for Owner revision/authorization. No automatic BUILD, model load/download, real source read or alpha run before that review.
