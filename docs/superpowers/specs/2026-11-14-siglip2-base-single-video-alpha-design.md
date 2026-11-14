# SigLIP2 Base Single-Video Alpha — Narrow Product Design

**Date:** 2026-11-14  
**Authority:** Owner-approved alpha scope and planning alternatives, `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` and `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` on canonical `main@7d906c92993a51592d60467db7bfd3d215d1b3d9`.  
**Owner Review Verdict:** `APPROVE_DIRECTION_WITH_REQUIRED_CORRECTIONS` (2026-11-14T01:24:24Z).  
**Status:** `OWNER_ALPHA_PLAN_REVISED / PRE-GO_CORRECTIONS_APPLIED / NO_IMPLEMENTATION_AUTHORITY`  
**Not a claim of:** Gate-B readiness, authentic SigLIP2 acceptance, model/media authorization, Gate promotion, or release acceptance.

## 1. User outcome and release shape

Deliver the first **Owner-operable offline/local technical alpha** on the existing VIP Python codebase. On one explicitly approved video: use authentic `google/siglip2-base-patch16-224` to generate image embeddings; persist an attributable local semantic index; end the process; reopen that exact generation in a **new process**; encode a natural-language query without decoding/re-embedding the video; return ranked `POINT` candidates with original source identity, source-native integer PTS/timebase and a readable result/report. The Owner must be able to reproduce this via a small documented CLI procedure.

The release is **not** a browser app, multi-video/archive rollout, benchmark, crash-resumable distributed pipeline, semantic event segmentation, frame-exact editor, edit-plan, renderer, QC suite, cloud service, or SO400M model integration. Such work remains deferred per the ledger. The historical SigLIP1 V1 is a preserved baseline; do **not** create V1/V2 embedding conversion or repeat the finished V1 campaign.

## 2. Adopted approach, deferred commitments, and rejected alternatives

**Chosen: minimal native SigLIP2 Base adapter within canonical VIP**, reuse existing checked model/profile, SQLite generation, index/search, CLI, source provenance and report boundaries. A single profile-specific image/text encoder is validated and delivered to the existing callable interfaces; no independent second video-indexing application.

- **Rejected for alpha:** replace VIP with a new SigLIP2 pipeline, wholesale import browser/ONNX/SO400M spike, build a new web/desktop UI, or complete all Gates before issuing an Owner-facing local alpha.
- **Preserved Deferred Commitments (D01–D09):** Every prior deferred commitment from `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` is strictly preserved without deletion or dilution:
  - `D01`: SigLIP2 **SO400M** authentic implementation/verification (`google/siglip2-so400m-patch14-384`).
  - `D02`: ADR-0002 **3-Way Benchmark** (V1 Base vs SigLIP2 Base vs SO400M).
  - `D03`: Gate-0 Formal Diagnostic Experiment, metadata baseline, and blinded human/editor relevance assessment.
  - `D04`: Gate-2 real scale, restart, failure/recovery performance studies, queue/caching/concurrency optimization.
  - `D05`: Multi-source and full-archive rollout / scalable inventory.
  - `D06`: Gate-3 source-native interval refinement to exact edit cut boundaries, human editorial decisions, sealed edit plans.
  - `D07`: Render/export and technical/editorial QC pipeline.
  - `D08`: CodeScene legacy 17-file/23-finding maintainability debt accepted only on PR #266.
  - `D09`: Existing historical/draft PR and portfolio cleanup, optional observability studies.
- **Suggestions S01–S04:** Owner approved **recording and consideration**, not development before alpha. No feature work is authorized through this design.
- **Alternative if the main CLI cannot serve restart/requery without changing a frozen contract:** reuse the already present `persistent_local_index index/query` CLI as the thin alpha entrypoint, after independently validating native profile/authorization and report/PTS contracts. This is a conditional minimal implementation choice for Teamwork review, **not** a second product.

## 3. Stable interfaces and minimal deltas (Incorporating Pre-GO Corrections)

