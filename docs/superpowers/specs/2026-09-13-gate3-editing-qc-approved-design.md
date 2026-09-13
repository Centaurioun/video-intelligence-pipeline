# Gate 3 — Editing / QC: Approved Design Specification

**Status:** `OWNER-APPROVED DESIGN SPECIFICATION` — architecture approved; **implementation NOT authorized**
**Gate:** GATE 3 — EDITING / QC (only)
**Spec ID:** `G3-DESIGN-v1`
**Approved architecture baseline:** `36f5002028bd06481c184e64cbf318ceaa9bbfbc`
**Proposal (historical, preserved):** `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`
**Gate-3 maturity at this step:** `M1_CONTRACTED` (unchanged — this step authorizes no promotion)
**Next process step:** human review of **this** artifact, then (and only then) `writing-plans`

---

## 0. How to read this document

This is the methodology-conforming **approved design specification** that incorporates the owner's approval
of the G3-WP1 architecture, the owner's 23 governing decisions, and the resolution of the remaining
specification-level temporal choices. It is a **specification**, not an implementation plan and not
implementation authorization. It deliberately contains **no task breakdown, no sequencing of work, and no
code** — those belong to a later, separately authorized `writing-plans` step.

**Approval provenance.** The architecture was approved by the human owner at exact SHA
`36f5002028bd06481c184e64cbf318ceaa9bbfbc`. The proposal artifact is **not rewritten** and remains at its
historical SHA as a record of what was proposed and reviewed. Where this specification resolves a choice
that the proposal left open, it says so explicitly and records the rationale.

**Evidence-class discipline.** Every statement in this document is `EDITORIAL_INFERENCE`-class design
reasoning (or a requirement proposed for a future `MEASURED`/`MATCHED` assertion). Nothing here is
`MEASURED` evidence. No synthetic result may be reported as real-media evidence. No maturity promotion is
implied.

---

## 1. Authorization and non-authorization boundaries

### 1.1 Authorized by the owner approval

- Persisting this approved design specification.
- Gate-3-local schemas/profiles; candidate-ingress validation; source-native temporal refinement;
  editorial-decision records; immutable/versioned edit-plan records; timeline placements; mapping
  artifacts; locally generated synthetic temporal fixtures; deterministic technical QC; a **separate**
  Gate-3 verifier entry point; implementation/run receipts; and a **narrow synthetic test-harness render
  adapter** required for M3 round-trip verification.
- Bounded Gate-3-only M2/M3 **implementation** — but only **after** this design/spec has itself been
  reviewed by the human owner.

### 1.2 NOT authorized (unchanged by this approval)

Protected/archive media; real-media editing, rendering or export; provider/cloud inference; model
download or change; production renderer selection; Gate promotion; shared canonical-contract
modification; canonical-`main` writes; destructive Git operations; Premiere automation; production OTIO
export; provider-based QC; subject-aware crop or caption/ASR implementation.

### 1.3 Protected-media and real-outcome boundary

Protected/archive-media editing, rendering and export remain `NOT_OBSERVED` and unauthorized.
`AUDIO_OBSERVED`, provider visual QC, AI editorial QC, and real human editorial QC remain `NOT_OBSERVED`
for this frontier.

---

## 2. Maturity position and ceiling

- Current maturity: **`M1_CONTRACTED`**, retained. Gate 3 is **not** retroactively demoted using maturity
  semantics that exist only on unmerged planning refs (owner decision 1).
- **Durably recorded ceiling (owner decision 20):** under current authorization,
  **`M3_SYNTHETIC_READY` is the highest potentially reachable Gate-3 maturity.**
  `M4_OUTCOME_GATED_READY` and real/protected-media Gate-3 execution remain **unavailable** until
  separately authorized. The M4 dependency chain is: explicit protected-media authorization → applicable
  policy decision → real source media → real human editorial decisions → render/export → real QC. No
  synthetic result shortens it.
- No maturity promotion is authorized by this approval.

---

## 3. Architecture summary (approved baseline)

Bound to `36f5002028bd06481c184e64cbf318ceaa9bbfbc`. The approved architecture preserves the chain:

`semantic candidate → source-native deterministic refinement → measured source_pts/source_frame →
human editorial decision → versioned edit plan → render → technical QC`

with these load-bearing properties:

1. **Evidence-preserving ingress.** Upstream evidence is admitted with its **original canonical class,
   subject, time domain, uncertainty, coverage and provenance intact** (owner decision 6). No upstream
   claim is downgraded or deleted at the door.
2. **Provenance-based binding.** An upstream assertion is **not** binding-eligible merely because it is
   `MEASURED` or already carries `source_pts`/`source_frame`. Every binding-eligible interval must be
   **emitted or explicitly validated as the output of a Gate-3 deterministic source-native refinement
   attempt with recorded derivation**.
3. **Gate-3-local emission/consumption rules** — not a repository-global producer→evidence-class matrix
   (owner decision 10).
4. **Measurement first, render second.** The temporal measurement/refinement path has **no renderer
   dependency** (owner decision 4 — see §3.2).
5. **Gate-3-local temporal primitives** (owner decision 2 — see §3.1).

### 3.1 Temporal primitive ownership (owner decision 2)

**FROZEN for the current portfolio epoch.**

