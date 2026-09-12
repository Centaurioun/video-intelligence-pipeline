# Wave-1 Cross-Critique: Temporal Model, Benchmark, and Provenance

**Status:** Cross-critique only; not an implementation specification, schema
approval, benchmark authorization, or production change.

**Reviewed inputs:**

- `docs/research/pre-astra/02-temporal-segmentation.md`
- `docs/research/pre-astra/09-benchmarking.md`
- `docs/research/pre-astra/10-data-model-provenance.md`
- `Video_Intelligence_Pipeline_Raporu_v1.0.md`
- `docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md`

## Outcome

The three memos share the important safety boundary that a semantic candidate
is not a frame-accurate cut. They do not yet define one composable temporal
contract. The main blockers are:

1. the same `start_sec`/`end_sec` shape is used for semantic windows, gold
   annotations, duplicate offsets, and proposed source ranges without a
   required time-domain/type discriminator;
2. one record-level `evidence_class` or `technical`/`visual`/`editorial` map is
   still used where the claims are assertion-level and heterogeneous;
3. temporal segmentation includes an OTIO/sidecar round-trip gate, while the
   benchmark memo explicitly excludes frame-accurate editing;
4. temporal windows use exact source revisions, but benchmark records and
   partitioning use a scalar `canonical_source_id` that the provenance memo
   says is a mutable relation/projection;
5. shot-boundary promotion, motion-adjusted-window lineage, and the handoff
   from candidate review to source refinement have no shared interface; and
6. the timing gates are not aligned: the temporal memo lists tIoU 0.10/0.25/0.50,
   the benchmark memo lists 0.30/0.50/0.70, and “within ±2 seconds” is not
   defined consistently as event, interval, or per-boundary error.

Until these are resolved, `DANCE_HYBRID_V0`, the 2–6 second/20–30% profile,
the canonical-source partition key, and numerical acceptance gates should not
be frozen. The architecture brief explicitly requires an auditable synthesis
before a benchmark harness, schema, export path, or provider adapter is built
(`docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md:31-46,59-63`).

## 1. Evidence boundary and review labels

The labels in this file mean:

- **OBSERVED** — directly stated in a reviewed memo, the authoritative report,
  the architecture brief, or a cited curated reference note.
- **INFERENCE** — a compatibility or failure consequence derived from those
  observations; it is not a measured quality result.
- **UNVERIFIED** — requires a real-media fixture, annotation, tool/provider
  run, or export test that has not been performed.
- **RECOMMENDATION** — a contract or next decision proposed by this critique.

The report's 2–6 second windows and 20–30% overlap are explicitly proposals,
not measurements (`docs/research/pre-astra/02-temporal-segmentation.md:25-28`;
`Video_Intelligence_Pipeline_Raporu_v1.0.md:777-815`). The benchmark memo also
states that no harness, provider run, annotation session, media download, or
timestamp validation has been performed (`docs/research/pre-astra/09-benchmarking.md:617-625`).
Consequently, this review does not treat a profile, threshold, source mapping,
or edit round-trip as verified behavior.

## 2. Critical incompatibilities

### T1 — One interval shape represents four incompatible timing claims

**🔴 OBSERVED.** The temporal memo distinguishes a semantic candidate interval
from a deterministic source range and separately names semantic, measured, and
proxy timing (`docs/research/pre-astra/02-temporal-segmentation.md:241-279,295-360`).
The provenance memo makes the same distinction and adds a match-offset type
(`docs/research/pre-astra/10-data-model-provenance.md:253-279`). However, the
benchmark's gold records and ranked candidate records both use bare
`start_sec`/`end_sec` fields (`docs/research/pre-astra/09-benchmarking.md:163-188,257-280`),
and its machine-readable result shape repeats the same fields with only a
single `timestamp_precision` column (`docs/research/pre-astra/09-benchmarking.md:561-579`).

**INFERENCE.** A consumer cannot tell whether `31.0–35.0` is a generated
semantic window, a human semantic gold interval, a provider-returned interval,
a VDF matched offset, a proxy interval, or a PTS-derived source range. The
fields can therefore pass a matched offset into tIoU as if it were a semantic
prediction, or pass a semantic candidate to an edit exporter. A decimal value
does not resolve the ambiguity; the curated multimodal-search note explicitly
describes its seconds as semantic rather than frame evidence
(`reference-pack/multi_modal_video_search/NOTES.md:22-38`).

