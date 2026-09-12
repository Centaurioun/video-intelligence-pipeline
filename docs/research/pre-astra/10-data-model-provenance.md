# Pre-ASTRA design-question memo: data model and provenance

**Status:** Design-question memo; not an approved schema or implementation specification.

**Scope:** Minimum provenance-bearing entities and identity rules for the Phase-0
archive/search PoC. This memo challenges the v1.0 report's proposed segment
record and records what should be frozen, what should stay extensible, and what
is still unverified. It does not authorize a database, vector store, provider
adapter, or production data model.

## 1. Position

The v1.0 report is right to require provider independence, explicit evidence
classes, PTS/timebase retention, and provenance for every AI result
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:178-250, 678-741,
2241-2275`). Its proposed canonical segment JSON is not yet safe as a
canonical data model (`Video_Intelligence_Pipeline_Raporu_v1.0.md:1430-1486`).

The main issue is not that the example has too few fields. It collapses several
different identities and claims into one mutable object:

* a Drive object and a particular byte revision;
* a source occurrence and the same bytes found elsewhere;
* a semantic candidate window and a deterministic edit boundary;
* a VDF similarity relation and a human-approved canonicalization decision;
* a provider/model observation and an editorial inference; and
* a normalized projection and the raw evidence from which it was derived.

Those are different lifecycles. A future schema should make the distinctions
possible before choosing table names or storage technology.

## 2. Evidence from the workspace

### EVIDENCE — what is directly supported

1. The report says the core must survive provider changes and lists IDs,
   source path/hash, timing, embeddings, transcript, description, quality,
   editorial score, and source provenance as shared data
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:178-205`). It also mandates the
   four evidence classes used in this memo: `MEASURED`, `MATCHED`,
   `VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:209-250`).

2. The report's inventory boundary includes duration, frame rate, timebase,
   frame count, stream metadata, and creation metadata, and explicitly warns
   against deriving VFR timing from `frame / fps`
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:676-705`). It also requires
   original-source refinement after proxy analysis
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:731-741`).

