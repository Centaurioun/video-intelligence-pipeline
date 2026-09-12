# Astra reviewer 02 — identity, evidence, status, and time contracts

Architecture recommendation; no runtime or implementation approval. Inspected
workspace HEAD: `803628d4f3ebf4ce89a2b2828c494a211314e019`.

## Evidence basis and challenge

`Video_Intelligence_Pipeline_Raporu_v1.0.md` §§4, 8, 12, 34, 48–49, 62–63
provides the original four evidence classes, mixed segment object, VFR warning,
flat video states, and provenance requirements. The authoritative report is
preserved evidence, not a frozen schema. `docs/audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md`
§§5, 9, 12 identifies unresolved joins. Concrete contradictions are documented in
`docs/research/pre-astra/cross-critiques/01-temporal-model.md` T1–T5 and
`docs/research/pre-astra/cross-critiques/06-global-consistency.md` §§2–5.
`docs/research/pre-astra/10-data-model-provenance.md` §§3–8 supplies the candidate
identity graph. `docs/research/pre-astra/12-adversarial-critic.md` supplies the
small experiment boundary. These are static inspected documents; source-media
timing, ASR accuracy, and runtime rebuildability are `NOT_OBSERVED`.

The Phase-0.5 append-only graph is conceptually sound but must not imply an event
database prerequisite. One manifest plus immutable records can express these
joins. Freeze identity and permissions; defer physical tables, services, and
event sourcing. A full multimodal segment object is a projection, never truth.

## C1 — canonical identity graph (`FROZEN_NOW`)

| Record | Identity and authoritative content | Mutability/rebuild rule |
| --- | --- | --- |
| Source occurrence | Opaque occurrence ID; scoped external object locator or local observation context | Locator observations append; rename alone changes no content identity. Local rename reconciliation may remain unknown; do not guess identity from path. |
| Capture/revision | Opaque revision ID linking occurrence, capture, external revision if observed, byte count, full SHA-256, and verification evidence | Immutable evidence of bytes read. Same hash in two occurrences preserves both capture/consent contexts. |
| Content identity | Algorithm + full-byte digest + byte count | Byte identity only; never ownership, preference, consent, or source lineage. Fast hash/mtime are discovery hints only. |
| Derived artifact | Artifact ID, digest/type, parent revision/artifact IDs, producer attempt, retention and availability | Immutable descriptor; bytes may expire by policy with a tombstone. Never claim expired evidence is replayable. |
| Stage attempt | Unique attempt ID; logical task/idempotency key, inputs, config digest, start/end, outputs and errors | Immutable terminal record; retry is a new attempt linked to predecessor. Current stage view is rebuilt from attempts. |
| Analysis invocation | Invocation ID subordinate to one stage attempt; exact capability/provider/model/config, request/response artifact IDs | Owns provider protocol outcome, not stage success. Multiple calls may belong to one attempt. |
| Assertion | Assertion ID, single predicate/value, subject revision/interval, evidence envelope | Immutable claim; corrections create linked superseding claims. |
| Match relation | Relation ID over two exact revisions/intervals; method/run, direction, score/uncertainty | Immutable observation; review/presentation are separate records. |
| Vector/index | Embedding artifact links input/space/run; index build links frozen artifact set/config | Index and search projections rebuildable; provider ID/point ID never source identity. Embedding bytes retained as artifacts if deterministic regeneration is unavailable. |
| Benchmark run/judgment | Run references frozen corpus/query/gold versions; each judgment names query, revision/interval, reviewer/rubric | Immutable evaluation evidence; aggregate metrics are versioned projections. |
| Policy/review decision | Decision ID, authority, exact subject/action/scope, validity and predecessor/revocation links | Immutable decisions; effective permission is recomputed at use time. |

Logical graph: occurrence → capture/revision → input manifest → stage attempt →
invocation/output artifacts → assertions; match edges join revisions; benchmark
judgments join query and revision/interval; policy decisions bind actions over
the exact input set. Every derived record resolves this chain without consulting
mutable UI, provider, vector, or filename state. IDs are opaque collision-resistant
records; content hashes and logical idempotency keys are distinct fields.

Reject one mutable `segment.json`, provider IDs as primary keys, and dedupe groups
as revisions. Exact-byte reuse can save computation only with explicit compatible
run inputs/config and policy; a same-hash occurrence never inherits consent.
Reconsider storage representation when measured joins/scale demand it; the graph
invariant is not technology-dependent. Gate 0 needs only records actually produced,
not empty records or services for later analysis, editing, or policy workflows.

## C2 — assertion-level evidence (`FROZEN_NOW`)

Envelope minimum: assertion ID; subject revision/interval; predicate and value;
class; modality; producer kind and run/reviewer; evidence artifact references;
input coverage; creation time; uncertainty (including unknown); assertion state;
supersession links; review references; retention/replay availability. Typed raw
payload and normalized claim remain separately identifiable.

