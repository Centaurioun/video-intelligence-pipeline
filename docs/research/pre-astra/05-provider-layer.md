# Provider Layer — Pre-Astra Research

**Status:** Phase 0.5 research only. This document is an architecture-audit input,
not an implementation specification, provider endorsement, or production approval.

**Scope:** Compare the possible roles of a local stack, DeepSeek, and Gemini while
keeping the choice reversible. Treat TwelveLabs separately as an optional
benchmark/fallback/enterprise candidate. Define the provider boundary, evidence
and provenance rules, modality differences, cache/cost/privacy controls, and a
runtime policy that can choose a provider without changing the canonical archive
model.

## 1. Evidence boundary

The repository contains useful design hypotheses, not a current provider
compatibility matrix.

| Evidence | What is actually established | What remains unverified |
|---|---|---|
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` §§1, 4, 7, 17–34, 51–55 | The report proposes local, DeepSeek, Gemini, and optional TwelveLabs roles; it separates semantic analysis from deterministic frame/PTS refinement and proposes a provider-independent segment record. | Current provider APIs, model names, quotas, pricing, native modality behavior, quality, retention, and performance. The report's cost tables are planning estimates, not quotations. |
| `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md` | Static inspection found a React/Vite snapshot that uploads a browser file through the Gemini Files API, polls processing, calls a hard-coded `gemini-2.5-flash`, and returns the first function call. It has no provider adapter, persistence, archive index, or deterministic refinement layer. | End-to-end upload/analysis behavior; no credentials were used. The note explicitly marks runtime behavior as `NOT_OBSERVED`. |
| `prototypes/google-video-analyzer/api.ts`, `functions.ts`, `modes.ts` | The source-level request is text plus a Gemini file URI and function declarations for timecodes, objects, or numeric values. The returned time strings are not demonstrated frame/PTS evidence. | Whether any current Gemini model, sampling mode, audio behavior, or function-call schema matches these assumptions. |
| `reference-pack/multi_modal_video_search/NOTES.md` | A reviewed sample separates visual, audio, and transcription vectors, fuses searches, and carries segment seconds. This is a useful concept for evaluation. | Its AWS/Bedrock/Marengo/MongoDB behavior and quality were not executed; its seconds are semantic boundaries, not frame evidence. |
| `reference-pack/videoduplicatefinder/NOTES.md` | VDF is a possible external dedupe/provenance boundary. Its observed partial offsets are approximate seconds, and its caches are not canonical archive identity. | Runtime scan accuracy, macOS behavior, and performance. It is not a semantic provider. |
| `reference-pack/twelve_labs_claude_plugin/NOTES.md` and `twelve_labs_content_recommendation/NOTES.md` | The plugin illustrates asynchronous task state; the recommendation sample illustrates why asset-level vectors do not solve clip retrieval. | Live TwelveLabs calls, current models, quotas, pricing, temporal accuracy, and retrieval quality. |

The report's references to `deepseek-v4-flash-vision-exp`, `deepseek-v4-flash`,
Gemini “3.8 Flash”, request/image limits, FPS behavior, and the dollar ranges in
its DeepSeek/Gemini tables are therefore **UNVERIFIED ASSUMPTIONS** here. The
only provider/model literal verified by local source inspection is
`gemini-2.5-flash` in the preserved prototype. It must not be generalized to a
future Gemini adapter.

## 2. Architectural position: a capability boundary, not a provider choice

The provider layer should answer a stable question:

> Given a source revision, an analysis window, a modality/sampling policy, and a
> validated output schema, can this provider produce a result with explicit
> evidence and provenance?

It should not expose provider-shaped objects to the archive database or editor.
The archive owns canonical source identity, duplicate mapping, semantic windows,
evidence classes, and deterministic refinement. A provider owns only its request
execution and provider-specific raw response.

The data flow should remain:

```text
source revision + runtime policy
        |
        v
provider-neutral request
        |
        +--> Local / sampled-frame path
        +--> DeepSeek / sampled-frame path
        +--> Gemini / native-file or sampled-frame path
        +--> optional TwelveLabs task/index path
        |
        v
validated provider-neutral response
        |
        +--> semantic candidate window / observations
        +--> evidence and provenance ledger
        +--> cache entry
        +--> deterministic frame/PTS refinement (separate stage)
