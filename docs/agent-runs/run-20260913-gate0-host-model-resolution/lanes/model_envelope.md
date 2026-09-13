# Lane memo: semantic-model acceptance envelope

## Preflight tuple (recorded first)

`run_id=run-20260913-gate0-host-model-resolution`; `lane_id=model_envelope`;
`mode=REVIEW_ONLY`; `base_sha=ab0a1118ca0437bd09ff012f218e61e236f77d14`;
`write_scope=docs/agent-runs/run-20260913-gate0-host-model-resolution/lanes/model_envelope.md`;
`authority=docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md,
docs/architecture/CANONICAL_CONTRACTS.md,
docs/implementation-spec-v1.1.md,
docs/implementation-spec-v1.1.1-erratum.md,
config/gate0/default.json, schemas/gate0/run_manifest.json,
schemas/gate0/config.json, src/gate0/config.py`;
`prohibitions=no external research, no downloads, no installation, no model
load/inference, no media/protected corpus access, no provider/cloud calls`.

## Finding

`MODEL_SELECTION_REQUIRES_AUTHORIZED_EXTERNAL_RESEARCH`

This is a planning finding, not a model recommendation. The repository freezes
the shape of a semantic arm but deliberately does not nominate a model. The
canonical preflight confirms that the current config is placeholder-bound
(`model_identity=NOT_OBSERVED`, `weights_digest=null`, all-zero
`processor_digest`, `space_id=NOT_OBSERVED`, `dimension=0`) and that the only
checked-in dependency is `pytest==8.3.3`; it does not establish a compatible
embedding runtime or locally available weights. No concrete model can be
selected from repository evidence alone.

## Required model acceptance envelope

The eventual candidate must satisfy every item below. A candidate is not
accepted because it has a compatible API name or because it is known to be
multimodal; the exact local artifact, processor, runtime, and representation
configuration must be evidenced and frozen.

### Capability and modality

* It must be an offline, local text-to-image embedding model: the same declared
  representation space must encode sampled video frames and the unchanged text
  query. Text-only, image-only, generative-only, captioning-only, or
  provider/API-only models do not satisfy the semantic arm.
* It must expose a local image encoder and text/query encoder with compatible
  output space, and the adapter must produce finite vectors for both modalities.
* The adapter must implement the frozen sampled visual retrieval protocol: each
  selected frame is encoded; frame vectors are L2-normalized; vectors for a
  four-second half-open window are averaged in declared order and the window
  vector is L2-normalized; the unchanged query is encoded and normalized; exact
  local cosine scoring ranks candidates. Failed/non-finite/zero vectors remain
  visible status rows and are excluded from primary ranking.

### Identity, provenance, and license

* `model_identity` must be an immutable, non-placeholder identity (including
  upstream name and exact revision/version, or an equivalently content-addressed
  local identity).
* The complete weights artifact must be local and its SHA-256 digest must be
  recorded immutably (`weights_digest`), without copying weights into source,
  artifacts, logs, or the commit.
* The processor/preprocessor code/config/tokenizer/image transform identity
  must be frozen by `processor_digest`; its exact provenance and digest must be
  retained. Any preprocessing recipe not covered by that digest gets its own
  `preprocessing_digest`.
* License text, version, source, and applicability to the actual weights and
  processor must be retained as evidence. License compatibility is a
  prerequisite, not an inference from a model card or package name.

### Representation contract

* `space_id` must identify the complete compatible query/index encoding: model
  and weights (or resolution limit), processor/instructions, image and text
  preprocessing, pooling, quantization/runtime behavior, vector dimension,
  dtype, normalization, metric, and the configuration digest.
* `dimension` must be the positive, observed output length and match image and
  text outputs. It cannot remain the config placeholder `0`.
* The frozen config currently requires `dtype=float64`; model output may be
  converted only through a declared deterministic adapter, with the resulting
  representation and digest reflecting that conversion. The run-manifest
  representation schema permits `float32|float64`, but Gate-0 config's enum
  freezes the arm to float64, so a float32 candidate is not accepted unless a
  separately authorized contract revision changes that frozen setting.
* Normalization must be explicitly `l2` for the frame/window/query path, with
  cosine as the metric. Pooling must be explicitly recorded (the Gate-0 window
  operation is mean after frame normalization). No undocumented quantization,
  truncation, projection, or post-hoc dimension change is allowed.
* Image preprocessing must be fully specified and digest-bound: resize/crop or
  pad policy, color/channel order, pixel range/normalization, interpolation,
  image-size/resolution, batching/order, and handling of decoder output. Query
  encoding must preserve the supplied query text unchanged and bind tokenizer,
  templates/instructions, truncation/max length, Unicode handling, and batching
  behavior. It cannot consume labels, annotations, transcript, generated title,
  model descriptions, or metadata-floor tokens.

### Runtime, determinism, and platform

