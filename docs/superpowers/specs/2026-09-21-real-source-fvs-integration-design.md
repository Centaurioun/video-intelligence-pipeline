# Real-Source FVS Integration Design v1

## 1. Purpose and User Workflow

This design extends the functional vertical slice from synthetic fixtures to one
explicitly authorized developer-local real video. It is a Gate-3 design
follow-up, not Gate-1 evidence, archive indexing, or production editing.

The user supplies one local source, one natural-language query, a frozen local
SigLIP model/index identity, and a current authorization scoped to that source.
The system measures the source and selected video stream, performs local
semantic retrieval, and refines ranked candidates against the original bytes.
Retrieval is only `MATCHED` evidence. Source-native integer PTS/timebase
measurement is the temporal authority. The system persists a `ReviewBundle`
and stops at `AWAITING_EDITORIAL_DECISION`; it never accepts Top-1 itself.

The user then supplies a separately persisted `HumanDecisionArtifact`. Only
that command may create a versioned REAL edit plan. The plan can be structurally
valid while `export_eligible=false`. A later, separately authorized command may
produce a local non-production preview through a new `LocalPreviewAdapter`,
then run independent verification, technical QC, and a digest-bound receipt.
Production render/export, protected/archive media, cloud/provider calls, model
downloads, Gate-1 promotion, and Gate-2 promotion remain unauthorized.

## 2. Verified Starting State

The current canonical main authority is `aed09ca6404c20609d6d14bd11e46e8392254fb9`.
The functional slice is preserved at
`integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`.
It already demonstrates the local/synthetic chain from inventory through
retrieval, source-native refinement, explicit editorial decision, versioned
plan, synthetic render, verifier, QC, and receipt. Those results are not real
media or production evidence.

The local semantic implementation is
`integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`.
The bounded real pilot is
`experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`.
The pilot measured 59 rows at 4.5-second sampling, 52.55 seconds of indexing,
seven frozen queries, byte-identical repeated query results, 7 STRONG retrieval
anchors, and 7/7 binding-eligible source-native refinements. Source SHA stayed
unchanged; provider activity and model download were not observed.

The current public `vip_fvs` coordinator remains synthetic-first: its inventory
calls `_synthetic_probe()`, its service materializes a fixture container, its
editorial principal is `SYNTHETIC_HUMAN`, and its renderer is synthetic-only.
The persistent local index and `refine_retrieval_candidate` are reusable only
when their real-source identity and evidence contracts are preserved.

## 3. Selected Architecture

Select a thin **two-phase real-source FVS service**:

```text
real source + authorization
  -> measured inventory/probe
  -> frozen local retrieval
  -> source-native PTS refinement
  -> immutable ReviewBundle
  -> AWAITING_EDITORIAL_DECISION

ReviewBundle + HumanDecisionArtifact
  -> REAL EditPlanRevision (export_eligible=false)
  -> optional separately authorized LocalPreviewAdapter
  -> verifier + technical QC + receipt
```

Add `RealSourceVerticalSliceServices` as a sibling of the existing service
protocol. It owns composition and artifact persistence; it does not subclass or
copy the synthetic service. The coordinator may retain a stage-order protocol,
but real mode is selected explicitly and must never fall back to synthetic mode.
The service is synchronous and local; no queue, daemon, workflow framework,
vector service, or new scheduler is justified for one source.

## 4. Alternatives Considered

**One-shot Top-1.** Rejected. It collapses `MATCHED` model inference into
editorial authority, makes the pause non-resumable, encourages semantic seconds
to become cuts, and makes it impossible to prove which measured refinement a
human accepted.

**Separate filename-only CLIs.** Retained only as low-level diagnostics. Bare
filenames cannot bind source revision, source digest, model generation,
candidate, refinement, policy, or plan revision. The primary UX needs durable
digest-addressed artifacts even if commands remain separate.