```

The provider is never allowed to silently turn a semantic time into an edit
boundary. A model can propose `31.2–34.8 s`; only source inspection with
FFmpeg/ffprobe and PTS/timebase data can establish a deterministic edit range.
The report's `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, and
`EDITORIAL_INFERENCE` classes remain distinct:

- technical media facts and source PTS/frame data are `MEASURED` only when
  obtained deterministically;
- duplicate/derived-source relationships are `MATCHED`;
- model observations are `VISUALLY_OBSERVED` (or an explicitly named audio
  observation class if the canonical schema adds one);
- hook, highlight, crop, quality, and similar scores are
  `EDITORIAL_INFERENCE`.

No provider output may claim `MEASURED` merely because it returned a decimal
timestamp or a confident score.

## 3. Provider-neutral request contract

The following is a design contract, not code. Every provider adapter should
accept the same logical request. Provider-specific fields may be retained in a
quarantined `provider_options` map, but they must not be required by the core
archive or passed between providers as trusted instructions.

```json
{
  "contract_version": "provider-request/v1",
  "trace_id": "uuid",
  "request_id": "uuid",
  "operation": "embed | observe | transcribe | rerank | validate",
  "source": {
    "video_id": "VID_00042",
    "canonical_video_id": "VID_00042",
    "source_uri_ref": "opaque-local-reference",
    "source_revision": "sha256-or-provider-independent-revision",
    "capture_date": "ISO-8601-or-unknown",
    "provenance": "archive-ingest-record"
  },
  "window": {
    "start_sec": 31.2,
    "end_sec": 34.8,
    "precision": "semantic-window | measured-pts",
    "requested_by": "retrieval | human | prior-provider",
    "padding_sec": 1.0
  },
  "input": {
    "mode": "native-video | sampled-frames | extracted-audio | text-only",
    "frame_manifest_ref": "optional-manifest-id",
    "audio_manifest_ref": "optional-manifest-id",
    "transcript_ref": "optional-transcript-id",
    "media_policy": "local-only | approved-cloud-transfer"
  },
  "sampling": {
    "fps": 2.0,
    "frame_timestamps": "source-pts-when-available",
    "resolution": "declared-profile",
    "include_audio": true,
    "max_frames": 120
  },
  "task": {
    "query": "natural-language-task-or-null",
    "modalities": ["visual", "audio", "transcript"],
    "output_schema": "segment-observation/v1"
  },
  "policy": {
    "max_latency_ms": 30000,
    "max_cost_usd": 0.50,
    "allow_cloud": false,
    "allow_persistent_provider_cache": false,
    "require_evidence_manifest": true
  },
  "idempotency_key": "content-and-policy-derived-key"
}
```

Required validation before dispatch:

1. Resolve `source_revision` and retain the source path/reference without
   copying secrets or moving/deleting source media.
2. Confirm that the requested window is within known media bounds. If bounds
   are unknown, return `PARTIAL`/`NEEDS_INVENTORY`; never invent them.
3. Materialize a frame/audio manifest locally when the selected path requires
   one. The manifest must record each item’s source timestamp, PTS/timebase
   when available, hash, extraction tool/version, and decode status.
4. Check the privacy policy and budget before any cloud upload. “Cloud allowed”
   is not implied by a provider being configured.
5. Bind the request to a schema version, prompt/instruction revision, and
   idempotency key. A retry must not create a second durable task or duplicate
   cache entry.

The adapter should receive a scoped credential from the runtime boundary, never
from another provider or from user content. Provider keys must not be placed in
the request object, logs, repository, or browser bundle.

## 4. Provider-neutral response contract

Adapters should normalize successful, partial, and failed calls into one envelope.
The raw response may be stored separately under retention policy, but downstream
components consume only the validated normalized record.

