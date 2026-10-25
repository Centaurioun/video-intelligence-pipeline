# Lane 3 — `A-12` / `IT-6` identifier collision and tail-duration policy authority trace

- Run: `2026-10-25-g3-a12-tail-duration-disposition`
- Lane: `lane-3-authority-trace` (shared task `task-3`)
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/gate3-a12-tail-duration-disposition-20261025`
- Branch: `docs/gate3-a12-tail-duration-disposition-20261025`
- Base: `1cf13a3ff7ad4f9e5af5527fe8d19063a001cec0` (= HEAD at start; MEASURED)
- Mode: documentation-only, read-only Git (`log`/`show`/`blame`); no `src/`/`tests/` writes, no git write commands, no network, no media, no model/provider, no render/export, no Gate promotion.
- Evidence classes: `MEASURED` (executed command/read text), `DERIVED` (composite inference from measured text), `NOT_OBSERVED` (absent/unverified), `EDITORIAL_INFERENCE` (this lane's judgement). This memo grants nothing; it is a request.
- Frozen refusal codes are quoted, never renamed. The `TEMPORAL_AUTHORITY_*` namespace remains PENDING (A-5) and is **not** invented here.

---

## 0. Bottom line

1. **COLLISION_CONFIRMED — documentation defect (MEASURED).** Under the only document that defines it, `A-12` is *consumption-time re-verification of composed evidence (IT-5) + the rule that composition never hands `refine()` a non-member end (Dv-12/Dv-13)* (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:433`; authority matrix `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:34`). Since commit `30a794013` the compound token `A-12/IT-6` has been used for the **tail/duration** question. The tail/duration question's governing identifier is `IT-6 (G-4)` (`design:394`), which has **no §17 A-number**. The dispatch label "A-12 terminal-duration/tail" therefore names the **IT-6** question under the A-12 label. Any disposition must **not silently renumber A-12**; the tail question needs its own deconflicted label (see §1.4).
2. **Policy verdicts (DERIVED from §§2.1–2.2).**
   - **P3 (deferred / unsupported tail): permitted with ZERO new authority.** It is today's behaviour (frozen, test-pinned refusal) plus use of already-owner-approved v2 sealed facts (A′-7 D-2).
   - **P2 (bounded acceptance): only partially pre-authorized.** Bind+seal is already approved (A′-7 D-2/D-5). Admitting a `DERIVED_NOT_OBSERVED` tail endpoint by removing/limiting the unconditional `STREAM_TAIL_NOT_SUPPORTED` requires a **new Owner + Gate-3 contract-owner disposition for IT-6** (authority matrix `:41,:74`; design `:297`, `:394`; S8 §5 records the refusal as deliberate; WBS `:30` lists stream-tail policy as an open frontier).
   - **P1 (strict refusal incl. v1 legacy): NOT permitted by existing authority and contradicts approved text.** It would change v1 binding/verification, contradicting A′-7 D-1/D-3 ("v1 generation/verification intact"; version-pinned, never upgrade/downgrade) and the approved boundary "A v2 `MISMATCH` status is sealed, not automatically refused" (`docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:46`). It also flips a deliberately-GREEN pinned defect test and turns a deliberately-RED strict xfail green, i.e. a v1 contract change needing a **new Owner decision** (and an erratum to A′-7), not a lane decision.
3. **Recommendation (EDITORIAL_INFERENCE):** execute P3 immediately as documentation/label work (zero behaviour change) and request the bounded P2 slice (non-production preview only, §8.7 predicates, v1 evidence refused, no new refusal-code namespace). Keep P1 rejected; see §6 reconsideration triggers.
4. `docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md` contains **no** A-12/IT-6/tail/Gate-3 contract content; it is sub-authority procedural guidance ("This document explains procedures; it grants no task, source-write, signing, lease, admission, operational, or canonical-main authority", `:3-5`) and changes none of these answers (§5).

---

## 1. Identifier collision (documentation defect)

### 1.1 Canonical definitions (MEASURED)

| Identifier | Canonical meaning | Defining text |
|---|---|---|
| **A-12** | Dv-12/Dv-13: approve consumption-time **re-verification of composed evidence** (IT-5) + the explicit rule that **composition never hands `refine()` a non-member end** (so `end_is_stream_tail` is never reached by accident) | `docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:433` |
| **A-12 disposition** | **(b) AUTHORIZED_BY_OWNER_APPROVAL** — re-verify = never promote unverified temporal evidence; non-member-end prohibition follows half-open typed endpoints (S5 §4), no-fabrication (S10 item 7), fail-closed ambiguity (S3 G3.1.6); additive receipt field ⇒ contract-owner acceptance | `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:34` |
| **IT-5** | Receipt additive field + digest re-verification at plan and preview (consumption-time re-verification, Dv-12) | design `:393`; matrix `:40` |
| **IT-6** | **Terminal-interval plumb (G-4):** thread tail facts into the `gate3.refinement` tail path and remove the unconditional `STREAM_TAIL_NOT_SUPPORTED` refusal **only** when tail facts are present and consistent. Write scope `src/vip_fvs/real_preview_verifier.py` + tests; no `gate3` edit in V1 | design `:394` |
| **IT-6 disposition** | **(c) PENDING** — decision (Owner + contract owner): *may a `DERIVED_NOT_OBSERVED` tail extent (`duration_ts - last_pts`, `duration_consistency == "MATCH"`) bound a non-production preview endpoint in V1, and under what label?* | matrix `:41,:74` |
| **G-4** | Documented tail gap: interval end is the first following observed PTS, so the last frame of a stream has no admissible interval; `STREAM_TAIL_NOT_SUPPORTED` refuses it in preview | `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:306` |
| **Dv-8** | `duration_consistency` computed **without** the `elst` origin ⇒ false `MISMATCH`; correct identity `duration_ts == max(pts) + tail_duration_ticks − presentation_origin_ticks`. Fix **folded into A-9/V2** | design `:59`, `:455`; A-9 at design `:430` |

