# Cross-critique 03 — Ingest-to-edit handoff

**Wave:** 3

**Scope:** compatibility review of `01-dedupe-provenance.md`,
`07-editing-qc.md`, and `08-orchestration.md` only

**Status:** architecture-audit input; not an implementation approval

## Executive verdict

**REASONED INFERENCE:** The three memos are directionally coherent. They agree
that source bytes are immutable, a verified revision is the identity boundary,
VDF-like matches are candidate relationship evidence, temporal refinement must
return to the verified original, edit plans and renders are append-only, and
proxies/chunks are managed derived artifacts. No direct policy contradiction
was found in those core rules.

The handoff is not yet implementation-ready. The principal risk is not an
unsafe recommendation; it is that the same fact can be represented in several
places with different names or lifecycle semantics. The following seams must
be closed before an ingest-to-edit implementation is approved:

| Seam | Current fit | Missing handoff or duplicated state |
| --- | --- | --- |
| Identity | Strong conceptual fit | `asset_id`, `source_id`, `canonical_id`, `source_asset_id`, `revision_id`, and `sha256` are not assigned one authoritative ownership path. |
| Temporal refinement | Strong safety boundary | No explicit orchestrator stage/run connects a VDF candidate relation to the editing memo's `refined_source` record. |
| Edit planning | Append-only plan and artifact intent fit the durable-artifact model | The edit state machine and orchestration stage-run state are two unconnected status systems. |
| Resumability | Durable attempts, leases, chunks, and bounded QC loops fit | VDF's `(run_id, result_row_id)` import key is not sufficient as the cross-run artifact idempotency key. |
| Proxy lifecycle | Both memos require source-linked, non-replacing proxies | The edit plan has a proxy relationship but no mandatory reference to the orchestration proxy manifest/digest. |
| Non-mutation | All three prohibit normal source mutation | VDF exposes destructive CLI options; enforcement must be an adapter/orchestrator control, not only a policy statement. |

**RECOMMENDATION FOR ASTRA:** Freeze one cross-stream handoff contract before
implementation. It should make the orchestrator the execution/state owner, the
identity/provenance layer the relationship and revision owner, and the edit
plan the immutable editorial-intent owner. Other documents should reference
these records rather than copy independent values as new sources of truth.

## 1. Review boundary and evidence posture

### OBSERVED EVIDENCE

- `01-dedupe-provenance.md` explicitly separates project-owned canonical
  identity from VDF path/cache identity, models VDF output as typed relation
  evidence, preserves approximate offsets, and proposes a later deterministic
  PTS/timebase refinement (`01-dedupe-provenance.md:120-149, 160-185`).
- `07-editing-qc.md` separates a semantic candidate from a refined source
  range, requires source identity and technical validation before export, and
  makes plan revisions, render artifacts, and QC reports append-only
  (`07-editing-qc.md:206-234, 325-381, 689-729`).
- `08-orchestration.md` separates asset, immutable revision, artifact, and
  stage run; requires a durable event log, idempotency, leases, independent
  chunks, reference-aware proxy retention, and source-preserving execution
  (`08-orchestration.md:148-220, 223-312, 314-420`).
- All three documents mark the material runtime behavior and target-archive
  benchmark as not observed. Their contracts are proposals and audit gates,
  not evidence that a production adapter, refinement tool, renderer, or
  scheduler already exists.

### REASONED INFERENCE

The correct cross-critique target is the boundary between proposed records and
their ownership, not a choice of database, renderer, provider, or VDF release.
The documents can be made compatible without selecting those reversible
technologies.

### UNVERIFIED ASSUMPTION

No actual VDF result, source materialization, proxy, refinement run, edit plan,
or restart/fault-injection trace was available in these three memos. The
handoffs below therefore require fixture evidence before they may be called
verified.

### RECOMMENDATION FOR ASTRA

Treat the matrix and gates in this critique as cross-document acceptance
conditions. Do not infer compatibility merely because similarly named fields
appear in more than one proposal.

## 2. Identity: revision truth versus editorial references

### OBSERVED EVIDENCE