| Class | Meaning and permission limit |
| --- | --- |
| `MEASURED` | Named deterministic measurement/calculation against identified bytes/stream; derivation links required. A measured timestamp is not a measured action. |
| `MATCHED` | Comparison-derived relation or similarity score with method/inputs; never canonicality, truth, or cut permission. |
| `VISUALLY_OBSERVED` | Content claim grounded in identified visual input supplied to model/human. Record actual known sampling coverage; native provider internal sampling may be unknown. It asserts grounding, not correctness. |
| `AUDIO_OBSERVED` | Additive fifth class for ASR, acoustic, or human-listening claims grounded in identified audio. Required `method=ASR/model/human`, channel/audio revision and coverage. ASR words and word times are uncertain model outputs, not deterministic measurements or visual claims. |
| `EDITORIAL_INFERENCE` | Preference, interpretation, recommendation, or rubric score derived from referenced observations. No factual or technical permission follows from a high score. |

Adding `AUDIO_OBSERVED` preserves the four required distinctions rather than
forcing transcript semantics into a false class. Text-only reconstruction without
audio provenance cannot claim `AUDIO_OBSERVED`; preserve it as an input artifact
with unknown origin, and any derived interpretation as inference. A model's
“teacher said X while raising an arm” becomes linked audio and visual claims plus
an uncertain alignment claim. Decoded sample rate is `MEASURED`; ASR text is
`AUDIO_OBSERVED`; “excellent hook” is `EDITORIAL_INFERENCE`.

`NOT_OBSERVED` is availability, not a fifth/sixth class, falsehood, or zero. An
absent value has no instantiated evidentiary claim (`class=null`); an expected
class may be schema metadata but cannot label the absent value measured.
Confidence requires producer/scale/calibration context; absent confidence is
unknown. Human acceptance adds a review decision and never upgrades ASR to
measurement or semantic timing to PTS. Conflicting claims coexist; a current view
must disclose its selection policy and unresolved contradictions. Supersession
does not delete raw evidence. Reject record-level evidence classes and universal
`VERIFIED`; revisit class extensions only when a new modality cannot fit these
semantics. Audio execution remains deferred to its benchmark gate.

## C3 — status ownership and legal mappings (`FROZEN_NOW`)

| Namespace/owner | Values | Transition/permission rule |
| --- | --- | --- |
| `stage` / attempt owner | `PLANNED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`, `BLOCKED` | Terminal attempts do not restart; retry creates a new attempt. Success requires all stage output/provenance checks, not HTTP success. |
| `provider` / invocation owner | `NOT_SENT`, `PENDING`, `COMPLETE`, `PARTIAL`, `FAILED`, `CANCELLED` | Complete means protocol contract complete, not semantically true. Partial requires item-level coverage/errors. |
| `assertion` / validator | `NOT_OBSERVED`, `RECORDED`, `INVALID`, `SUPERSEDED`, `RETRACTED` | Recorded means envelope structurally valid with stated grounding; uncertainty separate. Invalid/retracted claims excluded from default projections with visible omissions. |
| `review` / human authority | `UNREVIEWED`, `ACCEPTED`, `REJECTED`, `AMBIGUOUS` | Review is a separate decision over a claim/relation, never a rewrite of evidence class. |
| `benchmark` / evaluator | validity `PENDING`, `VALID`, `INVALID`; outcome `NOT_EVALUATED`, `PASS`, `FAIL`, `INCONCLUSIVE` | Only valid benchmark can receive pass/fail; pass needs declared denominator, gates and signed promotion decision. Invalid run remains inspectable. |
| `edit` / editor | `DRAFT`, `REVIEW_REQUIRED`, `APPROVED`, `RENDERED`, `SUPERSEDED` | Approval requires eligible refined intervals, policy and editorial review; render completion alone is no QC pass. |
| `qc` / checker/reviewer | `NOT_RUN`, `PASS`, `FAIL`, `INCONCLUSIVE` | Technical tests and editorial review are separate checks. Export/publication requires applicable mandatory checks; AI score alone never grants approval. |

Provider `PARTIAL` can yield valid recorded assertions for explicitly complete
items, but the enclosing invocation remains partial and the containing stage is
`PARTIAL` (or `FAILED` when no usable outputs). A later aggregation stage may
succeed under its predeclared coverage rule; it cannot relabel that attempt.
Provider `COMPLETE` with malformed/missing provenance yields invalid claims and a
failed stage. Stage success with unreviewed model observations supports labeled
experimental retrieval, not factual certification, canonicalization or export.
`BLOCKED` policy means provider `NOT_SENT`; an egress denial is not a transient
provider failure and cannot trigger fallback. Review acceptance never creates
benchmark pass or cut eligibility. Reconsider enum spelling during specification
only with explicit mapping; namespace ownership and permission boundaries remain.

