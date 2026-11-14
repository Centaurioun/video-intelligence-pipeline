# SigLIP2 Base Single-Video Alpha — A00–A06 Implementation Plan (Review Draft)

> **For agentic workers:** REQUIRED SUB-SKILL: Use Superpowers test-driven-development, systematic-debugging on failures, verification-before-completion and requesting-code-review. Use the project's rolling-frontier/isolated-worktree orchestration rather than mechanically deploying agents per checklist item. Every step uses a checkable result; **this document is not an implementation grant**.

**Goal:** Deliver a reproducible offline SigLIP2 Base local index of one authorized video that persists on disk and supports independent fresh-process natural-language search with attributable POINT/PTS evidence and an Owner-operable CLI handoff.  
**Architecture:** Extend current VIP native callable model seam, never fork or replace its index/query engine. One native Base session with verified model/text/image semantics binds to existing SemanticSpace, SQLite generation, CLI and report; preserve V1 and Gate contracts.  
**Tech stack:** Python, NumPy, PyTorch/Transformers only when exact approved versions/host/weights are verified, SQLite, FFmpeg/ffprobe, pytest, Mac local CPU/MPS. No automatic downloads/network.  
**Spec:** `docs/superpowers/specs/2026-11-14-siglip2-base-single-video-alpha-design.md`.  
**Owner contract:** `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` + `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`.  
**Plan state:** `DRAFT_TEAMWORK_REVIEW_FIRST`; **no code execution, model load/download, media access, or merge authorized by this file**. Source base at authoring: `main@7d906c92993a51592d60467db7bfd3d215d1b3d9`.

## Global constraints and stop conditions

1. **Phase 0 review before BUILD:** Antigravity safely syncs the local repository to the exact remote main, adopts/inspects the dated alpha task branch in a verified clean isolated worktree, audits A00–A06 and returns a Teamwork proposal with gaps, scope and focused Owner decisions. **STOP and await approval before implementing.**
2. No new product features. Every newly discovered MUST has explicit causal link to `AC-01..AC-07`; otherwise enter deferred/suggestion ledger. Never add SO400M, new UI, benchmark, cloud, archive, editing or render.
3. Preserve `ADR-0002` and historical evidence; `Gate B=NO_GO_BLOCKED` is not a model-load permission. For genuinely blocked authentic work produce a narrowly scoped Owner ruling request. Model download/acquisition, genuine model loading/inference, real/protected video and Gate promotion each require their actual applicable current authorization.
4. Never use fake/double semantics to claim native acceptance, invent tokenizer/special-token/pooling facts, or silently fall back CPU/cloud. Require offline loading flags `local_files_only=True`, `trust_remote_code=False`, appropriate safe tensor policy and verified digests.
5. Immutable source, exact source SHA, stream and native integer PTS/timebase. Semantic hits are `POINT` candidates, not video cut ranges. Five evidence classes remain separate; `NOT_OBSERVED` is not a class.
6. Independent Git-backed worktree writers, bounded concurrency, no duplicate tasks, no force/reset/clean/prune/delete; one controlled portfolio integration path, tests and independent review on exact immutable candidates. Do not write to protected main directly.
7. Every module and test path below is a **current evidence-based candidate**, not a preapproved edit list. Read and verify exact current source/test API before editing; avoid unnecessary modifications.

## File ownership map (provisional; Teamwork must confirm)

| Write lane | Primary source candidates | Existing tests to extend | Contract conflict rule |
|---|---|---|---|
| `L0 AUTHORITY` | `docs/decisions/`, `docs/migrations/siglip2-post-completion/` (scoped decision/receipt only) | Validator/docs checks if applicable | No automatic ADR rewrite, no silent Gate B change |
| `L1 NATIVE-BASE` | `experiments/persistent_local_index/siglip2_native.py`; minimal new module **only if needed**; `embedding.py`, `model_profile.py` only for demonstrated contract delta | `test_siglip2_native.py`, `test_siglip2_session.py`, `test_model_profile.py`, `test_embedding.py` | Own only authentic Base runtime; preserve injected fake refusal |
| `L2 PRODUCT-BOUNDARY` | `src/vip_fvs/cli.py`, `local_semantic.py`, `semantic_index.py`; `core_analysis.py` only when absolutely necessary | `test_product_index_query.py`, `test_cli_acceptance.py`, `test_core_analyze_local_cli.py` | Consumes accepted frozen L1 interface; CLI and shared contract have one writer |
| `L3 INDEX-VERIFY` | No production edit unless test-proven; `indexer.py`, `storage.py`, `search.py` read-only first | `test_indexer.py`, `test_cli_e2e.py`, relevant query/storage tests | Only independent tests while L1/L2 owners edit shared contracts |
| `L4 ACCEPTANCE` | Sanitary receipts and Owner CLI runbook on same isolated campaign branch | Fresh-process integration acceptance, refusal tests | Real operations require exact separately approved grant |