- Gate-3 temporal primitives are implemented **locally under the Gate-3 implementation namespace**.
- Gate 3 **must not depend directly** on `src/gate0` implementation modules.
- Gate 3 **must not** promote or create a **shared** temporal implementation module in this work package.
- **The canonical temporal contracts remain the source of truth.** The Gate-0 and Gate-3 implementations
  are **implementations of that authority, not competing authorities**. Where the Gate-0 implementation is
  useful as prior art it may be read and cited, but Gate 3 owns and validates its own primitives.
- **Reconsider a gate-neutral shared implementation module only after** measured semantic drift,
  duplication cost, or another genuine consumer justifies shared ownership (§23).

*Consequence of the rejected alternative:* depending on `src/gate0` would couple two gate ownerships and
make one gate's implementation a de-facto dependency of another; a shared module created now would
pre-empt an ownership decision without evidence.

### 3.2 Measurement first, render second (owner decision 4)

**FROZEN.**

- The **source-native temporal measurement/refinement path must not depend on a renderer.** Temporal truth
  is established from source bytes and PTS enumeration alone; no render step may be required to produce a
  binding-eligible interval.
- A **narrow synthetic test-harness render is explicitly authorized** for M3 round-trip verification, and
  the synthetic round trip **may therefore remain part of M3 acceptance**.
- That authorization is **limited to locally generated synthetic fixtures**. It does **NOT** authorize
  protected-media rendering, production export, real-media editing, Premiere automation, production OTIO
  export, or provider-based QC.
- The synthetic render adapter is a **test-harness component**, not a production renderer selection, and
  selection of a production renderer remains unauthorized.

---

## 4. Frozen specification-level temporal decisions

These resolve the eleven choices that the proposal left open (`§14.1`). Each is now **frozen for the
initial implementation**, and each obeys the approved architecture invariants: exact rational
source-native time; semantic timestamps never become exact cuts; no VFR `seconds × nominal FPS` frame
inference; requested and resolved times remain distinct; rounding is never silently persisted as source
truth; uncertainty/discontinuity is represented rather than erased.

### T1 — Tail / last-frame end semantics

**FROZEN.** A source interval is half-open `[start_pts, end_pts)` where `end_pts` is the PTS of the first
**excluded** frame. For a range whose intended end is the stream end there is no next frame PTS, so:

- the refinement records an explicit **`end_is_stream_tail = true`** marker with the **interval end
  boundary** marked `UNCERTAIN`; and
- such an interval is **not binding-eligible** until a **measured end boundary** is recorded.

> **Terminology (clarification).** In T1, "extent"/"measured extent" means the interval's **end boundary**
> (`end_pts`) — it is *not* the same quantity as T5's `last_frame_extent`, which is the last included
> frame's own display duration and is a separate, non-binding informational field. Without this
> distinction a reader could take T1 as requiring `last_frame_extent`, which T5 defines as `UNCERTAIN` at a
> tail, and conclude that T1 deadlocks.

A measured extent is admissible only when it is derived deterministically from container facts
(`duration_ts` / `nb_frames` consistent with the enumerated PTS sequence), and it must be recorded with
its derivation and marked **derived-not-observed**. `last_pts + last observed inter-frame delta` is
admissible **only** when the local rate regime is uniform and that uniformity is recorded.

*Rationale:* the final frame's true presentation extent is genuinely unobservable from PTS alone;
inventing it would fabricate a boundary. *Invariant satisfied:* uncertainty represented, not erased.
*Consequence if wrong:* the last clip is silently truncated or padded by one frame.

### T2 — Source-frame ordinal basis

**FROZEN.** `source_frame` is a **0-based presentation-order ordinal** over **presentation frames with
duplicates RETAINED**. A deduplicated basis is a **different declared basis** and must be declared
explicitly as such; an ordinal is never comparable across bases. **A decode-order ordinal may never
populate `source_frame`.**

*Rationale:* a stable, tool-independent ordinal requires a fixed inclusion rule; retaining duplicates
makes the ordinal equal to the presentation-frame count. *Consequence if wrong:* "frame 420" denotes a
different frame per tool, and B-frame streams scramble indices.

### T3 — Requested-time snapping

**FROZEN.** Start snapping: **first PTS ≥ requested start** (at-or-after). End snapping: **first PTS >
requested end**. The **request** and the **resolved result** are retained as **distinct typed values**
(the request is never overwritten by the resolution, and the resolution never silently becomes the
request).

*Rationale:* at-or-after preserves half-open semantics and never selects a frame preceding the requested
start; it matches the existing Gate-0 window-profile precedent. *Consequence if wrong:* a systematic
±1-frame bias on every clip.

### T4 — Decimal display / projection rounding

**FROZEN.** All arithmetic is exact rational. Decimal values are **display projections only**, produced
with **round-half-even**, and are **never persisted as source truth** nor re-importable as a position. A
stored position is an integer tick count plus an exact rational time base.

*Consequence if wrong:* the same media yields different stored numbers across runs, and rounded values
cannot be re-imported to the same tick.

### T5 — Duration semantics

**FROZEN.** For a source interval, **`duration = end_pts − start_pts`** in exact rational seconds. The
last included frame's own display extent is **not** added; where that extent is knowable it is recorded
separately as `last_frame_extent` and is `UNCERTAIN` at a stream tail (see T1). For a timeline
placement, duration is `timeline_end − timeline_start` in the **declared timeline rational**. Overlaps
and transitions do not arise in the initial scope (owner decision 15) and may not be assumed by this
rule.

*Rationale:* with half-open endpoints the measured span of the interval is exactly `end − start`;
adding an extent would double-count. *Consequence if wrong:* every clip is one frame short or long and
montage totals are measured against the wrong quantity.

