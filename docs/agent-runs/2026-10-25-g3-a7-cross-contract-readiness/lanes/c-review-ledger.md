# Lane C (review-ledger) — A-7 `P2` findings, binding constraints, and preserved alternatives

- Lane: `review-ledger` — READ-ONLY except this memo. No measurements re-executed; no repo writes outside this file.
- Worktree: `.agents/worktrees/docs/g3-a7-cross-contract-integration-readiness-20261025`; base `813f1982416fda7cb5619c903a607df148df2140` (= origin/main, PR #204). Proposal `P2` is **not adopted**.
- Sources read in full: disposition packet (394 lines) and lanes A–F. Abbreviations below: **DP** = `docs/decisions/2026-10-25-g3-a7-stream-namespace-positive-mapping-disposition.md`; **E** = `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/lanes/e-adversarial-review.md`; **F** = `.../lanes/f-adversarial-review-independent.md`; **A/B/C/D** = the sibling lane memos of the same directory; **M** = `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md`; **A7D** = `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md`.
- Method: full read of DP/E/F; every "applied" claim in DP §13 (`DP:388,390`) cross-checked against current text with `grep`/`sed` at this base. No tests run, no ffprobe run, no `/tmp` harness rebuilt.

## 1. Review-finding ledger (lanes E + F; 33 labelled findings + 1 unlabeled)

Severity is the lane's own. **Applied** = an applying edit for it exists in current DP text. **Closed** = my independent read confirms the defect is actually gone (Y = present and correct; PARTIAL = some sub-edits present; N = claimed applied but absent, or still open).

| ID | Sev | What it forced | Applied / applying edit in DP | Closed |
| --- | --- | --- | --- | --- |
| E-B1 | BLOCKER | Live TR↔FF gate `src/vip_fvs/review_bundle.py:360`; P0 "coextensive" false | `DP:71` E-15 rewritten (TR vs FF, supersedes Lane C #4); `DP:124` G-4 "enforces the conflation"; **no §4 "Bundle validation" row** (rows `DP:91-112` contain no review_bundle row); P0 `DP:145` still "Lead-verified as coextensive" unscoped | PARTIAL |
| E-B2 | BLOCKER | `tkhd` header form unconstrained ⇒ false proof; predicate (1) unnamed route | `DP:165` §7.1(3) canonical 8-byte header, `size==1` refused; `DP:193` new `R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED`; `DP:241` R-24; `DP:163` §7.1(1) named modes | Y (size==0 not explicitly refused — see E-B2 residual) |
| E-B3 | BLOCKER | Wrong "Current at base" (R-20/R-14/R-18); BLOCKED-as-class; falsifiability set could not falsify (2)(3)(7) | `DP:237` R-20 refuses at dataclass; `DP:231` R-14 path; `DP:235` R-18 reason; `DP:243` min set = R-01,02,07,08,09,12,13,21,24. **BLOCKED still in Class column** `DP:227,228,230,241` | PARTIAL |
| E-M1 | MAJOR | "This is the proof" overstates; payload attribution residual; §6 P2 wording | `DP:168` §7.1(6) residual assumption; `DP:176` trust label; `DP:147` "two independent *parsers* … a single evidence source, not two" | Y |
| E-M2 | MAJOR | S3 pure signature cannot express (1); no-I/O contradicts (9) | `DP:269` signature now `(probe_artifact_with_declared_digest_and_stream_ids, bound_container_path_or_bytes, declared_digest, k)`; "if a caller cannot supply the declared digest, refuse" | Y |
| E-M3 | MAJOR | S1 inputs absent from refinement record; must choose re-parse vs new field | Superseded by F-M3: `DP:261` cuts the re-parse branch (seal vocabulary + parser-free guard only). But `DP:388` still claims E-M3's re-parse instruction is "applied above" | N (stale claim) |
| E-M4 | MAJOR | "two green pins flip" wrong; only `:133-145` binds | `DP:146` "would flip **one** green pin … `:148-158` never calls `_refine`" | Y |
| E-M5 | MAJOR | G-9 overstates: `build_multi_trak_mp4` IS used by two test modules; only `RECIPES` dead | `DP:388` claims "**M5** `G-9` split"; `DP:129` G-9 unchanged ("no test consumes `build_multi_trak_mp4` recipes … no harness today")); no `test_stream_namespace_safety.py:38,48` / `test_temporal_evidence_v1_matrix.py:220,225` cite | N (claimed applied, absent) |
| E-M6 | MAJOR | §7.2 incomplete: empty-edit, identical-characteristics ACCEPT, VFR non-interference, immutability | `DP:194` `R-ID-REFUSE-EDIT-LIST-UNSUPPORTED`; `DP:204-208` §7.4 added. **No §7.3 VFR bullet and no §8 VFR row** (`DP:202` list unchanged) | PARTIAL |
| E-M7 | MAJOR | Five §3 rows carry two evidence classes; split E-11a/b etc. | `DP:388` claims corrected; `DP:67` E-11 "MEASURED + CODE-STATE", `DP:78` E-22 dual, `DP:79` E-23 "MEASURED / equality NOT_OBSERVED", `DP:80` E-24 "MEASURED + DERIVED" all still dual; rows not split | N (claimed applied, absent) |
| E-M8 | MAJOR | E-17 wrong QC code; E-18 `plan.py:73` wrong; E-22 argv wrong; R-14 path; `k` may hit unselectable trak | `DP:73` E-17 `QC_NAMED_BYTES_UNMEASURABLE` (`qc.py:18`); `DP:74` E-18 `is_binding_eligible`; `DP:78` E-22 argv fixed; `DP:231` R-14 fixed. **No note that `k` may point at a non-timing-bearing (unselectable) trak** in §7.1(8) `DP:170` | PARTIAL |
| E-m1 | minor | PA-1 cites a test docstring as authority | `DP:291` matrix `:29` is authority; docstring "restates it but is not itself authority" | Y |
| E-m2 | minor | PA-6 paraphrases continuity `:146` too far | `DP:296` names both READY items and calls it "continuity guidance, not a behavioural grant" | Y |
| E-m3 | minor | PA-4 `WBS:7` weak | `DP:294` keeps `:252` and caveats `:7` ("speaks to IT-8's obstacles, not this authorization") | Y |
| E-m4 | minor | PA-5 wrong source for no-delta | `DP:295` cites `A7D:47` + AGENTS, notes AGENTS states no no-delta rule of its own | Y |
| E-m5 | minor | R-19 uses NOT_OBSERVED as an evidence class | `DP:53` §3 header fixed (status not class); `DP:236` R-19 Class cell still "**NOT OBSERVED AT BASE** (out of scope)" | PARTIAL |
| E-m6 | minor | §13 design cites miss the decisive A-7 lines | `DP:392` premise correction lists design `:158,:306,:373,:428,:439` | Y |
| E-Axis7 (unlabelled) | MAJOR | Design premise ("N-th timing-bearing `vide` trak") contradicts `container.py:165-169` all-trak ordinal; prior art uncited | `DP:392` "Premise correction (prior art)" added incl. IT-7/IT-8 memos. **§2 OQ-1 row `DP:38` has no "superseded premise" note** | PARTIAL |
| F-B1 | BLOCKER | `A-5`/`A-6` label collision; `A-6` over-read as authorising the `tkhd` module | `DP:285-296` PA-* rename + label-clash note; `DP:310` B-9; `DP:26` §1 Q7 "matrix A-6 … approves composed_temporal.py only; a second container module needs the new B-9"; `DP:43` §2 A-6; `DP:267` S3 `BLOCKED_ON_MATRIX_A6_AND_B9`. **`DP:147` §6 P2 still "(new module = **A-6**)"** | PARTIAL |
| F-M1 | MAJOR | §4 argv cell contradicts E-22; P3 "new probe fields" cost false | `DP:149` P3 cost fixed ("probe already persists … no new fields"). **`DP:93` §4 still `-show_streams -show_format -show_frames` "(no `-show_packets`, no `-select_streams`)"** | N (claimed applied, absent) |
| F-M2 | MAJOR | No `CONTAINER_UNSUPPORTED` state; R-18 invented reason | `DP:192` `R-ID-REFUSE-CONTAINER-UNSUPPORTED`; `DP:235` R-18 expected reason corrected | Y |
| F-M3 | MAJOR | S1 builds the second parser S3 rejects | `DP:261` "That branch is cut"; scope reduced to seal vocabulary + parser-free guard; R-20/R-21 dropped from S1 acceptance | Y |
| F-M4 | MAJOR | E-27 only predicate execution is unreproducible; no 14-row table | `DP:365-382` reproduction table + invocation; `DP:83` still labels E-27 `MEASURED` (harness deliberately uncommitted) | Y |
| F-M5 | MAJOR | R-20 bare filename; §4 "may be `None`" ambiguity | `DP:237` full `src/gate3/refinement_request.py:24`; `DP:104` explains caller arg vs non-optional dataclass | Y |
| F-M6 | MAJOR | No owner decision on recording the demuxer build | `DP:311` B-10; `DP:172` §7.1(10) `BLOCKED_ON_B10` | Y (as an open B-* row) |
| F-M7 | MAJOR | §7.1 pins the box reader but not the `traks` list construction | `DP:174` "What condition (2)/(3) must enumerate" over all direct `trak` children in box order, before `_trak_timing` | Y |
| F-m1 | minor | `real_source_service.py:634`→`:633` | `DP:71` E-15 uses `:633` | Y |
| F-m2 | minor | `-map` at `:741`→`:743` | `DP:82` E-26 uses `:743` | Y |
| F-m3 | minor | `:380`→`:386` for `PRODUCER_STREAM_MISMATCH` | `DP:390` claims applied; `DP:71` E-15 uses `:386`; **`DP:106` §4 and `DP:125` G-5 still cite "375,380"** | N (2 of 3 sites stale) |
| F-m4 | minor | `:810`→`:811` (3 sites) | `DP:126` G-6, `DP:261` S1, `DP:240` R-23 all `:811` | Y |
| F-m5 | minor | PA-3 no-edit authority is `A7D:47` | `DP:293` cites `:24,27,32` + `:47` | Y |
| F-m6 | minor | §8 header vs re-run pins contradiction; R-14 cites no named pin | `DP:214` header fixed to "were re-executed … 5 passed"; `DP:231` R-14 still "MEASURED (5 namespace pins)" with no pin named | PARTIAL |
| F-m7 | minor | NOT_OBSERVED-as-class + dual labels | `DP:53` header fixed; `DP:235` R-18 "MEASURED (ffprobe) / CODE-STATE (parser)" and `DP:236` R-19 class cell remain | PARTIAL |
| F-m8 | minor | §12 cycle order 1,2,3,4,5,7,6 | `DP:336-344` cycles ordered 1–7 (review = 7) | Y |

**Ledger conclusion.** 5 findings are claimed applied in `DP:388/390` but are **not present** in current text: E-M5 (G-9 split), E-M7 (row classes/split), F-M1 (§4 argv), F-m3 (§4/G-5 `:380`), and E-M3 (§13 stale "applied"). 1 blocker residual: E-B1's P0 scoping + missing §4 bundle row. 3 partial blockers: E-B2 (size==0), E-B3 (BLOCKED-in-Class), F-B1 (§6 P2 A-6). No finding overturns `P2`; lanes E/F both `SHIP_WITH_FIXES` and both upheld `P2`.

## 2. Binding constraints for the six focus decisions

Every item is a requirement already established by the prior research/reviews or stated by DP. `P2` is **not adopted**; the packet grants no authority (`DP:5,251,315`).

### B-1 — adopt `P2` (verified positional identity) as the A-7 rule
- Predicate: `DP:163-172` §7.1 conditions 1–10. Must keep all ten: (1) bound evidence with named mode `named_bytes_remeasured` **or** `persisted_measurement_artifact` (bare probe JSON is not bound evidence); (2) cardinality `len(P.streams) == len(direct moov/trak)`; (3) structural `tkhd` validity every position (exactly one direct child; canonical 8-byte header, `size==1` refused; version ∈{0,1}; length ≥92/104; version-appropriate offset in-box; size-consistent; only `container.py:60-73` `_boxes` may be used); (4) `0 < tid_i < 0xFFFFFFFF`; (5) probe `id` canonical lowercase `0x` hex in same range; (6) `int(P.streams[i].id,16) == tid_i` every `i` (not `id==i`; reversed ids admitted); (7) pairwise-distinct `tid_i`; (8) guarded selection `0<=k<len(traks)`, `traks[k].handler==b"vide"`, `P.streams[k].codec_type=="video"`, `P.streams[k].index==k`; (9) timing facts are `traks[k]`'s re-measured by `container.py:205-283`; (10) demuxer-build currency (B-10, currently `BLOCKED_ON_B10`).
- Fail-closed branch: all 15 `R-ID-REFUSE-*` states `DP:184-198` (see §2b). `P4` (ordinal/count/order heuristics) is **REJECTED unconditionally** `DP:150`; `id == k` is additionally *wrong* (`E-5`, `DP:61`).
- Non-predicates list must not be treated as evidence: `DP:202` §7.3.
- Case classes must not blur: `DP:204-208` §7.4 (identical characteristics + distinct ids ⇒ ACCEPT, the justification over `P2u`; VFR/PTS unchanged; source immutability/read-only).
- `P1` fail-closed branch is adopted **inside** `P2` (`DP:146`); `P0` stays in force until adoption (`DP:145`), with `R-ID-REFUSE-NOT-AUTHORIZED` the current state (`DP:197`).
- Client constraint: render path needs **FF indexing, not trak ordinals** (`local_preview.py:739` supplies `-map 0:{stream_index}`; `DP:82` E-26) ⇒ the predicate must **prove equality**, never replace the FF index.
- Trust label: `DP:176` — "verified at bind time by positional `tkhd.track_ID` identity — two independent *parsers* … the same field in the same bytes … it is **also not** independent corroboration from a second evidence source".
- Prior-research constraints: Lane D P2/R5 — container cannot corroborate at base ⇒ any positive cross-route claim must be refused (`D:118-135`); Lane A — reading `id` needs **no argv change** on the R1 route (`A:20`); no rule/schema/test asserts FF order == trak order (`A`, NOT_OBSERVED); `E-1/E-5/E-7/E-8` measured facts `DP:57,61-64`; equality unproven for real media and only observed (not proved) for synthetic (`DP:79`, `DP:326`).
- Gate: `B-1` + matrix `A-6` + `B-9` + `B-3` before implementation (`DP:29,267,271`); `S4` also needs optional matrix `A-5`/schema.

### B-2 / B-9 — placement of the `tkhd`/predicate module
- Two preserved placements (`DP:303,269`): (a) new `src/gate3/stream_identity_mapping.py` — **preferred**; (b) `src/vip_fvs/` module — "admissible only if matrix `A-6` is denied", at the cost of a second container parser duplicating byte-authority logic.
- matrix `A-6` (`M:28`; `DP:43`) approves `composed_temporal.py` + `vip_fvs.composed_temporal_authority.v1` **only**; a second container module needs **B-9** (`DP:310`). Two independent enumerations of the same ordinal space is exactly the defect class §7.1 closes (`F:38`).
- `S3` (`DP:269`): exclusive writer; frozen paths `src/gate3/container.py`, `src/vip_fvs/source_snapshot.py`, `schemas/**`, `src/vip_fvs/real_source_probe.py`; required logic (1)–(5) (new reader, canonical hex parse, nine checks in order returning named §7.2 state, signature incl. declared digest/path, no caller wired); no clocks, no `ffprobe` invocation; "if any check needs a field the probe artifact does not already carry, stop". Status: `BLOCKED_ON_MATRIX_A6_AND_B9` + `BLOCKED_ON_A7_ADOPTION`.
- Prior: Lane B — no positive predicate can be enforced in frozen `container.py` or in a new module without matrix `A-6` (`B`, enforcement table + §7); `tkhd` reader must branch version like `_parse_ctts` (`container.py:104-106`) and be bounds-gated in `source_snapshot.py:201-252` (`B`).
- Preserved alternative: `B-2` explicitly leaves the `src/vip_fvs/` location open (`DP:303`); `B-8` keeps Gate-0 `id` suppression out of remit (`DP:309`).

### B-3 — is the mapping proof stored or re-derived?
- Genuine either/or (`DP:304`): store via schema / `stream_identity_derivation` value amendment = **A′-7 D-2 successor**, **or** re-derive from the same digests at every consumption point.
- Why it is a contract change either way: `A7D:24,27` fixed the closed v2 payload (13 v1 body keys + exactly 7 additions) and the derivation semantics; `stream_identity_derivation` explicitly "does **not** prove equality with an FFprobe global stream index" (`DP:45`; `PA-3` `DP:293`). No artifact can carry a cross-namespace proof; plan digest excludes stream identity (`DP:128` G-8, `plan.py:73,163`).
- `PA-3` (`DP:293`): `src/gate3/container.py` must not be altered; sealed v2 is a closed 20+1 key set.
- `S4` stop guard (`DP:273`): "if recording the proof (rather than re-deriving it) is required by review, stop — that is an A′-7 D-2 successor schema amendment, not S4." Trust label: "the mapping proof is re-derivable from the same digests and is **not yet stored**."
- `C-2` (`DP:315`): no `src/gate3/**`, `tests/**` or `schemas/**` change is authorized. Whatever answer is taken, positional equality keeps the **value** unchanged (`k == j`); only proof recording needs an amendment (`DP:342`).
- Preserved alternative: both branches remain open; `DP:342` calls `B-3` "a genuine either/or, not a hard blocker".

### B-5 — harden the refusal surface before A-7 (S1)?
- Baseline: `E-15` shows **no live acceptance hole** on the guarded path, so S1 is "optional; *not* a current safety hole" (`DP:259`); the residual risks are detection (`G-4`/`G-5`) and seal vocabulary (`G-6`), not silent acceptance (`DP:145,343`).
- If taken, S1 (`DP:261`) is limited to: (a) seal-side vocabulary check — accepted `stream_identity_derivation` values must be the parser's own constants `container.py:14-15` (`source_snapshot.py:811`); (b) refusing a container-measurement-shaped evidence payload that reaches `_evidence_facts`/`real_preview_verifier.py:375` while the record declares an explicit-ordinal derivation — **parser-free**. "**No caller imports another container parser**"; no new acceptance; no new schema; branch cut per F-M3; `R-20`/`R-21` removed from S1's acceptance list; status `BLOCKED_ON_EXPLICIT_ACK`; exact write scope is listed in `DP:261`.
- `B-5` question includes the side effect: tightening the seal would **refuse artifacts that bind today** (`source_snapshot.py:811`), i.e. it may change which artifacts bind (`DP:306`). The interim rule authorizes refusal *code*, not an open-ended refusal-surface change (`DP:306`; `PA-1`).
- Preserved alternative: do nothing / defer the detection gap to S3/S4 (`DP:261`; `F:69,127`).

### B-7 — grant a `src/gate3/fixturegen.py` delta
- Subtree policy is the binding constraint: `src/gate3/**` is `NO DELTA` (`PA-5` `DP:295`, `A7D:47`; `src/gate3/AGENTS.md` "T1–T11 are frozen"). `A7D:27` forbids changing `container.py`, not `fixturegen.py`, but the subtree policy still requires an explicit grant (`DP:265,308`).
- `S2` required changes (`DP:265`): (1) `_tkhd` writes spec-order fields with explicit nonzero unique `track_ID` and real `duration`; (2) `build_multi_trak_mp4` passes distinct `track_ID`s; (3) new builders for no-`tkhd`, short/malformed `tkhd`, reversed ids, 3-trak `vide/soun/vide`, duplicate `track_ID`; (4) `RECIPES` gain shapes and ≥1 test consumes them. Stop-and-report guard: "**if a conformant fixture changes any existing pin's expected outcome beyond `R-01..R-04`'s documented flips, stop and report.**" Trust label: "synthetic fixtures only; `track_ID`s are constructed, not observed."
- Fixture prerequisite (`DP:245`): `R-01..R-09`, `R-12`, `R-20` need only the `_tkhd` fix; `R-10`, `R-11`, `R-13` need new builders; no row requires real media. Every `track_ID` is currently `0` (`fixturegen.py:21`, `DP:59` E-3).
- Prior: Lane D §1.1 records the exact four displaced field assignments (`D:42-45`); Lane C records the dead `RECIPES` catalogue and the missing shapes (`C`, fixture section).
- Preserved alternative: keep the `NO DELTA` subtree and do not build positive rows until the grant is decided.

### B-10 — record/re-check the demuxer build behind `streams[].id`
- All `E-1/E-5/E-7/E-8` measurements are `ffprobe` 9.0.2 (`DP:358`); the probe artifact carries **no build** (`real_source_probe.py:198-206`; ffprobe emits no version) — `DP:172,311`.
- `§7.1(6)` (`DP:168`) admits `id` attribution is a **demuxer implementation property**, admitted only because corroborated per-file by the container value at the same position.
- `§7.1(10)` (`DP:172`) is a proposed condition, currently `BLOCKED_ON_B10`: until answered, "acceptance is valid *for the measured build*, and the trust label must say so."
- `B-10` (`DP:311`) recommended answer: refuse unless the recorded build matches the measured build. Prior: `F:85-89` F-M6.
- Preserved alternative: keep the measurement-scoped acceptance + explicit label instead of a hard build gate (the packet states today's condition as "valid for the measured build", `DP:172`).

## 2b. Already-stated §7–§10 material the new packet must carry verbatim

- **§7.1 ten conditions**: listed in B-1 above (`DP:163-172`); note condition (10) is proposed/blocked (`BLOCKED_ON_B10`).
- **§7.2 refused states (15)**: `R-ID-REFUSE-NO-TKHD` (missing/duplicated/truncated/non-direct), `-TRACK-ID-UNUSABLE` (`tid ∈ {0,0xFFFFFFFF}` or outside `1..2^32-2`), `-TRACK-ID-DUPLICATE`, `-PROBE-ID-UNUSABLE` (missing/non-hex/non-canonical/out-of-range), `-COUNT-MISMATCH`, `-POSITIONAL-MISMATCH` (the displacement/dropped-trak signature), `-SELECTED-NOT-VIDEO`, `-ORDINAL-OUT-OF-RANGE`, `-CONTAINER-UNSUPPORTED` (fMP4/Matroska/malformed box tree; composed layer `TEMPORAL_AUTHORITY_NOT_OBSERVED`), `-TKHD-HEADER-UNSUPPORTED` (large-size/non-canonical; R-24), `-EDIT-LIST-UNSUPPORTED` (empty edit `media_time=-1` / non-single non-negative entry; currently an untyped bare `ValueError` through `parse_iso_bmff_timing`), `-SELECTION-AMBIGUOUS` (no explicit `k` + ≥2 video), `-EVIDENCE-NOT-BOUND`, `-NOT-AUTHORIZED` (state left in force), `-DISPLACEMENT-UNREPRESENTABLE` (mapping proven but `k != j`; unreachable under positional equality; reserved for P5). All fail closed, never to a guessed mapping (`DP:180,184-198`).
- **§7.3 non-predicates**: `stream_count == trak_count` alone; `k == j` alone; "all preceding streams are video"; handler/codec-type sequence equality; ffprobe 1-stream-per-trak emission order (E-4); `format.duration`; nominal FPS; "it worked on every synthetic file" (E-23); any value from Gate-0's `id`-suppressed route (E-22) (`DP:202`).
- **§7.4 case classes**: identical characteristics + distinct `track_ID`s ⇒ ACCEPT (justifies P2 over P2u); VFR/source-native PTS — predicate changes no timing fact (`pts_ticks` stay mdhd ticks, timebase `(1, media_timescale)`, VFR classification stays `gate3/temporal.py:22`); source immutability — read-only function of the same digest-bound bytes, never write/normalize/remux/"repair" (`DP:204-208`).
- **R-01..R-24 (summarize, do not re-derive; all `DP:216-241`)**: ACCEPT rows R-01 (1 trak `vide`, tid 1, k=0; binds today *without* proof), R-02 (audio-first, k=1, canonical OQ-1; refuses today), R-03/R-04 (2×`vide` ids 1,2, k=0/1; refuse today), R-05 (3 traks vide/vide(empty stts)/vide, k=2), R-06 (soun/zzzz/vide, k=2), R-12 (reversed ids `[2,1]`, positional match ⇒ not `id==k`), R-20 (sole-video + `None`, only if P2 proves pairing; today refuses at dataclass). REFUSE rows R-07 (all tid=0, "every fixture today"), R-08 (duplicate tid), R-09 (tid=0xFFFFFFFF sentinel collision), R-10 (no tkhd), R-11 (short/malformed tkhd size 8), R-13 (count mismatch — `NOT_OBSERVED`/BLOCKED), R-14 (audio selected; refuses upstream `container.py:149`), R-15 (soun handler at k), R-16 (k out of range), R-17 (audio-only), R-18 (fMP4 ⇒ CONTAINER_UNSUPPORTED), R-19 (non-ISO; not constructed), R-21 (preview ordinal-where-selector; no producer), R-22/R-23 (snapshot seal — currently **seals** what adapter refuses, E-16/G-6), R-24 (large-size `tkhd`; measured witness, builder blocked). Current-at-base is `MEASURED` for R-01..R-09/R-12/R-14..R-17/R-18(ffprobe)/R-24(witness); BLOCKED for R-10/R-11/R-13; R-19/R-21 partly NOT_OBSERVED.
- **§8 minimum falsifiability set** (`DP:243`): `R-01, R-02, R-07, R-08, R-09, R-12, R-13, R-21, R-24`; `R-13` and `R-24` require `S2` builders first. Everything else is defence-in-depth.
- **§9 slices/gating** (`DP:255-279`): S0 docs-only **AUTHORIZED, DELIVERED**; S1 optional `BLOCKED_ON_EXPLICIT_ACK`; S2 fixture conformance (requires explicit `src/gate3/**` grant; prerequisite for every positive row); S3 predicate module `BLOCKED_ON_MATRIX_A6_AND_B9` + `BLOCKED_ON_A7_ADOPTION`; S4 bind-time adoption `BLOCKED_ON_A7_ADOPTION` (+ optional matrix A-5/schema; keeps `stream_index` semantics, appends stable reason to `stream identity is unproven:`; deletes `stream_count > 1` **only** when replaced by strictly stronger; never upgrades derivation label); S5 composed authority `BLOCKED_ON_A5 + A6 + IT-3` (out of scope). Order `S2 → S3 → S4`; S1 parallel. Global STOP (`DP:279`): editing `src/gate3/container.py`; any `schemas/**`/sealed key-set change; adding a probe flag/`-select_streams`; changing plan/review-bundle/receipt shapes; Gate-0 allowlists; real/protected media; Gate promotion; any merge.
- **§10 rows** (`DP:285-319`): `PA-1..PA-6` packet-authority (refusal-only interim; PR #183 refusal not weakened; `container.py` immutable + v2 closed; A-7 PENDING / IT-8 PARKED_BLOCKED; no `src`/`tests` delta from docs-only packet; docs-only A-7 packets + refusal-only negative tests are READY). `B-1..B-10` owner decisions (adopt P2; placement; store-vs-re-derive; granular refusal codes; harden refusal surface; P2u subset; fixturegen delta; Gate-0 remit; second container module; demuxer build). `C-1..C-8` not authorized (any `src/` acceptance; `src/gate3/**`/`tests/**`/`schemas/**`; new refusal code namespace; probe-argv change; real/protected media/model/provider/render; Gate promotion/WBS checkmark; merge; any "IT-8 unblocked" claim). `D-1..D-6` acceptance evidence (RED before GREEN per row at acting base; exact refusal reasons asserted, never bare "raises"; the four existing pins re-run with disposition; byte-for-byte digest binding of every fixture; in-suite re-measurement transcript for E-1/E-5 — not a one-off shell command; explicit statement of what the slice does **not** prove).

## 3. Preserved alternatives + explicit reconsideration triggers (must survive into the new packet)

Alternatives the packet explicitly preserves:
1. `P0` refusal-only — **keep in force** until A-7 disposition lands (`DP:145`). Do not delete; the new packet must still say no acceptance is authorized.
2. `P1` universal refusal — preserved as `P2`'s fail-closed branch (`DP:146`), not as a competing adoption.
3. `P2u` two-sided uniqueness — admissible **strict subset** of `P2` only where `id` is unusable; requires a new `video_trak_count`-over-all-traks fact and its own `B-6`; "never sufficient alone when duplicates exist" (`DP:148,307,343`).
4. `P3` independent-property fingerprint — **corroboration only, never sole admission** (`DP:149`).
5. `P5` two-field composed authority — the eventual target, but **not** the A-7 decision; blocked on matrix A-5 + A-6 + IT-3 (`DP:151,277`).
6. `B-2` placement either way (`src/gate3/` preferred vs `src/vip_fvs/` if A-6 denied) (`DP:303`).
7. `B-3` store-the-proof vs re-derive-the-proof (genuine either/or) (`DP:304`).
8. `B-5` do-nothing / S1-optional (and the seal-vocabulary-only variant) (`DP:259,261,306`).
9. `B-7` keep the `src/gate3/**` `NO DELTA` subtree vs grant the fixture delta (`DP:265,308`).
10. `B-10` measurement-scoped acceptance with explicit label vs hard demuxer-build gate (`DP:172,311`).
11. `P4` — **not** preserved: unconditionally REJECTED, and `id==k` is additionally wrong (`DP:150`, `DP:61`).

Reconsideration triggers / stop-and-report guards already stated:
- Adoption gate: `B-1` + matrix `A-6` + `B-9` + `B-3` (and matrix `A-5`/schema for S4) (`DP:29,267,271`).
- `S2`: stop if a conformant fixture changes any existing pin's expected outcome beyond `R-01..R-04` flips (`DP:265`).
- `S3`: stop if any check needs a field the probe artifact does not already carry — that is a probe/schema change (`DP:269`); if the caller cannot supply the declared digest, refuse, never default it (`DP:269`).
- `S4`: stop if recording (not re-deriving) the proof is required — that is an A′-7 D-2 successor schema amendment (`DP:273`).
- `S1`: only on explicit ack; any proposal to re-parse bytes inside `src/vip_fvs/` is out (`DP:261`).
- `P2u` only where `id` unusable and duplicate-free (`DP:148`); `P5` only after A-5/A-6/IT-3 (`DP:151`).
- `B-10` blocked: acceptance is valid only for the measured build and must be labelled so until answered (`DP:172`).
- Global STOP list (`DP:279`). Re-verify every `path:line` at the acting base (`DP:257,394`).

## 4. Wording constraints for a future B-1 adoption text

The adoption decision must claim only what `§7.1` proves and must never overclaim. Exact label obligations:
1. `MEASURED` = executed observation only; source reads are `CODE-STATE`; unexecuted is `NOT_OBSERVED` (status, **not** an evidence class) (`DP:325,53`).
2. Ordinal↔index equality is `NOT_OBSERVED` for real media and *unproven* for synthetic — **never "verified"** (`DP:326`, E-23 `DP:79`).
3. Never compare domains: container `traks_index` and FFprobe `index` are different typed domains even when the integers are equal (`DP:327`).
4. **Never describe a re-derivable proof as a stored proof**, and **never describe a second read of the same bytes as an independent demuxer** (`DP:328`). The §7.1 trust label (`DP:176`) is the only approved wording: "two independent *parsers* … the same field in the same bytes … also not independent corroboration from a second evidence source".
5. **Never report `P2` acceptance as IT-8 progress, as composed-authority completion, or as matrix A-5 / matrix A-6 progress** (`DP:329`). `C-8` forbids any "IT-8 unblocked" claim (`DP:315`).
6. Derived values (`duration_consistency`, tail extent) stay derived; the mapping adds no new derived media fact (`DP:330`).
7. State the residual `id`-attribution assumption wherever the mapping is reported, with its owner (pinned FFmpeg `mov` demuxer setting `AVStream.id` from the trak whose samples the stream enumerates; the predicate cannot test that rule) (`DP:168,176`; `E:76-82`).
8. State the demuxer-build currency: acceptance is valid for the measured build (`ffprobe` 9.0.2) until `B-10` is answered (`DP:172`); no artifact records a build (`real_source_probe.py:198-206`).
9. Slice trust labels are mandatory, not optional: S0 "dated disposition, not mutable truth; re-verify every `path:line`"; S2 "synthetic fixtures only; constructed, not observed"; S3 "a predicate, not an enforcement; no production path consults it yet"; S4 "accepts only verified positional identity; the proof is re-derivable from the same digests and is **not yet stored**" (`DP:257,265,269,273`).
10. Refusal reasons must be asserted exactly per `D-2` — never a bare "raises" (`DP:319`); each slice must state explicitly what it does **not** prove (`D-6`).
11. Do not present `P2` adoption as schema-free: the acceptance *value* needs no change, but proof recording (`B-3`) and granular refusal codes (`B-4`, matrix A-5) are contract changes (`E:168`; `DP:304-306`).

## 5. Known weak points / unaudited surface (state in the new packet; do not present as verified)

- Explicitly unaudited by lane E: `S5`; the RED rows E did not name ("the 22-row RED rows it did not name"); the lane-A/B/C/D memos' own internal claims (`DP:388`).
- Lane F could not execute tests (no `pytest` on PATH): `E-25`'s 1223 passed/1 xfailed and the 5 namespace pins remain `MEASURED` **by the Lead, not corroborated by lane F** (`DP:390`; `F:131-132`).
- Lane F unaudited: `E-27` harness; E-1/E-5/E-6/E-7/E-8/E-23 ffprobe behaviour (reasoned from receipts only); lane memos a–e; `S5`; `P2u`; `P4` rejection details; `src/gate0/**`; `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`; design §6–§13 beyond `:439`; WBS rows other than `:252`; `local_preview.py`/`real_preview_verifier.py` outside eight cited sites; `source_snapshot.py:707-724` only partially; `review_bundle.py` only `:355-362` (`F:130-137`).
- Lane E did not: measure real media, use a second demuxer, measure payload attribution, re-run pinned tests, or audit lanes A–D line by line (`E:208-213`).
- Packet-level: `E-27` harness deliberately not committed and reader used naive box-relative offsets (evidence for predicate *logic*, not reader implementation) (`DP:83,365`); large-size `tkhd` witness is a hand-built `/tmp` file needing an `S2` builder (`DP:385`; `E:211`); `R-10/R-11/R-13` unbuildable today; `R-19`/`R-21`-on-real `NOT_OBSERVED` (`DP:245`); `S5` out of scope (`DP:275-277`); `R-ID-REFUSE-EDIT-LIST-UNSUPPORTED` is currently untyped (bare `ValueError`) (`DP:194`); workspace verifier's 4 failures are pre-existing/environment-only (`DP:386`); the packet itself is a dated disposition — re-verify every line (`DP:394`).
- Residual assumption still unmeasured: payload attribution (stream k carries trak k's samples) — argued, not measured (`E:76-82,210`); demuxer build not recorded (`DP:311`).
- `E-25`/`§13` suite numbers were measured at base `7b72e2b3` (PR #201), **not** at this worktree's base `813f1982` (PR #204) — the new packet must re-run at its acting base (`DP:81,360-362,394`; `D-1`).

## 6. Contradictions among lanes / inside the packet

1. **Lane C vs lanes E/F (resolved in DP):** Lane C §1 called `review_bundle.py:204-208,360` "same-probe values"; E-B1 and F (`F:14`) show `:360` is TR (`artifact["stream_index"]` ← `refinement.py:613`) vs FF (`refinement["selected_stream_index"]`). DP `E-15` (`DP:71`) records the supersession. Still live in DP: §4 has **no** bundle row and P0 still says "coextensive" (`DP:145`).
2. **Lane C vs DP on QC code (resolved):** Lane C wrote `qc.py:20 QC_NAMED_BYTES_STREAM_UNMEASURED`; corrected to `:18 QC_NAMED_BYTES_UNMEASURABLE` (`DP:73`, E-M8).
3. **Lane E M-3 vs Lane F F-M3 (unresolved in DP):** E required S1 to re-parse from `byte_authority.container_path`; F showed that builds the second parser S3 rejects and cut it. DP S1 (`DP:261`) follows F, but `DP:388` still lists E-M3's instruction as an applied correction — stale self-contradiction.
4. **Internal DP contradiction — probe argv:** `DP:78` E-22 says R1 argv includes `-show_frames -show_packets`; `DP:93` §4 still says "(no `-show_packets`, no `-select_streams`)". F-M1 flagged it and `DP:390` claims it fixed; it is not.
5. **Internal DP tension — P0 scope:** `DP:145` "Lead-verified as coextensive" vs `DP:71` E-15 "the namespace conflation is **live** … in bundle validation". E-B1's required rescoping was not applied.
6. **Internal DP contradiction — `A-6`:** `DP:147` §6 P2 "(new module = **A-6**)" vs `DP:43`/`DP:310` (matrix A-6 approves `composed_temporal.py` only; second module needs B-9). F-B1's exact-edit #3 not applied.
7. **B-7 blast radius understated:** `DP:308` says a fixturegen delta "also changes the bytes of **four** pinned fixtures"; Lane E (`E:176`) says `_tkhd` feeds `_trak_bytes` → `build_mp4`, so **every digest-pinned fixture moves** (~15 test modules), and E-M5 adds that `build_multi_trak_mp4` is used by two test modules. DP never records the likely `S2` digest-rebaseline decision.
8. **Design premise vs code (recorded, not reworded):** composition design `:158,:439` (and `:306,:373,:428`) say the container selector addresses the "N-th timing-bearing `vide` trak"; `src/gate3/container.py:165-170` indexes **all** direct `trak` children before the timing filter. DP's `§13` premise-correction paragraph (`DP:392`) records this, but `§2`'s OQ-1 row (`DP:38`) still lacks the "superseded premise" note E-Axis7 required.
9. **`DP:390` self-claim vs text:** claims `:380`→`:386` applied, but `DP:106` and `DP:125` still cite `real_preview_verifier.py:375,380`.
10. **F-M1/F-M5 anchor convention:** lane F noted DP mixes bare filenames with full paths; only R-20 was fixed (`DP:237`); other rows still mix (`DP:93-112`, `DP:124-126`), a comprehension hazard rather than a defect.

## 7. NOT_OBSERVED (carry forward; do not upgrade to fact)

Any real-media ordinal↔index equality; any second-demuxer corroboration; payload attribution ("stream k carries trak k's samples"); the FFmpeg/mov demuxer build that produced `streams[].id` for any future input; `tkhd` v1 / 64-bit-box / fMP4 / non-ISO behaviour in this repo's parser (beyond ffprobe observation); `R-10/R-11/R-13` constructibility until `S2`; `R-19` non-ISO and `R-21` on real media; `S5` composed-authority behaviour; the 22 RED rows lane E did not name; lane-A/B/C/D internal claims; test-suite state at `813f1982` (E-25 is a `7b72e2b3` measurement); that any artifact can carry or store the mapping proof today (`G-8`). `NOT_OBSERVED` is an availability status, not an evidence class (`DP:53`, AGENTS.md rules 6/13).
