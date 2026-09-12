# Pre-Astra Adversarial Critic

**Date:** 2026-09-12
**Scope:** adversarial review of the whole v1.0 concept, not a provider or
technology recommendation
**Disposition:** **NOT APPROVED — NEEDS WORK**
**Review mode:** Phase 0.5 research only; no production implementation is
authorized by this document.

## Executive judgment

The v1.0 report has a plausible user problem inside it—finding usable moments
in a large archive—but it has not demonstrated that this is the only problem,
that semantic retrieval is the bottleneck, or that the proposed local-first
pipeline is the smallest way to test either claim. The report turns one
unvalidated retrieval hypothesis into a nine-phase system containing inventory,
dedupe, provenance, adaptive segmentation, multimodal embeddings, a vector
database, transcription, local VLM enrichment, two cloud providers, an
optional third provider, reranking, edit planning, frame refinement, OTIO,
Premiere, rendering, QC, a UI, and orchestration.

That is a product programme, not a PoC. It creates many ways to produce a
convincing-looking demo while never proving that a user can reliably retrieve a
known moment from the actual archive. The current evidence supports only this
much:

> A small, local, provenance-preserving retrieval experiment is worth testing.
>
> The multi-provider archive-to-reel system is not yet justified.

The proposed “LOCAL CORE + DEEPSEEK BULK ENRICHMENT + GEMINI VALIDATION”
strategy must therefore be treated as a hypothesis, not a target architecture.
The “TwelveLabs quality” comparison is also an aspiration, not a measured
baseline. No provider, model, vector store, segment policy, cloud workflow,
render path, or UI should be frozen before the smallest retrieval experiment
has produced reproducible evidence.

## Evidence boundary and source anchors

Evidence labels used below are deliberately strict:

- **OBSERVED** — directly visible in a committed file or pinned source note.
- **INFERENCE** — a reasoned implication of observed facts; not a measurement.
- **UNVERIFIED** — asserted, proposed, or dependent on runtime/external state
  that was not executed or independently checked in this workspace.
- **RECOMMENDATION** — the adversarial disposition proposed by this review.

Primary anchors:

| Anchor | Identity and use |
|---|---|
| v1.0 report | `Video_Intelligence_Pipeline_Raporu_v1.0.md`; authoritative SHA-256 `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af` as recorded in `docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256`. Sections cited as `§n`. |
| Audit brief | `docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md`; repository blob `16a0ebe99a1355272259f71fb368514fb629dae1`. It explicitly requires challenging the report and defining the smallest defensible PoC. |
| Evidence-pack policy | `reference-pack/README.md`; repository blob `f705509d8715d7cb869d203d67e0d6fb9074dbc2`. The pack is evidence, not a vendored dependency or architecture endorsement. |
| Phase-0 boundary | `README.md`, `docs/implementation-spec-v1.1.md`, and `docs/audits/PHASE_0_REQUIREMENT_TRACEABILITY.md`. The implementation specification remains `PENDING ARCHITECTURE AUDIT`. |
| Workspace revision | Repository `HEAD` at review start: `7ccc7cd4523deea5247db2d2fa97cd4c707e1d95`. |

Important external-source anchors used only through the curated notes:

- VDF notes at `reference-pack/videoduplicatefinder/NOTES.md`, analyzed
  commit `657605427548d37f4b49402cd57b152588671c0a`.
- Video-to-reel notes at `reference-pack/video2reel/NOTES.md`, analyzed commit
  `08ec16911dae1d1b2986c82c96b2cb64a20e677a`.
- Indexing tooling notes at `reference-pack/indexing_tooling/NOTES.md`, analyzed
  commit `9bff310264ebd466c99a569cba9d111c570de003`.
- SAGE notes at `reference-pack/sage/NOTES.md`, analyzed commit
  `fe6facc507fb7b65e806adc45224b971aca3fc1e`.
- Multimodal-search notes at `reference-pack/multi_modal_video_search/NOTES.md`,
  analyzed commit `9f6dc2edf20e11f40486b31b89aefe83778a633f`.