### T6 — Precision vocabulary

**FROZEN.** `precision` is a **Gate-3-local derivation token**, one of:
`semantic-window | source-pts | source-frame | timeline-rational | rendered-output`.

**These are Gate-3-local `precision` tokens, NOT canonical `time_domain` values**, and the distinction is
load-bearing: `time_domain` is the canonical field, and its values are a different set
(`semantic_seconds | technical_window | matched_offset | source_pts | source_frame | proxy_time |
timeline_time | rendered_output`). The mapping is:

| Gate-3-local `precision` token | Canonical `time_domain` it describes |
| --- | --- |
| `semantic-window` | `semantic_seconds` (or `matched_offset` where applicable) |
| `source-pts` | `source_pts` |
| `source-frame` | `source_frame` |
| `timeline-rational` | `timeline_time` |
| `rendered-output` | `rendered_output` |

A record carries **both**: the canonical `time_domain` and the Gate-3-local `precision` describing how the
value was derived. §6's reject rule ("a time domain outside the canonical set") applies to `time_domain`
**only**; `precision` is validated against the Gate-3-local set above and is a Gate-3 profile field (§5).

`precision` is **never** overloaded with status. Uncertainty is carried on the separate axes
`assertion_status` (`ACTIVE | UNCERTAIN | NOT_OBSERVED | SUPERSEDED`) and `uncertainty`
(known value or explicit unknown). A `precision` token asserts **how a value was derived**, not that it
is correct or reviewed.

*Rationale:* conflating derivation and status lets "source-pts" imply a derivation never performed, and
lets an uncertain measurement read as either missing or exact. *Consequence if wrong:* status and
precision collapse into one unreviewable field.

### T7 — Non-uniformity classification criterion

**FROZEN.** Classification is derived from the **measured consecutive presentation-timestamp deltas** —
never from metadata rate fields — and is **tri-state** (`unknown | false | true`).

**Derivation of the reference period `p` (must be explicit, and is itself recorded).** `p` is the exact
rational nominal period in ticks. **The measured sequence is always primary; a declared rate is
subordinate and may only confirm it** — this is required by T7's own rule above that classification is
never derived from metadata rate fields, and by the `cfr_4s` precedent below.

1. **Measured span (primary).** With `n ≥ 2` enumerated presentation frames,
   `p_measured = (last_pts − first_pts) / (n − 1)`, computed as an **exact rational**. This is the
   reference period.
2. **Declared rate (confirmatory only).** If the selected stream declares an exact rational rate `R`, let
   `p_declared = 1/R` in that stream's time base in ticks. The declared rate is **accepted as a refinement
   of `p` only when `|p_declared − p_measured| ≤ 1` tick**. Otherwise the declared rate is
   **inconsistent with the enumerated sequence**: `p_measured` governs, and the inconsistency is recorded
   on the record as a deviation. **A declared rate is never used on its own**, because a stream may declare
   a nominal rate (e.g. `r_frame_rate = 25` over a `1/25` time base) that its own enumerated PTS sequence
   does not satisfy — using it would classify the `cfr_4s` shape as VFR.
3. **Otherwise `unknown`.** If `n < 2`, or the time base is absent or mixed, `p` cannot be established and
   classification is `unknown`.

**Conformity predicate.** A consecutive delta `d` (an integer tick count) is **conforming** iff `d` is
within **one tick** of the governing `p` — i.e. `|d − p| ≤ 1`, the unavoidable integer quantization of an
exact rational period.

- `vfr = false` iff **every** consecutive delta is conforming;
- `vfr = true` iff at least one delta is non-conforming;
- `vfr = unknown` when `p` could not be established (case 3).

**Classification is advisory and never gates arithmetic:** frame selection always uses lookup on the
**enumerated presentation PTS sequence**.

*Mandatory precedent — why the naive criterion fails:* Gate-0's own CFR baseline fixture `cfr_4s` has time
base `1/25` with frames ≈0.5 s apart, so its consecutive tick deltas alternate **13, 12, 13, 12 …**
(measured span 88 ticks over 7 deltas ⇒ `p = 88/7 ≈ 12.571`; each delta is within one tick) and its
presentation deltas are 0.52 s / 0.48 s — genuinely non-uniform, purely because an exact 0.5 s spacing is
not representable in 1/25 ticks. A rule of "any non-uniform delta ⇒ VFR" would therefore **misclassify
Gate-0's own CFR control as VFR**. The one-tick quantization tolerance is what makes the criterion usable;
strict tick-delta equality is **rejected** for exactly this reason — **and so is a declared-rate-first
derivation**, which would reproduce the same misclassification through rule 1 if it were primary.

*Consequence if wrong:* a tolerance that is too wide hides real drift; one that is too strict flags benign
timebase rounding as VFR; a declared-rate-first rule misclassifies a control whose metadata rate and
enumerated sequence disagree.

### T8 — DTS requirement for `source_frame`

**FROZEN.** DTS/reorder evidence is **required** when the stream exhibits reordering — i.e. when
`has_b_frames > 0` **or** any observed sample has `pts ≠ dts`. When neither holds, the retained
presentation-order enumeration is sufficient and **DTS absence is recorded as a fact, not as
uncertainty**.

*Rationale:* requiring DTS universally would block valid intra-only media; omitting it on reordered
streams would over-claim a validated presentation order. *Consequence if wrong:* frame validation is
over-claimed on reordered streams, or valid intra-only media is unnecessarily blocked.

