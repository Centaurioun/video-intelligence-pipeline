# Phase 0.5 Pre-Astra Evidence Synthesis

**Status:** evidence handoff for an independent Astra architecture audit; not an
implementation approval and not an implementation specification.

**Review date:** 2026-09-12

**Scope:** twelve first-wave evidence memos (`docs/research/pre-astra/01-*.md`
through `12-*.md`) and six second-wave cross-critiques under
`docs/research/pre-astra/cross-critiques/`. The work started from the Phase-0
report, reading order, traceability ledger, six-cycle ledger, manifest, and
per-source provenance notes. The authoritative report content identity remains
the SHA-256 recorded in
`docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256`:
`c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af`.

## 1. Executive summary

Phase 0.5 materially improves the handoff to Astra, but it does not authorize
production implementation. It adds twelve bounded research streams and six
cross-critiques that turn the Phase-0 architecture questions into an explicit
set of pressure points, interface risks, and testable gates.

The strongest conclusion is a boundary conclusion: the first experiment must be
small, local, read-only, and diagnostic. It should test one local retrieval
method on a consented 60–120 minute slice, with fixed windows, a frozen query
set, ranked candidates, measured run/failure records, and no cloud upload,
automatic canonicalization, edit export, durable archive scheduler, or
production vector database. A later benchmark may expand to a stratified
archive slice and multiple modalities; a still later archive-scale design may
need durable orchestration. These are different gates, not one PoC.

The evidence is sufficient to prevent several premature decisions: no provider
winner is established; semantic provider time cannot authorize frame-accurate
cuts; VDF matches are relation evidence rather than canonical-source truth; the
Google Video Analyzer is a UI/prototype snapshot rather than a provider layer;
and protected-media egress must be an explicit, fail-closed policy decision.

The evidence is not sufficient to freeze a production schema, model, provider,
vector store, orchestration engine, canonicalization policy, or editing stack.
The cross-critique therefore remains **NEEDS RECONCILIATION — NOT AN
IMPLEMENTATION APPROVAL**. Readiness is **READY FOR THE ASTRA ARCHITECTURE
AUDIT + DESIGN SYNTHESIS**, with the unresolved questions below treated as the
audit agenda.

## 2. What Phase 0.5 added beyond Phase 0

Phase 0 established a reproducible evidence boundary: the authoritative v1.0
report, a curated reference pack with per-source notes, a canonical Google
Video Analyzer snapshot, a pending implementation-spec stub, a clean `src/`
boundary, and verification/provenance tooling. It did not run the archive,
provider, embedding, editing, or benchmark workloads.

Phase 0.5 adds:

- Twelve distinct research memos covering dedupe/provenance, temporal
  segmentation, local embeddings, multimodal retrieval, provider roles,
  Google Analyzer reuse, editing/QC, orchestration, benchmarking, data model,
  security/reuse, and adversarial challenge.
- Six independent cross-critiques that compare the memos instead of merely
  repeating them. The critiques identify inconsistent ownership, time domains,
  status vocabularies, evidence classes, benchmark denominators, provider
  boundaries, and PoC scope.
- A minimal Gate-0 experiment boundary and a staged PoC ladder, making it
  possible to test user value before infrastructure becomes the hypothesis.
- A reuse disposition for each reference family and explicit `WRAP`/`ADAPT`/
  `REIMPLEMENT`/`BENCHMARK`/`OPTIONAL`/`IGNORE` choices where the evidence
  supports only a provisional role.
- A reconciliation packet for Astra: one identity contract, one assertion-level
  evidence envelope, one timing-domain handshake, one egress-policy decision,
  and one Gate-0 artifact boundary.

No Phase-0.5 memo claims that a runtime, provider call, archive scan, benchmark,
or media-processing result was executed unless a future command records it.

## 3. Architecture pressure points

The following pressure points are architectural risks, not approved components:

1. **Truth ownership is duplicated.** The memos separately describe an
   append-only evidence ledger, orchestration event log, metadata projection,
   provider response, vector index, and benchmark record. Astra must define one
   authoritative identity/event join and make every projection reproducible from
   it.
2. **Time is overloaded.** Semantic provider windows, measured source PTS,
   source-frame ranges, timeline coordinates, and rendered-output coordinates
   are being discussed as if they were interchangeable. They are not.
3. **Evidence classes are overloaded.** A record containing a measured field and
   a provider interpretation cannot receive one record-level label without
   misclassifying individual assertions. Audio/ASR evidence also has no settled
   class.