- Embedding-evaluation notes at
  `reference-pack/video_embeddings_evaluation_framework/NOTES.md`, analyzed
  commit `4efffd37bee3ba8ee75b98cd3409108570027c46`.
- Google prototype note at
  `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md`, preserved by
  repository commit `d284c500fb4ff5359d993d718e167c57b37fcd28`.

The curated notes repeatedly mark live provider behavior, accuracy, timing,
performance, and deployment security as **NOT_OBSERVED**. This review does not
promote those unknowns into facts.

## What is actually observed

| Claim or condition | Evidence | Class | Adversarial consequence |
|---|---|---|---|
| The report spans retrieval, dedupe, editing, export, rendering, and QC. | Report `§1`, `§39–44`, `§46–50`, `§66–73`. | **OBSERVED** | The stated scope is too broad for a first validation cycle. |
| The report proposes local embeddings, Qdrant/LanceDB, Whisper, local VLM, DeepSeek, Gemini, TwelveLabs fallback, and a Google Analyzer UI. | Report `§8–14`, `§17–32`, `§51–55`, `§65`, `§73`. | **OBSERVED** | “Provider-independent” does not mean “dependency-light”; the proposed surface is already large. |
| No production pipeline, provider adapter, database, search engine, editor, scheduler, or UI is implemented in Phase 0. | `README.md`; `docs/implementation-spec-v1.1.md`. | **OBSERVED** | There is no runtime evidence from this workspace to justify a production sequence. |
| The report's Qwen, DeepSeek, Gemini, pricing, FPS, token, and quality assumptions were not benchmarked here. | Report `§9`, `§17–30`, `§51`; phase audit ledger; reference notes' `NOT_OBSERVED` states. | **UNVERIFIED** | These assumptions cannot be used to freeze providers or budgets. |
| VDF is external CLI evidence, not a semantic retrieval system; its partial offsets are approximate and its group IDs are not proven canonical IDs. | `reference-pack/videoduplicatefinder/NOTES.md` at `6576054…710c`. | **OBSERVED** | “VDF → canonical archive” is a policy decision still requiring human review and a benchmark. |
| The Google prototype uploads from the browser and injects `GEMINI_API_KEY` into the client bundle. | `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md`; `api.ts`, `vite.config.ts` in the same snapshot. | **OBSERVED** | The UI can be a concept source only; retaining it is not a backend architecture. |
| The reference projects are static demonstrations with provider coupling, omitted runtime data, and several unobserved claims. | `reference-pack/*/NOTES.md`; `reference-pack/README.md`. | **OBSERVED** | Examples show interfaces and failure modes, not production readiness or quality. |
| The Phase-0 report was refined through six cycles. | `docs/audits/PHASE_0_SIX_CYCLE_LEDGER.md`. | **OBSERVED** | Process completeness does not substitute for live retrieval, timing, cost, or user-value evidence. |

## Adversarial findings

### 1. The product problem is not yet isolated

**Observed:** The report says the “real target” is finding a two-to-five-second
moment (`§2`), but its requested examples span natural-language retrieval,
transcript search, duplicate-origin recovery, vertical-crop suitability, hook
scoring, complete Reel planning, Premiere export, and render-time AI QC (`§2`,
`§37–44`, `§57–60`).

**Inference:** These are different jobs with different ground truth and failure
costs. “Find the moment” can be evaluated as ranked retrieval. “Find the
original source” is provenance/duplicate mapping. “Make a Reel” is editorial
selection, temporal refinement, crop planning, rendering, and human approval.
One architecture and one score cannot establish success for all of them.

**Recommendation:** Define one first user journey: *given a known query and a
local archive slice, return ranked source windows that a human can verify*. Do
not call editing, automatic Reel generation, or QC part of the first product
until retrieval value is established. If this journey does not save a real
editor meaningful time, stop rather than adding providers.

### 2. The proposed “PoC” is overengineered before the hypothesis is tested

**Observed:** The roadmap has Phase 1 through Phase 8 (`§72`), while the
nominal workflow includes ffprobe, VDF, adaptive segmentation, embeddings,
vector storage, transcription, VLM enrichment, reranking, edit planning,
frame refinement, OTIO, FFmpeg, Premiere, rendering, and an AI QC loop
(`§14`, `§39–44`, `§73`).