```json
{
  "contract_version": "provider-response/v1",
  "trace_id": "uuid",
  "request_id": "uuid",
  "status": "SUCCESS | PARTIAL | FAILED | UNSUPPORTED | ESCALATED",
  "provider": {
    "family": "local | deepseek | gemini | twelvelabs",
    "adapter_version": "revision",
    "model_id": "declared-or-unknown",
    "model_revision": "declared-or-unknown",
    "capabilities_observed": ["visual", "audio", "native-video"],
    "capabilities_assumed": []
  },
  "input_provenance": {
    "source_revision": "sha256-or-revision",
    "window": {"start_sec": 31.2, "end_sec": 34.8},
    "input_mode": "sampled-frames",
    "frame_manifest_ref": "manifest-id-or-null",
    "audio_manifest_ref": "manifest-id-or-null",
    "transcript_ref": "transcript-id-or-null"
  },
  "segments": [
    {
      "segment_id": "SEG_001234",
      "semantic_window": {
        "start_sec": 31.2,
        "end_sec": 34.8,
        "precision": "semantic-window"
      },
      "observations": {
        "description": "...",
        "actions": ["..."],
        "subjects": ["..."],
        "transcript_excerpt": "..."
      },
      "evidence": [
        {
          "class": "VISUALLY_OBSERVED",
          "modality": "visual",
          "frame_manifest_indices": [0, 1, 2],
          "timestamps_sec": [31.0, 31.5, 32.0],
          "source_pts": [],
          "coverage": "declared-or-unknown"
        }
      ],
      "editorial": {
        "scores": {},
        "class": "EDITORIAL_INFERENCE"
      },
      "confidence": null,
      "warnings": []
    }
  ],
  "usage": {
    "input_tokens": null,
    "output_tokens": null,
    "media_seconds": null,
    "frames_sent": null,
    "estimated_cost_usd": null,
    "actual_cost_usd": null,
    "latency_ms": null
  },
  "cache": {
    "cache_key": "digest",
    "hit": false,
    "expires_at": null
  },
  "errors": [],
  "raw_response_ref": "retention-governed-reference-or-null"
}
```

The response must distinguish `capabilities_observed` from
`capabilities_assumed`. A provider documentation claim, report assertion, or
model-name convention is not runtime evidence. If the adapter cannot produce an
evidence manifest, the response must say so and downgrade the result rather
than silently filling `evidence_frames` from a guessed grid.

## 5. Native video versus sampled frames

These are different evidence paths, not interchangeable transport choices.

### Sampled-frame path

```text
source video -> deterministic FFmpeg extraction
             -> timestamp/PTS-bearing frame manifest
             -> frame-capable provider
```

Advantages:

- the system knows exactly which frames were sent;
- frame hashes and extraction settings can be audited and cached;
- the same manifest can be replayed across Local and DeepSeek;
- the provider cannot be credited for content outside the submitted sample.

Limitations:

- motion between samples can be missed;
- temporal continuity and audio/visual alignment must be reconstructed;
- frame count, image resolution, request limits, and tokenization affect cost;
- a model timestamp can still be only a semantic window, even when every input
  timestamp is known.

The report presents DeepSeek as an image-plus-text path with local FFmpeg
sampling and a separate transcript path. That is a **report assumption pending
runtime verification**, not a fixed adapter contract. If a current DeepSeek
endpoint supports another modality, the adapter must still disclose the actual
input mode and manifest.

### Native-video path

```text
source video -> provider file/object reference
             -> provider-side temporal/audio processing
             -> normalized result + declared sampling/coverage metadata
```

Potential advantages are fewer local transformations and a provider's ability to
model audio, visual content, and temporal context together. The trade-off is
that provider-side sampling, preprocessing, retention, and timing semantics may
be opaque. “Native video” does not mean frame-accurate and does not prove that
every frame was inspected.

The preserved prototype verifies a Gemini Files API upload/polling shape and a
hard-coded `gemini-2.5-flash` call. The v1.0 report's claims about a later
Gemini model, native audio, custom FPS, and video windows are **UNVERIFIED** in
this workspace. A future Gemini adapter may expose those capabilities only after
an isolated capability probe records the actual model, API revision, sampling
behavior, retention outcome, and usage.

### Required reconciliation

Both paths must return:

- the exact source revision and analysis window;
- `input_mode` and an input manifest or an explicit `provider-opaque` marker;
- sampling/coverage metadata when available;
- semantic timing with a precision label;
- a pointer to deterministic refinement, not a fabricated frame boundary.

