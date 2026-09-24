# ROOT G — REAL-SOURCE EDITORIAL CONTRACT CLOSURE — DESIGN-ONLY REPORT

```
STATUS=DESIGN_READY_FOR_OWNER_REVIEW
ROOT_G_BASE_VERIFIED=YES  (d3b477db97541d7cd2775e7c42381eb4875de519; == origin/execution/.../real-source-editorial-contract-closure, worktree clean)
TARGET_BLOBS_VERIFIED=YES (both target blobs expected == observed on Root G == observed on frozen Root D; no staleness)
ARCHITECTURE_CLASSIFICATION=BOUNDED
```

Pinned authority verified before analysis (all read-only):

| Artifact | Expected | Observed | Result |
|---|---|---|---|
| Root G HEAD / worktree | `d3b477db…` | `d3b477db…` at `.worktrees/…/real-source-editorial-contract-closure`, `status` clean | ✅ |
| Admin remote head | `a777898…)` | `a7778985…` == `origin/…/bootstrap` | ✅ |
| `task-packet.json` blob | `e8234c41…` | `e8234c41…` | ✅ |
| `root-expansion-authorization-20260925-v2.json` blob | `ce93a736…` | `ce93a736…` | ✅ |
| `real_source_service.py` | `7840268a…` | G `7840268a…` · D `7840268a…` | ✅ byte-identical |
| `real_plan.py` | `02a5798d…` | G `02a5798d…` · D `02a5798d…` | ✅ byte-identical |
| Root D frozen head | `332bce40…` | `332bce40…` == origin | ✅ |

`IMPLEMENTATION_AUTHORIZED=false`, `DESIGN_PHASE_AUTHORIZED=true` — honored. Nothing was written, no product code, no test, no spec, no plan, no media execution.

**Defect provenance (verified, not owner shorthand):** both identifiers are *already recorded repository Problem records*, not novel shorthand — Root D `state.json:59` and `:66` (`"status": "OPEN_CONTRACT_BOUNDARY"`), with produced-contract-delta entries at `:96-106` and `:107-115`, and both also in `handoff.json:35-38` (`contract_deltas`) and `:42-46` (`open_problem_ids`).

---

## Scope reality check (what the code actually does)

**D-PROV-1** — `src/vip_fvs/real_source_service.py`
- `_observed_pts` (`:139-177`) accumulates `pts_ticks`, frame fields `("best_effort_timestamp","pts","pkt_pts")` (`:174`) and packet field `("pts",)` into **one** `values` list and returns one `sorted({…})` set (`:176`). No frame/packet role separation, no provenance tag, duplicates silently collapsed, empty set returns `()` with no refusal.
- `_source_pts_interval` (`:180-188`) accepts the hit tick by **membership in that merged set** and takes `following[0]` as the upper endpoint. A **packet-only** tick is therefore admitted as a source edit boundary.
- That is not hypothetical: `tests/vip_fvs/unit/test_real_source_service.py:85-102` asserts `_observed_pts(probe) == (40, 80, 120)` where `120` exists **only** as `{"stream_index": 0, "pts": "120"}` in `packets` (`:98`). The current suite *encodes packet-PTS-as-boundary as intended behaviour*.
- Timebase: probe publishes `probe.timebase_num/den` (`:242`, `:287`, `:300`) — all writes, zero comparisons. `refinement_adapter.py:55-56` takes its timebase from the **retrieval hit**, defaulting to `1/1`. Gate-3's real authority is a *different* quantity: `PtsTable(TimeBase(1, measured["media_timescale"]), pts_ticks)` (`refinement_adapter.py:151-154`), i.e. the ISO-BMFF `mdhd` track timescale (`gate3/container.py:166,183`), which appears inside the record only at `validation_results[…].binding.media_timescale` (`gate3/refinement.py:460-463`).
- Therefore `real_plan.py:189` (`record["time_base"] != summary["timebase"]`) compares the probe's stream `time_base` against the *service's own republication* of it (`real_source_service.py:213-214`) — **circular**. No code path ever compares the probe timebase with the measured container media timescale. A tick value can mean two different instants and still pass every check.
- Latent vs live: a packet-only tick only survives if it also happens to equal a container presentation tick; otherwise Gate-3 refuses with `ENDPOINT_NOT_A_PTS_MEMBER` (`gate3/refinement.py:420`). So the *authority* defect is live (silent equivalence between two tick domains), while the *interval* defect is latent-but-unclosed — and the current test actively asserts the equivalence, which is why it must be closed by design, not by observation.

