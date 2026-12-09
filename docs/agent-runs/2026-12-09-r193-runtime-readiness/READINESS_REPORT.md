# R193 A1 — Local Runtime Readiness

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R193-A1-LOCAL-RUNTIME-READINESS`
**Disposition:** `BLOCKED_R193_RUNTIME_READINESS`
**Query:** “Sahnenin ortasında piruet yapan balerini bul.”
**Intended route:** Text → VIDEO_WINDOW; feasibility not established.

## Finding

The current machine does not expose a usable, independently attributable EmbeddingGemma 2 runtime for this route. The Hugging Face cache contains a directory keyed as `google/embeddinggemma-2` whose `refs/main` points to `f9972ac22e696a105c482202646979e33e4b5a1e`, but the directory contains no model snapshot, weight files, processor files, tokenizer files, or artifact inventory. The cache key and ref are evidence of a cached reference only; they do not establish that the checkpoint is locally available or usable.

The active global Python is 3.14.9 on macOS 27.0.1 / arm64. `numpy` 2.5.4 is installed; `torch`, `transformers`, `tokenizers`, `safetensors`, `sentence-transformers`, and `huggingface-hub` are not installed in that interpreter. No project `.venv`, `VIRTUAL_ENV`, `CONDA_PREFIX`, or model-cache environment override was observed in the inspected worktree/session. The machine reports Apple M5 Pro with 24 GB memory; PyTorch/MPS availability is `NOT_OBSERVED` because PyTorch is absent. No weights were loaded and no runtime, inference, or retrieval function was invoked.

## Readiness matrix

| Prerequisite | Disposition | Evidence and limit |
|---|---|---|
| Model/checkpoint | `NOT_OBSERVED` as usable local artifact | Cache reference key `models--google--embeddinggemma-2`; ref `main` → `f9972ac22e696a105c482202646979e33e4b5a1e`; no snapshot or model files in that entry. No weight commitment can be computed. |
| Runtime/environment | `INCOMPLETE` | Global Python 3.14.9, macOS 27.0.1 arm64; NumPy 2.5.4. Required inference packages listed above are absent. No project environment was found in the inspected engineering worktree. |
| Device/backend | `INCOMPLETE` | Apple M5 Pro / 24 GB observed. MPS backend status cannot be established without the absent PyTorch runtime. |
| Processor/tokenizer | `NOT_OBSERVED` | No local processor/tokenizer files or digests. The repository profile schema has processor identity/digest but does not itself bind tokenizer identity/digest. |
| Trusted pre-call identity | `BLOCKED` | R191 states the trusted route closure lacks exact tokenizer identity/digest and complete runtime/environment identity before invocation. The available local evidence does not close this gap. |
| Historical PR #325 tokenizer warning | `NOT_ESTABLISHED` for any prospective runtime | The `49406/49407` warning belongs to a different historical checkpoint/runtime context. The exact prospective checkpoint, processor, tokenizer, and library versions are absent, so applicability or non-applicability to a future run cannot be concluded. Prior exploratory records also leave the warning’s retrieval effect `NOT_OBSERVED`. |
| Text → VIDEO_WINDOW route | `UNQUALIFIED` | The repository has real-runtime and video-serving seams (`local_semantic.py`, `trusted_discovery_context.py`, `video_serving.py`, `mcp_tools.py`), but no usable local runtime was found. Existing MCP VIDEO_WINDOW reference-route guards explicitly require a checked synthetic EG2 runtime and `SYNTHETIC_ONLY`; R191 separately says the real Text→VIDEO_WINDOW selection remains a planning choice, not an authorized/qualified deployment. Static source inspection only. |
| Admission/index/serving reuse | `PARTIAL / NOT QUALIFIED` | Existing typed admission, trusted-startup, and serving components can be reused after exact identity and route authority exist. No runtime loader, retrieval, source admission, or index operation was exercised. |
| Pilot corpus authority | `PENDING` | No corpus was accessed or enumerated. The frozen protocol requires source-specific rights/consent, privacy and derivative-use scope, lineage/grouping, disjoint holdout, frozen query and complete pool, qualified independent reviewers/adjudication, disclosure/retention and resource/abort rules, plus separate execution authority. Adult-performer eligibility is not established by the protocol alone. |
| Real evaluation contract | `BLOCKED` | R191 blockers below remain open; current protocol is `PROTOCOL_PREPARED_ONLY`, not an evaluator qualification or run grant. |

## R191 blockers retained

The signed R191 terminal receipt (`afd10534d4cd7ed45df8cb504b56d665e6c05cf4`) records that a future real run requires all of the following:

1. An exact, separately authorized Text→VIDEO_WINDOW runtime with trusted model, processor, tokenizer and complete environment identity available **before invocation**.
2. A deterministic, verified crosswalk from each natural-language query ID to its genuine primary `QUERY`-role source asset.
3. Ordered per-query judgment and candidate-pool commitments bound into run authority, preventing substitution within a frozen run.
4. Schema dispatch and qualified-prefix behavior that preserve all accepted synthetic schema IDs, projections, formulas and digests.
5. Independently established exact-source rights/consent, lineage and group-disjoint pool; qualified reviewers/adjudication; disclosure/retention/resource limits; and separate operational/run authority.

The existing R189 implementation plan remains design evidence only. R191 explicitly did not release its proposed implementation. This readiness task does not reopen that plan or create a synthetic-only substitute.

## Smallest justified next action

Ask the Architect to adjudicate a narrow model/runtime selection and authority path. Because no usable artifact or required inference package is locally present, any acquisition or inference would need a separate exact authorization that preserves the Owner’s model-download and real-operation boundaries. In parallel, the exact permission-cleared adult-performer corpus and its rights/lineage/reviewer scope must be established without accessing protected media in this task. Revisit R191 implementation only after the selected runtime can prove pre-call identity and the remaining query/pool/schema authorities have concrete evidence.

## Scope and evidence limits

This was read-only local inventory and static contract inspection in the authorized isolated worktree. No media or archive access, model loading/inference, indexing, downloads, dependency installation, provider/cloud call, GUI/Bridge launch, production/Gate action, or product-code integration occurred. No tests were run. Local environment findings describe this machine and interpreter at observation time; they do not establish a production environment or future runtime state.