3. The report identifies the intended processing stages as inventory, duplicate
   matching, canonical mapping, segmentation, embeddings, and enrichment, but
   separately states that automatic deletion is not appropriate
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:709-727,
   895-920`). The lifecycle list in the report is useful operational state, but
   it is not by itself a provenance model
   (`Video_Intelligence_Pipeline_Raporu_v1.0.md:1886-1905`).

4. The reference pack supplies concrete counterexamples to path- or ordinal-
   based identity. VDF's generated `GroupId` is not demonstrated as stable
   across runs, and its caches are keyed by path/size/mtime rather than
   canonical provenance (`reference-pack/videoduplicatefinder/NOTES.md:25-28,
   74-88`). The content-recommendation sample derives IDs from relative
   path/S3 key and stores no source checksum or revision
   (`reference-pack/twelve_labs_content_recommendation/NOTES.md:70-85`).
   Creator Discovery uses title plus segment ordinal and omits content hash,
   source revision, provider namespace, PTS/FPS/timebase, evidence frames, and
   model revision (`reference-pack/creator_discovery/NOTES.md:89-106`).

5. The multimodal-search reference demonstrates a useful separation of visual,
   audio, transcription, and fingerprint artifacts, but its numeric seconds are
   explicitly semantic boundaries rather than frame evidence
   (`reference-pack/multi_modal_video_search/NOTES.md:26-45,
   73-87`). The indexing-tooling reference shows why process/UI state, cleanup,
   and provider task completion are not durable provenance; source hashes,
   idempotency records, and resumable jobs were not observed
   (`reference-pack/indexing_tooling/NOTES.md:67-83`).

### INFERENCE — implications for the audit

The minimum model should be an append-only evidence graph with normalized
projections, not a single mutable `segment.json`. A vector index, search result,
or UI timeline can be a projection of that graph. It should not be the source
of truth for media identity or evidence.

### UNVERIFIED — do not silently assume

The workspace has not yet verified Google Drive API revision retention,
availability of a trustworthy checksum for every media type, permission to
read all cloud-only bytes, provider raw-response retention, or the storage and
cost envelope for retaining sampled frames. These are gates for the
implementation specification, not reasons to invent fallback identities.

## 3. Challenge to the proposed canonical segment JSON

The following issues are design questions, not an instruction to patch the
report.

| Report element | Why it is insufficient as canonical identity/evidence | Design question |
| --- | --- | --- |
| `SEG_001234`, `VID_00042` | Sequential labels have no collision or rerun semantics. A segment ordinal is not a stable identity when segmentation changes. | Are record IDs opaque, content-derived, or both? What is the idempotency key for a rerun? |
| `canonical_video_id` beside `video_id` | The example makes canonicality look like an intrinsic property of one file. A match can be many-to-many, disputed, or revised after human review. | Should canonicality be a reviewed relation/decision rather than a copied column? |
| `source.path`, `drive_id`, `sha256` | Path changes are not content changes; a Drive file ID is a locator for an object, not necessarily the bytes that were analyzed; a hash without capture/revision context does not prove which source revision was read. | Which source occurrence, Drive revision, byte hash, and capture event are required together? |
| `fps`, `vfr`, dimensions in `source` | These are measurements of a particular media revision/stream and tool run. They can be stale or ambiguous if a proxy is substituted. | Which measurement artifact, stream, timebase, and analyzed bytes do these values belong to? |
| `start_sec`, `end_sec`, `precision` | `semantic-window` is a useful label, but the example does not identify whether seconds came from a provider, transcript, sample grid, proxy, or deterministic PTS conversion. | How are semantic intervals, measured PTS/frame bounds, and proxy-to-source mapping represented without implying edit accuracy? |
| `semantic` and `editorial` | They are detached from the provider/model/prompt/sampling run. A later rerun can silently overwrite a prior observation or score. | Are observations immutable assertions linked to an analysis run, with current values only as a projection? |
| `evidence_frames: [31.0, ...]` | Floats are not frame identities. They omit source revision, stream, frame number/PTS, extraction settings, proxy hash, and whether the frame was actually sent to the model. | What minimum frame manifest is needed to replay or audit an observation? |
| `duplicate_group` | A scalar cannot represent pairwise direction, partial overlap, match method, threshold, run, score, uncertainty, or a later human decision. | What relation records the match, and what separate decision (if any) promotes it to a canonical mapping? |
| `embedding_id` | It does not identify modality, model, vector dimension/metric, normalization, source window, or creation run. | Are embeddings derived artifacts with their own immutable provenance rather than fields on the segment? |

The report's own references support these objections: one sample supplies
placeholder `0`–`30` seconds when timing is absent
(`reference-pack/twelve_labs_content_recommendation/NOTES.md:47-51,
70-85`), while another reports ambiguous percentage-versus-seconds handling
and stale inference caches (`reference-pack/creator_discovery/NOTES.md:91-106`).

## 4. Minimum conceptual entities (before choosing a schema)

The following is the smallest useful conceptual set for Phase 0. Names are
deliberately provisional; this is not a final table or JSON contract.

| Conceptual entity | Responsibility | Minimum provenance question it must answer |
| --- | --- | --- |
| **Source occurrence** | An externally located media object, such as a Google Drive file, including provider/account scope and locator snapshot. | Which external object did we intend to read, and what path/folder context was observed? |
| **Source revision / capture** | The exact byte revision made available to analysis, with capture time, byte size, cryptographic content hash, and source-revision locator when available. | Which bytes were actually analyzed, and can another run distinguish them from a later revision or a duplicate occurrence? |
| **Measurement observation** | Immutable deterministic output such as ffprobe JSON, stream metadata, PTS/timebase facts, or a proxy mapping. | Which tool/version measured this value against which source revision and stream? |
| **Match relation** | A directed or undirected claim that two source revisions are equal, altered, partial, or otherwise related, including method, settings, score, and run. | What exactly was matched, by which run, with what uncertainty, and has anybody reviewed it? |
| **Temporal window** | A semantic candidate or deterministic refined interval tied to one source revision, stream, and segmentation/refinement run. | Is this a model/sample-grid interval or a measured PTS/frame interval, and what source bytes do the bounds refer to? |
| **Analysis run** | One provider/tool invocation context: role, implementation, model release, prompt, sampling, input manifest, output contract, and attempt. | Can a result be reproduced, compared, invalidated, and attributed without relying on mutable provider defaults? |
| **Evidence artifact / assertion** | Raw response or a typed claim derived from it, with one of the four evidence classes and links to the source/run/artifact. | Which exact evidence supports this individual value, and is it measured, matched, observed, or inferred? |

Transcripts, embeddings, editorial scores, crop suggestions, search rankings,
and edit plans should initially be treated as typed evidence artifacts or
derived projections over these concepts. They may become specialized entities
only when their lifecycle, retention, query, or update behavior justifies it.
The report's proposed `videos`, `segments`, `duplicates`, `transcripts`,
`analyses`, and `edit_history` list is therefore a useful inventory of concerns,
not evidence that six top-level tables are the right boundary
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:819-839`).

