# Local Semantic Pilot Design v1

## 1. Purpose and Success Criterion

This milestone adds a genuinely useful, developer-local semantic retrieval path to the already functional local/synthetic FVS while preserving its source-native refinement, editorial, render/QC, and receipt boundaries. It is a pilot design, not Gate-1 model selection, Gate-2 scale work, production readiness, protected/archive execution, or provider comparison.

Success means that a future implementation can build a persistent local semantic generation from explicitly authorized developer-local media using the frozen local SigLIP representation, query it with real local text embeddings, and pass ranked candidates into the existing FVS path without changing temporal authority. A candidate remains semantic-window evidence until measured source-PTS refinement and an explicit editorial decision make it eligible for an edit plan.

The first implementation must also make substantial progress without real inference: module restoration, stubbed embedding seam tests, generation-identity checks, offline fail-closed checks, and the complete synthetic FVS receipt path must remain executable when model assets or real-media authorization are absent.

## 2. Current Verified Runtime / Model Inventory

Fresh read-only inspection on 2026-09-21 found the historically recorded model at:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

The state is `VERIFIED_PRESENT_MATCHING`. `model.safetensors` is 812,672,320 bytes and hashes to the recorded SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. Required config, processor, tokenizer, vocabulary, license, and README assets are present; the directory occupies approximately 778 MB. No model was loaded or repaired during this design task.

The recorded runtime at `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv` is usable without installation: Python 3.14.7, torch 2.14.0, transformers 5.17.0, tokenizers 0.23.2, sentencepiece 0.2.2, safetensors 0.8.0, Pillow 12.3.0, and NumPy 2.5.3 were observed; MPS is built and available; FFmpeg/ffprobe 9.0.1 are available. The default project/system runtime is only `PARTIAL` for this stack, so the pilot must select or explicitly report the historical runtime rather than silently installing packages.

These are inventory observations, not authorization for a new real-media run. If a future machine lacks the model or runtime, the result is `MODEL_ASSETS_NOT_OBSERVED` or `NOT_READY`; no substitute model, download, or provider fallback is permitted.

## 3. Selected Architecture

Select Architecture A in a narrow form:

```text
approved local model contract
        -> persistent_local_index real embedding session
        -> image embeddings + text embeddings
        -> persistent generation/search with SemanticSpace identity
        -> existing vip_fvs retrieval_adapter
        -> measured source-PTS refinement
        -> explicit editorial decision
        -> plan -> synthetic/local render-QC -> receipt
```

Real model loading belongs in `persistent_local_index`, not in `vip_fvs.coordinator`. The existing `src/vip_fvs/retrieval_adapter.py` already accepts image/text callables and a `SemanticSpace`, builds a generation specification, indexes source inputs, and performs read-only generation queries. Its fake mode remains explicit and unchanged. The future real mode constructs a checked local session, passes its image/text closures plus the live semantic-space identity, and leaves refinement, editorial authority, render/QC, and receipts untouched.

The current FVS hard seam is intentional: `retrieve()` rejects real mode without both embedders, and `src/vip_fvs/coordinator.py` currently rejects the public real path with `real embedder/model path is not configured`. The implementation fills this seam; it does not weaken it by adding implicit fallback.

`experiments/persistent_local_index/model_space.py` remains the identity owner. Its space and generation IDs bind model identity, frozen revision, weights digest, processor digest, image-preprocessing digest, text-preprocessing contract, dimension, dtype, normalization, schema, and sampling policy. `storage.py` rejects incompatible manifests before opening a generation; `search.py` revalidates on query. A changed model, processor, preprocessing rule, or sampling policy therefore creates an incompatible generation rather than silently mixing vectors.

## 4. Alternatives Considered

**A — restore the proven SigLIP path into the current index/FVS seam (selected).** This maximizes reuse of the historical loader, digest checks, max-length text padding, MPS behavior, model-space manifest, and existing tests. It is the smallest path to useful retrieval and keeps provenance in one generation contract.

**B — build a generic embedding-provider abstraction first (deferred).** A registry and capability protocol would add lifecycle, batching, device, provenance, and policy surface before a second representation exists. The current callable-plus-`SemanticSpace` seam already provides the required boundary. Reconsider only after a second authorized representation has materially different lifecycle or I/O needs.

**C — keep real embedding as a separate CLI and bridge only the persisted index (future option).** This can isolate long-running model execution, but it adds generation handoff, stale-generation selection, and source/authorization binding before the current single-process seam is exercised. Retain a query-only persisted-generation boundary as a possible later extraction, not as the first pilot architecture.

## 5. Immutable Source Lineage and Reuse Map

The historical real implementation is preserved at `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`. The exact adapter is `src/gate0/adapters/siglip_local.py`, shared with `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`. Its lineage is anchored by adapter introduction `7e832962` and the load-bearing text-padding correction `f54f54b6`, which requires `padding="max_length"`.