The `frame_accurate` profile should therefore be a deterministic local/source
operation after provider analysis. It should not be implemented as a stronger
prompt to a native-video model.

## 6. Audio is an independent modality and evidence path

The provider contract must not infer audio availability from video availability.
Audio handling has three separable cases:

1. **Local extraction/transcription:** FFmpeg/ffprobe identifies audio tracks;
   a local ASR path (the report names Whisper/whisper.cpp) produces transcript
   segments with track, language, timing, and ASR provenance. Availability and
   accuracy still require benchmark evidence.
2. **Sampled visual provider plus external transcript:** the frame request is
   sent to Local or DeepSeek and transcript references are supplied as a
   separate bounded input. The visual provider must not claim it heard audio.
3. **Native audio/video provider:** a provider may jointly process the media,
   but the response must state whether audio was actually included and how the
   returned words/events were evidenced. The report's Gemini native-audio claim
   is not verified here.

Audio and visual vectors may be stored and searched independently or fused, as
the reviewed multimodal-search sample suggests. That is an evaluation question,
not permission to introduce three vector stores. The minimum response must keep
modality, source track, transcript/model revision, timing precision, and
confidence separate. An audio-derived transcript should not be mislabeled
`MEASURED`; until an explicit `AUDIO_OBSERVED` class is approved, preserve its
provider/ASR provenance and mark the evidence as an observation rather than a
technical fact.

## 7. Role comparison without a winner

The following is a capability hypothesis matrix. “Unknown” is intentional; it
means a benchmark or capability probe is required.

| Dimension | Local stack | DeepSeek path | Gemini path |
|---|---|---|---|
| Bulk archive inventory, hashing, FFprobe, PTS | Strong fit; deterministic tools remain local | Not a replacement | Not a replacement |
| Full-archive semantic indexing | Possible, but model/runtime throughput and quality are unknown | Possible through sampled frames, but upload/token cost and limits are unknown | Possible if native-file limits, cost, and retention pass policy; not yet verified |
| Frame evidence control | Highest when extraction is local | High for submitted frames; temporal recall depends on sampling | Depends on provider-side sampling; lower unless a manifest/coverage contract is returned |
| Native video | Model-specific and unverified | Report says no; verify endpoint before relying on it | Report says yes; only prototype upload shape and `gemini-2.5-flash` literal are verified |
| Audio | Local extraction/ASR path | Separate local ASR assumed by report; unverified | Report claims native audio; unverified in this workspace |
| Privacy | Can keep media local, subject to local runtime/log/cache controls | Sends sampled frames and prompt content if enabled | May send source video/file and audio if enabled; retention and residency require review |
| Marginal API cost | No new API fee under the report's “free” definition; compute/storage/energy remain | Report estimates low cost; current pricing and tokenization unverified | Report estimates low/medium cost; current pricing and tokenization unverified |
| Vendor lock-in | Lowest, but local models and runtimes still need version pinning | Adapter can be narrow if API remains compatible; compatibility is unverified | Prototype is tightly coupled; a server-side adapter would be required |
| Best research role | Core inventory, deterministic evidence, bulk retrieval candidate, fallback | Sampled-frame visual/text enrichment candidate | Native multimodal validation candidate if capability and privacy gates pass |
| Known risk | Local setup, thermal/throughput, model quality | Missing motion/audio context, experimental API assumptions, cloud transfer | Opaque sampling, cloud retention/cost, prototype credential exposure |

This table intentionally does not select a default winner. A provider is eligible
for a runtime profile only when it passes the profile's capability, privacy,
cost, quality, and failure-recovery gates.

### Optional TwelveLabs path

TwelveLabs should remain a separate adapter family, not a hidden fourth default.
The curated Claude plugin is useful evidence for explicit asynchronous task IDs,
polling, source/task association, and lightweight status state. The curated
recommendation sample is a caution: an asset-level fused vector with absent
timing payload cannot substantiate clip-level retrieval. The reviewed notes also
state that current provider behavior and quality were not executed.

Potential roles are:

- **Benchmark:** compare semantic retrieval against a fixed, documented corpus;
- **Difficult fallback:** a bounded post-retrieval query when local/cloud
  candidates are inconclusive, subject to privacy and cost approval;