**Inference:** Each layer can fail independently and can mask the cause of a
bad result. A low Recall@10 result could be caused by segmentation, sampling,
embedding quality, query decomposition, vector normalization, filtering,
duplicate handling, or reranking. Building all layers before a baseline makes
the experiment non-diagnostic.

**Recommendation:** Start with a read-only inventory, source hashes, one
fixed-window retrieval experiment, one local index implementation, and a
reviewable ranked-result file. Defer every generative and editing layer. A
small brute-force index is sufficient for a first slice; a vector service is a
scaling decision, not a premise.

### 3. The report chooses models and providers before measuring the workload

**Observed:** The report proposes Qwen3-VL-Embedding 2B/8B, a DeepSeek Vision
path, Gemini 3.8 Flash, and optional TwelveLabs roles (`§9`, `§17–30`,
`§51–55`). It gives numerical cost ranges and says the local index should
approach TwelveLabs quality (`§1`, `§21–30`, `§53`).

**Unverified:** No target Mac/hardware profile, model installation, throughput,
memory use, thermal behavior, embedding quality, query latency, or cloud
request has been measured. The report's reference pack explicitly records
provider runtime, benchmark, and timing claims as `NOT_OBSERVED`.

**Inference:** Provider names have become architectural roles by assertion.
This creates lock-in even if the storage model is nominally provider-neutral:
embedding dimensions, tokenizer behavior, modality support, rate limits,
model revisions, and evidence semantics leak into index and evaluation design.

**Recommendation:** Freeze only a provider adapter *shape* after a minimal
experiment. Keep model/provider, dimensions, similarity metric, segment size,
sampling rate, and reranking strategy reversible. Compare at most one local
candidate and one optional cloud candidate after a frozen corpus and query
set exist; do not compare three providers over a moving dataset.

### 4. “Provider-independent” is contradicted by the proposed contracts

**Observed:** The report's canonical JSON includes `embedding_id`, `provider`,
`evidence_frames`, `start_sec`/`end_sec`, model-derived semantic fields, and
editorial scores (`§34`). The suggested architecture names Qdrant/LanceDB,
Whisper, Qwen, DeepSeek, Gemini, TwelveLabs, Google Drive, OTIO, and Premiere
(`§8–14`, `§31–50`).

**Inference:** The schema preserves provider-shaped output rather than a truly
minimal observation contract. A single `embedding_id` also hides whether
visual, audio, transcript, or fused vectors produced the result. A numeric
`start_sec`/`end_sec` pair is not portable provenance across VFR media, proxy
transcodes, provider segments, or source revisions.

**Recommendation:** For the first PoC, persist only: immutable source
identity, source revision/hash, an explicit window-definition digest, measured
media facts, query/run/model provenance, candidate range with an evidence
class, and a human relevance label. Store embeddings as disposable derived
artifacts keyed by those facts. Do not freeze the full segment JSON until the
retrieval and timing experiments expose which fields are actually needed.

### 5. Canonicalization and dedupe are irreversible policy decisions disguised as tooling

**Observed:** The report puts VDF before “canonical archive” and proposes
duplicate, altered-copy, partial-copy, and canonical mappings (`§8.3`,
`§14`, `§73`). VDF's curated note says offsets are approximate/rounded-second
evidence, group IDs are generated during matching rather than proven stable
identifiers, and automatic canonicalization/deletion is not approved.

**Inference:** If the first index is built on unreviewed canonical groups, a
false duplicate can remove a valid take from retrieval, while a missed
partial-copy link can make evaluation appear to find the wrong source. The
error is hard to see once downstream segments and embeddings are keyed to the
wrong canonical identity.

**Recommendation:** Treat duplicate detection as an annotated candidate
relation, never as an archive rewrite. Preserve every source path and hash;
show duplicate confidence and run ID; require human confirmation before any
canonical link affects ranking. Exact hash grouping can be a baseline. VDF is
an external `WRAP/BENCHMARK` candidate only after threshold and false-positive
testing.

### 6. The source-of-truth boundary is unresolved

