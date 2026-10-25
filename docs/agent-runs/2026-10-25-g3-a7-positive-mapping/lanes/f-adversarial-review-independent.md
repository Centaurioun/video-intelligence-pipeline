# Lane F — Independent adversarial review: A-7 positive-mapping disposition

- Lane: `F-ADVERSARIAL-REVIEW-INDEPENDENT`
- Worktree: `.g3a7-worktrees/positive-mapping`, branch `docs/gate3-a7-stream-namespace-positive-mapping-disposition-20261025`
- Base SHA: `7b72e2b35716d4877d937c1eaff57cc160bc9c15`
- **Packet revision reviewed: `eeda84ffb`** (HEAD), not `faf091b2d`. The packet changed under me mid-review: `eeda84ffb` "apply independent adversarial review to the A-7 disposition" committed lane E's corrections (75 lines). Findings below are against `eeda84ffb`. Anything I would have filed against `faf091b2d` that is already fixed there is listed in §7 as *verified fixed*, not re-filed.
- Target: `docs/decisions/2026-10-25-g3-a7-stream-namespace-positive-mapping-disposition.md` (363 lines)
- Stance: adversarial. I tried to break `P2`. I could not. I did find that the packet's *authority labelling* is still not safe to hand to the owner, and that the evidence trace contradicts itself in one place.

## Verdict — `SHIP_WITH_FIXES`

1 BLOCKER, 7 MAJOR, 8 MINOR. The safety conclusion (`P2` = verified positional `tkhd.track_ID` identity; everything unproven still refuses) is **correct and independently upheld**. The packet must not reach the Contract Owner until F-B1 is fixed, because F-B1 makes the owner read `A-5`/`A-6` as one decision when the document uses those labels for two different decisions.

Independent corroboration, stated up front so the Lead can weight it: I separately confirmed lane E's **B1** (`src/vip_fvs/review_bundle.py:360` *is* a live TR↔FF equality gate — `artifact.get("stream_index") != refinement["selected_stream_index"]`, where the left side is `facts["stream_index"]` from `src/gate3/refinement.py:613` and the right side is the FFprobe-derived selector), and lane E's **B3** conclusion (the sole-video branch is adapter-unreachable), though the mechanism needs a path fix (F-M5).

---

## BLOCKER

### F-B1 — `A-5` and `A-6` mean two different things in the same document, and `A-6` is over-read

`§2` (lines 43-44) defines `A-5` = the `TEMPORAL_AUTHORITY_*` failure-code namespace (c) PENDING and `A-6` = placement of `src/gate3/composed_temporal.py` / `vip_fvs.composed_temporal_authority.v1`. Those match `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:27-28`.

`§10 A` (lines 289-290) then defines **different** decisions under the same labels:
- `A-5` = "`src/gate3/**` and `tests/**` take no delta from a docs-only disposition packet"
- `A-6` = "Documentation-only preparation of A-7 decision packets is named as a READY action"

A contract owner reading §10's "covered by current Owner authority" table will conclude that the no-delta rule and the docs-READY action are already-decided items. They are *packet-local facts*, not owner decisions, and they collide with two live `(c) PENDING` matrix rows. `§13` (line 359) claims "m1–m6 authority-citation fixes above"; this collision survived those fixes.

Worse, `A-6` is simultaneously over-read and admitted not to cover its own use:
- `§1 Q7` (line 26), `§2` (line 43, "A-6-adjacent"), `§6 P2` (line 147, "a `tkhd` fact (new module = **A-6**)"), and `§9 S3` (line 263, `BLOCKED_ON_A6_PLACEMENT`) all assume `A-6` authorizes a new `tkhd`/predicate module.
- `§10 B-2` (line 297) concedes the truth: "A-6 `(c) PENDING`; **the design names only `composed_temporal.py`, not this reader**."

So §6 promises the owner that resolving A-6 unblocks S3, while §10 admits A-6 does not cover S3's module. Approving matrix `A-6` as written would leave `src/gate3/stream_identity_mapping.py` unauthorized.

