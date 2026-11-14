# SigLIP2 Base Single-Video Alpha — A00–A06 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use Superpowers test-driven-development, systematic-debugging on failures, verification-before-completion and requesting-code-review. Use the project's rolling-frontier/isolated-worktree orchestration rather than mechanically deploying agents per checklist item. Every step uses a checkable result; **this document is not an implementation grant**.

**Goal:** Deliver a reproducible offline SigLIP2 Base local index of one authorized video that persists on disk and supports independent fresh-process natural-language search with attributable POINT/PTS evidence and an Owner-operable CLI handoff.  
**Architecture:** Extend current VIP native callable model seam, never fork or replace its index/query engine. One native Base session with verified model/text/image semantics binds to existing SemanticSpace, SQLite generation, CLI and report; preserve V1 and Gate contracts.  
**Tech stack:** Python, NumPy, PyTorch/Transformers only when exact approved versions/host/weights are verified, SQLite, FFmpeg/ffprobe, pytest, Mac local CPU/MPS. No automatic downloads/network.  
**Spec:** `docs/superpowers/specs/2026-11-14-siglip2-base-single-video-alpha-design.md`.  
**Owner contract:** `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` + `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`.  
**Owner Review Verdict:** `APPROVE_DIRECTION_WITH_REQUIRED_CORRECTIONS` (2026-11-14T01:24:24Z). Pre-GO Corrections 1–4 incorporated.  
**Plan state:** `REVISED_PLAN_READY_FOR_GO_APPROVAL`; **no code execution, model load/download, media access, or merge authorized until Owner GO**. Source base at authoring: `main@7d906c92993a51592d60467db7bfd3d215d1b3d9`.

## Global constraints and stop conditions

1. **Pre-GO Corrections Completed:** All four Owner corrections (Processor Asset Identity, Pilot Authorization Schema, Authentic Text Semantics, and Acceptance Precision) are resolved and verified in documentation before implementation. **STOP and await explicit ALPHA IMPLEMENTATION GO before modifying code.**
2. No new product features. Every newly discovered MUST has explicit causal link to `AC-01..AC-07`; otherwise enter deferred/suggestion ledger. All deferred commitments `D01–D09` are preserved. Never add SO400M, new UI, benchmark, cloud, archive, editing or render.
3. Preserve `ADR-0002` and historical evidence; `Gate B=NO_GO_BLOCKED` remains in effect for full migration. Authentic Base alpha execution is governed exclusively by narrow exception `ODR-20261114-SIGLIP2-BASE-ALPHA-01` and pilot authorization `pilot-auth-siglip2-base-alpha-20261114-01.json`.
4. Never use fake/double semantics to claim native acceptance, invent tokenizer/special-token/pooling facts, or silently fall back CPU/cloud. Require offline loading flags `local_files_only=True`, `trust_remote_code=False`, appropriate safe tensor policy and verified digests.
5. Immutable source, exact source SHA (`3834a376...`), stream 0, and native integer PTS/timebase. Semantic hits are `POINT` candidates, not video cut ranges. Five evidence classes remain separate; `NOT_OBSERVED` is not a class.
6. Independent Git-backed worktree writers, bounded concurrency, no duplicate tasks, no force/reset/clean/prune/delete; one controlled portfolio integration path, tests and independent review on exact immutable candidates. Do not write to protected main directly.
7. Every module and test path below is a **current evidence-based candidate**, not a preapproved edit list. Read and verify exact current source/test API before editing; avoid unnecessary modifications.

## File ownership map (provisional; Teamwork must confirm)

| Write lane | Primary source candidates | Existing tests to extend | Contract conflict rule |
|---|---|---|---|
| `L0 AUTHORITY` | `docs/decisions/`, `docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json` | Validator/schema checks | No automatic ADR rewrite, no silent Gate B change |
| `L1 NATIVE-BASE` | `experiments/persistent_local_index/siglip2_native.py`, `model_space.py`, `model_profile.py`, `local_model.py`, `embedding.py` | `test_siglip2_native.py`, `test_siglip2_session.py`, `test_model_profile.py`, `test_model_space.py`, `test_embedding.py` | Own authentic Base runtime; profile-driven processor assets; authentic text lowercasing |
| `L2 PRODUCT-BOUNDARY` | `src/vip_fvs/cli.py`, `local_semantic.py`, `semantic_index.py`, `experiments/persistent_local_index/cli.py` | `test_product_index_query.py`, `test_cli_acceptance.py`, `test_core_analyze_local_cli.py` | Consumes accepted frozen L1 interface; CLI and shared contract have one writer |
| `L3 INDEX-VERIFY` | No production edit unless test-proven; `indexer.py`, `storage.py`, `search.py` read-only first | `test_indexer.py`, `test_cli_e2e.py`, relevant query/storage tests | Only independent tests while L1/L2 owners edit shared contracts |
| `L4 ACCEPTANCE` | Sanitary receipts and Owner CLI runbook on same isolated campaign branch | Fresh-process integration acceptance, refusal tests | Real operations require exact separately approved grant |

