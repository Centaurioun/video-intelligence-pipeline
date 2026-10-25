# Lane B — ISO-BMFF container-side stream-identity evidence map (R3/R4)

**Lane:** `lane-b-container` (task-2) · **Mode:** READ-ONLY evidence lane · **Write scope:** this file only
**Worktree:** `.g3a7-worktrees/positive-mapping` · **Branch:** `docs/gate3-a7-stream-namespace-positive-mapping-disposition-20261025`
**Base SHA:** `7b72e2b35716d4877d937c1eaff57cc160bc9c15`
**Question (A-7 / OQ-1):** FFprobe global stream index vs ISO-BMFF `trak` ordinal / `track_ID` — what container-side identity evidence actually exists at base.

## Evidence-class legend

Per root `AGENTS.md` §6 the approved classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is an availability condition, not a class. This lane was authorized to use `MEASURED` / `NOT_OBSERVED` only, so every row is one of:

| Label | Meaning in this memo |
|---|---|
| `MEASURED` | Fact read directly from the named base-blob source line(s), or reproduced by a read-only in-process probe over synthetic bytes in `/tmp` (probe script: `fixturegen.build_mp4` / `build_multi_trak_mp4` + `container.parse_iso_bmff_timing_bytes`, run against the worktree `src/`). |
| `NOT_OBSERVED` | Not available at base: no real media, no ffprobe/ffmpeg invocation, no network, no schema/consumer proof. Absence is stated, never guessed. |

No file in `src/`, `tests/`, or `schemas/` was modified; nothing was committed.

---

## 1. Parser identity facts

| # | Fact | Code path:line | Meaning | Label |
|---|---|---|---|---|
| 1 | `moov` is the **first top-level** `moov` box of the byte buffer | `src/gate3/container.py:163` (`_find(raw,b"moov")`, `_find` scans top-level only at `:75-78`) | One parse unit per file; later/duplicate `moov` boxes ignored | MEASURED |
| 2 | `traks` = **every direct child `trak` of that `moov`**, in file order, before any filtering | `src/gate3/container.py:165` (`traks=[x for x in _boxes(raw,moov[0],moov[1]) if x[0]==b"trak"]`) | `traks` is the *all-trak* sequence, not a video sequence | MEASURED |
| 3 | `traks_index` = 0-based position in that **all-trak** sequence | `src/gate3/container.py:167-169` (`for idx,(_t,a,b,_p) in enumerate(traks): ... t["traks_index"]=idx`) | Assigned before the timing filter, so a non-timing trak still consumes an ordinal | MEASURED |
| 4 | A trak is "timing-bearing" only if it has `mdia/mdhd` **and** `mdia/minf/stbl/stts` **and** non-empty `stts` deltas; `hdlr` is optional | `src/gate3/container.py:132-139` (`if not (md and st):return None`, `if not deltas:return None`, `handler=_parse_hdlr(...) if hl else None`) | Non-timing traks are counted but never selectable/reported | MEASURED |
| 5 | `stream_count` = `len(traks)` = **all direct moov/trak boxes**, including non-timing ones | `src/gate3/container.py:199` | Denominator of the ordinal namespace | MEASURED |
| 6 | Only timing-bearing traks are addressable by an explicit selector | `src/gate3/container.py:145-149`, `:170` | A selector equal to a non-timing trak's ordinal raises `... has no timing-bearing trak in these bytes` | MEASURED |
| 7 | `stream_index` = the selected trak's `traks_index`; echoed as `selected_stream_index` with the same value | `src/gate3/container.py:172`, `:198`, `:200` | Output ordinal space **is** the all-trak ordinal space | MEASURED |
| 8 | `stream_handler` = ascii-decoded `hdlr` `handler_type` (body offset +4..+8) | `src/gate3/container.py:89-90`, `:199` | `vide`/`soun`/…; `None`→`""` when `hdlr` absent | MEASURED |
| 9 | `tkhd` is **never read** by the parser, and **never bounds-validated** | `src/gate3/container.py` (no `b"tkhd"` occurrence anywhere; only `:13` `VIDEO_HANDLER=b"vide"`); `src/vip_fvs/source_snapshot.py:208` container set is `{moov,trak,mdia,minf,stbl,edts}` and `:228-247` special-cases only `mdhd`/`stts`/`elst` | No `track_ID` fact exists in any measured output | MEASURED |
| 10 | Probe: `moov=[empty trak, vide trak]` → `stream_count=2`, `stream_index=1`, derivation `sole_timing_bearing_video_trak`; selector `0` refused | probe (see legend) | Ordinal shifts for a preceding non-timing trak | MEASURED |
| 11 | Probe: `[vide, soun, vide]` → no selector raises `ambiguous container: 2 timing-bearing video traks ...`; selector `2` → index 2/derivation `explicitly_selected_trak_ordinal`; selector `1` (soun) refused | probe | Explicit selector bypasses the sole-video list but still enforces `vide` | MEASURED |
| 12 | Persisted measurement artifacts name only `stream_index` + `stream_count` as stream identity | `src/gate3/container.py:16-17` (`MEASUREMENT_ARTIFACT_FIELDS`), `:241-244` | No `track_ID`, no handler, no derivation label in the artifact admissibility gate | MEASURED |
| 13 | A static namespace statement already exists in the repo: "the FFprobe *global stream index* and the ISO-BMFF *all-trak ordinal* are distinct namespaces" | `tests/gate3/test_stream_namespace_safety.py:1-20`; `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29` | The repo's own A-7 framing matches rows 1-7 | MEASURED |