**Generic workflow framework first.** Rejected. Existing service seams,
canonical JSON envelopes, Gate-3 plan/revision models, and verifier/QC/receipt
mechanics are enough. A framework would add lifecycle and recovery complexity
before the real-source boundary has been validated.

## 5. Implementation Base and Pilot-Fix Preservation

Use `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
as the future implementation base. It is a descendant of
`integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`
and contains the tested pilot fix commit
`0a1c1a0218643b05d6c3652d1d08ac6d201d7094`.

The fixes in `src/gate3/container.py` preserve large/zero-size BMFF timing
handling and presentation-order PTS parsing. The fixes in
`experiments/persistent_local_index/local_model.py` preserve approved model-root
handling. The implementation must carry these paths forward explicitly and
must not restart from the pre-pilot implementation tip. Pilot evidence files
remain historical evidence; using this base does not authorize rerunning the
real pilot or broadening its source scope.

## 6. Real Source Inventory / Probe Boundary

Inventory remains the identity and authorization owner. A new local measured
probe provider supplies actual `ffprobe` JSON through an argv-only
`subprocess.run`, configured executable, source path, bounded timeout, and
fail-closed exit/JSON handling. No shell string, URL protocol, network input,
or implicit executable discovery is permitted. The probe artifact stores the
canonical JSON payload, its digest, tool identity/version, and invocation
configuration.

The source binding records opaque `source_revision_id`, exact source SHA-256,
byte count, locator (non-identity), selected stream index/type, and measured
time base. Every load-bearing boundary re-reads and checks the source SHA and
byte count. A change quarantines the dependent artifact; it never rewrites the
source or silently regenerates a bundle. The selected video stream is explicit.
Duration, start time, and nominal frame rate are observations only; no frame
identity or cut is inferred from FPS.

Reuse the existing Gate-0 hashing/identity shape and persistent-index media
probe/sampling code where contracts permit. Do not call `source_adapter`'s
`_synthetic_probe()`. Keep frame-level PTS extraction in the source-native
container/refinement boundary, not in a synthetic inventory seam. The probe
payload must be retained as a sidecar or artifact reference; a digest without
the measured payload is insufficient for later verification.

## 7. Real Retrieval and Measured Refinement

The persistent index provides a deterministic `SearchHit` containing source
SHA, source path, integer sampled PTS, timebase, rank, and score. A hit is a
non-binding `MATCHED` locator. Before refinement, the service verifies the path
exists and its current SHA equals the indexed SHA. It then measures the named
original bytes with the selected stream and the tested `parse_iso_bmff_timing`
path from the pilot.

Construct a `PtsTable` from measured integer presentation PTS and the measured
timebase. Confirm the hit PTS is a table member. For the one-frame envelope,
the endpoint is the first actual measured PTS strictly after the hit PTS; a
stream-tail case is allowed only through the measured tail rule. Never add a
frame duration, multiply seconds by nominal FPS, or convert a display timestamp
into ticks. Preserve DTS/composition evidence separately from presentation
order.

`refine_retrieval_candidate` receives the named source path, source revision,
selected stream, integer PTS bounds, and tool/config identity. It emits a
`MEASURED`, `source_pts`, binding-eligible refinement only after rehashing the
source after measurement and confirming no mutation. The semantic candidate
remains `MATCHED`, `semantic_seconds`, and `binding_eligible=false`; only the
measured refinement can enter a plan.

## 8. ReviewBundle and Pause/Resume Contract

`review_bundle.json` is a new immutable, JSON-Schema-backed artifact owned by
the real-source service, not a new Gate-0 artifact. Its record uses the
repository's canonical five-field JSON record shape: `record_id`, `record_type`,
`record_schema_version`, `record_digest`, and `payload`, with closed objects
(`additionalProperties=false`). This is a record shape, not the separate
Gate-0 `ArtifactEnvelope` dataclass/file-envelope contract.

The payload contains:

- `bundle_id`, `run_id`, creation time, and `review_status`;
- `source`: revision ID, SHA, byte count, selected stream, timebase, probe ref,
  probe digest;
- `authorization`: discovery/refinement policy refs, policy digest, and scope
  digest;
- `query`: query ID, text, and digest;
- `generation`: attempt/generation IDs, semantic-space ID, model identity,
  revision and weights digest, index ref/digest, and input digest;
- `candidate`: candidate ID, rank/score, `MATCHED` assertion and digest, and a
  semantic half-open interval for display only;
- `refinement`: refinement ID/status, source revision, stream, exact source-PTS
  half-open interval, timebase, attempt ID, evidence artifact ref/digest;
- `presentation`: derived human-readable times explicitly marked display-only;
- dependency digests and `decision: null`.

The prepare terminal state is exactly `AWAITING_EDITORIAL_DECISION`. A bundle
is stale if any source bytes/revision, selected stream/timebase/probe, policy or
authorization, query, model/processor/semantic-space, index membership,
candidate assertion, or refinement evidence changes or becomes unavailable.
Define two identities explicitly. `record_digest` covers the complete canonical
ReviewBundle record/payload, including non-authority metadata that the schema
retains. A separate `dependency_digest` covers only the load-bearing dependency
projection: source revision/SHA/byte count, selected stream/timebase/probe digest,
policy/authorization digests, query digest, model/processor/semantic-space and
generation/index identities, candidate assertion digest, and refinement evidence
digest. It excludes locator/path strings, display strings, creation timestamps,
host timing, and run-local presentation metadata. `prepare` uses
`dependency_digest` to find and return an already-sealed bundle for identical
dependencies rather than minting another record; changed dependencies create a
new bundle/attempt. Resume loads the immutable bundle in a fresh process and
does not rerun retrieval.

## 9. Human Editorial Decision Contract

`HumanDecisionArtifact` is separate from the ReviewBundle and is never produced
by the model path. It contains an opaque decision ID/version, ReviewBundle
`record_digest` and `dependency_digest`, candidate/refinement IDs, refinement
evidence digest, source revision and source SHA, target plan revision, stable
`principal_ref`, Gate-3 canonical decision class (`ACCEPT`, `REJECT`, or
`MODIFY`), non-empty rationale, optional accepted sub-interval and
`requested_modification`, run/attempt identity, policy ref, and its own canonical
digest. A human who is not ready to decide does not mint a Gate-3 editorial
decision: the ReviewBundle simply remains `AWAITING_EDITORIAL_DECISION`.
Requests for further refinement are represented as `MODIFY` with an explicit
`requested_modification`, matching the existing Gate-3 contract.

Validation is closed-schema and fail-closed: all referenced payload digests must
resolve; both ReviewBundle digests, the source revision, refinement ID/evidence
digest, and target plan revision must equal the sealed bundle; intervals must be
reduced, positive, half-open source-PTS values; and the principal must be a human
reference, not a model or `SYNTHETIC_HUMAN`. A changed choice, rationale, principal, policy, source,
refinement, or bundle creates a new immutable decision that supersedes the old
one. Replay verifies the original digest and references without re-deciding.
The decision is `EDITORIAL_INFERENCE`; it is not timing evidence, policy
permission, or export authority.

## 10. REAL Edit Plan and Timeline Placement

After decision validation, reuse the Gate-3 plan model to construct a REAL
`EditPlanRevision`. Pin the source revision and source SHA, accepted decision,
refinement ID/evidence digest, and superseded plan digest. A plan may be
structurally valid while `export_eligible=false`: current Gate-3 eligibility
also requires a resolving production policy decision and
`principal_authority_evidence`, which a bare human principal does not provide.
Do not populate that unavailable authority field merely to make a plan exportable.

The minimum placement is one `TimelinePlacement`: one accepted refinement,
one editorial decision ref, one mapping artifact from `source_pts` to
`timeline_time`, one explicit timeline domain/timebase, track `V1`, order `0`,
timeline start `0`, timeline end equal to the mapped clip duration, and
half-open endpoints. Mapping must be attributable and digest-bound; same-domain
overlap is rejected. Placement does not upgrade evidence or grant export power.

## 11. Non-Production Preview Architecture

Introduce a distinct `LocalPreviewAdapter`; do not weaken or reuse
`SyntheticRenderAdapter`. It accepts only a validated REAL plan with a current
`NON_PRODUCTION_PREVIEW` authorization, exact source/refinement/placement
digests, and local output root. It rejects production/export scope, missing or
stale authorization, non-source-PTS intervals, path escape, network protocols,
arbitrary filters, ambiguous streams, and source digest mismatch before invoking
any tool.

FFmpeg is the minimum justified mechanism: a measured `ffprobe` preflight and a
bounded argv-only local decode/encode invocation. The adapter writes atomically
and emits output path, byte count, SHA-256, tool/runtime identity, argv/config
digest, source immutability result, plan/placement refs, and
`production_eligible=false`. A preview artifact is not `VISUALLY_OBSERVED` or
`AUDIO_OBSERVED` without human inspection. Real preview execution requires a
new explicit owner authorization; the previous retrieval pilot authorization
does not carry forward. Production export remains unauthorized.

## 12. Verifier / QC / Receipt Flow

Reuse Gate-3 verifier mechanics that independently re-derive source SHA,
selected stream, measured PTS membership, tail rules, producer/verifier
separation, and evidence digests. Reuse fail-closed technical QC: checks are
`MEASURED`, a failed QC cannot be promoted, and receipts bind attempts and
artifact digests.

Do not copy synthetic receipt constants into real preview receipts. The real
profile records actual preview execution and tool observations while retaining
`NOT_OBSERVED` only for unresolved provider/cloud, archive-scale,
production/export, visual/audio inspection, and OS-level egress claims. The
receipt must not claim “no real-media execution” after a preview. No receipt
creates production authority.

## 13. Authorization Boundaries

Use distinct, current decisions for: (1) source discovery/hash/probe; (2)
local retrieval/index reads; (3) source-native refinement; (4) editorial
decision persistence; (5) non-production preview; and (6) any future production
export. Each is scoped to exact source revisions and artifact digests.

Discovery never authorizes embedding, preview, cloud egress, or export. Retrieval
never authorizes editorial acceptance. Preview never authorizes production.
Bare principal strings never create `principal_authority_evidence`. Expiry,
revocation, or scope mismatch quarantines downstream artifacts.

## 14. Developer CLI / API

Expose the smallest three-command flow:

```text
vip-fvs real prepare --source <local-file> --query <text> --index-root <dir> \
  --model-root <dir> --model-identity <id> --model-revision <rev> \
  --weights-sha256 <sha> --run-dir <dir>