### T9 — Discontinuity handling

**FROZEN.** A refinement **must not span a detected presentation-timestamp discontinuity**. On detection
the attempt either:

- **splits** the request into explicit sub-intervals with a recorded **gap record** (each sub-interval is
  independently validated and independently binding-eligible), or
- returns **`BLOCKED`**.

Silently representing a discontinuity-spanning interval as continuity is **prohibited**.

*Rationale:* an interval that passes `start < end` and in-bounds checks while spanning a gap renders as
continuity that never existed. *Consequence if wrong:* a fabricated continuous shot.

### T10 — Mapping-hop validation

**FROZEN.** Every hop is validated by **sampled round-trip against the enumerated PTS** with a declared
residual:

- a hop is **`exact`** only when the transform is exact-rational **and** the validated sample residual is
  zero;
- otherwise it is **`quantized`** with an explicit residual bound;
- if the residual cannot be bounded, the hop is **`unverified`** and cannot support a binding or a
  technical `PASS`.

**Trusting a transcode configuration (e.g. a "copy timestamps" flag) is not sufficient** and is
`rejected` as validation.

*Rationale:* trusting configuration is exactly the "proxy frame number = source frame number" failure.
*Consequence if wrong:* a plausible but wrong coordinate mapping is treated as exact.

### T11 — Timeline-domain representation

**FROZEN.** Timeline positions are **integer ticks in a declared timeline time base** (an exact rational),
with **half-open** intervals — the same representation discipline as source positions.

*Rationale:* consistency with source handling; avoids float drift and silent quantization at export.
*Consequence if wrong:* preview/final drift and unreproducible timeline math.

---

## 5. Gate-3-local profiles and record set

Gate 3 reuses canonical records under Gate-3-local profiles and adds four Gate-3-local records.

| Record | Role | Immutability |
| --- | --- | --- |
| `L1` candidate-ingress attempt | canonical Stage attempt + Gate-3 disposition (admitted / rejected-with-reason / downgraded), coverage and provider status preserved | append-only; re-ingestion is a new attempt |
| `C1` candidate assertion + candidate-domain interval | canonical assertion, profile `g3.candidate`; upstream evidence preserved verbatim | canonical supersession |
| `C2` refinement attempt + assertion + source-native interval | profile `g3.refinement`; the only binding-eligible producer | canonical supersession |
| `L2` editorial decision | profile `g3.editorial`; human principal, keyed on a refined interval **revision** | never edited; a change is a new decision |
| `L3` edit-plan revision | profile `g3.plan`; immutable, versioned; pins source revisions, refined intervals and live decisions | a revision is a new record; N+1 supersedes |
| `L4` timeline placement | profile `g3.placement`; `timeline_time` tick interval + resolved mapping artifact | immutable within a revision |
| Mapping artifact | canonical Derived Artifact, profile `g3.mapping` | immutable; superseded by a new artifact |
| Render artifact | canonical Derived Artifact, profile `g3.render` | immutable |
| QC report | profile `g3.qc`, carrying `qc_scope` | immutable |

**Gate-3 profile fields** (owner decision 10 — these are **Gate-3 profile fields only** unless a
separately authorized contract-owner change later promotes them): `method_kind`, `replay_availability`,
`observation_group_key`, `qc_scope`, `precision` (the Gate-3-local vocabulary of T6),
verifier-attestation fields, fixture-attestation fields.

---

## 6. Ingress model (approved — owner decision 6)

**Required fields on the preserved upstream claim:** `assertion_id`; interval (`interval_id`,
`time_domain`, `start`/`end`, `endpoint_semantics`, `time_base_or_rate` where the domain needs it,
`precision`); `evidence_class` **as claimed**; `refinement_eligibility` (canonical §4 field, set
explicitly); producer kind + invocation ref + resolved model/tool/config + raw-response ref;
`uncertainty`; `input_coverage` plus provider status (`PARTIAL` preserved); `assertion_status`;
provenance refs; and a derived `observation_group_key`.

**Reject-before-downgrade precedence.** The reject predicate is evaluated **before** any downgrade. The
reject and downgrade sets are **disjoint by construction**.

**Reject (malformed input only; recorded as an output, never an absent row):** identity replaced by a
path / provider video ID / display title; missing interval, absent `endpoint_semantics`, negative
endpoints, or a time domain outside the canonical set; **`start ≥ end`, including zero-length
(reject-only)**; missing producer/invocation ref; `NOT_OBSERVED` offered as a class; coverage omitted
while the invocation was `PARTIAL`; any field asserting policy authorization.

**Withdrawn:** `degenerate_candidate` — it belonged to no canonical namespace. Zero-length is reject-only.

**Downgrade (admit + record, never silent, never overwriting):** a **mis-typed** claim (exactness asserted
without a recorded deterministic method) is re-typed to the **canonical `time_domain`
`semantic_seconds`** with the **Gate-3-local `precision` token `semantic-window`**, with the original claim retained
as a **first-class record** carrying its original class, subject, uncertainty and provenance; provider
rank/score used as order/precision/status → invocation-scoped provenance only; omitted uncertainty →
explicit unknown (never default 0); an uncorroborable exactness claim is marked
`assertion_status = UNCERTAIN`.

**Ingress hardening rules (approved):**

- **No corroboration by row volume**, enforced through the derived `observation_group_key` (a digest over
  producer + configuration + input set, bound to the canonical Stage-attempt idempotency key). Assertions
  sharing a group key are **one observation**; **no projection may count rows within one group as
  multiple observations.**