**Bottom line (a):** `traks_index` counts **every** `moov/trak` box (0-based, all of them), `stream_count` counts the same set; only the timing-bearing subset is *addressable* and *reported*. The identity namespace is **all-trak ordinal**, never "n-th video stream" and never an FFprobe index.

---

## 2. `trak` ordinal vs `track_ID`

### 2.1 Exact current namespace (quotes)

```python
# src/gate3/container.py:165-169
traks=[x for x in _boxes(raw,moov[0],moov[1]) if x[0]==b"trak"]
timing=[]
for idx,(_t,a,b,_p) in enumerate(traks):
    t=_trak_timing(raw,a,b)
    if t:t["traks_index"]=idx;timing.append(t)
```
```python
# src/gate3/container.py:145-150
matches=[t for t in timing if t["traks_index"]==selected_stream_index]
...
return matches[0],EXPLICIT_SELECTION_DERIVATION
```
```python
# src/gate3/container.py:198-200
"media_time_offset":origin,"presentation_origin_ticks":origin,"stream_index":stream_index,
"stream_count":len(traks),"stream_handler":(selected["handler"] or b"").decode("ascii","replace"),
"stream_identity_derivation":identity,"selected_stream_index":stream_index,
```

### 2.2 Why the ordinal is not `track_ID`

- The ordinal is a **position in `moov/trak` file order** (`:165-169`); `track_ID` is a 32-bit field **inside each `tkhd`** and is unrelated to position (a file may have `track_ID` 3 before 1).
- The ordinal is also not the FFprobe global index: FFprobe enumerates demuxer streams; the matrix records the two as distinct namespaces with an explicit interim rule — "ffprobe stream index and ISO-BMFF `trak` selection are distinct namespaces … Interim code may implement **refusal only**; accepting a guessed mapping violates S2's 'never accept unproven stream mapping' and S1 §3.2(1)" (`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29`).
- Consequence in this repo: the only integer that ever flows into binding is the **all-trak ordinal** (`:172`, `:198`); equality of an FFprobe ordinal to that integer is, as the code comment at `src/vip_fvs/refinement_adapter.py:194-201` says, "**not identity evidence**" — any preceding non-video trak (or a second video trak) shifts one namespace against the other. Probe rows #10-11 demonstrate exactly that shift for a synthetic file.
- Whether FFprobe's global index equals the all-trak ordinal for a *real* file: **NOT_OBSERVED** (no real media / no ffprobe run authorized or performed in this lane).

### 2.3 What exposing `tkhd.track_ID` would require

`tkhd` is a FullBox; body begins after `[size:4][type:4][version:1][flags:3]`. In `container.py` terms: `a = _boxes(...)[1]` (payload start), `payload = _parse_full_header(raw,a) = a+4` (`src/gate3/container.py:86`), then:

| Field | tkhd **v0** offset (from `payload`) | tkhd **v1** offset (from `payload`) |
|---|---|---|
| creation_time | +0 (4 B) | +0 (8 B) |
| modification_time | +4 (4 B) | +8 (8 B) |
| **track_ID** | **+8 (unsigned 32-bit)** | **+16 (unsigned 32-bit)** |
| reserved | +12 (4 B) | +20 (4 B) |
| duration | +16 (4 B) | +24 (8 B) |
| reserved[2]+layer/alt/volume/res+matrix+width/height | +20 … +79 (60 B) | +32 … +91 (60 B) |
| Minimum body / whole box | body 80 B / box **92 B** | body 92 B / box **104 B** |

(Box-relative physical offsets: `p+20` for v0, `p+28` for v1, where `p` is the `tkhd` box start returned by `_boxes`.)

Minimum required additions, all of which must mirror existing fail-closed style:

1. **Locate** `tkhd` inside the selected trak: `_find(raw,b"tkhd",selected_a,selected_b)` (same pattern as `mdia`/`mdhd` at `src/gate3/container.py:133`), and refuse when absent.
2. **Branch on version**: read `raw[payload-4]` exactly as `_parse_ctts` does (`src/gate3/container.py:104-106` rejects versions outside `(0,1)`), because v0/v1 field offsets differ as above. A v-unknown `tkhd` must raise, never be reinterpreted.
3. **Bounds-gate the box**: extend `_validate_iso_bmff_timing_bounds` (`src/vip_fvs/source_snapshot.py:201-252`) with a `kind==b"tkhd"` branch that requires `size >= 92` (v0) / `>= 104` (v1) — mirroring the `mdhd` `required_size = 32 if version == 0 else 44 if version == 1` logic at `:228-232` and the `elst` v0/v1 sizes at `:240-245`.
4. **Type/fail-closed gate** in the consumers: track_ID must be an exact non-bool `int` in `1..2**32-1` (0 is invalid in ISO/IEC 14496-12), like the `_exact_int` discipline at `src/gate3/container.py:28-30`.
5. **Fixture support**: today's generator **cannot produce distinct real track_IDs** — `_tkhd(track,d)` writes `struct.pack(">II",0,track)` at `src/gate3/fixturegen.py:21`, i.e. `track` lands in **modification_time** and the actual `track_ID` field is the following `b"\0"*4`. Probe on `build_mp4(...)`: `tkhd box size: 92`, `version: 0`, `creation=0 modification=1 track_ID=0 reserved=100 duration=0`. So any track_ID predicate needs a corrected `_tkhd` (`:21`) and, for multi-trak, `_trak_bytes`/`build_multi_trak_mp4` (`:54-65`, `:73-77`) to emit `track=i+1` in the real field. (Fixturegen is outside this lane's write scope; recorded as a dependency.)

### 2.4 Version/variant handling that a `track_ID` addition must mirror (MEASURED)

| Box | Parser behaviour today | Code path |
|---|---|---|
| `mdhd` | **No version branch.** `_parse_mdhd` reads `">IIII"` at body start, i.e. the v0 layout (creation/modification/timescale/duration each 4 B). V1 size is only size-gated in the snapshot bounds validator. | `src/gate3/container.py:87-88`; bounds: `src/vip_fvs/source_snapshot.py:228-232` |
| `stts` | No version read; `entry_count` + `(count,delta)` pairs. | `src/gate3/container.py:91-95`; bounds `src/vip_fvs/source_snapshot.py:233-239` |
| `ctts` | **The only real version branch**: reads `version` byte, accepts `0`/`1`, rejects others; v1 uses signed offsets; accepts both the synthetic per-sample layout and ISO run-length layout; refuses zero-length runs / count mismatch / v0 negative offsets. | `src/gate3/container.py:96-123` (version at `:104-106`) |
| `elst` | **No version branch.** `_parse_elst` unpacks `">Ii"` (32-bit segment_duration + signed 32-bit media_time), i.e. v0 layout; v1 (64-bit fields) only size-gated in the bounds validator. Also `n<1`/`n>1`/negative `media_time` refuse. | `src/gate3/container.py:124-131`; bounds `src/vip_fvs/source_snapshot.py:240-247` |