- The dedupe memo proposes a project-owned graph with stable `asset_id`, strong
  content identity, source/derived relation direction, relation type, match
  mode, candidate offset, precision, and review status. It warns that VDF
  `GroupId`, absolute paths, `OsHash`, and sidecar keys are not durable project
  identity (`01-dedupe-provenance.md:108-149`).
- The orchestration memo defines an `asset` as a logical item and a `revision`
  as immutable verified bytes. A path/name/mtime alone cannot identify a
  revision; a byte change at the same path creates a new revision
  (`08-orchestration.md:176-220, 261-285, 447-463`).
- The edit memo's illustrative plan carries `source_id`, `canonical_id`, path,
  `sha256`, and `source_revision`, and requires every timeline clip to point to
  one source asset rather than only a URL or provider ID
  (`07-editing-qc.md:245-321, 325-350`).

### REASONED INFERENCE

The identity policies fit only if the edit-plan fields are references or
validated snapshots, not a second identity system. As written, a future
implementation could independently populate `source_id` from a path,
`canonical_id` from a dedupe decision, `source_revision` from an orchestration
run, and `sha256` from a proxy. That would allow an internally well-formed
plan to point at the wrong bytes.

The terms also carry different scopes: `asset_id` is logical identity,
`revision_id` is immutable bytes, `canonical_status`/`source_role` is a
governance decision, and a VDF relation is an observation. “Canonical” must
not silently become a synonym for “largest file,” “VDF group representative,”
or “current path.”

### UNVERIFIED ASSUMPTION

The memos do not decide whether `canonical_id` is a separate durable entity,
an alias for `asset_id`, or a projection of a reviewed relation graph. They
also do not define how a Drive identity, local locator, materialized SHA-256,
and a dedupe relation are reconciled when a file is moved or re-encoded.

### RECOMMENDATION FOR ASTRA

Define one identity handoff with these minimum meanings:

```text
asset_id       logical project-owned media identity
revision_id    immutable verified byte revision
content_digest full digest of the revision bytes
source_locator path/Drive identity attached to the revision, never identity alone
canonical_status/source_role
               reviewed governance projection, reversible and reasoned
relation_id    project-owned observation linking source/derived revisions
```

The edit plan should reference `asset_id` and `revision_id`; `canonical_id`
should be retained only if the identity design explicitly defines it. Its
`sha256` and technical metadata may be immutable snapshots for audit display,
but validation must compare them with the orchestration revision/artifact
manifest. A VDF relation should reference both the source and clip revisions
when available; a path-only relation is not eligible for deterministic edit
planning.

Do not duplicate the identity decision in the plan, VDF cache, proxy filename,
or provider task ID. A mismatch must block refinement/render and emit a
durable event rather than silently repairing one record from another.

## 3. Temporal refinement: candidate evidence to source-range authority

### OBSERVED EVIDENCE

- The dedupe memo states that VDF partial offsets are integer-second,
  approximate `MATCHED` evidence; VDF does not export the internal frame PTS
  or time base. It proposes separate VDF-candidate and deterministic-refinement
  records and says only verified refinement may authorize an edit cut
  (`01-dedupe-provenance.md:70-92, 155-185`).
- The edit memo requires a candidate window and a separate `refined_source`
  record containing source frame/PTS, timebase, method, and evidence class. It
  prohibits promoting semantic decimals or output timestamps to source-frame
  precision and blocks a final render when required refinement is unobserved
  (`07-editing-qc.md:273-321, 325-381, 440-500`).
- The orchestration memo's chunk manifest allows both PTS/timebase fields and
  semantic start/end fields, and says final refinement must resolve the verified
  original revision or a byte-identical materialization, not an untracked proxy
  (`08-orchestration.md:314-365, 373-400`).

### REASONED INFERENCE

The precision boundary is compatible, but the producer/consumer handoff is
missing. The scheduler's example stage list (`segment`, `embed`, `transcript`,
`enrich`, `index`) does not name a `temporal_refinement` or `range_refinement`
stage. Without one, a worker could write PTS fields directly into the edit plan
or treat a proxy/chunk's nominal seconds as the authoritative source range.

There is also a legitimate evidence-class difference that must be preserved:
a VDF candidate is normally `MATCHED`, while a model/editor semantic candidate
may be `VISUALLY_OBSERVED` or editorial metadata. The edit memo's example uses
`VISUALLY_OBSERVED`, but the shared contract must not coerce VDF evidence into
that class or collapse both into a confidence score.