**Required edits (exact):**
1. Rename §10's own rows `A-1..A-6` → `PA-1..PA-6` (packet authority), and in §1/§2/§6/§9 always write `matrix A-5` / `matrix A-6` when referring to the pending decisions. Do not reuse a matrix identifier for a local claim anywhere in this packet.
2. Add a `§10 B` row: `B-9 — May a second Gate-3 container module (e.g. src/gate3/stream_identity_mapping.py) exist, and may it enumerate moov/trak independently of container.py rather than extending container.py?` and repoint S3's `BLOCKED_ON_A6_PLACEMENT` at `A-6 + B-9`. Rationale to state: matrix `A-6` approves `composed_temporal.py` only, and two independent enumerations of the same ordinal space is the exact defect class §7.1 exists to close.
3. `§6 P2` row: replace "(new module = **A-6**)" with "(new module placement = matrix **A-6** *plus* new **B-9**)".
4. `§2 A-6` row (line 43): delete "The `tkhd` fact's home is A-6-adjacent" — replace with "A-6 approves `composed_temporal.py` only; the `tkhd` reader's placement is **B-9**."

---

## MAJOR

### F-M1 — §4 contradicts E-22 on the probe argv (internal disagreement inside the evidence trace)

- `§3 E-22` (line 78), corrected: the canonical R1 argv **does** request `-show_frames -show_packets`.
- `§4` identity-trace row 1 (line 93) still says: `-v error -of json -show_streams -show_format -show_frames` **(no `-show_packets`**, no `-select_streams`).

Both cannot be true; `src/vip_fvs/real_source_probe.py:165` includes `-show_packets`. This also carries a cost claim: `§6 P3` (line 149) says P3 "needs per-stream frame enumeration and new probe fields". It does not — `-show_frames` and `-show_packets` are already persisted by R1 (`:198-206`), and frame rows carry `stream_index`. P3's *rejection* stands (alternate renditions defeat it), but its cost argument is overstated.

**Required:** fix the §4 line-93 cell to match E-22, and rewrite P3's cost clause as "needs per-stream frame enumeration from the already-persisted `-show_frames` payload (no new probe flag); new fields only if PTS multisets must be sealed."

### F-M2 — §7.2 has no named "container unsupported" state, and R-18 invents a refusal reason

`§7.2` (lines 181-194) is the normative state list. It has no state for "container the timing parser cannot handle". Fragmented MP4 refuses **only incidentally**, because `§7.1` check 1 requires the container facts to be *re-derived* from the bound bytes and `container.py` needs `moov`-resident `stts`. The predicate has no state that says so.

Meanwhile `§8 R-18` (line 231) gives the expected refusal reason as **`TRACK_ID_UNUSABLE`** for fragmented MP4 — which is wrong twice: fMP4 keeps valid, unique `moov` `track_ID`s (E-24), and `TRACK_ID_UNUSABLE` is defined at §7.2 as `tid ∈ {0, 0xFFFFFFFF}`, which is not what happens. R-18's own "Current" cell says the real cause ("parser finds no `moov`-resident `stts`").

**Required:** add `R-ID-REFUSE-CONTAINER-UNSUPPORTED` to §7.2 ("the bound bytes' container shape cannot yield `traks[k]` timing facts — fragmented/no-`moov`-`stts`/non-ISO — refuse; the predicate is never evaluated over facts that were not re-derived"), and set R-18's expected reason to that state.

### F-M3 — S1 now creates the second container parser that S3 explicitly rejects

`§9 S3` (line 265) rejects putting the reader in `src/vip_fvs/`: "would satisfy 'frozen subtree' but creates a second container parser and duplicates byte-authority logic; admissible only if A-6 is denied."

`§9 S1` (line 257), after the M3 input correction, now requires exactly that *unconditionally*: S1 "must therefore **re-parse from `byte_authority.container_path`**, read-only and fail-closed" inside `src/vip_fvs/real_preview_verifier.py`. So the packet ships a second container reader in `src/vip_fvs/` as a defence-in-depth slice, while rejecting that same design in S3, to close a detection gap with **zero observed instances** (E-15: no cross-namespace acceptance path exists; R-21 is "partly BLOCKED" for want of a producer).

**Required:** cut S1's re-parse branch. Keep only the seal-vocabulary check (`stream_identity_derivation ∈ {explicitly_selected_trak_ordinal, sole_timing_bearing_video_trak}` → `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`), which needs no container bytes, and re-scope S1's write set to `src/vip_fvs/source_snapshot.py` + that test. If the owner wants the detection gap closed pre-A-7, that belongs in S3/S4, not in a "not a current safety hole" slice. Also drop `R-21` and `R-20` from S1's acceptance list (R-20 now refuses at base, so it cannot be a RED row for S1).

### F-M4 — The packet's only executed predicate evidence is unreproducible, and its 14-row result table is not recorded