vip-fvs real decide --review <review-bundle.json> \
  --decision-file <decision.json> --output <edit-plan-rN.json>

vip-fvs real preview --plan <edit-plan-rN.json> \
  --preview-authorization <authorization.json> --output <dir>
```

`prepare` emits the bundle and exits with `AWAITING_EDITORIAL_DECISION`.
`decide` validates the complete decision artifact and emits a REAL plan only.
`preview` is optional, local, non-production, and separately authorized. Each
command prints a compact JSON summary while durable details remain in `run-dir`.

## 15. Evidence Semantics

Source hash, byte count, ffprobe/container facts, selected stream, PTS/timebase,
output digest, and technical QC are `MEASURED`. Semantic retrieval hits and
scores are `MATCHED` and non-binding. Human acceptance and rationale are
`EDITORIAL_INFERENCE`. Actual human inspection is required for
`VISUALLY_OBSERVED` or `AUDIO_OBSERVED`. `NOT_OBSERVED` is only a state marker;
it is never substituted for an evidence class.

## 16. Failure / Staleness / Idempotency Rules

Repeated prepare with an identical `dependency_digest` returns the existing
sealed bundle (and therefore the same `record_digest`); source, policy, query,
model, index, probe, or load-bearing configuration changes produce a different
`dependency_digest` and create a new attempt and bundle. Repeating the same decision against the same bundle
digest is read-only/idempotent. A changed decision creates a superseding
decision and plan revision. Source mutation, changed model/generation, modified
refinement evidence, modified decision JSON, stale authorization, or changed
plan inputs blocks resume with `STALE`/`QUARANTINED`; no best-effort repair is
allowed. Receipts are idempotent for the same terminal digest and historical
stale receipts remain retained.

## 17. Testing Strategy

Use injected synthetic containers and fake local model objects to test the real
service without new real-media execution. Required tests cover: measured probe
and selected-stream binding; real orchestration; durable pause/resume in a fresh
process; source SHA mutation; stale model/index/policy; decision bundle/refinement
digest mismatch; changed-decision supersession; REAL plan with export disabled;
VFR presentation-order PTS preservation; malformed/tail PTS; preview refusal
for production scope; output byte/digest attribution; verifier/QC contradiction;
and non-reuse of `SyntheticRenderAdapter`. A successful preview test must still
not claim visual/audio observation.

## 18. Implementation Units

1. **Measured real probe/inventory adapter** — owns local ffprobe invocation,
   probe artifact, source identity, selected stream, and mutation checks.
   Depends on Gate-0 identity/policy contracts. Acceptance: measured probe and
   exact source binding are reproducible and fail closed.
2. **Real-source service/coordinator** — owns explicit real-mode composition
   and stage boundaries. Depends on the probe and local retrieval/refinement
   seams. Acceptance: no synthetic fallback and durable prepare pause.
3. **ReviewBundle schema/persistence** — owns closed schema, canonical digest,
   dependency digest, and stale-state loading. Acceptance: immutable,
   fresh-process resumable bundle.
4. **Human decision validator** — owns decision schema, exact bindings,
   principal/rationale checks, and supersession. Acceptance: model cannot create
   or mutate a decision.
5. **REAL plan/placement bridge** — owns Gate-3 plan revision, source/evidence
   pins, mapping, and one-clip placement. Acceptance: structural REAL plan with
   `export_eligible=false`.
6. **LocalPreviewAdapter and preview receipt profile** — owns separately
   authorized FFmpeg preview, output attribution, and refusal rules. Acceptance:
   zero output for production requests and digest-bound non-production output.
7. **Verifier/QC/CLI and idempotency integration** — owns command wiring,
   independent checks, receipts, and replay tests. Acceptance: prepare/decide/
   preview behavior is deterministic and stale inputs fail closed.

## 19. Explicitly Deferred / Out of Scope

Archive-wide or protected media; multi-source discovery; cloud/provider calls;
model acquisition; ASR; VDF; vector services; durable schedulers; custom UI;
multi-track editing; production render/export; visual/audio quality claims
without inspection; Gate-1 winner selection; Gate-2 promotion; Gate promotion;
and OS-level egress denial are all deferred or unauthorized.

## 20. Risks and Reconsideration Triggers

Reconsider the thin service if measured real runs require restart/recovery,
queueing, or scale beyond one local source. Reconsider the probe boundary if
the chosen ffprobe JSON cannot be retained and independently revalidated.
Reconsider timeline mapping if a real clip requires multi-track, rate-change,
or non-half-open semantics. Reconsider preview only if FFmpeg cannot preserve
the required source attribution and technical evidence. Any request to add
production authority, protected media, provider access, or a new Gate requires
a new owner authorization and design review.

## 21. Owner Review Gate

This document is the complete architectural design for the milestone. Owner
review is required before writing the implementation plan. Approval of this
specification does not authorize real preview execution, production export,
Gate promotion, or implementation outside the seven bounded units above.