The three records need one explicit direction:

```text
relation observation (MATCHED candidate)
  -> deterministic refinement stage run on source + clip revisions
  -> refined source-range artifact (MEASURED or typed failure/ambiguity)
  -> edit-plan clip.refined_source
  -> timeline/render mapping
```

### UNVERIFIED ASSUMPTION

It is not observed whether the intended refinement compares a derived clip to a
candidate source window, probes only the canonical source, or supports VFR,
non-zero start time, discontinuities, and different stream indexes. The memos
also leave exact timebase, frame-origin, interval (inclusive/half-open), and
end-PTS semantics open (`07-editing-qc.md:367-381`).

### RECOMMENDATION FOR ASTRA

Add an explicit `temporal_refinement` stage/run to the orchestration contract.
Its idempotency input must include source and clip revision digests, the
relation/candidate observation, refinement schema/method, stream selection, and
tool version. Its output should be the single source of measured timing truth,
with at least:

```text
source_revision_id, clip_revision_id (when applicable), stream_index,
start_pts, end_pts, time_base, start_time, frame in/out when measured,
interval_semantics, method/tool version, candidate relation_id,
status = VERIFIED | AMBIGUOUS | FAILED | NOT_OBSERVED,
evidence_class = MEASURED
```

`07-editing-qc.md` should consume this record by reference in
`refined_source`; it should not independently recompute or overwrite it.
`08-orchestration.md` should block a final edit stage when the refinement is
not `VERIFIED`, while allowing a clearly labelled review-window preview. All
candidate seconds, relation flags, and failed/ambiguous reasons remain
immutable alongside the measured result.

Normalize `in_pts/out_pts`, `start_pts/end_pts`, `timebase`, and frame-boundary
semantics into one contract before implementation. “Required when available”
is acceptable for diagnostic proxy/chunk artifacts, but a claimed final source
cut requires the declared deterministic fields or an explicit block.

## 4. Edit-plan state versus durable stage state

### OBSERVED EVIDENCE

- The edit memo proposes the domain state machine
  `DRAFT -> SOURCE_RESOLVED -> RANGE_REFINED -> PLAN_VALIDATED ->
  PREVIEW_RENDERED -> PREVIEW_REVIEWED -> FINAL_RENDERED -> QC_REPORTED`,
  followed by `PASS`, `REVISE`, or `BLOCKED/ERROR`; plan revisions create new
  artifacts and preserve old ones (`07-editing-qc.md:689-729`).
- The orchestration memo proposes durable stage-run states such as `PENDING`,
  `CLAIMED`, `RUNNING`, `SUCCEEDED`, `STALE`, `RETRY_WAIT`, `BLOCKED`,
  `UNCERTAIN`, `RECONCILING`, `FAILED_PERMANENT`, `CANCELLED`, `SKIPPED`, and
  `PARTIAL`, with leases and an event log (`08-orchestration.md:188-220,
  148-174`).
- Both memos require immutable artifacts, explicit validation, and no promotion
  based only on a filename, process exit, or model score
  (`07-editing-qc.md:345-350, 725-729`; `08-orchestration.md:223-258`).

### REASONED INFERENCE

These are complementary dimensions, but they are currently easy to implement
as duplicated state. A QC-triggered `REVISE` is a new editorial plan revision;
an interrupted render with the same plan is an operational retry of the same
stage run. A source hash change is a new orchestration revision and can stale
dependent plan work. A tool/profile change can create a new artifact without
changing editorial intent. These events must not all be represented as a
single incrementing “attempt.”

The durable event log should be the execution truth. The edit state machine
should be the plan/approval projection linked to those events, not a second
queue, lease, retry counter, or hidden artifact registry.

### UNVERIFIED ASSUMPTION

The documents do not specify whether an edit plan itself is an orchestrated
artifact, how plan validation events are keyed, or how a scheduler maps
`PREVIEW_RENDERED`/`QC_REPORTED` to `SUCCEEDED`, `PARTIAL`, `BLOCKED`, and
`RETRY_WAIT`. They also do not specify whether old plans remain renderable
after a source revision becomes `STALE`.