4. **The provider boundary is too broad.** Provider family, capability,
   operation, modality, model, and vector space are distinct dimensions. A
   single `VIDEO_SEARCH`-style enum would hide incompatible semantics.
5. **Dedupe is being mistaken for canonicalization.** VDF can produce match
   relations and approximate offsets. It does not prove which take is the
   canonical source or authorize deletion/demotion.
6. **The PoC is at risk of infrastructure-first scope.** Durable queues,
   archive-scale chunking, vector persistence, editing/QC, and UI reuse are
   useful future questions but must not be hidden dependencies of Gate 0.
7. **Protected-media policy is not a convenience flag.** Local/cloud choice,
   consent, retention, provider purpose, artifact type, and deletion must be
   decided and recorded before extraction or upload.
8. **The imported Google project has useful interaction ideas but unsafe
   coupling.** Its static snapshot contains client-side Gemini Files/API-key
   patterns and no durable archive/provider contract.

## 4. Strongest evidence-backed conclusions

The following statements are supported by inspected repository artifacts and
their provenance notes; they are not runtime performance claims.

| Conclusion | Evidence state | Primary sources |
| --- | --- | --- |
| Phase 0 contains no production pipeline, adapter, database, UI, scheduler, or benchmark harness. | `OBSERVED` | `README.md`, `docs/implementation-spec-v1.1.md`, Phase-0 traceability, memo 12 |
| The v1.0 report's provider, price, FPS, token, and quality figures were not benchmarked in this workspace. | `OBSERVED` / `NOT_OBSERVED` for runtime | report §§9, 17–30, 51; `reference-pack/*/NOTES.md`; memo 12 |
| VDF evidence is a pinned source/notes surface; no VDF binary, archive, fixture, or scan was run. | `OBSERVED` / `NOT_OBSERVED` for execution | memo 01; `reference-pack/videoduplicatefinder/NOTES.md` |
| Semantic provider time and measured PTS are different claims and require a deterministic refinement boundary. | `INFERENCE` grounded in design evidence | memos 02, 05, 07; cross-critique 01 |
| Independent modality-specific vectors are a reasonable later retrieval baseline, but the first Gate-0 test should use one local method and make modality/fusion expansion conditional. | `RECOMMENDATION` | memos 03, 04, 12; cross-critiques 02 and 05 |
| Google Video Analyzer is a reusable UI/timeline concept source and benchmark/demo surface, not a production provider adapter. | `OBSERVED` static snapshot plus `RECOMMENDATION` | `prototypes/google-video-analyzer/`; memo 06 |
| Source identity, revision, capture, measurement, match, window, analysis, and assertion evidence should be separable conceptual entities. | `RECOMMENDATION` | memo 10; cross-critiques 01, 03, 06 |
| Unknown media policy should fail closed; egress must be recorded before materialization. | `RECOMMENDATION` with security rationale, not a live policy result | memo 11; cross-critique 04 |

## 5. Contradictions discovered

These contradictions are the most important Phase-0.5 contribution. They must be
resolved by Astra before implementation-spec approval.

| Contradiction | Why it matters | Required resolution |
| --- | --- | --- |
| “PoC” means a 60–120 minute local diagnostic in memo 12, a 10-hour multimodal benchmark in memo 09, and an archive-scale/400-hour orchestration problem in memo 08. | A fresh implementer could build the largest system before testing the smallest hypothesis. | Name a ladder: Gate 0 local diagnostic; Gate 1 stratified benchmark; Gate 2 archive-scale reliability. Assign entry/exit evidence to each. |
| Evidence graph, event log, metadata DB, provider response, and benchmark record all appear authoritative. | Projections can disagree or become untraceable. | Define one identity/event join; projections must carry run/revision/space IDs and be rebuildable. |
| `SUCCEEDED`, `PARTIAL`, `NOT_OBSERVED`, and `EDITORIAL_INFERENCE` are used across different layers. | A partial provider response could be treated as a successful stage or factual claim. | Define typed status mappings and downstream permissions; never infer assertion truth from stage status. |
| Four project evidence classes are required, while audio/ASR suggests a fifth `AUDIO_OBSERVED`; draft edit objects use `MEASURED` for fields that may still be null. | Labels can falsely authorize cuts or factual search claims. | Bind evidence to each assertion; decide whether audio is a separate modality/provenance dimension or an approved class; keep null/unobserved explicit. |
| Provider request windows can carry measured bounds, while provider responses are semantic and cannot authorize frame-accurate edits. | An adapter could silently turn semantic intervals into cuts. | Use separate interval types and an explicit deterministic refinement stage with source-frame/PTS evidence. |
| Independent vectors, fused vectors, RRF, weighted fusion, and query-aware routing are all proposed. | Each creates different data, calibration, and cost requirements. | Gate 0 chooses one local retrieval arm; later arms are benchmark variants with explicit space/segment/metric identity. |
| VDF group output is useful for diversity, while canonicalization is forbidden in Gate 0. | Automatic pruning can remove valid takes and corrupt denominators. | Keep raw relations; only an explicit accepted policy projection may affect diversity, never source deletion. |
| Security memo requires fail-closed egress, while provider memo describes local/cloud fallback and “cheap” tiers. | Convenience fallback could exfiltrate protected media. | Bind provider selection to an immutable policy decision before extraction/upload; unknown policy is a hard failure. |
| UI/edit/QC memos describe a rich downstream product, while adversarial review rejects those dependencies for the first PoC. | “Helpful” UI or edit work can expand the experimental boundary. | Gate-0 output is a small machine-readable artifact set; UI is optional read-only inspection only. |
| Benchmark memo used a Git commit as if it were the report file revision. | Content identity and repository identity are different provenance claims. | Corrected memo 09 to use the authoritative report content SHA-256; store Git commit/blob separately when needed. |