- **No semantic meaning from arrival order.** Ordering is explicitly authored; **tie-breaking must be an
  explicitly declared non-semantic rule**.
- **Producer identity is a non-authorizing self-assertion.** It authenticates nothing and establishes no
  independence. Independence is **never established by ingress**.
- **Explicit overlap/duplication determination** recorded (including an explicit "none detected") computed
  from canonical interval comparison, carried by the canonical **Match relation**.

---

## 7. Pre-revision input (approved — owner decision 7)

An unresolved source is a **distinct pre-revision record**: an occurrence reference plus
`revision_resolution = PENDING`, carrying **NO typed interval**. **An occurrence identifier may never
occupy a `source_revision_id` slot.** Once revision identity resolves, a **new interval-bearing record**
is created that **supersedes** the pre-revision record. Refinement is `BLOCKED` until resolution.

---

## 8. Refinement-request envelope (approved — owner decision 8)

A human- or policy-originated refinement **request** is **not** a candidate assertion and is **not**
processed by the candidate reject predicate. It lives in a **separate envelope**. The request and its
eventual deterministic resolved result remain **distinct records**; the resolution never overwrites the
request.

---

## 9. Binding domains (approved — owner decision 9)

A binding must resolve to a **Gate-3 deterministic source-native refinement** (a `C2` output with recorded
derivation) in:

- **`source_pts`** — both endpoints must be validated members/boundaries of the measured source-native PTS
  mapping, and the interval must be in bounds. **Full presentation-order frame enumeration is NOT
  universally required.**
- **`source_frame`** — additionally a **retained presentation-order PTS enumeration** is required, and the
  **frame ordinal basis and dedupe policy must be explicit** (T2).

**No `proxy_time`, `timeline_time`, or `rendered_output` interval may satisfy a source edit binding merely
because it is `MEASURED`.** Binding slots are typed refined-only; candidate and upstream ids may appear
only in explanation/trace slots.

**A binding accepts only** an interval emitted by a Gate-3 deterministic refinement attempt with recorded
derivation — never a re-labelled candidate and never an opaque referenced artifact.

---

## 10. Emission / consumption rules (approved — owner decision 10)

**No repository-global producer→evidence-class admissibility matrix is created.** Canonical record
validity and canonical evidence-class meanings remain **unchanged**.

Gate 3 may impose **stricter local** requirements on:

- what Gate-3 attempts **emit**;
- what Gate 3 **consumes** for bindings;
- what Gate 3 **consumes** for status projections;
- what Gate 3 **consumes** for technical `PASS`.

*Authority basis for the narrower scope:* record validity is a **shared-contract** property;
`COORDINATOR_STATE.md` states Gate 3 "MAY NOT … ALTER SHARED CONTRACTS UNILATERALLY"; the executor
amendment leaves shared-contract ownership unchanged; and `CANONICAL_CONTRACTS.md` §2 permits `human` and
`model` producers with any class while stating that conflicting assertions coexist. A global matrix would
therefore exceed Gate-3 authority and could void records created outside Gate 3. Within the local scope,
the rules are reversible and touch no immutable epoch.

---

## 11. `MATCHED` / `MEASURED` determinism and verifier attestation (approved — decision 11)

- A **non-deterministic similarity relation may remain a valid canonical `MATCHED` assertion.**
- It **may NOT establish deterministic Gate-3 technical `PASS`.**
- For Gate-3 technical `PASS`, any consumed `MATCHED`/`MEASURED` evidence must satisfy the approved
  deterministic/replay requirements.

**Self-declared `method_kind = deterministic` or `replay_availability = replayable` is NOT, by itself,
sufficient certification evidence.**

**Frozen verifier-attestation requirement (this specification).** M3 certification **must** include
**independent deterministic verification or re-derivation from the named inputs through a verifier path
that is distinct from the producing assertion path**, and the resulting verification **must be referenced
by the run/certification evidence**. The frozen representation is:

```
verifier_attestation
  attestation_id
  subject_assertion_refs[]          # the assertions being re-derived
  verifier_entry_point_id           # MUST differ from the producing attempt's path
  verifier_attempt_id
  named_inputs[]                    # exact input artifact digests / named byte-streams
  method + configuration_digest
  observed_result                    # value(s) re-derived
  agreement = AGREE | DISAGREE | PARTIAL
  independent_of_producer = true     # asserted, and checked by entry-point identity
  residual / tolerance (if any)
  tool_and_runtime_identity
  NOT_OBSERVED[]                     # anything not covered
```

A `PASS` projection that consumes evidence lacking a referenced `verifier_attestation` with
`agreement = AGREE` and `independent_of_producer = true` is **invalid**.

*Known limit (disclosed, not claimed closed):* `method_kind` and `replay_availability` are self-declared by
the same producer they describe. The `verifier_attestation` is what supplies independent evidence; its own
`independent_of_producer` flag is checked against **entry-point identity**, which is a Gate-3-local
structural check, not a cryptographic guarantee.

---

## 12. Human editorial presentation manifest (approved — decision 12)

The human editorial decider is **NOT** required to be blind to retrieval rank or model/provider scores.
Instead a durable **presentation manifest** records:

- which candidates were shown;
- their order;
- which scores/ranks were visible;
- the ordering/tie-break policy.

**Scores, ranks and display order may inform a human decision but acquire no deterministic, policy, or
editorial authority by themselves.** The decision record `L2` references the manifest.