Do not run L1 and L2 on mutable shared interface assumptions simultaneously. Parallelize read-only review or disjoint tests only. Keep heavy model/MPS execution serial and separately authorized.

## A00 — Baseline, gap mapping, decision/authority reconciliation

**Inputs:** current GitHub SHA; previous alpha decision/ledger; ADR-0002; SigLIP2 56-condition Task-0 matrix / `Gate B` record; preserved V1 `3586eeaa904fc5a2e6a2745078611886f482f3de`; PR #266/#267 M3 evidence.  
**Output:** exact-base `A00_CURRENT_CODE_AND_AUTHORITY_MATRIX.md` in task branch, mapping each AC to existing code/test, `ALREADY_COMPLETE / PARTIAL / MISSING / OWNER_BLOCKED_MUST`, required permissions and minimal contract successor decision; no false Gate promotion.

- [ ] A00.1 Read current `AGENTS.md`, `docs/INDEX.md`, four canonical `docs/project` handoff/protocol files, latest main, all alpha scope docs, ADR, WBS and migration plan; record current SHAs and stale passages.
- [ ] A00.2 Inspect source/test entrypoints `siglip2_native.py`, `model_profile.py`, `embedding.py`, `local_model.py`, `model_space.py`, `indexer.py`, `search.py`, `vip_fvs/cli.py`, `local_semantic.py`; identify **already implemented** safe functions. No reimplementation of correct model-free index/query geometry.
- [ ] A00.3 Resolve sequencing tension: historical completed V1 scope vs unfulfilled full Gate B; prepare *minimal explicit Owner amendment/decision* if authentic Base alpha cannot legally proceed on current contract. Do not unilaterally set 56 predicates PASS or redefine the full migration program.
- [ ] A00.4 Preflight ownership: inspect existing worktrees/branches/PRs read-only, shared paths, dependency interfaces, actual eligible independent tasks/resource leases.
- [ ] A00.5 Provide Teamwork review packet with exact delta, candidate frozen interfaces, minimal permissions (model assets/download/load, source path, output roots, time window), and stop. **This is the only authorized next Antigravity action absent later Owner GO.**

**Acceptance:** no hidden Owner-blocked work and no fabricated current-runtime facts. No code change required for A00.

## A01 — SigLIP2 Base model/processor and host identity

**Consumes:** Owner-approved A00 authority decision **before any restricted asset operations**.  
**Files:** current `model_profile.py`, `local_model.py`, `model_space.py`; future sanitized asset manifest/receipt, exact runtime lock if required.  
**Test:** `experiments/persistent_local_index/tests/test_model_profile.py` plus an explicit asset/host preflight test where granted.

- [ ] A01.1 Determine, without guessing, whether the exact native checkpoint `google/siglip2-base-patch16-224` and processor/tokenizer files are **already installed locally**; missing assets become an explicit authorization request, not a download.
- [ ] A01.2 Bind pinned model revision (40 hex where contract requires), SHA-256 weights digest, processor/tokenizer asset inventory and processor/image preprocessing hashes to one `ModelProfile`. Reconcile synthetic label-only text contract with authentic observed runtime semantics; do not treat it as a verified tokenizer configuration.
- [ ] A01.3 Verify host OS/CPU/MPS/precision/dependency compatibility at approved scope; policy explicitly selects `cpu` or `mps` with refusal rather than implicit fallback.
- [ ] A01.4 Define reproducible offline invocation and preflight negative cases: nonexistent/mismatched asset, wrong revision, missing processor, disallowed remote loading, wrong device.
- [ ] A01.5 Capture observed-versus-unobserved in sanitized receipt with no model weights or local secrets committed.

**Acceptance:** exact authentic checkpoint/processor/host identity is observed and independently verified under applicable authorization; otherwise `OWNER_BLOCKED_MUST` and STOP that path.

## A02 — Native authentic Base image/text encoder (minimal TDD)

**Consumes:** A01 accepted profile/interface and separately approved native model execution scope.  
**Proposed interface:** `encode_image_paths(paths: Sequence[Path]) -> np.ndarray`, `encode_texts(texts: Sequence[str]) -> np.ndarray`; use `CheckedLocalSemanticRuntime` with `runtime_identity`, `fake=False` and profile-derived `SemanticSpace`. **A reviewed source contract must determine whether to add a separate authentic factory**; do not change `open_siglip2_session` fake-injected refusal by simply permitting doubles to claim `authentic=True`.