## 6. Decisions safe to freeze

These are invariants or governance rules, not implementation technology choices:

- Phase-0 and Phase-0.5 remain audit/evidence phases; the implementation spec
  stays exactly `PENDING ARCHITECTURE AUDIT`.
- Source media is immutable. Derived proxies, windows, frames, embeddings,
  transcripts, edit plans, and renders are new artifacts with parent revision
  references.
- Every materialized result carries source revision, run ID, tool/model/config
  provenance, and an evidence state; missing provenance is a failed result, not
  an inferred default.
- Semantic windows cannot authorize frame-accurate editing. Deterministic
  refinement against a named source revision is required for source-frame/PTS
  claims.
- A VDF relation is `MATCHED` relation evidence. Canonical-source promotion,
  diversity suppression, deletion, or scheduler skipping requires a separate
  review/policy decision.
- Provider adapters must not expose keys to the browser, log secrets, or upload
  media without an explicit policy decision. Unknown/expired policy fails closed.
- Raw evidence and normalized projections must remain distinguishable; an
  unavailable or unobserved field remains `null`/`NOT_OBSERVED`.
- No external source tree is mutated by this phase; copied references remain
  provenance-controlled snapshots or map-only records.
- Gate-0 must be reproducible from a frozen corpus/query manifest and must
  record failures, timing, resource conditions, and rollback/retention choices.

## 7. Decisions reversible

Keep these choices behind measured interfaces until the relevant gate produces
runtime evidence:

- Local embedding model, runtime, quantization, dimension, and vector metric.
- Local versus DeepSeek versus Gemini role assignment, and any optional
  TwelveLabs experiment.
- Native-video versus sampled-frame provider input, sampling rate, and window
  overlap.
- Independent modality vectors versus fused vectors, RRF/weighted fusion, and
  query-aware routing.
- ANN/vector database selection and whether a database is needed at all.
- Shot detector, window length/overlap, motion adjustment, and refinement
  algorithm.
- VDF integration mode (`WRAP`, `BENCHMARK`, or `IGNORE` after fixture and
  licensing review) and any accepted canonicalization policy.
- Durable orchestration engine, queue, lease model, Drive cache strategy, and
  archive-scale chunk sizing.
- OTIO/Premiere export, renderer, crop model, subtitle treatment, AI-QC model,
  and visual editor surface.

## 8. Candidate simplifications

The following reduce experimental confounding while preserving evidence:

1. Use one local fixed-window retrieval method for Gate 0; do not combine ASR,
   fusion, provider fallback, and UI ranking before the baseline is known.
2. Keep a filesystem/JSONL artifact boundary for the diagnostic run; introduce
   a vector DB only when a measured catalog or latency requirement demands it.
3. Treat VDF output as an offline relation report; do not let it alter the Gate-0
   corpus or denominator.
4. Use a single explicit run manifest and failure ledger before building a
   durable event scheduler.
5. Separate candidate semantic bounds from measured refinement; postpone OTIO,
   Premiere, rendering, and AI-QC until candidate quality and temporal evidence
   pass their own gates.
6. Prefer capability descriptors and typed request/response records over a
   broad provider enum.