**Observed:** The report alternates between Google Drive as “master source,” a
local cache, a canonical archive, SQLite metadata, Qdrant/LanceDB vectors,
proxy files, and Premiere/FFmpeg outputs (`§8`, `§11`, `§42`, `§46–50`, `§62`).

**Inference:** There is no demonstrated answer to which identity survives a
Drive rename, path move, offline placeholder, re-encode, source revision,
partial download, or proxy replacement. A path/mtime/size incremental check
is useful but is not a complete identity policy. Without that boundary,
“open source” and “relink originals” are UX intentions, not reproducible
provenance.

**Recommendation:** Freeze one read-only source identity rule before any
indexing: local path is a locator, not identity; record content hash when
available, Drive/file revision when available, media probe digest, and the
exact analyzed byte/source revision. If a source cannot be read completely,
mark it `NOT_OBSERVED`/deferred rather than indexing a proxy as if it were the
master.

### 7. The evaluation plan is not yet a defensible benchmark

**Observed:** The report proposes 10 hours, at least 50 queries, Recall@5/10,
precision, overlap, duplicate accuracy, edit usefulness, processing time,
cost, and human preference (`§57–60`).

**Missing:** There is no annotation protocol, relevance scale, temporal ground
truth procedure, inter-rater agreement, query/asset split, leakage rule for
near-duplicates, hard-negative construction, baseline, or confidence interval.
The report's `≥90%` top-10 and `≥95%` duplicate thresholds are not justified by
observed data (`§60`). “Semantic candidate ±2 seconds” and “frame/PTS-level
cut correct” are also not operationalized into measurable labels.

**Inference:** A provider can pass by returning near-duplicate or easy clips,
and a provider can fail because the gold interval or relevance policy is
ambiguous. The current acceptance language risks rewarding a persuasive demo
rather than useful retrieval.

**Recommendation:** Pre-register a small, blinded benchmark before model
selection: at least 20 query units with three relevance grades, one or more
gold source windows per query, explicit exclusion/duplicate leakage rules,
and a lexical/transcript/filename baseline. Report Recall@5/10, MRR or nDCG,
temporal IoU at declared thresholds, source-identity accuracy, and a human
verification rate. Keep frame/PTS accuracy as a separate later test; do not
derive it from semantic timestamps.

### 8. The cost and “free” claims omit the decision costs that dominate early work

**Observed:** The report defines FREE as zero new API fee but acknowledges
local machine/disk/electricity costs, then estimates DeepSeek/Gemini full-archive
and candidate costs from assumed FPS, token counts, and output sizes
(`§7`, `§21–30`, `§51`).

**Unverified:** No actual archive inventory, proxy footprint, embedding footprint,
local throughput, cloud upload/retention behavior, token accounting, retry
amplification, or rate-limit impact has been measured.

**Inference:** A nominally cheap cloud pass can become expensive through
retries, repeated reindexing, prompt/model revisions, or accidental high-FPS
requests. A “free” local pass can be operationally unusable if indexing takes
days or exhausts disk. A cost guardrail mentioned in a schema is not a
guardrail that has been exercised.

**Recommendation:** Make cost and time measurements part of the first slice:
wall time, CPU/GPU/RAM, temporary/durable bytes, request count, retry count,
and cost estimate versus actual invoice/usage where applicable. Do not upload
student footage during the first retrieval gate. If cloud testing is later
needed, use a consented synthetic or de-identified subset with a hard byte,
minute, request, and spend cap.

### 9. Privacy, consent, licensing, and deletion policy are not optional later work

**Observed:** The report explicitly discusses child/student footage and cloud
providers (`§15`, `§17–30`, `§52`, `§64`), while the prototype exposes a browser
key path and the reference notes document provider uploads, temporary files,
presigned URLs, raw-key risks, and destructive cleanup in several examples.

**Inference:** “Candidate-only cloud enrichment” is still a data-processing
decision. It needs consent, retention, deletion, access logging, secret
management, and a clear policy for provider-side copies before the first real
upload. Public GitHub source also cannot be treated as reuse permission.