### RECOMMENDATION FOR ASTRA

Use orthogonal keys and states:

```text
source revision: asset_id + revision_id
plan identity:   plan_id + plan_revision + plan_digest
stage execution: stage_run_id + attempt_id + lease/retry state
artifact:        artifact_id keyed by input digests and profile/tool version
QC decision:     report_id + decision (PASS/REVISE/BLOCKED/ERROR)
```

Rules for the handoff:

1. Retrying a failed or uncertain render with unchanged plan, source, profile,
   and dependencies keeps the same plan revision and converges on the same
   artifact key; it does not create a new editorial revision.
2. A QC `REVISE` proposal names changed plan fields and creates a new
   `plan_revision`, render artifact, and QC report. Prior records remain
   inspectable.
3. A changed source digest creates a new `revision_id`; dependent runs become
   `STALE` or `BLOCKED` until a new plan/reference is resolved. The old plan is
   not silently rebound to new bytes.
4. A renderer/profile/tool change creates a new artifact key and preserves the
   prior artifact, even when the plan revision is unchanged.

Include `plan_id`, `plan_revision`, and `plan_digest` in the orchestration
event/artifact manifest for preview, final render, and QC stages. Expose edit
state as a projection of those durable records, with any manual approval
recorded as an event.

## 5. Resumability and duplicate state at the VDF boundary

### OBSERVED EVIDENCE

- The dedupe memo recommends isolated VDF run directories, captured executable
  and settings provenance, and idempotent result import by `(run_id,
  result_row_id)` (`01-dedupe-provenance.md:192-221`).
- The orchestration memo derives deterministic idempotency from revision digest,
  stage, schema, profile/config, and dependency artifact digests; it requires
  provider reconciliation after uncertain calls and disallows basename/path or
  provider task ID as the sole key (`08-orchestration.md:223-259`).
- The orchestration memo explicitly requires `UNCERTAIN` reconciliation,
  independent chunk resume, durable attempts, leases, and partial visibility
  (`08-orchestration.md:201-220, 289-340`).
- The edit memo requires finite iteration, compute/cost/time/storage bounds and
  keeps provider failures separate from visual/editorial `REVISE`
  (`07-editing-qc.md:689-729`).

### REASONED INFERENCE

`(run_id, result_row_id)` is a valid observation identity for one imported VDF
execution, but it is not by itself a convergence key across repeated scans.
If a worker repeats the same scan with a new `run_id`, the same relation may be
imported as a second artifact; if a run is resumed after a crash, the importer
may not know whether a row was already committed. Conversely, deduplicating
only by source paths could merge observations from different source revisions.

Operational retry and analytical rerun are also different: a retry after a
crash should reconcile the same stage/input key, while a new VDF settings or
binary revision should preserve a new observation and explain any changed
relation. The current memos imply this distinction but do not state it as a
single handoff rule.

### UNVERIFIED ASSUMPTION

The VDF JSON row has not been exercised, so stable row identity, group ordering,
serialization, partial output, cancellation, and resume behavior are all
`NOT_OBSERVED`. No provider task or external detector has demonstrated
idempotency-key support.

### RECOMMENDATION FOR ASTRA

Maintain two identifiers:

```text
observation_id = hash(run_id, normalized_result_row_id)
relation_key   = hash(input_inventory_revision, source_revision_id,
                     clip_revision_id, detector/version, settings_digest,
                     normalized relation payload)
```

`observation_id` preserves every run's provenance and is unique on import.
`relation_key` is the convergence/index key for a repeated identical analysis;
it must not erase a later observation, score, or failure. Keep the `run_id`,
input inventory revision, output digest, and tool/configuration provenance on
each observation. The orchestrator should execute VDF as a stage run with a
lease and an `UNCERTAIN` state; the importer should commit relation evidence
atomically before acknowledging the stage.

For partial relations, preserve exclusions such as already-grouped, no-audio,
decode failure, and below-ratio as explicit run evidence where available. An
empty or partial imported graph must not be projected as “no duplicate.”

## 6. Proxy/chunk lifecycle and edit-plan references

### OBSERVED EVIDENCE