Reuse `experiments/persistent_local_index/model_space.py`, `indexer.py`, `search.py`, `storage.py`, and their tests as the persistence/model-space contract. Restore or minimally extract `experiments/persistent_local_index/embedding.py` and `cli.py`; the integrated FVS currently omits exactly these two historical modules, causing deferred collection references in `test_embedding.py` and `test_cli_e2e.py`. Do not wholesale transplant obsolete experiments or call the single-item adapter for index batches when the persistent wrapper already supplies ordered, normalized batched image/text methods.

The historical wrapper supplies `load_session`, explicit CPU/MPS selection, digest-before-load validation, RGB image decoding, ordered batched image embeddings, normalized float32 outputs, and max-length padded text embeddings. Historical tests cover padding, normalization, batching/order, missing inputs, digest-before-load, MPS availability/no fallback, and relative-root rejection.

## 6. Model / Runtime / Offline Contract

The developer-facing real path requires an absolute local `--model-root`, explicit model identity `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, expected weights SHA-256, processor/preprocessing digests, explicit `cpu` or `mps` device, and a selected historical-compatible runtime. The loader must validate root, required files, weights digest, and processor assets before model construction. The model-space record must include all identity fields; directory names and ambient caches are not identity.

Offline enforcement is layered and fail-closed: use the absolute approved root only; set offline environment guards; call Transformers with `local_files_only=True`, `trust_remote_code=False`, and safetensors; reject model identifiers or roots that are not local; deny provider/model fallback; and require process-level egress denial in the pilot harness where available. A missing asset, digest mismatch, unavailable requested MPS device, unsupported device, processor mismatch, or runtime mismatch terminates the run with a named error and no partial generation publication. There is no download-on-miss behavior.

The historical adapter is CPU-oriented; the persistent wrapper's MPS path explicitly moves the loaded model, checks `is_built()` and `is_available()`, synchronizes batches, and never silently falls back to CPU. Preserve that distinction and test both requested devices with stubs. A generation is published only after source hashing, measured sampling, embedding, append/fsync, transaction, and manifest refresh complete.

## 7. Data Flow and Provenance

The authorized source contract binds one explicitly selected local media path to a source digest, immutable locator, inventory record, authorization decision, run/attempt identity, and policy. Discovery authorization alone never authorizes decoding, thumbnails, embeddings, vector reads, or derived-cache reads; a separate effective processing `ALLOW` is required.

`index_inputs()` hashes the source, samples measured source timing, creates thumbnails, embeds images, and writes vectors, SQLite metadata, and a manifest. The manifest and every retrieval result carry generation ID, semantic-space ID, model/revision/weights/processor/preprocessing identity, source digest, sampling policy, invocation reference, and evidence state. Semantic timestamps remain typed candidate evidence only.

The existing `refinement_adapter.py` rehashes the source, validates the candidate, parses container timing, and converts semantic-window evidence into measured source PTS. It does not use nominal FPS for VFR conversion. Editorial planning remains downstream of a measured refinement ID and explicit decision. Source media remain immutable; no duplicate or match result deletes, rewrites, demotes, or scheduler-skips media.

## 8. Developer-Facing CLI/API

Restore the historical `persistent_local_index.cli` command family as the primary local developer surface:

```text
persistent-local-index index \
  --input <authorized-local-file> --index-root <local-root> \
  --model-root <absolute-root> --weights-sha256 <digest> \
  --model-identity google/siglip-base-patch16-224 \
  --model-revision <frozen-revision> --device cpu|mps

persistent-local-index query \
  --index-root <local-root> --query <text> --top-k <n> \
  --model-root <absolute-root> --weights-sha256 <digest> \
  --model-identity <id> --model-revision <revision> --device cpu|mps