**Recommendation:** Keep the initial PoC local and read-only. Before any cloud
or external source-code use, require an explicit data-processing/retention
decision and license review. Never reuse the Google prototype's client-side
key injection, the source examples' cleanup/deletion patterns, or raw-key
request paths. Treat VDF's AGPLv3 code as a CLI boundary pending a separate
distribution/licensing decision.

### 10. Editing, frame refinement, and QC are separate products, not downstream checkboxes

**Observed:** The report correctly says semantic AI does not imply frame-
accurate editing (`§3.3`, `§40`), but still places adaptive segmentation,
automatic frame refinement, subject-aware crop, OTIO/Premiere, rendering, and
AI QC in the same target architecture (`§39–44`, `§67`, `§73`).

**Inference:** A semantic window, a chosen edit range, a crop trajectory, a
rendered frame, and a QC finding have different evidence and ownership. A
model's timestamp cannot be silently upgraded by writing decimal seconds into
an edit plan. The reference `video2reel` notes show integer-second parsing,
center crop, forced 30 fps, absent PTS validation, and no multi-source
provenance at analyzed commit `08ec169…e677a`.

**Recommendation:** Remove editing and QC from the retrieval PoC. Later, define
an explicit handoff: semantic candidate (`VISUALLY_OBSERVED` or
`EDITORIAL_INFERENCE`) → deterministic source inspection → measured PTS/frame
range → human-approved edit plan → render → measured/render-observed QC.
Every transition must retain the prior candidate rather than overwrite it.

### 11. UI retention is a hidden coupling decision

**Observed:** The report proposes retaining the Google Video Analyzer UI while
replacing its backend (`§3.2`, `§31–33`). The preserved prototype has direct
Gemini Files API upload/polling, function-call-specific result handling, a
hard-coded `gemini-2.5-flash`, and client-side key injection; its Phase-0 note
explicitly says there is no provider adapter, archive index, persistence, or
deterministic refinement.

**Inference:** Keeping the UI is not a neutral shortcut. Its modes, function
declarations, timecode strings, error states, and upload lifecycle encode the
Gemini interaction model. Reusing it before a stable result contract exists
would make the UI the de facto architecture.

**Recommendation:** Keep the prototype as an experiment snapshot. Design the
first PoC output as a static, reviewable ranked-results artifact or a minimal
local viewer. Reconsider a UI only after the result/provenance contract and
human verification workflow are tested.

### 12. Automation and orchestration are premature

**Observed:** The report assigns Codex queue, provider selection, DB migration,
OTIO generation, and QC-driven revision responsibilities (`§45`), and
proposes durable states, CLI commands, and a UI (`§46–50`).

**Inference:** An orchestrator introduced before deterministic contracts exist
will make failures look like workflow problems and will encourage hidden
retries, duplicate work, and uncontrolled spend. Codex/MCP/agent interfaces
also add a second API surface before the archive result is trusted.

**Recommendation:** Make the initial experiment a single explicit command or
notebook-like run with a manifest and bounded output directory. Add durable
queue state only after a measured workload proves that a long-running queue is
needed. Keep agent/MCP integration outside the architecture gate.

## Component disposition: build, defer, or reject for the first PoC