- **Future enterprise option:** only if deployment, retention, pricing, and
  provenance requirements are separately accepted.

It is not approved as core ingestion, canonical identity, frame refinement, or
an implicit source of frame-accurate timestamps. The adapter would still have to
return the same request/response envelope, source revision, semantic-window
precision, model/prompt revision, and task lifecycle. Provider model, quota,
segment/embedding semantics, prices, and current SDK compatibility are
**NOT_OBSERVED** here.

## 8. Cheap bulk and expensive enrichment

The pipeline should spend the cheapest trustworthy computation on the widest
surface, then spend more only where uncertainty or value warrants it:

```text
inventory + hash + deterministic media facts
        -> dedupe/provenance match
        -> cheap local segment/candidate index
        -> text/image/video/transcript retrieval
        -> top-K candidate windows
        -> optional sampled-frame or native-video enrichment
        -> contradiction/quality check
        -> deterministic source-frame refinement
```

The report's “Archive Fast”, “Semantic Detailed”, “Candidate Refine”, and
“Frame Accurate” profiles are a useful reversible vocabulary. They should map to
capabilities, not provider names:

| Profile | Required result | Candidate provider classes | Hard boundary |
|---|---|---|---|
| `archive_fast` | inventory, dedupe, embeddings/transcript references, low-cost candidates | Local first; other providers only if policy permits | No editorial claim or frame-accurate cut |
| `semantic_detailed` | structured observations and modality-specific evidence | Local, sampled-frame cloud, or native-video cloud | Evidence and coverage must be explicit |
| `candidate_refine` | higher-sampling analysis of a bounded window, contradiction checks, editorial inference | Local dense frames, DeepSeek sampled frames, Gemini native/sampled video, optional TwelveLabs | Still semantic timing until deterministic refinement |
| `frame_accurate` | source-frame/PTS in/out and decode/QC record | Deterministic local media tools | No generative timestamp guessing |

Cloud enrichment should be triggered by a policy signal, not by the mere
presence of an API key. Examples include top-K retrieval, low confidence,
contradictory modality results, a user-requested detailed review, or an
out-of-distribution case. The policy should also support a local-only mode that
never uploads media.

## 9. Cost, privacy, and cache controls

### Cost

Before dispatch, estimate cost from actual input mode, media duration, frame
count, resolution/profile, output schema, and current provider quote/configuration.
Record estimate and actual usage in the response envelope. Enforce a hard
per-request and per-run ceiling; if the estimate is unavailable or exceeds the
ceiling, return `ESCALATED`/`NEEDS_APPROVAL` rather than uploading. A cache hit
must record the original usage and cache provenance; it must not be reported as a
new provider call.

The report's 400-hour DeepSeek and Gemini dollar ranges are useful sensitivity
examples only. They rely on unverified model/token/pricing assumptions and must
not become a budget, SLA, or architecture decision.

### Privacy and security

- `local-only` means no media, frames, transcript, prompt containing sensitive
  content, or raw provider response leaves the approved local boundary.
- `approved-cloud-transfer` must name the allowed provider family, data class,
  retention limit, region/tenant policy if applicable, and user/owner consent
  state. Absence of this record is denial.
- Credentials belong to a server-side scoped runtime boundary. The preserved
  prototype's Vite client injection of `GEMINI_API_KEY` is a verified security
  issue, not a pattern to reuse.
- Logs contain trace/request IDs, hashes, counts, status, and error classes;
  they must not contain keys, full frames, raw video, or unbounded prompts.
- Source media is preserved. Provider cleanup or temporary-upload deletion must
  never delete the archive master or silently break its provenance.

### Cache

A normalized result can be reused only when its cache key binds at least:

```text
source revision/hash
+ canonical segment/window and input mode
+ frame/audio/transcript manifest digests
+ provider family + model/revision
+ prompt/instruction revision
+ output schema revision
+ sampling/resolution/audio settings
+ policy/consent scope
```

Provider result cache, extracted-media cache, embedding cache, and canonical
archive state are different stores with different retention and invalidation
rules. A path/size/mtime cache alone is insufficient as canonical provenance;
the VDF notes explicitly flag that limitation. Cache hits must preserve the
original evidence and provenance, not merely return a stale description. On
source revision change, schema/prompt change, model change, or policy change,
invalidate or version the result. Raw cloud responses should be opt-in,
encrypted/permissioned, and retention-bounded.