**D-REALPLAN-1** — `src/vip_fvs/real_plan.py`
- `to_gate3_editorial_decision` (`:140-147`) projects `p["target_plan_revision"]` into `decided_on_revision`; `build_real_edit_plan` (`:194-239`) then accepts an independent `plan_revision` and passes it to `_construct_real_plan` (`:150-159`). **No comparison exists**, exactly as Root D recorded (`state.json:111`).
- Gate-3 admits `1 <= decided_on_revision <= plan_revision` (`gate3/plan.py:94`) — deliberately a *lower* bound, so the task packet's observation is confirmed and, importantly, **is not itself the defect**: the loose bound is correct for carried-forward decisions. The defect is that `real_plan` never supplies the missing half of the constraint and never supplies revision lineage.
- `EditPlanRevision` already supports lineage: `supersedes` (digest, `:69-70`), `derived_from_refs`, `prior_revision`, and the helper `new_revision(prev, …)` (`:170`) which sets `supersedes=prev.digest`, `derived_from_refs=[prev.digest]`, `prior_revision=prev`, reuses `prev.plan_id` and `prev.plan_revision+1`, and inherits `plan_scope`/`pinned_evidence_digests`.
- `new_revision` is **used nowhere in `src/`** and by no test. The helper exists only as unused latent machinery.
- `cli.py:126` exposes `--plan-revision` with `default=1`, and `:235` forwards it verbatim. A caller can therefore claim revision *N* with no history at all — an orphan revision.

---

## G_Q1_RECOMMENDATION

**Both, with exact equality as the floor and lineage as the requirement above revision 1.** The narrowest design that preserves attributable revision history:

1. **Always required (closes the recorded defect literally):** `decision.payload["target_plan_revision"] == plan_revision`, else refuse. This is the missing counterpart to Gate-3's bound; it alone rejects *stale future-target* and *over-claimed revision* cases. Without it, `target=1, plan_revision=1` and `target=7, plan_revision=7` are indistinguishable from `target=3, plan_revision=7`.
2. **`plan_revision == 1`:** additionally require `prior_plan is None` (no fabricated lineage on a first revision).
3. **`plan_revision > 1`:** require a caller-supplied sealed prior revision, and construct via Gate-3's existing `new_revision(prev, …)` so that `supersedes`, `prior_revision`, `derived_from_refs`, `plan_id` continuity and `rev = prev.rev + 1` are enforced by Gate-3's own constructor rather than by a re-implementation. Require `prior_plan.plan_revision == plan_revision - 1` and `prior_plan.plan_id == plan_id` explicitly as well, so the refusal is named rather than borrowed.
4. **A decision whose `target_plan_revision` is `1` may still legally authorize a revision-2 plan** — that is a carried-forward decision, permitted by `gate3/plan.py:94`, and the lineage now makes it attributable. This is deliberate, not an oversight.
5. `policy_decision_ref` stays `None` (unchanged): `new_revision` forwards whatever it is given, and Gate-3's `export_eligible` (`gate3/plan.py:152-160`) remains `False` for all of these plans — no authority is created by this change.

### G_Q1_REJECTED_ALTERNATIVES
- **A — equality only, no prior object.** Rejected: leaves orphan/history-free `plan_revision > 1` constructible via `cli.py:126`, contradicts "Corrections supersede rather than overwrite" (`CANONICAL_CONTRACTS.md:32`) and "Each transition preserves prior evidence" (`ASTRA_ARCHITECTURE_DECISION_PACKAGE.md:220`). It fixes the letter of `state.json:111` and not the attributable-history intent of `handoff.json`/`REG` D05/D08.
- **Require lineage instead of equality** (i.e. accept a chain whose terminal `decided_on_revision` differs from `plan_revision`). Rejected: drops the only check that binds the human decision to the revision being built; strictly weaker.
- **Force every REAL plan to `plan_revision == 1`.** Rejected as scope inflation: it would delete a Gate-3 capability (`new_revision`) that exists for exactly this purpose, and it silently narrows an existing public parameter.
- **Re-implement the chain inside `real_plan.py`** instead of calling `new_revision`. Rejected: creates a second chain implementation that can drift from `gate3/plan.py:54-108`; the repository's own rule is one authority per predicate.
- **Add `prior_plan_digest` to the human decision payload.** Rejected outright — see Cycle 4/contract deltas; it requires a closed-schema change and a `_PAYLOAD_FIELDS` change in `human_decision.py`, both outside Root G.

