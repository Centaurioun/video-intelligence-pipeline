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
| Gate-3 maturity | `M1_CONTRACTED` (unchanged; verified, not assumed) |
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

- The shared §4 typed-interval envelope **already contains every slot** Gate-3 source-native refinement
  needs. **No shared-contract change is required** (lane A, verified against blob `c0b665d`).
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
  `ed1e362adbafb90a87ad054f1e0c8e95bf113c99`) is design evidence only and contains **11 conflicts** with
  canonical contracts, including a missing mandatory human editorial gate and a missing
  `AUDIO_OBSERVED` class.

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

**Minimum required candidate fields:** source revision identity (opaque `source_revision_id`, or a
locator/occurrence ref explicitly marked `revision_resolution = UNRESOLVED`); interval (`interval_id`,
explicit `time_domain`, `start`/`end`, `endpoint_semantics`, `time_base_or_rate` where the domain needs it,
`precision`, `producer_attempt_id`); `evidence_class ∈ {VISUALLY_OBSERVED, AUDIO_OBSERVED, MATCHED,
EDITORIAL_INFERENCE}`; producer kind + invocation ref + resolved model/tool/config + raw-response ref;
`uncertainty` (known value or explicit unknown); `input_coverage` plus the invocation's provider status
(`PARTIAL` preserved); `assertion_id`, `assertion_status`, provenance refs.

**Hard reject** (recorded as an output, never an absent row): identity replaced by a path / provider video
ID / display title; missing or degenerate interval (`start ≥ end`, negative, absent endpoint semantics); a
time domain outside the canonical set; missing producer/invocation ref; `MEASURED` (or
`source_pts`/`source_frame`) from a non-deterministic producer — a §4 class violation; `NOT_OBSERVED`
offered as a class; coverage omitted while the invocation was `PARTIAL`; **any field asserting policy
authorization — a candidate never authorizes reading source media.**

**Downgrade** (admit + record, never silent): model-declared `source_pts`/`source_frame` →
`semantic_seconds` with `precision = semantic-window`, original claim retained verbatim as provenance;
declared exactness without a recorded deterministic method → `semantic-window`; zero-length interval →
`degenerate_candidate`; provider rank/score used as order/precision/status → invocation-scoped provenance;
unresolved revision → admitted, refinement later `BLOCKED`; omitted uncertainty → explicit unknown (never
default 0).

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

### 4.4 The seventeen ways this could lie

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

- A candidate interval **cannot be constructed** in `source_pts`/`source_frame` at all (domain/producer
  typing). Binding slots (plan pins, `L4.source_interval_ref`, `L2.accepted_refined_sub_interval_ref`)
  are typed **refined-only**; candidate ids may appear only in explanation/trace slots no consumer reads.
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

### 7.1 The structural anti-promotion mechanism (the key design contribution)

A model or QC confidence score can never become `MEASURED` evidence because the mechanism is structural,
not policy prose:

1. **Producer-type admissibility gate.** Canonical §2 fixes `producer ∈ {human, deterministic_tool, model,
   comparison_method}`. An admissibility matrix binds class to producer: only `deterministic_tool` may set
   `MEASURED`; only `comparison_method` may set `MATCHED`; `model`/`human` may set only the three
   observed/inferred classes. A violating record is **invalid at record validation**.
2. **Derivation requirement.** `MEASURED` additionally requires named tool + command/config digest + input
   artifact digest + the named byte/stream + a recomputable formula. A confidence score **has no such chain
   and cannot fill the shape.**
3. **Separate field.** Confidence lives in `model_confidence`, outside the `evidence_class` enum; **no
   assignment path** maps a score into a class.
4. **Immutability/supersession.** `evidence_class` is fixed at creation; reclassification is a new
   assertion whose producer must itself be admissible, so review acceptance can never promote in place.
5. **Replay.** `MEASURED` must be independently recomputable from the named inputs by a different
   deterministic tool.

### 7.2 Technical vs editorial QC