| Component | Current evidenced code | Alpha design obligation |
|---|---|---|
| Profile and semantic-space identity | `experiments/persistent_local_index/model_profile.py`, `model_space.py` | Reuse V2 Base profile (`vip-v2-siglip2-base-224`); pin revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`, weights SHA-256 `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`, processor canonical JSON digest `81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011`, float32/L2, 768-D; preserve V1 legacy digest `4806b21b...`; never alias V1 embeddings. |
| Real native session & Text Semantics | `siglip2_native.py` (injected non-authentic only), `embedding.py`, `local_model.py` | Authentic Base-only loader and encoder with authentic text contract `siglip2-base-224:text-authentic:v1`. Enforce explicit lowercasing/trimming `[t.strip().lower() for t in texts]`, `padding="max_length"`, `max_length=64`, bidirectional attention mask, pooler output head projection, L2 normalization; local model/processor/tokenizer verified; retain fake guards; no silent CPU or network fallback. |
| Existing index | `indexer.py`, `storage.py`, `semantic_index.py` | Reuse committed generation/SQLite and source snapshot logic; no new database technology; persist correct model-specific space, vector width (768), source digest and integer PTS/timebase. Verify internal consistency (`bytes == N_measured * 768 * 4`). |
| Query and reporting | `search.py`, `src/vip_fvs/{cli.py,core_analysis.py,core_report.py}` | Query existing generation from new process without index_source or video decode; model/space mismatch refuses; ranks/PTS/report preserve evidence classes. Distinguish `index-local` and dedicated persisted `query-local` path. |
| Safety/provenance & Pilot Authorization | `query_analysis_authorization.py`, `source_snapshot.py`, `pilot_authorization.py`, `coordinator.py` | Enforce exact 23-field pilot authorization artifact `pilot-auth-siglip2-base-alpha-20261114-01.json` with canonical `record_digest`; keep snapshot quotas as explicit CLI parameters; immutable source, local-only execution and source-native timing; refuse invalid report outputs/index identities. |

### 3.1 Processor Asset Identity Architecture (CORRECTION 1)
- **V1 Preservation**: Historical V1 indices and tests (`test_model_space.py`, `test_model_profile.py`) require that `digest_processor_assets(model_root)` with default arguments evaluates `V1_PROCESSOR_ASSETS = ("config.json", "preprocessor_config.json", "special_tokens_map.json", "spiece.model", "tokenizer.json", "tokenizer_config.json")` using the legacy byte-level hasher (`name + \0 + digest + \n`), reproducing `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980` and `semantic_space_id = 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`.
- **SigLIP2 Base Assets**: The pinned local checkpoint `/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2` contains SentencePiece binary `tokenizer.model` (not `spiece.model`).
- **Profile-Driven Resolution**:
  - `SIGLIP2_BASE_PROCESSOR_ASSETS = ("config.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer.model", "tokenizer_config.json")`.
  - When evaluating V2/Base profiles under `_ASSET_MAPPING_VERSION = "vip-processor-assets-v1"`, canonical JSON hashing computes `81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011`.
  - `model_space.py`, `model_profile.py`, and `local_model.py` are parameterized so asset preflight validates `tokenizer.model` for SigLIP2 Base without breaking V1 byte-level digestion.
  - Fail-closed validation is maintained: missing any required file raises `MODEL_PROCESSOR_ASSET_MISSING:<filename>`.

### 3.2 Authentic SigLIP2 Text Semantics (CORRECTION 3)
- **Upstream Forensics (HF Discussion #22)**: `tokenizer_config.json` references `GemmaTokenizer` and defines `do_lower_case: true`. However, Hugging Face `GemmaTokenizer` does not implement lowercasing natively and ignores `do_lower_case: true`. Modifying `tokenizer_config.json` on disk would mutate pinned model assets and invalidate pinned digests.
- **VIP Adapter Normalization**: Explicit lowercasing and trimming are enforced at the VIP text adapter boundary before tokenization:
  ```python
  normalized_texts = [str(t).strip().lower() for t in texts]
  ```
- **Text Contract Specifications**:
  - Authentic Text Contract Identity: `siglip2-base-224:text-authentic:v1`.
  - Tokenization Parameters: `padding="max_length"`, `max_length=64`, `truncation=True`, `return_tensors="pt"`.
  - Attention Mask: Explicitly passed to the model (1 for tokens + EOS, 0 for pad).
  - Pooling & Head Projection: Extract `output.pooler_output` (`last_hidden_state[:, -1, :]` projected via `head`).
  - Normalization: Float32 row-wise L2 normalization via `l2_normalize()`.

### 3.3 Pilot Authorization Schema & Runtime Parameters (CORRECTION 2)
- **23-Field Exact Schema**: The pilot authorization artifact `docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json` provides exact set equality matching `_FIELDS | _PREPARE_FIELDS` (10 base fields + 13 extended fields):
  - Base fields: `source_path`, `source_sha256`, `purpose`, `model_root`, `model_revision`, `weights_sha256`, `runtime_root`, `index_root`, `output_root`, `allowed_stages`.
  - Extended fields: `authorization_id`, `source_revision_id`, `query_digest`, `semantic_space_id`, `model_identity`, `index_digest`, `local_only`, `expires_at`, `revoked`, `selected_stream_index`, `record_digest`, `policy_digest`, `scope_digest`.
  - Canonical `record_digest`: `95b9628b5508569da92652c027e85188bb9c2e6eee4060bdae2eb5a58ff320e3`.
- **Snapshot Quota Separation**: Snapshot limits (`--source-snapshot-root`, `--max-source-bytes`, `--max-store-bytes`) are runtime parameters passed to the CLI command `vip_fvs.cli index-local`, preserving a clean separation from the immutable authorization envelope.

## 4. Acceptance criteria (binding AC-01..07)

- `AC-01` Authentic pinned offline SigLIP2 Base model+processor+tokenizer, observed image and text inference, authentic text contract `siglip2-base-224:text-authentic:v1` with verified lowercasing/trimming, special tokens (BOS absent, EOS present), padding 64, attention mask, head pooling, finite nonzero normalized vectors (768-D, float32, L2 norm 1.0). Must pass offline behavioral verification suite (Processor class resolution, case invariance, special tokens/padding, head pooling/norm). Synthetic shape tests alone do not count.
- `AC-02` One explicitly authorized immutable source (`/Users/yusuf/Movies/kolaj-1-uzun.mp4`, SHA-256 `3834a376...`) sampled and indexed; source snapshot/probe digest, stream selection, actual source PTS/timebase; no FPS-to-frame shortcut. Expected reference values for `kolaj-1-uzun.mp4` under `coarse-pts-4.5s` are 59 samples and 181,248 bytes ($59 \times 768 \times 4$). Acceptance requires internal consistency:
  $$\text{committed\_vector\_bytes} == N_{\text{measured}} \times 768 \times 4$$
  with $N_{\text{measured}}$ strictly attributed to source PTS.
- `AC-03` Valid committed generation survives process exit and is re-opened from disk in a different process; no implicit reindex.
- `AC-04` Fresh-process natural-language search consumes only existing persisted vectors plus real query text encoding; deterministic attributable ranks/POINTs and readable report; mismatched model-space refuses.
- `AC-05` Small *predeclared* known-moment retrieval check on that same one video with real visual evidence or explicit unobserved limitations; internally consistent sample counts and vector bytes; no invented editorial grade or broad benchmark claim.
- `AC-06` Fail-closed negative tests: model asset substitution (`tokenizer.model` missing), source identity changed, authorization missing/invalid/expired, corrupt/incompatible generation, invalid output, unauthorized network/provider/fallback. Existing meaningful security guards preserved.
- `AC-07` Owner receives exact-SHA offline Mac commands and prerequisites, cold index, terminate, reopen/requery, artifacts/limits, runtime receipts, independent review and honest alpha verdict. No product GUI/installer.

Only `ACCEPTED` after fresh exact candidate SHA evidence for all seven criteria and separate explicit Owner approval of the final release.

## 5. Execution authority and mandatory decision gate

**Existing `ADR-0002` sequencing is not secretly superseded.** Historical SigLIP1 V1 completion/preservation is recorded; the 56-condition full SigLIP2 Gate B currently remains `NO_GO_BLOCKED`. A bounded alpha must **not** smuggle real model/media operations through synthetic-only permissions.
The Owner's Pre-GO ruling `ODR-20261114-SIGLIP2-BASE-ALPHA-01` provides a narrow exception authorizing:
1. Pinned local SigLIP2 Base checkpoint (`google/siglip2-base-patch16-224`, revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`) loading and offline inference.
2. Single real media candidate `/Users/yusuf/Movies/kolaj-1-uzun.mp4` (SHA-256 `3834a376...`) read-only inspection, snapshotting, and indexing.
3. Offline execution exclusively on verified local dependencies (no external network or model downloads).
4. Full Gate B remains `NO_GO_BLOCKED` for broader migration, SO400M, multi-video archive rollout, and benchmarking.