Do not run L1 and L2 on mutable shared interface assumptions simultaneously. Parallelize read-only review or disjoint tests only. Keep heavy model/MPS execution serial and separately authorized.

## A00 — Baseline, gap mapping, decision/authority reconciliation

**Inputs:** current GitHub SHA; previous alpha decision/ledger; ADR-0002; SigLIP2 56-condition Task-0 matrix / `Gate B` record; preserved V1 `3586eeaa904fc5a2e6a2745078611886f482f3de`; PR #266/#267 M3 evidence.  
**Output:** exact-base `A00_CURRENT_CODE_AND_AUTHORITY_MATRIX.md` in task branch, mapping each AC to existing code/test, `ALREADY_COMPLETE / PARTIAL / MISSING / OWNER_BLOCKED_MUST`, required permissions and minimal contract successor decision; no false Gate promotion.

- [x] A00.1 Read current `AGENTS.md`, `docs/INDEX.md`, four canonical `docs/project` handoff/protocol files, latest main, all alpha scope docs, ADR, WBS and migration plan; record current SHAs and stale passages.
- [x] A00.2 Inspect source/test entrypoints `siglip2_native.py`, `model_profile.py`, `embedding.py`, `local_model.py`, `model_space.py`, `indexer.py`, `search.py`, `vip_fvs/cli.py`, `local_semantic.py`; identify **already implemented** safe functions. No reimplementation of correct model-free index/query geometry.
- [x] A00.3 Resolve sequencing tension: historical completed V1 scope vs unfulfilled full Gate B; draft minimal explicit Owner decision `ODR-20261114-SIGLIP2-BASE-ALPHA-01` and create 23-field authorization artifact `docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json`. Gate B remains NO_GO_BLOCKED for full migration.
- [x] A00.4 Preflight ownership: inspect existing worktrees/branches/PRs read-only, shared paths, dependency interfaces, actual eligible independent tasks/resource leases.
- [x] A00.5 Provide Teamwork review packet with four pre-GO corrections, candidate frozen interfaces, minimal permissions, and stop.

**Acceptance:** no hidden Owner-blocked work and no fabricated current-runtime facts. Complete preflight reviewed and accepted by Owner.

## A01 — SigLIP2 Base model/processor and host identity (CORRECTION 1)

**Consumes:** Owner-approved A00 authority decision and `ODR-20261114-SIGLIP2-BASE-ALPHA-01` **before any restricted asset operations**.  
**Files:** `experiments/persistent_local_index/model_space.py`, `experiments/persistent_local_index/model_profile.py`, `experiments/persistent_local_index/local_model.py`.  
**Tests:** `experiments/persistent_local_index/tests/test_model_space.py`, `experiments/persistent_local_index/tests/test_model_profile.py`, and `test_local_model.py`.