| Area in v1.0 | Adversarial disposition | Why |
|---|---|---|
| Read-only ffprobe inventory and immutable source manifest | **BUILD FIRST** | Deterministic, low-risk foundation. No model decision required. |
| Exact hash and manually verified duplicate fixtures | **BUILD FIRST** | Tests identity and leakage controls without irreversible canonicalization. |
| VDF CLI | **DEFER / WRAP LATER / BENCHMARK** | Useful external tool, but offsets and group IDs are approximate/run-scoped; AGPL and runtime behavior need separate gates. |
| Google Drive API/sync and automatic offline caching | **DEFER** | Source-of-truth, access, revision, and cloud-retention policy are unresolved. |
| Fixed-window local retrieval on a consented slice | **BUILD FIRST** | Directly tests the only defensible initial hypothesis. Keep windows configurable. |
| Qdrant/LanceDB/vector service | **DEFER** | A brute-force or small local index can test value first; service choice is a scale decision. |
| Qwen/DeepSeek/Gemini/TwelveLabs selection | **DEFER / COMPARE LATER** | Runtime quality, support, cost, and hardware are unverified. |
| Transcript/Whisper retrieval | **OPTIONAL BASELINE** | Add only if the query set includes spoken content; compare against filename/metadata and visual retrieval. |
| Local VLM enrichment and editorial scores | **DEFER** | Model inference and subjective scores can mask retrieval failures; no calibration exists. |
| Multimodal fusion/query decomposition/reranking | **DEFER** | First establish whether one modality can solve the bounded query set. |
| Automatic canonical archive or duplicate deletion | **REJECT FOR PHASE 0/POC** | Irreversible and unsafe; preserve all originals and links. |
| Edit planner, OTIO, Premiere, Reel builder, crop trajectories | **DEFER** | These require a trusted candidate and separate edit/timing contracts. |
| Render and AI QC revision loop | **DEFER** | Feedback-loop evidence is conceptual and not a deterministic editorial QC proof. |
| Full Google Analyzer UI reuse | **REJECT FOR FIRST POC** | Direct client/provider coupling and key-exposure evidence. |
| Codex/MCP/agent orchestration | **DEFER** | Add only after a stable CLI/result contract and real workload justify it. |
| GPU rental | **DEFER** | Hardware and throughput measurements must precede rental economics. |

## Reference-pack role audit

The audit brief requires a role for each reference. These are deliberately
narrower than the v1.0 report's implied reuse path. `IGNORE` below means
ignore as a core dependency, not that the evidence is uninteresting.

| Reference (notes path; analyzed SHA) | Viable role(s) | Adversarial limit |
|---|---|---|
| `videoduplicatefinder` — `657605427548d37f4b49402cd57b152588671c0a` | `WRAP`, `BENCHMARK`, `OPTIONAL` | External CLI only; no source-code embed, automatic deletion, or canonical ID assumption. |
| `video2reel` — `08ec16911dae1d1b2986c82c96b2cb64a20e677a` | `REIMPLEMENT`, `BENCHMARK`, `OPTIONAL` | Candidate-to-render flow only; integer timestamps, center crop, and provider coupling are not contracts. |
| `indexing_tooling` — `9bff310264ebd466c99a569cba9d111c570de003` | `REIMPLEMENT` | Keep bounded progress/failure isolation; ignore downloader, cookie, TLS, cleanup, and provider behavior. |
| `twelve_labs_content_recommendation` — `3747cf1e88f153a0a80ce534e9a37e13435ab85a` | `REIMPLEMENT`, `BENCHMARK` | Asset-level example is insufficient for clip retrieval; ignore cloud/S3/Qdrant architecture. |
| `twelve_labs_content_intelligence` — `21f5fa5f970bb7908a4e8043ca17d244a66d9470` | `REIMPLEMENT`, `OPTIONAL` | Structured analysis shape only; timestamps and moderation taxonomy are not editing evidence. |
| `sage` — `fe6facc507fb7b65e806adc45224b971aca3fc1e` | `REIMPLEMENT`, `BENCHMARK`, `OPTIONAL` | Two-video comparison and fixed 2-second intervals do not prove archive retrieval or PTS alignment. |
| `twelve_labs_video_deepresearch` — `07efb1f0c267caa050b5470ca49b60aae9eb1f95` | `OPTIONAL`, `REIMPLEMENT` | Keep research as post-retrieval enrichment only; no raw-key/request logging or temporary-source deletion. |
| `twelve_labs_claude_plugin` — `c9d4936dbee87ecfd4fb8c54f7369d9b83439f14` | `ADAPT`, `OPTIONAL`, `BENCHMARK` | Async task/status ideas only; plugin and provider MCP are not core runtime contracts. |
| `creator_discovery` — `80a61f8e49b46a83229155363eb330b55a0aad3f` | `ADAPT`, `REIMPLEMENT` | Normalized candidates/cache ideas only; no advertising taxonomy or title-derived IDs. |
| `brand_integration_assistant` — `88431c98c64f0ead7621a316a0faf7c0bedb6888` | `REIMPLEMENT`, `BENCHMARK` | Multi-signal retrieval is a concept; hard-coded ranking and credential/destructive routes are excluded. |
| `crop_seek` — `b57bdbc3e9408f24462dec9f2e9e99fc488bb43d` | `REIMPLEMENT`, `OPTIONAL` | Crop-to-query UX only; no direct provider wrapper or persistence-free identity. |
| `multi_modal_video_search` — `9f6dc2edf20e11f40486b31b89aefe83778a633f` | `REIMPLEMENT`, `ADAPT`, `BENCHMARK` | Separate modalities/fusion merit measurement; AWS/Bedrock/MongoDB/S3 are not chosen dependencies. |
| `tl_marengo_bedrock_s3` — `b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c` | `OPTIONAL`, `REIMPLEMENT`, `BENCHMARK` | Managed topology only if measured against simpler local storage; no destructive cleanup or provider lock-in. |
| `video_embeddings_evaluation_framework` — `4efffd37bee3ba8ee75b98cd3409108570027c46` | `BENCHMARK`, `ADAPT` | Borrow metric discipline; its datasets/vectors/CUDA assumptions are not runtime dependencies. |
| `recurser` — `9cda1a291e6aa08eb293d8d93e4b1458e68faa64` | `REIMPLEMENT`, `OPTIONAL` | Bounded feedback-loop topology only, after retrieval/edit evidence; quality confidence is not deterministic QC. |