**Technical QC** (deterministic, replayable from named bytes/stream + tool identity + config digest) emits
`MEASURED` and genuine `MATCHED` relations, and is **the only layer synthetic verification can
self-certify**. **Editorial QC** emits `EDITORIAL_INFERENCE` (may cite observed grounding, never
`MEASURED`) and is a **definitional exclusion** from synthetic self-certification, not a scheduling gap.

The Gate-3 QC report carries an explicit `qc_scope = technical | editorial` (Gate-3-local), and a `PASS` is
meaningful only read with its scope. Because AI QC, ASR, subject detection, and caption engines are
prohibited in this gate, all `VISUALLY_OBSERVED` / `AUDIO_OBSERVED` / `EDITORIAL_INFERENCE` QC rows remain
`NOT_OBSERVED` for this frontier.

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

Key discriminating assertion (the heart of the suite): on `FX-02`, `frame_index(1.200 s)` computed as
`round(t × r_frame_rate)` yields frame **30**, while lookup on the enumerated presentation PTS list yields
the correct frame **4** (PTS 0.280 s). A fixture where the naive and correct methods agree does **not**
satisfy M3 — it is an inadequate fixture, not a passed test.

**Mandatory/optional split is CONDITIONAL on the §9 substrate fork:** under the recommended reading
(real named bytes required) all 7 are mandatory; under the Gate-0 metadata-only precedent only `FX-06` and
`FX-07` are, and ASTRA §22's VFR fixtures / edit round trips stay `NOT_OBSERVED` in the only sense that
matters. **The metadata-only branch is not recommended.**

**Cost and lease:** ≈0.3–1.5 MB disk, **≤ ~30 s serial CPU**, **one lease window**, no batching, nothing
committed. Execution is a single serial generation pass, then a serial measurement pass, then the
round-trip render — all under one lease holder. `FX-06` is lease-free (pure JSON validation). x264 bits are
**not** expected reproducible across versions, so per-run byte digests are recorded as **observations**,
not oracles; the durable oracle is **property**-based plus a `declared_determinism_scope`.

**Deferred with reasons** (not over-provisioned): negative-origin media (Gate-0 metadata covers
normalization), a remux-only revision pair (`FX-04` already falsifies), a standalone discontinuity and a
standalone B-frame file (both folded into `FX-02` at zero marginal cost), audio fixtures
(`AUDIO_OBSERVED` stays `NOT_OBSERVED`), transition/overlap (unfrozen), preview-vs-final status (not a
timing lie), and a standalone speed-change case (a genuine lane disagreement — see §14.3).

---

## 9. M2 and M3 acceptance criteria

**Grounding.** A semantic one-line definition of the ladder exists **only** on two unmerged DRAFT planning
refs (`origin/planning/continuous-parallelism-v1` @ `911045d`, `planning/superpowers-orchestration-v2` @
`fd72fe2`), together with a Gate-3 packet catalog `G3-00`–`G3-60`. Neither ref is an ancestor of
`origin/main`, and both self-declare as planning-only. The criteria below adopt those one-line semantics
and are otherwise **`PROPOSED_DESIGN` requiring explicit human approval**.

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
fixture's declared pattern with a co-emitted, digest-bound mapping artifact; **structural** evidence-class
separation (only `deterministic_tool` may emit `MEASURED`; only `comparison_method` may emit `MATCHED`;
`model_confidence` outside the class enum; `evidence_class` immutable); reproducibility from recorded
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

**Option 1**, with the temporal-primitive ownership question (`a`/`b`/`c` above) surfaced as the
top-priority human decision. Rationale: it is the only option that actually demonstrates the canonical
`MEASURED` requirement ("deterministic measurement/calculation against named bytes/stream with
derivation"), it keeps the renderer and provider reversible, it satisfies M3's "actual synthetic
deterministic verification" requirement honestly, and it does not commit the repository to FFmpeg, OTIO,
Premiere, MoviePy, or any provider.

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