### G_Q1_RECONSIDERATION_TRIGGERS
- Owner decides human decisions *must* name the plan identity (not just a revision integer), implying a payload/schema change → reclassifies.
- Owner decides revision numbers may be arbitrary/monotonic but non-consecutive (e.g. revision 5 directly from 3) → reopens the `prev.rev + 1` requirement.
- A real multi-revision producer appears that cannot supply the sealed prior plan at call time (e.g. out-of-process plan store) → reopens whether prior is a path, a digest, or an artifact reference.
- Any consumer requires `decided_on_revision == plan_revision` *strictly* (no carried-forward decisions) → tightens rule 4.

---

## G_Q2_RECOMMENDATION

**C — both A and B**, expressed as one fail-closed design with four clauses.

**(B) Frame-presentation-only endpoint authority, packets demoted to corroboration.**
- Define one authoritative set: ticks derived from **frame records of the selected stream** (the fields the current code already reads: `best_effort_timestamp` with `pts`/`pkt_pts` as explicit presentation aliases). `pts_ticks` is *conditionally* admitted: only when its own object declares the selected stream index **and** the payload carries no `frames` list (injected-contract compatibility, matching existing provenance discipline).
- The interval selector uses that set **only**: hit membership and `following[0]` are computed over frame ticks. A tick observed solely in `packets` is no longer a valid hit and no longer a valid upper endpoint.
- Packet PTS retains exactly three legitimate, non-authoritative roles, each recorded as such: (i) corroboration when a tick is *also* frame-observed; (ii) decode-order/DTS-dependent evidence, which Gate-3 already owns (`has_b_frames`, `pts_equals_dts`, `dts_ticks`); (iii) container-tail derivation, which Gate-3 restricts to `TAIL_REQUIRES_MEASURED_CONTAINER` (`gate3/refinement.py:423`) and marks `DERIVED_NOT_OBSERVED` (`gate3/temporal.py:46`).
- No new refusal code is needed for the common path: a packet-only tick simply fails `SOURCE_PTS_NOT_OBSERVED`. Add one explicit, distinct refusal for the empty-authority case so "no frames observed" is not indistinguishable from "hit tick absent" (currently both yield `SOURCE_PTS_NOT_OBSERVED`).

**(A) Measured timebase equality against the *measured* container timescale, not the republication.**
- Cross-check `probe.time_base == (1, media_timescale)` where `media_timescale` is the container-measured track timescale — obtained by re-measuring the source through Gate-3's own `parse_iso_bmff_timing` in Root G (independent of the refinement record), with the record's `validation_results[…].binding.media_timescale` used as the post-refinement agreement check. Note the two readings are genuinely independent measurements: the probe reads `ffprobe -show_streams`' `time_base` (a **write-only** `_timebase` parse, `real_source_probe.py:188`), while Gate-3 reads `mdhd` timescale straight from the bytes (`gate3/container.py:166,183`).
- Refuse on mismatch. This is the clause that closes the *live* half of D-PROV-1, and it is not redundant with Gate-3: Gate-3's `PtsTable` binds ticks to the measured timescale *internally*, but nothing ever compares that timescale to the one whose ticks the service supplied. A mismatch produces an interval whose `offset_ticks = -start` (`real_plan.py:226-228`) is in the wrong unit — structurally valid, semantically wrong.

**Why not a narrower D.** The one candidate narrower reading is "only fix B; A is unreachable because Gate-3 re-measures anyway." It fails its own falsification: `real_plan.py:189` compares `record["time_base"]` to `summary["timebase"]`, and `summary["timebase"]` is written from `tb = {"num": probe.timebase_num, …}` (`real_source_service.py:242`) — so the *only* equality that exists is self-referential, and the measured quantity never enters the check. Option D survives only if the owner rules the probe's stream timebase authoritative and Gate-3's `mdhd` timescale merely descriptive, which would contradict `RealSourceProbeBinding.time_base` being the value Gate-3 ticks are compared against downstream.

### G_Q2_REJECTED_ALTERNATIVES
- **Packet+frame corroboration with separate roles but packet still endpoint-eligible.** Rejected: keeps a decode-order quantity as presentation authority; no contract text supports the equivalence, and `AGENTS.md:7`/`REG` D11 forbid promoting a non-presentation coordinate into an exact boundary.
- **Frame-only (B) without (A).** Rejected: closes the interval defect, leaves the measured-timebase defect (the live half) open; the two tick domains can still silently disagree.
- **Snap the hit tick to `first_at_or_after` on the authoritative table** (`gate3/pts.py:15`). Rejected as the *primary* mechanism: it converts an unobserved requested boundary into a silently different boundary, which is silent resolution rather than fail-closed refusal. Viable only as a separately owner-authorized edit-intent feature, which is not what is being closed here.
- **Derive the authoritative set from `parse_iso_bmff_timing` alone and treat ffprobe frames as corroboration.** Not rejected on correctness but deferred: it privileges one measurement path and makes the probe's own requested presentation data decorative; recorded as an owner-visible alternative with its trigger.
- **Keep the union and merely tag provenance.** Rejected: a tag that nothing consumes does not change endpoint authority.

