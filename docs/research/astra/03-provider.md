# Astra reviewer 03 — Retrieval, capability and vector boundaries

Review date: 2026-09-12. Baseline HEAD inspected: `803628d4f3ebf4ce89a2b2828c494a211314e019`.
This is an independent architecture recommendation to the lead; no production
code, model execution, upload, paid request or retrieval benchmark was performed.

## Evidence and challenged assumptions

The v1.0 report §§4, 9–14, 17–30, 34–35 and 51–55 couples provider families to
roles, dimensions to an implied shared schema, and cloud providers to economic
tiers. Preserve the retrieval user problem; reject those implied equivalences.
Phase-0.5 synthesis §§5–12 and cross-critique
`docs/research/pre-astra/cross-critiques/02-retrieval-provider.md` identify the
missing vector result contract and inconsistent space identities. Its global
cross-critique and adversarial memo support separating the first experiment.

Curated evidence inspected before any external-source consideration:

- `reference-pack/multi_modal_video_search/NOTES.md`, pinned source
  `9f6dc2edf20e11f40486b31b89aefe83778a633f`: separate modality collections and
  retrieval fusion; a cloud sample, not proof of fusion benefit.
- `reference-pack/twelve_labs_content_recommendation/NOTES.md`, pinned source
  `3747cf1e88f153a0a80ce534e9a37e13435ab85a`: asset embeddings, placeholder
  timing, dimension checks and destructive collection-recreation counterexample.

No external repository needed reopening. Static curated claims retain their
recorded provenance; quality, runtime and cost remain `NOT_OBSERVED`.

## Targeted current public verification

`VERIFIED_CURRENT` below means the public primary documentation was actually
opened on 2026-09-12; it does not mean successful authenticated execution.