*This supersedes the proposal's open decision 25 ("decider blindness"), which is **rejected** as the
mechanism in favour of the manifest.*

---

## 13. QC scope (approved — decision 13)

Technical QC and editorial QC remain **distinct**. Gate 3 uses a Gate-3-local `qc_scope` profile field.

**A bare `edit_qc_status = PASS` must never be consumed as sufficient evidence without its explicit QC
scope and its required supporting evidence.**

Synthetic M3 self-certification covers **technical QC only**. `AUDIO_OBSERVED`, provider visual QC, AI
editorial QC, and real human editorial QC remain `NOT_OBSERVED` for this frontier — a **definitional
exclusion**, not a scheduling gap.

> **How §13 and §11 compose.** "Synthetic self-certification covers technical QC only" does **not** mean a
> technical `PASS` may rest on producer self-assertion. The §11 **verifier attestation** — independent
> re-derivation through a path distinct from the producing assertion path — is what makes a synthetic
> technical self-certification **admissible at all**. A technical `PASS` without a referenced
> `verifier_attestation` (`agreement = AGREE`, `independent_of_producer = true`) is invalid.

---

## 14. Synthetic editorial gate testing and fixture attestation (approved — decision 14)

Synthetic fixtures **may** contain synthetic human-principal editorial-decision records **only to test the
structural chain**. Such records must be **explicitly fixture/test scoped** and must **never** project into
real editorial authority or real reviewed-output evidence.

**Frozen fixture-attestation representation (this specification):**

```
fixture_attestation
  fixture_id
  fixture_scope = SYNTHETIC_FIXTURE          # never REAL
  principal_kind = SYNTHETIC_HUMAN | DETERMINISTIC_TOOL
  production_eligible = false                # MUST be false for any synthetic human principal
  real_authority_eligible = false            # MUST be false
  generated_from_recipe_ref + recipe_digest
  oracle_refs[]                              # expected properties
  NOT_OBSERVED[]
```

A plan or decision whose chain includes a synthetic human principal is **structurally barred** from
`REVIEWED`-as-real, from any `PASS` carrying real-outcome weight, and from export.

---

## 15. Initial timeline scope (approved — decision 15)

For the initial M2/M3 implementation: **playback speed = 1.0 only; hard cuts only; no transition overlap;
no timeline overlap; no audio track requirement; no subject-aware crop implementation; no caption/ASR
implementation.**

These are **deliberate scope exclusions, not permanent architecture prohibitions.** They make T5's
duration rule and T11's timeline rule unambiguous for the initial implementation.

---

## 16. Mapping (approved — decision 16)

- Mapping artifacts remain **separate canonical Derived Artifacts**.
- A **preview produced by a render operation uses `rendered_output` coordinates.**
- **`proxy_time` is reserved for a source-linked derived proxy.**
- **Post-hoc mapping reconstruction** may be recorded only as a **new, separately attributed
  lower-authority artifact**; it must **not** masquerade as a co-emitted source/timeline/render mapping
  and **cannot independently establish M3 technical `PASS`** without the required verification (§11).

---

## 17. Reproducibility (approved — decision 17)

**Byte-identical rebuild across renderer/tool versions is NOT a universal requirement.** Required
instead:

- exact input and configuration identity;
- tool/runtime identity;
- a declared determinism scope;
- durable property/invariant oracles;
- per-run artifact digests;
- explicit deviations and `NOT_OBSERVED` items.

---

## 18. Retention (approved — decision 18)

Gate-3 schema/plan/mapping/QC metadata, digests, manifests, receipts, and permitted tombstones remain
**durable repository evidence**. Locally generated synthetic media bytes **may be ephemeral**, regenerated
from committed recipes and oracles. **No destructive cleanup is applied to protected/source media.**

Binary media is **not committed**: `media/` is ignored, and the durable artifacts are the recipe, schemas,
oracle metadata and expected properties.

---

## 19. Verifier ownership (approved — decision 19)

A **separate Gate-3 verifier entry point** is created for the initial implementation. The Gate-0 verifier
is **not** extended or mutated merely for convenience. The verifier entry point is what supplies the
`verifier_entry_point_id` distinctness required by §11.

---

## 20. M3 substrate (approved — decision 3)

**Gate-3 `M3_SYNTHETIC_READY` requires locally generated real synthetic media bytes** sufficient for
source-native deterministic temporal measurement. **Checked-in metadata-only temporal oracles are
insufficient by themselves for Gate-3 M3.**

- Commit generation recipes, schemas, oracle metadata, and expected properties.
- **Do not commit generated binary media.**
- Generated synthetic bytes remain **local/ephemeral** and reproducible from the recorded recipe.
- **No protected/archive media may be used.**

*Authority basis:* `CANONICAL_CONTRACTS.md` §2 defines `MEASURED` as "deterministic
measurement/calculation **against named bytes/stream** with derivation". Metadata oracles cannot reproduce
`stts`/edit-list/`start_time`/`r_frame_rate` behaviour — precisely where the timing lies live.

---

## 21. Fixture, container, tool and resource mechanics (approved — decision 22)

Owner decision 22 delegates these mechanics to **this specification**, to be resolved using the narrowest
deterministic option that exercises the required failure modes. They are **not** new architecture
authority. **They are resolved here rather than handed back**, except where a genuine measurement is
required first (noted explicitly below).

### 21.1 Generator mechanism

