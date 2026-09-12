# Pre-Astra Cross-Critique 06 — Global Consistency and Astra Handoff

**Status:** **NEEDS RECONCILIATION — NOT AN IMPLEMENTATION APPROVAL**
**Review date:** 2026-09-12
**Scope:** adversarial consistency review across all twelve first-wave
`docs/research/pre-astra/` memos, the issue-#2 context, the v1.0 report, and the
Astra architecture brief.
**Owned artifact:** this file only. No production code, provider call, media
scan, benchmark run, or external-source mutation was performed.

## Executive verdict

The first-wave memos are individually cautious and mostly agree on the most
important safety principles. They are not yet a coherent architecture
contract. The main risk is not a single bad recommendation; it is that a fresh
Astra pass could combine individually reasonable proposals into a much larger
system than any memo actually authorizes.

The strongest unresolved weaknesses are:

1. **No staged PoC ladder.** The smallest experiment is 60–120 minutes and one
   local fixed-window retriever, while the benchmark memo describes a 10-hour,
   multimodal, 20/80-split study and other memos describe 400-hour orchestration.
   The relationship between these is not specified.
2. **No single ownership boundary for truth.** The memos separately propose an
   append-only evidence graph, a durable orchestration event log, an authoritative
   metadata DB, normalized provider responses, and benchmark records. They do not
   define the IDs and commit edges that join those layers.
3. **Status vocabularies collide.** Provider response states, stage-run states,
   edit-plan states, evidence-assertion states, review states, and benchmark
   states all use overlapping words such as `PARTIAL`, `FAILED`, `BLOCKED`, and
   `SUCCESS` without a normative mapping.
4. **Evidence classes are not assigned consistently to semantic timing and
   audio/transcript claims.** `VISUALLY_OBSERVED` is used as a convenient label
   for candidate windows that may actually come from segmentation, transcript,
   or vector retrieval; an `AUDIO_OBSERVED` proposal is mentioned but not
   resolved into the project vocabulary.
5. **Several implementation-shaped decisions are presented as “freeze” items
   even though the adversarial memo says not to build the corresponding layers
   before a small local retrieval test.

The correct Astra outcome is therefore a **reconciliation specification with
explicit gates**, not a merged version of all twelve designs. The current
evidence supports a small, local, read-only retrieval experiment. It does not
support freezing a provider, vector store, durable scheduler, canonicalization
policy, UI, or edit/QC pipeline.

## Evidence and identity anchors

### Reviewed artifacts

All twelve first-wave memos were read in full at these workspace paths:

1. `docs/research/pre-astra/01-dedupe-provenance.md`
2. `docs/research/pre-astra/02-temporal-segmentation.md`
3. `docs/research/pre-astra/03-local-embeddings.md`
4. `docs/research/pre-astra/04-multimodal-retrieval.md`
5. `docs/research/pre-astra/05-provider-layer.md`
6. `docs/research/pre-astra/06-google-video-analyzer.md`
7. `docs/research/pre-astra/07-editing-qc.md`
8. `docs/research/pre-astra/08-orchestration.md`
9. `docs/research/pre-astra/09-benchmarking.md`
10. `docs/research/pre-astra/10-data-model-provenance.md`
11. `docs/research/pre-astra/11-security-reuse.md`
12. `docs/research/pre-astra/12-adversarial-critic.md`