### G_Q2_RECONSIDERATION_TRIGGERS
- Owner rules that the ffprobe stream timebase is *not* the same quantity as the `mdhd` timescale for the admitted container set (e.g. TS/MKV admission is desired) → A collapses to a container-admission decision.
- Non-ISO-BMFF sources must be admitted (today `parse_iso_bmff_timing` raises `"moov missing"`, `gate3/container.py:157`, so refinement already fails closed for them) → this becomes a container-scope question, not a temporal question.
- Frame-record retention proves unreliable for some admitted codec/container (e.g. `-show_frames` returns zero records for a valid file) → reopens whether a reasoned high-water fallback exists; current default is refusal.
- Owner decides duplicate presentation PTS must be refused rather than retained → touches the set-collapse clause and interacts with `PtsTable.ordinals_of`/`is_ambiguous` (`gate3/pts.py:21-28`).
- Owner decides tail intervals must be admissible through the real-source path (today the service always takes `following[0]`, never the stream tail) → reopens whether `end_is_stream_tail` ever occurs here.

---

## G_Q3_RECOMMENDATION

**YES — an explicit, exact-path owner amendment is required before any Root-G write.**

The design-observable facts differ from the packet's summary, and the difference matters:

- The task packet and the authority record both describe Root D as declaring `tests/vip_fvs/**` as an exclusive write domain, and record `KNOWN_PATH_OWNERSHIP_CONFLICT_RECORDED` with reconciliation deferred.
- Inspected at Root D's frozen head, the **only** exclusive test-file claims in the durable record are four exact paths stated inline in lane files: `tests/vip_fvs/unit/test_human_decision.py` (`LANE-D13.json:5-6`), `tests/vip_fvs/unit/test_editorial_plan.py` (`LANE-D14.json:4-7`), `tests/vip_fvs/unit/test_human_decision_schema.py` (`LANE-D16.json:5-6`), `tests/vip_fvs/unit/test_editorial_plan_revision.py` (`LANE-D17.json:5-6`). No `writer_disjointness`/`write_paths`/`allowed_write_paths`/`exclusive_write_domain` key exists in either worktree, and no Root-D task-packet file exists.
- The three files the closure actually touches — `unit/test_real_source_service.py`, `unit/test_real_source_probe.py`, `unit/test_real_plan.py` — are **not claimed by any Root-D lane** and not claimed by Root G.
- Separately, the *contract documents themselves* (`AGENTS.md`, `docs/INDEX.md`, `CANONICAL_CONTRACTS.md`, `ASTRA_DECISION_REGISTER.md`, `GATE_0_EXPERIMENT_CONTRACT.md`, `ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`) contain **zero** statements about `tests/vip_fvs/**` ownership or "Root D". The only binding rule is procedural: exclusive path set per writer, no two concurrent writers on one path (`AGENTS.md:80-81`, rule 43 at `AGENTS.md:113`).

I do **not** reinterpret the recorded conflict away. It is real at the task/portfolio-metadata level and unrecorded at the code level. The minimal amendment must therefore:

1. Grant Root G exactly `tests/vip_fvs/unit/test_real_source_temporal_authority.py` and `tests/vip_fvs/unit/test_real_plan_revision_binding.py`.
2. Additionally and separately **adjudicate the three pre-existing, unclaimed files** the closure either must not edit or must edit:
   - `unit/test_real_source_service.py:85-102` asserts the *contradicted* semantics (packet tick `120` in the observed tuple). The recommended design can keep `_observed_pts` (union semantics) intact so this assertion still passes, with the corrected authority living in a new frame-authority helper. If the owner prefers one honest helper, this file must be edited and needs an explicit grant.
   - `unit/test_real_plan.py` and `adversarial/test_real_plan_authority.py` pass `plan_revision=1` exclusively, so the strengthened rules do not break them. No grant needed under the recommended design.