### RECOMMENDATION — keep source identity and claims separate

Do not put a mutable “current description,” “canonical video,” or “best score”
on the source revision itself. Keep immutable observations and relations, then
derive a current projection for search or UI. A projection can be rebuilt after
reindexing; raw evidence and identity cannot safely be reconstructed from it.

## 5. Stable identity and source/hash rules

### EVIDENCE

The report proposes `source_hash`, `drive_id`, and incremental `size`/`mtime`/
`SHA256 or fast hash`, but does not distinguish a source locator from a byte
revision (`Video_Intelligence_Pipeline_Raporu_v1.0.md:192-205,
1909-1923,
1927-1951`). The references repeatedly show that path/S3/title-derived IDs
change on rename or collide on same-title reingestion
(`reference-pack/twelve_labs_content_recommendation/NOTES.md:70-85`,
`reference-pack/creator_discovery/NOTES.md:89-106`).

### RECOMMENDATION — use separate identity layers

1. **Source-occurrence identity:** an opaque ID for the Drive object in its
   provider/account/tenant scope. Store Drive file ID and observed path/folder
   as locator metadata, not as the byte identity. A moved or renamed file should
   not become a new media occurrence solely because its path changed.

2. **Source-revision identity:** an opaque ID for the particular revision/capture
   that was read. Bind it to the external revision identifier when available,
   capture timestamp, byte size, complete SHA-256 (or another explicitly
   approved cryptographic digest), and a verification status. If the same bytes
   occur at two Drive locations, they may share a content digest but remain two
   source occurrences until a `MATCHED` relation says how they relate.

3. **Content identity:** a digest-based value for byte equality, separate from
   source occurrence and lineage. A content digest can support dedupe but cannot
   by itself say which occurrence is preferred, which edit history is valid, or
   which bytes were actually available when an analysis ran.

4. **Derived-artifact identity:** proxies, extracted frames, transcripts,
   embeddings, raw provider responses, and normalized exports each need their
   own content hash and producer/run link. A proxy hash must never replace the
   original-source hash.

5. **Record/run identity:** analysis runs and evidence records should use opaque
   collision-resistant IDs (or a documented deterministic namespace) and retain
   an idempotency key. Sequential display numbers may exist only as labels.

### Hash policy questions

* A fast hash may be an intake shortcut for deciding what to hash next, but it
  must not be the canonical content identity until collision and verification
  policy is approved.
* A hash must state what was hashed: original bytes, downloaded bytes, proxy,
  frame manifest, prompt, raw response, or normalized payload. `sha256` without
  an object type is ambiguous.