- The orchestration memo gives proxies/chunks a managed derived-artifact
  lifecycle, keys proxies by source revision/profile/tool version, validates
  them before atomic commit, retains source timing mapping, and permits
  garbage collection only after reference checks (`08-orchestration.md:314-371`).
- The edit memo allows preview input to be a linked proxy but requires the final
  artifact to use original source or an explicitly approved mezzanine. It
  requires the proxy/source relationship and render profile in provenance and
  distinguishes preview from final (`07-editing-qc.md:568-602`).
- The dedupe memo says VDF databases, embeddings, sidecars, and temporary files
  are disposable external-tool caches, not canonical lineage, and that VDF
  candidates must not replace deterministic source refinement
  (`01-dedupe-provenance.md:128-149, 160-185, 210-221`).

### REASONED INFERENCE

The lifecycle policies fit, but “proxy” has two representations: the edit
plan's conceptual relationship and the orchestration memo's committed artifact
manifest. If both carry independent path, digest, timing, and profile values,
they can drift. VDF sidecars add a third cache-like representation that must
not be mistaken for either project proxy or source revision.

The preview/final boundary is safe only if the plan records the exact proxy
artifact used for preview and the exact source revision/mezzanine used for
final. A lower-resolution or re-encoded proxy may preserve neither source PTS
nor crop behavior; a preview can therefore validate composition without
authorizing source-range precision or final equivalence.

### UNVERIFIED ASSUMPTION

No proxy has been generated or compared with an original. It is not observed
whether the selected encoder/profile preserves duration, audio alignment,
timebase, VFR behavior, or enough source mapping for the planned refinement.
Retention references also have not been exercised across superseded plan
revisions and QC reports.

### RECOMMENDATION FOR ASTRA

Make the orchestration proxy manifest authoritative. The edit plan should carry
only a validated `proxy_artifact_id`/digest, `source_revision_id`, profile, and
known limitations; it should not invent a second proxy identity. The manifest
must include source revision digest, profile/tool versions, output digest,
technical validation, and source timing mapping.

Require these controls:

- Temporal refinement runs against the verified source revision by default. A
  proxy may narrow a review window only when its mapping is explicit and the
  result remains a candidate, not measured source PTS.
- A preview render records `plan_digest`, `proxy_artifact_id`, and its own
  output digest. A final render records the original/mezzanine revision and
  must pass source-range and export gates.
- Reference-aware retention includes all non-superseded and audit-retained
  plan revisions, render/QC reports, sampled manifests, and relation evidence,
  not just pending stage runs. Marking a proxy `RECLAIMABLE` must not make an
  old plan impossible to inspect or reproduce under the retention policy.
- VDF databases, ONNX weights, and detector sidecars remain external caches;
  if an edit or QC record depends on them, copy the required run provenance
  and relation evidence into the project-owned ledger first.

## 7. Non-mutation policy and enforcement boundary

### OBSERVED EVIDENCE

- The dedupe memo records that VDF exposes trash/permanent-delete flags but
  recommends a read-only adapter that never passes them
  (`01-dedupe-provenance.md:192-221`). It also requires canonicalization to
  remain reversible and to preserve every source/derived file
  (`01-dedupe-provenance.md:120-122, 147-149`).
- The edit memo states that revisions must not erase prior plans, renders, QC
  reports, or source media, and explicitly excludes deleting, deduplicating, or
  replacing source media (`07-editing-qc.md:345-350, 689-707, 782-797`).
- The orchestration memo makes read-only source access, managed output roots,
  no writes beside source paths, source-hash invariance, and separate derived
  garbage collection architecture invariants (`08-orchestration.md:343-371,
  402-420, 447-463`).

### REASONED INFERENCE

There is strong policy fit. The remaining risk is enforcement: a wrapper that
merely intends to be read-only can still invoke a destructive VDF flag, let a
renderer write beside a source, or delete a source during partial success. The
non-mutation rule must therefore be an execution contract with allowlists,
isolated roots, and verification, not only a field in a plan or an instruction
to an operator.

Drive materialization and cache eviction do not violate the rule when they copy
verified bytes into a managed root and remove only unreferenced derived copies.
They do violate it if a mounted path is treated as mutable local working space
or if cache cleanup follows a source path rather than a managed artifact ID.

