# G3-WP1 — Gate-3 Synthetic Temporal / Edit-QC Architecture Proposal

**Status:** `PROPOSED — NOT APPROVED — NOT AN IMPLEMENTATION PLAN — NO IMPLEMENTATION AUTHORIZATION`
**Gate:** GATE 3 — EDITING / QC (only)
**Work package:** G3-WP1 — synthetic temporal / edit-QC architecture freeze
**Run ledger:** `docs/agent-runs/run-20260913-gate3-wp1-architecture/ledger.md`
**Produced by:** Gate-3 root controller (DeepSeek Harness), with six read-only separate-context lanes
**Terminal state of this run:** `GOAL_NEEDS_ARCHITECTURE_REVIEW`

> This document is an **architecture proposal for human review**. It is not a specification, not a
> plan, and not authorization. No implementation, scaffolding, production schema, render pipeline, or
> protected-media operation was performed or authorized. It creates no maturity promotion.

---

## 1. Verified current state and exact SHAs

| Binding | Value |
| --- | --- |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` |
| Controller branch | `controller/gate3/portfolio-v1` |
| Gate-3 controller head | `1d3a89bb21d9a3785458c80e10667e8e46e647cb` |
| Canonical `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| Canonical-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (identical at controller `HEAD` and `origin/main`) |
| Gate-3 maturity | `M1_CONTRACTED` — **token and declaration verified; the level itself is contested.** Only the *declaration* was verified (`COORDINATOR_STATE.md:13`, `charter:98`). Under the definition Gate 3 itself cites, three M1 criteria are **unmet**, so Gate 3 may be `M1`-partial. See §9.1 and §14.2 item 3. |
| Protected-media editing/export | `NOT_OBSERVED` and **NOT AUTHORIZED** |

All handoff expectations matched exactly, so the handoff was **not** stale. Three governing documents
named by the Gate-3 controller prompt exist only on canonical `origin/main` (the controller branch is 10
commits behind main); they were read from `origin/main` and no merge/rebase was performed. The Gate-3
controller branch carries 2 commits not in main, one of which
(`docs/gates/gate3/COORDINATOR_STATE.md`) is the Gate-3-local state file and does not exist on main.

**Present but currently unauthorized / not attempted:** protected-media processing, provider inference,
model download/change, production promotion, Gate promotion, destructive Git, canonical-main writes.

---

## 2. Assumptions versus verified facts

### 2.1 Verified facts (this run, with evidence)

