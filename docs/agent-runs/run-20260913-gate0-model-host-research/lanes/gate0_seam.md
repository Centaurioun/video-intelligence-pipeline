# Gate-0 seam review memo

## Preflight tuple

`run_id=run-20260913-gate0-model-host-research`; `lane_id=gate0_seam`;
`mode=REVIEW_ONLY`; `base_sha=283b003daf6c2e27931d4f957791f104026fa105`;
`write_scope=docs/agent-runs/run-20260913-gate0-model-host-research/lanes/gate0_seam.md`.
Reviewed the current Gate-0 contracts/specification, host/model decision record,
configuration, and run-manifest schemas. No external research, network call,
download, installation, model load/inference, host provisioning, or media access
was performed. No product code was changed.

## Finding

`MODEL_CANDIDATE_MUST_BIND_EXISTING_REPRESENTATION_SEAM`

The repository has a deliberately model-neutral implementation seam. The
checked-in configuration is still a placeholder (`model_identity=NOT_OBSERVED`,
`weights_digest=null`, `space_id=NOT_OBSERVED`, `dimension=0`, and an all-zero
processor digest). A candidate cannot be accepted from an API surface or a model
card alone: its local weights, processor/tokenizer, runtime, preprocessing, and
observed shared output dimension must be bound to the existing invocation and
representation records after separate acquisition/runtime/smoke authorizations.

## Exact integration constraints

1. **Single shared space.** The candidate must expose genuine local image and
   unchanged-text encoders whose outputs are in one compatible space. The adapter
   cannot use captions, generated text, metadata tokens, or a generative/chat
   endpoint as a substitute for text-to-image embeddings.

2. **Frozen output path.** Native float32 (or another finite fixed-width output)
   is acceptable only if the adapter deterministically converts it to the frozen
   Gate-0 representation: positive observed dimension, finite non-zero vectors,
   little-endian IEEE-754 float64 row-major bytes, frame L2 normalization, mean
   pooling over the declared target slots, window L2 normalization, and exact
   local cosine. This conversion is part of `space_id`, preprocessing/runtime
   identity, and vector digest; it must not be treated as an incidental cast.

3. **Manifest seam.** Each invocation must populate the schema's
   `requested_model`, `resolved_model`, `processor_digest`, `runtime_digest`,
   `provider_status`, and output reference. Each valid representation must bind
   `space_id`, model identity, processor and preprocessing digests, `pooling=mean`,
   positive `dimension`, `dtype=float64` for the frozen config, `normalization=l2`,
   `metric=cosine`, generation attempt, and `representation_status=VALID`, plus
   SHA-256 vector digest, `vector_encoding=float64_le_row_major`, vector length,
   and explicit accumulation order. Failed, zero, and non-finite outputs remain
   visible status rows and do not enter ranking.

4. **Preprocessing identity.** The processor digest must cover the exact local
   processor/tokenizer/config artifacts. A separate preprocessing digest must
   cover image resize/crop/pad, channel and color order, value range and
   normalization, interpolation, resolution, query tokenizer/template,
   truncation, Unicode and batching/order behavior. The unchanged query text is
   the only semantic text input; no label or transcript leakage is permitted.

5. **Determinism.** The complete framework/native dependency lock, model and
   processor revisions, model eval mode, device/precision, batch/order rules,
   BLAS/thread controls (`blas_thread_count=1`), cache clearing policy, and any
   seed/runtime controls must be frozen and digest-bound. Any accelerator,
   precision, or kernel change is a new representation/runtime identity rather
   than a silent optimization.

6. **Sandbox.** Runtime and all model assets must load under Linux with literal
   `/usr/bin/bwrap` and `/usr/bin/python3.11` reporting exactly 3.11.9,
   `--die-with-parent --unshare-net --clearenv`, fixed `PATH=/usr/bin:/bin`,
   read-only repository/input/runtime mounts, and only the declared writable run
   output. No implicit cache/registry fetch, telemetry, DNS/proxy, provider, or
   unsandboxed fallback is compatible. Model cache placement therefore needs to
   be an explicit read-only support mount and its files/digests must be recorded.

7. **No runtime assumption from current lock.** `requirements/gate0.lock` only
   establishes the currently checked-in test dependency (`pytest==8.3.3`); it is
   not evidence that PyTorch/Transformers/OpenCLIP/ONNX or native image/runtime
   dependencies are available. Research may identify a compatible dependency
   family, but exact package locking requires a later installation authorization.

8. **CPU is protocol-valid, not performance-certified.** The frozen contract
   does not require an accelerator. A CPU candidate can be protocol-valid if it
   satisfies the seam and sandbox, while indexing duration (<=4 hours), warm
   query p95 (<=5 seconds), peak RSS (<=80% installed RAM), and repeatability
   remain empirical. A GPU/accelerator may be used only with its device,
   precision, kernel/runtime and determinism recorded; it cannot relax the
   float64 representation or host boundary.

## Candidate fit risks for the research package

The research record should flag, rather than silently resolve, candidates with:

* a weights license different from the code/runtime license, unclear processor
  or tokenizer terms, non-commercial/acceptable-use clauses, or redistribution
  restrictions;
* mandatory remote/custom code, dynamic model downloads, telemetry, or cache
  behavior that cannot be disabled and frozen under the no-egress sandbox;
* opaque or revision-sensitive preprocessing, hidden prompts/templates, pooling
  or projection behavior, or no stable image/text dimension evidence;
* Python 3.11.9 or Linux x86_64/arm64 gaps, native wheels unavailable for the
  intended host, or an accelerator-only implementation;
* precision/device kernels that make repeated output nondeterministic or alter
  the declared representation identity;
* resource footprint that is documented only as a marketing claim or benchmark
  and cannot be classified as documented, evidence-based estimate, or
  `NOT_ESTABLISHED`.

## Decision boundary and smoke prerequisites

No candidate can move from research shortlist to Gate-0 execution merely because
its public documentation looks compatible. The next evidence sequence remains
separate: acquire the named immutable model/revision and preserve license,
processor, and weights digests; install and lock the runtime; then run an
authorized media-free synthetic image/text smoke inside the exact sandbox. The
smoke must prove equal positive image/text dimension, finite outputs,
preprocessing identity, no network/download/cache fallback, complete seam
records, and repeated deterministic output. Only afterward can corpus/policy,
labels, and a scored run be considered.

Current seam disposition: `GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`;
model selection remains `NOT_OBSERVED` in this review-only lane. This memo does
not recommend a model or host and does not alter the frozen protocol or Issue
#17 state.