E-27 is load-bearing: it is the **only** execution of the §7.1 predicate, and it is what justifies "7 ACCEPT / 7 REFUSE, each landing on the intended `§7.2` state", including the new `SELECTION-AMBIGUOUS` state. The harness is deliberately uncommitted (correctly so — shipping it would implement the unadopted rule), but the packet then asserts it is "reproducible by construction" while recording **no** command, input bytes, or per-case state table. A contract owner cannot check that the 7 ACCEPT cases were the intended 7, and E-27's two of its own corrections ("P2 unblocks the `None`/sole-video multi-trak case"; "§7.2 was missing `SELECTION-AMBIGUOUS`") rest entirely on this uncheckable row.

**Required:** add a 14-row table to §13 (construction → selector → expected state → observed state) plus the exact harness invocation (interpreter, `ffprobe` path/version, builder functions). Not the code — the input/output table. Without it, E-27 should be labelled `MEASURED / NOT REPRODUCIBLE FROM REPO` rather than `MEASURED`.

### F-M5 — R-20's mechanism anchor names a file that does not exist at that path, and §4 contradicts it

R-20 (line 233): "**REFUSES** at the request dataclass: `refinement_request.py:24` requires an `int` selector". The claim is **true** — `src/gate3/refinement_request.py:24` is `selected_stream_index: int` (not `int | None`) — but there is no `src/vip_fvs/refinement_request.py`, so a bare filename in a packet where every other anchor is a full path resolves to nothing under the packet's own convention. A reader who greps `src/vip_fvs/refinement_request.py` finds no file and loses trust in the row.

Simultaneously `§4` (line 104) says the refinement record's byte-authority `selected_stream_index` is "caller arg, **may be `None`**", which contradicts the non-optional dataclass field. One of the two statements is wrong and the packet needs to say which object it is describing.

**Required:** R-20 → `src/gate3/refinement_request.py:24` (and add the second, independent mechanism I verified: `src/vip_fvs/refinement_adapter.py:222` `measured_stream != request.selected_stream_index` would also refuse an `int`-vs-`None` mismatch if the type were ever widened). §4 line 104 → state precisely which field can be `None` (`byte_authority` argument as accepted by `refinement.py:87-98`), or delete "may be `None`" if the request dataclass is authoritative.

### F-M6 — No owner decision on recording the demuxer build that produced `streams[].id`

`§7.1(6)` now honestly states the `id`-attribution residual assumption ("a *demuxer implementation property*, not an independent measurement"). But the packet then admits it on the strength of "no synthetic or documented ISO-BMFF shape in `E-23` contradicts" it — and every measurement is FFprobe **9.0.2** (§13 line 350). The artifact persists the raw JSON (`real_source_probe.py:198-206`), and FFprobe does not emit its own build in that JSON, so no consumer can tell which demuxer produced the `id` string it is about to parse. A predicate that refuses non-canonical `id` is fail-closed against formatting drift, but *not* against a build whose `id` is not `tkhd.track_ID`.

**Required:** add `B-10 — must the probe artifact record the FFmpeg/demuxer build, and must the predicate refuse when it is absent or differs from the build the rule was verified on?` and add `§7.1` condition 10: the predicate applies only to artifacts whose recorded demuxer build matches the build used for E-1/E-5/E-7/E-8; otherwise refuse.

### F-M7 — §7.1 never pins the *list* of `traks`, only the box reader

`§7.1(3)` pins the header form and says "the only permitted box reader is `container.py:60-73 _boxes`". It does not say that the `traks` sequence is `[x for x in _boxes(raw, moov) if x[0] == b"trak"]` over **all** direct children, in box order, assigned **before** the `_trak_timing` filter — which is exactly the rule `src/gate3/container.py:165-169` uses to publish `traks_index`, and the rule §2's "all-`trak` ordinal" definition depends on. A second reader that skipped `trak`s lacking `mdhd`/`stts` (the natural thing to write, and what the parser itself does *after* indexing) would shift `i` and silently compare different ordinals while all nine checks still "pass". This is the residual assumption, and it is one sentence of text.

**Required:** add to §7.1: "`traks` is the ordered list of **all** direct `moov` children of type `trak` in box order, enumerated before any timing filter (`container.py:165-169`); a `trak` lacking `tkhd`/`mdhd`/`stts` is still indexed and still occupies its position."

---

## MINOR