## Simplest defensible first PoC

### Question to answer

> On a small, consented, local archive slice, does one reproducible semantic
> retrieval method find known moments more reliably than a transparent
> filename/metadata/transcript baseline, while preserving exact source
> identity?

If the answer is no, more providers and a Reel planner will not rescue the
core proposition.

### Proposed bounded experiment

1. **Corpus:** 60–120 minutes of local media, stratified across the actual
   intended footage types, including fast motion, quiet/static scenes,
   horizontal/vertical files, a known re-encode, and a known partial clip.
   Use only media for which analysis and retention are authorized. Do not
   begin with the claimed 400-hour archive.
2. **Inventory:** read-only ffprobe plus cryptographic content hash and a
   source manifest. Record path as locator, source hash/revision as identity,
   probe facts, capture date, and unreadable/offline state. No Drive sync,
   source rewrite, delete, upload, or proxy substitution.
3. **Baseline:** filename/path metadata and transcript search only when a
   transcript is available. The baseline must be visible in the same ranked
   output as the semantic method.
4. **Candidate index:** one locally runnable embedding method selected for
   feasibility on the target hardware. Use one declared fixed-window policy
   with configurable duration/overlap. A small local brute-force index is
   sufficient; do not add Qdrant until scale or measured latency requires it.
5. **Queries and labels:** at least 20 query units covering the intended jobs,
   each with one or more annotated relevant source windows, three relevance
   grades, duplicate-leakage rules, and a held-out evaluation set. Annotate
   with source hash and measured/observed interval—not only a model-generated
   sentence.
6. **Output:** a versioned manifest and ranked candidate JSON/CSV with source
   identity, semantic window, model/config provenance, evidence class, score,
   and human label. A simple local viewer is optional; no edit plan or render.
7. **Reproducibility:** rerun from the same source manifest and configuration;
   record wall time, hardware, memory, disk, failures, and derived-artifact
   counts. Preserve the input tree byte-for-byte.

### Objective gates

The following are proposed gates, not measured results:

- **Identity:** 100% of returned candidates resolve to an existing source
  hash/revision and a valid source range; zero source mutations.
- **Retrieval:** at least 20 query units survive annotation and split checks;
  Recall@10 is at least 0.80 *and* at least 0.20 above the transparent
  baseline. Report Recall@5, MRR/nDCG@10, and temporal IoU at predeclared
  semantic thresholds as secondary metrics. If a query has no agreed positive,
  exclude it before scoring and report the exclusion.
- **Leakage:** no held-out answer is accepted solely because the exact source
  file or a known duplicate appears in the index without being marked as such.
- **Local operability:** warm-query p95 is at most five seconds on the named
  target machine, and indexing wall time, peak memory, and disk footprint are
  recorded. This is an initial operational gate, not a production SLA.
- **Evidence:** every candidate range is labeled as semantic/model evidence
  until a separate deterministic frame/PTS check exists. No decimal “refined”
  cut is emitted from a model timestamp.