```

The historical CLI uses `--input` for the index source; preserve that name in the first implementation rather than introducing a second synonym unless a later explicit CLI redesign justifies it. `--fake-embedder` remains test/development-only and must be visibly marked synthetic. A thin `vip-fvs run` real mode may later accept the same explicit model contract and call the library seam, but it must not duplicate model loading or infer configuration. CLI/API responses must expose source binding, invocation, generation/space IDs, asset digests, evidence class, and fail-closed reason where applicable.

## 9. Pilot Quality / Performance Evidence

Retain the historical seven-query set verbatim and version it with every report: two women taking a selfie in a mall; ballet students in a studio; dancers rehearsing before mirrors; a male instructor leading rehearsal; three women taking a selfie by a castle and fountain; a Gothic cathedral in a city square; and a ballet poster. Historical rough anchors and the prior 5 `STRONG` / 2 `USEFUL` / 0 `WEAK` / 0 `MISS` classification are prior evidence only, not a new run or model-selection benchmark.

For an explicitly authorized pilot, label each Top-5 result `STRONG`, `USEFUL`, `WEAK`, `MISS`, or `NOT_OBSERVED`; preserve best relevant rank, anchor-nearest rank when distinguishable, explanation, source identity, generation identity, semantic timestamp domain, and refinement outcome. Report counts and `(STRONG + USEFUL) / observed queries`, not precision/recall/mAP or exact-boundary accuracy. A pragmatic proceed signal is at least 5 of 7 actionable hits with no more than one miss and explanations for all non-strong results. Synthetic baseline output must be labelled `SYNTHETIC_PLUMBING_ONLY` and never compared numerically with real semantic quality.

Record cold model load, decode/sample, image embedding, query embedding, search, total wall time, total RTF, batch size, device, and cheaply observable CPU/MPS memory. These are diagnostic measurements; no Gate-2 infrastructure or production SLA is introduced.

## 10. Synthetic Acceptance Path

The always-executable path uses existing synthetic media/fixtures and fake embeddings. It must build a generation, query it, preserve model-space/generation identity, hand a candidate to the existing measured-refinement stub, require an explicit editorial decision, produce the existing local/synthetic edit plan and render/QC artifacts, and emit a receipt. It must verify fake mode is explicit, real mode cannot silently fall back, incompatible manifests are rejected, source binding is preserved, and semantic timestamps are not represented as edit boundaries.

Stubbed real-embedder tests exercise the same image/text callable seam, model-space digest binding, ordering/normalization, missing assets, device errors, and offline failure without loading a model or media.

## 11. Real Developer-Local Pilot Boundary

Real execution requires a fresh owner authorization naming the exact local source file(s), purpose, model root, runtime, output/index roots, and allowed processing stages. The pilot accepts only a single explicitly bound developer-local file at first; it revalidates path, source digest, authorization, and model/processor digests immediately before decode and again before publication. No archive/protected media, broad directory discovery, cloud/provider endpoint, model acquisition, production export, or durable scheduler is included.

If authorization is absent, the implementation stops after synthetic checks and reports the missing authorization. If assets are absent or mismatched, it reports `MODEL_ASSETS_NOT_OBSERVED` or a named digest failure. Future real-media authorization begins exactly at the first decode/thumbnail/embedding operation; discovery and inventory alone do not cross that boundary.

## 12. Implementation Units

1. **Restore real embedding seam.** Restore `embedding.py` and the minimal `cli.py` closure from the persistent-index lineage. Acceptance: historical tests collect and stubbed image/text paths pass without model assets.
2. **Local model/offline guard.** Implement absolute-root, digest, processor, revision, device, offline, and no-fallback checks. Acceptance: every missing/mismatched/remote-like input fails before model construction or publication.
3. **FVS real-retrieval wiring.** Construct the checked session and inject image/text closures plus `SemanticSpace` through `retrieval_adapter`. Acceptance: real configuration is explicit; fake mode remains unchanged; refinement/editorial stages are untouched.
4. **Generation/provenance tests.** Cover identity changes, manifest incompatibility, source binding, invocation references, and typed timestamp domains. Acceptance: incompatible generations cannot be opened or queried.
5. **Synthetic acceptance harness.** Exercise the full FVS receipt chain with stubs and negative authorization/offline cases. Acceptance: local synthetic run reaches verifier/QC/receipt with no real model/media requirement.
6. **Authorized pilot harness.** Add the single-file authorization gate, versioned seven-query report, labels, and revalidation. Acceptance: unauthorized or archive-like inputs stop before decode; authorized results retain evidence and provenance.
7. **Diagnostic report.** Emit quality and stage/resource evidence. Acceptance: reports preserve raw labels, ranks, timing, device, and non-claims without Gate-1/Gate-2 promotion.

## 13. Explicitly Deferred / Out of Scope

Provider or cloud fallback, generic provider registries, model downloads, archive/protected media, full-archive indexing, ASR, VDF, vector services, durable schedulers, custom UI, production export/render, AI QC, Gate-1 winner selection, Gate-2 scale infrastructure, held-out or multi-video quality benchmarking, exact frame/cut claims, and any canonical-main mutation are deferred. A separate process/CLI bridge is deferred until independent indexing, multiple clients, or isolation becomes an evidenced need.

## 14. Risks and Reconsideration Triggers

The default project runtime is incomplete; use the recorded runtime explicitly and report readiness rather than installing. Historical CPU adapter and MPS wrapper behavior could drift with package versions; preserve both contracts and record effective versions. Query anchors are known-scene observations and can overstate usefulness; retain raw labels and do not call the result generalization. Processor or padding drift can invalidate a generation; bind and hash the contract. Reconsider Architecture B only for a second materially different authorized representation. Reconsider C only for demonstrated process isolation, multiple clients, or long-running independent indexing.

## 15. Owner Review Gate

This design is ready for owner review. Owner approval of this written spec is required before invoking implementation planning. The next authorized step is to review this file and, if accepted, create a bounded implementation plan; no implementation, model execution, real-media pilot, Gate promotion, or dependency installation is authorized by this design alone.