- **F-m1** `E-15` (line 71) and `§12` cycle 4 (line 333) still cite `real_source_service.py:634` for the selector publish; the statement is on `:633` (`:634` is `"source_pts_interval"`).
- **F-m2** `E-26` (line 82) still cites `-map 0:{stream_index}` at `local_preview.py:741`; the `-map` is `:743`, and `:741` is the `setpts` filter.
- **F-m3** `§4` (line 106) and `G-5` (line 125) cite `real_preview_verifier.py:375,380` for `STREAM_MISMATCH`/`PRODUCER_STREAM_MISMATCH`. `:375` is the condition (raise at `:376`) — acceptable; `PRODUCER_STREAM_MISMATCH` raises at `:386`, and `:380` is `if source_probe_runner is None:`.
- **F-m4** `§9 S1` (line 257), `G-6` (line 126) and `R-23` (line 236) cite `source_snapshot.py:810` for "accepts any non-empty derivation string". The identity/handler check is `:811`; `:810` is the `handler` clause. Three occurrences.
- **F-m5** `§10 A-3` (line 287) cites `aprime7:24,27,32` for "container.py must not be altered". The no-edit authority is `aprime7:47` ("No edits under `src/gate3/**`"), which §10 A-5 already cites. Use `:47`; `:32` only supports "no new `TEMPORAL_AUTHORITY_*` code".
- **F-m6** `§8` header (line 210) still says refinement behaviour was "read from code and from the four pinned tests, **not re-executed here** — marked `CODE-STATE`", while R-01..R-04 (lines 214-217) are `MEASURED` "(pin PASSES)" and `§13` (line 353) reports "5 passed". Pick one: either the pins were re-run (then say so in the header) or R-01..R-04 are `CODE-STATE`. R-14 (line 227) also claims "MEASURED (5 namespace pins)" for an audio-selection case; none of T1/T2[0]/T2[1]/T3 names in §13 obviously covers it — cite the specific pin or demote to `CODE-STATE`.
- **F-m7** `§3` (line 53) makes `NOT_OBSERVED` a fourth evidence **class**, and R-19 (line 232) uses it in the `Class` column. `AGENTS.md` rules 6 and 13 define the five approved classes and state that `NOT_OBSERVED` is an availability/status condition, **not** an evidence class. R-18's `MEASURED (ffprobe) / CODE-STATE (parser)` dual label also violates §11.1's one-class-per-assertion rule. Neither is fatal; both are the kind of thing this repo's contract owners flag.
- **F-m8** `§12` is titled "Six-cycle iterative refinement" but the rows are ordered 1, 2, 3, 4, 5, **7**, **6** (lines 330-336). Reorder to 1-6 and renumber the review cycle as 6 (or explicitly label the review cycle "6 (review)"). As written, the table's own chronology is unreadable, and cycle 7's row describes the corrections that cycle 6's row then contradicts in tone.

---

## Anchor audit — ≥12 verified, 4 still wrong

Verified correct at `eeda84ffb` (16, sampled and read): `src/gate3/container.py:140-154,165-169,199,223`; `src/vip_fvs/refinement_adapter.py:183,194-217,218-224`; `src/gate3/fixturegen.py:21,54-92`; `src/vip_fvs/real_source_probe.py:198-206`; `src/vip_fvs/real_source_service.py:52`; `src/vip_fvs/local_preview.py:656,685,739,886,908`; `src/vip_fvs/real_preview_verifier.py:113`; `src/gate3/qc.py:17`; `src/gate3/plan.py:163`; `src/vip_fvs/coordinator.py:333`; `src/vip_fvs/source_snapshot.py:158-163,168-178,811,837-859`; `tests/gate3/test_stream_namespace_safety.py:113,130,133-145,148-158`; `review_bundle.py:360`; `src/gate3/refinement.py:613`; `src/gate3/refinement_request.py:24`; matrix `:27,28,29`; `aprime7:24,27`; design `:439`; WBS `:252`.

Wrong at this revision: F-M1 (§4 line 93 argv), F-m1 (`:634`), F-m2 (`:741`), F-m3 (`:380`), F-m4 (`:810` ×3), F-m5 (`:32`), F-M5 (bare `refinement_request.py`). That is still a materially better anchor record than `faf091b2d`, and E-3's description of `_tkhd`'s four displaced field assignments is exactly right — the packet's best single piece of work.

---

## Direct answers to the briefed attacks