- **Repeatability:** a rerun with identical source/configuration records the
  same source identities and query ranking order within a declared tie policy,
  or explains nondeterminism. Failed jobs are visible and do not silently
  become empty results.

### Failure and rollback behavior

Fail the PoC if retrieval does not clear the baseline gate, if source identity
cannot be traced, if the target machine cannot run the method within recorded
limits, or if labels reveal that the problem is not a useful retrieval job.
Rollback means deleting only derived, explicitly scoped experiment artifacts
after their manifest is retained; never delete or rewrite source media. Do not
upgrade a failed run by adding another provider without first recording why the
failure is attributable to provider quality rather than corpus, labels,
segmentation, or identity.

### What a passing PoC permits

A pass permits one next experiment: compare a second provider or a separate
modality on the same frozen corpus and labels. It does not approve full-archive
indexing, cloud enrichment, automatic canonicalization, editing, or
production deployment.

## Decisions to freeze versus keep reversible

### Freeze now

- Phase-0/Phase-0.5 is research only; no production pipeline implementation.
- Originals are preserved and treated as read-only inputs.
- Evidence classes remain distinct: `MEASURED`, `MATCHED`,
  `VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`.
- Semantic windows cannot be represented as frame/PTS-accurate cuts without a
  deterministic source inspection step.
- Source identity, provenance, run/configuration digest, failure state, and
  human review status must be traceable for every derived result.
- No automatic deletion, canonical-source rewrite, or cloud upload occurs in
  the first PoC.
- Evaluation must include a visible baseline and leakage controls.

### Keep reversible

- Local model and model revision.
- Cloud provider and whether cloud enrichment is used at all.
- Window duration, overlap, sampling rate, and segmentation algorithm.
- Vector store and similarity metric implementation.
- Transcript engine and modality-fusion strategy.
- VDF thresholds and whether VDF earns a later adapter.
- Full segment schema beyond the minimal PoC manifest.
- UI framework, Google Analyzer reuse, Codex/MCP interface, and queue model.
- OTIO/Premiere/FFmpeg export choice, crop algorithm, renderer, and QC loop.

## WHAT NOT TO BUILD YET

Do not build any of the following before the bounded retrieval PoC passes and
the architecture gate is revisited:

1. A 400-hour full-archive index.
2. A Qdrant/LanceDB production persistence layer.
3. Three-provider orchestration or a “local + DeepSeek + Gemini” policy.
4. Google Drive synchronization, automatic offline caching, or master-file
   mutation.
5. Automatic duplicate canonicalization, deletion, or source replacement.
6. Editorial scores, query decomposition, multimodal fusion, or VLM reranking
   presented as objective truth.
7. OTIO/EDL/Premiere export, automatic Reel planning, subject-aware crop
   trajectories, or final rendering.
8. Render-to-VLM QC and automatic revision loops.
9. Reuse of the Google Analyzer browser-key implementation or direct client
   provider calls.
10. Codex/MCP/agent queue orchestration, GPU rental, or an external research
    enrichment path.
11. Any source-code copy from a reference repository without a license and
    distribution review.

## Final decision

**Status: NOT APPROVED — NEEDS WORK.**

The v1.0 report should not be converted into `implementation-spec-v1.1.md`
as a build plan. Its useful material is a set of hypotheses and warnings:
local-first may reduce privacy/cost risk; semantic retrieval and deterministic
editing should be separated; reference projects expose useful seams; and
source preservation matters. Its named providers, costs, segment strategy,
vector store, schema, UI, edit flow, and production strategy remain
unverified.

The next review gate is a frozen, local, retrieval-only experiment with source
identity and evaluation evidence. A result that fails is valuable: it can
prevent months of work on an archive-to-Reel system that does not solve the
actual user bottleneck. A result that passes earns only a second, equally
bounded experiment—not production approval.

**Reassessment required:** after the PoC has committed its corpus manifest,
gold labels, baseline results, measured runtime/cost ledger, failure log, and
derived-artifact provenance. Until then, the realistic architecture rating is
**C+ as a proposal / not production-ready**.
