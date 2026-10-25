# A-3 Alternatives Analysis — snapshot temporal evidence payload v2

**Task:** shared `task-4` (read-only contract analysis). **Lane:** `a3-analyst`.
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-temporal-binding-wave3`
**Branch:** `implementation/g3-temporal-binding-wave3-20261025`; **base** `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`.
**Scope:** analysis only; this file is the lane's only write. No source/test/schema changes, no media, no model/provider, no network, no commit.
**Status of A-3:** matrix row A-3 = **(c) PENDING**, decision owner = contract owner / evidence schema
(`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:25`, decision table `:71`).
**This memo does not approve, decide, or implement A-3.** Recommendation is labelled accordingly.

## Evidence caveat (concurrent dirty tree)

The shared worktree is **not clean** at analysis time. `git status`: `M src/vip_fvs/source_snapshot.py`
(+8/−1 uncommitted A-9 strict-origin refusal, `source_snapshot.py:591,600-603` in the working tree),
`?? tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py`,
`?? tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py` — concurrent A-9/IT-2 lane work.
Every citation below is against **`HEAD` blob `5439bfcc0`** unless explicitly marked "working tree".
The 52 tests in the four committed snapshot test files pass on this tree (observed:
`PYTHONPATH=src:experiments:scripts ../../.venv/bin/python -m pytest tests/vip_fvs/{adversarial/test_source_snapshot_temporal_safety.py,integration/test_source_snapshot_temporal_authority_successor.py,unit/test_source_snapshot_temporal_refusals.py,unit/test_source_snapshot.py} -q` → `52 passed`).

---

## 1. Ground truth: what the two producers actually carry

### 1.1 `src/gate3/container.py::parse_iso_bmff_timing_bytes` (FROZEN for V1; `:155-201`)

Returns 20 keys (`:190-201`):

| Key | Value / derivation (line) |
|---|---|
| `media_timescale` | `mdhd.timescale` (`:173,190`) |
| `duration_ts` | `mdhd.duration` (`:173,190`) |
| `duration_consistency` | `"MATCH"` iff `duration_ts == presentation[-1] + tail` (`:187,190`) — presentation basis, origin-unaware |
| `pts_ticks` / `presentation_pts_ticks` | **sorted presentation** tuple (`:185,195`) — duplicate keys, identical value |
| `dts_ticks` | decode-order DTS from `stts` (`:174-176,195`) |
| `composition_offsets` | expanded `ctts` per decoded sample (`:177-184,196`) |
| `has_b_frames` | `1 if tuple(raw pts) != tuple(dts)` else `0` (`:186,196`) |
| `pts_equals_dts` | `not reordered` (`:197`) |
| `tail_duration_ticks` | `deltas[-1]`, the last `stts` delta (`:187,197`) |
| `nb_frames` | `len(pts)` (`:197`) |
| `media_time_offset` / `presentation_origin_ticks` | `elst` `media_time`, default 0 (`:188-189,198`) — duplicate keys |
| `stream_index` / `selected_stream_index` | ordinal in `moov` `trak` list (`:169,172,198,200`) |
| `stream_count` | `len(traks)` = **all** traks, not video-only (`:165,199`) |
| `stream_handler` | `hdlr` handler ascii (`:199`) |
| `stream_identity_derivation` | `sole_timing_bearing_video_trak` / `explicitly_selected_trak_ordinal` (`:14-15,150-151,200`) |
| `derivation` | fixed provenance string (`:11-12,182,184,201`) |
| `source_bytes_sha256` | sha256 of the measured bytes (`:201`) |

`_parse_elst` (`:124-131`) refuses `entry_count<1`, `entry_count>1`, negative `media_time`; **it accepts nonzero non-negative `media_time`** and `container.py` never refuses it.

### 1.2 `src/vip_fvs/source_snapshot.py::bind_temporal_authority` (HEAD `:547-640`)

- Calls the parser (`:574-576`), then **keeps only 5 parser facts**: `pts_ticks`, `dts_ticks`, `media_timescale`→`timebase.den`, `stream_index`→`selected_stream_index`, `stream_count` (`:583-586,609-618`).
- Adds snapshot-chain facts: `snapshot_id`, `snapshot_manifest_sha256`, `source_revision_id`, `source_sha256` (= `snapshot.sha256`, equality asserted at `:579-580`), `source_byte_count` (`:607-613`).
- Validates and seals caller declarations `declared_vfr` / `declared_reordering` (`:599-605`).
- Sealed v1 body = **13 fields + `evidence_sha256` = 14 keys** (`:607-621`, `as_evidence` `:73-90`); digest is sha256 over the JSON-canonical body without `evidence_sha256` (`:622-624`).
- **15 of the 20 parser keys are discarded**, including all six facts at issue: `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks`, `stream_handler`, `stream_identity_derivation` (plus `composition_offsets`, `has_b_frames`, `nb_frames`, `derivation`, duplicate aliases).
- VFR predicate (**the Dv-2 defect**): `durations = dts deltas + (tail,)`; `observed_vfr = len(set(durations)) > 1` (`:599-601`). Root G §3.5 and design §8.6 require **presentation** deltas, no tail.
- Reordering predicate: `observed_reordering = pts != dts` (`:601`) where `pts` is the **sorted presentation** tuple.

### 1.3 `verify_temporal_authority` (HEAD `:642-677`)

- Closed-field-set: `set(evidence) != required` → `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` (`:646-653`); the required set is exactly the 14 v1 keys.
- Type/declaration layers (`:654-667`), then **re-binds from the snapshot bytes** (`:668-673`) and compares canonical JSON (`:674-676`).
- **No product caller exists**: `bind_temporal_authority` / `verify_temporal_authority` appear only in `source_snapshot.py` and tests (`git grep`; design Dv-12 "no product caller" confirmed).

### 1.4 Consumers of the three IT-8 facts today

- `src/vip_fvs/real_preview_verifier.py:373-377` guards are **vacuously conditional**:
  `if evidence.get("source_bytes_sha256") and …`, `if evidence.get("stream_index") is not None and …`,
  `if evidence.get("media_timescale") is not None and …` ⇒ absent keys silently pass (Dv-10/IT-8).
- The refinement byte-authority record already carries all three (`src/gate3/refinement.py:581-582`:
  `"source_bytes_sha256"`, `"measured_stream_index"`, `"media_timescale"`), and
  `container.py::verified_measurement_artifact` already validates exactly those
  (`MEASUREMENT_ARTIFACT_FIELDS`, `container.py:16-17`; presence-only, **not** a closed set, `:226-227`).
- IT-6 refusal: `real_preview_verifier.py:395-400` — terminal interval (`no following measured PTS`) unconditionally `STREAM_TAIL_NOT_SUPPORTED`.

---

## 2. (a) Options × axes

Option definitions as scoped by the task:
**A** additive `schema_version: 2` in `bind_temporal_authority`/`verify_temporal_authority`, retaining historical v1 read/verify;
**B** separate composed temporal facts object (e.g. `vip_fvs.composed_temporal_authority.v1`), v1 snapshot binding schema byte-for-byte unchanged;
**C** no new stored fact; consumers derive from sealed v1 `pts_ticks`/`dts_ticks`/`timebase`/digests and **refuse** when a fact is absent.

| # | Axis | A (v2 in binding) | B (separate artifact) | C (derive/refuse) |
|---|---|---|---|---|
| 1 | Exact source/revision identity | Reuses the existing single chain: `snapshot_id`/`snapshot_manifest_sha256`/`source_revision_id`/`source_sha256`/`source_byte_count` sealed at creation (`source_snapshot.py:607-613`), re-verified at consumption by re-bind (`:668-673`). No new identity surface. | Adds a **second seal** over the same bytes. Design §13.1 object carries `snapshot_manifest_sha256`, `probe_digest`, own `evidence_sha256` but **no reference to the v1 binding `evidence_sha256`** (design `:333`) ⇒ the identity chain is duplicated, not linked; drift between the two seals is a new failure mode unless a cross-link field is added (an added closure decision). | Uses only the sealed v1 chain (`:607-613`); consumer must call `verify_temporal_authority` (re-bind) to keep it measured, i.e. must hold the verified snapshot (`:668-673`). |
| 2 | Selected stream identity | Sealed `selected_stream_index` + `stream_count` (v1) **plus** `stream_handler` / `stream_identity_derivation` (A's payload) — the latter two are the only way to make A-7 acceptance provable from evidence alone (parser computes them at `container.py:199-200`; v1 drops them). | Same two facts can be placed in the composed object without touching v1; their **producer** is still the parser, so the composer must measure the snapshot bytes itself (see #1) or receive them from a binding that lacks them (impossible). | `selected_stream_index`/`stream_count` sealed (v1); `stream_handler`/`stream_identity_derivation` **not sealed and not derivable** ⇒ A-7 can only be **refusal-only**; acceptance is unsatisfiable. (Refusal-only is already the matrix's allowed interim rule, `:29`.) |
| 3 | ISO-BMFF track mapping (FFprobe global index vs `trak` ordinal; A-7) | Can seal the mapping derivation. **New code fact (not in matrix M-list):** `stream_index` is the ordinal among **all** `moov` traks (`container.py:165-172`, `traks_index=idx`), and `stream_count = len(traks)` (`:199`) — it is *not* "the N-th timing-bearing trak" as design §6 (`:156`) and §7 (`:169`) state. Explicit selector hitting a non-timing trak raises `selected stream {i} has no timing-bearing trak` (`:146-147`); hitting a non-video timing trak raises `not a video (vide) timing trak` (`:148-149`). Design wording needs correction regardless of option. | Same; plus the mapping fact would live in a module whose placement is itself pending (A-6). | Mapping unprovable ⇒ uniform refusal only (no acceptance path). |
| 4 | Presentation PTS vs decode order | Retains separate `pts_ticks` (sorted presentation) and `dts_ticks` (decode) already sealed (`:617-618`); no new field needed for the separation. `composition_offsets` in A's payload **restores the per-sample association that sorting destroyed** (`presentation = sorted(pts)`, `container.py:185`) — needed for any future V2 rule E, not for V1. | Same, placed in composed object; v1 keeps its two tuples only, association still lost there. | Separation derivable from v1 (two sealed tuples); per-sample association is **unrecoverable** from v1 (`composition_offsets` never sealed) ⇒ V2 rule-E work remains impossible. |
| 5 | VFR classification basis | A is the **only** option that can emit a *corrected declaration*: v2 + presentation-delta predicate (design §8.6 `:236`; matrix A-2 `:24` says it "ships only inside v2"). Also must keep the legacy DTS predicate for the v1 verify path (see §4.2). | Can compute corrected VFR in the composed object, but that **relocates** the correction out of `bind_temporal_authority`, contradicting design §13.2 (`:334`) which assigns the corrected basis to bind v2 and plan Task 2 (`:70-73`); the v1 binding would still seal a DTS-basis declaration. | Can re-derive presentation-basis VFR from sealed sorted `pts_ticks`, but the **sealed `declared_vfr` was validated on the DTS+tail basis** (`:599-601`); a consumer that compares against the new predicate cannot distinguish "legacy divergent declaration" from tamper ⇒ can only **refuse**, never correct. A-2 delivery impossible. |
| 6 | B-frame reordering | Sealed `dts_ticks` + sorted `pts_ticks` already prove reordering (`pts != dts`, `:601`); `has_b_frames`/`pts_equals_dts` derivable. No mandatory new field. A may carry `has_b_frames` for explicitness only. | Same facts derivable; object may carry them redundantly. | Reordering fully derivable from v1 (`tuple(pts_ticks) != tuple(dts_ticks)` reproduces `container.py:186` exactly) ⇒ C sufficient for this axis. |
| 7 | Edit-list origin (strict V1: `elst.media_time == 0`, nonzero unsupported) | Seals `presentation_origin_ticks == 0` as an explicit fact (parser already returns it, `container.py:188-189,198`); nonzero origin is refused **on both routes** — refusals exist in the parser (`:127-131` for negative/multi-segment) and the concurrent A-9 bind refusal (working tree `source_snapshot.py:600-603`). Without sealing it, no evidence-only consumer can establish `origin == 0`. | Seals it in the composed object; the v1 binding still does not carry it, so the composed object's origin fact is a *new measurement* not corroborated by a sealed route (or carries a repeat of A-9 logic). | Origin **not sealed in v1** (`bind` discards `media_time_offset`). Consumer can enforce A-9 only by calling `verify_temporal_authority`, which re-measures from snapshot bytes (`:668-673`); a consumer holding only the evidence dict **cannot** establish `origin == 0` ⇒ must refuse. C is safe only with mandatory re-bind. |
| 8 | Measured duration and final-frame tail | `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `nb_frames` sealed. Parser already computes them (`container.py:187,190,197`). Note `duration_consistency` is presentation-basis and origin-unaware (`:187`), so under strict V1 (`origin==0`) it is meaningful; nonzero-origin sources are refused before consistency matters. `tail` is the last `stts` delta, not a terminal frame duration (design F-8, `:375` — NOT_OBSERVED as a distinct fact). | Same facts in composed object; v1 keeps none. | **Unsatisfiable.** `duration_ts` is `mdhd.duration` (never sealed); `tail_duration_ticks` is the last `stts` delta — the sealed `dts_ticks` recover only the first N−1 deltas, so tail is **not** recoverable; `duration_consistency` therefore not recomputable. ⇒ IT-6 stays refused (`real_preview_verifier.py:395-400`). |
| 9 | Provenance at creation vs at consumption | Creation: `verify → measure → verify` (`:560,574-580,606`). Consumption: re-measure + canonical compare (`:668-676`). Single provenance chain; v2 inherits both boundaries. | Creation/consumption provenance exists in the new object per design (IT-5), but the v1 receipt's provenance and the new object's provenance are two independent chains that must be cross-verified at every consumption point (extra invariant to encode and test). | Creation/consumption provenance = v1 only; the evidence body carries no statement of which predicate produced it, so consumption re-verification MUST re-run `bind` with the **legacy** predicate to reproduce the seal (see §4.2). |
| 10 | Backwards compatibility of v1 receipts/tests | **Requires amending 3 committed pinning tests** (see §3): token invariant, bind-signature invariant, VFR-on-DTS pinned test. v1 **read/verify** can be retained; v1 **create** cannot be retained without a new API (pinned signature) — design §13.2 promises only "v1 body accepted" (`:334`), so the task's "retaining historical version-1 create" is **not** achievable under A without an additional contract delta. | v1 schema untouched **byte-for-byte**; the three pinned tests above are unaffected (they pin the v1 binding module, not a new gate3 module). But B imports new placement authority A-6. | Zero test/schema edits. All 52 committed snapshot tests remain green by construction; no silent upgrade path exists. |
| 11 | Impact on IT-8 (`source_bytes_sha256`, `stream_index`, `media_timescale` as MEASURED facts) | Supply by sealing (or by derival, see #12); either way IT-8's three facts become explicit. | Supply in composed object. | **Sufficient without schema.** All three are derivable from sealed v1 fields: `source_sha256 == measured source_bytes_sha256` is asserted at bind (`:579-580`); `selected_stream_index == measured stream_index` is asserted (`:581-582`); `timebase == {"num":1,"den":media_timescale}` is constructed (`:616`). Independently, `refinement.py:581-582` already carries the three facts, and `container.py:16-17` already defines the measurement-artifact field set. |
| 12 | Schema closure / closed-field-set enforcement | v1 closure is exact (`source_snapshot.py:646-653`), and a pinned test rejects any extra v1 field (`tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py:112-124`; `unexpected_field` `:118`). A must add a **per-version exact set** (v1 set for `schema_version==1`, v2 set for `2`, nothing else) — a union/superset set silently breaks the pinned extra-field test. Mixed bodies must refuse (design §13.2 `:334`). | New object needs its own closed set + explicit cross-link to the v1 binding digest (absent from design §13.1 field list) or its identity chain floats free (see #1). v1 closure unchanged. | Closure unchanged; **no** v1 body change and therefore no ambiguity about which predicate/digest domain applies. |

---

## 3. (b) Per-field measurability table

Classification: **(i)** already measured by the existing parser ⇒ **no change to frozen `src/gate3/container.py`**;
**(ii)** derivable from already-sealed v1 fields; **(iii)** measured by the parser but neither sealed nor derivable ⇒ requires new storage.
Nothing on the list is "not measurable at all".

| Candidate v2 fact | Parser source (container.py) | In v1 evidence? | Derivable from v1? | Needed by | Class |
|---|---|---|---|---|---|
| `nb_frames` | `:197` (`len(pts)`) | no | yes = `len(pts_ticks)` (exact) | design §8.7 tail gate (redundant) | **(ii)** |
| `duration_ts` | `:173,190` (`mdhd.duration`) | no | **no** | IT-6 tail gate; design §8.7 | **(iii)** |
| `duration_consistency` | `:187,190` (`dur == presentation[-1]+tail`) | no | **no** (needs `duration_ts`+tail) | IT-6 | **(iii)** |
| `tail_duration_ticks` | `:187,197` (last `stts` delta) | no | **no** (N−1 deltas are sealed; last delta is not) | IT-6 | **(iii)** |
| `presentation_origin_ticks` | `:188-189,198` (`elst.media_time`) | no | **no** | A-9 strict-V1 fact at consumption; composed authority | **(iii)** |
| `stream_handler` | `:199` (`hdlr`) | no | **no** | A-7 acceptance | **(iii)** |
| `stream_identity_derivation` | `:200` (`sole…`/`explicit…`) | no | **no** | A-7 acceptance | **(iii)** |
| `composition_offsets` | `:177-184,196` (expanded `ctts`) | no | **no** — `presentation = sorted(pts)` (`:185`) destroys the per-sample association; only the multiset survives | V2 rule E only (not V1) | **(iii)** |
| `has_b_frames` | `:186,196` | no | yes = `tuple(pts_ticks) != tuple(dts_ticks)` (since v1 `pts_ticks` is sorted, this equals the parser's raw-order test) | explicitness only | **(ii)** |
| `source_bytes_sha256` | `:201` | **yes**, as `source_sha256` with equality asserted at `source_snapshot.py:579-580` | yes | IT-8 | **(ii)** |
| `stream_index` | `:169,172,198` | **yes**, as `selected_stream_index` (equality asserted `:581-582`) | yes | IT-8 | **(ii)** |
| `media_timescale` | `:173,190` | **yes**, as `timebase.den` with `num` hardcoded `1` (`:616`) | yes | IT-8 | **(ii)** |
| `pts_ticks` / `dts_ticks` / `stream_count` | `:195-196,199` | **yes** (`:617-618,615`) | n/a | — | already sealed |

**Consequence:** every candidate fact already exists in the frozen parser output (`container.py:190-201`);
**no v2 option needs to touch `src/gate3/container.py`** (which the matrix lists as NOT AUTHORIZED for V1 editing,
`:84`; S1 §8 `src/gate3/**` NO DELTA). Option A therefore depends **only** on A-3.

---

## 4. (c) Compatibility analysis

### 4.1 Three committed, load-bearing tests that Option A would break

1. **Source-token invariant.** `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:263-289`
   reads `inspect.getsource("vip_fvs.source_snapshot")` and asserts the tokens `nb_frames` and `duration_ts`
   **never appear in the module at all** (`:278-282`), with the stated rationale that these are "measured
   container facts, never a nominal-rate substitute" that must stay at the measurement boundary
   (`gate3.refinement`/`gate3.container`), not the snapshot binding.
   A named-field v2 (plan Task 2 names `nb_frames` and `duration_ts`, plan `:70`) **fails this test by
   construction**. This is not incidental: the test encodes a deliberate separation-of-concerns invariant
   ("the snapshot/binding boundaries must not mention them at all") that A proposes to reverse.
2. **Bind-signature invariant.** `…test_source_snapshot_temporal_safety.py:181-184` asserts
   `set(inspect.signature(store.bind_temporal_authority).parameters) == {snapshot, selected_stream_index,
   declared_vfr, declared_reordering}`. A caller-selected schema-version kwarg is therefore forbidden without
   amending the test; the version must be inferred (i.e. bind always emits v2), which means **v1 creation is
   not retained** — only v1 read/verify.
3. **VFR-basis pinned success case.** `…test_source_snapshot_temporal_safety.py:187-202` binds
   `_vfr_bytes(ctts_offsets=(0, 400, -200, 0))` with `declared_vfr=True` and expects success. Observed numbers:
   `dts_ticks == (0, 400, 600, 1200)`, `tail_duration_ticks == 200` ⇒ legacy durations `(400,200,600,200)` ⇒
   VFR **true**; but sorted presentation `pts_ticks == (0, 400, 800, 1200)` ⇒ presentation deltas
   `(400,400,400)` ⇒ VFR **false** under design §8.6. A therefore turns this committed GREEN into
   `SNAPSHOT_VFR_DECLARATION_MISMATCH`. **This directly falsifies design §13.2's claim**
   (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:334`), "No
   existing v1 test loses meaning" — one v1 test encodes exactly the defect A-2 corrects. The untracked
   concurrent `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py` (IT-2 RED capture) is the
   other side of this same fact.

Additionally: `test_source_snapshot_temporal_refusals.py:112-124` pins rejection of **any** extra v1 field,
and `:182` pins `as_evidence() == evidence`; `integration/test_source_snapshot_temporal_authority_successor.py:279-295`
pins forged-PTS refusal even with a recomputed digest. All three are preserved if and only if the v1 path keeps
its exact field set, digest domain, and predicate.

### 4.2 Silent-upgrade / downgrade analysis for Option A

- **Safe direction:** a v1 evidence dict cannot be upgraded to v2 silently if the verifier dispatches on
  `schema_version` and requires the *exact* v2 set; the pinned extra-field test (`:112-124`) already forces
  strictness for v1. `evidence_sha256` is recomputed over the version-specific body
  (`source_snapshot.py:622-624`, `:674-676`), so relabelling the version changes the expected digest.
- **Unsafe direction (must be closed explicitly): a v2-capable source may be consumed as v1.** A consumer
  that requires tail/origin facts must refuse `schema_version != 2` with an explicit code; if it infers the
  schema from field presence or accepts v1 by default, an old/forged v1 evidence becomes "less evidence"
  silently, and the Dv-2 predicate cannot be distinguished. Design §13.2 only says both bodies are accepted
  by `verify_temporal_authority`; **the composition consumer's "v2 required" refusal is a new semantic not
  stated in the design and must be named in the disposition.**
- **Predicate bifurcation is mandatory:** v1 verify must re-run the **legacy DTS+tail predicate**
  (`:599-601`) to reproduce historical seals, while v2 runs the presentation predicate. A single shared
  predicate would re-classify every historical v1 receipt with a basis divergence and make it unverifiable —
  a silent evidence regression under an "additive" change.
- **Duplicate aliases:** the parser emits `pts_ticks == presentation_pts_ticks` and
  `media_time_offset == presentation_origin_ticks` (`container.py:195,198`). v2 must pick one name per fact;
  sealing both would create an invariant that must be written twice and tested twice.

### 4.3 Option B compatibility

- v1 schema, digest domain, field closure, predicate, and all four committed test files are untouched — B's
  only genuine compatibility advantage.
- But B needs **A-6** (`src/gate3/composed_temporal.py` + `vip_fvs.composed_temporal_authority.v1`,
  matrix `:28`, `:72`), which is a *separate* (c) PENDING Owner/contract-owner decision and conflicts with
  S1 §8 `src/gate3/**` NO DELTA (matrix `:84`). A-3 cannot dispose of B alone; B needs two decisions.
- B does **not** avoid a second measurement: the composed object's field list (design `:333`) includes the
  container facts that the v1 binding discards; the only producer of those facts is
  `parse_iso_bmff_timing_bytes`. So the composer must either re-call it on the snapshot bytes (second
  independent parse of the same bytes, second seal, duplicated identity chain — see axes 1 and 9) or consume
  a v1 binding that does not carry the facts (impossible). The "separate artifact" therefore buys
  **schema isolation at the cost of a duplicate measurement/identity chain and an unresolved placement
  decision**.
- B also duplicates the A-9 origin refusal: the composer would have to re-implement
  `origin == 0` (or inherit it from a binding that does not surface `origin`), so the refusal rule exists in
  two modules instead of one.

### 4.4 Option C compatibility

- Zero edits to source/tests/schema under the *narrow* reading: the only work is consumer-side derivation
  plus refusals.
- **Genuinely unsatisfiable from v1 alone:**
  - **IT-6 tail:** `duration_ts` (mdhd) and `tail_duration_ticks` (last `stts` delta) are absent and not
    recoverable; `duration_consistency` cannot be recomputed. The verifier's unconditional
    `STREAM_TAIL_NOT_SUPPORTED` (`real_preview_verifier.py:395-400`) therefore **stays** — which is also
    where the policy decision sits (matrix IT-6 `:41`, S3 stream-tail frontier). So **IT-6 remains blocked by
    the Owner policy decision regardless of A-3**, and C simply leaves the mechanism absent.
  - **A-7 acceptance:** `stream_handler`/`stream_identity_derivation` are not sealed and not derivable ⇒ only
    the refusal rule is implementable (which is explicitly the allowed interim rule, matrix `:29`).
  - **A-2/IT-2 corrected declaration:** the presentation-basis predicate is derivable from sealed
    `pts_ticks`, but the sealed `declared_vfr` was validated on the DTS+tail basis; C can only *refuse* on
    divergence, not emit a corrected declaration. Matrix A-2/IT-2 (`:24,37`) says the correction "ships only
    inside v2" ⇒ **C cannot deliver the one already-authorized behaviour change that motivated v2.**
  - **A-9 origin at consumption:** not sealed; only `verify_temporal_authority`'s re-bind enforces it.
    C therefore forces every consumer to hold and re-verify the snapshot bytes (an IT-5-shaped requirement).
    Without that, a consumer holding only the evidence dict cannot prove `origin == 0`.
- **Fully satisfiable under C:** IT-8 (`:373-377`) — all three facts derivable from sealed v1 or already in
  `refinement.py:581-582`; reordering/frame-count derivations; schema closure untouched.

---

## 5. (d) Smallest sufficient solution

### 5.1 Arithmetically minimal for currently **authorized** behaviour

The only authorized behaviour change that needs a new evidence version is A-2/IT-2 (matrix `:24,37`).
A correct presentation-basis VFR declaration needs **no new fact field** — `pts_ticks`/`dts_ticks` are
already sealed, and a new seal is needed only because the *declaration* value is re-derived under a new
predicate. Hence the smallest v2 that unblocks authorized work is:

> `schema_version: 2` + the corrected presentation-basis `declared_vfr`/`declared_reordering` validation,
> with v1 read/verify retained on the legacy DTS+tail predicate.

Everything else on the plan's 9-field list serves a **PENDING** decision (IT-6 tail policy; A-7 mapping) or
is redundant/derivable. Stating this is the honest answer to "smallest sufficient".

### 5.2 Minimal v2 field set if the contract owner dispositions the facts together (one version bump)

Six load-bearing fields (plus the version marker). Everything else in the plan's list is excluded:

| Field | Why load-bearing | Consumer/decision it unblocks |
|---|---|---|
| `schema_version: 2` | Selects the corrected predicate and the exact v2 field set; the only safe discriminator (v1 evidence cannot be re-labelled; presence-based inference is forbidden by §4.2). | A-2/IT-2; IT-1 dual-version read/verify |
| `duration_ts` | `mdhd.duration`; required by the tail gate `duration_ts > pts[-1]` and by the requested `end == duration_ts` check (design §8.7 `:239`). Not derivable from v1. | IT-6 (mechanism; still policy-gated) |
| `duration_consistency` | `"MATCH"` is required before any terminal interval can be `DERIVED_NOT_OBSERVED`; recomputation needs `duration_ts` + tail, so it cannot be re-derived by a consumer. | IT-6 |
| `tail_duration_ticks` | Last `stts` delta: without it neither consistency nor the terminal extent can be recomputed (sealed `dts_ticks` only recover the first N−1 deltas). | IT-6 |
| `presentation_origin_ticks` | Makes strict-V1 `origin == 0` an explicit sealed fact, so an evidence-only consumer can refuse `EDIT_LIST_ORIGIN_NOT_APPLIED` without re-measuring bytes; also the composed authority's origin fact (design §13.1 `:333`). | A-9 at consumption; composition |
| `stream_handler` | Only way to prove the selected `trak` is a video track from evidence alone; parser has it (`container.py:199`), v1 drops it. | A-7 acceptance (policy-gated) |
| `stream_identity_derivation` | Distinguishes sole-video vs explicit-ordinal resolution — the mapping proof A-7 needs; parser has it (`container.py:200`). | A-7 acceptance (policy-gated) |

**Excluded as not load-bearing:** `nb_frames` (= `len(pts_ticks)` exactly; design §8.7's `nb_frames == len(pts)`
is an exact derivation), `has_b_frames` (= `pts != dts`, exact), `composition_offsets` (only V2 rule E needs the
per-sample association; V1 admits `origin == 0` only), `derivation`/`presentation_pts_ticks`/`media_time_offset`
(alias or fixed string). Note the token invariant (§4.1 #1) is still tripped by `duration_ts`, so that test
amendment is unavoidable for any version of A that includes the tail fields — and it is *not* needed for the
A-2-only version of A.

### 5.3 Option comparison against "smallest sufficient"

| Option | Supplies A-2 | Supplies IT-8 | Supplies IT-6 mechanism | Supplies A-7 acceptance | New authority needed | Pinned-test amendments |
|---|---|---|---|---|---|---|
| **A** (v2, 6 fields) | yes | yes (also derivable) | yes | yes | **A-3 only** (plan Task 2 already owns `src/vip_fvs/source_snapshot.py`) | 3 (see §4.1) |
| **B** (separate object) | yes, but relocated contrary to design §13.2 | yes | yes | yes | **A-3 + A-6** (new module/object id), S1 §8 NO DELTA conflict | 0 in v1 files |
| **C** (derive/refuse) | **no** (refusal only) | **yes, no schema** | **no** | no (refusal only) | none | 0 |

### 5.4 Recommendation

**ANALYSIS RECOMMENDATION — NOT AN APPROVAL.**

> **Recommend Option A**, in its narrow form: additive `schema_version: 2` inside
> `SourceSnapshotStore.bind_temporal_authority` / `verify_temporal_authority`, v1 read/verify retained on the
> existing exact 14-key set and legacy DTS+tail predicate, with **the 6-field payload of §5.2** rather than the
> plan's 9-field list. This is a recommendation for the contract owner's disposition; it approves nothing.

Three reasons:

1. **A is the only option that keeps exactly one verified fact carrier.** The facts are already measured by the
   frozen parser (`container.py:190-201`); A moves them into the existing single sealed chain
   (`source_snapshot.py:607-621`) that already has both creation- and consumption-time verification
   (`:560,606,668-676`). B would need a second measurement and a second seal over the same bytes (duplicated
   identity/provenance chain, cross-link invariant invented) and is additionally blocked on the unrelated
   A-6 placement decision and S1 §8's `src/gate3/**` NO DELTA.
2. **A is the only option that can deliver the already-authorized A-2/IT-2 correction** (matrix `:24,37` says
   it ships only inside v2). C can only refuse on basis divergence; B relocates the correction contrary to
   design §13.2 and plan Task 2.
3. **A adds no new Gate-3 module and no new parser** — `container.py` is untouched (all facts already
   returned), and plan Task 2 already owns the only file A changes. Its cost is explicit and bounded: three
   pinned v1 tests must be amended under contract-owner disposition (§4.1), v1 **create** cannot be retained
   under the pinned bind signature (design §13.2 promises only v1 read/verify), and the v2-required refusal +
   predicate bifurcation must be named in the disposition (§4.2).

**Conditional fallback, stated for the decision record:** if the contract owner will not amend the three pinned
invariants (especially the source-token invariant at
`tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:278-282`), the only zero-amendment path is
**C now**, deferring every new fact until A-6/A-7/IT-6 policy decisions resolve; in that case IT-6/A-7/A-2 delivery
stay pending and IT-8 + refusal-only A-7/A-9 proceed independently.

---

## 6. (e) Risks and refusal semantics forced by each option

### A
- **Silent downgrade** (v2-capable source consumed as v1): must add an explicit
  `TEMPORAL_AUTHORITY_EVIDENCE_SCHEMA_REQUIRED`-class refusal at consumers; do not infer version from fields.
- **Predicate regression:** v1 verify MUST use the legacy predicate; otherwise historical v1 receipts with
  basis divergence become unverifiable (`SNAPSHOT_VFR_DECLARATION_MISMATCH` on replay).
- **Invariant reversal:** the snapshot boundary begins carrying container measurement facts that a committed
  adversarial invariant deliberately kept out (`test_source_snapshot_temporal_safety.py:278-282`). The
  disposition must state that these facts are sealed **as evidence of the single snapshot re-measurement**,
  not as a nominal-rate substitute and not as a second binding authority (no FR-01 measurement-artifact
  authority is created by evidence fields).
- **Refusal-surface additions:** `schema_version` not int / not in {1,2}; mixed v1+v2 bodies; v2-required
  consumer given v1. v1's existing codes (`SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`,
  `_TYPES_INVALID`, `_DECLARATION_INVALID`, `_BINDING_MISMATCH`) must remain byte-stable for v1.
- **v1 creation gap:** only v1 read/verify is retained; this must be stated because the task wording says
  "retaining historical version-1 create/read/verify".

### B
- Two provenance chains over the same bytes; every consumer must verify both and the cross-link (which
  design §13.1 does not provide — an added field/closure decision).
- A-9 refusal duplicated in composer and binding.
- Blocked on A-6; placement/id conflict (design §13.1 `vip_fvs.…v1` vs §17 `src/gate3/…`), matrix M6 `:53`.
- No pinned-test amendment, but also no authority to create `src/gate3/composed_temporal.py` until A-6.

### C
- **Silent evidential gap risk** is the inverse: nothing is upgraded, but consumers must refuse rather than
  derive a substitute for `duration_ts`/tail/origin. Any code path that "infers" a tail from the mean delta or
  nominal FPS is forbidden (Root G §3.5 `:159-161`; AGENTS.md item 7).
- Origin safety depends entirely on mandatory `verify_temporal_authority` re-bind; evidence-dict-only consumers
  must refuse (`TEMPORAL_AUTHORITY_NOT_OBSERVED`-class), otherwise a nonzero-origin source could be treated as
  zero-origin.
- A-2 can only be refusal-on-divergence, which will refuse some *legitimately bound* v1 receipts (basis
  divergence). That refusal is fail-closed but makes those sources unusable until re-bound as v2 — i.e. C
  defers, and partially penalizes, the correction it cannot make.

---

## 7. (f) NOT_OBSERVED

- **Real v1 temporal-binding receipts in the product:** NOT_OBSERVED. No product caller of
  `bind_temporal_authority`/`verify_temporal_authority` exists (grep over `src/`); only synthetic tests.
- **Whether any existing sealed v1 evidence has a DTS-basis vs presentation-basis `declared_vfr` divergence:**
  NOT_OBSERVED (no real receipts; synthetic fixtures only). Divergence is proven *constructible* at
  `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:187-202`.
- **ffprobe execution / 9.x payload / mapping in a mixed audio+video container:** NOT_OBSERVED here (no
  ffprobe run, no media). The A-7 namespace claim is code-level only: `stream_index` is the ordinal in the
  `moov` `trak` list (`container.py:165-172`), `stream_count = len(traks)` (`:199`); design §6/§7's
  "N-th timing-bearing trak" wording does not match this code, and no measured mixed-stream case exists.
- **Whether the Owner/contract owner will accept amending the three pinned invariants:** NOT_OBSERVED (this is
  the pending decision, not something this analysis can settle).
- **Option B's producer/placement:** NOT_OBSERVED (no implementation; A-6 undecided).
- **Option C consumer wiring:** NOT_OBSERVED (no consumer exists yet that derives from v1 for these facts).
- **Multi-segment / negative / empty-edit `elst`:** NOT_OBSERVED (refused by inspection at
  `container.py:127-131`; not exercised).
- **Terminal frame duration distinct from the last `stts` delta:** NOT_OBSERVED (design F-8 `:375`).
- **Status of the concurrent A-9/IT-2 lane work:** the working-tree origin refusal and two untracked tests are
  uncommitted and NOT_OBSERVED as merged baseline; this memo's baseline is `HEAD 5439bfcc0`.

---

## 8. Pointers for the Lead's decision proposal

- Exact decision needed: matrix `authority-disposition-matrix.md:25` and decision table `:71` — approve additive
  v2 + dual-version verification **or** carry facts in a separate artifact.
- If A is proposed: state explicitly (i) field set (§5.2 or plan `:70`), (ii) v1 **read/verify only** (v1 create
  not retained without a new API), (iii) schema dispatch by `schema_version` with explicit consumer-side
  "v2 required" refusal, (iv) legacy predicate retained for v1 replay, (v) the three pinned-test amendments as
  part of the disposition (§4.1), (vi) `src/gate3/container.py` untouched.
- If B is proposed: it must be routed with **A-6** (module/object id + S1 §8 NO DELTA conflict) and must name
  the cross-link to the v1 binding's `evidence_sha256`; it cannot be disposed of by A-3 alone.
- If C is proposed: note it leaves IT-6 (Owner policy) and A-7 acceptance and A-2 delivery pending, while
  unblocking IT-8 and the A-7/A-9 refusal subset with zero contract change.
- Independent of A-3: IT-8 refusal-only and A-7/A-9 refusal-only are ready now (matrix `:58-64`); IT-6 remains
  blocked on the Owner + contract-owner tail decision (matrix `:74`).