7. Make a read-only artifact viewer optional and downstream of JSONL; it must
   not become a hidden provider client or source mutator.

## 9. Candidate missing components

These are missing contracts or test artifacts, not authorization to implement
them now:

- A single source identity/revision contract joining source occurrence,
  materialized revision, run, and derived artifact.
- An assertion-level evidence envelope that can represent measured, matched,
  visually observed, editorial inference, and unresolved audio provenance
  without record-level overclaiming.
- A typed time-domain handshake for semantic window, source PTS/frame, timeline,
  and rendered output coordinates.
- A policy-decision record binding source revision, sensitivity/consent,
  provider, purpose, artifact type, egress, and retention before materialization.
- A Gate-0 manifest and query/gold format with frozen denominators, source-level
  leakage controls, and explicit failure/rollback behavior.
- A vector-space/reindex identity including model, processor, preprocessing,
  sampling, dimension, metric, segment revision, and index build.
- A status mapping from provider/stage/run/assertion layers.
- Fixture-based tests for VDF relation semantics, partial clips, offsets, PTS
  conversion, and source-media non-mutation.

## 10. Reuse matrix

This matrix is a provisional Astra orientation. It is not a license approval or
an implementation plan; exact license and runtime claims remain in per-source
NOTES files.

| Reference/component | Disposition | Bounded rationale |
| --- | --- | --- |
| Video Duplicate Finder (VDF) | `WRAP` + `BENCHMARK` | Keep CLI/tool boundary; ingest relation reports and settings/provenance; run fixtures before relying on precision or canonicality. `REIMPLEMENT` only if licensing/operability forces it. |
| Sage/visual dedupe patterns | `BENCHMARK` | Use coverage/paired-timeline ideas as comparison surfaces; no measured result in this workspace. |
| video2reel | `BENCHMARK` | Useful renderer/demo patterns; not a provenance-safe edit contract. |
| Recurser-style iterative loop | `ADAPT` | Adapt loop topology only after edit-plan/QC evidence exists; do not import score semantics as truth. |
| OTIO/Premiere interchange | `OPTIONAL` | Downstream export after deterministic timing and edit-plan gates; not canonical data model. |
| FFmpeg/FFprobe | `WRAP` | Deterministic media inspection/render boundary with command/config/version capture; licensing and deployment require review. |
| Google Video Analyzer snapshot | `ADAPT` UI concepts + `BENCHMARK`/demo surface | Reuse timeline, upload, progress, and comparison ideas; reimplement data binding/provider boundary; do not preserve browser-key coupling. |
| Gemini | `OPTIONAL` provider arm | Benchmark only after egress policy and request/response capability contract; no winner inferred. |
| DeepSeek | `OPTIONAL` provider arm | Same conditions; pricing/quality/latency are unverified. |
| Local/free models | `BENCHMARK` first | Gate-0 baseline; model/runtime choice remains reversible. |
| TwelveLabs | `OPTIONAL` / `BENCHMARK` later | Treat as a distinct external capability, not a local-provider assumption; no runtime result here. |
| Durable scheduler/Drive cache | `OPTIONAL` later | Promote only after measured workload or fault evidence demonstrates need beyond a single run. |
| Existing external source trees | `IGNORE` as runtime dependencies for now | They remain ignored, provenance-controlled evidence surfaces; no implementation import is authorized in Phase 0.5. |

## 11. Local vs DeepSeek vs Gemini comparison questions

No provider is selected. Astra should require the same corpus, query set, output
schema, policy envelope, and failure ledger for every arm:

- Does the arm accept native video, sampled frames, audio, text, or only a
  subset, and what semantic/timing evidence does it actually return?
- Is the returned representation compatible with the declared query modality
  and vector space, or is it lexical/transcript/function-call output instead?
- What preprocessing, sampling, model/version, prompt, dimension, metric, and
  cache identity are recorded?
- What are measured latency, throughput, memory/accelerator conditions, cost,
  rate-limit/failure behavior, retry behavior, and repeatability?
- What media, metadata, prompts, derived artifacts, and logs leave the approved
  trust boundary, for what purpose, and for how long?
- Can a failed/partial response be represented without being treated as a
  successful assertion or searchable fact?
- Does the arm improve a defined retrieval/timestamp/editorial metric over the
  Gate-0 local baseline, and at what operational/security cost?

The result should be a benchmark table, not a preselected architecture.

## 12. Canonical data-model questions

Astra must answer these before revising `implementation-spec-v1.1.md`:

1. What is the stable identity of an original occurrence, a byte-identical
   revision, a transformed copy, a partial clip, a segment/window, a vector, and
   a rendered artifact?
2. Which record/event is authoritative, and how are normalized projections
   rebuilt and reconciled?
3. Which fields are measured technical facts versus provider semantic claims,
   human labels, matched relations, or editorial inferences?
4. How are semantic bounds, source PTS/frame ranges, timeline ranges, and output
   ranges typed so a semantic interval cannot become a cut by coercion?
5. What is the approved treatment of ASR/transcript/audio evidence?
6. Which source/model/processor/sampling/vector-space revisions invalidate a
   cache or require side-by-side reindexing?
7. How are VDF relations retained without silently changing corpus inclusion or
   canonicality?
8. Which status transitions permit downstream projections, and how are partial,
   failed, cancelled, and not-observed states preserved?
9. What raw provider payloads, frames, logs, and failure traces are retained,
   redacted, encrypted, or deleted, and how are they linked to assertions?
10. What is the smallest schema needed for Gate 0, and which later fields are
    projections rather than prerequisites?

## 13. Proposed PoC boundary

### Gate 0 — diagnostic local retrieval

Use a consented local slice of approximately 60–120 minutes and a frozen,
source-disjoint query set of at least 20 queries spanning the intended user
questions. Use one local fixed-window retrieval method and a simple, declared
baseline. Produce exactly:

```text
source_manifest.json
run_manifest.json
ranked_candidates.jsonl
runtime_and_failure_ledger.json
```

Each candidate must carry source revision, window identity, measured or semantic
time type, method/model/config identity, and evidence state. A read-only viewer
may inspect `ranked_candidates.jsonl`; it must not upload, edit, canonicalize,
schedule, or mutate source media.

Gate 0 should measure retrieval quality (for example Hit@K/Recall@K/MRR or
nDCG, with denominators frozen before the run), timestamp error only where gold
labels and time domains support it, latency/throughput/resource conditions,
repeatability, and all failures. Thresholds proposed in the report (such as
90/95% or ±2 seconds) remain provisional until the gold protocol and workload
are observed.

### Gate 1 — stratified benchmark

Only if Gate 0 is diagnostic and reproducible, expand to a locally inventoried,
stratified archive slice (the report's 10-hour composition is a hypothesis, not
an observed inventory). Freeze source-level partitions to prevent duplicate or
near-duplicate leakage. Add modality/provider arms one at a time, preserving
the same provenance, policy, and failure ledger.

### Gate 2 — archive-scale reliability

Only if measured volume, restart/failure behavior, or operational requirements
justify it, evaluate durable orchestration, leases, chunk resume, Drive/cache
materialization, vector persistence, editing/QC, and UI/export. These are
future-scope hypotheses, not Gate-0 dependencies.

## 14. Benchmark and acceptance-gate questions

- What is the primary estimand: retrieval hit/recall, ranking quality, temporal
  localization, editorial usefulness, or an explicitly staged set of estimands?
- What is the unit of evaluation: source occurrence, revision, segment/window,
  or relation group? Can a duplicate relation count as a hit without inflating
  diversity or leakage?
- Who creates gold labels, with what uncertainty, and how are ambiguous/no-hit
  queries represented?
- Are train/tune/test partitions source-disjoint and robust to transformed or
  partial duplicates?
- Which baseline is frozen before adding fusion, ASR, provider fallback, or a
  vector DB?
- Are timing thresholds stated in a named time domain and measured against gold
  bounds rather than provider semantic estimates?
- Are cost, egress, memory, hardware, throughput, retries, cache hits, and
  failures recorded per arm?
- What constitutes a failed gate, a repeat, a rollback, or a retained partial
  artifact?
- Are editorial/QC judgements separate from technical retrieval metrics and
  labeled as `EDITORIAL_INFERENCE` where appropriate?

## 15. Security, privacy, and reuse constraints

- Treat child/student or otherwise sensitive media as protected until an
  explicit source-policy record says otherwise. File location, filename, Drive
  access, or “personal use” is not consent.
- Fail closed when sensitivity, consent, purpose, provider, artifact type,
  retention, or egress authorization is unknown or expired.
- Decide and record policy before frame extraction, proxy creation, transcript
  generation, embedding, or cloud upload. A provider seeing media is an egress
  event, not `VISUALLY_OBSERVED` evidence.
- Keep browser clients free of provider keys; use server/local secret stores and
  redact keys from logs, errors, traces, and cached payloads.
