# Gate-3 A-7 — FFprobe-Global ↔ ISO-BMFF `trak` Positive Mapping: Disposition Packet

| Field | Value |
| --- | --- |
| **Status** | `PROPOSED_DISPOSITION` — documentation only; this packet **grants no authority**, creates no task packet, no `Owner Witness`, no `PASS` record, and changes no source, test, schema, refusal code, fixture or Gate state. |
| **Question** | Gate-3 **A-7** (authority matrix verdict `(c) PENDING`): may a positive FFprobe-global-stream-index → ISO-BMFF-`trak`-ordinal mapping be adopted, and under exactly what evidence predicate? |
| **Base** | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (`origin/main`, PR #201 merge). Every `path:line` below was read at this base; every `MEASURED` row was executed on synthetic local bytes at this base. |
| **Scope owner** | Contract owner. A-7 is `(c) PENDING` in `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29`; the composition design OQ-1 says "**Not resolved here**" (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md` §18). |
| **Supersedes** | Nothing. Adds evidence to the A-7 `(c)` row and to WBS `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:252`. |
| **Evidence lanes** | `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/lanes/a-ffprobe-identity.md`, `b-container-identity.md`, `c-consumers-tests.md`, `d-measured-ffprobe.md` (+ Lead re-measurement recorded in §3 `E-1`, `E-3`, `E-11`). |
| **Independent review** | Adversarial review lane verdict and the defects it forced are recorded in §13. |
| **Prohibitions honoured** | No real/protected archive, no authentic model, no provider call, no production edit/export, no Gate promotion, no destructive Git, no backup modification, `src/gate3/**` **NO DELTA**, `tests/**` **NO DELTA**, nothing merged. |

---

## §1 The question, decomposed

| # | Sub-question | Answer summary |
| --- | --- | --- |
| **Q1** | What is actually compared today? | A single Python `int` named `selected_stream_index`/`stream_index` that is **two different namespaces**: an FFprobe global stream index on the R1 side, and an all-`moov/trak` box ordinal on the R3/R4 side (`src/gate3/container.py:140-154,165-172,190-201`). |
| **Q2** | What would prove a correspondence? | Per-file, per-position **value identity** of a container field that both routes read independently, plus uniqueness/cardinality preconditions and fail-closed defaults. Nothing weaker is a proof; nothing stronger is available without a second demuxer. |
| **Q3** | Which such evidence exists at this base? | `ffprobe` already reports `streams[i].id == tkhd.track_ID` (hex string) and the R1 argv already persists it (`src/vip_fvs/real_source_probe.py:163-167,198-206`). The container side **never reads `tkhd`**, so half the proof is measured and discarded, and the other half does not exist (`src/gate3/container.py` has no `tkhd`; `src/vip_fvs/source_snapshot.py:201-252` bounds-validates only `mdhd`/`stts`/`elst`). |
| **Q4** | Can any purely ordinal/count heuristic be admitted? | **No.** Count equality, "all preceding streams are video", handler-sequence equality and 1:1-emission-in-box-order are all *implementation properties of the pinned demuxer*, not per-file evidence. They may corroborate; they may not admit. |
| **Q5** | What does continued refusal cost? | Every multi-trak input is refused at the refinement bind (`src/vip_fvs/refinement_adapter.py:194-217`) and the sole-video/`None`-selector case is refused at `:218-224`; that keeps IT-8 `PARKED_BLOCKED` (WBS `:252`). Nothing is *silently accepted* today (`E-15`). The residual costs are forward-looking: no consumer can detect a namespace divergence (§5 `G-4`/`G-5`) and the snapshot seal accepts an unvalidated derivation string (`G-6`). |
| **Q6** | Smallest admissible acceptance? | **Verified positional identity**: `probe_streams[i].id == traks[i].tkhd.track_ID` for **every** `i`, plus uniqueness and validity, plus the guarded `k` being the selected video stream. This is `P2` in §4. |
| **Q7** | What does that require? | A `tkhd` container fact (new module placement = **A-6** `(c) PENDING`), conformant fixtures (`src/gate3/fixturegen.py:21` writes `track_ID = 0` today), and a decision on whether the *mapping proof* must be recorded in a sealed artifact or may be re-derived (schema/`stream_identity_derivation` value semantics = **A′-7 D-2 successor**). |
| **Q8** | What must stay refused forever? | Any ordinal/count/order inference without value identity; any mapping that would need a *guessed* correspondence; any acceptance the current artifact cannot express truthfully; any mapping whose container-side bytes were not re-measured (§7 `R-ID-REFUSE-*`). |

**One-sentence answer:** A-7 can be resolved *positively and safely* only by adopting **`P2` verified positional identity via `tkhd.track_ID`**; it cannot be resolved by any rule that uses ordinals, counts, or order alone, and it cannot be implemented before (a) the A-7 adoption decision, (b) a placement decision for the `tkhd` fact (A-6), and (c) a decision about where the proof is recorded.

---

## §2 Naming crosswalk

| Term | Precise meaning at this base | Anchor |
| --- | --- | --- |
| **A-7** | The unresolved question "may an FFprobe global stream index be *accepted* as an ISO-BMFF `trak` ordinal, and on what evidence?" Verdict `(c) PENDING`. Interim rule: **refusal only**. | `authority-disposition-matrix.md:29`; `docs/project/12_...WBS.md:252`; `test_stream_namespace_safety.py:1-20` |
| **OQ-1** | The same question stated in the composition design: mapping is unambiguous only when all preceding streams are video; needs (a) an explicit probe→trak mapping rule or (b) refusal whenever a non-video stream precedes the selected video. "**Not resolved here.**" | composition design §18 |
| **all-`trak` ordinal** | 0-based position of a direct `moov/trak` child, assigned **before** the timing filter, published as `stream_index`, with `stream_count` = count of *all* direct `moov/trak` children | `src/gate3/container.py:165-172,190-201,199` |
| **FFprobe global stream index** | `streams[i].index`; counts **all** demuxed streams including audio/data/subtitle, in demux-emission order | `src/vip_fvs/real_source_probe.py:163-167,198-206`; `src/vip_fvs/real_source_service.py:52` |
| **R1** | The FFprobe measurement route (`src/vip_fvs/real_source_probe.py` and its consumers) | composition design §7 |
| **R3/R4** | The ISO-BMFF container measurement route (`src/gate3/container.py`) and its sealed-evidence bind (`src/vip_fvs/source_snapshot.py`) | composition design §7 |
| **A-6** | Placement of the composition module/identifier (`src/gate3/composed_temporal.py`, `vip_fvs.composed_temporal_authority.v1`). `(c) PENDING`. The `tkhd` fact's home is A-6-adjacent. | `authority-disposition-matrix.md:28`; design §13/§17 |
| **A-5** | The stable `TEMPORAL_AUTHORITY_*` failure-code namespace/consumer policy. `(c) PENDING`. | `authority-disposition-matrix.md`; design §11 |
| **A′-7 D-2** | Owner-approved closed v2 sealed payload: 13 v1 body keys + exactly 7 additions, incl. `stream_identity_derivation` ("this **does not prove** equality with an FFprobe global stream index"). | `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:24,27` |
| **IT-8** | Real-media integration test, `PARKED_BLOCKED` on A-7 *and* on fixture-chain snapshot custody. | WBS `:7,:252`; handoff block |
| **`ORDINAL_DISPLACEMENT`** | The state "mapping proven, `k ≠ j`". Unreachable under `P2`'s positional predicate, expressible only by the two-field composed authority. Named here so the boundary is explicit. | this packet §7 |

---

## §3 Evidence ledger

Classes: **MEASURED** (executed at this base), **DERIVED** (logical consequence of measured/code facts), **CODE-STATE** (read from source, not executed), **NOT_OBSERVED** (not measured at this base). No row is `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED` or `EDITORIAL_INFERENCE`.

| # | Claim | Class | Evidence / reproduction |
| --- | --- | --- | --- |
| **E-1** | `ffprobe` reports `streams[i].id` as the **hex string of `tkhd.track_ID`** (lowercase `0x`). | **MEASURED** | Lead re-measurement: `build_mp4(...)` bytes byte-patched at box-relative `p+20` (`track_ID` slot) from `0`→`17`; `ffprobe -v error -of json -show_streams -show_format` → `base ids=[(0,'video','0x0','1/1000')]`, `patched ids=[(0,'video','0x11','1/1000')]`. Lane D independently measured `1,2,16,4096,4294967295` → `"0x1","0x2","0x10","0x1000","0xffffffff"`, incl. fragmented MP4. |
| **E-2** | `id` is a **string**, not an integer; canonical lowercase hex with `0x` prefix. | **MEASURED** | Lane D; Lead `E-1`. Consequence: any predicate must parse and canonicalise, and must not `int()` the raw JSON value. |
| **E-3** | Every repository synthetic fixture carries `tkhd.track_ID = 0`, hence `id == "0x0"` for every stream. | **MEASURED** | `src/gate3/fixturegen.py:21` `_tkhd(track,d)` writes the track ordinal into **`modification_time`**, leaves the `track_ID` slot zero, writes intended `duration` into `reserved`, and leaves `duration = 0`. Box size 92 is spec-correct; four field assignments are not. Lead + Lane D both observed `"0x0"`. |
| **E-4** | `ffprobe` emitted **exactly one stream per `moov/trak`** in all 17 shapes probed (1-trak, audio+video, 2×video, empty trak with neither `tkhd` nor `mdia`, `hint`/`meta`/`zzzz`/`tmcd` handlers, fragmented `moov`). | **MEASURED** | Lane D #3, #7; Lead 3-trak cases (below). Exit code 0 throughout. |
| **E-5** | `index` ↔ trak correspondence is **emission-order based, not `id` based**: with `track_ID` reversed (`trak0=2`, `trak1=1`) FFprobe still emits `index 0 / id "0x2"` then `index 1 / id "0x1"`. | **MEASURED** | Lane D #2. This is why an `id == k` rule would be **wrong** and why the correct predicate is positional `streams[i].id == traks[i].track_ID`. |
| **E-6** | Duplicate `track_ID`s are silently tolerated; both streams report the same `id`, exit 0, no warning. | **MEASURED** | Lane D #5. ⇒ `id` is **not** identifying by itself; uniqueness must be enforced by the consumer. |
| **E-7** | Missing `tkhd` ⇒ `id == "0xffffffff"` sentinel, no error; a **legal** `track_ID = 0xFFFFFFFF` produces the same value. | **MEASURED** | Lane D #4. ⇒ `0xFFFFFFFF` must be refused as unusable, and the container side must not treat the sentinel as an identifier. |
| **E-8** | Malformed/short `tkhd` (declared size 8) yields a **garbage id** `"0x6d646864"` (= ASCII `mdhd`, i.e. the next box type read as `track_ID`), exit 0. | **MEASURED** | Lane D #6. ⇒ a nonzero `id` is **not** evidence of a valid `tkhd`; structural validation of the container side is mandatory. |
| **E-9** | The container parser **never reads `tkhd`**: no `b"tkhd"` literal in `src/gate3/container.py` (the only occurrence in the tree is the fixture writer). No `track_ID` fact exists anywhere measured, sealed or published. | **CODE-STATE** | Lane B #3; `grep tkhd src/gate3` → `fixturegen.py:21` only. |
| **E-10** | Sealed evidence carries **no** `track_ID` and **no** FFprobe index: v1 = 13 body keys + `evidence_sha256` with identity facts only `selected_stream_index` + `stream_count`; v2 = 20 body keys + digest adding `stream_handler` (must be `"vide"`) + `stream_identity_derivation` (any non-empty string accepted). | **CODE-STATE** | `src/vip_fvs/source_snapshot.py:158-163,168-178,707-724,810-811,837-859`; Lane B #7. |
| **E-11** | `build_multi_trak_mp4` **forces** `track=i+1` into `_tkhd`'s `modification_time` slot, so fixtures can express *nothing but* `track_ID = 0` for every trak; there is no missing-`tkhd`, fragmented-MP4, non-ISO or 3-trak `vide/soun/vide` recipe. | **MEASURED** + **CODE-STATE** | Lead: patched fixtures are the only way to obtain distinct ids; Lane C #10; `src/gate3/fixturegen.py:21,54-92`. |
| **E-12** | `RECIPES` (`multitrack_video_ambiguous`, `audio_then_video`, `elst_*` …) are **not consumed by any test**; only `src/gate3/functional_prototype.py:129-133` reads them and no test imports that. | **CODE-STATE** | Lane C #10; `src/gate3/fixturegen.py:78-92`. |
| **E-13** | The **only** runtime A-7 enforcement is one string refusal at the refinement bind, guarded by `derivation == explicitly_selected_trak_ordinal AND stream_count > 1`. | **CODE-STATE** | `src/vip_fvs/refinement_adapter.py:194-217`; pinned by `tests/gate3/test_stream_namespace_safety.py:113,130`. |
| **E-14** | The sole-video derivation is **exempt** from that guard by construction (`:208-217`), and the exemption is pinned by a test that never calls `refine`. | **CODE-STATE** | `tests/gate3/test_stream_namespace_safety.py:148-158`; Lane C #2. |
| **E-15** | The refusal guard is coextensive **on the adapter path** (`refinement_adapter.py:215`), but the namespace conflation is **live, not merely invisible**, in bundle validation: `src/vip_fvs/review_bundle.py:360` requires `artifact["stream_index"] != refinement["selected_stream_index"]` to be false, where `artifact["stream_index"]` is the container **all-trak ordinal** (`src/gate3/refinement.py:613`) and `refinement["selected_stream_index"]` is the **FFprobe** selector (`src/vip_fvs/real_source_service.py:634`). Elsewhere (`local_preview.py:685`; `real_preview_verifier.py:375`,`:380`) the comparisons are FF↔FF. | **CODE-STATE** | Lead re-verification + independent review **B1**. Supersedes both Lane C #4 (which claimed `local_preview.py:685` was a container-ordinal comparison — it is not) and this packet's earlier claim that no live cross-namespace gate exists. |
| **E-16** | `src/vip_fvs/source_snapshot.py:810-811` accepts **any** explicit-ordinal derivation (only requires `handler == "vide"` and a non-empty derivation string), so the snapshot v1/v2 bind will seal a multi-trak explicit selection that the refinement adapter refuses. No test covers that acceptance. | **CODE-STATE** | Lane C #8. Layer divergence: sealed evidence permits what the consumer refuses. |
| **E-17** | `src/gate3/qc.py:17` is the only independent downstream re-measure and it calls `parse_iso_bmff_timing(inputs[0])` with **no selector**; a multi-video file raises inside the parser and is caught at `qc.py:18` as `QC_NAMED_BYTES_UNMEASURABLE` (the `QC_NAMED_BYTES_STREAM_UNMEASURED` branch at `:20` is for a non-integer `stream_index`). | **CODE-STATE** | Lane C #5; code path corrected per independent review **M8**. |
| **E-18** | Plan digest **excludes** stream identity (`plan.py:163` projects only `refinement_id` + `evidence_digest`); the `plan.py:73` check is `is_binding_eligible`, **not** an integer comparison (the file is 170 lines); a real cross-namespace equality is `review_bundle.py:360` (see `E-15`). | **CODE-STATE** | Lane C #3, corrected per independent review **M8**/**B1**. |
| **E-19** | `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` has **zero** implementation in `src/`; it exists only in the design and in one test docstring. IT-3 (`compose_temporal_authority`) is still `(c) PENDING`. | **CODE-STATE** | Lane C #6; `grep` empty. |
| **E-20** | Two source comments cite a **non-existent** test file `tests/gate3/test_gen2_r8_stream_index_type_authority.py` (`container.py:223`, `refinement.py:93`). | **CODE-STATE** | Lane C #7. Documentation defect; no behaviour impact; recorded, not fixed here. |
| **E-21** | `src/vip_fvs/coordinator.py:333,360,362,417` hardcodes `stream_index = 0` — the only end-to-end identity path is single-stream. | **CODE-STATE** | Lane C #12. |
| **E-22** | The canonical R1 probe argv **does** request `-show_frames -show_packets` (`real_source_probe.py:163-167`) and persists the whole JSON (`:198-206`), so `streams[].id` is *physically retained but unread*; the Gate-0 route suppresses `id` via a `-show_entries` allowlist (`src/gate0/media/probe.py:43-56,66`); the **fixture** route (`cli.py:_fixture_source_probe`) is the one that omits `-show_packets`. | **MEASURED** (probe argv) / **CODE-STATE** (fixture route) | Lane A; argv claim corrected per independent review **M8**. Gate-0 is out of Gate-3 scope. |
| **E-23** | **No ordinal displacement was constructible.** In 8 synthetic constructions (audio-first, unknown-handler `zzzz`, `tmcd`, empty middle trak, 3-trak) and 17 Lane-D shapes, `streams[i].index == trak ordinal` always held. | **MEASURED** / equality **NOT_OBSERVED** for real media | Lane A #12; Lane D #3; Lead 3-trak `three_video_middle_no_stts` and `audio_video_data` (`ffprobe` = `[(0,'video','0x1'),(1,'video','0x2'),(2,'video','0x3')]` / `[(0,'audio','0x1'),(1,'data','0x2'),(2,'video','0x3')]`). **The equality is unproven, not refuted.** |
| **E-24** | Fragmented MP4 keeps `moov` `tkhd` `track_ID`s and FFprobe ids, but this repo's timing parser needs `stts` in `moov`; fragment timing lives in `moof/trun`. | **MEASURED** + **DERIVED** | Lane D #1; `src/gate3/container.py` reads only `mdhd/hdlr/stts/ctts/elst`. ⇒ fMP4 is refused by R3/R4 regardless of A-7. |
| **E-25** | Suite state **independently re-measured at this base**: `PYTHONPATH=experiments:src:. python -m pytest tests/gate3 tests/vip_fvs -q` → **1223 passed, 1 xfailed** (Python 3.14.9, goal-local env with `numpy`, `pillow`, `jsonschema`, `pytest`). The 5 stream-namespace pins (`tests/gate3/test_stream_namespace_safety.py`) all PASS. The single `xfail` is the A-12/IT-6 tail tripwire, **not** a namespace test. | **MEASURED** | Lead run at base `7b72e2b3`, 2026-10-25. Supersedes the handoff's unverified 1218/1 figure. Workspace verifier additionally reports 4 **pre-existing, environment-only** failures (branch not `main`; `py_compile` cache write denied by sandbox; `reference-pack` `--check` needs absent `external/` checkouts; local-only `prototype/.env.local` absent in a fresh worktree) — none touched by this docs-only packet. |
| **E-26** | The render path needs **FF indexing, not trak ordinals**: `local_preview.py:739` feeds `record["stream_index"]` into `-map 0:{stream_index}` (`:741`), and `:694`/`:706` populate that record from `refinement["selected_stream_index"]` (= `probe.selected_stream_index`). A positive mapping must therefore **prove equality** between the FFprobe index and the trak ordinal, never *replace* the FFprobe index with the ordinal. | **CODE-STATE** | Lead verification. Strengthens `P2`/`P5`: `selected_stream_index` stays FF-namespace and the container fact is purely additional. |
| **E-27** | The `§7.1` predicate was **executed** against **14** synthetic cases (throwaway `/tmp` harness: repo parser + `ffprobe` 9.0.2): **7 ACCEPT / 7 REFUSE**, each landing on the intended `§7.2` state. ACCEPT: single-trak (`sel=0` and `sel=None` with the sole video auto-resolved), audio-first `sel=1` (**the canonical OQ-1 case**), two-video `sel=0`/`sel=1`, reversed ids `[2,1]` (positional witness matches with **no reordering** — `id` is a witness, not a sort key), trailing-empty-`stts` 2-trak shape. REFUSE: audio-first `sel=0` ⇒ `SELECTED-NOT-VIDEO`; duplicate `track_ID` ⇒ `TRACK-ID-DUPLICATE`; `track_ID=0` and `0xFFFFFFFF` ⇒ `TRACK-ID-UNUSABLE`; missing / truncated `tkhd` ⇒ `NO-TKHD`; two-video with `sel=None` ⇒ selection ambiguity. `POSITIONAL-MISMATCH` never fired — consistent with `E-23`. | **MEASURED** (in `/tmp`, deliberately **not** committed) | Lead. **Not committed on purpose:** shipping the harness would be an implementation of the unadopted positive mapping. `§7.1` fully specifies the predicate, so it is reproducible by construction. Executing it also produced three packet corrections: `P2` unblocks the `None`/sole-video multi-trak case (not only explicit ordinals); `§7.2` was missing the `SELECTION-AMBIGUOUS` state; and — because the probe's reader used **naive box-relative offsets** rather than `container.py:60-73`'s header-aware payload start — it exposed the large-size `tkhd` hazard that independent review then reproduced as **B2** (`R-24`). The probe is therefore evidence for the *predicate logic*, not for the reader implementation. |

---

## §4 Source-level evidence map (identity trace)

Column **ns** = namespace: `FF` = FFprobe global stream index, `TR` = all-`moov/trak` ordinal, `IX` = invariant (not an index), `?-` = ambiguous/unvalidated.

| Stage | Site | Field | ns | What it proves |
| --- | --- | --- | --- | --- |
| Probe argv | `src/vip_fvs/real_source_probe.py:163-167` | `-v error -of json -show_streams -show_format -show_frames` (no `-show_packets`, no `-select_streams`) | — | Whole-stream enumeration; **`id` retained** (`:198-206`), never read. |
| Probe persist | `src/vip_fvs/real_source_probe.py:192,198-206` | full JSON payload | — | Raw evidence exists for a future `id` read; no schema change needed to *have* the bytes. |
| Request | `src/vip_fvs/real_source_service.py:52` | `selected_stream_index: int \| None` | FF | Caller-chosen. |
| Authorization | `real_source_service.py:209-211` | `auth["selected_stream_index"]` equality | FF | Only compares caller intent to caller intent. |
| Observed PTS | `real_source_service.py:281,291-295,339-343` | frame-row `stream_index` filter vs `probe.selected_stream_index` | FF | Frames attributed by FFprobe index. |
| Snapshot bind | `real_source_service.py:184`; `source_snapshot.py:158-163,168-178,707-724,810-811,837-859` | `selected_stream_index`, `stream_count`, `stream_handler`, `stream_identity_derivation` | FF→**TR (unvalidated)** | Seals a *number* and a *derivation string*; proves nothing about correspondence (E-10, E-16). |
| Container parse | `src/gate3/container.py:155-201` | `traks_index`, `stream_count`, `media_timescale`, `pts_ticks`, `stream_handler` | TR | Container-side truth, keyed by all-trak ordinal; **no `tkhd`** (E-9). |
| Selector | `container.py:140-154` | `_select_stream`, explicit ordinal match + `handler==b"vide"`; `None` ⇒ sole timing-bearing video | TR | Rejects `bool`/negative/no-timing/non-vide/ambiguous. **Drops video traks lacking `mdhd`/`stts` from the "video" set.** |
| Byte authority | `container.py:205-283`; `refinement.py:56-120` | `verified_measurement_artifact`, `_resolve_byte_authority` re-hash + recompute | TR | Byte-bound recertification of the *ordinal* only. |
| Refusal gate | `src/vip_fvs/refinement_adapter.py:194-217` | `stream_identity_derivation` + `stream_count > 1` | IX | The **only** A-7 guard (E-13). |
| Equality gate | `refinement_adapter.py:218-224`; `refinement.py:87-98` | `measured["stream_index"] != request.selected_stream_index` | **FF vs TR** | The conflation: two namespaces compared for equality, labelled "stream". |
| Refinement record | `refinement.py:612-635,581-604`; `:590-593` | record `stream_index` (= facts ordinal), entry `measured_stream_index`, byte authority `selected_stream_index` (caller arg, may be `None`) | TR + FF | Publishes both numbers **without** a correspondence claim. |
| Preview consumer | `src/vip_fvs/local_preview.py:656,685,694,706,739,886,908` | `refinement["selected_stream_index"]` used for probe/frame comparison **and** for `-map 0:N` | FF | **Same-namespace** only (E-15); the render mapping *requires* FF indexing (E-26). |
| Preview verifier | `src/vip_fvs/real_preview_verifier.py:375,380` (`STREAM_MISMATCH`, `PRODUCER_STREAM_MISMATCH`), `:113` (`SOURCE_PTS_EVIDENCE_INVALID`), `:128-159` re-probe | selector vs re-probe of the same integer; conditional container-fact branch | FF (+TR only if a container-fact payload is supplied) | Proves producer/verifier agreement, not identity; namespace-blind unless branch A fires (E-15). |
| Receipts | `real_preview_receipt.py:121,141,252,277,377,379,536`; `real_plan.py:274,320,528`; `gate3/receipt.py:88-94` | `selected_stream_index` / `stream_index` | FF/TR mixed | Same-namespace comparisons only (E-18). |
| Plan digest | `src/gate3/plan.py:73,163` | refinement id + evidence digest only | IX | Stream identity **excluded** from the digest (E-18). |
| QC | `src/gate3/qc.py:17,20,36-40` | no-selector container re-measure | TR | Fails closed on multi-video (E-17). |
| Coordinator | `src/vip_fvs/coordinator.py:333,352-364,417` | hardcoded `0` | FF=TR by luck | Single-stream-only path (E-21). |
| Composed authority | design §6/§11; **no `src/` implementation** | `ffprobe_stream_index` + `stream_identity_derivation`, `STREAM_IDENTITY_DIVERGENCE` | — | The intended two-field home; **not implemented**, A-5/A-6 `PENDING` (E-19). |

**Trace conclusion.** At this base there is exactly one *measured* fact that could prove a correspondence (`id`, E-1), it is already physically present in the probe artifact (E-22), it is read by nothing (E-9/E-22), it is duplicated by every repo fixture (E-3), it can be a sentinel or garbage (E-7/E-8), and it can be non-unique (E-6). The container side of the proof does not exist at all. Therefore **no positive mapping is provable at this base**. The refusal-only guard itself is *not* leaking (E-15, Lead-verified): `refinement_adapter.py:215` refuses the explicit-ordinal multi-trak case and `:218-224` refuses the sole-video/`None`-selector case. What is missing is (a) the positive proof (E-1 read by nothing) and (b) any downstream *detection* of a namespace divergence, because every consumer compares FF with FF (G-4/G-5).

---

## §5 Source-and-test gap inventory

| ID | Gap | Anchor | Class | Effect |
| --- | --- | --- | --- | --- |
| **G-1** | Container side never reads `tkhd`; no `track_ID` fact exists. | `src/gate3/container.py` (whole), `source_snapshot.py:201-252` | CODE-STATE | No positive mapping is expressible at all. |
| **G-2** | Probe artifact retains `id` but nothing reads it. | `real_source_probe.py:198-206`; `real_source_service.py` (`id` absent) | CODE-STATE | The cheap half of the proof is wasted; no new probe flag is needed to fix it. |
| **G-3** | Fixtures cannot express distinct `track_ID`; `_tkhd` field slots are displaced. | `src/gate3/fixturegen.py:21` | MEASURED | Every positive RED row is unbuildable until fixtures are corrected. |
| **G-4** | Bundle validation **enforces** the conflation (`review_bundle.py:360`: ordinal == FF selector) and preview/verifier cannot *detect* a divergence (all their comparisons are FF↔FF). | `review_bundle.py:355-363`; `local_preview.py:656,685,886,908`; `real_preview_verifier.py:113,375` | CODE-STATE | Severity raised: `B-1`-style proof must be namespace-aware before `P2` can bind, and a wrong mapping would pass preview unnoticed (`E-15`). |
| **G-5** | Verifier re-probes with the same integer; `STREAM_MISMATCH` (`:375`) only fires when the supplied evidence artifact is a container-measurement payload, and `PRODUCER_STREAM_MISMATCH` (`:380`) compares two FFprobe integers. | `real_preview_verifier.py:375,380` | CODE-STATE | Verifier agreement is not identity; detection gap (E-15). |
| **G-6** | Snapshot seal accepts any explicit-ordinal derivation (no `tkhd` corroboration) — permits what the adapter refuses. | `source_snapshot.py:810-811` | CODE-STATE | Layer divergence (E-16); no test covers it. |
| **G-7** | Only one refusal *reason* exists (a message string), so `P2`'s distinct refusal states have no typed home. | `refinement_adapter.py:215` | CODE-STATE | A-5 dependency for anything more granular than message tokens. |
| **G-8** | No artifact can carry a cross-namespace proof; plan digest excludes stream identity. | `plan.py:73,163`; `review_bundle.v3.json:64,82,282,301`; `real_receipt.v2.json:84,104` | CODE-STATE | Proof must be **re-derived** at consumption, or a schema amendment is required. |
| **G-9** | `RECIPES` are dead: no test consumes `build_multi_trak_mp4` recipes; only a prototype does. | `fixturegen.py:78-92`; `functional_prototype.py:129-133` | CODE-STATE | The synthetic matrix has no harness today (E-12). |
| **G-10** | No missing-`tkhd`, fMP4, non-ISO, 3-trak `vide/soun/vide` recipe exists. | `fixturegen.py` | CODE-STATE | Sentinel/refusal rows (§8) need new builders. |
| **G-11** | Stale comment pins a non-existent test module. | `container.py:223`; `refinement.py:93` | CODE-STATE | Documentation defect (E-20). |
| **G-12** | Sole-video acceptance checks neither probe-side video uniqueness nor the selected stream's `codec_type`. | `refinement_adapter.py:208-217` | CODE-STATE | The single-trak / sole-video carve-outs are weaker than they read (E-14). |
| **G-13** | `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` and `ORDINAL_DISPLACEMENT` have no implementation/representation. | design §11; `src/` (none) | CODE-STATE | A proven-but-displaced mapping could not be reported truthfully. |

**Zero-delta notice.** This packet changes none of the above. `src/gate3/**` stays **NO DELTA**; `tests/**` stays **NO DELTA**.

---

## §6 Decision matrix

Policy families reuse the tail packet's labels so the two packets are comparable (`docs/decisions/2026-10-25-g3-g4-terminal-tail-disposition.md` §4).

| Policy | Admission basis | What it can prove | Safety property | A′-7 / frozen compatibility | Authority needed | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| **P0** — refusal-only (in force) | none; refuse when `stream_count > 1` on explicit ordinal (`refinement_adapter.py:215`) and when the measured ordinal cannot equal the (possibly `None`) selector (`:218-224`) | nothing | No unproven acceptance on the guarded path — **Lead-verified as coextensive**: single-trak, sole-video-with-`None`-selector and multi-trak-explicit all either refuse or are trivially one-trak | Fully compatible; is the current WBS `:252` state | none (in force) | **Keep in force** until the A-7 disposition lands. Residual risks are *forward-looking* (`G-5` detection gap) and *seal-side* (`G-6`), not live acceptance (`E-15`). |
| **P1** — universal refusal / tightening | refuse whenever correspondence is not *proven*, incl. single-trak, sole-video and preview comparisons | nothing | Strongest fail-closed property; closes G-4/G-5/G-12 | Compatible with the interim "refusal only" rule; would flip **one** green pin to refusal (`test_stream_namespace_safety.py:133-145`; `:148-158` never calls `_refine`, so it cannot flip — independent review M4) and change preview behaviour | Contract-owner acknowledgement that extending the refusal **surface** is wanted (matrix: "interim code may implement refusal only") | **Adopt as the fail-closed branch of P2.** Not a stopgap worth granting on its own: `E-15` shows no live acceptance hole, and universal refusal would refuse the common audio+video case forever without offering a path to IT-8. The narrower, defensible stopgap is `S1` (seal vocabulary + conditional cross-namespace refusal), and even that is optional. |
| **P2** — verified positional identity via `tkhd.track_ID` | per-file, per-position value identity `streams[i].id == traks[i].track_ID` + uniqueness + validity + guarded video selection | **A real correspondence**, per file, per position; survives duplicate *characteristics* (alternate tracks) because `track_ID` is the only discriminator that does | Every unproven case still refuses; every accepted case is backed by two independent *parsers* agreeing on the same container field (a single evidence source, not two) | Needs a `tkhd` fact (new module = **A-6**), conformant fixtures (`fixturegen.py:21`), a recording-or-re-derivation decision (A′-7 D-2 successor) | **A-7 adoption decision** + A-6 placement + A-5 (only for granular refusal states) | **RECOMMENDED target.** Smallest *admissible* rule; fits the single-integer contract because positional equality forces `k == j`. |
| **P2u** — two-sided type uniqueness (UoT) | probe has exactly one `codec_type=="video"` stream AND container has exactly one `hdlr=="vide"` trak AND that stream's index is the selected one | "the sole video stream is the sole video trak" — identity by uniqueness, not by ordinal | Sound where it applies; cheap | Still needs a new container fact: `container.py`'s sole-video test counts only **timing-bearing** traks (`:151-154`) — a video trak lacking `mdhd`/`stts` is invisible, so strict uniqueness needs a new `video_trak_count` over **all** traks | A-6 (new fact) | **Admissible strict subset of P2** when `id` is unusable on the probe side; never sufficient alone when duplicates exist. |
| **P3** — independent-property fingerprint | `media_timescale == 1/time_base`, frame count, `duration_ts`, PTS multiset, handler↔codec_type, under a **proved-unique** match | correspondence *modulo* identical tracks | **Defeated by alternate/duplicate renditions** — the exact multi-track case A-7 exists for. Also needs per-stream frame enumeration and new probe fields | Out of the current probe shape; new fields | — | **Corroboration only. Never sole admission.** |
| **P4** — ordinal / count / order heuristic | `k == j`; or count equality; or "all preceding streams are video"; or "handler sequence matches"; or "FFprobe emits 1:1 in box order" (E-4/E-23) | nothing per file | **Silently mis-binds** on any file where the property fails; and the property is an *implementation* fact of one demuxer build, not evidence about the file | Contradicts PR #183's whole purpose; violates S2 "never accept an unproven stream mapping" | — | **REJECTED unconditionally.** `E-5` proves an `id == k` variant is additionally *wrong*, not just unproven. |
| **P5** — full two-field composed authority | R1 index and R3/R4 ordinal carried separately, mapped by an explicit proof record, `ORDINAL_DISPLACEMENT` expressible | everything P2 proves, plus displaced and non-video-preceded layouts | Strongest *representational* safety | Is the design §6/§11 target; blocked on **A-5 + A-6 + IT-3 (`compose_temporal_authority`)** | A-5, A-6, A-1 composition placement | **Eventual target, but not the A-7 decision itself.** A-7 can be decided as "P2 predicate" *before* P5's representation exists, because positional equality keeps `k == j`. |

**Matrix conclusion.** The A-7 decision that has to be made is: *"is per-file verified positional `tkhd.track_ID` identity the accepted mapping rule (P2), with everything unproven still refused (P1 branch)?"* It is **not** "should we start trusting ordinals" (P4, rejected) and **not** "should we build the two-field composed authority" (P5, A-6/A-5, a separate and larger decision).

---

## §7 Accepted / refused identity predicates

### 7.1 Accepted predicate — `ID-ACCEPT-POSITIONAL-TRACK-ID` (`P2`)

Given (a) the probe artifact `P` bound to source bytes `B` with `sha256(B) = P.source_bytes_sha256`, (b) the container parse of the **same** `B`, and (c) the selected FFprobe global index `k`, accept iff **all** hold:

1. **Bound evidence, with a named mode** — *either* (i) `named_bytes_remeasured`: the refinement byte-authority resolved the named source, re-hashed to the declared digest, and the container facts are the ones re-derived from those bytes (`refinement.py:56-120`; `container.py:205-283`, esp. the re-parse at `:262-275`), *or* (ii) `persisted_measurement_artifact`: a persisted artifact whose declared byte source resolves and whose facts reproduce exactly (`container.py:205-283`). A bare probe JSON with **no** declared digest is not bound evidence (`B-3`-relevant; independent review **B2**).
2. **Cardinality identity** — `len(P.streams) == len(direct moov/trak children of B)`; no trak is unexposed, no stream is trak-less.
3. **Structural `tkhd` validity, every position `i`** — every direct `moov/trak` has exactly one direct `tkhd` child; **the box header form is the canonical 8-byte form (`size != 1`)** — a large-size (`size==1`) `tkhd` is **refused** (`R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED`), because it shifts the payload by 8 bytes and a box-relative `+20` read would land on `creation_time` (`R-24`, measured witness); `tkhd` version ∈ {0,1}; box length ≥ 92 (v0) / ≥ 104 (v1); the version-appropriate `track_ID` offset lies inside the box; the box is size-consistent with its parent. **The only permitted box reader is `container.py:60-73` `_boxes`, whose payload start is header-aware** (`pos+header`, `header ∈ {8,16}`).
4. **Identifier validity, every position `i`** — `tid_i := tkhd.track_ID` satisfies `0 < tid_i < 0xFFFFFFFF` (excludes the `0x0` fixture value, `E-3`, and the missing-`tkhd` sentinel / legal-max collision, `E-7`).
5. **Probe identifier validity, every position `i`** — `P.streams[i].id` exists, is a canonical lowercase `0x` hex string, and `int(id_i, 16)` is in the same strict range.
6. **Positional identity, every position `i`** — `int(P.streams[i].id, 16) == tid_i`. This is the per-file *field*-identity proof: it is *not* `id == i`, and it deliberately admits reversed ids (`E-5`). **Residual assumption, which must be stated wherever this is reported:** ffprobe's `streams[i].id` is produced by libavformat's `mov` demuxer reading `tkhd.track_ID` of *its own* trak at the same position (`E-1`); that attribution rule is a *demuxer implementation property*, not an independent measurement, and it is exactly the kind of property `§7.3` refuses to treat as evidence on its own. It is admitted here **only** because it is corroborated per-file by the container-side value at the same position, which no synthetic or documented ISO-BMFF shape in `E-23` contradicts.
7. **Uniqueness** — the `tid_i` are pairwise distinct (with 2+6 this makes the correspondence a bijection).
8. **Guarded selection** — `0 <= k < len(traks)`; `traks[k].handler == b"vide"`; `P.streams[k].codec_type == "video"`; `P.streams[k].index == k`.
9. **Timing authority** — the published timing facts are `traks[k]`'s, re-measured from `B` by the existing byte-authority path (`container.py:205-283`), with `media_timescale` and full `pts_ticks` unchanged.

Then, and only then: `stream_index := k` is simultaneously (i) the FFprobe global stream index and (ii) a **proven** all-`trak` ordinal. `k == j` is *established evidence*, never an assumption, which is exactly why the single-integer artifact remains truthful. **Trust label (mandatory):** "the ordinal correspondence was verified at bind time by positional `tkhd.track_ID` identity — two independent *parsers* (the repo's box reader and libavformat) reading the **same** field in the **same** bytes. It is **not** an ordinal assumption; it is **also not** independent corroboration from a second evidence source, and **must not** be described as a second demuxer confirming the first (`§11.4`)."

### 7.2 Refused predicates

Every one fails closed to **refusal** (never to acceptance, never to a guessed mapping).

| Predicate | Condition | Required behaviour |
| --- | --- | --- |
| `R-ID-REFUSE-NO-TKHD` | `tkhd` missing, duplicated, truncated, or interior to `trak` rather than direct child | refuse (`E-9`, `E-8`) |
| `R-ID-REFUSE-TRACK-ID-UNUSABLE` | any `tid_i ∈ {0, 0xFFFFFFFF}` or outside `1..2^32-2` | refuse (`E-3`, `E-7`) |
| `R-ID-REFUSE-TRACK-ID-DUPLICATE` | two or more `tid_i` equal | refuse (`E-6`; `id` is not identifying by itself) |
| `R-ID-REFUSE-PROBE-ID-UNUSABLE` | `id` missing / non-hex / non-canonical / out of range | refuse (a missing `id` is *not* an argument for UoT unless `P2u` alone is granted) |
| `R-ID-REFUSE-COUNT-MISMATCH` | `len(streams) != len(traks)` | refuse |
| `R-ID-REFUSE-POSITIONAL-MISMATCH` | any `int(streams[i].id,16) != traks[i].track_ID` | refuse — this is the displacement / dropped-trak signature |
| `R-ID-REFUSE-SELECTED-NOT-VIDEO` | `codec_type != "video"` or `handler != b"vide"` at `k` | refuse |
| `R-ID-REFUSE-ORDINAL-OUT-OF-RANGE` | `k < 0` or `k >= len(traks)` | refuse |
| `R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED` | a direct `tkhd` uses the large-size form (`size == 1`) or any non-canonical header | refuse (`R-24`; a naive offset read is provably wrong) |
| `R-ID-REFUSE-EDIT-LIST-UNSUPPORTED` | an `edts/elst` with an empty edit (`media_time = -1`) or otherwise outside the parser's single non-negative entry (`container.py:130`) | refuse — currently *untyped*: the parser raises a bare `ValueError` through `parse_iso_bmff_timing` |
| `R-ID-REFUSE-SELECTION-AMBIGUOUS` | no explicit `k` was supplied and 2+ streams are `codec_type == "video"` (or 2+ traks are `vide` timing traks) | refuse — `None` may auto-resolve **only** a sole video stream |
| `R-ID-REFUSE-EVIDENCE-NOT-BOUND` | digest/byte-authority failure | refuse (existing path) |
| `R-ID-REFUSE-NOT-AUTHORIZED` | governing contract still unresolved | **refuse** — the state this packet leaves in force |
| `R-ID-REFUSE-DISPLACEMENT-UNREPRESENTABLE` | mapping proven but `k != j` (unreachable under positional equality; reserved for `P5`) | refuse with a distinct reason; never silently bind |

### 7.3 Non-predicates (explicitly not evidence)

`stream_count == trak_count` alone; `k == j` alone; "all preceding streams are video"; handler/codec-type sequence equality; `ffprobe` 1-stream-per-trak emission order (`E-4`); `format.duration`; nominal FPS; "it worked on every synthetic file" (`E-23`); any value read from Gate-0's `id`-suppressed probe route (`E-22`).

### 7.4 Case-class outcomes that the predicates must not blur

- **Identical characteristics, distinct `track_ID`s ⇒ ACCEPT.** This is the case that justifies `P2` over `P2u`: alternate/duplicate renditions are indistinguishable by codec, dimensions, timescale, or duration, and *are* distinguishable per file by position-wise `track_ID` identity.
- **VFR / source-native PTS.** The predicate changes **no** timing fact: the published `pts_ticks` stay the parser's sorted presentation PTS in `mdhd` ticks (`container.py` unchanged), the timebase stays `(1, media_timescale)`, and VFR classification stays where it is (`gate3/temporal.py:22`). No seconds×FPS derivation, no resampling, no reordering (`§11`).
- **Source immutability.** The predicate is a *read-only* function of the same digest-bound bytes; it must never write, normalize, remux, or "repair" the container (`refinement_adapter.py:164`,`:268-270`; `container.py:201`).

---

## §8 Synthetic RED acceptance matrix

"Current" = measured at base `7b72e2b3` (container-parse behaviour re-confirmed by the Lead; refinement behaviour read from code and from the four pinned tests, not re-executed here — marked `CODE-STATE`). Rows marked `BLOCKED` cannot be constructed with today's fixture writers.

| # | Construction (synthetic only) | Expected under `P2` | Expected refusal reason | Current at base | Class |
| --- | --- | --- | --- | --- | --- |
| **R-01** | 1 trak `vide`, patched `track_ID=1`, `id="0x1"`, `k=0` | **ACCEPT** (count 1/1, positional match) | — | binds today (`stream_count==1`) but **without** proof | **MEASURED** (pin `test_single_trak_explicit_selection_still_binds` PASSES) |
| **R-02** | `soun(1) + vide(2)` (audio first), `k=1` | **ACCEPT** — this is the canonical OQ-1 case | — | **REFUSES** (`stream identity is unproven`), pinned by T1 | **MEASURED** (pin T1 PASSES at base) |
| **R-03** | 2×`vide` ids `1,2`, `k=0` | **ACCEPT** | — | **REFUSES**, pinned by T2 | **MEASURED** (T2[0] PASSES) |
| **R-04** | 2×`vide` ids `1,2`, `k=1` | **ACCEPT** | — | **REFUSES**, pinned by T2 | **MEASURED** (T2[1] PASSES) |
| **R-05** | 3 traks `vide(1), vide(2, empty stts), vide(3)`, `k=2` | **ACCEPT** (ffprobe emits the empty trak as a stream: `[(0,'video','0x1'),(1,'video','0x2'),(2,'video','0x3')]`) | — | parser can select ordinal 2; adapter refuses `stream_count==3>1` | MEASURED (parser + ffprobe) |
| **R-06** | `soun(1), zzzz(2), vide(3)`, `k=2` | **ACCEPT** (unknown handler still exposed: `[(0,'audio'),(1,'data'),(2,'video')]`) | — | refuses (`stream_count==3`) | MEASURED (parser + ffprobe) |
| **R-07** | any multi-trak, all `track_ID=0` (i.e. **every fixture produced by `fixturegen` today**) | **REFUSE** | `TRACK_ID_UNUSABLE` | refuses (for the *wrong* reason: count) | MEASURED |
| **R-08** | duplicate `track_ID` (patched `1,1`) | **REFUSE** | `TRACK_ID_DUPLICATE` | refuses (count) | MEASURED (ffprobe tolerates it) |
| **R-09** | `track_ID = 0xFFFFFFFF` (legal max, indistinguishable from the missing-`tkhd` sentinel) | **REFUSE** | `TRACK_ID_UNUSABLE` | **REFUSES** today only via the ordinal-count guard — measured: `E-7` | MEASURED |
| **R-10** | trak with **no** `tkhd` box | **REFUSE** | `NO_TKHD` | container parse still binds → **latent gap**; ffprobe emits `id 0xffffffff` (`E-8`) | **BLOCKED** — needs `S2` builder |
| **R-11** | malformed/short `tkhd` (box size 8) | **REFUSE** | `NO_TKHD` (structural) | parser never reads `tkhd`, so it binds; ffprobe reads the next box type as `track_ID` (`E-8`) | **BLOCKED** — needs `S2` builder |
| **R-12** | reversed ids: `trak0=2, trak1=1` → streams `[id 0x2, id 0x1]` | **ACCEPT** (positional match; proves the rule is not `id==k`) | — | refuses (count) | MEASURED (ffprobe) |
| **R-13** | count mismatch — a `moov/trak` FFprobe does not expose | **REFUSE** | `COUNT_MISMATCH` | unreachable in 15+ synthetic constructions (`E-23`) ⇒ **`NOT_OBSERVED`** | **BLOCKED** — needs `S2` |
| **R-14** | selected stream is `audio` (bad caller) | **REFUSE** | `SELECTED_NOT_VIDEO` | refused earlier, by the container selector (`container.py:149`) surfaced through `refinement_adapter.py:185` | MEASURED (5 namespace pins) |
| **R-15** | selected trak handler `soun` at ordinal `k` | **REFUSE** | `SELECTED_NOT_VIDEO` | container raises "not a video timing trak" | MEASURED (parser) |
| **R-16** | `k` out of range (`k=len(traks)`) | **REFUSE** | `ORDINAL_OUT_OF_RANGE` | container raises "no timing-bearing trak" | MEASURED (parser) |
| **R-17** | audio-only container | **REFUSE** | `SELECTED_NOT_VIDEO` | container raises "no timing-bearing video trak" | MEASURED (parser) |
| **R-18** | fragmented MP4 (`moov` traks + `moof/trun`) | **REFUSE** | `TRACK_ID_UNUSABLE` / container-side unsupported | parser finds no `moov`-resident `stts`; ffprobe *does* report ids, so a naive predicate would accept | MEASURED (ffprobe) / CODE-STATE (parser) |
| **R-19** | non-ISO container (e.g. Matroska) | **REFUSE** | container parser rejected | existing parser-rejection path; not executed here | **NOT OBSERVED AT BASE** (out of scope) |
| **R-20** | sole-video multi-trak with `None` selector | **REFUSE unless `P2` proves the pairing** | `NOT_AUTHORIZED` today | **REFUSES** at the request dataclass: `refinement_request.py:24` requires an `int` selector and the adapter always supplies one, so `container.py:151`'s sole-video branch is **unreachable** from the adapter; the live unproven bind is `R-01` | CODE-STATE |
| **R-21** | preview path: a container-measurement evidence artifact (ordinal) supplied where the selector (FF index) is expected, audio-first file | **REFUSE** (explicit namespace reason) | `STREAM_MISMATCH` (exists) / typed reason | **no cross-namespace acceptance path exists** (E-15); only a *detection* gap remains (G-4) | CODE-STATE / partly BLOCKED (needs a container-fact evidence producer) |
| **R-22** | snapshot seal of a multi-trak explicit selection | **REFUSE** unless `P2` proof present | `NOT_AUTHORIZED` | **seals it** (E-16, G-6) | CODE-STATE |
| **R-23** | snapshot seal whose `stream_identity_derivation` is not one of the two parser constants (e.g. a hand-written "explicit ordinal" string) | **REFUSE** (`SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`) | seals it (`source_snapshot.py:810` accepts any non-empty string) | **seals it** (`G-6`, `E-16`) | CODE-STATE |
| **R-24** | `tkhd` written as a **large-size** box (`size==1` + 64-bit `largesize`), so the payload starts 8 bytes later and a naive `box-relative +20` read lands on `creation_time` | **REFUSE** | `TKHD-HEADER-UNSUPPORTED` | **not expressible** today — no `tkhd` is read at all; witness built in `/tmp`: `creation_time=5`, `track_ID=5`, ffprobe `id 0x5`, naive +20 = 5 | **MEASURED** (witness) / BLOCKED (needs `S2`/`S3`) |

**Minimum falsifiability set** (the smallest set that would actually falsify `P0`-only safety and prove the predicate does work — i.e. the proof-bearing rows, not the defence-in-depth ones): `R-01`, `R-02`, `R-07`, `R-08`, `R-09`, `R-12`, `R-13`, `R-21`, plus the new `R-24`. `R-13` and `R-24` require `S2` builders first. Independent review **B3**. Everything else is defence-in-depth.

**Fixture prerequisite.** Rows `R-01..R-09`, `R-12`, `R-20` need only `fixturegen.py:21` corrected to write a conformant `tkhd` (spec field order, nonzero unique `track_ID`, real `duration`). Rows `R-10`, `R-11`, `R-13` need new builders. No row requires real media; `R-19`/`R-21`-on-real remain `NOT_OBSERVED` under the standing prohibitions.

---

## §9 Minimal implementation task packet

**Nothing here is authorized.** The packet exists so that, once the A-7 disposition is made, the work is bounded and does not silently become a redesign.

Sequence is dependency-ordered. Each slice has one exclusive writer, an exact write scope, a stop condition, and a trust label.

### S0 — this packet (docs-only) — **AUTHORIZED, DELIVERED**

Exclusive writer: Lead. Write scope: this file + `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/**`. **Non-goal:** any behaviour, fixture, schema or Gate change. **Trust label:** "a dated disposition; not mutable truth; re-verify every `path:line` at the acting base."

### S1 — refusal-surface hardening (optional; *not* a current safety hole) — `BLOCKED_ON_EXPLICIT_ACK`

**Reframed after Lead re-verification.** The original justification ("close the unguarded preview acceptance") is falsified (`E-15`): no unguarded acceptance exists on the guarded path, and the preview/verifier comparisons are FF↔FF by construction. What remains is (i) a **detection gap** (`G-4`/`G-5`) and (ii) a **seal-side vocabulary gap** (`G-6`: `source_snapshot.py:810` accepts any non-empty derivation string). This slice therefore adds refusal *where a container-measurement payload meets a selector* and validates the sealed derivation vocabulary against the parser constants — with **no** new acceptance and **no** new schema. Exclusive writer: one lane. Write scope: `src/vip_fvs/real_preview_verifier.py` (`_evidence_facts` branch A + `:375`), `src/vip_fvs/source_snapshot.py` (vocabulary check only), `tests/vip_fvs/unit/test_real_preview_verifier_qc.py`, `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py`, plus one new focused test file. **Input correction (independent review M3):** neither `stream_identity_derivation` nor `stream_count` exists in the *persisted refinement record* (`refinement.py:612-635`; the record's `method` names `named_bytes_remeasured` / persisted-artifact modes). S1 must therefore **re-parse from `byte_authority.container_path`**, read-only and fail-closed, and **refuse records that declare no container path** rather than treating the absence as "nothing to check". **Frozen paths explicitly out of scope:** `src/gate3/**`, `schemas/**`. Stop-and-report guard: *if validating the derivation vocabulary would add or rename a v2 body key, stop — the v2 key set is closed by A′-7 D-2 and renaming is `A-5`; if it would change a receipt shape, stop — that is S4.* Required logic (fail-closed, in order): (1) bind the same digest before any comparison; (2) if a container-derivation payload is supplied, require `stream_count == 1` and `derivation == sole_timing_bearing_video_trak` before allowing its `stream_index` to be compared with a selector, otherwise refuse with the existing `stream identity is unproven` prefix; (3) require the sealed `stream_identity_derivation` to be one of the two parser constants, else `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`; (4) never fall through to a comparison. Refusal mapping: **existing names only** (A-5 stays `PENDING`). Acceptance tests (RED first): `R-20`, `R-21`, a new `R-23` (seal vocabulary), plus a GREEN re-run of the four existing namespace pins. **Trust label:** "refusal-only; proves *nothing* was mapped — it only proves that where a namespace was unproven, nothing was bound." **Non-goal:** not A-7 resolution; IT-8 stays `PARKED_BLOCKED`; must never be reported as closing A-7.

### S2 — fixture conformance + missing builders — prerequisite for every positive row

Exclusive writer: one lane. Write scope: `src/gate3/fixturegen.py`, `tests/gate3/**` (new fixture tests only). Requires **an explicit grant for a `src/gate3/**` delta** (the subtree is `NO DELTA` today; `A′-7` D-2 line 27 forbids changing `container.py`, not `fixturegen.py`, but the subtree policy is the binding constraint). Required changes: (1) `_tkhd` writes spec-order fields with an explicit nonzero unique `track_ID` parameter and real `duration`; (2) `build_multi_trak_mp4` passes distinct `track_ID`s; (3) new builders for "trak without `tkhd`", "short/malformed `tkhd`", "reversed ids", "3-trak `vide/soun/vide`", "duplicate `track_ID`"; (4) `RECIPES` gain those shapes and at least one test **consumes** them (`G-9`). Stop-and-report guard: *if a conformant fixture changes any existing pin's expected outcome beyond `R-01..R-04`'s documented flips, stop and report.* Acceptance tests: fixture-shape assertions + `E-1`/`E-5` re-measurement as an executable probe test. **Trust label:** "synthetic fixtures only; `track_ID`s are constructed, not observed."

### S3 — `tkhd` fact + predicate module — `BLOCKED_ON_A6_PLACEMENT` + `BLOCKED_ON_A7_ADOPTION`

Exclusive writer: one lane. Write scope: `src/gate3/stream_identity_mapping.py` (new), `tests/gate3/test_stream_identity_mapping.py` (new). Depends on S2. **Frozen paths out of scope:** `src/gate3/container.py`, `src/vip_fvs/source_snapshot.py`, `schemas/**`, `src/vip_fvs/real_source_probe.py`. Required logic: (1) parse `moov/trak` → per-trak direct-`tkhd` structural validation (version, size, bounds, uniqueness) — a *new* reader, no change to `parse_iso_bmff_timing`; (2) canonical hex parse of probe `streams[i].id`; (3) the nine `ID-ACCEPT-POSITIONAL-TRACK-ID` checks in order, each returning a named state from §7.2; (4) function shape: `(probe_artifact_with_declared_digest_and_stream_ids, bound_container_path_or_bytes, declared_digest, k) -> state`; **no clocks and no `ffprobe` invocation**, but check (9) requires the existing path-based re-measure, so a pure in-memory `(probe_json, bytes, k)` signature cannot express check (1) (**independent review M2**); if a caller cannot supply the declared digest, refuse — do not default it; (5) no caller wired. Stop-and-report guard: *if any check needs a field the probe artifact does not already carry, stop — that is a probe/schema change, a larger slice.* Rejected alternative in this slice: placing the reader in `src/vip_fvs/` (would satisfy "frozen subtree" but creates a second container parser and duplicates byte-authority logic; admissible only if A-6 is denied). **Trust label:** "a predicate, not an enforcement; no production path consults it yet."

### S4 — bind-time adoption — `BLOCKED_ON_A7_ADOPTION` + optional `A5`/schema

Exclusive writer: one lane. Write scope: `src/vip_fvs/refinement_adapter.py`, `tests/gate3/test_stream_namespace_safety.py` (amended pins), `tests/vip_fvs/**` (new). Depends on S3. Required logic: (1) compute the predicate from the byte-authority-resolved bytes **before** the current count guard; (2) `ACCEPT` ⇒ proceed, but keep `stream_index` semantics unchanged (positional equality guarantees `k == j`); (3) any `REFUSE` state ⇒ refuse with the existing `RefinementRefusal` face and a stable reason token appended to `stream identity is unproven:`; (4) delete the now-redundant `stream_count > 1` heuristic **only** when replaced by a strictly stronger check; (5) never upgrade the derivation label without a separate decision. Stop-and-report guard: *if recording the proof (rather than re-deriving it) is required by review, stop — that is an A′-7 D-2 successor schema amendment, not S4.* **Trust label:** "accepts only verified positional identity; the mapping proof is re-derivable from the same digests and is **not yet stored**." **Non-goal:** `ORDINAL_DISPLACEMENT` (unreachable), two-field composed authority, IT-8.

### S5 — composed-authority representation — `BLOCKED_ON_A5 + A6 + IT-3`

Out of this decision's scope; listed only to bound it. Carries both indices, an explicit proof record, and the `STREAM_IDENTITY_DIVERGENCE` / displacement codes.

**Global STOP conditions (any one ⇒ stop and report, do not widen):** editing `src/gate3/container.py`; editing any `schemas/**` or sealed v1/v2 key set/value semantics; adding a probe flag or a `-select_streams` invocation; changing plan/review-bundle/receipt shapes; touching Gate-0 probe allowlists; any real/protected media; any Gate promotion; any merge.

---

## §10 Authority split

### A. Covered by current Owner authority (already decided; not re-requested)

| # | Decision | Source |
| --- | --- | --- |
| A-1 | Refusal-only may be implemented as the interim rule; a guessed mapping must never be accepted. | `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:29` (the A-7 `(c)` row); the PR-#183 test docstring restates it but is not itself authority |
| A-2 | PR #183's refusal must not be weakened; no positive mapping is accepted today. | WBS `:252`; handoff block |
| A-3 | `src/gate3/container.py` must not be altered; sealed v2 is a closed 20+1 key set whose `stream_identity_derivation` explicitly does **not** prove FFprobe equality. | `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:24,27,32` (Owner-approved bounded decision) |
| A-4 | A-7 remains `(c) PENDING`; IT-8 stays `PARKED_BLOCKED`; "do not invent a mapping". | WBS `:252`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` A′-7/A-7 checkpoint (the WBS `:7` line speaks to IT-8's obstacles, not to this authorization) |
| A-5 | `src/gate3/**` and `tests/**` take no delta from a docs-only disposition packet. | `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md:47` ("No edits under `src/gate3/**`") + `src/gate3/AGENTS.md` ("T1–T11 are frozen"); `src/gate3/AGENTS.md` states no no-delta rule of its own |
| A-6 | Documentation-only preparation of A-7 decision packets is named as a READY action, and A-7 refusal-only negative tests are named as an authorized parallel lane. | `docs/project/CHATGPT_CONTINUITY_START_HERE.md:137` (canonical A-7 wording) and `:146` (READY list) — continuity guidance, not a behavioural grant |

### B. Requires an exact contract-owner disposition (cannot be inferred)

| # | Decision requested | Why it cannot be inferred |
| --- | --- | --- |
| **B-1** | **Adopt `P2` (verified positional `tkhd.track_ID` identity) as the accepted A-7 mapping rule**, with `R-ID-REFUSE-*` as the fail-closed branch. | This *is* the A-7 decision; design §18 explicitly declines to resolve it; matrix verdict `(c) PENDING`. |
| **B-2** | Placement of the new `tkhd` reader: a new `src/gate3/` module (preferred) versus a `src/vip_fvs/` module (avoids the frozen subtree at the cost of a second container parser). | A-6 `(c) PENDING`; the design names only `composed_temporal.py`, not this reader. |
| **B-3** | Whether the mapping proof must be **stored** (schema/`stream_identity_derivation` value amendment; A′-7 D-2 successor) or may be **re-derived** from the same digests at every consumption point. | Either answer changes an Owner-approved closed contract; D-2 fixed the seven keys and the derivation semantics. |
| **B-4** | Whether granular refusal **states** (`R-ID-REFUSE-*`) need typed codes now, or a single stable message prefix suffices until A-5. | A-5 `(c) PENDING`; the code namespace is an Owner-level item. |
| **B-5** | Whether the **refusal surface** should be hardened before A-7 resolves (`S1`: refuse a container-measurement payload meeting a selector; validate the sealed derivation vocabulary), and whether tightening the seal may change which artifacts bind. | `E-15` shows no live acceptance hole, so this is defence-in-depth, not a fix; it would refuse artifacts that bind today (`source_snapshot.py:810`) and the interim rule authorizes refusal *code*, not an open-ended refusal-surface change. |
| **B-6** | Whether `P2u` (two-sided video uniqueness) may be admitted as a **strict subset** where `id` is unusable. | Needs a new `video_trak_count`-over-all-traks fact; changes what "sole video" means relative to `container.py:151-154`. |
| **B-7** | Whether a `src/gate3/fixturegen.py` delta is granted (conformant `tkhd`), given the subtree `NO DELTA` policy. | Subtree policy; also changes the bytes of four pinned fixtures. |
| **B-8** | Whether Gate-0's `id` suppression (`src/gate0/media/probe.py:43-56,66`) is in remit at all. | Gate-0 is a separate contract; this packet treats it as out of scope. |

### C. Explicitly **not** authorized / not inferable from this packet

C-1 any acceptance in `src/`; C-2 any change to `src/gate3/**`, `tests/**` or `schemas/**`; C-3 any new refusal code namespace; C-4 any probe-argv change; C-5 any real/protected media, model, provider, render/export; C-6 any Gate promotion or WBS checkmark; C-7 any merge to canonical `main`; C-8 any claim that IT-8 is unblocked.

### D. Acceptance evidence that would be required for `S1..S4`

D-1 RED observed before GREEN, per row, at the acting base; D-2 exact refusal reasons asserted, never a bare "raises"; D-3 the four existing pins re-run and their disposition recorded; D-4 byte-for-byte digest binding of every fixture used; D-5 a re-measurement transcript for `E-1`/`E-5` executed in-suite (not a one-off shell command); D-6 explicit statement of what the slice does **not** prove.

---

## §11 Label and evidence discipline

1. `MEASURED` is reserved for executed observations; anything read from source is `CODE-STATE`; anything not executed here is `NOT_OBSERVED`.
2. The ordinal↔index equality is **`NOT_OBSERVED` for real media** and *unproven* for synthetic media — never "verified" (`E-23`).
3. Never compare domains: a container `traks_index` and an FFprobe `index` are different typed domains even when the integers are equal.
4. Never describe a re-derivable proof as a stored proof, or a second read of the same bytes as an independent demuxer.
5. Never report `P2` acceptance as IT-8 progress, as composed-authority completion, or as A-5/A-6 progress.
6. Derived values (`duration_consistency`, tail extent) stay derived; the mapping predicate adds no new derived media fact.

---

## §12 Six-cycle iterative refinement

| Cycle | What was challenged | Change forced on this packet |
| --- | --- | --- |
| **1** | First draft proposed "count equality + handler sequence" as a cheap positive rule. | **Rejected.** `E-5`/`E-23` show those are demuxer implementation properties, and `E-5` shows an `id == k` variant is actively *wrong*. The admissible class collapsed to per-file value identity. |
| **2** | "Then just use `track_ID` equality (`id == k`)." | **Rejected.** Correct predicate is *positional* `streams[i].id == traks[i].track_ID`; this is what makes reversed ids (`R-12`) legal and keeps `k == j`, preserving the single-integer artifact. |
| **3** | Assumed the container side already exposed `track_ID`. | **Falsified** (`E-9`): the parser never reads `tkhd`; `fixturegen.py:21` writes `track_ID = 0`. This created `G-1`/`G-3` and demoted the "cheap slice" to S2+S3, not a one-file change. |
| **4** | First cycle claimed the preview path *consumes* an unproven ordinal↔index assumption (`local_preview.py:685`). | **Falsified by Lead re-verification** (`E-15`): both sides there are the FFprobe namespace, because `real_source_service.py:634` publishes `probe.selected_stream_index`. Finding **demoted** from "live unguarded acceptance" to a *detection* gap (`G-4`/`G-5`); `S1` narrowed from "close the preview hole" to "seal-side vocabulary + conditional cross-namespace refusal"; `R-21` restated. |
| **5** | Assumed acceptance would need a new schema field. | **Partially retracted.** Positional equality forces `k == j`, so the *value* needs no schema change; only *recording the proof* would (`G-8`), and that is re-derivable. Hence `B-3` is a genuine either/or, not a hard blocker. |
| **7** | Independent adversarial review (`SHIP_WITH_FIXES`). It found a live TR↔FF gate in bundle validation (`B1`), an unconstrained `tkhd` header form that can fabricate a proof (`B2`), and three wrong "current at base" rows plus a wrong minimum falsifiability set (`B3`). | `E-15`/`G-4`/`P0` rescoped; §7.1 gained the named evidence mode, the canonical-header requirement and the `id`-attribution residual assumption; `§7.2` gained `TKHD-HEADER-UNSUPPORTED`, `EDIT-LIST-UNSUPPORTED`; `§7.4` added; `R-24` added; `R-09..R-14`, `R-18..R-20` and the falsifiability set rewritten; `S1`/`S3` inputs corrected; authority citations de-sloppified. |
| **6** | Adversarial pass: "is `P2u` just a weaker `P2` you can ship sooner?" and "is `P0` still defensible?" | `P2u` is a strict subset and needs its own new fact (`B-6`), so it is **not** cheaper in authority terms — removed from the recommended path, kept as an admissible fallback. `P0` remains **in force** because nothing in this packet is authorized — and it is documented as **coextensive on the adapter path** (Lead-verified: no live unproven acceptance), with the residual risk being *detection* (`G-4`/`G-5`) and *seal vocabulary* (`G-6`), not silent acceptance (`E-15`). |

---

## §13 Provenance, sources and independent review

**Governing documents read at the base.** `AGENTS.md` (+ nested `src/gate3/AGENTS.md`); `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` (`:7,:13,:252,:253`); `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (A′-7/A-7 checkpoint); `docs/project/CHATGPT_CONTINUITY_START_HERE.md:137,146,148`; `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md` (`:28,:29,:38`); `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md` (`:24,:27,:32,:44,:45,:47`); `docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md` (§6, §7, §8, §10–§13, §18); `docs/decisions/2026-10-25-g3-g4-terminal-tail-disposition.md` (structure precedent).

**Evidence lanes (file-backed, uncommitted at time of writing).**
`docs/agent-runs/2026-10-25-g3-a7-positive-mapping/lanes/a-ffprobe-identity.md` (FFprobe routes, argv, retained `id`, measured equality result);
`.../b-container-identity.md` (container/snapshot/fixture/refinement identity map);
`.../c-consumers-tests.md` (downstream consumers, artifact comparisons, test homes, fixture dead-recipes);
`.../d-measured-ffprobe.md` (17-shape `id`/`index` experiment, sentinel/duplicate/malformed results, `_tkhd` defect).

**Lead re-measurements recorded in this packet.** `E-1` (byte-patch `track_ID` 0→17 ⇒ `id "0x11"`), `E-3` (fixture `id "0x0"`), `E-11` (multi-trak patched ids `1,2` ⇒ `"0x1","0x2"`), `E-23` (3-trak `vide/vide(empty)/vide` and `soun/zzzz/vide` ⇒ one ffprobe stream per trak, ordinals preserved). Commands used `/opt/homebrew/bin/ffprobe` 9.0.2 and `src/gate3/fixturegen.py` builders; all bytes synthetic and generated under `/tmp`.

**Verification receipts (all `MEASURED` at base `7b72e2b3`, 2026-10-25, Python 3.14.9, goal-local env).**
- Namespace pins: `PYTHONPATH=experiments:src:. python -m pytest tests/gate3/test_stream_namespace_safety.py -v` → **5 passed** (`T1`, `T2[0]`, `T2[1]`, `T3`, `T4`).
- Suites: `PYTHONPATH=experiments:src:. python -m pytest tests/gate3 tests/vip_fvs -q` → **1223 passed, 1 xfailed** (the `xfail` is the A-12/IT-6 tail tripwire, not a namespace test). This supersedes the handoff's unverified `1218 passed, 1 xfailed`.
- Predicate: **14**-case synthetic probe, **7 ACCEPT / 7 REFUSE**, each on its intended `§7.2` state (`E-27`); harness intentionally not committed. Reader caveat recorded in `E-27`.
- Large-size `tkhd` witness (review **B2**): `size==1` + 64-bit `largesize`, `creation_time=5`, `track_ID=5` ⇒ `ffprobe` exit 0 with `id 0x5`, naive box-relative `+20` = 5 while the true `track_ID` is at header-aware `payload+12` = 5. Reproduced by the Lead in `/tmp`; drives `R-24` and §7.1(3).
- `bash scripts/verify-workspace.sh` → 4 failures, **all pre-existing and environment-only** (branch is not `main`; `py_compile` cache write denied by the sandbox; `build-reference-pack.py --check` requires absent `external/` checkouts; the local-only `prototype/.env.local` does not exist in a fresh worktree). No failure is attributable to this docs-only packet, and the verifier passes no test suite.

**Independent adversarial review.** `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/lanes/e-adversarial-review.md` (217 lines, read-only lane, single write scope). Verdict **`SHIP_WITH_FIXES`**; P2 was upheld as the right answer to A-7. It forced the following corrections, all applied above: **B1** a live cross-namespace equality gate at `review_bundle.py:360` (the packet had called it same-namespace and `P0` "coextensive") ⇒ new `E-15`, new §4 bundle row, `G-4` severity raised; **B2** the unconstrained `tkhd` header form (large-size witness ⇒ false proof) ⇒ §7.1(1)/(3) tightened, new `R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED`, new `R-24`; **B3** `R-20`'s "accepts without proof" was wrong (`refinement_request.py:24` requires an `int` selector, so the sole-video branch is adapter-unreachable) ⇒ `R-20`, `R-14`, `R-18`, `R-09..R-13` and the minimum falsifiability set rewritten; **M1** the `id`-attribution residual assumption is now stated in §7.1(6); **M2** S3's signature cannot express check (1); **M3** S1 must re-parse from `byte_authority.container_path` because the record has no `stream_identity_derivation`/`stream_count`; **M4** only one pin flips; **M5** `G-9` split; **M6** §7.4 added (identical-characteristics ACCEPT, VFR/PTS, immutability) plus `R-ID-REFUSE-EDIT-LIST-UNSUPPORTED`; **M7/M8** evidence-row labels and the `E-17`/`E-18`/`E-22` code-path errors corrected; **m1–m6** authority-citation fixes above. Unaudited by the review lane: `S5`, the 22-row RED rows it did not name, and the lane-A/B/C/D memos' own internal claims.

**Premise correction (prior art).** The composition design asserts at `:158`, `:306`, `:373`, `:428`, `:439` that the container selector addresses the *N-th timing-bearing `vide` trak*. `src/gate3/container.py:165-170` does the opposite: `traks_index` is the ordinal among **all** direct `moov/trak` children, assigned *before* the timing filter, and `stream_count` counts all traks. This packet follows the code (§2), but the divergence should be recorded because it reframes A-7's residual risk: on ISO-BMFF/`mov` inputs ffprobe emits one stream per trak **in trak order**, so `k == j` for far more shapes than the design's premise implies; what remains genuinely unproven is `id` *usability* (sentinel/duplicate/malformed/large-size) and *payload attribution*, not namespace drift. Related uncited prior art: `docs/agent-runs/2026-10-25-g3-it7-it8/it7-multiplicity-and-it8-parked.md`; `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/it8-provenance-handoff.md`; `docs/agent-runs/2026-10-25-g3-cprime-v1/independent-review.md`; `docs/agent-runs/2026-10-25-g3-it0-ffprobe9/it0-authority-trace-and-verification.md`.

**Re-verify every line reference against live `main` before acting. This packet is a dated disposition, not mutable truth.**