## 10. Runtime provider policy

Runtime configuration should select a profile and constraints, then resolve a
provider by capability and policy. It should not hard-code a provider in the
archive schema or let untrusted user text choose an arbitrary model/endpoint.

Illustrative policy (not a frozen config format):

```json
{
  "profile": "candidate_refine",
  "allowed_provider_families": ["local", "deepseek", "gemini"],
  "allow_twelvelabs": false,
  "media_policy": "local-only",
  "required_modalities": ["visual"],
  "preferred_input_modes": ["sampled-frames"],
  "max_cost_usd": 0,
  "max_latency_ms": 60000,
  "min_evidence_coverage": "declared",
  "fallback": ["local-dense-frames", "degraded-semantic-window", "human"]
}
```

The resolver should:

1. filter by allowed modality/input mode and privacy;
2. reject providers without a current capability probe or approved model
   revision;
3. compare estimated cost/latency against the budget;
4. select the configured priority or return an explicit no-provider result;
5. retry only idempotent work with bounded backoff and a circuit breaker;
6. fall back to a narrower local operation or a degraded structured response;
7. escalate when required context/evidence cannot be preserved.

Fallback must not silently change the claim. For example, a native-video result
that fails over to 0.5 FPS frames must be marked sampled-frame with its manifest
and lower coverage; it must not retain a native-video evidence label. A provider
timeout must produce a traceable `PARTIAL`/`FAILED` record, not an empty success.

Every call should emit a structured trace with `trace_id`, provider/adapter/model
revision, input and output hashes, manifest references, latency, usage/cost,
status, retry count, cache status, and errors. This is required to distinguish a
provider failure from a contract-normalization or downstream refinement failure.

## 11. Evaluation gates before provider selection

No provider choice should be frozen from the report's prose or a single demo.
The same consented, representative archive slice should exercise every eligible
path, with at least 20 labeled cases per changed provider/adapter before a PoC
promotion. The gate should include:

- semantic retrieval Recall@K/precision or MRR for text, image, video, and
  transcript queries where applicable;
- observation/schema validity and contradiction rate;
- evidence-frame coverage and manifest reproducibility for sampled inputs;
- semantic-window temporal overlap (tIoU or an equivalent annotation metric),
  explicitly separate from source-frame/PTS refinement accuracy;
- audio/transcript recall on clips with speech and clips without speech;
- cost per analyzed minute, cache-hit rate, throughput, and p95 latency;
- privacy-policy compliance and absence of secret/raw-media leakage;
- timeout, partial-result, malformed-output, retry, budget-trip, and fallback
  behavior;
- human usefulness for candidate selection, not only model self-confidence.

Record a baseline and require a new adapter/model to meet or exceed it on the
full regression set. A provider may be retained as a benchmark even when it
fails production eligibility; that preserves reversibility and avoids turning a
quality comparison into an accidental dependency.

## 12. Decisions to freeze versus keep reversible

Freeze before implementation:

- provider-neutral request/response and evidence-class contracts;
- source identity/revision and cache-key requirements;
- semantic-window versus deterministic-frame precision labels;
- cloud-transfer consent, credential boundary, cost ceiling, and retention
  policy;
- trace fields, status values, retry/circuit-breaker rules, and fallback
  semantics;
- the benchmark corpus, acceptance gates, and regression procedure.

Keep reversible:

- Local model family and quantization/runtime;
- DeepSeek/Gemini model IDs, API versions, FPS, resolution, and quotas;
- whether native video or sampled frames wins a profile;
- independent versus fused modality vectors;
- vector database, queue, UI, and CLI implementation;
- TwelveLabs adapter status and any enterprise/private deployment;
- numerical ranking weights and editorial scoring heuristics.

## 13. What this research does not authorize

This document does not authorize production adapters, provider API calls,
credentials, media downloads, model downloads, archive schema migrations,
database/vector-store deployment, or a Gemini prototype refactor. It also does
not approve a Local, DeepSeek, Gemini, or TwelveLabs winner. Those actions belong
after the architecture audit, capability probes, consent/security review, and
evaluation gates above.