- [ ] A02.1 RED: write tests for verified-only loader construction, `local_files_only`, `trust_remote_code=False`, wrong profile/asset, inappropriate CPU fallback, incomplete tokenizer special-token/pad/mask/truncation/pooling, incorrect observed width, nonfinite/zero vectors.
- [ ] A02.2 Run `PYTHONPATH=src:experiments python -m pytest -q experiments/persistent_local_index/tests/test_siglip2_native.py experiments/persistent_local_index/tests/test_siglip2_session.py experiments/persistent_local_index/tests/test_embedding.py`; capture authentic new-test RED (not an environment/import failure).
- [ ] A02.3 GREEN: implement only the minimum native Base model/processor load and image/text feature path, preserve existing V1 loader; explicitly justify tokenization, mask, pooling from actual exact model contract/reference. Do not hard-code unverified BOS/EOS IDs or adopt SO400M.
- [ ] A02.4 Re-run focused tests, existing V1/three-profile synthetic tests, and independently review both row semantics and fake/authentic evidence separation.
- [ ] A02.5 **After separately authorized real model call**, observe finite float32/L2-normalized image/text vectors with actual Base width (expected 768), identity/device/precision and positive paired alignment. Log exact executed code SHA and assets. Numerical outputs without paired relevance evidence do not pass AC-01.

**Acceptance:** `AC-01` actual model/tokenizer/processor/pooling correctness; otherwise preserve `NOT_OBSERVED`.

## A03 — Connect authentic Base to current VIP product CLI and index/query APIs

**Consumes:** accepted immutable A02 interface; A00 authority/ordering policy.  
**Proposed minimal factory:** `build_checked_siglip2_base_runtime(profile: ModelProfile, model_root: Path, *, device: str) -> CheckedLocalSemanticRuntime` **or verified existing equivalent**; add only one explicit selected-profile option. Do not create a generic provider/plugin framework.

- [ ] A03.1 RED: add `test_v2_base_cli_selects_distinct_generation`, `test_real_v2_rejected_source_never_opens_model`, `test_query_reopens_existing_generation_without_index_source`, `test_cross_space_query_refused`, `test_v1_default_unchanged`, and `test_report_ptstimebase_from_source_rows`.
- [ ] A03.2 Run `PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_cli_acceptance.py tests/vip_fvs/integration/test_core_analyze_local_cli.py`; record actual RED before implementation.
- [ ] A03.3 GREEN: wire validated native Base callables to existing `vip_fvs/cli.py` / `semantic_index.py` and persisted `index-local`/ `query-local` (or the already-existing persistent-index CLI if smaller and formally accepted). Choose one clear Owner-facing flow. **Do not misuse `analyze-local`'s re-index-and-query path as a fresh-process no-reindex proof.**
- [ ] A03.4 Preserve provenance before model/source open, snapshot/immutable source rules, model-space identity, deterministic ranking and source-native PTS; no cross-model conversion.
- [ ] A03.5 Verify unchanged SigLIP1 and synthetic behavior, CLI errors/refusals, and run focused regression with independent review of shared `cli.py` ownership.

**Acceptance:** `AC-02` structural path and `AC-04/AC-06` negative paths supported by tests; actual real evidence waits for A04/A05.

## A04 — One authorized video: cold persist and fresh-process requery

**Consumes:** accepted A02/A03 and separate exact authorization for one real source + inference.  
**Files:** target receipt/runbook and minimal integration tests; production indexer/storage/search changes **only if tests demonstrate a failed AC**.

- [ ] A04.1 Freeze exact source path/revision/SHA/selected stream and permission scope, model/assets, output/index/snapshot locations, offline flags, ffprobe binary, resource/timeout envelope. No source files copied into Git.
- [ ] A04.2 Start clean index generation for the **one** approved video using actual Base encoder; record cold index/generation identity, source bytes, committed SQLite/vector manifest, sampling policy and measured integer PTS/timebase. Check the original source SHA unchanged.
- [ ] A04.3 Terminate indexing process completely. From a **separate Python process**, open the existing generation and issue text query. Prove no invocation of `index_source`, video decoder or image embedder during this query; compare generation ID/manifest digest and source row identities.
- [ ] A04.4 Negative paths: mismatched profile/model digest, missing/corrupted committed generation, changed source, unsafe paths/permissions and failed source read must fail safely; no silent rebuild or fallback.
- [ ] A04.5 Save sanitized receipts with exact candidate SHA, invocation, outputs, exit codes, independent verifier and limitations. Do not assert atomic/crash-resume/performance scale beyond observed.

**Acceptance:** exact fresh-process persisted search proof `AC-02/03/04` — no process-local state and no video reindex during query.

## A05 — Minimal semantic usefulness, temporal identity and refusal acceptance