### UNVERIFIED ASSUMPTION

No full interrupted/resumed run has shown pre/post source hash, size, metadata,
or permissions unchanged. No runtime sandbox, process allowlist, VDF command
rejection, renderer output-root check, or garbage-collector reference audit was
exercised.

### RECOMMENDATION FOR ASTRA

Enforce one common source-preservation guard across VDF, refinement, proxy,
render, QC, and garbage collection:

1. Resolve and record the verified `revision_id` and source locator before the
   stage starts; open source bytes read-only.
2. Allow writes only under a managed run/artifact root outside the source tree.
3. For VDF, expose an allowlist of read-only scan/compare options and reject
   deletion/action flags before process launch; isolate its DB/cache.
4. Commit derived output only after output digest and technical validation;
   never promote a temporary or partial path to a final artifact.
5. On success, failure, cancellation, uncertainty, and partial chunk failure,
   retain source bytes and already committed derived evidence.
6. Run a pre/post fixture check of source digest, size, and metadata, including
   resumed execution and derived garbage collection. A failed check is a hard
   block, not a warning.

## 8. Cross-stream contract to freeze before implementation

### OBSERVED EVIDENCE

The three memos already identify the necessary ingredients: project-owned
identity and relation evidence (`01`), candidate/refined/timeline separation
and append-only edit plans (`07`), and durable events/artifacts/idempotency and
source-preserving stage execution (`08`). None currently specifies the full
record-level handoff or an implementation approval.

### REASONED INFERENCE

A compact contract can eliminate most duplication without freezing technology:

```text
Ingest/materialization
  -> asset_id + verified revision_id/content_digest
  -> technical probe/materialization artifact

Dedupe observation
  -> relation_id + observation_id + relation_key
  -> candidate range/precision/evidence + source/clip revision references

Temporal refinement stage
  -> refinement artifact linked to relation_id and revision digests
  -> MEASURED PTS/timebase or explicit ambiguity/failure

Edit plan
  -> plan_id + plan_revision + plan_digest
  -> source/revision references, candidate preserved, refined record referenced,
     timeline/reframe/caption/audio intent

Render/QC stages
  -> artifact manifests keyed by plan/source/dependency digests
  -> immutable preview/final outputs and evidence-scoped QC reports
```

The orchestration event log owns transitions, attempts, leases, retry state,
and external-task reconciliation. The provenance layer owns source/revision
identity and relation observations. The edit layer owns editorial intent,
approval, and QC decisions. Each layer may project a display status, but only
one layer should own each durable fact.

### UNVERIFIED ASSUMPTION

The proposed contract has not been tested against a real multi-source montage,
VFR input, overlapping partial clips, a changed file at the same path, a proxy
profile change, or a kill/resume at each external boundary. The exact fixture
set and acceptance thresholds remain open in the three source memos.

### RECOMMENDATION FOR ASTRA

Before build approval, require a bounded fixture matrix and fault-injection run
that demonstrates all of the following:

- Repeated ingestion of identical bytes reuses the same revision and does not
  duplicate committed proxy/refinement/render artifacts.
- A same-path byte change produces a new revision and prevents stale refined
  ranges or plans from being reused.
- A VDF candidate retains its original `MATCHED` precision/evidence, while a
  refinement run produces a separate `MEASURED` result or explicit failure.
- A three-source 1–4 second plan resolves each clip to one source revision,
  timeline placement, and proxy/final artifact reference without path-only
  identity.
- Killing the worker after materialization, VDF submission, refinement,
  preview, and final-render submission resumes or reconciles without duplicate
  external work or lost evidence.
- A QC `REVISE` creates a new plan/artifact/report; an operational retry keeps
  the same plan revision; a source change stales dependent work.
- A proxy/profile change creates a new derived artifact and leaves old
  audit-retained evidence inspectable.
- Source digest, size, and metadata remain unchanged after success, failure,
  interruption, cancellation, partial completion, and derived-artifact GC.

Until these gates pass, the safe output is a reviewable candidate graph plus a
versioned draft edit plan with explicit `NOT_OBSERVED`/`AMBIGUOUS` fields—not a
frame-accurate cut list or final render claim.