| ID | State | Observed current claim and primary source | Architecture consequence |
| --- | --- | --- | --- |
| P-C1 | `VERIFIED_CURRENT` | [Gemini video documentation](https://ai.google.dev/gemini-api/docs/video-understanding) documents video file input with audio/visual processing. Current examples use `gemini-3.8-flash` and the Interactions API. | Native video is an input transport/capability, not proof of exhaustive observation or measured timing. API surface/version belongs in the descriptor. |
| P-C2 | `VERIFIED_CURRENT` | The same guide documents static default sampling at 1 FPS and a distinct agentic mode; custom FPS and clipping configuration apply only to static mode. | Record requested processing mode, sampling and clipping, plus observed processing traces when returned. Do not claim exact observed frames from the requested FPS alone. |
| P-C3 | `VERIFIED_CURRENT` | [DeepSeek's current change log](https://api-docs.deepseek.com/updates/) says DeepSeek-V4.1-Flash has native multimodal visual understanding, is called with `deepseek-flash`, and that the previous V4 Flash and V4 Flash Vision Exp models are retired; `deepseek-v4-flash-vision-exp` is temporarily routed to V4.1-Flash for compatibility. | Keep requested model name, resolved backend identity, and input modality as separate provenance fields. The legacy identifier is not evidence that the retired model weights are active. |
| P-C4 | `VERIFIED_CURRENT` | The current DeepSeek documentation exposes a native multimodal V4.1-Flash capability and a compatibility route for the legacy vision identifier. The exact response-side model resolution, account eligibility, and any audio/video input limits remain unobserved here. | Separate model-name compatibility from capability and runtime validation. A sampled-frame workflow may still use local frame extraction, but native-video/audio support cannot be inferred beyond the documented capability boundary. |
| P-C5 | `UNVERIFIED_CURRENT` | Provider availability for this account; exact backend resolution returned for a request; SDK compatibility; retention behavior; real quality/cost/limits; and any capability not stated in current primary documentation. | Future dispatch requires current capability evidence and smoke validation. Do not infer capabilities from silence or absence. |
| P-C6 | `UNVERIFIED_CURRENT` | Qwen checkpoint availability, local runtime suitability, dimension, speed and report's default sampling. Pricing and TwelveLabs runtime comparisons were outside this targeted check. | No named checkpoint, accelerator, price tier or provider winner is frozen. |

Request-size constants and other provider limits are deliberately not architecture
decisions; resolve the chosen endpoint's current limits during later adapter
validation. No SDK deprecation is asserted from example differences alone.

## Proposed decisions

| ID | Decision/state | Basis; rejected alternative | Reversibility, reconsideration trigger, downstream effect |
| --- | --- | --- | --- |
| P-01 | Capability contracts independent of provider family — `FROZEN_NOW` | P-C1–P-C4 and retrieval cross-critique; reject one universal Analyzer response pretending every model embeds/transcribes/observes. | Invariant survives providers; extend with versioned new operations. Spec may define tagged contracts, never infer capabilities from family name. |
| P-02 | One local text-to-visual-window retrieval arm for Gate 0 — `FROZEN_NOW` scope; checkpoint/runtime — `REVERSIBLE` | No observed model winner; reject cloud enrichment, ASR, image/video queries and fusion as initial dependencies. | Freeze one arm/config before scoring; unsuitable local runtime causes an explicit failed feasibility result, not silent cloud fallback. Gate 1 may add modalities after validity/promotion review. |
| P-03 | Exact local scoring over persisted vectors for Gate 0 — `REVERSIBLE` | Small diagnostic corpus; cloud vector samples do not justify operations. Reject immediate ANN/database dependency. | Implementation spec selects a simple file format and model-compatible metric per arm manifest. Measured latency/memory/build limits at Gate 1/2 justify comparing a vector DB. |
| P-04 | Immutable representation specification plus rebuildable index projection — `FROZEN_NOW` | Same dimension does not establish compatibility; reject mixed-space search and destructive in-place reindex. | New model/processor/quantization/pooling/normalization/metric means new space; changed window/sampling manifest means new representation identity. Build side by side and promote atomically only after manifest coverage/integrity and benchmark checks. |
| P-05 | Fusion and modality routing — `DEFERRED_TO_GATE` Gate 1 | Separate vectors, fused vectors, RRF and weighted routing are competing hypotheses. | Compare against frozen single-arm baseline under common queries/gold/policy; reject weights or RRF as default architecture. Retain individual modality lineage even for a provider-fused representation. |
| P-06 | Cloud analysis benchmark arms — `DEFERRED_TO_GATE` Gate 1 | Current docs support different input/output capabilities, not equal retrieval services. Reject fixed cheap-DeepSeek/premium-Gemini hierarchy. | Admit only policy-authorized capabilities with defined task outputs, failures, model resolution and measured resources. TwelveLabs remains `OPTIONAL`, never ground truth. |
| P-07 | Browser provider dispatch and automatic cloud fallback — `REJECTED_FOR_NOW` | Fail-closed policy requirement and prototype static coupling. | No reconsideration of browser secrets. A later explicit policy-authorized server/local dispatch may be designed; local failure alone grants no egress. |

Gate-0 specificity should freeze the experimental window/sampling profile, not
assert it is the best architecture. A text-to-frame encoder with declared pooling
can satisfy the arm; call it sampled visual retrieval, not native video or motion
understanding. Sampling failures remain visible in action-query performance.

## Minimal conceptual capability contract

Descriptor: immutable `capability_revision`, provider family, deployment/trust
boundary, operation, allowed input/output modalities, input mode (`native_video`,
`sampled_frames`, `audio`, `transcript`, `text` as applicable), model requested,
model resolved or `NOT_OBSERVED`, API/runtime revision, config digest, supported
query/index modality pairs, output type and timing semantics, observed limits,
documentation date/status, and validation evidence. Family values describe
ownership, not ability: Local/DeepSeek/Gemini/TwelveLabs can have disjoint sets.

Request: operation-specific input identities, source revisions, artifact and
window IDs, prompt/config revision, requested coverage, immutable policy decision
reference, egress manifest digest, request budget, attempt/run reference.
Validation occurs before dispatch, including policy expiry and exact artifacts.

Response variants (not a fake common payload):

- Embedding: vector or governed artifact reference, representation/space IDs,
  dimension/dtype/serialization, metric/normalization, input identity and coverage.
- Observation: assertion references with evidence modality and supplied-input
  references; semantic interval if produced; no implied embedding membership.
- Transcription: text spans, language, ASR provenance and typed timing; no visual
  evidence claim and no deterministic transcript truth inferred from JSON shape.
- Rerank: candidate IDs, ranks/scores, algorithm/config and input result revision;
  does not rewrite assertions or turn similarity into probability.

Common envelope: request/attempt reference, raw response artifact reference or
policy-governed absence reason, provider request/finish status, consumed input
coverage, per-item omissions/errors, requested/resolved model, measured wall
time and resource/usage observations. Unavailable cost remains `NOT_OBSERVED`;
API usage zero for local does not imply zero machine cost.

Provider `PARTIAL` is only provider status. A stage may retain validated partial
outputs, but missing items persist in coverage and failure ledgers. Neither
assertion truth nor benchmark success inherits provider status. Cloud model
resolution limits prevent claiming an exactly pinned repeat when the provider
does not expose a stronger immutable revision; useful observations may still be
retained if that provenance limit is stated explicitly.

## Space, representation and index joins

`space_id` identifies the immutable compatibility manifest: model/weights revision
or resolution limit, paired query/index encoders and instructions, preprocessing,
pooling, runtime/quantization behavior, dimension/dtype/normalization/metric.
Dimensions alone never authorize comparison. A provider claiming compatibility
must supply evidence or remain a separate space.

`representation_id` joins source revision + window manifest revision + sampled
artifact manifest + space + successful generation attempt/output digest.
Queries get their own identity and compatible query representation. An index
build lists exact representation membership, algorithm/config and build digest.
Changing segmentation does not alter source identity; changing window sampling
invalidates corresponding representations even when the abstract space persists.

Raw vector artifacts are derived run evidence; index structures are disposable
projections. Preserve lineage and rebuild recipes under retention policy. A
ranking run fixes index build, query representation, filters, candidate eligibility,
score direction and tie-break rule. No UI/provider/vector point ID becomes source
identity. Policy revocation blocks access/dispatch even if a cached vector remains.

## Reviewer verdict and challenge for the lead

`READY` to draft a bounded Gate-0 specification once these joins are reconciled
with the canonical contract. Runtime/model fitness is deferred evidence, not a
reason to smuggle cloud fallback into Gate 0. The lead should test whether its
chosen primary query family actually supports visual-only retrieval and report
out-of-scope audio/editorial/provenance tasks separately. Do not describe a
whole future multimodal product as validated by a visual diagnostic.