**Resolved.** The **default and preferred mechanism is a pure in-repo deterministic generator** — no
external tool dependency, no network, no provider, no model. It produces each fixture's declared PTS
pattern exactly, which is precisely what the timing-failure modes require.

**Bounded fallback.** If, and only if, a *measurement* shows the in-repo generator cannot produce a
required failure mode (for example genuine presentation/decode-order divergence requiring a specific
entropy-coded reorder structure), a **labelled reversible local tool path** may be used **within the same
single lease**, recorded as an explicit capability deviation with its reasoning. Any such use is a
documented exception, never a default, and does not select a production toolchain.

### 21.2 Runtime and resource ceilings

**Resolved (spec-level, revisable).** The owner authorized the synthetic test-harness render
(decision 4); the portfolio's resource policy supplies the governing lease. Accordingly:

- **Concurrency:** exactly **one** heavy-execution lease holder; at most one heavy generation/measurement
  process at a time. Subagent count does not expand heavy-execution authority.
- **Batching:** a **single serial pass** — generate, then measure, then the round-trip render — with no
  parallel heavy execution and no tool invocation interleaved with an active encode.
- **Declared budget:** the mandatory synthetic suite must complete within **one lease window**; the
  spec-level working ceiling is a small single-digit-minute wall clock and a low-hundreds-of-MB
  transient disk footprint for the whole mandatory set. Actual figures are **recorded per run** as
  observations, not asserted as guarantees.
- **Escalation:** exceeding the ceiling is a **resource failure** (valid negative evidence), reported as
  such — never silently absorbed by adding concurrency.

These numbers are deliberately conservative and may be revised only by a newer accepted measurement, not
by convenience.

### 21.3 Fixture retention

**Resolved.** Generated synthetic media bytes are **ephemeral**. Durable evidence is the recipe, schemas,
oracle metadata and expected properties (§18). Caching within a single run is permitted; cross-run caching
requires the recipe to be re-verified before reuse, and a cached artifact that fails a digest or property
check is regenerated rather than trusted. **Purging is restricted to generated synthetic media** — no
destructive cleanup may touch protected or source media (§18).

### 21.4 Remaining mechanics

Container choice, exact fixture encoding, marker strategy, exact render profile, and **the T10 sampling
rule/size and residual acceptance threshold** remain specification/implementation mechanics to be fixed
when the fixture catalog is authored, using the narrowest deterministic option. They are **not** new
architecture authority. All execution remains under the portfolio's **single heavy-execution lease**
unless a newer accepted measurement changes that policy.

---

## 22. Rejected alternatives

1. **A repository-global producer→evidence-class admissibility matrix.** Rejected: record validity is a
   shared-contract property; `COORDINATOR_STATE.md` forbids Gate 3 altering shared
   contracts unilaterally; §2 permits `human`/`model` producers with any class and states that conflicting
   assertions coexist. Replaced by Gate-3-local emission/consumption rules.
2. **Rejecting `MEASURED`/`source_pts`/`source_frame` at ingress by class and domain.** Rejected: it
   deletes valid upstream evidence at the door. Replaced by evidence-preserving admission plus a
   provenance-based binding bar.
3. **Renderer-first architecture (FFmpeg/MoviePy/Premiere-coupled).** Rejected: makes temporal truth
   renderer-dependent; contradicted by ASTRA §16 (`WRAP`/`OPTIONAL`), §21, and decision register D25
   (OTIO/Premiere/FFmpeg rendering deferred and reversible).
4. **OTIO-first projection.** Rejected as first step: OTIO cannot measure; adds a dependency without
   measured necessity.
5. **Metadata-only oracles as the Gate-3 M3 substrate.** Rejected by owner decision 3 (see §20).
6. **A shared gate-neutral temporal implementation module, now.** Rejected for this epoch by owner
   decision 2: Gate-3-local primitives; reconsider only on measured drift/duplication cost or a genuine
   second consumer.
7. **Decider blindness to rank/score.** Rejected as the mechanism in favour of the presentation manifest
   (§12).
8. **Universal byte-identical rebuild.** Rejected: replaced by declared determinism scope plus property
   oracles (§17).
9. **Trusting transcode configuration as mapping validation.** Rejected (T10).
10. **`last_pts + inter-frame delta` as a general tail rule.** Rejected except under a recorded uniform
    regime (T1).
11. **Strict tick-delta equality as the non-uniformity test.** Rejected: it misclassifies Gate-0's own CFR
    control `cfr_4s` (T7).
12. **A universal DTS requirement for `source_frame`.** Rejected: it blocks valid intra-only media (T8).
13. **An uncertainty flag alone for a discontinuity-spanning interval.** Rejected: a single interval must
    never silently span a gap (T9).
14. **Adopting the pre-Astra memo's pipeline or status machine verbatim.** Rejected: it omits the
    mandatory human editorial gate, omits `AUDIO_OBSERVED`, labels null fields `MEASURED`, and proposes a
    non-canonical status namespace.
15. **Extending `CANONICAL_CONTRACTS.md` §3 with new status values.** Rejected: the epoch binding is
    immutable; any change needs separate explicit authorization.
16. **Claiming `M4_OUTCOME_GATED_READY`.** Rejected: blocked by the protected-media authorization
    boundary.

---

## 23. Reconsideration triggers

- Measured semantic drift between the Gate-0 and Gate-3 temporal implementations, duplication cost, or a
  genuine second consumer → reconsider a shared gate-neutral temporal module (owner decision 2).