The only explicit issue-#2 marker found in this checkout is the opening of
`01-dedupe-provenance.md:3` (**“Phase 0.5 / Stream A / issue #2 context”**).
No separate issue-#2 file, branch, or commit message was present in the local
repository search. That absence is **NOT_OBSERVED**, not evidence that the issue
is resolved; Astra should obtain or record the issue text before treating issue
#2 as a formal acceptance requirement.

### Governing source identity

| Artifact | Identity used in this critique | Why it matters |
| --- | --- | --- |
| v1.0 report | SHA-256 `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af`, recorded in `docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256` | Content identity for report citations. |
| Astra brief | Repository blob `16a0ebe99a1355272259f71fb368514fb629dae1` | Audit mandate: challenge the report, define the smallest PoC, and do not implement during the audit. |
| Workspace review | `HEAD` `7ccc7cd4523deea5247db2d2fa97cd4c707e1d95` | Review context cited by memo 06 and the Phase-0 audit. |
| Google Analyzer import | Commit `d284c500fb4ff5359d993d718e167c57b37fcd28` | Snapshot provenance; it is not a production provider boundary. |
| VDF evidence | `657605427548d37f4b49402cd57b152588671c0a` | Pinned external checkout cited by memos 01, 04, 05, 09, 11, and 12. |
| Multimodal-search evidence | `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Static fusion/segmentation shape only; no runtime quality evidence. |
| Local embedding reference set | Content recommendation `3747cf1e88f153a0a80ce534e9a37e13435ab85a`, SAGE `fe6facc507fb7b65e806adc45224b971aca3fc1e`, evaluation framework `4efffd37bee3ba8ee75b98cd3409108570027c46` | Provider-shaped examples and metric vocabulary, not dependencies. |
| Editing evidence | video2reel `08ec16911dae1d1b2986c82c96b2cb64a20e677a`, Recurser `9cda1a291e6aa08eb293d8d93e4b1458e68faa64` | Static shape and failure-mode evidence only. |
| Orchestration evidence | indexing-tooling `9bff310264ebd466c99a569cba9d111c570de003` | In-memory queue and destructive-cleanup counterexample; no durable-runtime evidence. |

One citation defect should be corrected before Astra freezes a benchmark
manifest: `09-benchmarking.md:28-30` calls `73752de52085626c1359152809de3c2692220abb`
the report’s “file revision.” That value is a Git commit, whereas the
authoritative content SHA-256 is `c789…e3af` and the current report blob at
`HEAD` is distinct again. This does not invalidate memo 09’s recommendations,
but it makes “same report revision” ambiguous for benchmark reproducibility.

## Findings requiring reconciliation

### 1. PoC scope has no explicit ladder

**Evidence.** The adversarial memo defines the smallest defensible experiment as
60–120 minutes, one local fixed-window embedding method, a visible metadata or
transcript baseline, at least 20 query units, ranked JSON/CSV, and no edit plan
or render (`12-adversarial-critic.md:390-427`). It explicitly defers full
multimodal fusion, cloud providers, Qdrant/LanceDB, Drive synchronization,
orchestration, editing, and QC (`12-adversarial-critic.md:502-523`). By contrast,
the benchmark memo specifies an approximately 10-hour slice, 20% calibration
and 80% frozen test split, 64 suggested queries, multiple query families, and
multiple retrieval representations (`09-benchmarking.md:63-132`,
`09-benchmarking.md:232-253`, `09-benchmarking.md:309-324`). Memo 02 also frames
segmentation choice as a 10-hour comparison of five profiles
(`02-temporal-segmentation.md:448-478`), while memo 08 designs for a 400-hour
archive (`08-orchestration.md:19-31`).

**Weakness.** These are compatible only if they are named as successive gates.
As written, “PoC,” “benchmark,” and “archive-scale architecture” can be read as
the same next step. A fresh agent could implement the 10-hour multimodal
benchmark plus durable scheduler before testing whether a single local method
beats the baseline. That would make a failure non-diagnostic and violate the
Astra brief’s smallest-PoC mandate.

**Required Astra resolution.** Adopt an explicit ladder:

| Gate | Scope | Allowed output | Promotion condition |
| --- | --- | --- | --- |
| Gate 0 | 60–120 minutes, local-only, fixed windows, one local method, visible baseline, ≥20 labeled queries | Immutable source manifest and ranked candidate artifact | Identity, evidence, repeatability, and baseline-delta gates pass. |
| Gate 1 | Same frozen corpus plus the 10-hour/segmentation or modality ablation from memo 09/02 | Benchmark report with query-family and leakage-safe results | Gate 0 passes and the benchmark protocol is frozen before provider comparisons. |
| Gate 2 | Scale, durable event log, vector index, Drive materialization, optional providers | Architecture implementation specification | Gate 1 demonstrates value and a measured workload justifies the extra machinery. |
| Gate 3 | Edit plan, deterministic refinement, renderer, QC, UI | Separate editing/QC approval | Retrieval candidates and timing fixtures pass independent gates. |

Until this ladder is recorded, the 10-hour and 400-hour designs remain
**future-scope hypotheses**, not work items for the next turn.

### 2. Truth ownership is duplicated but the join is missing

**Evidence.** Memo 10 recommends an append-only evidence graph with source
occurrences, source revisions, measurement observations, match relations,
temporal windows, analysis runs, and assertions (`10-data-model-provenance.md:117-146`).
Memo 08 independently recommends a durable append-only transition/attempt log,
current status projection, immutable artifact manifests, and stage-run records
(`08-orchestration.md:148-186`). Memo 04 says a metadata DB is authoritative
for identity, joins, provenance, resume, filters, and reindexing while the vector
DB is only an ANN index (`04-multimodal-retrieval.md:242-284`). Memo 05 adds a
normalized provider response and separately retained raw response
(`05-provider-layer.md:163-246`). Memo 09 adds benchmark-run and judgment
records (`09-benchmarking.md:537-580`).

**Weakness.** Five records are described as “authoritative” for different
purposes, but no interface says whether an `analysis_run`, `stage_run`,
`benchmark_run`, provider `request_id`, assertion, and artifact are the same
object, linked objects, or nested objects. Without that distinction, Astra can
create duplicate run ledgers, disagreeing current projections, or a vector row
that cannot be traced to the event which committed it.

**Required Astra resolution.** Freeze only a conceptual identity graph before
choosing storage:

```text
source_occurrence -> source_revision -> derived_artifact
                                      -> stage_run/attempt
                                      -> analysis_run
                                      -> assertion(s)
                                      -> projection (search/UI/benchmark)
```

The orchestration log should own transitions and attempts. The evidence graph
should own immutable claims and their raw-artifact links. The metadata
projection may join them, and the vector index may cache a projection. Define
one cross-layer key tuple, at minimum:

```text
source_revision_id
logical_window_id + window_policy_digest
run_id + attempt_id
artifact_id + artifact_digest
assertion_id
```

Do not call both the event log and the assertion graph “the audit trail” unless
their scope and reconciliation rule are explicit.

### 3. Status vocabularies are not composable

**Evidence.** Memo 08 defines revision and stage-run states including
`PENDING`, `CLAIMED`, `RUNNING`, `SUCCEEDED`, `STALE`, `RETRY_WAIT`, `BLOCKED`,
`UNCERTAIN`, `RECONCILING`, `FAILED_PERMANENT`, `CANCELLED`, `SKIPPED`, and
`PARTIAL` (`08-orchestration.md:188-220`). Memo 05 normalizes provider calls to
`SUCCESS`, `PARTIAL`, `FAILED`, `UNSUPPORTED`, and `ESCALATED`
(`05-provider-layer.md:163-181`). Memo 07 defines edit-plan states from `DRAFT`
through `RANGE_REFINED`, `PLAN_VALIDATED`, render/QC states, `PASS`, `REVISE`,
and `BLOCKED/ERROR` (`07-editing-qc.md:711-729`). Memo 10 uses assertion
statuses such as verified, uncertain, and `NOT_OBSERVED`; memo 09 adds
benchmark validity/acceptance outcomes.

**Weakness.** `PARTIAL`, `FAILED`, and `BLOCKED` have different meanings at
different layers. A provider `PARTIAL` response may be a successful stage run
with incomplete observations; a scheduler `PARTIAL` means some units committed;
an edit `BLOCKED` means export cannot proceed; a benchmark `FAILED` may mean
the protocol was invalid. A single status field would erase these distinctions.

**Required Astra resolution.** Use namespaced status fields and a mapping table:

```text
stage_status      = PENDING | RUNNING | SUCCEEDED | PARTIAL | RETRY_WAIT |
                    UNCERTAIN | BLOCKED | FAILED_PERMANENT | CANCELLED | SKIPPED
provider_status   = SUCCESS | PARTIAL | FAILED | UNSUPPORTED | ESCALATED
assertion_status  = VERIFIED | UNCERTAIN | NOT_OBSERVED | SUPERSEDED
review_status     = UNREVIEWED | ACCEPTED | REJECTED | AMBIGUOUS
benchmark_status  = VALID | INVALID_PROTOCOL | PASS | FAIL | NOT_RUN
```

The mapping must state which statuses permit downstream projections. For
example, `provider_status=PARTIAL` must not imply `stage_status=SUCCEEDED`,
and `assertion_status=NOT_OBSERVED` must not become a searchable factual claim.

### 4. Evidence classes are overloaded and audio is unresolved

**Evidence.** Memo 02 defines a semantic candidate’s `timing_evidence` as
`VISUALLY_OBSERVED` or `NOT_OBSERVED` (`02-temporal-segmentation.md:241-263`).
Memo 07’s illustrative edit-plan candidate hardcodes
`evidence_class: VISUALLY_OBSERVED` even though the contract also permits
transcript, vector, or human-selected candidates (`07-editing-qc.md:275-291`).
Memo 05’s normalized response puts visual frame evidence under
`VISUALLY_OBSERVED` but says an ASR/audio-derived transcript must not be
`MEASURED`; it floats an `AUDIO_OBSERVED` class without approving it
(`05-provider-layer.md:316-340`). Memo 10 requires the four project classes to
bind to individual assertions (`10-data-model-provenance.md:213-253`).

**Weakness.** A retrieved window’s existence, its temporal bounds, its action
description, its transcript text, and its rank score are different claims.
Assigning one broad `VISUALLY_OBSERVED` label to the whole candidate can falsely
claim that a model saw visual frames when the candidate came from transcript,
metadata, segmentation, or a text-to-vector search. Conversely, saying “mark
the audio result as an observation” without a canonical class leaves downstream
filters with no legal value.

**Required Astra resolution.** Separate at least:

- `temporal_basis`: `SEGMENTED_MEASURED`, `PROVIDER_SEMANTIC`,
  `TRANSCRIPT_INTERVAL`, `MATCHED_OFFSET`, `REFINED_PTS`, or `UNKNOWN`;
- `evidence_class`: the project’s four classes, applied to the individual
  assertion rather than the whole window; and
- `modality`: `visual`, `audio`, `transcript`, `technical`, `matched`, or
  `editorial`.

Before adding `AUDIO_OBSERVED`, decide whether it is a fifth evidence class,
an observation modality under `VISUALLY_OBSERVED` (which would be misleading),
or a separate provenance dimension. Do not let each provider adapter invent a
different interpretation.

Also distinguish a deterministic technical field that is **pending** from a
measured value. Memo 07’s illustrative object labels null technical fields as
`MEASURED` while separately marking the refinement precision `NOT_OBSERVED`
(`07-editing-qc.md:254-291`). This is acceptable as a draft example only; a
canonical record must not let a class label imply that a null field was measured.

### 5. Timing handoff lacks one shared time-domain contract

**Evidence.** Memos 01 and 02 correctly preserve approximate/modeled windows
separately from deterministic PTS/frame refinement (`01-dedupe-provenance.md:151-187`,
`02-temporal-segmentation.md:241-284`). Memo 05’s request contract, however,
allows a provider input window with `precision: semantic-window | measured-pts`
(`05-provider-layer.md:120-157`), even though the provider layer says semantic
providers must not establish frame-accurate edits. Memo 08 adds chunk `start_pts`,
`end_pts`, and timebase fields (`08-orchestration.md:314-372`), while memo 07
requires source, timeline, and rendered-output coordinates to remain separate
(`07-editing-qc.md:325-350`).

**Weakness.** There is no single contract for stream index, timebase, PTS origin,
half-open versus inclusive end, proxy-to-source mapping, or whether a
`measured-pts` request is merely an input hint or an approved cut. Different
teams could emit fields called `start_sec` that refer to source seconds, proxy
seconds, provider seconds, or timeline seconds.

**Required Astra resolution.** Define one typed interval envelope before any
provider or edit implementation:

```text
interval_id, source_revision_id, stream_index,
time_domain = source_pts | source_frame | semantic_seconds |
              proxy_time | timeline_time | rendered_output,
start, end, endpoint_semantics, time_base,
mapping_artifact_ref, precision, evidence_class, producer_run_id
```

Provider request windows may accept measured source bounds as constraints, but
the response can only produce semantic bounds unless deterministic refinement
ran. The `frame_accurate` profile must be an explicit local refinement stage,
not a provider capability label.

### 6. Retrieval baseline, modality fusion, and vector storage are at different phases

**Evidence.** Memo 03 requires a capability manifest, explicit modality-pair
compatibility, and a versioned vector-space identity; it explicitly leaves
Qwen/local model capability unverified (`03-local-embeddings.md:8-20`,
`03-local-embeddings.md:328-383`). Memo 04 recommends independent
visual/audio/transcript segment vectors as the retrieval baseline and proposes
fused/RRF/weighted/query-aware alternatives (`04-multimodal-retrieval.md:8-18`,
`04-multimodal-retrieval.md:286-360`). Memo 09 formalizes all four as benchmark
arms (`09-benchmarking.md:290-330`). Memo 12 says the first PoC must use one
local method and defer multimodal fusion and production vector persistence
(`12-adversarial-critic.md:402-427`, `12-adversarial-critic.md:502-514`).

**Weakness.** “Independent modality vectors are the baseline” is reasonable for
a later representation benchmark, but it is not the first-PoC baseline. No
memo says whether transcript generation, audio indexing, and multiple ANN joins
are required to pass Gate 0. Building the richer baseline first would make a
provider failure indistinguishable from modality coverage or fusion failure.

**Required Astra resolution.** Name the phase explicitly:

- Gate 0: one declared local query/index modality and brute-force or minimal
  local storage; capability manifest and `space_id` are recorded but no vector
  service is required.
- Gate 1: compare segmentation and modality representations on the frozen
  corpus; use memo 04/09’s fusion arms only when their required modalities are
  actually available and labeled.
- Gate 2: introduce a vector DB only when measured catalog size or latency
  requires it. Its point ID must implement memo 04’s join shape, not become a
  second source of truth.

The architecture must also state whether a text query is cross-modal embedding,
lexical transcript search, query decomposition, or a declared combination.
Memo 03 correctly says modality compatibility cannot be inferred from equal
dimensions; memo 04’s fusion design must consume that capability matrix rather
than assume it.

### 7. Dedupe output and retrieval diversity have no promotion handshake

**Evidence.** Memo 01 treats VDF groups as run-scoped `MATCHED` relationship
evidence, not canonical IDs, and requires explicit human/review policy
(`01-dedupe-provenance.md:94-149`). Memo 04 proposes accepted canonical
relationships and presentation-time duplicate/diversity policy
(`04-multimodal-retrieval.md:203-240`). Memo 09 requires both raw and
canonicalized ranking views and leakage controls (`09-benchmarking.md:257-395`).
Memo 12 says automatic canonicalization is forbidden in the first PoC
(`12-adversarial-critic.md:474-500`). The VDF source is pinned at
`657605427548d37f4b49402cd57b152588671c0a`; its group IDs are generated and its
partial offsets are rounded/approximate, as summarized in memo 01 and
`reference-pack/videoduplicatefinder/NOTES.md`.

**Weakness.** The retrieval ranker, benchmark splitter, and scheduler each need
to know whether a relation is merely observed, human-accepted, or rejected.
Memo 08 even gives “duplicate mapped to a canonical revision” as a possible
`SKIPPED` reason (`08-orchestration.md:213-221`), which could cause premature
pruning if it is applied before memo 01’s review state exists.

**Required Astra resolution.** Keep three independent values:

```text
match_observation: MATCHED relation from a specific run
review_state:      UNREVIEWED | ACCEPTED | REJECTED | AMBIGUOUS
retrieval_policy:  show | collapse | demote | exclude, with revision
```

Only an `ACCEPTED` relation may affect canonical/diversity presentation, and
even then “find original” queries must be able to bypass the policy. No
`SKIPPED` scheduler state should be derived from an unreviewed VDF group.

### 8. Security policy and provider dispatch are not joined by an auditable decision

**Evidence.** Memo 11 requires a source policy with sensitivity, processing
mode, allowed provider/artifact types, approval reference, and retention class;
unknown policy must fail closed (`11-security-reuse.md:84-104`). Memo 05 puts
`media_policy`, `allow_cloud`, cost, and cache controls on the provider request
(`05-provider-layer.md:120-161`, `05-provider-layer.md:423-468`). Memo 08
requires verified Drive materialization before analysis (`08-orchestration.md:343-402`).

**Weakness.** These are compatible controls but no shared `policy_decision_id`
or egress event links source policy, materialized bytes, selected artifact type,
provider request, and retention outcome. Without that link, “local-only” can be
true in a UI profile while a provider adapter still receives a frame manifest,
or a cloud-approved decision can be reused after the source revision changes.

**Required Astra resolution.** Make dispatch consume an immutable policy
decision containing:

```text
policy_decision_id, source_revision_id, purpose,
allowed_artifact_types, provider_family/model, approval_ref,
retention_class, expires_at, egress_manifest_digest, decision
```

Record the decision before frame extraction/upload. A source revision, provider,
purpose, or artifact-type change must produce a new decision. This is an
interface requirement, not permission to implement cloud dispatch now.

### 9. Benchmark protocol has a real provenance defect and competing denominators

**Evidence.** Memo 09’s protocol asks for a 10-hour slice and at least 50
queries, suggests 64, and uses 20% calibration/80% frozen test
(`09-benchmarking.md:24-30`, `09-benchmarking.md:63-132`,
`09-benchmarking.md:232-253`). Memo 12 proposes 20 query units for the first
60–120-minute experiment and a provisional `Recall@10 ≥ 0.80` plus a 0.20
baseline lift (`12-adversarial-critic.md:420-447`). Memo 05 asks for at least
20 labeled cases per changed provider/adapter before promotion
(`05-provider-layer.md:520-543`).

**Weakness.** These numbers are not inherently inconsistent, but they have no
named estimand or promotion authority. A fresh run could report 20 queries as
the 10-hour benchmark, or treat a 0.80 Gate-0 threshold as equivalent to the
report’s unverified ≥90% Recall@10 target. Memo 09 also says the report revision
is `73752de…`, a commit rather than the authoritative content digest (see
identity table above).

**Required Astra resolution.** Record, before any run:

- corpus gate and exact duration;
- query count and whether counts are per query, per family, or per provider;
- primary estimand and denominator (query-macro hit, source recall, or interval
  recall);
- calibration/test role;
- threshold owner and promotion decision;
- report content SHA-256 plus repository commit/blob separately.

Do not pool Gate-0 exploratory results with Gate-1 acceptance results.

### 10. UI, editing, and orchestration recommendations are correctly deferred but lack a no-build interface

**Evidence.** Memo 06 says the Google Analyzer should remain an unchanged
snapshot; only its interaction concepts may be selectively reused after a
canonical result contract (`06-google-video-analyzer.md:257-331`). Memo 07
defines a detailed plan-first edit/QC contract but explicitly defers renderer,
OTIO, Premiere, and AI-QC implementation (`07-editing-qc.md:1-15`,
`07-editing-qc.md:782-820`). Memo 08 proposes durable orchestration for the
400-hour workload but calls the engine choice reversible (`08-orchestration.md:445-477`).
Memo 12 rejects full UI reuse, edit/QC, and Codex/MCP orchestration for the first
PoC (`12-adversarial-critic.md:502-523`).

**Weakness.** The deferrals are directionally consistent, but a later agent can
still infer that a “minimal local viewer,” edit-plan serializer, or event log is
needed to satisfy the other memos. There is no explicit artifact boundary for
the first PoC.

**Required Astra resolution.** Define the first-PoC output as exactly:

```text
source_manifest.json
run_manifest.json
ranked_candidates.jsonl (or CSV projection)
human_judgments.jsonl
runtime_and_failure_ledger.json
```

An optional read-only viewer may consume `ranked_candidates.jsonl`, but it must
not become a provider client, archive index, edit planner, or source mutator.
The one local embedding method may have a narrow experiment harness; do not
make the Google snapshot, a generic multi-provider adapter, OTIO, Qdrant, an
event scheduler, or an MCP surface a hidden dependency of Gate 0.

## Responsibility overlap and missing ownership

The following is not a request to add more components. It identifies where one
owner and one exported interface are missing.

| Concern | Memos currently speaking | Consistency risk | Astra must assign |
| --- | --- | --- | --- |
| Source identity and revision | 01, 08, 10, 11, 12 | Multiple definitions of “canonical,” “revision,” and “source policy” | One identity contract; 01 contributes match relations, 08 contributes materialization/run events, 11 contributes policy. |
| Evidence/assertions/raw artifacts | 03, 05, 07, 09, 10, 11 | Normalized response, assertion graph, QC report, and benchmark row can all duplicate the same claim | One assertion envelope with raw artifact/run links; projections are disposable. |
| Execution/run state | 05, 08, 09, 10 | Provider request, stage attempt, benchmark run, and analysis run can each invent IDs/statuses | 08 owns stage transitions; 05 owns provider response nested under a stage attempt; 09 owns evaluation runs. |
| Semantic timing | 01, 02, 05, 07, 10 | Seconds may refer to match offsets, windows, provider output, proxy time, or timeline time | 02/07 own the interval/time-domain contract; 05 only reports provider evidence. |
| Retrieval representation | 03, 04, 05, 09, 12 | A later benchmark baseline may accidentally become a production vector schema | 12 owns Gate-0 minimal retrieval; 04/09 own later representation comparison. |
| Dedupe/canonicalization | 01, 04, 08, 09, 12 | Unreviewed VDF matches may prune or demote valid takes | 01 owns relation evidence; a separate review policy controls retrieval/scheduling. |
| Security/egress | 05, 08, 11 | `media_policy`, source policy, and materialization state may disagree | 11 owns policy decision; 05 consumes it; 08 records materialization and egress events. |
| UI/edit/QC | 06, 07, 12 | Prototype or edit-plan concerns can leak into retrieval PoC | 06/07 remain future projections; 12’s ranked artifact is the current boundary. |

## Evidence misclassification risks to carry into Astra

These are not stylistic disagreements; they can produce false claims:

- **Window existence is not visual observation.** A fixed segmentation window is
  a generated technical artifact; a transcript span is an audio/text artifact;
  a vector hit is a ranked relation. Only the action/content assertion grounded
  in supplied frames/video may be `VISUALLY_OBSERVED`.
- **A provider interval is not a measured interval.** `precision=semantic-window`
  and `evidence_class=VISUALLY_OBSERVED` must not be enough to authorize a cut.
  `REFINED_PTS`/`source-frame` requires a deterministic run against the named
  source revision.
- **ASR is not ordinary technical measurement.** Memo 05 correctly rejects
  `MEASURED` for an ASR transcript, but the replacement class is unresolved.
  This must be decided before transcript retrieval enters the canonical result.
- **A pending field is not measured because its intended type is measured.**
  Draft edit objects may declare that technical metadata will be `MEASURED`, but
  `null`/`NOT_OBSERVED` values must remain visibly unmeasured.
- **A match is not canonicality.** VDF output is `MATCHED` relation evidence;
  accepted canonical mapping is a separate human/policy decision. The source
  SHA `6576054…710c` and rounded offset behavior make this distinction mandatory.
- **A score is not confidence or permission.** Fusion scores, model confidence,
  crop suitability, hook/ending scores, and QC judgments cannot authorize export,
  cloud transfer, or deletion.

## Premature decisions to reject or relabel

The following recommendations are safe as *future invariants* but premature as
implementation commitments before Gate 0:

1. **Hybrid 2–6 second segmentation and 20–30% overlap.** Memo 02 labels these
   benchmarkable hypotheses (`02-temporal-segmentation.md:11-28`, `499-537`);
   preserve them as profiles, not defaults.
2. **Independent modality vectors as the first retrieval baseline.** Memo 04
   makes this a later benchmark baseline (`04-multimodal-retrieval.md:8-18`);
   memo 12’s one-method Gate 0 has precedence for initial value testing.
3. **Metadata DB, vector DB, and durable event log.** Memos 04 and 08 give good
   scale boundaries, but memo 12 explicitly says brute force and a manifest are
   enough initially (`12-adversarial-critic.md:416-427`).
4. **Provider response/fallback machinery.** Memo 05’s request/response contract
   is useful for later adapters, but no provider call or capability probe has
   been observed; it must not drive current dependency installation.
5. **High-sensitivity policy classification.** Memo 11 is right to fail closed
   for unknown policy, but `HIGH_CHILD_STUDENT` is a local policy classification,
   not evidence that a file contains a child or that consent exists. The latter
   remains `NOT_OBSERVED`.
6. **Canonical-source promotion.** Memos 01, 04, 08, and 12 agree that no
   automatic promotion/deletion is allowed; any “canonical” field in a Gate-0
   manifest must be a relation projection with review status, not a source fact.

## What Astra can avoid rediscovering

The following cross-memo agreements are strong enough to carry forward as
architecture invariants, subject to the explicit interfaces above:

- **No source mutation or automatic deletion.** This is repeated by memos 01,
  07, 08, 11, and 12 and is required by `AGENTS.md`. Reference cleanup behavior
  from indexing-tooling SHA `9bff310…003`, multimodal-search SHA
  `9f6dc2e…633f`, and VDF SHA `6576054…c0a` is counterevidence, not a pattern.
- **Path is a locator, not identity.** Use source occurrence/revision/content
  digest layers; do not use VDF group IDs, provider IDs, titles, or paths as
  canonical identity (`01`, `08`, `10`).
- **Semantic and deterministic timing remain separate.** A model/provider or
  VDF approximate offset cannot become a frame/PTS cut without source-native
  refinement (`01`, `02`, `05`, `07`, `10`).
- **Provider/model choice remains reversible.** Qwen, DeepSeek, Gemini, and
  TwelveLabs are hypotheses/roles until capability, privacy, cost, and quality
  gates pass (`03`, `05`, `09`, `12`). The only locally observed Gemini model
  literal is `gemini-2.5-flash` in the preserved prototype, not the report’s
  proposed future model (`05-provider-layer.md:27-32`; prototype import
  `d284c500…c28`).
- **Reference projects are evidence, not dependencies.** The curated sources at
  VDF `6576054…c0a`, multimodal-search `9f6dc2e…633f`, SAGE `fe6facc…3fc1`,
  video2reel `08ec169…e677a`, and indexing-tooling `9bff310…003` cannot be
  silently promoted to production code or schemas. The AGPL/unlicensed boundary
  in memo 11 remains in force.
- **Cloud transfer is an exception, not a default.** Local-only, source-bound
  policy decisions, server-side secrets, and egress records are required before
  any real media leaves the local boundary (`11:19-25`, `84-104`, `369-418`).
- **No production approval follows from static evidence.** All twelve memos,
  the Astra brief, and the adversarial memo distinguish source inspection from
  runtime quality, timing, cost, or deployment evidence.

## Required reconciliation packet before an implementation specification

Before Astra approves `docs/implementation-spec-v1.1.md` as a build contract,
the following compact packet should be produced:

1. **Decision ladder:** Gate 0/1/2/3 scope and promotion authority as described
   above; explicitly mark the 60–120-minute and 10-hour studies as different
   runs.
2. **Identity graph:** source occurrence, source revision, derived artifact,
   stage attempt, analysis run, assertion, match relation, policy decision, and
   benchmark run, with one cross-layer ID map.
3. **Status map:** namespaced stage/provider/assertion/review/benchmark status
   values and legal downstream transitions.
4. **Evidence map:** assertion-level mapping for technical, matched, visual,
   audio/transcript, editorial, and timing claims; resolve `AUDIO_OBSERVED`.
5. **Interval contract:** time domain, stream/timebase, endpoint semantics,
   source/proxy mapping, precision, and refinement eligibility.
6. **Dedupe policy:** raw match observation versus review state versus retrieval
   diversity action; no scheduler skip from unreviewed relations.
7. **Policy/egress contract:** immutable policy decision ID bound to source
   revision, artifact type, provider, purpose, and retention.
8. **Benchmark manifest correction:** content SHA-256 and Git commit/blob must
   be stored as separate fields; freeze the denominator and threshold owner.
9. **Gate-0 artifact boundary:** source manifest, run manifest, ranked
   candidates, human labels, and runtime/failure ledger only; no hidden UI,
   vector service, generic provider adapter, event scheduler, or edit path.

Until this packet exists, the implementation specification should remain
`PENDING ARCHITECTURE AUDIT` and the cross-memo result should remain
**NEEDS WORK**. The evidence is sufficient to prevent several classes of
premature implementation; it is not yet sufficient to certify a production
architecture.

## Final consistency assessment

**Overall:** C+ as a research corpus; strong safety instincts, incomplete
cross-memo interface discipline.
**Cross-memo consistency:** partial. Core invariants align, phase boundaries,
status semantics, evidence assignment, and truth ownership do not.
**Astra readiness:** **NOT READY FOR IMPLEMENTATION APPROVAL**.
**Next required action:** reconcile the packet above, then run only Gate 0 on a
consented local slice with actual source and runtime evidence.
