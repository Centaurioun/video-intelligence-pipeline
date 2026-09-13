# Lane C — Editorial decision / edit plan / versioning (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `c-editorial-plan-versioning`
**Mode:** READ-ONLY (child wrote nothing; memo persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (identical at worktree/HEAD/`origin/main`); authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Disposition:** `INTEGRATED` (evidence accepted into the G3-WP1 synthesis; not a design approval)

## Verdict

A four-record Gate-3-LOCAL set (ingress attempt, editorial decision, edit-plan revision, timeline
placement) over **reused** canonical Assertion/Interval/attempt/artifact records is the minimum that
preserves all five chain links. The split that matters is **declarative (M2) vs executable-synthetic
(M3)**, not fewer-vs-more record types. `M1_CONTRACTED` unchanged; no promotion claimed.

> **Controller note:** this lane reported that `00_PROJECT_CHARTER.md` §4 defines maturity *names only*
> with no criteria. That is true of `main`, but a semantic ladder **does** exist on the unmerged planning
> ref `origin/planning/continuous-parallelism-v1` @ `911045d` — see ledger §3.1. The lane's U1 is
> therefore narrower than stated: definitions exist, criteria are unadopted.

## 1. Generic ingress boundary

Gate-3-local profile on a canonical Stage attempt; consumes only canonical Assertion + Interval terms.

**Minimum required candidate fields:** (1) source revision identity — opaque canonical
`source_revision_id`, or a locator/occurrence ref explicitly marked `revision_resolution=UNRESOLVED`;
(2) interval — `interval_id`, explicit `time_domain` from the canonical set, `start`/`end`,
`endpoint_semantics`, `time_base_or_rate` where the domain needs it, `precision`, `producer_attempt_id`;
(3) `evidence_class ∈ {VISUALLY_OBSERVED, AUDIO_OBSERVED, MATCHED, EDITORIAL_INFERENCE}`; (4) producer
kind + invocation ref + resolved model/tool/config + raw-response reference (canonical Invocation);
(5) `uncertainty` = known value or explicit unknown; (6) `input_coverage` and the producing invocation's
provider status (`PARTIAL` preserved); (7) `assertion_id`, `assertion_status`, provenance refs.
Non-evidence extras (label, tags, rank, score) are retained as **annotation only**.

**Hard reject** (recorded as an output, never an absent row): no revision identity and no honest
`UNRESOLVED` marker (path/provider-video-id/display title used as identity); missing interval,
`start≥end`, negative, or absent endpoint semantics; a time domain outside the canonical set; missing
producer/invocation ref; `MEASURED` from a non-deterministic producer, or `source_pts`/`source_frame`
from a non-deterministic producer (§4 class violation); `NOT_OBSERVED` offered as a class; coverage
omitted while the invocation was `PARTIAL`; any field asserting policy authorization.

**Downgrade** (admit + record, never silent): model/VLM-declared `source_pts`/`source_frame` → re-typed
`semantic_seconds` with `precision=semantic-window`, original claim kept verbatim as provenance;
exactness/precision without a recorded deterministic method → `semantic-window`; zero-length/point
interval → `degenerate_candidate`; provider rank/score used as order/precision/status →
invocation-scoped provenance; unresolved revision → admitted, refinement later `BLOCKED`; omitted
uncertainty → explicit unknown (never default 0).

**Not assumed upstream:** no Gate-0/Gate-1 file, schema, API, transport or artifact shape; no
provider/model/prompt identity; no assumption an adapter exists; no assumption the candidate domain is
seconds or frame-accurate; no assumption bytes were read/probed/hashed/authorized; no exhaustiveness,
dedupe, or cross-provider comparability; `MATCHED` grants no canonicality/exclusion/deletion; provider
failure or `PARTIAL` is not an editorial or technical fact.

## 2. Record set (4 Gate-3-local records; everything else reused canonical)

- **L1 `candidate_ingress`** — a canonical Stage attempt carrying a Gate-3-local disposition:
  attempt id + idempotency key; ingress inputs/config; per-candidate `{candidate_assertion_ref,
  disposition=ADMITTED|DOWNGRADED|REJECTED, reason_codes[], downgrades[]}`; coverage/provider-status
  preserved; not-assumed attestation. Immutability: append-only; re-ingestion is a new attempt.
- **C1 candidate assertion + candidate-domain interval** — canonical records, Gate-3 profile
  `g3.candidate`. Immutability: canonical supersession.
- **C2 refinement attempt + assertion + source-native interval** — canonical records, profile
  `g3.refinement`: `MEASURED`, deterministic producer attempt, `source_revision_id` + `stream_index`,
  method, time_base/rate, `endpoint_semantics`, derivation (how in/out were chosen), input request ref
  (a candidate assertion id or an editorial requested-modification), `refinement_eligibility` outcome.
- **L2 `editorial_decision`** — `decision_id`; `decider_principal` (kind=human) + role/authority +
  `attestation_ref` (kind distinguishes real vs `SYNTHETIC_FIXTURE`); `assisted_by_refs` (provenance
  only); `decision_wall_clock_time` (UTC, its own namespace); `decided_on` = exact
  `refined_source_interval_id` + revision ordinal + `source_revision_id`; `decision_class ∈ {ACCEPT,
  REJECT, MODIFY}` (a value of the decision's `EDITORIAL_INFERENCE` claim, not a status namespace); for
  MODIFY: `accepted_refined_sub_interval_ref` and/or `requested_modification` (a REQUEST, not a
  measurement); `rationale` (required, non-empty); `options_considered[]`; `evidence_considered_refs`;
  `decision_scope`; `supersedes`/`superseded_by`. Immutability: never edited; a change is a new decision.
- **L3 `edit_plan_revision`** — `plan_id` (logical, stable) + `plan_revision` (monotonic) + content
  digest; intent; pinned `source_revision_ids`; pinned refined interval ids; pinned live
  `editorial_decision_ids`; ordered `placement_ids` + placement-set digest; producer attempt (author:
  human editor or deterministic planner) + immutable inputs/config/policy refs; `supersedes` +
  `derived_from_refs`; explanation/trace refs. Immutability: a revision is a new record; N+1 supersedes,
  never mutates; prior revisions stay resolvable.
- **L4 `timeline_placement`** — `placement_id`; `plan_revision_ref`; `source_interval_ref` (MUST be
  source-native, refined); `editorial_decision_ref`; track; `order_index` (total strict order per
  track); `timeline_interval` (`timeline_time`, half-open) + `mapping_artifact_ref`; rate/speed;
  overlap/transition declaration ref or NONE; explanation refs.

The mapping artifact is **not** a new record — it is a canonical §1 Derived artifact whose §4
`mapping_artifact_ref` must resolve to a retained artifact declaring the coordinate transform
(timebase, origin, endpoint semantics, offset/rate), else the placement's timeline claim is invalid.

**Status is NOT a record:** §3 `edit_qc_status` is a rebuildable §6 projection with a declared
derivation rule; nothing can be mutated to advance it.

## 3. Chain enforcement (structural, not prose)

- **candidate → exact boundary:** (i) domain/producer typing means a candidate interval cannot be
  *constructed* in `source_pts`/`source_frame` at all; (ii) binding slots (L3 pinned intervals, L4
  `source_interval_ref`, L2 `accepted_refined_sub_interval_ref`) are typed refined-only, while candidate
  ids appear only in explanation/trace slots no placement/preflight/export consumer reads; (iii) L2 is
  keyed on a refined interval **revision** id, so a decision about a candidate is type-invalid;
  (iv) refinement requires a recorded derivation, so "refinement" cannot be a re-label — numeric equality
  with the candidate is legal, copy-without-derivation is not; (v) `refinement_eligibility` marks
  candidates non-eligible; (vi) review acceptance never promotes a class (§2), so promotion requires a
  new `MEASURED` assertion from a deterministic attempt.
- **refined → edit without a human:** L3 binding cites a live L2 decision whose `decided_on` equals the
  currently bound refined interval revision; a model/tool principal is type-invalid as decider;
  rationale and `options_considered` are required.
- **plan mutation instead of a revision:** append-only identity + mandatory predecessor naming + prior
  revisions retained; placements are immutable and pinned by the revision's placement-set digest, so
  moving a clip is a new placement plus a new plan revision.
- **placement by assumption:** `timeline_time` requires a resolved retained mapping artifact; order is
  explicitly authored; undeclared gap or overlap invalidates the mapping.

## 4. Status mapping onto `edit_qc_status`

| Value | Derivation (carrier scope declared per projection) |
| --- | --- |
| `DRAFT` | plan revision: placement set incomplete, or any binding lacks a refined source-native interval for the pinned revision or a live editorial decision |
| `REFINED` | every binding resolves to a refined source-native interval (MEASURED, deterministic attempt, pinned revision, derivation recorded); **technical only, no editorial claim** |
| `REVIEWED` | every binding has a live human ACCEPT/MODIFY decision whose `decided_on` equals the currently bound refined interval revision |
| `RENDERED` | a render artifact pins this exact plan revision digest + mapping artifact revision + output digest + measured output metadata; scoped to its render profile |
| `PASS` | **QC-scoped** for a named render artifact: declared acceptance rule set satisfied, no blocking MEASURED failure, no required measurement NOT_OBSERVED; never from a score or exit code |
| `REVISE` | QC-scoped: ≥1 blocking issue or a required measurement NOT_OBSERVED; yields a proposal for a NEW plan revision, never an edit |
| `BLOCKED` | refinement impossible (unresolvable revision/hash mismatch/VFR unresolved), missing policy authorization, or unresolved mapping |

Plan-scoped values are `DRAFT`/`REFINED`/`REVIEWED`/`RENDERED`/`BLOCKED`; QC-scoped are
`PASS`/`REVISE`/`BLOCKED`; a plan revision must never carry `PASS`/`REVISE` directly.

**Stated insufficiencies (not silently patched):** I1 no preview/final distinction — carried by the
render artifact's profile label + QC scope; I2 no "awaiting human decision" — `REFINED` plus the ABSENCE
of a decision record serves; I3 no candidate/ingress status — admissions must not borrow the namespace;
I4 no "abandoned/alternative head" — handled by the single-live-head rule; I5 no separate
editorial-approval value — technical QC `PASS` is not editorial approval; I6 `BLOCKED` is overloaded —
record a reason code. The pre-Astra machine (`SOURCE_RESOLVED`, `PLAN_VALIDATED`, `PREVIEW_*`,
`FINAL_RENDERED`, `QC_REPORTED`, `APPROVED`, `ERROR`) is **not** the canonical namespace and must never
be adopted as a parallel one. If a value is genuinely needed, that is a shared-contract change in an
immutable epoch → **escalate, do not extend silently**.

## 5. M2 subset vs M3 subset (proposed)

**M2_SCAFFOLDED:** declarative Gate-3-local contracts for all five links — C1/C2 typing profiles, L1
ingress rejection+downgrade rules, L2, L3 with the supersession rule, L4 with ordering/gap/overlap
rules, mapping-artifact requirement, status-projection rules, plus static hand-authored fixture
instances. **No** executable validator, executed refinement, or render. All five links must be present:
a scaffold that omits a link is exactly where a default collapse gets baked in.

**M3_SYNTHETIC_READY:** M2 + a synthetic source revision with a declared timebase (incl. one VFR-shaped),
a deterministic synthetic refinement producing `source_pts`/`source_frame` intervals with
method+derivation, a fail-closed validator rejecting each trap below, supersession exercised over ≥3
revisions including one non-adjacent revert, status projections recomputed from records, and a receipt.
**Not required** for Gate-3 M3: protected/real media, provider calls, model execution, production
export. Whether a synthetic render artifact + synthetic QC are required is UNRESOLVED #2.

## 6. Traps (score/rank → editorial or measured)

1. confidence → `MEASURED`: fix — confidence lives only in the candidate's uncertainty/invocation
   provenance; precision comes from method.
2. rank → timeline order or overlap winner: fix — `order_index` explicitly authored, never defaulted
   from ingestion order or rank.
3. retrieval rank → source deletion/exclusion: fix — reason codes, never deletion (§2/AGENTS.md #8).
4. QC model score → `PASS`: fix — `PASS` requires a declared acceptance rule set plus non-blocking
   `MEASURED` evidence; scores are `EDITORIAL_INFERENCE` provenance.
5. QC render/sampled-frame timestamp → source cut: fix — `rendered_output`/sampled domains require
   composing the plan's mapping artifact; only `source_pts`/`source_frame` may bind.
6. exit code 0 → status advance: fix — transitions are projections over records naming artifact digest +
   evidence.
7. model "recommends ACCEPT" written as the decision: fix — decider principal kind=human + attestation.
8. fixture/synthetic decision laundered into real authority: fix — attestation kind + plan production
   marker; such a plan can never reach `PASS` or export.
9. preview `PASS` read as final approval: fix — `PASS` scope names the render profile.
10. `REFINED` mis-read as human-approved/exportable: fix — export precondition is `REVIEWED` plus policy.
11. re-refinement after a decision: fix — `decided_on` pins the refined interval **revision**, so a new
    refinement invalidates the binding and demotes the plan revision to `DRAFT`/`BLOCKED` pending
    re-review.
12. superseded decision or superseded plan revision reuse: fix — bindings must cite **live** decisions;
    single non-superseded head per `(plan_id, use)`, else ambiguous heads must be superseded or split
    into distinct `plan_id`s (prevents newest-timestamp-wins).
13. `AUDIO_OBSERVED`/ASR timing used as a cut: fix — audio timing is candidate/relation evidence only.
14. timeline duration copied backward as source duration, or `seconds×FPS` for VFR: fix —
    timebase-scoped arithmetic only.
15. provider `PARTIAL` re-labelled as complete coverage: fix — preserve provider status + coverage
    through to the plan trace.

## 7. Independence / ordering

**Genuinely independent (type- and instance-level):** the five record *types*; L1 instances across
candidates/revisions; L2 decisions on distinct refined intervals; L4 coordinate-system registration vs
any candidate; revisions of different `plan_id`s; QC assertions on different render artifacts.

**Hard-ordered (instance-level DAG):** source revision identity → refinement attempt → C2 refinement
assertion → L2 decision → L3 binding (cites live L2 + refined intervals + L4 mapping revision) → L4
placement consumed → render artifact → QC assertions → `PASS`/`REVISE` projection. L1 precedes
refinement of that candidate; status projections are pure functions of everything above and come last.

## 8. Unresolved — needs human decision

1. Maturity criteria ownership: who defines Gate-3 M2/M3 entrance/exit criteria — a Gate-3-local doc, or
   portfolio-wide? *(Controller note: the semantic ladder exists on an unmerged planning ref; the
   testable criteria remain unadopted.)*
2. Does Gate-3 M3 require a synthetic render artifact + synthetic QC to exercise
   `RENDERED`/`PASS`/`REVISE` and the "temporal round trip / reviewed output evidence" in the Gate-3
   definition?
3. May synthetic fixtures contain editorial decisions by synthetic human principals, and is the fixture
   attestation kind sufficient to bar them from real authority?
4. Human MODIFY trim: arbitrary requested range triggering a new refinement round, or must the human
   select among refinement-enumerated boundaries?
5. Are explicit timeline overlaps permitted at M2/M3, or forbidden until a transition model is chosen?
6. Supersession topology: exactly one non-superseded head per `(plan_id, use)`, separate `plan_id`s for
   alternatives, `supersedes` allowed non-adjacent plus a distinct `derived_from` slot — confirm.
7. Is a Gate-3-local "acceptance rule set" required before `PASS` may be emitted?
8. Is the structural substitution for I1–I6 acceptable, or does the owner want a shared-contract status
   change (immutable epoch → needs separate explicit authorization)?
9. Policy: refinement reads source media, so §5 requires an effective `ALLOW`; confirm synthetic
   fixtures are outside that, and that ingress never doubles as authorization.
10. Minimum scope: human-ORIGINATED windows with no candidate are outside the minimum (the chain starts
    at a candidate) — confirm this boundary.

## 9. What the child could not verify

No Gate-3-local design/contract/maturity-criteria document exists in this worktree; M2/M3 semantics were
inferred by analogy to the Gate-0 receipt (not authority for Gate 3). `edit_qc_status` has no defined
carrier or scope statement beyond "Gate-3 only". Gate-3 `M1_CONTRACTED` is self-declared in
`COORDINATOR_STATE.md` with no independence evidence. `origin/main` freshness `NOT_OBSERVED` relative to
the live remote (no fetch; read-only). Did not read pre-Astra 07 §7/§8/§10 or ASTRA §10–§17 in full. No
implementation, schema, or evaluator exists, so every enforcement claim is a design property, not
observed behavior.