Execution uses one controller, isolated worktrees, exact frozen base SHA, exclusive writers, bounded rolling frontier, TDD, systematic debugging on actual failure, independent code review, and verification-before-completion. No force push, hard reset, git clean, branch deletion, destructive archive operation, provider/cloud egress, or Gate promotion.

## 6. Six-cycle iterative refinement — challenged assumptions

| Cycle | Challenge | Resolution |
|---|---|---|
| 1 — Outcome | Would a green test suite alone give Owner a working product? | No: actual cold index + fresh-process query + result evidence required. |
| 2 — Existing work | Are we recreating already completed V1/index? | No: verify/reuse profile geometry, SQLite, index/query and V1 receipts. |
| 3 — Critical dependencies | Does 'native loader works' prove text semantic retrieval works? | No: actual tokenizer/pad/mask/pooling pairing, explicit lowercasing normalization, and known-moment checks. |
| 4 — Safety adversarial | Could injected fake, stale SHA or cross-space reuse appear real? | Require authentic vs synthetic distinction, exact asset/source/generation binding, 23-field schema validation, and refusal tests. |
| 5 — Scope discipline | Does failure to benchmark, build UI or crash-resume block AC-01..07? | No. Defer; every deferred commitment D01–D09 strictly excluded from alpha. |
| 6 — Ship/stop | Can Owner run it, and can Teamwork stop afterward? | A06 needs reproducible command/receipt and explicit stop; beta never autostarts. |

## 7. Dynamic findings and Teamwork review-first stop

Dynamic findings are recorded in `docs/alpha/2026-11-14_ALPHA_DISCOVERY_LEDGER.md` (Findings `ALPHA-FINDING-0001` through `ALPHA-FINDING-0009`).
All pre-GO corrections have been incorporated into planning documents and verified against repository contracts and tests.
Execution halts and awaits explicit Owner ALPHA IMPLEMENTATION GO. No application code modifications, model loading, video decoding, or inference occur prior to Owner approval.
