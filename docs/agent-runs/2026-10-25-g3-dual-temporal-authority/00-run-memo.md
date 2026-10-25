# Gate-3 Dual Temporal Authority — Run Memo (Wave 2, G-3)

- **Instance:** `VIP-G3-DUAL-TEMPORAL-AUTHORITY`
- **Goal:** `VIP-20261025-G3-WAVE2-TIMELINE-DESIGN`
- **Role:** Gate 3 Architecture and Implementation Root
- **Model / reasoning:** `deepseek-flash`, reasoning LOW (root and all subagents)
- **Base (verified `origin/main`):** `4144733cc3de04e928bff0c862693474a0a04c11` — matches the mission checkpoint
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-dual-temporal`
- **Branch:** `design/g3-dual-temporal-authority-20261025`
- **Head:** recorded in the commit that contains this memo (see `git log -1` on the branch)
- **Baseline suite at base:** `PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate3 tests/vip_fvs -q` → **1072 passed** (re-verified this run; matches the WBS G3.1.6 claim)
- **Source/test changes this run:** **none** (see §8)
- **Design PR:** [#165](https://github.com/Centaurioun/video-intelligence-pipeline/pull/165) — documentation only; not to be merged without owner design approval

---

## 1. Deliverables

| # | File | Contents |
|---|---|---|
| D0 | `docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md` | **The design** — G-3 statement, four measured routes, 13 code-verified divergences, three architectures + recommendation, 20 stable refusal codes, fact-ownership table, exact comparison rules, 11 implementation tasks, rejected alternatives, 12 owner approval items, open questions |
| D1 | `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/01-refinement-composition-map.md` | As-is call-path map of every temporal measurement, composition point, receipt field and the six disagreement classes |
| D2 | `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/02-synthetic-measurements.md` (+ `measurements/`, 12 case JSONs) | Locally generated media, exact commands/digests, PATH A vs PATH B facts, independent ISO parse, proposed-vs-observed separation |
| D3 | `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/03-corpus-separation-decision.md` | Lane B: corpus-separation decision + bounded proposal + owner items A-1..A-6 |
| D4 | `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/04-stream-tail-and-audio-policy.md` | Lane C: G-4 stream-tail analysis + audio-policy minimum requirement set |
| D5 | this file | Run memo, WBS status, next READY |

**Independent review:** one read-only adversarial reviewer checked 11 highest-risk factual claims against the code (Dv-9/Dv-7/Dv-8/Dv-1/Dv-2/Dv-10/Dv-11/Dv-12/Dv-13, §13 V1 consistency, §17 items). Verdict **PASS_WITH_FIXES**; every finding was applied in the review-response commit that follows the design commit: Dv-9 verifier behaviour and two extra payload readers, Dv-12 overstatement narrowed to `composition_offsets`, `classify_vfr` predicate form noted, refusal namespace reconciled to the 20 listed codes with one name (`TEMPORAL_AUTHORITY_REQUIRED`), A-3/A-8/A-11 de-duplicated, IT-0 and IT-6 write scopes corrected, and three dangling section references fixed.

Generated media stayed in `/tmp/g3-measure-scratch` (395,283 B) — **not** committed; no binaries, caches, secrets or model weights were added.

---

## 2. G-3 — the exact reproduced discrepancy

**One sentence:** the product composes *source identity* between the probe and the snapshot, and composes *two ticks and one timebase* between the probe and the refinement; it never composes *presentation enumeration, decode order, edit-list interpretation, declaration basis, stream-identity derivation or tail facts* between the probe path and the verified snapshot authority — and on the installed toolchain the probe path currently measures nothing at all.

Reproduced facts (see design doc §1.2, §1.3, §14 and D2):

1. **Dv-9 (blocking, reproduced).** `probe_real_source` asks for `-show_frames` *and* `-show_packets` in one `ffprobe` call; `ffprobe 9.0.2` emits a single merged `packets_and_frames` array and **no** `frames`/`packets` keys, so `_frame_presentation_pts` and `_observed_pts` — and `real_preview_verifier._evidence_facts` — measure **0 ticks** on all 10 synthetic inputs. Reshaping the same merged entries to the legacy layout yields 60/45/40 ticks, proving the extractor logic is right and only the payload-shape adapter is missing. Nothing in the repo pins a `ffprobe` version (CI installs no ffmpeg; the suite uses fake runners). The failure is **fail-closed** (`SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`), i.e. a capability defect, not a data-integrity defect.
2. **Dv-1/Dv-7 (reproduced).** `elst` media_time is measured by both routes but applied by neither; `ffprobe` *does* apply it. Measured rule in 11/11 ISO-BMFF cases: `A = [t − m for t in B if t − m ≥ 0]` (shift by origin, **drop** leading negative samples — case 5b drops exactly 15 of 60). `gate3.refinement` refuses such sources generically (`EDIT_LIST_ORIGIN_NOT_APPLIED`) while the snapshot binding accepts them and **silently drops** the origin from its evidence — the two routes disagree about *admissibility*, not just values.
3. **Dv-8 (reproduced).** `duration_consistency = (duration_ts == max(pts) + tail)` omits `−origin`, so it reports `MISMATCH` for exactly the ordinary B-frame MP4s that `ffmpeg` writes with `elst media_time = one frame`; the origin-corrected identity holds in all 11 cases. This blocks the G-4 tail path for those files.
4. **Dv-2.** The snapshot binding derives `observed_vfr` from **DTS** deltas + tail while Gate-3's T7 classifies VFR from the **presentation** table — different bases for the same declaration.
5. **Dv-4/Dv-5.** The binding measures and then **drops** `composition_offsets`, `has_b_frames`, `presentation_origin_ticks`, `duration_ts`, `nb_frames`, `duration_consistency`, `tail_duration_ticks`, `stream_handler`, `stream_identity_derivation`; only `pts_ticks`, `dts_ticks`, `timebase`, `stream_count` and the declarations survive.
6. **Dv-10/Dv-11/Dv-12/Dv-13.** Preview verifier provenance checks are **vacuous** on real probe payloads (the keys they test are not in the canonical payload); preview and verifier both collapse ticks with `sorted(set(...))` and disagree about stream-row admission; Gate-3 authority is a seal-time fact never re-verified at plan load/preview; and `refine()` silently reinterprets a non-member `end` as `end_is_stream_tail`.
7. **Pilot consequence (unchanged claim).** `gate3-pilot-input-spec.md:305` stays true: the pilot cannot yet prove that the probe-derived cut and the snapshot-derived cut agree for the same revision.

---

## 3. Architecture alternatives and recommendation

| Option | Verdict |
|---|---|
| **A** — ffprobe and ISO-BMFF as fully independent, mutually checked sources | Rejected standalone: the two routes measure *different projections*, so "global equality" produces false disagreement on every `ctts`/`elst`/VFR source; it has no tiebreak for admissibility. Retained as the **comparison procedure**. |
| **B** — one authority per explicitly defined fact, other corroborates + precise refusal diagnostics | Accepted as the **fact-ownership layer**; insufficient alone because it produces no single citable artifact and can be satisfied by a comparison that is never recorded. |
| **C** — a narrowly composed temporal authority object behind the existing refinement interface, replacing neither the snapshot nor the probe boundary | Accepted as the **shape**. |
| **C′ (recommended)** — B's ownership discipline inside C's object, with A's bidirectional comparison, mandatory for `plan_scope="REAL"` exact claims and versioned evidence | **Recommended** (design doc §3–§4). |

Recommendation is **not** chosen for size: C′ is strictly larger than any single option and requires a new Gate-3 module, a v2 snapshot-evidence shape and a new refusal namespace. It is chosen because it is the only option that resolves *all* of Dv-1…Dv-13 while keeping endpoint authority where Root G put it and keeping the frozen T1–T11 surface untouched in V1.

**Two-stage admission for edit lists (explicit choice for the Owner):** V1 requires `elst media_time == 0` and needs **no** change to `src/gate3/**`; V2 admits the measured projection rule E and therefore needs `container.py` per-sample pairs, the `duration_consistency` origin correction and a `gate3/refinement.py` origin-contract change. V1 is recommended first precisely because V2 must not ride along silently.

---

## 4. Proposed composed temporal authority contract (sketch)

`schema: vip_fvs.composed_temporal_authority.v1`

- **Identity:** `source_sha256`, `source_byte_count`, `source_revision_id`, `snapshot_manifest_sha256`, `selected_stream_index`, `stream_count`, `probe_digest`.
- **Timing:** `timebase {num, den}` (must be `1/media_timescale`), `pts_ticks`, `dts_ticks`, `composition_offsets`, `has_b_frames`, `nb_frames`, `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks`, `stream_handler`, `stream_identity_derivation`.
- **Declarations:** `declared_vfr`, `declared_reordering` (caller-supplied, never inferred).
- **Provenance of every fact:** `facts: {name: {owner: "probe"|"iso_bmff"|"both", state: "MEASURED"|"NOT_APPLICABLE", value}}` and `corroboration: [...]`.
- **Seal:** `evidence_sha256` over the canonical JSON; re-verified at plan publication **and at consumption**.
- **Refusals:** the 21 `TEMPORAL_AUTHORITY_*` codes (design doc §11), each naming the failing fact and both measured values.
- **States:** composed (`MEASURED`), `TEMPORAL_AUTHORITY_NOT_OBSERVED` (unsupported container / unmeasured fact), or refusal — never "unverified but proceed".

---

## 5. Synthetic measurements and negative evidence

12 locally generated cases (`ffmpeg`/`ffprobe` 9.0.2, `.venv` Python 3.14.9): CFR without B-frames, VFR, B-frames, positive and negative composition offsets, `elst` no-op / trim, terminal-frame cases, two video streams, `mdhd` timescale 1000, and MPEG-TS as a negative control. Headline results are tabulated in design doc §14.1; every case JSON keeps `proposed_expectation` separate from `observed_vs_proposed_expectation`.

**Negative evidence:** MPEG-TS refused by the ISO-BMFF parser (`invalid box`) for every selector while `ffprobe` measures it fine; multi-video-stream requires an explicit selector; and the merged-payload finding shows zero measured ticks for the repo extractors on a current `ffprobe`.

**NOT_OBSERVED (honest gaps):** non-integer presentation PTS (not producible locally); a terminal packet duration distinct from the uniform `stts` delta; `ffprobe` metadata-only frame order (no decode); multi-segment / negative / empty-edit `elst` (refused by inspection, not producible).

---

## 6. G-4 (stream tail) — analysis summary

Verdict: **`MISSING_PLUMBING`, not missing algorithm** (D4 §1–§5).
- `src/gate3/temporal.py:39-46` already implements the exact half-open `[start, duration_ts)` rule (frame-count equality, `duration_consistency` gating, `duration_ts > last_pts`, `DERIVED_NOT_OBSERVED`), and Gate-3 re-derives it at `refinement.py:122-136,562` and `verify.py:55-60`.
- The facts are measured in the FVS binding (`source_snapshot.py:587,592-594`) and then **dropped** from the evidence shape (`:608-620`, dataclass `:54-77`); the preview verifier never measures duration at all and refuses unconditionally at `real_preview_verifier.py:384-388`.
- Minimal end-of-stream evidence set: byte digest bound; exact int `media_timescale > 0`; full `pts_ticks` with `nb_frames == len(pts)`; `duration_ts > pts[-1]`; `duration_consistency == MATCH` (⇒ `duration_ts == max(pts) + tail`, tail > 0); `elst origin == 0` (V1); requested end `== duration_ts` with start a member. End is half-open; the last frame's **extent stays `UNCERTAIN`**; no invented following tick, no nominal FPS.
- Negative measurement: patching only `mdhd` to 54000 makes the parser report `MISMATCH` and the tail non-binding, while `ffprobe` still reports 45000 — so the byte-level recomputation is load-bearing and cannot be replaced by `ffprobe` duration.
- Residual: `gate3/temporal.py:47-49`'s `last_pts + uniform_delta` route can synthesise a tick; it is unreachable from the tail path but a guard is proposed.

---

## 7. Corpus separation and audio policy

**Lane B decision: (b) — no approved executable contract exists; bounded design proposal only.**
- The only document stating the rule declares its own mechanism unimplemented (`gate3-pilot-input-spec.md:221-224`, "PROPOSED, not implemented … no corpus-registry code exists (gap G-8)"); the WBS keeps G3.2.1's second subitem open ("no registry/code exists", WBS:227-228).
- `GATE_0_EXPERIMENT_CONTRACT.md:31-32`'s disjointness sentence ranges only over Gate-0's own dev/eval allocation; reusing it cross-gate would widen an approved contract by agent fiat. Zero separation code exists (`grep` yields only filesystem-root, docstring and entry-point hits).
- Proposal reuses existing identity only: `MultiSourceManifest` (`source_adapter.py:103-127`) as the digest+provenance set and `gate0.split.relation_components` (`:10-26`, already tested) for transitive grouping; one module `src/vip_fvs/corpus_separation.py`, six `CORPUS_SEPARATION_*` codes, one sealed artifact `<output_root>/corpus-separation.json`, hook after `require_pilot_authorization` and before `SourceSnapshotStore.capture`.
- Honest limit: a byte-different transcode of a held-out source defeats digest arithmetic ⇒ artifact carries `transform_equivalence: NOT_OBSERVED` and `judgment_separation_basis: declared_exclusion_only`, and never claims "no contamination" — only byte- and declared-group non-reuse. Owner items A-1..A-6 in D3 §7.
- **No code authorized or written.** G3.2.1 second subitem remains **OPEN**.

**Lane C audio decision:** `VIDEO_ONLY_DROP_AUDIO_V1` is genuinely enforced at the muxer (`-an` at six argv sites), digest-bound in the composition digest and v2 authorization (but **not** the v1 preimage), yet audio *absence* is never measured: output probing filters to video streams, QC checks only that count, the receipt has no audio field and forbids `audio_claim`; audio state is explicitly `NOT_OBSERVED`. Future audio-bearing non-production previews need a measured requirement set (soun-trak identity, audio `mdhd`/`stts` duration + tail + sample count, codec/sample-entry/rate/channels, source audio inventory, output audio stream count/timebase/duration, A/V alignment evidence class staying `NOT_OBSERVED` until a measured rule exists, a policy token bound in **both** digests, declared `-map` options in `tool_config_digest`, encoder identity, receipt fields replacing the forbidden `audio_claim`). **No audio subsystem proposed or implemented.**

---

## 8. Completed, authorized source changes

**None.** Every candidate change either (a) needs a new architecture approval (G-3 core, `bind_temporal_authority` v2, composed module), or (b) touches a route whose governing spec is approved and explicitly not implementation-authorized (`root-g` spec: `IMPLEMENTATION_AUTHORIZED=false`), or (c) is a defect repair in a frozen-in-effect surface (Dv-9/Dv-10/Dv-11) that the mission's implementation rule requires to be approved first. Per the mission: brainstorm → compare → publish → **Owner approval** → implementation. Nothing was implemented to look productive.

**Tests:** baseline `tests/gate3 tests/vip_fvs` → 1072 passed before and after this documentation-only branch (no test files touched, so the count is unchanged).

---

## 9. WBS task-level status

| WBS item | Status after this run |
|---|---|
| **G3.1.5** (Gate-3 synthetic execution evidence) | unchanged — checked earlier [P] |
| **G3.1.6** (suite green + `PLAN_SCOPE_MISMATCH` guard) | unchanged — 1072 passed re-verified at this base |
| **G3.2.1** first subitem (pilot input spec) | unchanged — spec exists |
| **G3.2.1** second subitem (separate pilot media/judgments from Gate-0 held-out) | **still OPEN** — decision (b), design proposal `D3`, no code authorized |
| **G-3** (source-native dual-authority composition) | **moved from "not composed" to DESIGNED_PENDING_APPROVAL** with the exact missing path, 13 divergences, contract, refusal codes, 11 tasks |
| **G-4** (`STREAM_TAIL_NOT_SUPPORTED`) | **diagnosed as missing plumbing**, enabler designed (IT-1/IT-6), memo `D4` |
| **P-4** (audio-capable preview policy) | minimal requirement set documented (`D4`), no subsystem, **NOT_OBSERVED** |
| **P-5** (corpus-separation registry) | design proposal only (`D3`) |
| G3.2.2 / G3.2.3 / G3.3.x / G3.4.x / G3.5.x | untouched — outside this mission's scope |
| Canonical `main` / WBS file | **not modified**; no merge performed |

---

## 10. Next READY dependencies

1. **Owner approval items A-1…A-12** (design doc §17). A-10 (IT-0, `ffprobe` payload shape) unblocks *all* end-to-end G-3 evidence; A-9 (V1 elst policy) decides the admissible pilot corpus; A-9's V2 alternative is the correct long-term target.
2. After A-10 + A-9(V1): `writing-plans` for IT-0 → IT-5, then TDD.
3. Independent of G-3 approval: A-11 (IT-7/IT-8 verifier repairs) — two reproduced correctness defects in existing surfaces.
4. Lane B (G3.2.1 second subitem) needs owner answers A-1..A-6 in `D3`; do not implement a registry before that.
5. Lane C audio policy (P-4) needs a policy decision before any `AUDIO_OBSERVED` claim; no code path is ready to make one.
6. Gate-0 interaction remains read-only: nothing in `src/gate0/**` was read-modified or branched.

---

## 11. Status vocabulary used in this memo

- **IMPLEMENTED:** nothing (by design — see §8).
- **DESIGNED_PENDING_APPROVAL:** the composed temporal authority (D0), the corpus-separation mechanism (D3), the G-4 tail plumbing (D4), the audio-policy requirement set (D4).
- **BLOCKED:** all implementation work, on §17 owner approvals; end-to-end G-3 evidence, additionally on A-10/Dv-9.
- **NOT_OBSERVED:** non-integer presentation PTS; non-decoding `ffprobe` frame order; multi-segment/negative/empty-edit `elst`; any `AUDIO_OBSERVED` claim; transcode-equivalence of held-out media; playback/rendered-output timing.