There is **no** document in the tree that cross-walks `A-12` to the tail question (MEASURED: tree-wide reads at base; the dispatch's "~:399 says IT-6 = A-12 in WBS/tests numbering" is **NOT_OBSERVED** — design `:396-399` are the IT-5/IT-6/IT-9 table rows and the cross-lane dependency sentence, with no such statement).

### 1.2 Provenance of the mislabel (MEASURED via read-only `git log -S` / `git show` / `git blame`)

| Commit | Time (2026-10-25) | What it did | Evidence |
|---|---|---|---|
| `d22f5ab89` | 02:45 | Design §17 introduced `A-12 = IT-5 + Dv-13` | `git show`/blame design:433 |
| `91461b69f` | 02:49 | Same definition retained | blame unchanged |
| `b1ace663c` | 07:04 | Authority matrix kept `A-12 = IT-5 + Dv-13 = (b)`, and `IT-6 = (c) PENDING` **without** an A-number | `git show` matrix:34,41 |
| **`30a794013`** (dup `2518f09cc`) | **11:10:43** | **First mislabel:** commit "gate3(test): 12-case temporal evidence matrix, V1-authorized subset" introduced the compound token `A-12/IT-6` for the duration/tail policy; blamed on `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:339,351,379`. `git log -S 'PENDING A-12'` earliest hit = `30a794013` | blame/log |
| `d06bf056a` | 11:11 | A-3 decision-request docs repeat `A-12/IT-6` | log |
| `bdc98a1c3`, `2b8456b17` | 11:19 | Wave-3 independent review repeats the token | log |
| `300c0c2a0` | 12:19 | A′-7 bounded owner decision record repeats it (`:44,:46`) | log/blame |
| `8d4160027` | 12:38 | `src/vip_fvs/source_snapshot.py:762` comment "separately authorized A-12 policy" (tail) | blame |
| `35fd1c7e3` | 13:25 | Handoff `:17` "A-12/IT-6 duration-tail strict-xfail" | log |
| `98be32d15` | 15:58 | WBS `:9,:247` "A-12 terminal-duration policy" / "A-12 tail/duration mismatch xfail" | log |

The mislabel spread **forward from a test comment** into the owner-approved decision record, the live handoff, the WBS and a source comment; it was never imported back into the defining spec, whose A-12 text still means IT-5/Dv-13.

### 1.3 Mapping table — question → governing identifier → wrong-label carriers → required correction

| # | Question | Governing identifier under highest authority | Defining/authorizing text (highest authority) | Documents that use the wrong label | Required correction |
|---|---|---|---|---|---|
| **Q1** | Must composed evidence be re-verified at consumption, and must composition never hand `refine()` a non-member end? (Dv-12/Dv-13) | **A-12** (= IT-5) | design `:433`; matrix `:34` (verdict (b)); C′ plan `docs/superpowers/plans/2026-10-25-g3-cprime-v1-temporal-authority-implementation.md:140` ("A-12 (consumption-time semantics)") | None for the definition, but every unqualified "A-12" in tail contexts (Q2/Q4 rows) makes A-12 citations unsafe; `docs/agent-runs/2026-10-25-g3-it8-it8-provenance-handoff.md` `:142` vs `:241` uses A-12 for *both* questions in one document | **Do not redefine A-12.** Add the crosswalk (§1.4) and quarantine the compound token. A-12 text needs no edit |
| **Q2** | May a `DERIVED_NOT_OBSERVED` tail extent (`duration_ts − last_pts`, `MATCH`) bound a non-production preview endpoint in V1, and under what label? | **IT-6 (G-4)** — no §17 A-number; assign none without the Owner | design `:394` (IT-6), `:459` (G-4 status), `:297` (replacement only under separate approved change); matrix `:41,:74`; WBS `:30` (open frontier), `:247`; pilot spec `:306` | **`docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:44,46`** ("A-12/IT-6 terminal-tail policy", "RED/PENDING A-12"); **WBS `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:9,247`**; **handoff `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:9,17`**; `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:31,339,351,379`; `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py:23,269,274`; `src/vip_fvs/source_snapshot.py:762`; `docs/superpowers/plans/2026-10-25-g3-a3-aprime7-snapshot-v2-implementation.md:23,43,122`; wave-3 run docs (see §1.5) | **Erratum + label-only edits:** "A-12/IT-6" → "IT-6 (G-4)"; "PENDING A-12" (duration/tail contexts) → "PENDING IT-6"; "A-12 terminal-duration policy" → "IT-6 terminal-duration policy"; source comment → "separately authorized IT-6 tail policy". Historical run evidence is preserved, not rewritten; a crosswalk note is added (§1.5) |
| **Q3** | Is `duration_consistency` computed correctly (origin-corrected)? | **A-9 / V2** (Dv-8 fix) | design `:59`, `:228`, `:430` (A-9 = V1 strict origin==0 vs V2 measured rule E incl. origin-corrected consistency), `:455`; A′-7 `:20` (`duration_consistency` derived, sealed) | Any reader who attributes the MISMATCH fixture behaviour to A-12 (the label appears next to the MISMATCH fixtures in the v2 test `:269`) | **Attribute the fix to A-9/V2**; the V1 `MISMATCH` fixture is evidence of Dv-8, not of A-12. No text change required beyond the crosswalk |
| **Q4** | Must a **v1 binding** refuse `duration_consistency != "MATCH"`? (the third `xfail(strict=True)`, `test_duration_inconsistent_source_must_not_bind`, `:376-383`) | **No frozen identifier.** Working label **`DC-BIND`** (duration-consistency bind policy), part of the "tail/duration policy envelope" with IT-6. A′-7 `:46` is its only mandated carrier and it is mislabelled | A′-7 `:46` (mislabel); tests `:339-383` (green defect pin + strict xfail); WBS `:247`; matrix `:41`/`:74` make only the *endpoint* question explicit | A′-7 `:46`; tests `:379`; WBS `:247`; handoff `:17`; wave-3 docs | **Label `DC-BIND`**, grouped as "IT-6 + DC-BIND tail/duration policy". If a §17 item is later required, the Owner may assign a fresh number (next free is `A-13`); never reuse A-12. No behaviour change under the documentation-only slice |

**Defect statement (MEASURED + EDITORIAL_INFERENCE):** this is a documentation defect, not a governed renumbering. `A-12` was never re-approved as the tail question; a test comment from `30a794013` propagated an alias, and later records inherited it. Dispositions must resolve the **IT-6** question under **IT-6**, and may not silently renumber, redefine or retire A-12.

### 1.4 Deconflicted naming (proposal, verbatim-ready)

- `A-12` — **reserved**: consumption-time re-verification of composed evidence (IT-5) + Dv-12/Dv-13 non-member-end rule. Never cite for tails.
- `IT-6` — **canonical** identifier for the G-4 terminal-interval plumb + tail-endpoint policy question. This is the name for the pending disposition.
- `A-13` — **PROPOSED, UNASSIGNED** (only if a §17-style approval item is required for IT-6). Do not use `A-13` as if granted; assignment requires a recorded Owner decision.
- `DC-BIND` — working label for the bind-level `duration_consistency` enforcement question (third strict xfail). If numbered, propose `A-14` (PROPOSED, UNASSIGNED).
- `LC-A-1 … LC-A-5` — Lane C's lane-local owner items in `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/04-stream-tail-and-audio-policy.md` §9. They are a **third numbering space** (design has A-1…A-12; Lane C reuses A-1…A-5 with different meanings). Always prefix them; never cite them as §17 A-items.
- Replacement token in live docs/tests/comments: `A-12/IT-6` → `IT-6 (G-4)`; `PENDING A-12` (tail/duration context) → `PENDING IT-6`; `A-12 terminal-tail policy` → `IT-6 terminal-tail policy`.

### 1.5 Correction plan (MEASURED targets)

- **Live-status surfaces — label-only edits authorized by the request in §4** (no behaviour change, no assertion weakening): A′-7 decision record `:44,:46` via **Owner-co-signed erratum addendum** (do not rewrite the approved text historically; the repo precedent is addendum/erratum, cf. the G-12 "report erratum without rewriting original gap evidence" pattern); WBS `:9,:247`; handoff `:9,:17`; test comments/reason strings `test_temporal_evidence_v1_matrix.py:31,339,351,379`, `test_source_snapshot_temporal_v2.py:23,269,274`; source comment `src/vip_fvs/source_snapshot.py:762`.
- **Historical carriers — preserve, do not rewrite:** `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/{a3-decision-proposal,run-memo,independent-review,v1-coverage-matrix,it8-provenance-handoff}.md`; `docs/superpowers/plans/2026-10-25-g3-a3-aprime7-snapshot-v2-implementation.md`; Lane C memo; matrix. Add/point to the crosswalk in §1.4 (this memo + the erratum) instead of editing historical evidence.
- **Policy text that references a Lane-local number:** design `:297` says `STREAM_TAIL_NOT_SUPPORTED` may be replaced "only under a separate approved change (Lane C item A-1)". That is `LC-A-1`/`LC-A-2` in Lane C's space, **not** §17 A-1. Record in the crosswalk; do not edit the design for a crosswalk note.

---

## 2. Policy compatibility

### 2.1 Frozen / approved constraints registry

| # | Constraint | Source | Consequence |
|---|---|---|---|
| F1 | v1 generation + v1 verification remain intact; two version-pinned creation paths; `verify_temporal_authority` never upgrades/downgrades; relabelled v1-as-v2 refuses | A′-7 D-1/D-3 `:16,31-35` | Any change to **v1 bind/verify semantics** is a frozen-surface change |
| F2 | "A v2 `MISMATCH` status is sealed, not automatically refused." | A′-7 Boundaries `:46` | **v2 bind-level strict refusal contradicts approved text** |
| F3 | v2 closed payload: 20 body keys incl. `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks==0`, `stream_handler`, `stream_identity_derivation`, `composition_offsets` + digest = 21; strict origin==0 | A′-7 D-2 `:18-29`; landed by #184 | Tail facts **already survive** the binding — no schema delta needed for the endpoint slice |
| F4 | Any future v2-only consumer must explicitly refuse v1 evidence, never infer version sufficiency from field presence, and re-verify at consumption; exact consumer refusal-code naming PENDING A-5 | A′-7 D-5 `:39` | Consumer refusal is **already required**; **new code names are not authorized** |
| F5 | Terminal interval admissible iff `nb_frames == len(pts)`, `duration_consistency == "MATCH"`, `duration_ts > pts[-1]`, requested end == `duration_ts`; extent `DERIVED_NOT_OBSERVED`; else `TEMPORAL_AUTHORITY_TAIL_NOT_MEASURED`; never synthesize a tick or use nominal FPS | design §8.7 `:239`, `:181`; §12 (extent stays DERIVED_NOT_OBSERVED, `last_frame_extent` null); AGENTS.md item 7 | The P2 evidence predicates are **fully specified**; `TEMPORAL_AUTHORITY_TAIL_NOT_MEASURED` is **not yet frozen** (A-5 PENDING) |
| F6 | `STREAM_TAIL_NOT_SUPPORTED` is frozen; replacement only under a separate approved change; refusal documented as deliberate and **pinned as intended behaviour by test** | design `:297`; matrix `:41`; pilot spec `:112,:149,:306`; S8 §5; `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:341,357` | Removing it is a **deliberate product-contract change**, not a bug fix; the pinned test must change under the same approval |
| F7 | Stream-tail policy is an open product frontier | WBS `:30`, `:247`; matrix S3 | No tail admission by checkbox readiness alone |
| F8 | `refine()` unchanged in V1; `src/gate3/**` NO DELTA; composition never passes a non-member end | design §13 `:335,:339`; Root-G spec §8; A-12/(b) matrix | Endpoint slice must not touch `src/gate3/**` |
| F9 | FVS preview is explicitly non-production; `production_eligible`/`export_eligible` false; no real/protected media, no provider/model, no export | WBS checkpoints; handoff; AGENTS.md 44-45; ADR-0003 preserved scope | Slice must stay synthetic/generated-fixture only |
| F10 | Codes are frozen: `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS`, `TAIL_FACTS_INCONSISTENT`, `TAIL_NOT_BINDING_ELIGIBLE`, `TAIL_RECOMPUTED_END_DIFFERS`, `TAIL_REQUIRES_MEASURED_CONTAINER`, `STREAM_TAIL_NOT_SUPPORTED`; `TEMPORAL_AUTHORITY_*` (A-5) may not be invented | task constraints; matrix `:72`; A′-7 `:44` | Minimal slice reuses the frozen six; **no new namespace** |

### 2.2 Per-policy authority verdict

| Dimension | **P1 strict refusal** (MISMATCH never binds anywhere, incl. v1 legacy) | **P2 bounded acceptance** (bind+seal allowed; endpoint admissible only under §8.7; consumers refuse v1-only evidence; `last_frame_extent` stays UNCERTAIN) | **P3 deferred / unsupported tail** (no bind-level change; tail endpoint stays refused; `duration_ts` consumed only as sealed fact) |
|---|---|---|---|
| Frozen/approved decisions that constrain it | F1 (v1 intact), F2 (v2 seals, not refuses), F10 (no new codes), A′-7 `:46` explicitly records the xfail as deliberately RED **pending** a decision | F3/F4 (facts and version-refusal already approved), F5 (predicates), F6 (code pinned/deliberate), F7 (open frontier), F8/F9 | F1, F2, F6, F10 — all compatible; it **is** the approved/status-quo state |
| Changes a frozen surface / contract? | **YES.** v1 bind/verify behaviour; the deliberately-GREEN pinned test `test_duration_inconsistent_source_currently_binds_and_issues_v1_evidence` (`:342-368`) and the strict xfail (`:376-383`) would flip; v1 evidence contract changes | **Endpoint part: YES** (product-contract refusal + pinned test + preview receipt claim label). **Bind+seal/consumer-version part: NO** (already approved) | **NO.** No bind/verify/refusal change; docs-only + label edits |
| Requires a NEW contract-owner disposition? Which owner? | **YES — Repository Owner** (must supersede/amend A′-7 D-1/D-3 and the `:46` boundary) **+ Gate-3 contract owner** (evidence-contract/version-pinning semantics, test-contract change) | **YES for the endpoint part — Owner (policy) + Gate-3 contract owner (additive claim label + which frozen code)**, exactly the matrix `:74` assignment. **NO for the consumer version-refusal** (F4 already requires it) | **NO new disposition.** Label-only correction is bookkeeping: Lead (trackers) + contract owner (test/comment wording); A′-7 erratum co-signed by the Owner because `:46` carries the mislabel |
| v1 legacy compatibility / version pinning preserved? | **NO** — v1 behaviour changes; historical v1 evidence that currently round-trips would be refused or redefined | **YES** — v1 creation/verification untouched; new consumer refuses v1 evidence per F4; version pinning intact | **YES** — untouched |
| Minimal RED-able slice | RED already exists: the strict xfail `test_duration_inconsistent_source_must_not_bind` (`:376-383`). Turning it GREEN changes v1 behaviour (blocked). A v2-strict RED would first require changing an approved v2 behaviour (blocked by F2) | RED: (a) v2 evidence + terminal interval today raises `STREAM_TAIL_NOT_SUPPORTED` (`src/vip_fvs/real_preview_verifier.py:388`) but must PASS with `extent_state=DERIVED_NOT_OBSERVED`; (b) each F5 predicate violation must refuse (missing facts → `STREAM_TAIL_NOT_SUPPORTED`; inconsistent → `TAIL_FACTS_INCONSISTENT`; `MATCH` absent → `TAIL_NOT_BINDING_ELIGIBLE`; end≠`duration_ts` → `TAIL_RECOMPUTED_END_DIFFERS`; non-origin-0 → `TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS`/origin refusal); (c) v1 (`schema_version: 1`) evidence with tail facts present must refuse (F4) | No behavioural RED needed (no change). Existing refusal is already pinned; add no tests |
| **Verdict** | **(c)/(d) — new authority required; and it contradicts approved text (must amend, not infer). NOT recommended now.** | **(c) PENDING for the endpoint part; (b) for the bind/seal/version part — the requested next slice** | **(a) traceable — may proceed now** |

### 2.3 What existing authority already permits without new authority (DERIVED)

- **P3 in full**, including: keeping `STREAM_TAIL_NOT_SUPPORTED` exactly where it is; consuming the v2 sealed `duration_ts`/`duration_consistency`/`tail_duration_ticks`/`presentation_origin_ticks` facts **as sealed facts** for non-endpoint purposes (A′-7 D-2); v2-only consumers refusing v1 evidence (A′-7 D-5); and — importantly — the **evidence predicates** of F5 as *documented contract text*, because design §8.7 already specifies them (MEASURED). "Consumed only as a sealed fact" must not be read as endpoint binding.
- **Part of P2:** the v2 bind-and-seal behaviour, the requirement that a future v2-only consumer refuse v1 evidence, and the A-12/(b) consumption-time re-verification duty. Bound to these, a **non-binding** tail measurement record (e.g. computed and sealed for audit, endpoint still refused) is within existing authority. The endpoint admission itself is not.
- **Not permitted by existing authority (MEASURED):** removing or narrowing the unconditional `STREAM_TAIL_NOT_SUPPORTED` in the preview verifier; changing `real_preview_verifier_qc.py:341-357`; adding any `TEMPORAL_AUTHORITY_*`/`STREAM_TAIL_*` code; changing v1 binding; touching `src/gate3/**`; claiming the final frame's display extent as `MEASURED`.

### 2.4 Minimal RED-able slice — recommendation (EDITORIAL_INFERENCE)

For P2, the smallest honest slice is confined to **one production file + tests**, because #184 already landed the facts in v2 evidence (`src/vip_fvs/source_snapshot.py:118-145,159-172,838-877,894-970` — MEASURED) and `_evidence_facts` already returns the whole payload (`src/vip_fvs/real_preview_verifier.py:90-133` — MEASURED):

1. In `real_preview_verifier.py` only, replace the unconditional tail branch at `:388` with: require `evidence["schema_version"] == 2`; require stream/timebase/digest bindings already checked; then evaluate exactly the F5 predicates against the evidence facts; on success admit the interval with a recorded **claim label** `source_end_extent_state = "DERIVED_NOT_OBSERVED"` (additive `NOT_OBSERVED` list entry; no new receipt field — F3/closed schema respected); on failure refuse with **frozen** codes (F10): missing facts → `STREAM_TAIL_NOT_SUPPORTED`; inconsistent facts → `TAIL_FACTS_INCONSISTENT`; `MATCH` absent → `TAIL_NOT_BINDING_ELIGIBLE`; end≠`duration_ts` → `TAIL_RECOMPUTED_END_DIFFERS`; no measured container/origin → `TAIL_REQUIRES_MEASURED_CONTAINER`; v1-or-absent `schema_version` → refusal (F4, reusing a frozen code — **no new name**).
2. Never synthesize a following tick; never use nominal FPS; `last_frame_extent` stays `UNCERTAIN`/null.
3. Update `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:341-357` so the refusal is asserted **only** for the unmeasurable/inadmissible cases, and add `tests/vip_fvs/adversarial/test_stream_tail_admission.py` (positive + one test per predicate) plus an optional unit test for the predicate helper.
4. **Stop-and-report guard:** if threading the v2 evidence artifact to the preview evidence path appears to require edits to `src/vip_fvs/source_snapshot.py`, `local_preview.py`, receipt/QC modules or `src/gate3/**`, STOP and report — do not widen scope silently. (NOT_OBSERVED: whether a preview plan can already bind a v2 evidence artifact end-to-end at this base.)

---

## 3. Decision owners

| Question | Owner | Assigning document / basis |
|---|---|---|
| May a `DERIVED_NOT_OBSERVED` tail extent with `MATCH` consistency bind a **non-production preview endpoint in V1**, and under what label? | **Repository Owner + Gate-3 contract owner** | authority matrix `:41` and blocked-owner table `:74`; design `:297,:394`; A′-7 `:44` ("A-12/IT-6 terminal-tail policy remains PENDING"); WBS `:30,:247`; S8 §5 |
| Accept the additive receipt/claim label and the frozen-code mapping for that endpoint | **Gate-3 contract owner** (evidence schema + refusal-code contract) | matrix `:74,:75`; A′-7 `:34,:39,:44`; S5 `docs/architecture/CANONICAL_CONTRACTS.md` §4 (`:88-114` typed interval/half-open endpoints); S6 `docs/architecture/ASTRA_DECISION_REGISTER.md` D10/D11 `FROZEN_NOW` (`:23-24`) |
| v1 bind-level `duration_consistency` enforcement (`DC-BIND`, third strict xfail) | **Repository Owner** (must amend the A′-7-preserved v1 boundary) **+ Gate-3 contract owner** (versioned evidence contract) | A′-7 D-1/D-3 `:16,31-35`, Boundaries `:46`; matrix `:34`; F1/F2 |
| `duration_consistency` origin correction (Dv-8) | **Repository Owner** (A-9/V2 approval) **+ Gate-3 contract owner** (schema/`gate3` origin contract) | design `:59,:228,:430,:455`; A′-7 `:20` |
| Consumption-time re-verification / Dv-13 (A-12) semantics | **Gate-3 contract owner** for the additive receipt field; **no new Owner item** (verdict (b) already recorded) | matrix `:34,:75`; design `:433` |
| Landing order, lane decomposition, dispatch of the approved slice | **Lead scheduling authority** | matrix A-8 row (b) "landing order is ordinary Lead scheduling inside approved V1 list"; AGENTS.md items 22-24, 37-39 |
| Gate promotion, real/protected media, production render/export, canonical-main integration | **Repository Owner** (Gate owner) — not requested here | ADR-0003 preserved scope (`docs/decisions/ADR-0003-development-source-authorization-enforcement-removed.md:84-99`); AGENTS.md item 59; WBS checkpoints |
| Documentation identifier crosswalk / erratum | **Gate-3 contract owner** (evidence-contract naming) + **Owner co-sign** for the A′-7 addendum; **Lead** for live tracker bookkeeping | §1.3-§1.5; ADR-0003 §3 (no fabricated `PASS`/grants; report DISABLED, never fake approval) |

**ADR-0003 note:** development source-write enforcement is `DISABLED_BY_OWNER` and must stay reported as **DISABLED**, not as a PASS or grant. This request therefore does **not** create task packets, grants, Owner Witnesses or admission ceremonies; it is a bounded policy/schema disposition to be recorded as a decision document (matrix pattern), exactly as A′-7 was. Do not fabricate `AUTHORIZED_CURRENT`, `PASS`, or an Owner grant.

---

## 4. Authority request (verbatim-ready; this is a request, not a grant)

> **Decision request — Gate-3 `IT-6 (G-4)` tail-endpoint disposition + `A-12` identifier erratum**
>
> Context (read-only trace, base `1cf13a3ff7ad4f9e5af5527fe8d19063a001cec0`): under design §17 `A-12` means consumption-time re-verification + Dv-13 (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:433`); the tail question is `IT-6 (G-4)` (`:394`) and has no §17 A-number. Commit `30a794013` introduced the alias `A-12/IT-6` for the tail/duration question; that alias reached the owner-approved A′-7 record (`docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:44,46`), the WBS, the handoff, a source comment and tests. This is a documentation defect; A-12 is not renumbered.
>
> **A. Authorized actions (each numbered; all others remain unauthorized):**
> 1. Record an **identifier crosswalk + erratum**: `A-12` = consumption-time re-verification (IT-5) + Dv-13; the tail question is `IT-6 (G-4)`; the third strict xfail is `DC-BIND`; Lane C's owner items are `LC-A-1…LC-A-5`. Correct the label **only** (no semantic/behaviour change) in `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md` (addendum, approved text preserved), `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py`, `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py`, `src/vip_fvs/source_snapshot.py` (comment only). Historical run/plan evidence is preserved and cross-referenced, not rewritten.
> 2. Decide **IT-6**: may a `DERIVED_NOT_OBSERVED` tail extent (`duration_ts − last_pts`, `duration_consistency == "MATCH"`, `presentation_origin_ticks == 0`) bound a **non-production preview endpoint in V1**, and under the claim label `source_end_extent_state = "DERIVED_NOT_OBSERVED"`? **Recommended answer: YES, bounded to V1 non-production preview, under the design §8.7 predicates only, with the final frame's own display extent permanently `UNCERTAIN` and `last_frame_extent` null.**
> 3. Authorize the bounded implementation slice **only if A.2 is YES**: in `src/vip_fvs/real_preview_verifier.py` replace the unconditional `STREAM_TAIL_NOT_SUPPORTED` tail branch (currently `:388`) with evidence-gated admission that (i) requires `evidence["schema_version"] == 2`, (ii) requires exactly the §8.7 predicates (`nb_frames == len(pts_ticks)`, `duration_consistency == "MATCH"`, `duration_ts > pts_ticks[-1]`, requested end `== duration_ts`, `presentation_origin_ticks == 0`), (iii) never synthesizes a following PTS tick and never uses nominal FPS, (iv) computes the end as the measured media extent. No other verification branch changes.
> 4. Authorize the claim label through the **existing** receipt `NOT_OBSERVED` list only (e.g. add `"source tail extent (DERIVED_NOT_OBSERVED)"` and `"last frame display extent (UNCERTAIN)"`); **no new receipt field**, no schema version bump, receipt closed-field set unchanged.
> 5. Authorize the refusal-code mapping using **frozen** names only: missing tail facts → `STREAM_TAIL_NOT_SUPPORTED`; inconsistent facts → `TAIL_FACTS_INCONSISTENT`; `duration_consistency != "MATCH"` → `TAIL_NOT_BINDING_ELIGIBLE`; requested end ≠ `duration_ts` → `TAIL_RECOMPUTED_END_DIFFERS`; no measured container / origin not applied → `TAIL_REQUIRES_MEASURED_CONTAINER`. No new refusal code or namespace is created.
> 6. Authorize test changes: amend `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py:341-357` so refusal is asserted only for unmeasurable/inadmissible cases; add positive and per-predicate negative tests in a new `tests/vip_fvs/adversarial/test_stream_tail_admission.py`; add a v1-evidence-refusal test (A′-7 D-5). The `xfail(strict=True)` at `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:376-383` is **re-labelled, not resolved** (stays RED).
> 7. Authorize the lane to update only live-status docs (WBS/handoff) and to write its run memo/receipt under `docs/agent-runs/2026-10-25-g3-a12-tail-duration/`.
>
> **B. Explicitly NOT authorized (must not be inferred from A):**
> 1. Changing **v1** binding/verification behaviour, or turning `test_duration_inconsistent_source_must_not_bind` GREEN (`DC-BIND` remains undecided; `DC-BIND` resolution requires a separate Owner decision that amends A′-7 D-1/D-3 and the `:46` boundary).
> 2. Making **v2 bind** refuse `MISMATCH` (contradicts "sealed, not automatically refused").
> 3. Any edit to `src/gate3/**`, `src/gate3/temporal.py`, `src/gate3/refinement.py`, `src/gate3/container.py`, `src/vip_fvs/local_preview.py`, `src/vip_fvs/cli.py`, receipt/QC schema modules, or `schemas/**`.
> 4. Any new `TEMPORAL_AUTHORITY_*` or `STREAM_TAIL_*` code, or renaming/removing any frozen code.
> 5. Accepting v1 evidence at a v2-only consumer; inferring version sufficiency from field presence; skipping consumption-time re-verification.
> 6. Real/authentic/protected media, network, provider/model calls, production render/export, Gate promotion, canonical-main integration, or changing `production_eligible`/`export_eligible`.
> 7. Claiming the final frame's display extent as `MEASURED`; any synthesized terminal tick; nominal-FPS or `last_delta_ticks` tail derivation; packet `pts`/floats/tolerance/seconds×FPS arithmetic; weakening any `SOURCE_*`/`SNAPSHOT_*`/digest assertion.
> 8. Treating this request as a grant, or emitting fabricated `PASS`/`AUTHORIZED_CURRENT`/Owner Witness records (ADR-0003).
>
> **C. Exact write scope (if approved):** `src/vip_fvs/real_preview_verifier.py` (tail branch only); `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` (lines `341-357` region only); new `tests/vip_fvs/adversarial/test_stream_tail_admission.py`; optional new `tests/vip_fvs/unit/test_stream_tail_evidence_gate.py`; label-only edits in `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py`, `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py`, `src/vip_fvs/source_snapshot.py:762` comment, `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, plus the A′-7 erratum addendum; run memo/receipt under `docs/agent-runs/2026-10-25-g3-a12-tail-duration/`.
>
> **D. Acceptance evidence expected:** (1) deterministic local generated-fixture MP4 (origin 0, `MATCH`, `duration_ts > last_pts`): terminal interval is admitted, render/probe succeeds, receipt records `source_end_extent_state = DERIVED_NOT_OBSERVED` in `NOT_OBSERVED`, `production_eligible=False`, `export_eligible=False`; (2) one negative test per §8.7 predicate, each refused with the exact frozen code in A.5; (3) v1 (`schema_version: 1`) evidence payload with tail facts present → refused (D-5); (4) the Lane-C-measured `mdhd`-edited `MISMATCH` fixture (`45000→54000`) → refused, no render; (5) amended `test_real_preview_verifier_qc.py` passes with refusal asserted only for unmeasurable/inadmissible cases; (6) full `tests/vip_fvs` (and any affected `tests/gate3`) suite result, with the third strict xfail still RED; (7) `git diff --stat` shows no changes outside (§C); `scripts/verify-workspace.sh` and secret scan clean, reporting `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER` (never `PASS`); (8) no new codes, no receipt schema change, no `src/gate3/**` delta.
>
> **Sign-off:** Repository Owner (IT-6 policy; A′-7 erratum) + Gate-3 contract owner (claim label, code mapping, version-pinning). This request grants nothing.

---

## 5. Runbook / newer-authority check

- `docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md` **exists** (MEASURED) and is referenced from `AGENTS.md`. Grep for `A-12|IT-6|tail|Gate-3|Gate 3` returns **no contract content** (NOT_OBSERVED for relevance). It states it is "Operational guidance subordinate to repository authority" (`:3`), "grants no task, source-write, signing, lease, admission, operational, or canonical-main authority" (`:5`), "Owner Goal approval: authorizes only the scope it names" (`:143`), and "Admission and authority are separate predicates" (`:6`). It therefore **does not change** any answer here; it only reinforces that a thread/review/successful test is not authority.
- Newer authority referenced from `AGENTS.md`: `docs/superpowers/specs/2026-10-03-remaining-work-execution-atlas-and-parallel-verification-design.md`, `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`, `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`. They govern orchestration (packets, dispatch, durability) and explicitly add no task/contract authority (`AGENTS.md` item 4). The execution-atlas design contains no Gate-3 contract content (MEASURED grep). `.orchestration/remaining-work/CONTROLLER_START_HERE.md` exists but contains no A-12/IT-6/tail/Gate-3 contract content (MEASURED grep; 61 lines).
- **Verdict:** no newer authority document changes the A-12/IT-6 answers. **NOT_OBSERVED** for any runbook-based grant of tail admission.

---

## 6. Reconsideration triggers for the rejected / deferred options

**P1 (strict refusal everywhere, incl. v1 legacy) — rejected now; revisit only if:**
1. An authorized production/consumer path demonstrably requires binding a v1 evidence artifact whose `duration_consistency` is `MISMATCH` (today no such path is authorized; NOT_OBSERVED).
2. The Gate-3 contract owner determines historical v1 evidence is not preservation-bearing (no external consumer contract depends on it) — then the cost of P1 drops, but the Owner must still amend A′-7 D-1/D-3 and `:46`.
3. Evidence emerges that a v1 binding of `MISMATCH` has actually produced an incorrect preview endpoint (then the correct first action is quarantine/refusal of the affected window, not a global policy flip).
4. The Owner explicitly prefers uniform strictness over v1 preservation, recorded as a new bounded decision superseding A′-7 `:46` (with erratum, not silent edit).

**P2 (bounded acceptance) — if deferred now, revisit if:**
1. A pilot/editorial corpus or Lane B corpus-separation analysis identifies tail-ending shots as materially required for the V1 non-production preview (product need becomes concrete).
2. Design §8.7 predicates are shown insufficient by a counterexample (e.g. ffprobe/`mdhd` disagreement where `duration_consistency == MATCH` but the declared extent is not corroborated) — then tighten predicates, do not widen admission.
3. The Owner wants the third strict xfail resolved at consumer level rather than bind level — that still resolves `DC-BIND` separately; it does not authorize P1.

**P2 slice implementation — stop if:** the v2 evidence artifact cannot reach the preview evidence path without touching another `src/` module (scope guard); or any frozen code cannot express the refusal without semantic distortion (then the contract owner must freeze a bounded code addition, which is a separate A-5-adjacent decision).

---

## 7. What is NOT_OBSERVED / limits of this memo

- No test or code was executed for this memo; "MEASURED" refers only to text reads and read-only git queries. No claim of `VERIFIED` for runtime behaviour.
- Whether a preview plan can already bind a v2 evidence artifact end-to-end at this base: **NOT_OBSERVED** (only the fact that v2 evidence carries the keys and the verifier can read arbitrary payload keys is measured).
- Existence of any document cross-walking `A-12`↔`IT-6`: **NOT_OBSERVED** (searched; none found).
- The dispatch's claim that design `~:399` states "IT-6 = A-12 in the WBS/tests numbering": **NOT_OBSERVED** (design `:396-399` do not contain it).
- Historical commit subjects for the defining commits `d22f5ab89`/`91461b69f` were not restated (only SHAs/times and content effect).
- This memo is Lane 3's only write; no `src/`/`tests/`/other doc was modified.

---

*End of Lane 3 memo. Deliverable is a decision request, not an authorization.*