## C4 — eight time domains (`FROZEN_NOW`)

Interval envelope: ID, domain, coordinate owner (revision/artifact/timeline),
stream identity, origin, start/end, unit and rational time base, `[start,end)`
endpoint semantics, precision/uncertainty, producer/evidence assertions, parent
intervals, mapping artifact, and refinement eligibility. Unknown endpoints are
null/unresolved, not zero; unresolved ranges cannot be scored as valid intervals.
Single-frame observations use a point type or the measured frame display interval.

| Domain | Coordinates, provenance and eligible use |
| --- | --- |
| `SEMANTIC_SECONDS` | Rational/decimal seconds relative to explicitly named input start; model/human event estimate with uncertainty, no fake precision. Candidate/review only. |
| `TECHNICAL_WINDOW` | Declared segmentation grid in rational source-relative seconds, profile version and clipping policy; deterministic bounds do not establish semantic onset or frame boundaries. Retrieval unit only. |
| `MATCH_OFFSET` | Pair of revision/stream intervals with directed approximate mapping, method and error bounds (unknown allowed). Never source PTS by relabeling. Refinement hint only. |
| `SOURCE_PTS` | Integer ticks, rational stream time base, explicit PTS origin and discontinuity/epoch handling; measured presentation coordinates, never DTS substitution. Eligible after source-native refinement validation. |
| `SOURCE_FRAME` | Presentation-order frame ordinal plus stream and decoder/frame-map revision; map to measured PTS. VFR forbids ordinal/nominal-FPS conversion. Eligible only with validated frame/PTS correspondence. |
| `PROXY` | Named proxy artifact/stream, its PTS/time base; source mapping with transform/resampling/drop evidence. A constant offset must be measured, not assumed. Preview/refinement hint until mapped and source-validated. |
| `EDIT_TIMELINE` | Named edit-plan revision, track, rational timeline ticks/rate; explicit source mapping, speed/reverse/transition rules. Requires approved refined source intervals. |
| `RENDERED_OUTPUT` | Named render artifact/stream and measured output PTS/frame map; render manifest joins edit-plan revision and transform. QC observations refer here, not source seconds. |

Every conversion emits a new interval and mapping record; never mutate a domain
tag. Mapping includes producer/version/config, input/output identities, origin,
endpoint convention conversion, rounding policy/error, applicability bounds and
validation state. Non-bijective maps identify ambiguity; mapping may fail. Last
frame end uses measured duration or validated boundary; if unknown, no fabricated
exclusive endpoint. Frame sampling records requested and actually decoded PTS.
Decimal display rounding never changes stored coordinates or confers precision.

Required refinement: semantic/window/match/proxy candidate → named original bytes
and stream inspection → deterministic boundary selection and validated frame/PTS
map → measured source interval linked to candidate. This establishes coordinates,
not that the semantic event is correct; human/editorial acceptance is separate.
PTS observation alone is not cut approval. Source revision mismatch, unresolved
mapping, unknown time base or invalid bounds blocks editing; retain the candidate
with its original evidence. Gate 0 may reference precise sampled PTS without
implementing refinement or claiming edit eligibility.

Reject bare `start_sec/end_sec`, implicit zero origins, FPS-only VFR conversion,
and provider `frame_accurate` flags. Freeze no refinement algorithm now; defer
algorithm/export behavior to Gate 3 fixtures with VFR, offsets, re-encodes,
discontinuities and endpoint round trips. Timeline and render contracts are
future boundary declarations, not Gate-0 dependencies.

## Counterexamples the final package must survive

1. Same bytes in two folders with different consent: content identity matches;
   occurrence/policy stays distinct and no permission inheritance occurs.
2. Provider returns ten items, two truncated: eight valid observations may be
   exposed with coverage; invocation/stage cannot become fully successful.
3. ASR says “one more” at 3.25 s: audio-grounded uncertain text and semantic time;
   no visual class, measured speech truth, or frame cut follows.
4. Human accepts a VDF match: relation review changes; source ownership, benchmark
   denominator, scheduler skip and canonicality still require separate policies.
5. Proxy 2.0 s maps through a dropped frame: no source offset assumption; unresolved
   mapping blocks edit transition while semantic retrieval remains available.
6. Policy expires after indexing: vectors may still exist, but cached search/view
   or dispatch cannot bypass current access/retention eligibility.
7. Raw model evidence expires: preserve authorized provenance/tombstone; do not
   claim exact reconstruction from an index. Rebuildability is conditional on
   retained eligible inputs and pinned computation, not a promise of identical
   nondeterministic outputs.