1. **§7.1 soundness** — Sufficient, yes. Given (i) `id` ≡ `tkhd.track_ID` for the demuxer build in play, (ii) a unique `track_ID` per file, and (iii) the same ordered `traks` list as `traks_index`, positional equality plus cardinality plus the guarded-`k` conditions **does** entail "FFprobe stream `k` is `moov` trak `k`". I could not construct a container/codec shape that defeats it: alternate tracks (`tref`/`altgp`), duplicate *characteristics*, `hint`/`meta`/`tmcd`-only traks, empty middle traks, and reordered `trak` layouts all keep unique `track_ID`s, so positional value identity still pinpoints the trak; and the predicate does not depend on emission order (E-5/R-12 are handled correctly). The two residual assumptions are **F-M6** (demuxer-build attribution, admitted in §7.1(6) but with no recording/refusal requirement) and **F-M7** (the unstated `traks` list construction). The trust label is now **honest**: "two independent *parsers* … the same field in the same bytes … not independent corroboration from a second evidence source" is exactly right, and §11.4 forbids the overclaim.
2. **§7.2 completeness** — 14 rows now, and the required cases are covered: multi-video (COUNT/POSITIONAL/AMBIGUOUS), audio+video (SELECTED-NOT-VIDEO), reordered layout (POSITIONAL-MISMATCH), duplicated characteristics (ACCEPT, §7.4), malformed metadata (NO-TKHD, TRACK-ID-*, TKHD-HEADER-UNSUPPORTED), VFR (§7.4, explicitly orthogonal), source immutability (§7.4 + EVIDENCE-NOT-BOUND). Missing: **container-unsupported/fragmented** (F-M2) — the one row whose absence also corrupted R-18's expected reason.
3. **Anchor accuracy** — 4 wrong + 1 ambiguous-path + 1 over-wide citation; listed above with corrections.
4. **§10 authority** — F-B1 (label collision + A-6 overreach), F-M6 (missing demuxer-build decision). `B-6` (P2u) and `B-8` (Gate-0) remain padding: P2u is off the recommended path, and §1 already declares Gate-0 out of scope, so neither blocks A-7. `B-3` is now framed honestly as a genuine either/or. **No `src/` delta:** `git diff 7b72e2b3…HEAD --stat` = `docs/` only (lanes a-d, packet, WBS row, lane e memo); `A-5`-as-no-delta holds at this revision.
5. **§8 honesty** — Rows are now mostly honestly classified (R-09..R-13, R-18..R-20 rewritten; BLOCKED labels carry their cause). Remaining: header/§13 contradiction (F-m6), R-18's fabricated reason (F-M2), NOT_OBSERVED-as-class and dual labels (F-m7), and E-27's unreproducibility (F-M4).
6. **S1** — **Cut it back** (F-M3). Its premise is falsified twice (E-15; R-21 has no producer), its re-parse branch contradicts S3's own design decision, and its RED row list includes R-20, which now refuses at base and therefore cannot be RED. Keep only the seal-vocabulary check; delete the conditional cross-namespace refusal until a producer exists.
7. **Materially wrong in a way an owner would reject** — only F-B1 and F-M1. Everything else is fixable inside the packet.

## What I did NOT audit

- **I could not execute any test.** No `python` on PATH in this shell; `/usr/bin/python3` has no `pytest`. `E-25`'s "1223 passed, 1 xfailed", the "5 namespace pins passed", and the workspace-verifier receipts are `NOT_OBSERVED` from this lane. They must be re-run at the acting base before the packet is presented as `MEASURED`.
- `E-27`'s `/tmp` harness (unreproducible by design — see F-M4).
- Real/protected media, network, provider — none used, per brief. E-1/E-5/E-6/E-7/E-8/E-23's FFprobe behaviour is unaudited by me; I reasoned from the packet's receipts.
- Lane memos `a-`, `b-`, `c-`, `d-`, `e-` — not read; their internal claims are unaudited.
- `S5`, `P2u`, `P4`'s rejection details beyond the brief's scope; `src/gate0/**`; `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`; the design's §6-§13 beyond `:439`; the WBS rows other than `:252`.
- `src/vip_fvs/local_preview.py` / `real_preview_verifier.py` outside the eight cited comparison sites; `src/vip_fvs/source_snapshot.py:707-724` read partially, not line-verified; `review_bundle.py` only at `:355-362`.

## Provenance

- `git log -1` → `eeda84ffb` "docs(gate3): apply independent adversarial review to the A-7 disposition"; base `7b72e2b35`.
- `git status --short` → clean apart from this memo (`??`).
- `git diff 7b72e2b3 --stat -- src tests schemas` → empty (no source/test/schema delta).
- Read budget: 15 file reads / ~14 shell commands, within the brief.