- **No §4 field is renamed, removed, or re-typed by this design.** The §4 typed-interval envelope is a
  *conceptual* schema (`CANONICAL_CONTRACTS.md` §1: "intentionally omit storage, SQL, API, and
  implementation details"), and every fact Gate 3 needs is reachable through its existing extension
  surface — principally `origin_description`, `precision`, `refinement_eligibility`, `mapping_artifact_ref`
  and `evidence_assertion_refs`, with DTS/reorder evidence carried by the canonical mapping artifact rather
  than by a new envelope field.
  *(Correction: an earlier revision omitted `refinement_eligibility` from this list and never referenced it
  anywhere, which contradicted the claim below that no §4 field is re-typed. It is the canonical field named
  for exactly the refinement question, so §3 now sets it explicitly at ingress and §5.1's binding rule
  consumes it; it is neither retired nor silently ignored.)*
  **Correction to an earlier revision of this document:** it previously claimed "no shared-contract change
  is required" categorically. That was **overstated and is withdrawn.** The accurate statement is narrower:
  no §4 field is renamed or removed, but the design does add Gate-3-profile fields and does raise two
  genuine contract questions that only a contract owner may settle — whether `qc_scope` on the QC report
  and any additional §4-profile fields constitute a legal *extension* of a conceptual envelope or an
  *epoch change*. Both are escalated (§14.2 items 16–17) and **must not be resolved by an implementer.**
- Gate-0 already implements exact-rational PTS arithmetic and a **seven-fixture** synthetic temporal
  oracle (`src/gate0/temporal.py`, `tests/gate0/fixtures/catalog.json`), but **has no real decode path** —
  its "media" is checked-in JSON metadata consumed by a `SyntheticDecoder`.
- Gate 0's `M3_SYNTHETIC_READY` precedent (`docs/gate0/implementation-receipt.md`) is a bounded synthetic
  implementation + deterministic oracles + synthetic verifier + exact artifact count + reproducibility
  commands + `CERTIFIED_CANDIDATE_SHA` + explicit `NOT_OBSERVED` for real runtime behavior.
- The maturity ladder `M0`–`M5` is **DEFINED-BUT-NOT-ADOPTED**: semantic definitions exist on unmerged
  planning refs (`origin/planning/continuous-parallelism-v1` @ `911045d9492edb085a13fe3188b0a84bfe2c6d4d`,
  `planning/superpowers-orchestration-v2` @ `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`), including a
  Gate-3 packet catalog `G3-00`–`G3-60`. Neither ref is an ancestor of `origin/main`, and both self-declare
  as planning-only. **Testable Gate-3 M2/M3 acceptance criteria remain unadopted.**
- `media/` is gitignored; Gate-0 fixtures check in **JSON metadata/recipes, not binary media**.
- The workspace verifier is **red at baseline** in this worktree (3 pre-existing, environment-caused
  failures; secret scan PASS). See ledger §5.
- The pre-Astra Gate-3 memo (`docs/research/pre-astra/07-editing-qc.md`, blob
  `ed1e362adbafb90a87ad054f1e0c8e95bf113c99`) is design evidence only and carries findings **C1–C11**, of
  which **≥5 are hard conflicts** with canonical contracts (the remainder are a record-type *gap* and an
  illustrative-typing *note*, not contradictions — the source memo classifies them that way and this
  proposal does not inflate the count). The hard conflicts include a missing mandatory human editorial gate
  between refinement and plan consumption, and a missing `AUDIO_OBSERVED` class.

### 2.2 Assumptions (must be labelled; not yet measured)

- FFmpeg/ffprobe 9.0.1 behavior, determinism, and byte-reproducibility are **`NOT_VERIFIED`** — presence
  and version were observed, nothing was executed.
- Real VFR decode/probe behavior, OTIO/Premiere quantization and relink behavior, and "edit round trips"
  remain `NOT_OBSERVED` (ASTRA §22).
- Archive codec/B-frame composition is protected and `NOT_OBSERVED`.
- Every rule proposed by a lane and tagged `PROPOSED_DESIGN` is a design proposal, not a repository
  requirement.

### 2.3 Evidence-class discipline for this proposal

Every design statement here is `EDITORIAL_INFERENCE`-class design reasoning (or a proposal for a future
`MEASURED`/`MATCHED` assertion). Nothing in this proposal is `MEASURED` evidence, and no synthetic success
may be reported as real-media evidence.

---

## 3. Generic Gate-3 candidate-ingress boundary

**Design constraint:** Gate 3 must not invent or assume a Gate-0/Gate-1 file, schema, API, transport, or
artifact shape. The boundary is therefore a **Gate-3-local profile on a canonical Stage attempt** that
consumes only canonical Assertion + Interval terms.

**Required fields — the upstream claim is preserved, not rewritten.** The upstream assertion is admitted
with its canonical envelope intact: `assertion_id`; interval (`interval_id`, `time_domain`, `start`/`end`,
`endpoint_semantics`, `time_base_or_rate` where the domain needs it, `precision`); `evidence_class` **as
claimed**; `refinement_eligibility` (a canonical §4 field — set explicitly here, never left undefined);
producer kind + invocation ref + resolved model/tool/config + raw-response ref; `uncertainty`;
`input_coverage` plus the invocation's provider status (`PARTIAL` preserved); `assertion_status`; provenance
refs; and a derived **observation-group key** (see the independence rules). Source revision identity is the
opaque `source_revision_id`; an unresolved source uses the **distinct pre-revision record shape** below.

**Hard reject — malformed input only** (recorded as an output, never an absent row).
**Precedence: this predicate is evaluated before any downgrade. A rejected input is never also downgraded,
so the reject set and the downgrade set are disjoint by construction.**

- identity replaced by a path / provider video ID / display title;
- missing interval, absent `endpoint_semantics`, negative endpoints, or a time domain outside the canonical
  set;
- **`start ≥ end`, including a zero-length interval** — a hard error per §4.3, never an admitted
  "degenerate" record;
- missing producer/invocation ref;
- `NOT_OBSERVED` offered as a class;
- coverage omitted while the invocation was `PARTIAL`;
- **any field asserting policy authorization — a candidate never authorizes reading source media.**

> **Correction (independent-review-found; two defects of the same class).** An earlier revision was
> self-contradictory in two ways. **(i)** The hard-reject banned **any** `MEASURED` and **any**
> `source_pts`/`source_frame` *by class and domain*, while the downgrade list simultaneously named
> "model-declared `source_pts`/`source_frame`" and a zero-length "`degenerate_candidate`" as **admitted** —
> the two lists overlapped and no precedence rule existed, so two implementers would diverge on whether such
> a row is rejected or admitted. **(ii)** `degenerate_candidate` was an **undeclared token** belonging to no
> canonical namespace, contradicting this proposal's own "no new values" rule (§5.2). **Resolved:** ingress
> no longer rejects a claim merely for its class or time domain; an explicit precedence rule makes the sets
> disjoint; zero-length is reject-only; and `degenerate_candidate` is **withdrawn**.

**Binding eligibility is the structural bar — not an ingress rejection.** Upstream claims, **whatever their
class or time domain (including `MEASURED` and `source_pts`/`source_frame`)**, are admitted as *upstream
evidence* and are **never binding-eligible**. A binding slot (plan pin, `L4.source_interval_ref`,
`L2.accepted_refined_sub_interval_ref`) accepts only an interval emitted by a **Gate-3 deterministic
refinement attempt** (§5.1). This preserves valid upstream evidence — its class, subject, uncertainty and
provenance — while still preventing any upstream claim from bypassing Gate-3 refinement. The bar is a
**provenance** rule, which is both narrower and safer than deleting evidence at the door.

> **Dependency note.** Ingress validation requires a `precision` value, but the `precision` **vocabulary is
> an open decision** (§14.1 item U6). Ingress validation therefore cannot be fully specified until U6 is
> frozen; this is the same dependency shape as the fixture matrix's reliance on U7.

**Downgrade** (applies **only** to input that survived the reject predicate; admit + record, never silent,
never overwriting): a **mis-typed** claim — exactness asserted without a recorded deterministic method —
is re-typed to `semantic-window`, with the original claim retained as a **first-class record** carrying the
class, subject, uncertainty and provenance it was submitted with, never overwritten and never reduced to a
provenance string (§1: corrections supersede, they do not overwrite); provider rank/score used as
order/precision/status → invocation-scoped provenance only; omitted uncertainty → explicit unknown (never
default 0); a claim whose asserted exactness cannot be corroborated is marked `assertion_status = UNCERTAIN`
rather than silently strengthened.

**Unresolved-revision input is a distinct pre-revision record shape, not an interval.** An interval requires
a `source_revision_id` (canonical §4), so an unresolved source is recorded as an occurrence ref plus
`revision_resolution = PENDING` and **carries no interval**. When the revision is later resolved, that
**supersedes** the pre-revision record with a new interval-bearing record (§1); refinement stays `BLOCKED`
until then. An occurrence id must never occupy a `source_revision_id` slot.

**Refinement requests are a separate envelope, not candidates.** A human- or policy-originated *request* to
refine a range (for example an editor indicating a neighbourhood) is not an assertion and must not be
modelled as a candidate claim. It carries the request, and later a distinct resolved result (§4.2), and must
not be caught by the candidate reject predicate.

**Ingress independence, ordering, identity, and dedupe rules** *(controller-found; owner confirms —
§14.2 item 37)*:

- **No corroboration by volume — enforced by a derived key, not by prose.** Every ingress candidate
  carries a derived **observation-group key** (a digest over producer + configuration + input set, bound to
  the canonical Stage-attempt idempotency key of §1/§6). Assertions sharing a group key are **one
  observation**. Re-ingestion is a **new attempt whose key links to the prior attempt**, never a silent
  accumulation. **No projection may count rows within one observation group as multiple observations.**
  *(Correction: an earlier revision stated this as consumer-behaviour prose over records that could not
  express independence, and it keyed only on a shadowed invocation reference — so a re-run under a fresh
  reference escaped it entirely. The group key is the enforcement point.)*
- **Arrival order carries no semantics; ties need an explicit rule.** Submission/arrival order is
  meaningless. Candidate ordering must be **explicitly authored**; it must never be inherited from arrival
  sequence, retrieval rank, or a model score. Any **tie-break** between equally valid candidates must be a
  declared, recorded, non-semantic policy — never an implicit "first valid wins". The same
  explicitly-authored constraint applies to `L4`'s track/order.
- **Producer identity is an unvalidated claim.** Producer kind, invocation ref, resolved model/tool/config,
  and raw-response ref are **self-assertions**. They are recorded as claims, corroborated only by the
  referenced raw response, and are **self-authorizing for nothing** — they neither authenticate the submitter
  nor establish that any bytes were lawfully read. **Independence is therefore never *established* by
  ingress**; a projection must not infer independent agreement from multiplicity.
- **Overlap and duplication are recorded, not silently merged — and the carrier is named.** Ingress must
  record an explicit **overlap/duplication determination** (including an explicit "none detected") computed
  from canonical interval comparison, so that absence of a relation is a recorded determination rather than
  an omission. Where an overlapping or duplicate pair exists, the relation is carried by the canonical
  **Match relation** record (§1) — the natural carrier, now wired to `L1`/`C1` — or reconciled under an
  explicitly declared policy. Silent dedupe is prohibited, because it erases the difference between two
  independent observations and one repeated observation.

**Explicitly not assumed upstream:** no provider/model/prompt identity; no assumption an adapter exists; no
assumption the candidate domain is seconds or frame-accurate; no assumption bytes were read, probed,
hashed, or authorized; no exhaustiveness, dedupe, or cross-provider comparability; `MATCHED` grants no
canonicality/exclusion/deletion; a provider failure or `PARTIAL` is not an editorial or technical fact.

---

## 4. Temporal-refinement semantics

The core rule from authority: **only a deterministic source-native attempt that records source stream,
PTS/frame mapping, and measurement derivation may emit `source_pts` or `source_frame`**, and refinement
proves **technical bounds only** — never a semantic boundary.

### 4.1 Adopt as settled (from existing authority — do NOT re-litigate)

Half-open `[start, end)` endpoint semantics (unless a named external standard requires another endpoint
rule); the prohibition on deriving VFR frames from `seconds × nominal FPS`; that **only** a deterministic
source-native attempt recording source stream, PTS/frame mapping and measurement derivation may emit
`source_pts` **or** `source_frame` refinement; the requirement that every proxy/timeline/rendered coordinate
carry a retained mapping artifact; that corrections supersede rather than overwrite; that `MEASURED`
requires derivation against named bytes/stream; that a human editorial decision is separately required
before a plan consumes a refined range.

*Note for precision:* §4 settles that **both** `source_pts` and `source_frame` require a deterministic
attempt. It does **not** settle a primacy/derivation relation between them, so the rule that
`source_frame` is *derived from* `source_pts` and is `NOT_OBSERVED` without a validated presentation-order
PTS enumeration is stated below as a **proposal**, not as settled authority.

### 4.2 Proposed Gate-3-local encoding rules on existing §4 slots

> **Binding status — read this first.** The rules below are **proposals, not frozen Gate-3 rules.** Five of
> them correspond to questions that **remain open human decisions** (§14.1): the frame-index basis, the
> requested-time snapping policy, the decimal-projection rounding rule, the non-uniformity classification
> criterion, and whether DTS evidence is mandatory for a `source_frame` claim. Where a rule below touches
> one of those, it is marked **`[RECOMMENDED DEFAULT — NOT FROZEN; see §14.1]`** and is offered only to
> make the design concrete for review. A competent implementer must **not** treat a marked rule as settled;
> the human owner's decision in §14.1 overrides it. The remaining rules are proposals that do not correspond
> to an open §14.1 item, and are likewise not frozen until design approval.

`source_pts` as primary with `source_frame` **derived** and `NOT_OBSERVED` unless a validated
presentation-order PTS enumeration for that revision/stream is retained; `source_frame` as a
presentation-order ordinal **`[RECOMMENDED DEFAULT — NOT FROZEN; see §14.1]`**; exact rational time
(integer ticks + reduced rational time base; decimals are derived, labelled convenience only);
exact-rational rate fields (a single "nominal FPS" is never the rate of record); full origin recording
(absolute stream PTS ticks, time base, `first_presentation_pts`, container/stream `start_pts` and
`start_time`, `origin_basis` token); a change of origin basis is a **new** record; DTS/reorder evidence
living in the mapping artifact (the §4 envelope has no DTS slot) **`[RECOMMENDED DEFAULT — NOT FROZEN;
see §14.1]`**; a missing hop is `NOT_OBSERVED`, never assumed identity.

Two further rules are deliberately **withheld** from this section rather than stated, because they are
open §14.1 decisions and stating them would silently resolve policy:

- **Requested-time snapping / decimal rounding.** The candidate policies (first-PTS-≥-target, nearest
  frame, floor/inward truncation, refuse-and-require-human-pick; and for display: exact-rational-only,
  round-half-even, truncate-toward-zero, truncate-toward−∞) are **not selected here.** The design requires
  only that *a* policy is chosen, recorded as an explicit field, and that the request and the resolved
  result are retained as distinct typed values.
- **Non-uniformity classification criterion.** Whether non-uniformity is decided by strict integer-tick
  equality, a ±1-tick tolerance, a per-stream scope, or accepts a human-set threshold is **not selected
  here.** The design requires only that the classification is derived from **measured consecutive
  presentation-timestamp deltas** (never from differing metadata rate fields) and that frame arithmetic
  depends on the enumerated PTS list rather than on the classification.

### 4.3 Hard errors vs represented uncertainty

**Hard errors:** `start_pts >= end_pts`; absent/non-positive time base; endpoint not a member of the
validated PTS sequence (except a declared tail); end beyond the last frame's extent; absent stream index;
source revision digest mismatch; `source_frame` claimed without enumeration.

**Uncertainty that must be represented (not an error, not silently dropped):** non-uniform local rate
regime; PTS discontinuity inside the interval; end at end-of-stream; container `start_time` ≠ first frame
PTS; duplicate PTS; DTS unavailable; PTS from `best_effort_timestamp`.

### 4.4 Ways this could lie

Including: provider 3-decimal seconds presented as frame-accurate; `seconds × nominal FPS` on a stream
merely *labelled* CFR (silent, unbounded, one-directional drift that still passes the in-bounds check);
`30000/1001` vs nominal 30 (≈108 frames drift per hour at 30 fps); assuming first frame is time zero when
`start_pts ≠ 0`; decode-order ordinal used as a frame index under B-frames; `best_effort_timestamp` or
`avg_frame_rate` or `nb_frames` treated as authoritative; proxy frame number assumed equal to source frame
number; rendered-output timestamp copied backward as source PTS; `end_pts` set to the last included
frame's PTS (off-by-one on every clip); a fabricated tail frame extent; rounding persisted rather than
display-only; a stale mapping artifact reused without a digest check; an interval spanning a PTS
discontinuity while passing `start<end`; a precision token asserted with no derivation; a provider
`frame_accurate` flag used as cut proof; inconsistent PTS dedupe; rebased values stored in a field read as
absolute; a speed-remapped hop assumed affine. (Full list: lane A memo §Risks.)

---

## 5. Editorial-decision and versioned edit-plan model

A **four-record Gate-3-LOCAL set layered on reused canonical records** preserves all five chain links.

| Record | Role | Immutability |
| --- | --- | --- |
| `L1 candidate_ingress` (canonical Stage attempt + Gate-3 disposition) | admits/downgrades/rejects candidates; append-only | re-ingestion is a new attempt |
| `C1 candidate assertion + candidate-domain interval` (canonical, profile `g3.candidate`) | preserves the original proposed interval and its evidence | canonical supersession |
| `C2 refinement attempt + assertion + source-native interval` (canonical, profile `g3.refinement`) | the `MEASURED` deterministic refinement with recorded derivation | canonical supersession |
| `L2 editorial_decision` (Gate-3-LOCAL) | human `ACCEPT`/`REJECT`/`MODIFY`, keyed on an exact refined interval **revision**, with rationale and options considered | never edited; a change is a new decision |
| `L3 edit_plan_revision` (Gate-3-LOCAL) | immutable, versioned intent pinning source revisions, refined intervals and **live** decisions | a revision is a new record; N+1 supersedes |
| `L4 timeline_placement` (Gate-3-LOCAL) | track/order/`timeline_time` + resolved mapping artifact | placements immutable, pinned by revision digest |

The **mapping artifact is not a new record** — it is a canonical §1 Derived artifact.

### 5.1 Structural (not prose) enforcement of the chain

- **Binding eligibility is a provenance rule, not a domain prohibition at the door.** Upstream and candidate
  records may carry any class or time domain they legitimately hold (§3). Binding slots (plan pins,
  `L4.source_interval_ref`, `L2.accepted_refined_sub_interval_ref`) are typed **refined-only** and accept
  **only** an interval emitted by a **Gate-3 deterministic refinement attempt** (`C2`) with a recorded
  derivation; candidate and upstream ids may appear only in explanation/trace slots no consumer reads.
  *(Correction: an earlier revision instead forbade candidate intervals from being constructed in
  `source_pts`/`source_frame` at all, which deleted valid upstream evidence at the door. The provenance bar
  achieves the same protection without the loss, and it is what makes §3's evidence preservation safe.)*
- **A binding is valid only when all of the following hold** — "refined" alone is **not** sufficient:
  1. **provenance:** the interval was emitted by a Gate-3 deterministic refinement attempt with recorded
     derivation (not a re-labelled candidate, and not an opaque referenced artifact);
  2. **domain:** `time_domain ∈ {source_pts, source_frame}`. A `MEASURED` `proxy_time`, `timeline_time`, or
     `rendered_output` interval — even one produced by a deterministic attempt with a recorded derivation —
     **must not** satisfy a plan binding, an editorial decision's `decided_on`, or a placement's
     `source_interval_ref`; otherwise the `measured-PTS/frame → human-editorial-decision` link is
     collapsible by binding a rendered-output or proxy coordinate as if it were a source cut;
  3. **for `source_pts`:** a retained deterministic PTS mapping sufficient to validate that **both declared
     endpoints are members of the measured PTS sequence** and that the interval is in bounds. A full
     presentation-order enumeration is **not** required for `source_pts`;
  4. **for `source_frame`:** additionally the **presentation-order ordinal basis** — a retained
     presentation-order PTS enumeration plus a declared dedupe policy — because ordinality is what is being
     asserted. *(Correction: an earlier revision required the enumeration conjunct for **both** domains,
     which promoted a `source_frame`-specific and still-open precondition (U2) into a universal binding
     gate and made a legitimate `source_pts` refinement unbindable. §4.3 already hard-errors only
     `source_frame`-without-enumeration.)*
- `L2` is keyed on a refined interval **revision** id, so a decision about a candidate is type-invalid, and
  **re-refinement invalidates the binding** (demoting the plan revision pending re-review).
- Refinement requires a recorded **derivation**, so "refinement" cannot be a re-label: numeric equality
  with the candidate is legal, copy-without-derivation is not.
- Plan revision N+1 **supersedes** rather than mutates; prior revisions stay resolvable.
- A model/tool principal is **type-invalid** as an editorial decider.

### 5.2 Status lifecycle

Mapped onto the existing `edit_qc_status` namespace only — no new values. Plan-scoped:
`DRAFT` (incomplete/unbound) → `REFINED` (all bindings resolve to refined source-native intervals;
**technical only, no editorial claim**) → `REVIEWED` (every binding has a live human decision matching the
currently bound refined revision) → `RENDERED` → `BLOCKED`. QC-scoped: `PASS` / `REVISE` / `BLOCKED`. A
plan revision must **never** carry `PASS`/`REVISE` directly. Status is a **rebuildable projection**, not a
mutable field. The pre-Astra state machine's extra values (`SOURCE_RESOLVED`, `PLAN_VALIDATED`,
`PREVIEW_*`, `FINAL_RENDERED`, `QC_REPORTED`, `APPROVED`, `ERROR`) are **non-canonical** and must not be
adopted as a parallel namespace.

### 5.3 Named insufficiencies to escalate (rather than patch silently)

`edit_qc_status` has no preview/final distinction; no "awaiting human decision" value; no candidate/ingress
value; no "abandoned/alternative head" value; no separate editorial-approval value (technical `PASS` is
**not** editorial approval); and `BLOCKED` is overloaded. Each is handled structurally, but whether a
shared-contract change is wanted is a **contract-owner decision**, not a Gate-3 decision.

---

## 6. Source / timeline / render mapping model

### 6.1 Renderer-neutral seam

A single narrow bidirectional `render_adapter` boundary defined **entirely in plan-core domain types**.
Adapter-ward: immutable plan revision id + digest, the resolved timeline, explicit transform records each
declaring its coordinate space, `render_profile`, the `policy_decision_ref`, and an opaque `adapter_hints`
blob the core never interprets. Core-ward: render artifact identity, mapping artifact, deterministic probe
measurements of the produced bytes, adapter identity (tool/version/build, effective configuration digest,
runtime observations, `capability_deviations[]`), producer attempt id.

**Must not cross:** renderer-specific filter graphs / OTIO schema / Premiere project structures as
*canonical* plan content (only inside the opaque blob); semantic windows as cut authority; provider model
identity or confidence as a plan-core requirement; source bytes opened writable.

### 6.2 Per-hop mapping artifacts

Every hop `source_pts → source_frame → proxy_time → timeline_time → rendered_output` gets its **own**
opaque-ID mapping artifact with digest, parent mapping ids, from/to domain + revision/artifact identity,
method (`identity | affine | frame_list | piecewise`), exact rational parameters or a frame-list ref, both
time bases, exactness class, residual, and the sample points actually validated. **Piecewise by
construction**; affine only as a declared degenerate case. Cut boundaries are discontinuous with distinct
half-open segments; a *cut* query must return both sides, never an interpolated blend. Dropped output
frames resolve to `NOT_OBSERVED` (never nearest-neighbour); duplicates are flagged.

**Proof-of-actual-mapping is structural:** mutual exact digest + attempt binding between render and mapping;
a run-manifest join under the same attempt; a derivation record emitted *during* the attempt; an explicit
`reconstruction: false` marker so a post-hoc rebuild is a *different, lower-authority* artifact; plus
optional independent `MATCHED` corroboration. Residual adapter honesty cannot be eliminated by the mapping
alone and is stated as an assumption.

---

## 7. QC evidence model

### 7.1 The proposed anti-promotion mechanism

> **Attribution and scope correction (independent-review-found).** An earlier revision presented a
> producer→class **admissibility matrix** and made a violating record "**invalid at record validation**".
> Two things were wrong with that. **(i)** It is not canonical: `CANONICAL_CONTRACTS.md` §2 (L50–56) contains
> the `producer` **enum** and a class table whose rows are defined by *method*, with **no producer↔class
> binding anywhere**. **(ii)** More seriously, *record validity* is a **shared-contract** property: a matrix
> that voids records would reach outside Gate 3 and contradict §2's own "conflicting assertions coexist" and
> its permission for `human`/`model` producers with any class. `COORDINATOR_STATE.md` states Gate 3 "MAY NOT
> … ALTER SHARED CONTRACTS UNILATERALLY", and the executor amendment leaves shared-contract ownership
> unchanged — so a **global** matrix exceeds Gate-3 authority regardless of whether it is a good idea.
> **Resolved: the matrix is replaced by Gate-3-local *emission* and *consumption* rules.** Canonical class
> assignment is left intact; Gate 3 constrains only what *it* emits and what *it* will *consume* for a
> binding, a status projection, or a `PASS`. These are reversible and touch no immutable epoch.

The mechanism is *intended to be* structural rather than policy prose. Its five layers:

1. **Gate-3-local emission and consumption rules** **`PROPOSED_DESIGN`** (owner confirms — §14.2 item 23).
   *Emission:* a Gate-3 attempt may emit `MEASURED` only from a `deterministic_tool` producer with a
   derivation block, and may emit `MATCHED` only from a declared **deterministic** comparison with replayable
   inputs. *Consumption:* a Gate-3 binding, status projection, or `PASS` **may consume** only a `MEASURED`
   satisfying layer 2, and a `MATCHED` satisfying the determinism token below. **Nothing here voids a record
   created elsewhere**; a non-conforming upstream record simply cannot be *consumed* by Gate 3.
   **Determinism token (correction).** An earlier revision required determinism at `MATCHED` emission while
   providing **no field to carry it**, so the rule was unenforceable, and a later revision dropped the word
   "deterministic" from the M3 criterion entirely. `MATCHED` and `MEASURED` assertions now carry an explicit
   **`method_kind`** (e.g. `deterministic | model_scored | human_judged`) plus a **`replay_availability`**
   field. "Genuine `MATCHED`" is defined as: method_kind = `deterministic` **and** replay_availability =
   replayable. The determinism bar sits at **consumption** (`PASS` projection), not at canonical emission —
   so a non-deterministic similarity `MATCHED` may exist as valid canonical relation evidence while being
   **barred from establishing a deterministic technical `PASS`**.
2. **Derivation requirement.** A consumed `MEASURED` requires named tool + command/config digest + input
   artifact digest + the named byte/stream + a recomputable formula. A confidence score **has no such chain
   and cannot fill the shape.**
3. **Separate field.** Confidence lives in `model_confidence`, outside the `evidence_class` enum; no
   *assignment* path maps a score into a class. **Known residual (not closed):** a threshold on
   `model_confidence` could still gate ordering, and no blind-presentation rule yet prevents provider
   rank/score from shaping which options an editorial decider sees. Escalated (§14.2 items 24–25), not
   claimed closed.
4. **Immutability/supersession.** `evidence_class` is fixed at creation; reclassification is a new assertion,
   so review acceptance can never promote a class in place.
5. **Replay.** A consumed `MEASURED` must be independently recomputable from the named inputs by a
   **different** deterministic tool.

**Known limit of the word "structural" (correction).** An earlier revision claimed this mechanism is
"structural, not policy prose" and therefore makes promotion impossible. That is **too strong**. Adapter
probe results are *self-declared*, and layer 5's independent replay is a requirement that no field currently
enforces; §6.2 concedes this. The honest claim: the mechanism makes casual or accidental promotion
structurally hard and detectable, **not impossible.** Open leakage paths are escalated rather than claimed
closed: self-declared adapter probes, `model_confidence`-gated ordering, and the `method_kind` /
`replay_availability` fields being self-declared like every other producer claim (§14.2 items 24–25, 27, 39).

### 7.2 Technical vs editorial QC

**Technical QC** (deterministic, replayable from named bytes/stream + tool identity + config digest) emits
`MEASURED` and genuine `MATCHED` relations, and is **the only layer synthetic verification can
self-certify**. **Editorial QC** emits `EDITORIAL_INFERENCE` (may cite observed grounding, never
`MEASURED`) and is a **definitional exclusion** from synthetic self-certification, not a scheduling gap.

The Gate-3 QC report carries an explicit `qc_scope = technical | editorial` (Gate-3-local), and a `PASS` is
meaningful only read with its scope. **Correction — this is a reader convention, not structural closure.**
Canonical §3's `edit_qc_status` is a *single* enum, so a bare `PASS` record remains indistinguishable from
editorial approval for any consumer that does not join the Gate-3-local field. Until the contract owner
decides how scope is expressed (§14.2 item 17), **a bare `PASS` is ambiguous and must not be read as
editorial approval**; this is stated rather than claimed closed. Because AI QC, ASR, subject detection, and
caption engines are prohibited in this gate, all `VISUALLY_OBSERVED` / `AUDIO_OBSERVED` /
`EDITORIAL_INFERENCE` QC rows remain `NOT_OBSERVED` for this frontier.

---

## 8. Synthetic fixture matrix

**Design constraints established by authority:** fixtures are **synthetic and locally generated only** (no
protected/archive footage, no downloads, no provider calls); binary media must **not** be committed
(`media/` is gitignored; AGENTS.md #9), so **generation recipes + oracle metadata** are checked in and the
media is regenerated deterministically — exactly Gate-0's check-in pattern; the whole mandatory suite must
fit inside the portfolio's **single** heavy FFmpeg lease.

**Proposed suite: 7 entries (5 tiny media fixtures + 1 plan-only case set + 1 round-trip operation).**
Every frame is marked with an 8-block binary luma pattern encoding the frame ordinal, readable by a
deterministic threshold — no model, no OCR.

| ID | Class | Lie it exposes | Mandatory? |
| --- | --- | --- | --- |
| `F3-FX-01` `cfr_control` | CFR **negative control** + referent | none — guards false-positive VFR detection | **YES** |
| `F3-FX-02` `vfr_nonuniform_gap_reorder` | **true VFR / non-uniform presentation** + folded decode-order divergence + folded discontinuity | `frame = round(t × nominal_fps)`; decode ordinal == presentation ordinal; one continuous timestamp series | **YES** |
| `F3-FX-03` `origin_nonzero` | non-zero presentation origin | implicit zero origin; rebased-to-zero stored as absolute | **YES** (weakest) |
| `F3-FX-04` `revision_reencode` | source-revision identity | stale-revision reuse: ID matched so a range is silently re-resolved against changed bytes | **YES** |
| `F3-FX-05` `second_source_nonint_rate` | multi-source placement + non-integer rational rate | one global nominal fps; `timeline_in[k] = Σ requested durations`; `30000/1001` collapsed to 30 | **YES** |
| `F3-FX-06` `plan_case_set` | invalid/out-of-bounds (must BLOCK) + endpoint/snapping (must RESOLVE+RECORD) | any numeric range is renderable; clamping OK; `end_pts` = last included frame; silent rounding | **YES** |
| `F3-FX-07` `roundtrip_render` | source → timeline → **render round trip** | fixed nominal output fps silently drops/duplicates frames; rendered timestamp copied backward as source cut | **YES** |

Key discriminating assertion — **`ASSUMPTION_TO_MEASURE`, not a computed result.** On `FX-02`, a
naive frame selection that assumes a **nominal 25 fps** yields frame **30** for `t = 1.200 s`, while lookup
on the enumerated presentation PTS list yields the correct frame **4** (PTS 0.280 s). Three caveats, all
critic-raised and all real:

1. `round(t × r_frame_rate)` was the wrong expression in an earlier revision. `r_frame_rate` is the LCM
   rate, not the average, and `FX-02`'s own observable property is `avg_frame_rate ≠ r_frame_rate` — so the
   naive result is not derivable from `r_frame_rate`. The naive method to falsify is the **nominal-rate**
   assumption, and `FX-02`'s spec must declare that nominal rate explicitly.
2. Whether `ffmpeg 9.0.1` can even produce the declared non-uniform PTS on this host is **unverified**
   (`ASSUMPTION_TO_MEASURE`).
3. Whether `ffprobe -show_frames` emits decode order or presentation order is **undefined in the primary
   documentation**, so any decode-order sub-assertion is provisional and must be re-specified at packet
   level after measurement.

A fixture where the naive and correct methods agree does **not** satisfy M3 — it is an inadequate fixture,
not a passed test. **`FX-01` and `FX-02` are marked mandatory, but their oracles depend on §14.1's
non-uniformity criterion (U7), which is unresolved**, so the matrix is less determinate than its
"mandatory" column suggests.

**Prior-art warning (the reason U7 is load-bearing).** Gate-0's CFR baseline fixture `cfr_4s` carries PTS
ticks `[0, 13, 25, 38, 50, 63, 75, 88]` at time base `1/25`. Its frames sit ≈0.5 s apart (it feeds Gate-0's
2 FPS target schedule), so the tick deltas alternate **13, 12, 13, 12, …** — i.e. **consecutive presentation
deltas are genuinely non-uniform** (0.52 s, 0.48 s alternating) purely because a nominally uniform ≈0.5 s
spacing cannot be expressed exactly in 1/25 ticks. (Verified directly from
`tests/gate0/fixtures/catalog.json`.) A naive "any non-uniform delta ⇒ VFR" rule would therefore
**misclassify Gate-0's own CFR negative control as VFR**. This is precisely why the classification criterion
must tolerate timebase rounding, and why `FX-01`'s negative-control value depends on the U7 answer rather
than being self-evident. It also shows the criterion cannot be "tick deltas are equal" in the naive sense —
the fixture's own control would fail it.

**Mandatory/optional split is CONDITIONAL on the §9 substrate fork:** under the recommended reading
(real named bytes required) all 7 are mandatory; under the Gate-0 metadata-only precedent only `FX-06` and
`FX-07` are, and ASTRA §22's VFR fixtures / edit round trips stay `NOT_OBSERVED` in the only sense that
matters. **The metadata-only branch is not recommended.**

**Count reconciliation (correction):** the fixture lane's memo states both "6 of 7 mandatory" and "all 7
mandatory" in different places. This proposal uses **7**, because under the recommended real-bytes reading
every entry is required to expose its assigned lie; the "6" appears to exclude the weakest member
(`FX-03`, non-zero origin). The owner may demote `FX-03` (§14.3 item 3) without affecting the other six.

**Cost and lease:** ≈0.3–1.5 MB disk, **≤ ~30 s serial CPU**, **one lease window**, no batching, nothing
committed. Execution is a single serial generation pass, then a serial measurement pass, then the
round-trip render — all under one lease holder. `FX-06` is lease-free (pure JSON validation). x264 bits are
**not** expected reproducible across versions, so per-run byte digests are recorded as **observations**,
not oracles; the durable oracle is **property**-based plus a `declared_determinism_scope`.

> **Scope note (review-raised, partly contested).** An independent reviewer flagged this section's
> parameter-level generation detail and `§15`'s future-path list as implementation-planning-grade scope
> creep. **The controller partly disagrees and records why:** the G3-WP1 mandate explicitly required
> "its generation recipe at the parameter level (…) parameters, not necessarily a final command" and
> "the exact files that a later approved design/spec would create or modify". Parameter-level fixture
> design and a future-path list were therefore **requested scope**, not a leak. What is conceded: the
> named ffmpeg flags and the execution sequence read as an **execution plan**, so they are relabelled here
> as **illustrative design input**. **No execution is authorized, no fixture exists, and nothing has been
> generated.** Any actual generation requires separate authorization (§14.2 item 5).

**Deferred with reasons** (not over-provisioned): negative-origin media (Gate-0 metadata covers
normalization), a remux-only revision pair (`FX-04` already falsifies), a standalone discontinuity and a
standalone B-frame file (both folded into `FX-02` at zero marginal cost), audio fixtures
(`AUDIO_OBSERVED` stays `NOT_OBSERVED`), transition/overlap (unfrozen), preview-vs-final status (not a
timing lie), and a standalone speed-change case (a genuine lane disagreement — see §14.3).

**Internal inconsistency flagged and resolved (review-raised):** the render/QC lane's QC table lists an
audio-presence/loudness check as synthetic-verifiable while **every** fixture in this matrix declares no
audio, and §14.3 item 7 recommends "no audio". That row is therefore **`NOT_OBSERVED` for this frontier**,
not synth-verifiable. It is recorded here rather than silently dropped, because an audio check that no
fixture can exercise would otherwise look like covered ground.

---

## 9. M2 and M3 acceptance criteria

**Grounding.** A semantic one-line definition of the ladder exists **only** on two unmerged DRAFT planning
refs (`origin/planning/continuous-parallelism-v1` @ `911045d`, `planning/superpowers-orchestration-v2` @
`fd72fe2`), together with a Gate-3 packet catalog `G3-00`–`G3-60`. Neither ref is an ancestor of
`origin/main`, and both self-declare as planning-only. The criteria below adopt those one-line semantics
and are otherwise **`PROPOSED_DESIGN` requiring explicit human approval**.

> **Reading note (review-raised).** The criteria in this section are phrased as verification requirements
> because that is what an acceptance criterion *is* — a test a future implementation must satisfy. They are
> **not** claims that any verification has occurred: nothing has been implemented, scaffolded or executed,
> and every statement here remains `EDITORIAL_INFERENCE`-class design reasoning per §2.3. A maturity claim
> would require the owner-approved promotion record defined in §9.5.

### 9.1 `M1_CONTRACTED` — currently claimed, but only thinly

Satisfied: the Gate question; the evidence-class/status/interval/rebuildability contracts (blob
`c0b665d7…` verified); the Gate-3 handoff boundary; the Gate-3-local scope/maturity/forbidden declaration;
the executor/portfolio authority binding; and the no-self-promotion rule.

**Not satisfied under the definition Gate 3 cites:** **interfaces frozen** (no Gate-3 interface document
exists), **authority frozen** (no activation record or authorization matrix for any G3 packet exists in
the repository), and **success/failure rules frozen** (no testable Gate-3 acceptance rule set exists).

> **Load-bearing honesty point:** Gate 3 is `M1_CONTRACTED` only under a thin reading. Under the definition
> it cites, it is arguably **M1-partial**. The controller does **not** silently ratify `M1_CONTRACTED`;
> this is escalated as the "Is Gate 3 actually at M1?" item in §14.2 (item 3).

### 9.2 `M2_SCAFFOLDED` — proposed (0 % met today)

Declarative Gate-3-local contracts for **all five chain links** — candidate typing profiles, ingress
reject/downgrade rules, refinement profile, editorial decision, plan revision with supersession, placement
with ordering/gap/overlap rules, the mapping-artifact requirement, and status-projection rules — plus
**machine-readable** schemas in a Gate-3-local namespace, a deterministic offline seam set (no provider, no
model, no network), an invocable Gate-3 verifier entry point, tests that **collect with zero errors**
(skips allowed only with an explicit reason), no protected media, no Gate-0 non-regression, and full
additive reversibility. **Documents alone do not satisfy M2.**

### 9.3 `M3_SYNTHETIC_READY` — proposed (actual synthetic deterministic verification required)

M2 **plus passing synthetic deterministic verification at an immutable SHA**, including: the synthetic
suite existing and passing (exact pass count + command line recorded); the **discriminating VFR test**
asserting *both* that `seconds × nominal FPS` gives the wrong frame *and* that the rational method gives
the right one; half-open endpoint semantics with no rounding and no blending at a boundary; source-native
refinement emitting `source_pts`/`source_frame` only from a deterministic attempt with recorded derivation;
a **synthetic render→QC round trip** resolving output frame → timeline → source PTS/frame against the
fixture's declared pattern with a co-emitted, digest-bound mapping artifact; **Gate-3-local
evidence-consumption rules** — *not* the producer→class matrix, which is unapproved (§7.1, §14.2 item 23)
and is **not** an acceptance criterion: the criterion is that no Gate-3 binding, status projection, or
`PASS` consumes a non-`MEASURED` assertion as measurement, consumes a `MATCHED` whose `method_kind` is not
`deterministic` **or** whose `replay_availability` is not replayable, or consumes any assertion lacking the
required derivation; `model_confidence` stays outside the class enum and `evidence_class` is immutable;
reproducibility from recorded
inputs (or an explicit `declared_determinism_scope`); the **single heavy-execution lease** explicitly
acquired/released with observable concurrency ≤ 1; persisted run manifest + content digests + a receipt
with reproducibility commands and an explicit non-claims / `NOT_OBSERVED` block; and maturity **not**
advanced by the run itself.

**`M3` must never be claimed from documents alone**, and must never be satisfied by a fixture on which the
naive and correct methods agree.

### 9.4 `M4_OUTCOME_GATED_READY` — assessed NOT claimable

Not claimable now, and **not claimable under current authorization at all**. Two independent bars: (1) "all
preparatory work complete" is categorically unmet (M2 and M3 are at zero); and (2) the residual blocker is
**withheld authorization over real/protected media and real human editors**, not merely a pending
decision — Gate-3 promotion requires "reviewed output evidence", which requires human editorial decisions
on actual outputs, which requires protected-media editing/export. The editorial layer is a **definitional
exclusion** from synthetic self-certification, so synthetic evidence can never close that link. Required to
open it: explicit owner authorization for protected/archive edit-export on a named corpus + purpose +
retention; named human editors; an evidence-justified render/export toolchain; real-data technical and
editorial QC; and a completed owner promotion record.

### 9.5 Non-promotion guard

No automatic promotion exists. Approval belongs to the **project owner** (human) — not the Gate-3
controller, not a subagent, not the Harness executor. A promotion record must reference: the exact
`from`→`to` token pair; the immutable evaluated `CERTIFIED_CANDIDATE_SHA` kept **distinct** from the
`CLOSEOUT_HEAD_SHA` and `REMOTE_DURABILITY`; the run manifest/digest, exact commands and observed results;
the validity, quality and operations/resource results **recorded separately**; the safety/policy result;
an explicit enumeration of what remains `NOT_OBSERVED`; the exact next bounded question authorized *and
what is not*; the approval identity and time; and the durable repository path of the record. A synthetic
`PASS` with none of these changes **nothing**.

---

## 10. Architecture approaches and trade-offs

**The temporal core is fixed first** (§4). The alternatives below differ in what the core projects into,
and in where temporal truth lives.

### Option 1 — Renderer-neutral plan core + narrow deterministic synthetic measurement/render adapter *(recommended)*

Gate-3-local plan core (ingress, refinement, decision, versioned plan, placement, mapping, QC records),
renderer-neutral, with **one** narrow adapter seam used first for a deterministic synthetic
FFmpeg-candidate path over locally generated synthetic media.

- **Gains:** proves the actual `MEASURED` path "against named bytes/stream with derivation"; genuinely
  exercises real VFR; enables a real source→timeline→render round trip; keeps the renderer substitutable.
- **Costs:** introduces a heavy-exec dependency and tool-behaviour coupling; more implementation surface;
  risk that the adapter becomes a de-facto frozen dependency.
- **Lease:** serial — one FFmpeg generate+measure pass.

### Option 2 — Renderer-neutral core with OTIO-style interchange as the first projection

Same core, but the first downstream projection is an OTIO document, with no render execution.

- **Gains:** standard interchange; NLE-compatible handoff; decouples render from plan.
- **Costs:** **OTIO does not measure** — it cannot satisfy the Gate-3 hard problem, so a measurement path is
  still required; ASTRA §16 makes OTIO `OPTIONAL` and §21 puts OTIO/Premiere export under
  "WHAT NOT TO BUILD YET"; adds a dependency without measured necessity; risks freezing schema names that
  §11 explicitly keeps reversible.
- **Verdict:** **not first**. Appropriate later, as a projection once the core and measurement path exist.

### Option 3 — Renderer-first (FFmpeg/MoviePy/Premiere-coupled) *(rejected control)*

Build the subsystem around one renderer's model (fixed output fps, concatenation, single-source highlights).

- **Rejected because:** ASTRA §16 (FFmpeg `WRAP`; OTIO/Premiere `OPTIONAL`), §21 (OTIO/Premiere/export/
  rendering, Reel planner, AI QC not yet), pre-Astra §5.2 (video2reel's single-source `fps=30` path
  destroys source-to-timeline mapping), D25 (renderer choices deferred/reversible), and the rule that a
  renderer output timestamp must never be copied backward as the source cut. Renderer-first **inverts the
  contract** and makes source-native refinement unverifiable.

### Cross-cutting sub-decision — where do the temporal primitives live?

- **(a) Gate-3-local reimplementation:** isolates Gate 3, but duplicates exact-rational/decoder logic and
  creates **two sources of temporal truth** (drift risk).
- **(b) Depend on `src/gate0/temporal.py` / `adapters/decoder.py`:** reuses certified-synthetic primitives,
  but couples Gate 3 to a Gate-0 implementation namespace that is not a canonical contract and mixes gate
  ownership.
- **(c) Promote the shared temporal primitives to a gate-neutral module with explicit ownership:** single
  source of temporal truth, architecturally cleanest, but touches shared ownership and therefore needs a
  human decision.

**This sub-decision is escalated, not decided.**

---

## 11. Recommended approach

### The axis this proposal should have led with (correction)

An earlier revision framed the choice as "Option 1 vs Option 2 vs Option 3". That was the **wrong axis**,
and an independent review was right to attack it. The decision that actually matters is:

> **measurement-first, render-optional** vs **measure-and-render-coupled**.

`MEASURED` requires "deterministic measurement/calculation against named bytes/stream with derivation". A
**pure in-repo deterministic generator of synthetic media** satisfies that requirement completely — named
locally generated bytes, deterministic probe/decoder, recorded derivation — **with no FFmpeg, no heavy
tool-behaviour dependency, and no ASTRA §21 conflict at all.** Rendering is not needed to demonstrate
measurement; it is needed only to demonstrate a *round trip*.

### Recommendation (corrected and made conditional)

1. **First, freeze where temporal truth lives** (§14.2 item 1 — Gate-3-local, depend on `src/gate0`, or
   promote to a shared module). **This is the real architectural decision, and it must precede the
   others.** Choosing Option 1 first would **pre-empt** it: if the shared-module option is chosen, Option
   1's core is merely a consumer of primitives and could have been designed afterwards; if the
   Gate-3-local option is chosen, Gate 3 duplicates Gate-0's exact-rational logic and creates **two
   sources of temporal truth**.
2. **Then adopt a measurement-first core** — Option 1's plan core and ingress/editorial/plan/mapping/QC
   records — with the **measurement** leg implemented via a deterministic generator/probe, and the
   **render leg explicitly optional and second**.
3. **The render round trip (`FX-07`) must be conditional, not assumed.** It depends on the unresolved
   §14.3 item 9 reading of ASTRA §21. Until the owner confirms that a synthetic *test-harness* render is in
   scope, `FX-07` is **deferred**, and M3 is defined from **measurement** evidence rather than from a render.
4. **Do not presume FFmpeg.** An earlier revision implicitly presumed it in Option 1 while §14.2 item 6
   asked whether a pure in-repo generator was required — the choice was presented as open while the
   recommendation had already made it. The pure in-repo generator is the **default**; FFmpeg is a
   candidate only if a measured need for real container/codec behaviour is demonstrated.
5. **"Renderer-neutral" is asserted, not demonstrated.** The only adapter ever proposed was
   FFmpeg-shaped. Neutrality becomes a *demonstrated* property only when a second, non-FFmpeg
   implementation of the same seam exists — which is a reason to prefer the pure generator first.

**Consequence if the owner chooses otherwise:** if the owner requires the render round trip at M3, then
§14.3 item 9 must be confirmed *before* M3 criteria are frozen, and the FFmpeg question (§14.2 item 6)
resolves to the labelled-reversible-candidate path.

**Deliberately NOT frozen by this recommendation:** FFmpeg, OTIO, Premiere, MoviePy, AI QC, subject
detection, caption engines, audio policy, and any provider — all remain candidates.

---

## 12. Rejected alternatives

1. **Renderer-first architecture** (Option 3) — inverts the contract; makes temporal truth
   renderer-dependent; contradicted by ASTRA §16/§21 and D25.
2. **OTIO-first projection** (Option 2 as the *first* step) — cannot satisfy the measurement requirement;
   adds dependency without measured necessity; premature schema freezing.
3. **Adopting pre-Astra 07's pipeline verbatim** — C1 (missing mandatory human editorial gate), C2
   (missing `AUDIO_OBSERVED`), C3 (null fields labelled `MEASURED`), C5 (non-canonical status machine),
   C6 (OTIO/Premiere over-committed), C7 (missing policy gate). Its *framing* is useful; its *contract* is
   not adoptable as-is.
4. **Reusing Gate-0's metadata-only synthetic decoder as the Gate-3 M3 evidence path** — it cannot produce
   `MEASURED` evidence "against named bytes/stream" and never exercises real decode.
5. **Any design that lets a model/QC score or a retrieval rank become `MEASURED` or editorial authority.**
6. **Extending `CANONICAL_CONTRACTS.md` §3 with new status values** — the epoch binding is immutable;
   extension requires separate explicit authorization.
7. **Claiming `M4_OUTCOME_GATED_READY`** — blocked by the protected-media authorization boundary.

---

## 13. Reconsideration triggers

- A measured capacity or tooling deficit that makes the narrow adapter insufficient.
- An accepted decision that a real NLE handoff is required before synthetic round-trip certification.
- New authority for protected-media processing (would open the M4 chain, not shorten it).
- Evidence that a single shared temporal primitive module is required to prevent drift.
- A human decision on any §14 item.
- New upstream candidate evidence arriving through an explicitly accepted, exact-SHA-bound interface.
- Any accepted measurement that changes the single heavy-execution lease policy.

---

## 14. Unresolved decisions requiring the human owner

### 14.1 Temporal semantics (blocking M2/M3 rule freezing)

**Relationship to §4.2:** §4.2 deliberately **withholds** any rule that would resolve an item in this list.
Where §4.2 carries a candidate rule for one of these topics it is marked
**`[RECOMMENDED DEFAULT — NOT FROZEN]`** and is non-binding for review convenience only. **None of the
items below is resolved anywhere in this proposal**, and no implementer may treat §4.2 as settling them.

Open items — each requires an explicit owner decision before M2/M3 rules can be frozen:

1. Tail / last-frame end PTS (options and consequences: lane A memo, U1).
2. Frame-index basis — 0-based presentation ordinal, deduplicated ordinal, decode ordinal, or count-from-start (U2).
3. Requested-time snapping policy — **withheld from §4.2** (U3).
4. Decimal projection rounding — **withheld from §4.2** (U4).
5. "Duration" semantics under half-open + speed/transition/overlap (U5).
6. `precision` vocabulary shape (U6).
7. Non-uniformity classification criterion/scope — **withheld from §4.2** (U7).
8. Whether DTS evidence is mandatory for a `source_frame` claim (U8).
9. Discontinuity policy (U9).
10. Mapping-hop validation requirement — is trust in the transcode config (`copyts`) acceptable? (U10)
11. Timeline-domain representation (U11).

Full option sets with consequence-if-wrong for every item: lane A memo §Unresolved.

### 14.2 Architecture, contract, and authorization

1. **Where do temporal primitives live** — Gate-3-local, depend on `src/gate0`, or promote to a shared
   module? *(Highest priority.)*
2. **The M3 substrate fork (highest technical consequence).** Does Gate-3 `M3_SYNTHETIC_READY` **require
   real locally-generated synthetic media bytes**, or do checked-in metadata oracles suffice? The
   canonical `MEASURED` definition says "against named bytes/stream", which argues for real bytes; the
   Gate-0 M3 precedent was metadata-only with real decode `NOT_OBSERVED`. **This must be decided before any
   M3 criterion is frozen.**
3. **Is Gate 3 actually at M1?** Under the definition Gate 3 cites, "interfaces frozen", "authority
   frozen", and "success/failure rules frozen" are unmet — so Gate 3 may be `M1`-partial rather than
   `M1_CONTRACTED`. Options: declare Gate-3 M1 criteria explicitly and re-confirm; treat Gate 3 as
   pre-M1; or leave the ambiguity recorded. **The controller will not silently ratify `M1_CONTRACTED`.**
4. **Who adopts the Gate-3 M2/M3 criteria** — a Gate-3-local document, a charter-level definition, or by
   first promoting the planning roadmap to canonical `main`?
5. **Is any Gate-3 scaffolding authorized?** No authorization matrix, issue, or Goal record authorizes any
   G3 packet; the G3-WP1 authorization exists only in the controller prompt. Options: remain
   architecture-only; authorize fixtures + decision records only; or authorize the wider synthetic set.
6. Must the first synthetic adapter be a **pure in-repo generator** to avoid freezing FFmpeg, or is a
   labelled reversible synthetic FFmpeg path acceptable?
7. Is a Gate-3-local **acceptance rule set** required before `PASS` may be emitted?
8. Mapping artifact **separate vs embedded**; is a preview a `rendered_output` or a `proxy_time`?
9. Is **byte-identical rebuild** required, or does a declared determinism scope satisfy §6?
10. Is **post-hoc mapping reconstruction** ever permitted, and under what authority/class?
11. Is a speed change a transform or a piecewise segment, and do transitions/overlaps need a third mapping
    class?
12. Are explicit **timeline overlaps** permitted at M2/M3?
13. **Supersession topology** — one non-superseded head per `(plan_id, use)`, non-adjacent `supersedes`,
    distinct `derived_from`?
14. May synthetic fixtures contain **editorial decisions by synthetic human principals**, and does the
    fixture attestation kind bar them from real authority?
15. Human `MODIFY` trim — arbitrary requested range, or select among refinement-enumerated boundaries?
16. Is the **structural substitution** for the `edit_qc_status` insufficiencies acceptable, or is a
    shared-contract change wanted?
17. How is **technical-vs-editorial QC scope** expressed without editing the immutable §3?
18. Should the owner durably record that **Gate 3 is M4-capped** under current authorization, so no future
    session re-litigates it?
19. **Heavy-lease evidence** — who holds the single lease during M3, and in what artifact is
    acquire/release recorded so concurrency ≤ 1 is *observable* rather than asserted?
20. Confirm **`AUDIO_OBSERVED` coverage stays `NOT_OBSERVED`** for this frontier rather than approximated.
21. Confirm the **policy boundary**: synthetic fixtures are outside §5 source-media policy, and ingress
    never doubles as authorization.
22. Confirm the **minimum scope**: human-originated windows with no candidate are outside the chain.

**Additional decisions surfaced by the independent review (all were missing from the earlier revision):**

23. **Approve or reject the Gate-3-local emission/consumption rules** (§7.1). *Corrected scope:* these are
    **no longer** a global producer→class admissibility matrix — that was withdrawn because record validity
    is a shared-contract property and `COORDINATOR_STATE.md` forbids Gate 3 altering shared contracts
    unilaterally. The rules now constrain only what Gate 3 **emits** and what Gate 3 will **consume** for a
    binding, status projection, or `PASS`. Until approved, no implementer may treat them as a rule. If a
    global validity rule is wanted, it must be routed as a **contract-owner change request**, not as an M3
    criterion.
24. **`MATCHED` determinism and its representation.** `MATCHED` and `MEASURED` now carry `method_kind`
    (`deterministic | model_scored | human_judged`) and `replay_availability`. Confirm the token set, and
    confirm that a **non-deterministic** `MATCHED` may exist as valid canonical relation evidence while being
    **barred from any status projection or `PASS`** (§7.1 item 1). Note the token is **self-declared** like
    every producer claim, so the enforcement limit must be accepted or a stronger mechanism specified.
25. **Decider blindness.** Must the human editorial decider be **blind** to provider rank, model score, and
    candidate ordering? No blind-presentation rule exists; rank/score could shape which options the decider
    sees even though they cannot be assigned into `evidence_class`. (§7.1 item 3 residual.)
26. **Attestation mechanism.** The `attestation_ref` / `SYNTHETIC_FIXTURE` bar that is supposed to prevent a
    synthetic human principal from producing `REVIEWED` **is never specified anywhere in the design**. Must
    synthetic fixtures contain human-principal decisions at all, and what is the representation and
    enforcement point? (§5.1/§5.2 residual leakage path.)
27. **Self-declared adapter probes.** Probe measurements are declared by the adapter itself; independent
    replay by a *different* deterministic tool is required by §7.1 item 5 but enforced by no field. Is a
    second tool mandatory, and if so which class does its result carry?
28. **`origin_description` scope.** What exactly may occupy `origin_description`, and does adding a §4-profile
    field constitute extension of a conceptual envelope or an epoch change? (§2.1.)
29. **Grandfathering.** What happens to assertions created before the Gate-3-local emission/consumption
    rules take effect? Does
    `evidence_class` immutability block reclassifying pre-existing wrong-class records?
30. **Gate-3-local retention/tombstone.** L1–L4 records have no retention, availability, or tombstone rule,
    although canonical §1/§6 require one for derived artifacts.
31. **Heavy-exec budget ceiling.** §14.2 item 19 asks *who* holds the lease; it does not state the
    owner-approved cost/time bound.
32. **Verifier extension.** May the Gate-3 verifier extend the Gate-0 verifier, or must it be a separate
    entry point? (Extending it carries a Gate-0 non-regression hard-fail risk.)
33. **Ingress was never adversarially reviewed.** The candidate-ingress boundary is **chain link 1** — the
    link that decides what may enter the chain at all. It was designed by one lane and reviewed by nobody.
    Should a dedicated adversarial review of the ingress rules be required before design approval?
34. **Ratify or reject the AGENTS.md #21 model-policy deviation.** Children were spawned although their
    effective model/reasoning was `NOT_VERIFIABLE_FROM_HARNESS_TOOL_SURFACE`, which #21's own remedy says
    should block the spawn. The controller judged the direct authorization for Harness delegation to
    govern. **The owner must confirm this explicitly** or the deviation stands unratified.
35. **Design-doc location.** Written to `docs/gates/gate3/` rather than the brainstorming-conventional
    `docs/superpowers/specs/`, because the latter holds *approved* specs and this document is explicitly
    unapproved. Confirm the location or direct relocation.
36. **Confirm the evidence-preserving ingress model** (§3). *Corrected:* an earlier revision prohibited
    `MEASURED` and `source_pts`/`source_frame` at ingress outright. That was withdrawn as **over-broad and
    evidence-losing**. Ingress now admits an upstream claim **with its class, subject, domain, uncertainty and
    coverage preserved**, and bars it from every binding slot by **provenance** — a binding accepts only an
    interval emitted by a Gate-3 deterministic refinement attempt (§5.1). Confirm this model, and confirm the
    disjointness/precedence rule (reject predicate evaluated before any downgrade) and the withdrawal of
    `degenerate_candidate` (zero-length is now reject-only).
37. **Confirm the ingress independence/ordering/identity/dedupe rules** in §3, as corrected: no corroboration
    by volume **enforced through a derived observation-group key**, not prose; arrival order carries no
    semantics and ties require a declared non-semantic rule; producer identity is an unvalidated
    self-assertion that authorizes nothing and never establishes independence; overlap and duplication are
    carried by the canonical **Match relation** with an explicit determination recorded (including "none
    detected").
38. **Ingress independent review — CLOSED.** The earlier independent ingress review did not return; a fresh
    independent review **was performed** against `efb441935875a6c426c958461c6870abcc1a4aca` under G3-WP1R and
    **did return** (3 blocking, 6 material, 4 non-blocking findings), all adjudicated and remediated
    (ledger §9.7). **No third pass is required.** This item is recorded as satisfied by that review.
39. **Enforcement limit of self-declared determinism.** `method_kind` and `replay_availability` are declared
    by the same self-asserting producer they describe. Accept that limit explicitly, or specify a stronger
    mechanism (e.g. independent re-derivation by a second tool) and say who performs it.
40. **Pre-revision (unresolved-source) record shape.** Confirm the distinct pre-revision shape (occurrence ref
    + `revision_resolution = PENDING`, **no interval**) and the rule that later revision resolution
    **supersedes** it with a new interval-bearing record (§3), since an occurrence id must never occupy a
    `source_revision_id` slot.
41. **Refinement-request envelope.** Confirm that human/policy refinement requests are a **separate
    envelope**, not candidates, so they are not caught by the candidate reject predicate (§3).
42. **Projection selection policy and tie-break.** Canonical §2 requires "a projection states its selection
    policy". Confirm the selection policy for the `edit_qc_status` projection and a declared non-semantic
    tie-break rule for equally valid candidates (§3, §5.2).

### 14.3 Fixture-matrix decisions

1. **Freeze the render profile** (output rate/geometry/codec/container, preview vs final) — pre-Astra §4.4
   requires this before implementation, and `FX-07` has no fixed oracle without it.
2. **Container for the true-VFR fixture** — MKV (clean VFR, fewer edit-list confounds) vs MP4 (realistic
   but edit lists confound the VFR assertion) vs both.
3. **Keep `FX-03` (non-zero origin) mandatory?** Costs almost nothing and §4 names presentation origin,
   but Gate-0 already covers origin normalization at metadata level.
4. **Discontinuity** — folded into `FX-02` vs a dedicated split file if attribution proves ambiguous.
5. **Is the luma marker burn-in legitimate** as a declared test-only transform, or should identity be
   carried by a sidecar channel / property-only round trip?
6. **Speed-change sub-case** — the lanes genuinely disagree: the render/QC lane wants one deliberate speed
   change (it exercises affine-vs-piecewise mapping); the fixture lane leans defer as not required by any
   Gate-3 authority clause. Cost-neutral at plan level.
7. **Audio in the declared deliverable** — declare "no audio" (recommended, keeps audio policy reversible)
   vs requiring an audio fixture and an `AUDIO_OBSERVED`-in-render QC boundary.
8. **Gate-3 fixture location/naming and gate-boundary crossing** — may Gate 3 extend or reuse the Gate-0
   `SyntheticDecoder` seam, or must it define its own?
9. **The §21 tension** — ASTRA §21 lists export/rendering under WHAT NOT TO BUILD YET while §18 says they
   remain Gate-3 choices and the Gate-3 evidence definition requires a renderer/export round trip. The
   reading offered here: a **synthetic test-harness render is in scope**; a production export surface,
   OTIO/Premiere integration, or AI-QC provider is not. This needs explicit confirmation.

### 14.4 Terminology note

The repository's own vocabulary is `NOT_OBSERVED` (availability), explicit `Forbidden:` lists, and
`benchmark_status = NOT_RUN` / `BLOCKED_PREREQUISITE`. The token `NOT_AUTHORIZED` does not appear in any
pre-existing repository authority, contract, state file, or source path (verified: 0 occurrences at the
handoff base `1d3a89b` and on `origin/main`). This proposal uses "not authorized" as descriptive prose
only, does not introduce a new status namespace, and does not promote `NOT_AUTHORIZED` into vocabulary.

---

## 15. Exact files a later approved design/spec would create or modify

**Would be created by an approved design/spec (proposal — none created now):**

- A Gate-3 architecture/design record under `docs/gates/gate3/` (the approved successor to this proposal).
- A Gate-3 implementation specification under `docs/` (mirroring the Gate-0 `implementation-spec-v1.1.md`
  pattern), **only after** design approval.
- Gate-3 schemas (e.g. `schemas/gate3/`) for the candidate-ingress profile, refinement record, editorial
  decision, edit-plan revision, placement, mapping artifact, and QC report.
- Gate-3 fixture recipes + oracle metadata (no binary media) and a synthetic fixture catalog.
- Gate-3 source modules under `src/gate3/` and tests under `tests/gate3/`.
- A Gate-3 verifier and a synthetic implementation receipt (mirroring `scripts/verify-gate0.py` and
  `docs/gate0/implementation-receipt.md`).
- A `docs/agent-runs/<run_id>/` ledger + lane memos for the implementation run.

**Would be modified:**

- `docs/gates/gate3/COORDINATOR_STATE.md` (maturity/frontier update **only** on an explicit human
  promotion decision).

**Explicitly NOT modified by Gate 3:**

- `docs/architecture/CANONICAL_CONTRACTS.md` (immutable epoch binding).
- Canonical `main` (no direct writes).
- Any Gate-0/Gate-1/Gate-2 file, or any shared canonical contract.

---

## 16. Provenance of this proposal

Six separate-context READ-ONLY lanes produced candidate evidence, each independently verified by the
controller before integration:

| Lane | Question | Memo |
| --- | --- | --- |
| A | Temporal model | `lanes/a-temporal-model.md` |
| B | Synthetic fixture matrix | `lanes/b-fixture-matrix.md` |
| C | Editorial decision / plan / versioning | `lanes/c-editorial-plan-versioning.md` |
| D | Render artifact / QC boundary | `lanes/d-render-qc-boundary.md` |
| F | M2/M3 acceptance criteria | `lanes/f-m2-m3-criteria.md` |
| G | Pre-Astra editing/QC evidence extraction | `lanes/g-pre-astra-evidence.md` |

Lane consensus was **not** treated as verification; the controller re-verified the load-bearing claims
(SHA bindings, contract-blob identity, the maturity-ladder location, the planning-ref definitions, the
Gate-0 prior art, and the baseline verifier state) directly against the repository.