- A measured need for real container/codec behaviour beyond the synthetic generator.
- Any accepted measurement that changes the single heavy-execution lease policy.
- New authority for protected-media processing (opens the M4 chain; does not shorten it).
- A measured capacity or tooling deficit affecting the narrow synthetic render adapter.
- New upstream candidate evidence arriving through an explicitly accepted, exact-SHA-bound interface.
- Any owner decision among the items in §24.

---

## 24. Items still requiring owner input before implementation planning

Owner decision 22 delegated the fixture/tool/resource mechanics to this specification; they were
**resolved in §21** and are **not** re-opened here. What remains is genuinely owner-level:

1. Any item the human review of **this** specification raises.
2. Whether the §21.1 bounded fallback should be removed entirely once the in-repo generator's capability is
   measured (a post-measurement decision, not a blocker).
3. Confirmation that the §21.2 spec-level ceilings are acceptable as written or should be re-set.

---

## 25. Provenance and binding

| Item | Value |
| --- | --- |
| Approved architecture baseline | `36f5002028bd06481c184e64cbf318ceaa9bbfbc` |
| Canonical `origin/main` at approval | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| Canonical-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Proposal artifact | `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md` — **preserved at its historical SHA; not rewritten** |
| Independent reviews incorporated | G3-WP1 general adversarial review; G3-WP1R ingress certification (returned) |
| Gate-3 maturity | `M1_CONTRACTED` — no promotion claimed |
| Implementation authorization | **NOT GRANTED** — pending human review of this specification |

---

## 26. Self-review record

Performed inline before commit, by the controller. **Three defects were found and fixed in place:**

| # | Defect | Severity | Fix |
| --- | --- | --- | --- |
| **S-1** | A non-existent file name (`COORDINATOR_SCHEMA`) was cited in §22's authority basis | Non-blocking (would mislead a reader) | Corrected to the real artifact, `COORDINATOR_STATE.md` |
| **S-2** | Owner decisions 2 and 4 were each reflected only as a single thin clause, although each contains three substantive sub-clauses (local-only primitives / no `src/gate0` dependency / no shared module; and measurement-first / synthetic-render authorization / its explicit limits) | **Material** — a partial rendering of a governing decision | Added dedicated §3.1 and §3.2 with every sub-clause stated explicitly |
| **S-3** | The fix for S-2 briefly **duplicated** the "measurement first" property (items 4 and 6 of §3's list) | Non-blocking | Duplicate removed; item 4 now cross-references §3.2 |
| **S-4** | **T7 left its reference period `p` undefined.** The conformity predicate tested deltas against `p`, but where `p` came from was never specified — and a reading in which `p` came from metadata rate fields would have contradicted T7's own rule that classification is never derived from those fields. Two implementers would have diverged | **Material** — an ambiguity in a frozen decision, which is the one thing a freeze must not contain | T7 now specifies `p`'s derivation explicitly and non-circularly: declared exact rate first; otherwise the exact-rational measured span `(last_pts − first_pts)/(n − 1)`; otherwise `unknown`. The rule actually used must be recorded on the record. The `cfr_4s` worked example now shows `p = 88/7 ≈ 12.571` so the tolerance is demonstrably satisfied |

**Checks passed clean:**

- **Placeholder scan:** no `TBD`/`TODO`/`FIXME`; all eleven temporal choices T1–T11 are present and each is
  marked `FROZEN` with a rationale.
- **Internal consistency:** T1↔T5 (tail vs duration), T2↔T8 (ordinal basis vs DTS requirement), T7↔ the
  Gate-0 `cfr_4s` precedent, and T9↔T5 were each checked pairwise; §9's binding domains match T1/T2; §11's
  verifier attestation is referenced by §16 and §19; §15's exclusions make T5 and T11 unambiguous.
- **Scope check:** the document contains **no** task list, sequencing, checkboxes, or implementation code.
  The only fenced blocks are the two data shapes the owner explicitly required to be frozen here
  (`verifier_attestation` and `fixture_attestation`).
- **Ambiguity check:** all previously open items are either frozen (§4, §11, §14) or explicitly escalated
  with named owners (§24). Nothing is left silently unresolved.
- **Historical preservation:** `G3_WP1_ARCHITECTURE_PROPOSAL.md` verified byte-identical to its blob at the
  approved baseline (`351a03d896d1b0171b6c66b3e6713d4791e62de3`).
- **Maturity:** the document states `M1_CONTRACTED` and records the M4 ceiling; it claims no promotion.

**Independent verification:** a separate-context read-only verification was performed against this
artifact, with its own 23-decision coverage mandate. **It returned** and its result is recorded in the run
ledger `docs/agent-runs/run-20260913-gate3-wp1-architecture/ledger.md` **§9.9**, together with the
controller's per-finding adjudication. Outcome: all 23 owner decisions **COVERED**; no false canonical
claim; no canonical record/status/class modification; the historical proposal byte-identical; maturity
correct; and the self-review judged genuine. It raised **2 blocking, 3 material and 4 non-blocking**
findings — **all accepted**, none rejected — of which the substantive one was **B2**, that T7's original
declared-rate-first ordering could have misclassified the `cfr_4s` control it cites. T7 was corrected
accordingly (measured span primary; declared rate confirmatory only). The verifier's B1 (stale blob) was
accurate when observed and was resolved by commit `2197302`; final blob equality is re-verified at
closeout.

**Review-ready SHA:** the human review target is the commit named in the controller's handoff report, not
any earlier SHA quoted in conversation.