- Bind raw and derived artifacts to source revision and retention/deletion
  policy. Do not create untracked copies in preview, debug, or provider caches.
- Preserve original media and reference snapshots; do not mutate external trees,
  rewrite source files, or silently replace evidence with a normalized copy.
- Before reusing code, verify license, notice, attribution, network/service
  obligations, and whether the intended boundary is `WRAP`, `ADAPT`,
  `REIMPLEMENT`, or `BENCHMARK`. No Phase-0.5 memo is a legal clearance.

## 16. Ranked unresolved questions

1. What single identity/event contract joins source revision, run, assertion,
   derived artifact, vector, and benchmark record?
2. What is the exact Gate-0 corpus/query/gold protocol and primary estimand?
3. Which evidence classes and audio/ASR provenance dimensions are canonical?
4. What typed time-domain contract prevents semantic-to-PTS coercion?
5. What policy decision is required before any materialization or egress?
6. Which one local retrieval baseline can actually run on the target machine,
   and what are its measured resource conditions?
7. What duplicate/partial relation rules protect benchmark leakage and diversity?
8. When, based on observed volume/faults, is a vector DB or durable scheduler
   justified?
9. Which provider capability arms are comparable under the same task contract?
10. What deterministic refinement and edit/QC evidence is needed before any
    timeline/export claim is allowed?
11. Which Google UI concepts survive after removing client-side credential and
    Gemini coupling?
12. What source/license/retention decisions are required for each reusable
    component and artifact class?

## 17. What Astra should NOT spend time rediscovering

Unless a local verification command shows inconsistency, Astra should not repeat:

- The Phase-0 report identity, reading order, reference manifest, per-source
  NOTES, report integrity hash, or the fact that `implementation-spec-v1.1.md`
  is a pending stub.
- The Phase-0 repository boundary: no production `src/` implementation, ignored
  external trees, canonical Google snapshot location, and no tracked secrets.
- The static contents and provenance of the twelve Phase-0.5 memos and six
  cross-critiques; use their exact paths and cited source revisions.
- The conclusion that no provider, model, price, FPS, quality, or archive-scale
  runtime result has been measured in this workspace.
- The distinction between a Google UI snapshot and a provider-neutral runtime,
  or between VDF relation evidence and canonical-source truth.
- The Phase-0 verifier, secret scan, and report-integrity checks once the final
  commit records their current output.

Avoidance of rediscovery does not prohibit Astra from independently challenging
these conclusions when a new command, fixture, source revision, or runtime
experiment provides contrary evidence.

## 18. What Astra must independently challenge

Astra must challenge, rather than rubber-stamp:

- Whether the Gate-0 local retrieval hypothesis measures a real user decision
  and whether 20+ queries and the proposed slice are adequate.
- Whether the chosen baseline, gold labels, duplicate policy, denominators, and
  thresholds make the benchmark leakage-safe and statistically interpretable.
- Whether the proposed identity/event join is truly single-source-of-truth and
  can rebuild every projection without hidden mutable state.
- Whether the evidence classes and timing types prevent semantic/provider claims
  from authorizing technical cuts or factual search results.
- Whether local, DeepSeek, and Gemini arms are comparable on modality, output,
  privacy, cost, and failure semantics rather than only headline quality.
- Whether the source policy can be enforced before any materialization and
  whether logs/caches/debug artifacts create untracked egress.
- Whether VDF, FFmpeg, embedding runtimes, OTIO/Premiere, and Google UI ideas
  are legally and operationally reusable at the proposed boundaries.
- Whether durable orchestration, vector persistence, edit/QC, and UI belong in
  a later gate or have become accidental prerequisites.
- Whether every “freeze” is an invariant and every model/provider/renderer
  choice remains reversible until measured evidence supports promotion.

## Evidence ledger and completion state

The first wave contains twelve output files with exact source/path provenance;
the second wave contains six cross-critiques. The full list is discoverable with
`find docs/research/pre-astra -maxdepth 2 -type f -print | sort`. The memos use
the project's evidence vocabulary (`OBSERVED`, `INFERENCE`, `UNVERIFIED`,
`NOT_OBSERVED`, `RECOMMENDATION`) and keep it distinct from assertion evidence
classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `EDITORIAL_INFERENCE`).

This synthesis intentionally does not update the implementation specification.
The next authorized step is the Astra architecture audit and design synthesis,
followed by a new decision log and implementation-spec revision only if Astra
resolves the contradictions and passes the stated gates.