3. State whether the amendment supersedes, narrows, or merely annotates Root D's broad `tests/vip_fvs/**` declaration — this turn cannot decide that; it is a governance act.
4. Record the amendment in a durable, reviewable carrier. Root G's `.orchestration/**` contains exactly one unrelated maintenance file, and portfolio metadata lives on the pinned bootstrap branch (`a7778985…`, `a3d…`) — so the carrier choice (bootstrap-branch addition vs. Root-G-local record) is itself an owner decision, not something to infer.

**Fallback if no amendment is granted:** the two new test paths must not be created, and acceptance coverage degrades to no new behavioural tests — which is not acceptable for a fail-closed contract change. Hence the amendment is a hard prerequisite, not a nicety.

```
OWNERSHIP_AMENDMENT_REQUIRED=YES
```

---

## PROPOSED_FUTURE_WRITE_DOMAIN

Reserved product surfaces (already reserved in the task packet; **no write authority granted by this design**):

- `src/vip_fvs/real_source_service.py` — frame-authority extraction/separation; measured-timebase equality check; distinct empty-authority refusal; post-refinement timebase agreement check; corrective comment replacing the packet-equivalence claim.
- `src/vip_fvs/real_plan.py` — exact `target_plan_revision == plan_revision` assertion; `prior_plan` keyword-only parameter; `prior_plan is None` guard at revision 1; revision > 1 construction routed through Gate-3's `new_revision`; named refusals; `load_real_plan` lineage self-consistency (`supersedes`/`derived_from_refs` vs `plan_revision`).

New test surfaces (pending the amendment):

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

Conditionally in-domain, owner-visible, **previously unlisted**:

- `src/vip_fvs/cli.py` — currently the only production path by which an arbitrary `--plan-revision` reaches `build_real_edit_plan` (`:126`, `:235`). Under the recommended design a revision > 1 becomes unsatisfiable from the CLI unless a prior-plan input is added. Either this file is included in the write domain, or the CLI must fail closed with a named refusal for `--plan-revision > 1` until a lineage input exists. **Recommend the latter** (no new CLI surface) unless the owner wants the lineage input now.

**Explicitly not writable, and not needed by this design:** `src/vip_fvs/editorial_plan.py`, `src/vip_fvs/human_decision.py`, `schemas/vip_fvs/human_decision.json`, `src/gate3/**`, Root D's four owned test files, any Gate-0/1/2 path.

**Read-only dependencies this design consumes without modifying:** `gate3.plan.new_revision`, `gate3.plan.EditPlanRevision` (incl. `supersedes`/`prior_revision`/`derived_from_refs`), `gate3.pts.PtsTable`, `gate3.container.parse_iso_bmff_timing`, `gate3.refinement.refine`/`is_binding_eligible`, `gate3.authority.assert_evidence_digest`.

---

## PROPOSED_ACCEPTANCE_INVARIANTS

Behavioural requirements for the two future test files. Stated as required outcomes, not as written tests.

**Group T — real-source temporal authority**
- **T1** A tick observed only in `packets` for the selected stream is never returned as either endpoint of the admitted source-PTS interval; the call refusing is the accepted outcome.
- **T2** A tick observed in `frames` by `best_effort_timestamp` is admitted as start, and the upper endpoint is the least *frame*-observed tick strictly greater than it.
- **T3** A packet tick that coincides with a frame-observed tick does not change either endpoint (corroboration changes nothing).
- **T4** The interval's timebase equals the independently re-measured container media timescale; a probe declaring a different stream `time_base` than the measured `mdhd` timescale is refused.
- **T5** Post-refinement, `start_ticks`/`end_ticks` must still equal the frame-derived endpoints **and** the recorded measured timescale must still agree; disagreement refuses rather than publishes.
- **T6** `stream_index` isolation is preserved: frame/packet records for non-selected streams contribute to nothing.
- **T7** Duplicate presentation PTS values are retained, not collapsed — and no new interval is synthesized from the collapse.
- **T8** No frames observed for the selected stream → a distinct, named refusal (not the generic not-observed code), so absence of authority is distinguishable from absence of the hit.
- **T9** No path in the admitted flow computes ticks or seconds from `r_frame_rate`, `avg_frame_rate`, `nb_frames`, duration, or any nominal rate; and no `seconds × FPS` conversion exists (structural assertion over the admitted surface).
- **T10** B-frame/reordered content is handled via presentation-order fields only; decode-order (`dts`) values never enter the authoritative set.