* Execution must be completely offline/local under the Gate-0 sandbox: no
  provider, registry, telemetry, network fallback, remote cache, or implicit
  download. `offline_only=true` and `provider_model_boundary=local_only` are
  frozen config invariants.
* The runtime and dependency lock must be complete and reproducible. Framework,
  tokenizer/processor, image/array libraries, BLAS/thread controls, and any
  native runtime needed by the adapter must be present in the frozen lock and
  runtime digest. The current lock does not establish this.
* Deterministic configuration must include fixed model/processor revisions,
  preprocessing, pooling, dtype/precision, normalization, thread count
  (`blas_thread_count=1`), batch/order rules, seeds where applicable, and
  cache policy (`cleared_between_replays`). Runtime/accelerator metadata must
  be recorded and digest-bound; changes create a new space/config identity or
  invalidate repeatability.
* The model/runtime must be compatible with the eligible Linux host and its
  literal `/usr/bin/python3.11` execution boundary. CPU-only execution is
  protocol-valid in principle; no accelerator is required by the frozen
  contract. Accelerator use is acceptable only if the resulting device,
  precision, kernels, runtime, and determinism are explicitly recorded and
  remain compatible with the frozen float64 representation/config. It is not a
  reason to silently change dtype or identity.

### Existing seam and output evidence

The implementation's concrete seam is the run-manifest `invocation` and
`representation` records. An invocation records requested/resolved model,
processor digest, runtime digest, provider status, and output reference. Each
representation records `space_id`, `representation_id`, revision/window and
sampling digest, model identity, processor/preprocessing digests, pooling,
dimension, dtype, normalization, metric, generation attempt, status, and (for
valid output) vector digest/encoding/length/accumulation order. Vector bytes are
bound as `float64_le_row_major` by the schema. The adapter must therefore emit
these records rather than an unproven opaque vector or an untyped model name.

## Media-free smoke acceptance

Smoke is a feasibility gate, not a quality benchmark and must precede any
held-out label access. After separate authorization, use only a tiny synthetic
or media-free input and an unchanged synthetic query. The smoke must establish:

1. model/weights/processor are found locally by immutable identity/digest;
2. the adapter starts under the literal Linux sandbox and `--clearenv`, with
   network namespace denial and the child-network sentinel passing;
3. no network/download/provider/cache fallback occurs;
4. image and text encoding succeed with the same positive dimension, finite
   values, declared dtype, and declared normalization;
5. preprocessing and query text are exactly the frozen, digest-bound forms;
6. frame normalization, mean window pooling, query normalization, cosine, and
   deterministic ordering produce valid seam records and vector digest;
7. a repeated smoke with unchanged inputs/config/runtime has the expected
   deterministic identity/output evidence, while any changed model,
   processor, runtime, or config starts a new identity or blocks; and
8. failures produce visible status/ledger rows, never cloud fallback or silent
   repair.

This smoke cannot prove retrieval quality, real decoder behavior, source-media
coverage, memory/performance sufficiency, or Gate-0 diagnostic thresholds.
Those remain empirical and/or require later authorization. Held-out labels,
protected media, and a scored experiment must remain inaccessible until all
model/host identity, policy, manifests, and configuration are frozen.

## What remains unresolved

The repository does not establish: a concrete model name/revision; local
weights; license applicability; processor/tokenizer implementation; image/text
preprocessing values; observed dimension; complete compatible framework/runtime;
weights/processor digests; CPU memory/latency; accelerator behavior; or
media-free smoke results. These are correctly `NOT_OBSERVED` or
`BLOCKED_PREREQUISITE`, not candidates for inference from documentation.

An authorized model-comparison task must answer, for each candidate:

* Does it truly provide local image and text embeddings in one compatible
  space, with what exact interfaces and output dimension?
* What exact immutable revision, weights files/digests, processor/tokenizer
  files/digests, and license terms apply, and may the project retain/use them?
* Which framework/native dependencies and Python 3.11.9-compatible versions
  are required, and can they be captured in `requirements/gate0.lock` without
  network at execution time?
* What exact image and query preprocessing, pooling, normalization, dtype, and
  precision behavior are needed to populate `space_id` and the representation
  fields?
* Is deterministic CPU execution valid and sufficiently resource-feasible on
  the eligible host; if an accelerator is used, does it preserve the frozen
  float64/determinism identity?
* Can the candidate pass the authorized media-free smoke inside the bwrap
  boundary with no network, and what memory/storage/timing observations result?

The future authorization should keep four boundaries separate: (1) public
web/model-license research only; (2) model acquisition/download into an
approved local location; (3) runtime/package installation or lock creation;
and (4) media-free smoke execution. None is granted by this review-only memo.

## Disposition

`MODEL_SELECTION_REQUIRES_AUTHORIZED_EXTERNAL_RESEARCH`; no concrete model is
recommended. Host provisioning should not precede coupled model/runtime
resolution, although an already-existing eligible Linux host may be inventoried
under a separate, narrowly scoped authorization. This lane made no network,
installation, download, inference, media access, or runtime execution.