**Consumes:** real A04 output; one-video known-moment observations expressly permitted.  
**Files:** small known-moment manifest/receipt and targeted regression; no formal benchmark corpus or human reviewer infrastructure.

- [ ] A05.1 Predeclare a few visually evident moments and natural-language queries **before examining returned rankings**; keep source and visual evidence attribution honest. Only `VISUALLY_OBSERVED` where an actual human/viewing step occurred.
- [ ] A05.2 Evaluate known-moment hits vs actual source PTS and thumbnails/samples; keep `MATCHED` semantic evidence separate from `MEASURED` timing and never invent cut boundaries.
- [ ] A05.3 Test zero-match, query rank/count saturation, invalid integer PTS/timebase, no sample, altered source identity, output path traversal and mismatched generation; only fix demonstrated required failures.
- [ ] A05.4 Run `PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/unit/test_core_analysis.py tests/vip_fvs/integration/test_core_analyze_local_cli.py tests/vip_fvs/unit/test_query_analysis_authorization.py experiments/persistent_local_index/tests/test_cli_e2e.py` plus newly owned targeted tests. Record command/exit counts.
- [ ] A05.5 Produce a small result example with rankings, measured PTS, exact source SHA and known limits, independently reviewed.

**Acceptance:** `AC-05/06` documented meaningful output/refusals. A mathematically valid but obviously irrelevant ranking is not an accepted alpha.

## A06 — Whole-candidate verification, Owner operability and frozen alpha handoff

**Consumes:** all A00–A05 `AC` evidence, resolved Owner-blocked decisions and candidate SHAs.  
**Outputs:** minimal Owner Mac CLI runbook, receipt, immutable candidate SHA and explicit release verdict.

- [ ] A06.1 Fresh independent whole-branch code review focused on offline native loader/token semantics, source-vs-model auth ordering, index re-open, PTS/evidence, security and regression. Use `requesting-code-review` and `receiving-code-review`; no automatic broad redesign.
- [ ] A06.2 Run targeted and relevant full regressions at exact frozen candidate SHA, `bash scripts/verify-workspace.sh --feature-worktree`, `PYTHONPATH=src python3 scripts/verify-remaining-work-atlas.py`, and applicable GitHub Actions. Record actual PASS/FAIL/SKIP/XFAIL separately.
- [ ] A06.3 Demonstrate exact Owner workflow: prerequisite/asset proof -> cold index -> process exit -> fresh-process query -> locate report/artifacts -> check source/PTS -> change query (without reindex), plus an explicit offline refusal case.
- [ ] A06.4 Check one-to-one AC-01..07 evidence/receipt/source SHAs; preserve historical V1 and M3 evidence unchanged; list all remaining `OWNER_BLOCKED_MUST`, `DEFERRED_COMMITTED` and `SUGGESTED_NOT_APPROVED`. No production/Gate promotion.
- [ ] A06.5 Present `ALPHA_CANDIDATE_READY_FOR_OWNER_ACCEPTANCE` **only if every AC is proven**; request Owner's explicit acceptance and integration authorization. Otherwise return `ALPHA_BLOCKED` with precise remaining causal gaps. **STOP** — no beta work.

## Five failure classes for adversarial review

1. Checkpoint assets exist but tokenizer/text semantics are mismatched (silent mathematically plausible false matches): pin tokenizer/pooling, paired alignment and actual observation.
2. Index/query branches silently use different effective semantic-space IDs, even at equal 768-D: refuse mismatched generation before encoder call.
3. The 'requery' CLI reindexes during startup: enforce test counters and two distinct process receipts.
4. Source PTS is extrapolated from nominal FPS or treated as precise cut boundary: assert integer source PTS/timebase and POINT-only output.
5. Authorization and immutable-source checks occur **after** model or media open: spies/counting doubles and real negative-path tests must prove ordering.

## Teamwork sequencing and independent review boundary

`A00` FIRST and no BUILD until its Owner review. After authorized: `A01` asset/readiness -> `A02` native Base encoder -> `A03` product wiring -> `A04` real persistent replay -> `A05` semantic sanity -> `A06` Owner handoff. Read-only independent tests, contract inventory and documentation can overlap when dependencies and exclusive ownership permit, but do not confuse concurrency with additional scope. A discovered MUST becomes a recorded predecessor only with a failed AC causal link, minimum fix and applicable existing authority; otherwise STOP/DEFER/SUGGEST.

**Review-first handoff:** before requesting implementation, submit (a) current SHA and local sync, (b) A00 delta matrix, (c) agent lanes and exclusive paths, (d) scoped Owner authorization gaps, (e) proposed acceptance checks, (f) six-cycle critical review, and (g) requested small corrections. Do not self-approve those decisions.