**RECOMMENDATION.** Use a typed temporal assertion/interval contract with at
least:

```text
interval_id
interval_kind       # GOLD_SEMANTIC | GENERATED_WINDOW | MATCH_OFFSET |
                    # PROXY_INTERVAL | REFINED_SOURCE
source_occurrence_id
source_revision_id  # nullable only with explicit NOT_OBSERVED state
stream_index
start_value, end_value
time_domain         # provider_sec | analysis_grid_sec | source_sec |
                    # source_pts | validated_frame
precision_status    # semantic-window | matched-offset | pts | frame | unavailable
basis_run_id / profile_id / detector_id
parent_interval_ids
uncertainty_or_acceptable_interval
evidence_assertion_ids
```

`start_sec` and `end_sec` can remain a derived convenience projection, but
they must not be the interchange contract or the sole benchmark key.

### T2 — Record-level evidence labels misclassify heterogeneous fields

**🔴 OBSERVED.** The temporal memo's illustrative generated window labels its
technical values `MEASURED` and its visual values `VISUALLY_OBSERVED`, even
though the example contains no actual frame manifest and has null PTS bounds
(`docs/research/pre-astra/02-temporal-segmentation.md:171-198`). The same memo
later says that if only a semantic provider interval was received,
`analysis_frame_refs` must be `NOT_OBSERVED`, and that unseen onsets must not
be inferred (`docs/research/pre-astra/02-temporal-segmentation.md:243-263`).
The benchmark assigns one `evidence_class` to a candidate interval that also
contains source IDs, bounds, ranking, and score
(`docs/research/pre-astra/09-benchmarking.md:257-280`). The provenance memo
explicitly rejects this coarse treatment and requires assertion-level evidence
links (`docs/research/pre-astra/10-data-model-provenance.md:211-251`).

**INFERENCE.** The time at which a frame was extracted can be `MEASURED`, the
action visible in that frame can be `VISUALLY_OBSERVED`, and the decision that
the interval is a useful hook can be `EDITORIAL_INFERENCE`; none of those
classes describes the entire candidate record. A deterministic window
generator also does not make its semantic content measured. Conversely, a
human-observed onset does not make the timestamp frame-validated. A single
record-level label invites downstream code to overclaim the weakest or
strongest field.

**RECOMMENDATION.** Apply evidence classes to individual assertions, not to a
candidate row. At minimum, separate assertions for:

- technical source/stream/hash/PTS facts (`MEASURED` when actually measured);
- duplicate or partial-source relation and approximate offset (`MATCHED`);
- action/subject/scene claims grounded in supplied frames
  (`VISUALLY_OBSERVED`);
- hook, crop, completeness, or edit-role judgments
  (`EDITORIAL_INFERENCE`).

The assertion envelope should link the exact source revision, sampling or
measurement manifest, producer/run, artifact, status, and uncertainty as
recommended in `docs/research/pre-astra/10-data-model-provenance.md:223-250`.
If a generated window has no semantic observation, its visual assertion must
be `NOT_OBSERVED`; if its bounds are deterministic but only candidate-level,
that timing basis must remain `semantic-window` rather than silently becoming
frame evidence.

### T3 — Segmentation acceptance includes edit interchange that the benchmark excludes

**🔴 OBSERVED.** The temporal memo makes OTIO/sidecar round-trip and rendered
range agreement a proposed segmentation gate (`docs/research/pre-astra/02-temporal-segmentation.md:448-478`).
It also says that OTIO/Premiere import, relink, VFR behavior, and round-trip
precision are not observed (`docs/research/pre-astra/02-temporal-segmentation.md:362-446`).
The benchmark memo explicitly says its benchmark is not designed to establish
frame-accurate editing and lists retrieval, localization, provenance,
editorial utility, and cost as separate estimands
(`docs/research/pre-astra/09-benchmarking.md:32-61`). Its acceptance table has
no corresponding OTIO round-trip gate (`docs/research/pre-astra/09-benchmarking.md:510-535`).