So `tkhd` would be the **first parser field whose offsets genuinely require a v0/v1 branch**; the existing pattern to copy is `_parse_ctts`'s explicit version gate plus the bounds validator's per-version minimum sizes. Whether a real v1 `mdhd`/`elst` is measured correctly today is **NOT_OBSERVED** (no v1 fixture or real-media measurement in scope; fixtures emit v0 only — `src/gate3/fixturegen.py:27`, `:22`).

---

## 3. `_select_stream` semantics and derivation labels (c)

Definition: `src/gate3/container.py:140-154`; constants `:14-15`.

| Selector | Outcome | Derivation label (exact string) | Code |
|---|---|---|---|
| `None`, exactly one timing-bearing `vide` trak | select it | `SOLE_VIDEO_DERIVATION = "sole_timing_bearing_video_trak"` | `:14`, `:151` |
| explicit non-negative int equal to a timing-bearing trak's `traks_index`, handler `vide` | select it (ambiguity irrelevant; the `video` list is not consulted) | `EXPLICIT_SELECTION_DERIVATION = "explicitly_selected_trak_ordinal"` | `:15`, `:142-150` |
| `None`, ≥2 timing-bearing `vide` traks | refuse `ambiguous container: {n} timing-bearing video traks require an explicit selected stream selector` | — (raise) | `:154` |
| `None`, zero timing-bearing `vide` traks (but ≥1 timing-bearing trak) | refuse `no timing-bearing video trak: the selected stream must be an explicit video stream` | — | `:152-153` |
| selector not `int` / negative / bool | refuse `selected stream index must be a non-negative integer` | — | `:143-144` |
| selector matches no timing-bearing trak ordinal | refuse `selected stream {i} has no timing-bearing trak in these bytes` | — | `:146-147` |
| selector matches a non-`vide` timing trak | refuse `selected stream {i} is not a video (vide) timing trak` | — | `:148-149` |
| zero timing-bearing traks at all | refuse `no timing-bearing trak` | — | `:170` |

Labels are the only `stream_identity_derivation` values the parser can emit; a `vide` trak with **no** `hdlr` is timing-bearing (`handler=None`) and is counted/reported as `stream_handler=""` but is never selectable, including via `None` (probe-equivalent reading of `:141`, `:138`). The label proves **how the parser selected**, not that the selected trak is the FFprobe stream — the freeze note text itself is explicit: "`stream_identity_derivation` … **does not prove** equality with an FFprobe global stream index" (`docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:24`).

---

## 4. Sealed evidence identity content — v1 and v2 (d)