- [ ] A01.1 **Processor Asset Identity in `model_space.py`**:
  - Preserve `V1_PROCESSOR_ASSETS = ("config.json", "preprocessor_config.json", "special_tokens_map.json", "spiece.model", "tokenizer.json", "tokenizer_config.json")` and alias `PROCESSOR_ASSETS = V1_PROCESSOR_ASSETS`.
  - Define `SIGLIP2_BASE_PROCESSOR_ASSETS = ("config.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer.model", "tokenizer_config.json")`.
  - Parameterize `digest_processor_assets(model_root: Path, asset_names: Sequence[str] | None = None, *, mapping_version: str | None = None) -> str`:
    - When `asset_names is None or asset_names == V1_PROCESSOR_ASSETS`: preserve legacy byte-level hasher (`name + \0 + digest + \n`), guaranteeing identical historical V1 digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`.
    - When `asset_names is not None` (or `mapping_version == "vip-processor-assets-v1"`): compute canonical JSON digest matching `model_profile.py`: `81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011`.
  - Add helper `build_processor_asset_digests(model_root: Path, asset_names: Sequence[str] = SIGLIP2_BASE_PROCESSOR_ASSETS) -> tuple[tuple[str, str], ...]`.
- [ ] A01.2 **Profile Asset Mapping in `model_profile.py`**:
  - Define `PROFILE_PROCESSOR_ASSETS: dict[str, tuple[str, ...]]` mapping profile IDs to their required asset tuples.
  - In `validate_model_profile()`: verify that `processor_asset_digests` for `vip-v2-siglip2-base-224` contains exactly the 6 required filenames from `PROFILE_PROCESSOR_ASSETS["vip-v2-siglip2-base-224"]` (including `tokenizer.model`).
  - Update `_TEXT_CONTRACT_IDENTITIES["vip-v2-siglip2-base-224"] = "siglip2-base-224:text-authentic:v1"`.
- [ ] A01.3 **Local Model Specification in `local_model.py`**:
  - Add `processor_assets: Sequence[str] | None = None` to `LocalModelSpec`.
  - In `validate_local_model()`: pass `asset_names=spec.processor_assets` to `digest_processor_assets(root, asset_names=spec.processor_assets)`.
  - Preserve fail-closed exception mapping: missing any file raises `MODEL_PROCESSOR_ASSET_MISSING:<filename>`.
- [ ] A01.4 **TDD Verification**:
  - RED: Run tests expecting `SIGLIP2_BASE_PROCESSOR_ASSETS` to fail without edits.
  - GREEN: Run updated unit tests in `test_model_space.py` and `test_model_profile.py`:
    - Assert `digest_processor_assets(v1_root)` produces `4806b21b...`.
    - Assert `digest_processor_assets(siglip2_root, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)` produces `81f84194...`.
    - Assert missing `tokenizer.model` raises `PROCESSOR_ASSET_MISSING:tokenizer.model` or `MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model`.

**Acceptance:** exact authentic checkpoint/processor/host identity is observed and independently verified under applicable authorization; V1 legacy digestion remains 100% byte-for-byte preserved.

## A02 — Native authentic Base image/text encoder & behavioral verification (CORRECTIONS 1 & 3)

**Consumes:** A01 accepted profile/interface and separately approved native model execution scope under `ODR-20261114-SIGLIP2-BASE-ALPHA-01`.  
**Files:** `experiments/persistent_local_index/siglip2_native.py`, `experiments/persistent_local_index/embedding.py`.  
**Tests:** `experiments/persistent_local_index/tests/test_siglip2_native.py`, `experiments/persistent_local_index/tests/test_siglip2_session.py`, `experiments/persistent_local_index/tests/test_embedding.py`.

- [ ] A02.1 **Explicit Text Normalization at VIP Adapter Boundary**:
  - Implement explicit lowercasing and trimming before passing strings to the tokenizer:
    ```python
    normalized_texts = [str(t).strip().lower() for t in texts]
    ```
  - Bind to authentic text contract identity: `"siglip2-base-224:text-authentic:v1"`.
  - Set tokenization parameters: `padding="max_length"`, `max_length=64`, `truncation=True`, `return_tensors="pt"`.
  - Explicitly supply bidirectional attention mask to text encoder (`1` for text + EOS, `0` for padding).
  - Extract pooled representation from `output.pooler_output` (`last_hidden_state[:, -1, :]` projected via `head`).
  - Apply float32 row-wise L2 normalization (`l2_normalize()`).
- [ ] A02.2 **Authentic Base Loader**:
  - Implement authentic loader requiring `local_files_only=True`, `trust_remote_code=False`, safe tensors, and exact pinned model root `/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`.
  - Reject fake doubles claiming authentic execution; preserve `open_siglip2_session` security guard.
- [ ] A02.3 **Offline Behavioral Verification Suite**:
  - **Test 1 (Processor Class Resolution)**: Verify `AutoProcessor.from_pretrained(model_root, local_files_only=True)` resolves `SiglipProcessor` with `SiglipImageProcessor` and `GemmaTokenizer`.
  - **Test 2 (Case Invariance)**: Verify `embed_texts(["A photo of a dog"]) == embed_texts(["a photo of a dog"])` within float32 tolerance ($10^{-5}$).
  - **Test 3 (Special Tokens & Padding)**: Verify `input_ids.shape == (N, 64)`, `attention_mask.shape == (N, 64)`, padding tokens are `0`, EOS token is `1`, no BOS token is prepended.
  - **Test 4 (Head Pooling & L2 Norm)**: Verify `output.pooler_output.shape == (N, 768)`, finite, non-zero, float32, and row-wise L2 norm equals $1.0 \pm 10^{-5}$.
- [ ] A02.4 **TDD Execution**:
  - Capture RED before implementing authentic encoder.
  - Run `PYTHONPATH=src:experiments pytest experiments/persistent_local_index/tests/test_siglip2_native.py experiments/persistent_local_index/tests/test_siglip2_session.py experiments/persistent_local_index/tests/test_embedding.py`.
  - Verify GREEN on all 4 behavioral tests.

**Acceptance:** `AC-01` actual model/tokenizer/processor/pooling correctness proven with offline behavioral suite.

## A03 — Connect authentic Base to current VIP product CLI and index/query APIs

**Consumes:** accepted immutable A02 interface; A00 authority/ordering policy.  
**Files:** `src/vip_fvs/cli.py`, `experiments/persistent_local_index/cli.py`, `src/vip_fvs/semantic_index.py`, `src/vip_fvs/local_semantic.py`.  
**Tests:** `tests/vip_fvs/integration/test_product_index_query.py`, `tests/vip_fvs/integration/test_cli_acceptance.py`.

- [ ] A03.1 **CLI Model Spec Binding**:
  - In `src/vip_fvs/cli.py` and `experiments/persistent_local_index/cli.py`, when profile is `vip-v2-siglip2-base-224`, initialize `LocalModelSpec` with `processor_assets=SIGLIP2_BASE_PROCESSOR_ASSETS`.
- [ ] A03.2 **Asset Preflight & Refusal Testing**:
  - Test preflight against the 6-asset package (`config.json`, `preprocessor_config.json`, `special_tokens_map.json`, `tokenizer.json`, `tokenizer.model`, `tokenizer_config.json`).
  - Add negative test: omitting `tokenizer.model` raises `MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model`.
  - Add negative test: preflight never demands `spiece.model` for SigLIP2 Base.
- [ ] A03.3 **Wire Persisted Index & Query Endpoints**:
  - Wire validated native Base session to `index-local` and dedicated fresh-process `query-local` endpoints.
  - Require valid 23-field pilot authorization artifact `pilot-auth-siglip2-base-alpha-20261114-01.json`.
  - Preserve provenance before model/source open, snapshot/immutable source rules, model-space identity, deterministic ranking and source-native PTS; no cross-model conversion.
- [ ] A03.4 **TDD Verification**:
  - Run `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_cli_acceptance.py`.
  - Confirm all integration tests pass.

**Acceptance:** `AC-02` structural path and `AC-04/AC-06` negative paths supported by tests; actual real evidence waits for A04/A05.

## A04 — One authorized video: cold persist and fresh-process requery (CORRECTIONS 2 & 4)

**Consumes:** accepted A02/A03 and `pilot-auth-siglip2-base-alpha-20261114-01.json`.  
**Candidate Video:** `/Users/yusuf/Movies/kolaj-1-uzun.mp4` (SHA-256 `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`).  
**Candidate Model:** `google/siglip2-base-patch16-224` (weights SHA-256 `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`).

- [ ] A04.1 **Exact Cold Index Invocation**:
  Execute the cold index generation using the exact verified CLI command:
  ```bash
  python -m vip_fvs.cli index-local \
    --source /Users/yusuf/Movies/kolaj-1-uzun.mp4 \
    --pilot-authorization docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json \
    --model-root "/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2" \
    --model-revision 75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2 \
    --weights-sha256 612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b \
    --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index \
    --output-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/output \
    --source-snapshot-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots \
    --max-source-bytes 1000000000 \
    --max-store-bytes 2000000000 \
    --device mps
  ```
- [ ] A04.2 **Cold Index State Recording**:
  - Record committed SQLite generation, vector manifest, sampling policy (`coarse-pts-4.5s`), and measured source PTS/timebase (`1/600`).
  - Verify internal consistency of committed vectors:
    $$\text{committed\_vector\_bytes} == N_{\text{measured}} \times 768 \times 4$$
    (Expected reference: $N = 59$, bytes = $181,248$).
  - Verify source file `/Users/yusuf/Movies/kolaj-1-uzun.mp4` byte count and SHA-256 remain completely unmodified.
- [ ] A04.3 **Process Termination and Fresh-Process Persisted Query**:
  - Completely terminate the indexing process.
  - In a new, separate Python process, execute query-local:
    ```bash
    python -m vip_fvs.cli query-local \
      --query "a line of ballet students standing in a dance studio" \
      --pilot-authorization docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json \
      --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index \
      --output-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/output \
      --device mps
    ```
  - Prove no invocation of `index_source`, video decoder, or image embedder during this query.
- [ ] A04.4 **Negative Paths Verification**:
  - Test refusal on mismatched semantic space ID, expired authorization, missing index directory, corrupted index database, or changed source SHA.

**Acceptance:** exact fresh-process persisted search proof `AC-02/03/04` — no process-local state and no video reindex during query.

## A05 — Minimal semantic usefulness, temporal identity and refusal acceptance (CORRECTION 4)

**Consumes:** real A04 output; one-video known-moment observations.  
**Files:** small known-moment manifest/receipt and targeted regression; no formal benchmark corpus or human reviewer infrastructure.

- [ ] A05.1 **Predeclared Known-Moment Sanity**:
  - Predeclare visually evident moments on `kolaj-1-uzun.mp4` and natural language queries before examining returned rankings.
  - Queries:
    - Q1: `"a line of ballet students standing in a dance studio"`
    - Q2: `"close up of classical dancers practicing at the barre"`
  - Verify top-ranked candidates return attributable `POINT` predictions with integer PTS matching source timeline.
- [ ] A05.2 **Internal Consistency Verification**:
  - Evaluate measured sample count $N_{\text{measured}}$ and committed vector size against:
    $$\text{committed\_vector\_bytes} == N_{\text{measured}} \times 768 \times 4$$
  - Confirm sample counts and vector bytes match the reference expectation ($59$ samples, $181,248$ bytes) or are rigorously attributed to source PTS under the selected sampling policy.
- [ ] A05.3 **Targeted Regression Suite**:
  - Run:
    ```bash
    PYTHONPATH=src:experiments pytest -q \
      tests/vip_fvs/unit/test_core_analysis.py \
      tests/vip_fvs/integration/test_core_analyze_local_cli.py \
      tests/vip_fvs/unit/test_query_analysis_authorization.py \
      experiments/persistent_local_index/tests/test_cli_e2e.py
    ```

**Acceptance:** `AC-05/06` documented meaningful output/refusals. Internal consistency and source PTS attribution proven.

## A06 — Whole-candidate verification, Owner operability and frozen alpha handoff

**Consumes:** all A00–A05 `AC` evidence, resolved Owner decisions and candidate SHAs.  
**Outputs:** minimal Owner Mac CLI runbook, receipt, immutable candidate SHA and explicit release verdict.

- [ ] A06.1 Fresh independent whole-branch code review focused on offline native loader/token semantics, source-vs-model auth ordering, index re-open, PTS/evidence, security and regression.
- [ ] A06.2 Run workspace verifier: `bash scripts/verify-workspace.sh --feature-worktree` and remaining-work atlas verifier `PYTHONPATH=src python3 scripts/verify-remaining-work-atlas.py`. Record actual PASS/FAIL/SKIP/XFAIL.
- [ ] A06.3 Demonstrate exact Owner workflow in runbook:
  - Prerequisite and offline asset verification
  - Cold index command
  - Process exit
  - Fresh-process query command
  - Result report location and verification
  - Explicit offline refusal case
- [ ] A06.4 Verify one-to-one AC-01..07 evidence; confirm all deferred commitments `D01–D09` remain deferred; no production/Gate promotion.
- [ ] A06.5 Present `ALPHA_CANDIDATE_READY_FOR_OWNER_ACCEPTANCE` **only if every AC is proven**; request Owner's explicit acceptance. Otherwise return `ALPHA_BLOCKED`. **STOP** — no beta work.

## Five failure classes for adversarial review

1. Checkpoint assets exist but tokenizer/text semantics are mismatched (silent mathematically plausible false matches): pin tokenizer/pooling, paired alignment, explicit lowercasing normalization, and offline behavioral suite.
2. Index/query branches silently use different effective semantic-space IDs, even at equal 768-D: refuse mismatched generation before encoder call.
3. The 'requery' CLI reindexes during startup: enforce test counters and two distinct process receipts.
4. Source PTS is extrapolated from nominal FPS or treated as precise cut boundary: assert integer source PTS/timebase and POINT-only output.
5. Authorization and immutable-source checks occur **after** model or media open: verify fail-closed schema set equality (23 exact fields) and preflight refusal tests.

## Teamwork sequencing and independent review boundary

`A00` complete. After authorized: `A01` asset/readiness -> `A02` native Base encoder -> `A03` product wiring -> `A04` real persistent replay -> `A05` semantic sanity -> `A06` Owner handoff. Read-only independent tests, contract inventory and documentation can overlap when dependencies and exclusive ownership permit. Every deferred commitment D01–D09 is preserved.

**Review-first handoff:** submit revised planning documents, exact authorization artifact, and pre-GO correction summary. Do not begin implementation until explicit Owner GO.