**INFERENCE.** A provider/segmentation comparison can fail because of an NLE
projection or VFR interchange issue that is downstream of the segmentation
profile. Conversely, a semantic retrieval profile can appear to pass while an
unverified edit handoff fails. Mixing these outcomes produces an uninterpretable
winner and violates the benchmark's own separation of estimands.

**RECOMMENDATION.** Split the work into two explicitly linked tests:

1. **Segmentation/retrieval benchmark:** generated windows, semantic gold
   intervals, source identity, overlap redundancy, and candidate-level timing.
2. **Refinement/export fixture:** selected candidate → original-source PTS/frame
   refinement → sidecar/OTIO projection → relink/render QC.

The second fixture may be a prerequisite for edit export, but it should not be
an acceptance metric for provider retrieval or a segmentation-profile winner.
This preserves the report's semantic/deterministic separation
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:156-172,1621-1683`) while keeping
the export safety requirement visible.

### T4 — Timing gates are numerically and semantically inconsistent

**🔴 OBSERVED.** The temporal memo proposes tIoU at 0.10/0.25/0.50 and a
semantic candidate within the report's ±2-second hypothesis
(`docs/research/pre-astra/02-temporal-segmentation.md:460-478`). The benchmark
memo proposes tIoU at 0.30/0.50/0.70 and gives P90 onset/offset error ≤2 s as
an example interpretation (`docs/research/pre-astra/09-benchmarking.md:305-335`).
The report itself states only “semantic candidate ±2 seconds” and separately
requires a final frame/PTS refinement (`Video_Intelligence_Pipeline_Raporu_v1.0.md:2152-2169`).

**INFERENCE.** These could be complementary descriptive metrics, but neither
memo marks them as separate exploratory versus gate thresholds. A profile may
pass one document's temporal gate and fail the other's. “Within ±2 seconds”
could mean the event center, both boundaries, the whole interval, or an
annotator-accepted range; those have different difficulty and different
behavior for short events.

**RECOMMENDATION.** Before annotations or provider runs, publish one metric
matrix that names, for every threshold:

- the estimand (event hit, interval tIoU, onset error, offset error, or center
  error);
- the eligible timing type (`GOLD_SEMANTIC` vs `MATCH_OFFSET`, never refined
  frame claims in the semantic gate);
- treatment of ambiguous/acceptable intervals and missing timestamps;
- the primary threshold versus descriptive sensitivity thresholds; and
- separate strata for fast motion, VFR, and uncertain boundaries.

Do not freeze 0.10/0.25/0.50, 0.30/0.50/0.70, or ±2 s until this matrix is
pre-registered and the annotation protocol supports it.

### T5 — Exact source revision and canonical source are being used as if interchangeable

**🔴 OBSERVED.** Temporal windows are tied to `source_revision_id` and
`stream_index` (`docs/research/pre-astra/02-temporal-segmentation.md:171-195`).
The provenance memo distinguishes source occurrence, source revision/bytes,
content identity, and a reviewed match/canonicalization relation
(`docs/research/pre-astra/10-data-model-provenance.md:93-146,161-187`). It
also says canonicality should not be a mutable scalar on a source revision
(`docs/research/pre-astra/10-data-model-provenance.md:141-146`). Yet the
benchmark's primary candidate and gold units use `canonical_source_id` and
`asset_id` (`docs/research/pre-astra/09-benchmarking.md:153-188,257-280`), and
its leakage-safe split is defined by canonical source group and shoot/session
(`docs/research/pre-astra/09-benchmarking.md:92-112`).

**INFERENCE.** A result may be evaluated against a canonical group while its
interval actually belongs to a different derivative, proxy, or revision. A
changed or disputed match can silently change the split, gold mapping, or
diversity score without changing the analyzed bytes. This also prevents exact
source timing from being traced through the benchmark record to the source
revision and stream.

**RECOMMENDATION.** Make the exact source occurrence/revision the primary
temporal reference. Derive canonical/diversity views through a versioned
`MATCHED` relation plus any separate human decision. The benchmark adapter
should carry `source_revision_id` and `stream_index` on every interval, then
compute `canonical_source_id` only as a projection whose relation-manifest
revision is recorded. Partition locks should be based on a frozen, reviewed
relation graph, not an unqualified scalar ID.

### T6 — Shot-boundary promotion has no shared authority or evidence contract

**🟡 OBSERVED.** The temporal memo says detectors create candidate boundaries,
that a boundary used as a hard fence must be validated against the original
source and recorded as `MEASURED`, and that human confirmation is separate
(`docs/research/pre-astra/02-temporal-segmentation.md:124-152`). Its boundary
shape includes `status = candidate | confirmed | rejected`, but not a relation
to the review or to the deterministic measurement. The benchmark asks for
shot-boundary precision/recall against reviewed cut labels
(`docs/research/pre-astra/02-temporal-segmentation.md:460-465`) while its gold
protocol defines semantic event intervals and provenance relations, not a
shot-boundary annotation object (`docs/research/pre-astra/09-benchmarking.md:153-230`).
The provenance memo has measurement observations and temporal windows but no
specific boundary-review relation (`docs/research/pre-astra/10-data-model-provenance.md:119-130`).

**INFERENCE.** “Confirmed cut,” “detector boundary,” “reviewed shot
transition,” and “safe edit boundary” can be conflated. A visual shot change
may be measured at a PTS, but that does not establish a semantic label such as
“new exercise” or guarantee that a cut is editorially usable. Without an
authority transition, a window generator may fence on an unreviewed detector
false positive or treat a reviewed visual judgment as deterministic timing.

**RECOMMENDATION.** Define separate linked assertions:

```text
detected_boundary       # tool output; run/config linked
reviewed_shot_transition # human/adjudicated visual claim
measured_boundary_pts    # source-native technical measurement
fence_policy_decision    # profile decision to use/reject the boundary
```

Only the last decision should make a boundary a segmentation fence, and only
the measured assertion should supply source timing. Benchmark cut labels must
be first-class gold records with annotator/adjudication and uncertainty fields.

### T7 — Motion-adjusted windows lack a benchmark-visible lineage interface

**🟡 OBSERVED.** The temporal memo requires motion adjustment to stay inside a
shot fence, retain the original fixed window, record detector/threshold, and
keep parent-window lineage (`docs/research/pre-astra/02-temporal-segmentation.md:200-221`).
It also requires overlap suppression and measured/versioned suppression rules
(`docs/research/pre-astra/02-temporal-segmentation.md:223-239`). The benchmark
freezes a segmentation/window policy and requires extra sampling/refinement to
be declared as a separate configuration, but its candidate record has no
profile, parent, detector, suppression, or source-window lineage fields
(`docs/research/pre-astra/09-benchmarking.md:114-130,257-280`).

**INFERENCE.** A hybrid result cannot be compared with `FIXED_2/4/6` without
knowing whether it is a child of the same baseline, a replacement, or a new
candidate pool. Overlap suppression can also change Recall@K independently of
the segmentation model. An undisclosed motion pass or candidate suppression
step can confound segmentation quality with ranking policy.

**RECOMMENDATION.** The benchmark result must carry a stable `window_id`,
`profile_id`/profile digest, `parent_window_id` (when adjusted), detector and
threshold digests, and `suppression_policy_id`. Compare segmentation profiles
on the same source/query split with suppression held constant or report
suppression as a separate factor. The parent and child remain separate
intervals; no overlap merge is allowed to create an edit range.

### T8 — Duplicate offsets can enter temporal metrics or edit paths without a type barrier

**🟡 OBSERVED.** The benchmark correctly says approximate VDF offsets are
`MATCHED`, not frame-accurate, and keeps provenance metrics separate from
semantic retrieval (`docs/research/pre-astra/09-benchmarking.md:348-385`). The
provenance memo likewise defines match relations and says an approximate
offset is not a canonicalization decision or edit point
(`docs/research/pre-astra/10-data-model-provenance.md:119-130,231-239`).
However, the benchmark's machine record has `start_sec`, `end_sec`,
`duplicate_relation`, and one `evidence_class` in the same flat shape as a
semantic candidate (`docs/research/pre-astra/09-benchmarking.md:561-579`).

**INFERENCE.** A partial-source mapping can be accidentally scored as temporal
localization or passed to the candidate/editor flow as if it were a semantic
window. A `duplicate_relation` flag does not prevent a consumer from using the
same seconds for source extraction.

**RECOMMENDATION.** Keep matched offsets in a typed relation/interval with its
own source pair, direction, method, score, tolerance, and review status. The
semantic retrieval adapter must reject `MATCH_OFFSET` as a source-cut input;
the refinement adapter may consume it only as a starting hypothesis and must
emit a new `REFINED_SOURCE` assertion against the original revision.

### T9 — Candidate review, refinement, and edit selection are not connected by an interface

**🟡 OBSERVED.** The temporal memo says overlap candidates require source
refinement and an explicit editorial decision before becoming an edit range
(`docs/research/pre-astra/02-temporal-segmentation.md:223-239`), and its edit
plan includes a semantic candidate ID, refined PTS/frame bounds, and separate
crop/audio/caption references (`docs/research/pre-astra/02-temporal-segmentation.md:362-393`).
The benchmark defines a blinded candidate card and editorial rubric
(`docs/research/pre-astra/09-benchmarking.md:395-429`), while the provenance
memo treats editorial scores and edit plans as evidence artifacts/projections
(`docs/research/pre-astra/10-data-model-provenance.md:132-146,244-247`). None
defines the stateful link from ranked candidate to review, refinement, and
selected edit clip.

**INFERENCE.** The same candidate can receive a “would use” rating while still
having semantic-only timing, or a refined range can be created from a different
source revision than the reviewed preview. Without a join contract, editorial
utility, refinement success, and export QC cannot be reconciled.

**RECOMMENDATION.** Define a provider-neutral handoff, without implementing it
in Phase 0:

```text
ranked_candidate
  -> semantic_window (exact source revision/stream)
  -> editorial_review (rubric, reviewer, blinding, evidence links)
  -> refinement_request (source revision, candidate, method/config)
  -> refined_source_interval (PTS/frame, MEASURED, QC status)
  -> edit_selection / export_projection