**Group R — decision-to-plan revision binding**
- **R1** `decision.target_plan_revision != plan_revision` → named refusal.
- **R2** `plan_revision == 1` with an exact match → succeeds, and the produced plan has no `supersedes`, empty `derived_from_refs`, no `prior_revision`.
- **R3** `plan_revision == 1` with any `target_plan_revision > 1` → refused (the stale/over-claimed case Gate-3's loose bound cannot catch alone).
- **R4** `plan_revision > 1` with no prior plan → named refusal; no orphan revision is constructible by any admitted path, including the CLI.
- **R5** `plan_revision > 1` with a prior plan whose revision is not exactly `plan_revision - 1` → refused (skipped revisions).
- **R6** `plan_revision > 1` with a prior plan whose `plan_id` differs → refused; a chain may not cross plan identities.
- **R7** The admitted revision->N plan carries `supersedes == prior.digest`, `prior_revision` set, and `derived_from_refs == [prior.digest]`, i.e. Gate-3's `new_revision` semantics rather than a hand-rolled equivalent.
- **R8** A decision authored for revision 1 may write a revision-2 plan (carried-forward decision), and that plan remains attributable through R7. Explicitly asserted as *permitted*, so the rule is not accidentally tightened later.
- **R9** `pinned_evidence_digests` inheritance and `evidence_digest` binding behave as before; the strengthened rules do not weaken the FR-01/FR-11 authority chain.
- **R10** `save_real_plan` → `load_real_plan` round-trips a revision > 1 plan, and `load_real_plan` refuses a sealed record whose `supersedes`/`derived_from_refs` are inconsistent with its `plan_revision`.
- **R11** No admitted REAL plan produced by this path becomes `export_eligible`; the change creates no production authority (`gate3/plan.py:152-160` unchanged in effect).
- **R12** Existing revision-1 callers (Root D tests, `cli.py` default) remain behaviourally unchanged — no regression in the 4 Root-D-owned editorial test files.

---

## PRODUCED_CONTRACT_DELTA_CANDIDATES

Mapped read-only consumers: `src/vip_fvs/editorial_plan.py`, `src/vip_fvs/human_decision.py`, `schemas/vip_fvs/human_decision.json`, `src/gate3/**`, Root D's existing test files, `cli.py`, Root-D tests, `coordinator.py`.

| # | Surface | Verdict | Reason |
|---|---|---|---|
| CD-1 | `editorial_plan.py` | **NO DELTA** | Root D's synthetic seam (`build_edit_plan`) is a different function; its revision handling is untouched by this design. |
| CD-2 | `human_decision.py` + `schemas/vip_fvs/human_decision.json` | **NO DELTA** | The design deliberately does **not** add plan identity to the decision payload. Its closed `_PAYLOAD_FIELDS` (`:24-30`) and `additionalProperties: false` schema are what make the payload-touching alternative (G_Q1 rejected alt 5) a genuine cross-root delta — which is precisely why it was rejected. |
| CD-3 | `src/gate3/**` | **NO DELTA** | The chain uses the already-present `new_revision` helper; no predicate, bound, or record shape changes. Explicitly *not* proposing a change to `decided_on_revision <= plan_revision` (`gate3/plan.py:94`), which is correct as-is. |
| CD-4 | Root D's four owned test files | **NO DELTA** | All four test surfaces are editorial-plan/human-decision; none asserts real-source PTS or `build_real_edit_plan` revisions. |
| CD-5 | Root D's unowned `unit/test_real_source_service.py:85-102` | **CONDITIONAL DELTA — recommend none** | It asserts the contradicted semantics. The recommended design keeps `_observed_pts` structurally intact so this assertion still passes; the corrected authority lives in a new helper. If the owner prefers a single honest helper, this becomes an in-place edit requiring explicit grant. Recorded, not silently absorbed. |
| CD-6 | `cli.py` `--plan-revision` | **CONDITIONAL DELTA — requires owner choice on disposition** | `cli.py:126/:235` is the only admitted route to a non-default revision. Under the recommended design, `> 1` becomes unsatisfiable without a prior-plan input. Recommended disposition: fail closed with a named refusal, no new CLI surface. Alternative: add a `--prior-plan` input (Root-G surface, but a user-visible interface change). |
| CD-7 | Non-ISO-BMFF source containers | **PRE-EXISTING BOUNDARY — recorded, not produced** | `parse_iso_bmff_timing` raises `"moov missing"` (`gate3/container.py:157`) → refinement raises → service refuses `AUTHORITATIVE_REFINEMENT_FAILED`. Real-source support is therefore already ISO-BMFF-only; this design neither widens nor narrows it. Recorded so the boundary is explicit rather than discovered later. |
| CD-8 | `assertion_digest` includes the raw hit `pts` (`real_source_service.py:134`) | **NO DELTA — observation** | The hit `pts` remains provenance, never interval authority. The design does not repurpose it. |
| CD-9 | `tests/vip_fvs/**` ownership | **GOVERNANCE DELTA — not a code delta** | Cycle-5 finding; requires an owner amendment before implementation (see G_Q3). Recorded as a governance act, not as a silent resolution. |

---

## SIX_CYCLE_SUMMARY

**Cycle 1 — Authority / invariant reconstruction.** Builder: derived the invariants from code and contracts. Critic: separated four tiers, and the separation held. *Implementation convention (not authority):* unioned frame+packet PTS, `sorted(set())`, hit-by-membership, hit-timebase defaulting to `1/1` in the adapter. *Actual frozen authority:* source-native PTS/timebase is the only exact temporal authority; semantic timestamps are never cuts; domains are typed; source-PTS claims must identify stream and timebase; VFR may never derive frames from `seconds × FPS`; only deterministic source-native attempts may emit `source_pts`/`source_frame`; refinement determines technical bounds and a human decision must separately consume the range; `new_revision` exists to make corrections supersede. *Historical Root-D behaviour:* the synthetic editorial seam and its 17-lane frontier. *Owner-supplied shorthand:* **falsified** — `D-PROV-1`/`D-REALPLAN-1` are real recorded Problem records with exact summaries and paths (`state.json:59-69`, `:96-115`), and Root D explicitly deferred them as out-of-write-domain. Refinement: the invariant set used below contains only authority-supported statements, and the packet-equivalence claim finds no textual warrant anywhere in the six contract surfaces.

**Cycle 2 — Temporal-authority options.** Builder: three designs (frame-only endpoints; packet+frame corroboration with separate roles; frame-only **plus** exact measured-timebase cross-check) plus the narrower reading D. Critic: D collapses on inspection — `real_plan.py:189` compares `record["time_base"]` to the service's own `tb` republication, so the measured quantity never enters any check; packet-as-presentation-authority survives no falsifier and no contract quote; however, packet-only ticks are *latent* rather than always-live because Gate-3 refuses `ENDPOINT_NOT_A_PTS_MEMBER` unless the packet tick also happens to be a real presentation tick. VFR, B-frames/reordering, duplicate PTS, stream mismatch, tail uncertainty and no-nominal-FPS all pass cleanly under the chosen design. Refinement: **C**, minimum fail-closed form — frame-only authority plus measured-timescale equality, with packets demoted to corroboration and one new distinct refusal for empty authority.

**Cycle 3 — Plan-revision options.** Builder: (A) equality only; (B) rev-1 free / rev>1 requires explicit prior via Gate-3 `new_revision`; (C) contract-required alternative. Critic: attacked all nine listed cases; dropped the premise that `1 <= decided_on_revision <= plan_revision` is itself a defect (it is the correct bound for carried-forward decisions); confirmed the real defect is the *absent* equality assertion plus the absent lineage; found `new_revision` unused anywhere in `src/`; found the CLI makes orphan revisions reachable. Refinement: **A + B composed** (equality always; `prior_plan is None` at rev 1; `new_revision` chain at rev > 1) — the narrowest design that preserves attributable revision history without touching any Gate-3 predicate or the decision schema.

**Cycle 4 — Contract-compatibility falsification.** Builder mapped every read-only consumer. Critic attempted to prove a change was required in `editorial_plan.py`, `human_decision.py`, the decision schema, `src/gate3/**`, or Root-D tests — **and failed to prove it** in all five cases (CD-1 … CD-4 = no delta). Two conditional deltas were surfaced honestly instead of absorbed: the unowned Root-D test that encodes the contradicted semantics (CD-5, avoidable by design choice), and `cli.py`'s `--plan-revision` route (CD-6, a real disposition choice). One pre-existing boundary (ISO-BMFF-only, CD-7) and one governance delta (CD-9) recorded. Refinement: the design is contained entirely in Root-G-reserved product surfaces, with the CLI handled by refusal rather than by new surface.

**Cycle 5 — Test / ownership design.** Builder: proposed the two new test paths and the T/R invariant groups. Critic: the packet's claim that Root D "declares broad ownership of `tests/vip_fvs/**`" is **not corroborated** in the durable record — only four exact unit files are claimed, inline in lane files, and no contract document mentions `tests/vip_fvs` or "Root D" at all; meanwhile the three files the closure touches are claimed by nobody. The recorded conflict was therefore neither dismissed nor reinterpreted: an exact-path owner amendment remains required, and its scope is now *smaller and more precise* than the packet suggests. Critic additionally found that the new RED test and the existing assertion cannot both hold unless the helper is split — which the design does, making amendment-scope decision 2 a genuine owner choice rather than a convenience. Refinement: **amendment required = YES**, covering the two new paths, plus separate adjudication of `test_real_source_service.py` and the amendment carrier.

**Cycle 6 — Final design composition.** Builder: composed one coherent design (C + A/B composed + bounded write domain + T/R invariants). Critic: Q1 — do both defects belong in one milestone? **Yes**, and not merely by packet fiat: both are decision-to-artifact binding failures where a stale or unqualified input silently becomes authoritative output, both are confined to two reserved sibling surfaces, and both are already recorded as a single `contract_deltas`/`open_problem_ids` pair in one Root-D handoff. They share no code and can be implemented and reverted independently, so no forced coupling is introduced. Q2 — does either question remain *architectural*? Neither remains a *material semantic choice*: G-Q2's answer is forced by `AGENTS.md:7`, `REG` D10/D11 and the source-PTS contract, and G-Q1's answer is forced by the supersession-preservation language once equality is established as the floor. What remains open is **governance and disposition** (ownership amendment, CLI disposition, amendment carrier), which is owner approval, not architecture selection. Q3 — could implementation proceed without shared-surface changes? **Yes**, if and only if the CLI is handled by refusal rather than by a new input, and `_observed_pts` is left structurally intact. Q4 — were rejected options preserved? Yes, nine rejected/conditional alternatives are recorded above with their falsifiers rather than deleted. Q5 — is exact edit-boundary evidence still source-native? Yes: endpoints come from retained presentation ticks of the selected stream in the container-measured timescale, and no path in the design introduces seconds, nominal FPS, or semantic-timestamp promotion. Refinement: classification **BOUNDED**, disposition **DESIGN_READY_FOR_OWNER_REVIEW**.

---

## OPEN_OWNER_DECISIONS

1. **Ownership amendment scope** — grant exactly the two new test paths? And, separately, may Root G edit `tests/vip_fvs/unit/test_real_source_service.py:85-102` (its current assertion contradicts the corrected semantics), or must the contradicted assertion be left in place with the corrected authority in a new helper? **Recommendation: leave `_observed_pts` intact, add a frame-authority helper, edit nothing outside the two new files.**
2. **Amendment carrier** — Root G's `.orchestration/**` holds only an unrelated maintenance file and portfolio metadata lives on the pinned bootstrap branch (`a7778985…`). Where is the amendment durably recorded, and does it narrow, annotate, or supersede Root D's broad `tests/vip_fvs/**` declaration?
3. **CLI disposition** — fail closed with a named refusal for `--plan-revision > 1` (no interface change; **recommended**), or extend `cli.py` with a prior-plan input so revision > 1 remains reachable from the CLI?
4. **`pts_ticks` semantics** — confirm the intended meaning of the injected `probe.ffprobe_json["pts_ticks"]` field (it is not an ffprobe output and is used only by tests/fixtures). The design renders its authority conditional (injected contracts only, no `frames` list); confirm or correct.
5. **Duplicate presentation PTS** — confirm retain-and-do-not-collapse is the intended authority (matches `PtsTable.ordinals_of`/`is_ambiguous`), rather than a refusal.
6. **Non-ISO-BMFF admission** — confirm ISO-BMFF-only real-source temporal support is the accepted boundary for Root G (recorded as pre-existing, CD-7), or whether container-scope expansion is in scope.
7. **Symmetry question** — Root D's `editorial_plan.py:build_edit_plan` exhibits the same absent-equality pattern as `real_plan.py`. It is outside Root G's write domain and was not reported as a defect by Root D. Does the owner want it recorded as a third Problem record for a later root, or deliberately left alone?

---

## NEXT_STEP_AFTER_OWNER_APPROVAL

On explicit owner approval of this design **and** grant of the ownership amendment: authorize Root G's write domain (the two reserved product surfaces, the two new test paths, and the CLI disposition chosen in decision 3), then proceed to a written Root-G spec and implementation plan under a separate authorizing turn — no implementation, no product code, no product tests, and no media execution before that authorization. Until then Root G remains design-only at `d3b477db97541d7cd2775e7c42381eb4875de519`, with no branch, commit, or worktree mutation.

```
No implementation.
No written spec yet.
No implementation plan.
STOP.
```