| Payload | Field set | Stream-identity facts it carries | Code path |
|---|---|---|---|
| v1 `VerifiedSourceTemporalBinding` | **13 body keys + `evidence_sha256` = 14 total** | `selected_stream_index` (all-trak ordinal), `stream_count` (all-trak count). Nothing else: no `track_ID`, no handler, no derivation, no FFprobe index. | dataclass `src/vip_fvs/source_snapshot.py:54-71`; `as_evidence` `:73-90`; closed set `_V1_EVIDENCE_FIELDS` `:158-163`; creation body `:707-721`, seal `:722-724` |
| v2 `VerifiedSourceTemporalBindingV2` | **20 body keys + `evidence_sha256` = 21 total** (v1's 13 + 7 additional) | v1's two facts **plus** `stream_handler` (must be `"vide"`), `stream_identity_derivation` (non-empty str). Still **no `track_ID`** and **no FFprobe index**. | dataclass `:93-125`; `as_evidence` `:127-151`; `_V2_ADDITIONAL_EVIDENCE_FIELDS` `:168-176`; `_V2_EVIDENCE_FIELDS` `:178`; creation body `:837-858`, seal `:859` |

Exact field lists:

- **v1 body (`:707-721`):** `schema_version`, `snapshot_id`, `snapshot_manifest_sha256`, `source_revision_id`, `source_sha256`, `source_byte_count`, `selected_stream_index`, `stream_count`, `timebase`, `pts_ticks`, `dts_ticks`, `declared_vfr`, `declared_reordering`.
- **v2 = the same 13 plus (`:168-176`):** `duration_ts`, `duration_consistency`, `tail_duration_ticks`, `presentation_origin_ticks`, `stream_handler`, `stream_identity_derivation`, `composition_offsets`.

Creation/verification facts:

- v1 creation re-measures from retained bytes: `_validate_iso_bmff_timing_bounds` + `parse_iso_bmff_timing_bytes(raw, selected_stream_index=...)` (`src/vip_fvs/source_snapshot.py:669-672`), then digest (`:675-676`) and stream (`:677-678`) checks, `selected_stream_index >= stream_count` refused (`:691`), origin must be 0 (`:695-696`).
- v2 creation is additive with the same checks (`:764-814`), requires `handler == _VIDEO_STREAM_HANDLER` where `_VIDEO_STREAM_HANDLER = "vide"` (`:183`, `:810`), non-empty `stream_identity_derivation` (`:811`), and recomputes `sorted(dts+offset) == pts` (`:822-824`).
- v2 digest covers `schema_version` + all 20 body keys via `_canonical_json` (`:859`; helper `:186-187`), matching decision D-2: "**20 body keys + `evidence_sha256` = 21 total evidence keys**, closed exact set … do not alter frozen `src/gate3/container.py`" (`docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:27`).
- Verification discriminates versions **before** the field gate and cannot upgrade/downgrade or accept a relabelled v1 (`:884-913`), then re-measures from retained bytes through `_verify_temporal_evidence_v1` (`:915-940`) / `_verify_temporal_evidence_v2` (`:942-977`) and compares canonical JSON (`:911-912`).
- Schemas: there is **no JSON Schema** for the temporal-evidence payload — `grep -rn "temporal" schemas/` returns nothing and the closed sets live only in the Python frozensets above. `schemas/vip_fvs/source_snapshot.v1.json` is only the 11-key snapshot projection (`verify_snapshot_evidence`, `:980-1056`). The only schema-level stream identity is `selected_stream_index` (`type: integer, minimum: 0`) in `schemas/vip_fvs/review_bundle.v3.json:64,82` (source) and `:282,301` (refinement), and `schemas/vip_fvs/real_receipt.v2.json:84,104`. → schema-level temporal identity: **NOT_OBSERVED**.

---

## 5. Refinement identity flow and what the record publishes (e)

Chain: `RefinementRequest.selected_stream_index` (`src/gate3/refinement_request.py:24`; typed non-negative exact int at `:49-54`) → `refinement_adapter` passes it to the parser at `src/vip_fvs/refinement_adapter.py:183` and into `refine(...)` as both `stream_index` and `selected_stream_index` (`:261`, `:264`) → `refine()` signature `src/gate3/refinement.py:496-500` → `_resolve_byte_authority(..., stream_index=..., selected_stream_index=...)` at `:535-540`.

Binding checks on identity:

- named-bytes re-measure, then **declared `stream_index` must equal measured `facts["stream_index"]`** — else `STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES` (`src/gate3/refinement.py:68`, `:87-95`); an exact-int guard follows at `:96-98`.
- the request's `selected_stream_index` must equal the **measured** ordinal, else `REFINEMENT_REQUEST_C2_MISMATCH` (`:552-559` via `_request_identity_matches_c2` `:203-224`, especially `:207-211`).
- re-verification of a persisted record uses the same equality (`_byte_authority_covers` `:379-416`; `_binding_covers` `:226-245`; `is_binding_eligible` `:461-472`). The record's `stream_index` must be an exact int and equal both `facts["stream_index"]` and `entry["measured_stream_index"]` (`:410-414`, `:243-245`).

Published record fields (`src/gate3/refinement.py:612-622`, `:581-604`, `:635`):

- `record["stream_index"] = facts["stream_index"]` — the measured all-trak ordinal (`:613`); `record["source_content_digest"] = facts["source_bytes_sha256"]` (`:613`).
- C2 binding entry: `measured_stream_index` (`:582`), `media_timescale`, `nb_frames`, `pts_ticks`, `ordinal_space`, reorder facts, `composition_offsets` (`:581-586`), and `byte_authority` = `{container_path, measurement_artifact_path, selected_stream_index}` where `selected_stream_index` is the **caller-supplied selector argument** (may be `None`), not the resolved ordinal (`:590-593`); optional `snapshot_evidence` (`:594-595`) and `request_identity` (`:596-599`).
- `evidence_digest` seals the record (`:635`, kind `refinement` at `src/gate3/authority.py:164`).

No refinement record publishes a `track_ID`, an FFprobe index, a handler, or a derivation label. The C2 `selected_stream_index` is therefore an **ordinal re-declaration**, and the equality the predicate enforces is *ordinal == ordinal*; it is satisfied automatically whenever a caller copies the FFprobe number, which is why the adapter adds the A-7(c) refusal (see §6).

---

## 6. Enforcement-point candidates for a mapping predicate (f)

Functions that re-read and re-measure **named bytes** (and would therefore be the only admissible enforcement homes):

| Candidate | Path:line | What it re-measures today | Suitability |
|---|---|---|---|
| `parse_iso_bmff_timing_bytes` | `src/gate3/container.py:155-201` | all timing + selected ordinal + handler + derivation + digest | Origin of every container identity fact; **frozen** by A′-7 (`decision:27`) — no edit authorized |
| `_select_stream` | `src/gate3/container.py:140-154` | selector→trak resolution, refusals | Same freeze; this is where a *positive* selector rule would live |
| `verified_measurement_artifact(..., require_resolved_bytes=True)` | `src/gate3/container.py:205-283` (re-hash path `:33-59`, re-measure `:262-282`) | resolves declared byte source, re-hashes, re-parses, compares `stream_index`/`stream_count`/pts/duration | Correct gate for **artifact-borne** evidence; no `track_ID` field today (`:16-17`) |
| `_resolve_byte_authority` | `src/gate3/refinement.py:56-120` | one branch over `container_path` / artifact path / artifact dict; digest + stream equality (`:87-98`) | Single funnel for *all* refine binding; natural spot for a mapping predicate — but it is `src/gate3/**` (frozen scope) |
| `_remeasured_facts` / `_byte_authority_covers` / `is_binding_eligible` | `src/gate3/refinement.py:337-375`, `:377-459`, `:461-472` | re-measures the entry's named byte source at predicate time | Correct **consumption-time** enforcement for persisted records; also `src/gate3/**` |
| `bind_temporal_authority` (v1) | `src/vip_fvs/source_snapshot.py:640-740` | retained-bytes re-measure, digest (`:675-676`), stream (`:677-678`) | Snapshot-authority creation; `src/vip_fvs`, not the frozen subtree |
| `bind_temporal_authority_v2` | `src/vip_fvs/source_snapshot.py:742-882` | same + handler/derivation/offsets (`:810-824`) | Same |
| `verify_temporal_authority` + `_verify_temporal_evidence_v1/v2` | `src/vip_fvs/source_snapshot.py:884-913`, `:915-940`, `:942-977` | version-pinned re-measure of a sealed receipt | Correct consumption-time gate for sealed v1/v2 evidence |
| `refinement_adapter` A-7(c) refusal block | `src/vip_fvs/refinement_adapter.py:194-215` (parser call `:183`, equality `:218-224`) | explicit-select **and** `stream_count>1` ⇒ `RefinementRefusal("stream identity is unproven: a container trak ordinal is not an FFprobe stream index")`; sole-video path (`stream_count==1`) still passes | The **only** A-7 enforcement that exists today; it lives in `src/vip_fvs` precisely because `src/gate3/**` is no-delta (`decision:47`; matrix A-6 row `:28`) |

Assessment (MEASURED code structure, no policy recommendation): a *positive* mapping predicate cannot be enforced at the parser without editing frozen `src/gate3/container.py` (`decision:27`), and it cannot be enforced at a new module without the pending A-6 placement decision (§7). Today the only non-frozen enforcement surface is `src/vip_fvs/refinement_adapter.py:194-215`, and it implements **refusal only**.

---

## 7. Frozen ownership constraints (g) — quoted

- `src/gate3/AGENTS.md:7` — "T1–T11 are frozen. Do not redesign them."
- `src/gate3/AGENTS.md:9` — "Preserve source identity/revision/stream, run/attempt identity, provenance and evidence state."
- `src/gate3/AGENTS.md:15` — "Obey the repair/task's exact writable ownership. Do not widen your own scope."
- `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:27` — "The existing parser supplies the seven source facts; **do not alter frozen `src/gate3/container.py`**."
- `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:47` — "**No edits under `src/gate3/**`**, Gate-0, shared preview/verifier, and no change to v1 historical evidence contracts in this scope."
- `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:44` (A-6 + A-7 still pending) — "**A-1 composition placement, A-5 stable names, A-6 dedicated composition module, A-7 FFprobe-global↔ISO-BMFF track correspondence, A-11 provenance derivation, and A-12/IT-6 terminal-tail policy remain PENDING** where not already narrowly authorized."
- `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:45` — "**IT-8 remains PARKED_BLOCKED**. A′-7 does not invent a snapshot in the fixture chain or establish stream mapping."
- A-6 module-placement detail: `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:28` — A-6 is "New module `src/gate3/composed_temporal.py` (S1 §8 says `src/gate3/**` = NO DELTA) + object id `vip_fvs.composed_temporal_authority.v1`", verdict "**(c) PENDING**", with "**Decision (Owner/contract owner):** approve a new Gate-3 module and resolve the §13-vs-§17 inconsistency … S9 freezes T1–T11 but neither bars nor authorizes a new file."
- A-7 detail: `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29` — "OQ-1 stream-index namespace: explicit probe→trak mapping vs refusal when a non-video stream precedes the selected video … **(c) PENDING** … Interim code may implement **refusal only**."

---

## 8. Open / NOT_OBSERVED

1. **NOT_OBSERVED** — empirical FFprobe global-index ↔ `moov/trak` ordinal equality/displacement on **any real file**. No real media, ffprobe, or ffmpeg was invoked (out of lane authority); only synthetic in-process bytes were measured. Downstream Gate-3 A-7 disposition needs Lane A's ffprobe evidence for this.
2. **NOT_OBSERVED** — any `tkhd`/`track_ID` fact in a measured, sealed, or published artifact. No parser output, no `MEASUREMENT_ARTIFACT_FIELDS` entry, no v1/v2 evidence key, no refinement record field (`container.py:16-17`, `:190-201`; `source_snapshot.py:158-178`; `refinement.py:581-622`).
3. **NOT_OBSERVED** — a schema-level definition of the temporal-evidence v1/v2 payload or of `stream_count`/`stream_handler`/`stream_identity_derivation`. `schemas/` contains no temporal keys; only `selected_stream_index: integer, minimum 0`.
4. **NOT_OBSERVED** — correct behaviour of the parser on a **version-1** `mdhd`/`elst`/`tkhd`. Feasible only as a code-level observation: `_parse_mdhd` (`container.py:87-88`) and `_parse_elst` (`:129`) use fixed v0 field layouts while the snapshot bounds validator accepts v0/v1 sizes (`source_snapshot.py:228-247`); fixtures emit v0 only (`fixturegen.py:22,27`). No v1 fixture/target exists to measure against.
5. **NOT_OBSERVED** — a synthetic fixture with distinct nonzero `track_ID`s. `fixturegen._tkhd` (`fixturegen.py:21`) writes `track` into `modification_time` and leaves `track_ID=0` (probe: `creation=0 modification=1 track_ID=0 reserved=100 duration=0`); all `_trak_bytes` callers inherit it (`:54-65`, `:73-77`).
6. **NOT_OBSERVED** — any single-video/multi-trak **acceptance** path that proves a mapping; the only current A-7 rule is the refusal in `refinement_adapter.py:194-215`, which does not fire for a sole-video multi-trak container (`stream_count>1` alone is insufficient — the condition also requires `EXPLICIT_SELECTION_DERIVATION`).
7. **NOT_OBSERVED** — whether `stream_count` as "all direct `moov/trak` boxes" matches any other component's notion of "stream count" (e.g. FFprobe `nb_streams`); that cross-check is Lane A/C scope.

*Verified by reading the base-blob files named above plus three read-only in-process probes over `gate3.fixturegen` synthetic bytes; no source, test, schema, or media file was written or modified outside this memo.*