```

The edit/export consumer must accept only `TIMING_PTS_MEASURED` or
`TIMING_FRAME_VALIDATED` with a verified source mapping; the temporal memo's
quarantine states remain the rejection boundary
(`docs/research/pre-astra/02-temporal-segmentation.md:346-360`).

### T10 — Provider and deterministic-tool provenance is distributed across incompatible fields

**🟡 OBSERVED.** The temporal memo puts detector/profile/model/sampling fields
on individual windows and requires versioned profiles
(`docs/research/pre-astra/02-temporal-segmentation.md:89-99,154-195,243-263`).
The benchmark freezes a source manifest, segmentation policy, provider/model,
prompt, runtime, cache state, query hash, and advertised timestamp precision
(`docs/research/pre-astra/09-benchmarking.md:114-130`). The provenance memo
requires an immutable analysis/run envelope for both providers and deterministic
tools, including input manifests, parser/config digests, raw response hashes,
and retries (`docs/research/pre-astra/10-data-model-provenance.md:281-324`).

**INFERENCE.** If the same detector/configuration is represented partly as a
window field, partly as a benchmark `config_digest`, and partly as a run record,
there is no authoritative answer to “which exact profile produced this interval?”
The benchmark also permits provider-specific internal implementations; if one
provider uses a different segmentation pool, provider quality is confounded
with candidate generation.

**RECOMMENDATION.** Introduce one conceptual `run_manifest` boundary: every
generated interval, measurement, provider observation, and benchmark result
references it. The manifest binds source revision/stream, profile/detector,
sampling, prompt/model/tool versions, input artifact hashes, output schema,
and retry/cache policy. Treat segmentation as an explicit experimental factor;
do not compare providers on undisclosed candidate pools. This is a provenance
interface, not permission to build a harness now.

## 3. Duplicated responsibilities and missing ownership boundaries

### 3.1 Segmentation versus benchmark gold annotation

**OBSERVED.** The temporal memo owns shot detection, window generation,
motion-aware adjustment, overlap suppression, and refinement
(`docs/research/pre-astra/02-temporal-segmentation.md:124-239,265-360`). The
benchmark memo defines gold intervals, reviewed boundaries, candidate matching,
tIoU, and duplicate-aware ranking (`docs/research/pre-astra/09-benchmarking.md:153-188,255-335`).
The provenance memo makes “temporal window” broad enough to include both a
semantic candidate and a deterministic refined interval
(`docs/research/pre-astra/10-data-model-provenance.md:119-130,253-279`).

**INFERENCE.** Without role names, the same `temporal window` can mean a
generated input, an annotation, a provider response, or a refined output. A
benchmark may accidentally evaluate generated windows against labels generated
by the same detector, or overwrite an earlier observation with a later profile.

**RECOMMENDATION.** Assign ownership by layer:

- **Temporal generation:** produces versioned candidate windows and lineage;
- **Annotation:** produces independent gold semantic intervals and shot-review
  labels, with uncertainty/adjudication;
- **Matching/provenance:** produces relation assertions and canonical views;
- **Refinement:** produces source-native PTS/frame assertions;
- **Benchmark:** consumes all of the above and reports metrics, but does not
  redefine source identity or mutate intervals;
- **Export/QC:** consumes only verified refined intervals and emits projections.

### 3.2 Canonicalization versus benchmark diversity collapse

**OBSERVED.** The benchmark collapses duplicate/derived assets for a
canonical/diversity view (`docs/research/pre-astra/09-benchmarking.md:266-280`),
while the provenance memo treats canonicality as a relation/decision and keeps
it out of source identity (`docs/research/pre-astra/10-data-model-provenance.md:141-187`).

**INFERENCE.** If the benchmark creates or updates the canonical mapping while
scoring, it can change the truth set and leak the evaluation policy into source
provenance. A diversity collapse is a reporting projection, not a canonical
source authority.

**RECOMMENDATION.** The match/relation manifest and its adjudication state must
be frozen before test scoring. The benchmark may derive raw and
canonical/diversity views from that manifest, but may not promote a candidate
to canonical or rewrite source lineage.

### 3.3 Refinement/export versus segmentation acceptance

**OBSERVED.** The temporal memo includes future export checks in its PoC gates
(`docs/research/pre-astra/02-temporal-segmentation.md:433-478`), while the
benchmark memo scopes acceptance to retrieval/localization/provenance/editorial/
resource outcomes and explicitly excludes frame-accurate editing
(`docs/research/pre-astra/09-benchmarking.md:32-61`).

**RECOMMENDATION.** Keep one cross-stage fixture requirement (“a selected
candidate must be traceable to a verified source range before edit export”),
but report export round-trip as a separate integration/QC result, not as a
segmentation/provider metric. A failed export should quarantine the edit path,
not retroactively change semantic retrieval scores.

## 4. Misclassified or underspecified evidence

### 4.1 Semantic time is not automatically visual observation

**OBSERVED.** The temporal memo uses `timing_evidence = VISUALLY_OBSERVED or
NOT_OBSERVED` for semantic candidate records, but also says provider-only
intervals have no frame references (`docs/research/pre-astra/02-temporal-segmentation.md:243-263`).
The provenance memo says `VISUALLY_OBSERVED` must be grounded in the exact
frames/video presented (`docs/research/pre-astra/10-data-model-provenance.md:240-243`).

**INFERENCE.** A provider's reported interval can be a semantic model output
without independently observed onset/offset evidence. The frames' measured
PTS and the action claim may be supported, while the interval boundary remains
semantic-only. `timing_evidence` should therefore not reuse the content-claim
class.

**RECOMMENDATION.** Track `timing_basis`/`precision_status` separately from
`content_evidence_class`. For example, a sampled jump can have measured frame
references plus a visually observed action, while its onset/offset remains
`TIMING_SEMANTIC_ONLY`.

### 4.2 `source_sha256` and source revision are not guaranteed facts

**OBSERVED.** The benchmark manifest lists `source_sha256` and
`analyzed_revision_or_NOT_OBSERVED` (`docs/research/pre-astra/09-benchmarking.md:134-151`).
The provenance memo says Drive revision retention, downloadable revisions, and
server checksums are unverified and that checksum unavailability must be
explicit (`docs/research/pre-astra/10-data-model-provenance.md:203-209`).

**INFERENCE.** A required-looking `source_sha256` can cause an unavailable
checksum to be replaced with a path, fast hash, or proxy hash, violating the
identity boundary. A source revision locator also does not prove that the
downloaded bytes were the bytes analyzed.

**RECOMMENDATION.** Make hash value, hash object type, verification status, and
unavailability explicit. The contract can require a source identity *claim*
with `NOT_OBSERVED`/`UNVERIFIED`, but must not require a populated SHA-256
value before the account/media fixture verifies availability.

### 4.3 Human semantic gold bounds should expose uncertainty

**OBSERVED.** The benchmark correctly asks annotators to record uncertainty or
acceptable intervals and not invent sub-second precision
(`docs/research/pre-astra/09-benchmarking.md:184-210`). Its metric record,
however, stores scalar `start_sec`/`end_sec` and scalar onset/offset errors
(`docs/research/pre-astra/09-benchmarking.md:305-335,561-579`).

**INFERENCE.** A scalar gold interval can make annotator disagreement look like
model boundary error, especially for fast motion and ambiguous correction or
group-synchrony events. P90 error and tIoU are not comparable unless the
accepted interval/uncertainty policy is applied consistently.

**RECOMMENDATION.** Represent gold timing as a point plus uncertainty or an
acceptable interval, retain annotator/adjudication provenance, and predeclare
whether scoring uses adjudicated midpoint, interval overlap, tolerance bands,
or a sensitivity analysis. Keep “semantic boundary agreement” separate from
deterministic PTS/frame refinement.

## 5. Premature freezes and reversible decisions

### Freeze as invariants (RECOMMENDATION)

These are safe contract boundaries because they do not select a provider,
algorithm, or numeric optimum:

1. Semantic candidate windows, matched offsets, proxy intervals, and refined
   source intervals are distinct typed objects/claims.
2. Timing basis/precision is separate from content evidence class; assertions
   link to source revision, stream, run, and evidence artifact.
3. Source media is preserved; uncertain timing is explicit and never promoted
   to a frame-accurate cut. This follows the temporal failure states and export
   quarantine rule (`docs/research/pre-astra/02-temporal-segmentation.md:346-360`).
4. Canonical/diversity views derive from a versioned match relation and do not
   replace exact source occurrence/revision identity.
5. Benchmark gold annotations are independent from generated windows and carry
   adjudication/uncertainty state.
6. Provider/deterministic-tool provenance is immutable at run level, with raw
   artifact links and no in-place overwrite (`docs/research/pre-astra/10-data-model-provenance.md:281-316`).
7. Edit/export consumes only verified source-native timing; semantic and
   matched-only candidates are searchable/reviewable but quarantined for cuts.

### Keep reversible (RECOMMENDATION)

Do not freeze these before the identity, annotation, and benchmark fixtures
exist:

- `DANCE_HYBRID_V0` as the default or any fixed/motion/shot detector choice;
- 2/4/6-second durations, 20–30% overlap, tail policy, suppression threshold,
  or motion-adjustment parameters;
- tIoU threshold set, ±2-second interpretation, relevance binary rule, and
  percentile/strata for candidate timing;
- 10-hour composition, 20/80 split, 50 versus 64 queries, and editorial panel
  size until inventory and annotation burden are observed;
- `canonical_source_id` as a scalar source identity or permanent partition key;
- source SHA/revision availability assumptions, Drive caching topology, or
  provider API segmentation semantics;
- physical tables, vector backend, OTIO adapter, Premiere behavior, and raw
  frame retention policy.

The provenance memo already marks segmentation, provider/model choices, storage,
score/ranking, canonical promotion, and retention as reversible
(`docs/research/pre-astra/10-data-model-provenance.md:366-410`). The temporal
and benchmark memos should use the same status for their numerical profile and
metric proposals rather than allowing names such as `V0` or “acceptance gate”
to imply approval.

## 6. Minimal cross-memo interface proposal

This is a design-review interface, not a schema or implementation instruction.
It is the minimum needed to make the three memos testable together.

### 6.1 Immutable temporal assertion

Every timing-bearing claim should resolve to:

```text
interval_id
interval_kind
source_occurrence_id
source_revision_id_or_NOT_OBSERVED
stream_index_or_NOT_OBSERVED
start_value, end_value
time_domain
precision_status
source_mapping_status
producer_run_id
profile_or_config_digest
parent_interval_ids
uncertainty_or_acceptable_interval
evidence_artifact_ids
```

The `interval_kind` determines what downstream metrics or actions may consume
it. `MATCH_OFFSET` may support provenance mapping; it may not satisfy a frame
cut gate. `GOLD_SEMANTIC` may support tIoU against semantic candidates; it may
not be used as a source PTS range. `REFINED_SOURCE` may support edit planning
only after source mapping/QC succeeds.

### 6.2 Assertion-level evidence envelope

Each content, timing, provenance, and editorial field should link to:

```text
assertion_id
field_name
value
evidence_class
timing_basis_or_NULL
source_revision_id / stream_index
producer_run_id
input_manifest_or_artifact_ids
status                # verified | uncertain | NOT_OBSERVED | not_replayable
```

This applies the provenance memo's assertion-level rule to the temporal and
benchmark records (`docs/research/pre-astra/10-data-model-provenance.md:223-250`).
It avoids reusing `evidence_class` as a catch-all for a row containing measured
metadata, observed content, matched lineage, and editorial judgments.

### 6.3 Benchmark adapter and export gate

The benchmark should consume immutable intervals and assertions through a
read-only adapter that records its manifest/relation revisions. It should emit
raw-candidate, canonical/diversity-projection, semantic-localization, and
provenance views separately. The export gate should consume only refined
source intervals and write any OTIO/EDL/XML output as a projection with a
sidecar; it should not mutate the candidate or evidence records.

## 7. Verification checklist before architecture approval

The following checks are required before the timing contract or benchmark gate
is frozen:

1. **Identity fixture:** one source occurrence with a changed path, one changed
   Drive revision, one duplicate occurrence, and one checksum-unavailable case;
   verify that intervals retain exact source revision or explicit
   `NOT_OBSERVED`.
2. **Boundary fixture:** one detector candidate, one human-reviewed shot
   transition, and one measured source PTS boundary; verify that only the
   policy-approved boundary fences windows.
3. **Profile lineage fixture:** fixed and motion-adjusted windows from the same
   source; verify parent IDs, detector/profile digests, overlap suppression,
   and stable rerun identity.
4. **Gold annotation fixture:** at least one ambiguous fast-motion event and
   one no-hit query; verify uncertainty, adjudication, and metric handling.
5. **Match-offset fixture:** exact, near, partial, and different-take relations;
   verify that approximate offsets cannot enter the refined-edit path.
6. **Refinement/export fixture:** semantic candidate → source-native PTS/frame
   refinement → sidecar/OTIO projection; verify that quantization or relink
   drift is reported rather than hidden.
7. **Run provenance fixture:** one deterministic tool run and one provider run;
   verify input manifests, configuration digests, raw artifacts, retries, and
   normalized assertions are traceable end to end.

These fixtures align with the provenance memo's next-spec gate
(`docs/research/pre-astra/10-data-model-provenance.md:413-440`) and the brief's
requirement to return an auditable synthesis before implementation
(`docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md:59-63`). No fixture was run in
this cross-critique.

## 8. Final disposition

**OBSERVED:** The reviewed documents are design proposals with no executed
media, provider, annotation, or export evidence. The report's semantic/deterministic
separation is stated, and the provenance memo's assertion-level direction is
clear, but those principles are not yet represented by one shared temporal
record contract.

**INFERENCE:** The largest failure mode is not a particular segmentation
algorithm; it is a type/provenance collapse in which semantic windows,
annotated boundaries, matched offsets, and refined PTS/frame ranges become
interchangeable because they all look like seconds. That collapse would make
benchmark results and edit safety claims non-auditable.

**UNVERIFIED:** Profile recall, shot-boundary quality, annotation agreement,
VFR/proxy mapping, source revision/checksum availability, canonical relation
stability, provider timestamp behavior, and OTIO/Premiere round-trip precision.

**RECOMMENDATION:** Approve only the invariant boundaries and interface
requirements in Sections 5–6 for the next architecture-spec revision. Keep
profile values, metric thresholds, canonical promotion, storage choices, and
export implementation reversible until the fixtures in Section 7 pass. This
file intentionally changes no production code, reference checkout, report, or
first-wave memo.