* The transfer verifier should compare source locator/revision metadata with the
  downloaded-byte digest when possible. “Drive ID present” is not proof that the
  bytes used by ffprobe came from that Drive revision.
* `mtime` and path are useful change-detection hints and audit context, not
  canonical identity.

### UNVERIFIED

Whether every Drive media object exposes a stable revision ID, whether revisions
remain downloadable after later edits, and whether a server-side checksum is
available for all relevant video files must be tested against the actual account
and media slice. The model must represent “checksum unavailable” as an explicit
state, not substitute path or filename.

## 6. Evidence classes must bind to individual assertions

### EVIDENCE

The report correctly names four classes, but its example stores only broad
`technical`, `visual`, and `editorial` labels next to a segment
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:1473-1479`). This is too coarse for
mixed claims. VDF offsets are explicitly approximate matched seconds, not
frame-accurate cuts (`reference-pack/videoduplicatefinder/NOTES.md:43-49,
74-87`), and multimodal sample timestamps are semantic intervals
(`reference-pack/multi_modal_video_search/NOTES.md:26-38`).

### RECOMMENDATION — assertion-level evidence envelope

Every nontrivial value should be traceable to an assertion envelope containing,
at minimum, the value, evidence class, source-revision/window link, producer or
run link, creation time, evidence-artifact links, and a status such as verified,
uncertain, or `NOT_OBSERVED`. Confidence may be useful, but confidence cannot
replace evidence class or source provenance.

The four classes should mean:

* **`MEASURED`** — deterministic observation by a named tool against specified
  bytes/stream, such as ffprobe duration, codec, frame/PTS data, or a verified
  hash. A calculation from measured values should identify its derivation rather
  than masquerade as a direct measurement.
* **`MATCHED`** — output of a comparison/matching procedure, such as exact,
  altered, or partial-copy relation and approximate offset. It is evidence of a
  relation, not a canonicalization decision and not a frame-accurate edit point.
* **`VISUALLY_OBSERVED`** — content claim grounded in frames or video actually
  presented to a model/human. It must link to the exact input sampling manifest;
  “the model analyzed the video” is not enough if only selected frames were
  shown.
* **`EDITORIAL_INFERENCE`** — a preference, score, recommendation, or judgment
  derived from observations and/or a rubric, such as hook, highlight, ending,
  crop suitability, or quality. It is revisable and must not overwrite the
  underlying observation.

This also means a segment can legitimately have several assertions for the same
semantic field from different runs. “Current” is a query/projection policy, not
an overwrite operation.

## 7. Timing and evidence-frame retention

### RECOMMENDATION

Treat timing as a typed assertion with a declared basis:

* **Semantic candidate interval:** provider-, transcript-, sample-grid-, or
  segmentation-derived seconds. Useful for retrieval and review; not a cut.
* **Measured source interval:** source stream, PTS/timebase, frame index where
  available, and deterministic extraction/refinement tool. This is the only
  class eligible to support a frame/PTS-level edit decision.
* **Proxy interval:** an interval observed on a proxy, linked to the original
  source revision and a verified mapping artifact. It must not silently become a
  source interval.

An `evidence_frames` list of floats is not enough. The minimum retained sampling
manifest should identify the source/proxy revision hash, stream, requested
sampling plan, actual frame index/PTS or timestamp for every input, extraction
tool/version, dimensions, and an artifact hash. Retaining the actual sampled
images is a storage/privacy decision, but if they are not retained, the claim
should disclose that the visual evidence is not independently replayable. Raw
frame artifacts are especially valuable for disputed candidates and should be
retained under an explicit retention policy rather than committed to Git.

The report's target of semantic candidate accuracy and separate frame/PTS
refinement is directionally correct, but these should remain separate benchmark
outcomes (`Video_Intelligence_Pipeline_Raporu_v1.0.md:2152-2169`).

## 8. Provider, model, prompt, sampling, and version provenance

### EVIDENCE

The report requires provider, model, model version, prompt version, sampling
rate, source frames, analysis date, and schema version
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:2241-2275`). It also identifies
model changes and prompt changes as reindexing risks
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:2233-2237`).

### RECOMMENDATION — provenance for each run, not just each segment

An analysis/run record should be able to answer all of the following without
reading mutable provider defaults:

* provider role and provider product/API family (without making the provider
  list a frozen enum);
* exact model identifier, release/version, adapter/client revision, and local
  runtime/tool versions;
* prompt template identifier, revision, and content digest; preserve the exact
  non-secret prompt/input contract where policy permits;
* source-revision hash and temporal-window/input manifest hashes;
* sampling plan: requested rate, actual samples, frame-selection method,
  resolution, modality inputs, chunk/window policy, and random seed if any;
* output schema/contract version, parser/normalizer revision, and raw response
  artifact hash;
* attempt, retry, completion/capture times, status, and non-secret request
  parameters; usage/cost when available;
* for embeddings: modality, vector space/model, dimension, metric,
  normalization, segmentation configuration, and index namespace;
* for deterministic tools: tool binary/version, command profile, stream
  selection, and relevant configuration digest.

The provenance envelope should be immutable. A re-run with a new prompt,
sampling profile, model, or source revision creates a new run and new assertions;
it does not update the old run in place.

### INFERENCE

The report's `provider: "local"` is a role label, not sufficient provenance.
“Local” could mean several model families, quantizations, runtimes, and
sampling implementations with materially different output. Provider names,
model catalogs, vector dimensions, and prompt taxonomies should therefore be
extensible metadata, not the identity of a source or window.

## 9. Raw evidence retention and normalized projections

### EVIDENCE

The reference-pack policy intentionally excludes raw third-party snapshots,
media, credentials, and generated artifacts from Git while preserving source
identity, analyzed SHA, selected paths, and notes
(`reference-pack/README.md`, `reference-pack/selection-manifest.json`,
`reference-pack/multi_modal_video_search/NOTES.md:67-71`). The workspace also
requires source-media preservation and prohibits keys, caches, and vector stores
in the repository (`AGENTS.md:7-9`).

### RECOMMENDATION

Retain raw evidence outside the repository in an immutable or append-only
artifact location, linked by content hash and run ID. The minimum raw set for a
reproducible candidate audit is:

* source locator/revision/capture record and the original-byte hash status;
* raw ffprobe/deterministic inspection output;
* raw VDF (or other matcher) output plus settings and tool revision;
* proxy-generation and timestamp-mapping manifests;
* frame/sample manifest and, where policy permits, selected input frames;
* raw provider response, transcript response, or structured model output;
* prompt/input contract and parser/normalizer version;
* embedding metadata and a reference to the vector artifact, if produced;
* normalized assertions and their links back to the raw artifacts.

Raw artifacts should be immutable, content-addressed, and independently
reproducible where possible. Normalized fields are a convenience projection and
may be regenerated. If secrets appear in provider responses or prompts, the
stored audit copy must be redacted according to the security policy; credentials
must never be copied into the repository. Redaction itself should be recorded as
an artifact transformation so that “raw” does not falsely imply byte identity.

Preserve the source media and its external locator; do not create a repository
copy merely to satisfy provenance. A missing/unavailable raw artifact should be
represented as `NOT_OBSERVED` or “not replayable,” not filled with a guessed
value.

## 10. What to freeze versus what to keep reversible

### RECOMMENDATION — freeze before implementation

These are contract-level invariants, not vendor choices:

1. The four evidence classes and their meanings.
2. Separate source occurrence, source revision/bytes, derived artifact, run,
   assertion, temporal window, and match relation concepts.
3. Stable identity rules: no sequential IDs as canonical identity; explicit
   distinction among locator, revision, content digest, and lineage/match.
4. Immutable run provenance, raw-artifact links, and append-only assertion
   semantics.
5. Timing vocabulary that separates semantic intervals, proxy intervals, and
   measured PTS/frame bounds; no semantic timestamp may be called frame-accurate.
6. Explicit `NOT_OBSERVED`/uncertain states and a non-destructive source-media
   policy.
7. A versioning rule for the core contract, provenance envelope, and extension
   namespaces.

### RECOMMENDATION — keep reversible through the PoC

Do not freeze these until benchmark evidence and implementation audit exist:

* Google Drive caching/download topology and exact revision API strategy;
* SQLite versus another metadata store, Qdrant/LanceDB/vector backend, or a
  cloud object store;
* provider/model names, model size/quantization, vector dimensions, modality
  count, and fusion method;
* segmentation algorithm, fixed duration, overlap, FPS, and motion-aware
  sampling profile;
* score ranges, editorial taxonomy, ranking weights, confidence calibration,
  and “canonical” promotion rules;
* transcript, embedding, edit-history, and search-result physical table
  boundaries;
* raw-frame retention duration and whether all sampled images or only selected
  candidate evidence are kept.

### Extensibility rule

Allow provider-, model-, profile-, and domain-specific fields only in explicitly
versioned namespaces linked to the run and source/window. Extensions may add
claims; they may not redefine the four evidence classes, source identity,
timing basis, or provenance links. Unknown extension payloads should remain
preserved as raw artifacts even if the current normalizer does not understand
them.

## 11. Open questions and audit gates

1. **Drive identity:** Which account/tenant scope and revision metadata can be
   read reliably, and how is a cloud-only object verified after local capture?
2. **Hashing:** What is the smallest archive slice on which full-byte hashing,
   transfer verification, and re-hash-on-change can be measured?
3. **Canonicalization:** Which VDF match classes, thresholds, and human review
   state permit a preferred-source projection without implying deletion? The
   report itself flags false duplicate risk (`Video_Intelligence_Pipeline_Raporu_v1.0.md:2177-2183`).
4. **Timing:** What evidence is required to promote a semantic candidate to a
   deterministic frame/PTS interval under VFR and proxy workflows?
5. **Replayability:** Which raw frames and provider responses can be retained
   within privacy, cost, and storage limits while still supporting disputes?
6. **Idempotency:** What exact tuple prevents duplicate work while allowing a
   deliberate re-run after a source, prompt, model, sampling, or parser change?
7. **Projection validity:** How are stale embeddings, scores, and caches
   invalidated when the source revision or analysis run changes? The creator
   reference shows this failure mode is real (`reference-pack/creator_discovery/NOTES.md:91-106`).

### Gate for the next implementation-spec revision

Before code or a production schema is approved, the architecture audit should
produce: (a) a small real-media identity fixture with Drive/source-revision/hash
cases, (b) one duplicate/partial-match fixture with human review state, (c) one
semantic-window plus deterministic-refinement fixture, and (d) one raw-provider
evidence fixture whose prompt, sampling manifest, model/version, and normalized
assertions can be traced end to end. Until those fixtures exist, fields that
look convenient in the report's JSON should remain design questions.

## 12. Citation ledger

The principal evidence used here is local and pinned:

* `Video_Intelligence_Pipeline_Raporu_v1.0.md:178-250, 676-741, 819-839, 1430-1486, 1886-1951, 2152-2275`
* `AGENTS.md:7-18`
* `reference-pack/videoduplicatefinder/NOTES.md:25-28, 43-49, 74-88`
* `reference-pack/twelve_labs_content_recommendation/NOTES.md:47-57, 70-85`
* `reference-pack/creator_discovery/NOTES.md:89-108`
* `reference-pack/multi_modal_video_search/NOTES.md:26-45, 67-87`
* `reference-pack/indexing_tooling/NOTES.md:67-83`
* `reference-pack/README.md`
* `reference-pack/selection-manifest.json`

Claims about live Drive behavior, provider availability, runtime performance,
storage cost, and raw-artifact retention are intentionally left `UNVERIFIED`.
