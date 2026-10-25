# Lane E — independent adversarial review of the A-7 positive-mapping disposition packet

| Field | Value |
| --- | --- |
| **Lane** | `e-adversarial-review` (read-only; single write scope = this memo) |
| **Base** | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (`origin/main`, PR #201) |
| **Under review** | `docs/decisions/2026-10-25-g3-a7-stream-namespace-positive-mapping-disposition.md` (340 lines) |
| **Supporting lanes consulted** | `lanes/a-ffprobe-identity.md`, `b-container-identity.md`, `c-consumers-tests.md`, `d-measured-ffprobe.md` (as the packet summarises them; not re-audited line by line) |
| **Method** | Full read of the packet; direct reads of every cited source/test/authority file; targeted `grep`; one synthetic `/tmp` experiment built from `src/gate3/fixturegen.py` + `/opt/homebrew/bin/ffprobe` (no real media, no network, no repo writes, no pytest) |
| **Verdict** | **`SHIP_WITH_FIXES`** — the recommendation (`P2` = the only admissible class; nothing authorized) is defensible and should survive. Three blockers in the *evidence/safety* argument and the *predicate text* must be corrected first, because an Owner relying on §6/§7/§10 today would adopt `P2` on a safety story that is partly false and implement it from a predicate that can report "verified" without reading the field it claims to read. |

---

## 0. What this review concedes up front

The packet is unusually honest about authority: it grants nothing (§5 line 5), marks S3/S4 `BLOCKED_ON_A7_ADOPTION` (lines 250, 254), puts the adoption decision in §10 **B-1** (line 283) rather than in "covered" authority, and refuses to claim any real-media ordinal↔index equality (§11.2, `E-23`). It also correctly identifies the decisive asymmetry: `ffprobe` already *retains* the discriminating field while the container side *never reads it* (`E-9`/`E-22`), and `id == k` is not merely unproven but demonstrably wrong (`E-5`). None of the findings below overturns `P2`'s direction. They attack its **wording, its inventory of live sites, its RED matrix, and its slice specifications**.

---

## 1. BLOCKERS

### B-1 (BLOCKER) — The namespace inventory underwriting "P0 is coextensive / no live unproven acceptance" misses a live `TR`↔`FF` comparison, and the packet itself cites that line under the wrong label.

- `E-15` (packet line 71) asserts: *"Every downstream comparison is FF-namespace against FF-namespace."*
- `G-4` (line 123) asserts: *"every comparison is FF↔FF (`local_preview.py:656,685,886,908`); the only cross-namespace comparison is the conditional `_evidence_facts` branch A."*
- `§4` "Trace conclusion" (line 112) and the `P0` row (line 144) build on it: *"Lead-verified as coextensive"*, *"nothing is silently accepted today"*.

**This is false at `src/vip_fvs/review_bundle.py:360`:**

```
360:            artifact.get("stream_index") != refinement["selected_stream_index"] or
```

`artifact` here is the persisted refinement record, and its `stream_index` is the **container** ordinal — `src/gate3/refinement.py:613` writes `record["stream_index"] = facts["stream_index"]`, where `facts` is the container measurement. `refinement["selected_stream_index"]` is the **FFprobe** selector carried through the plan/pin. So `review_bundle.py:360` is a live `TR`-vs-`FF` equality gate inside *bundle validation* — precisely the conflation `A-7` is about, in the one layer whose job is to certify the receipt.

The packet already cites `:360`, but in `E-18` (line 74) it is described as part of *"`review_bundle` compares same-probe values (`:204-208,360`)"*. That description is wrong for `:360` (it is right for `:204-206`, which compares `refinement["selected_stream_index"]` to `source["selected_stream_index"]`). §4's trace table has no `review_bundle` row at all — the "Receipts" row (line 106) lists `real_preview_receipt.py`, `real_plan.py`, `gate3/receipt.py` and stops.

**Why this matters to the decision, not just to tidiness.** The reason an Owner can accept `P2` is that "nothing is silently accepted *now*". `review_bundle.py:360` is the place where a *future* wrong mapping would be laundered into a passing bundle: once the record exists, the validator requires the two integers to be equal and can never tell that they came from different domains. The packet's own conclusion ("residual risk is forward-looking (`G-5` detection gap)") is therefore right in substance but wrong in its inventory, and the missing row is the one that would have to carry the proof under `B-3`/`S4`. It also changes `G-4`'s severity from "no consumer *can* detect" to "the validator *enforces* the conflation".

**Required edit.** Add `review_bundle.py:360` as a named cross-namespace site in `E-15`, `E-18`, `G-4`, and a new `§4` "Bundle validation" row with `ns = FF vs TR`. Change `P0`'s "coextensive" claim to a scoped claim ("coextensive **on the adapter path**; a cross-namespace equality remains in bundle validation, `review_bundle.py:360`"). If the packet prefers to keep `G-4`'s "no consumer can detect", it must justify why a validating gate is not a consumer — it is.

### B-2 (BLOCKER) — `§7.1(3)` does not constrain the `tkhd` header form, so the predicate can pass while the reader never reads `track_ID`; and `§7.1(9)`/predicate (1) are satisfied by a route that does not re-measure the container.

**B-2a — constructed witness.** I built one synthetic file under `/tmp` from `src/gate3/fixturegen.py` (`build_mp4(media_timescale=1000, sample_deltas=(300,300,300))`), then rewrote the `tkhd` as a **large-size box** (`size == 1`, 64-bit `largesize` in the payload; box length 100, spec-payload identical), with `creation_time = 5` and `track_ID = 5`, and patched the `moov`/`trak` sizes `+8`. Measured:

```
ffprobe exit 0; stream 0 codec video id 0x5
tkhd size field = 1 (large-size); box length = 100
box-relative +20 -> 5      (creation_time, an 8-byte-header reader's "track_ID")
box-relative +28 -> 5      (the spec track_ID for a large-size tkhd)
gate3.container.parse_iso_bmff_timing -> stream_count 1, stream_index 0 (it ignores tkhd)
```

`§7.1(3)` (line 163) requires only *"version ∈ {0,1}; box length ≥ 92 (v0); the version-appropriate `track_ID` offset lies inside the box; the box is size-consistent with its parent."* A large-size `tkhd` satisfies every clause: length 100 ≥ 92, the v0 offset "lies inside" the box, and the size is consistent. Nothing in `§7.1` says the offset must be **header-normalised** (i.e. `+28` rather than `+20` when `size == 1`), and nothing refuses `size == 1` outright.

Consequence: a `S3` implementation written from this prose can read `creation_time` and still satisfy `§7.1(6)`, and then the mandatory trust label (line 171 — *"verified at bind time by positional `tkhd.track_ID` identity"*) is **false**. This is not a wrong-mapping acceptance (ffprobe reads the true `track_ID`, so equality still implies the true ids agree); it is a **false proof claim and a false-refusal generator**. `E-8` shows the packet already understands that "a nonzero `id` is not evidence of a valid `tkhd`"; the same argument applies to a nonzero `tkhd`-shaped box.

**B-2b — predicate (1) vs the artifact route.** `§7.1(1)` cites `refinement.py:56-120` and `§7.1(9)` (line 169) says the timing facts are *"re-measured from `B` by the existing byte-authority path (`container.py:205-283`)"*. `container.py:205-283` is `verified_measurement_artifact`, whose `require_resolved_bytes` branch does re-parse (`:268`) — so (9) is true **only** when the artifact route resolves bytes. But predicate (1) as written accepts any `_resolve_byte_authority` success, and `refinement.py`'s artifact mode is a *different* input class (a persisted artifact) from "the container parse of the same `B`" in the §7.1 preamble (line 159). The predicate must name the mode.

**Required edits.** (i) `§7.1(3)`: add *"the `tkhd` box header is normalised before any offset is computed: `size == 1` ⇒ 64-bit `largesize` and a 16-byte header, and `track_ID` is read at box-relative `+28`; `size == 0` or a header inconsistent with the declared length ⇒ `R-ID-REFUSE-NO-TKHD`"*, and add a new refused predicate `R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED`. (ii) `§7.1(1)`: require the `named_bytes_remeasured` mode **or**, for the artifact route, require that `container.py:268` re-parsed the same digest (cite `:262-275`, not `:205-283` alone). (iii) Add the large-size `tkhd` shape to `§8` as an accept/refuse row (`R-11` currently covers only "short `tkhd` size 8").

### B-3 (BLOCKER) — The RED matrix's "Current at base" is wrong in the direction that matters, and the "minimum falsifiability set" cannot falsify the predicates that carry the proof.

- **`R-20` (line 222) says**: *"sole-video multi-trak with `None` selector … **Current at base: ACCEPTS without proof** (E-14, G-12)."* **It refuses.** `src/gate3/refinement_request.py:24` declares `selected_stream_index: int` (not optional), and `src/vip_fvs/refinement_adapter.py:318` always constructs the request with `selected_stream_index=stream_index` (default `0`). Therefore `parse_iso_bmff_timing(..., selected_stream_index=<int>)` always takes the explicit branch at `container.py:142-150`, the derivation is **always** `explicitly_selected_trak_ordinal`, and the sole-video branch `container.py:151` is unreachable from either adapter entry point. When the selector is `None`, `refinement_adapter.py:218-224` refuses (`measured != None`). The packet's own `Q5` (line 24) says exactly this — so line 222 contradicts line 24. The genuinely live unproven bind is **`R-01`** (single trak, `stream_count == 1`, guard cannot fire), which line 203 already describes correctly ("binds today but **without** proof") but does not count as a live site.
- **`R-14` (line 216)** says the adapter "would compare ordinals and refuse at `:218-224`" for an audio selected stream. It cannot get that far: an audio ordinal makes `container.py:149` raise `"selected stream N is not a video (vide) timing trak"`, which `refinement_adapter.py:184-185` converts to `"named source timing could not be measured"`. Wrong current behaviour, wrong anchor.
- **`R-18` (line 220)** gives the expected reason as `(B-24)`. There is no `B-24` in this packet; `§10 B` stops at `B-8` (line 290). Dangling cross-reference in the expected-outcome column.
- **`R-13` (line 215)** puts `BLOCKED` in the **Class** column while its "Current" column says `NOT_OBSERVED`; `R-10`/`R-11` do the same. `§8` line 199 defines `BLOCKED` as a *constructibility* status, not an evidence class, and `§11.1` (line 304) defines the class vocabulary. Mixing them defeats the column's purpose.
- **The minimum falsifiability set (line 226)** is `R-02, R-03, R-04, R-07, R-08, R-12, R-20, R-21`. It contains **no row that exercises `§7.1(2)` (cardinality) or `§7.1(3)` (structural `tkhd` validity)** — `R-13` is the cardinality row and `R-10`/`R-11` are the structural rows, and all three are omitted. Predicates (2), (3) and (7) are exactly the steps that turn "per-position equality" into a *bijection*; a set that cannot falsify them cannot falsify `P2`'s core. Worse, `R-13` is `BLOCKED`, so the set is not even constructible today. `R-20` should also be dropped from the set (per the row error above) and replaced by `R-01` (the live unproven bind) and `R-09` (the `0xFFFFFFFF` sentinel, the only row that distinguishes "valid id" from "missing-tkhd sentinel", `E-7`).

**Required edits.** Correct `R-20`'s Current to *"refuses at `refinement_adapter.py:218-224`; the sole-video derivation is unreachable from the adapter (`refinement_request.py:24`), so the carve-out at `:208-217` is latent, not live"*. Correct `R-14` to the `container.py:149` → `refinement_adapter.py:185` path. Delete `(B-24)` or define it. Move `BLOCKED` out of the Class column into the Construction column. Redefine the minimum set as `R-01, R-02, R-07, R-08, R-09, R-12, R-13, R-21`, and state that `R-13` requires the `S2` builders before the set is executable.

---

## 2. MAJOR findings

### M-1 — "This is the proof" overstates what two reads of one field can establish.

The permutation argument in `§7.1` is valid *as a field-identity theorem*: full length (2) + pairwise-distinct `tid_i` (7) + per-position equality (6) forces slot `i` ↔ trak `i`, and guard (8) pins `P.streams[k].index == k`, so `k` is both the FFprobe index and the all-trak ordinal of the selected stream. That much holds and I could not construct a counterexample within ISO-BMFF field semantics.

What it does **not** prove is the thing the trust label asserts: that stream `k` *carries trak `k`'s samples*. The only bridge from `AVStream.id` to "the trak whose samples this stream enumerates" is FFmpeg's mov demuxer (`mov_read_tkhd` → `st->id = track_id`, streams created per trak). That is precisely a *"demuxer implementation property"*, the class `Q4` (line 23) declares inadmissible. The predicate converts an **unchecked** assumption ("the integer means the same thing on both sides") into a **checked** invariant ("the two routes report the same field values, positionally") — a genuine and worthwhile upgrade — but it is not a second, independent measurement of payload association, and §7.1 line 171's *"two independent reads of the same bytes"* invites the reader to think it is. Note the tension with the packet's own `§11.4` (line 307, *"never describe … a second read of the same bytes as an independent demuxer"*) — line 171 stays just on the right side of it, but `§6 P2`'s *"A real correspondence, per file, per position"* and *"every accepted case is backed by two independent reads of the same container field"* (line 146) do not.

**Required edit.** In `§7.1` and `§6 P2`, state the residual assumption explicitly and pin its owner: *"P2 proves positional **field** identity per file. It does not prove payload attribution; that rests on the pinned FFmpeg mov demuxer setting `AVStream.id` from the `tkhd` of the trak whose samples the stream enumerates. The predicate adds no second demuxer and cannot test that rule."* Replace "independent reads" with "two routes reading the same field, bound to the same digest". A version-pinned ffprobe/mov.c note belongs in `S3`'s trust label.

### M-2 — `§9 S3`'s pure-function signature cannot express predicate (1), and its "no I/O" clause contradicts predicate (9).

`S3` (line 252) specifies `(probe_json, container_bytes, k) -> state`, "no I/O, no clocks, no `ffprobe` call". Two problems:

1. **Bound evidence is unrepresentable.** Predicate (1) needs `sha256(B) == P.source_bytes_sha256`, but a raw ffprobe JSON payload carries no source digest (`real_source_probe.py:192-206` persists the probe output; the digest lives in `RealSourceProbeBinding`, not in the JSON). With `(probe_json, container_bytes, k)` the predicate is applicable to `probe(A)` + `bytes(B)`. The signature must carry the declared digest (and the binding), e.g. `(probe_payload, declared_source_sha256, container_bytes, k)`.
2. **Timing authority has no owner.** Predicate (9) requires the *published* `media_timescale`/`pts_ticks` to be `traks[k]`'s, "re-measured … by the existing byte-authority path (`container.py:205-283`)" — a path-based call with a filesystem read. A module that is "no I/O" and must not change `parse_iso_bmff_timing` can only satisfy (9) by re-implementing `mdhd`/`stts`/`ctts`/`elst` parsing, i.e. the second parser that the same paragraph rejects. Either (9) leaves the module (and is then unowned by any slice) or the module takes the measured facts as an input (and `S4` must pass them).

**Required edit.** Respecify `S3` as `(probe_payload, declared_source_sha256, container_bytes, k, measured_timing_facts | None)` returning a named state, with (9) validated by *comparing* the supplied facts to `traks[k]`'s `tkhd`/`mdhd` consistency rather than by re-measuring; or split (9) into `S4` and say so. Also add the stop condition: *"if predicate (1) cannot be evaluated from the supplied arguments, stop — do not accept an unbound payload."*

### M-3 — `§9 S1` cannot be implemented from the persisted refinement record; its inputs do not exist, so its own stop-guard fires or it silently re-parses.

`S1` (line 244) requires, on the preview/verifier side, *"if the container derivation is `explicitly_selected_trak_ordinal` and `stream_count > 1`, refuse …"*. But the persisted refinement record (`refinement.py:612-635`) carries **neither** `stream_identity_derivation` **nor** `stream_count`: its keys are `refinement_id`, `attempt_id`, `source_revision_id`, `source_content_digest`, `stream_index`, evidence class/domain/precision, interval, `end_is_stream_tail`, `time_base`, `method{tool,derivation,retained_enumeration}`, `validation_results`, `evidence_digest`, … and the binding entry (`:581-593`) exposes `measured_stream_index`, `media_timescale`, `nb_frames`, `pts_ticks`, `ordinal_space`, `has_b_frames`, `pts_equals_dts`, composition facts, `dts_ticks`, `byte_authority{container_path, measurement_artifact_path, selected_stream_index}`. `method.derivation` is `named_bytes_remeasured` / `persisted_measurement_artifact`, **not** the container derivation.

So `local_preview`/`real_preview_verifier` cannot evaluate `S1` step (2) from the artifact they already hold. Step (1) says only *"resolve the same digest-bound bytes"*, which is ambiguous between re-hash and re-measure. If `S1` re-measures (calling `parse_iso_bmff_timing` with the selector from `byte_authority`), that is a **new container measurement inside a render/verify path** — a bigger change than "refusal-only, no new acceptance", and it can itself fail with `container.py:154` ambiguity or `:149` non-video for exactly the inputs `S1` wants to refuse. If it does not re-measure, it needs the field that its own stop-guard excludes (*"if refusing G-4 requires threading a new field through a receipt or plan schema, stop — that is S4"*).

**Required edit.** State explicitly which of the two `S1` is (recommended: re-measure from `byte_authority.container_path`, fail-closed on any `ValueError`, and say that this is a read-only second parse, not a new acceptance), and add: *"`S1` is infeasible on the persisted-artifact route for records whose `byte_authority.container_path` is absent — those must refuse with the existing `stream identity is unproven` prefix, not pass."* `refinement.py:590-593` shows `container_path` may be `None`, so this case is real.

### M-4 — "Two green pins would flip" (line 145) and `B-5` (line 287) are wrong about the second pin.

`tests/gate3/test_stream_namespace_safety.py:148-158` (`test_sole_video_derivation_never_needs_an_ordinal_correspondence`) never calls `_refine`; it asserts only `measured["stream_identity_derivation"] == SOLE_VIDEO_DERIVATION` (`:157`) and `measured["stream_index"] == 1` (`:158`) — parser facts. No tightening of the *refusal/acceptance* surface can flip it; only removing or altering `_select_stream`'s sole-video branch could. Combined with M-3/`B-3` (that branch is unreachable from the adapter), `P1`'s behavioural cost is **one** pin (`:133-145`), not two, and `B-5`'s question to the Owner is materially smaller than posed.

**Required edit.** Change both to "flips `:133-145`; `:148-158` pins parser behaviour only and is unaffected", and restate `B-5` accordingly.

### M-5 — `G-9`/`E-12` overstate the harness gap; only the `RECIPES` dict is dead.

`G-9` (line 128) says *"no test consumes `build_multi_trak_mp4` recipes; only a prototype does"* and its "Effect" is *"the synthetic matrix has no harness today"*. Measured by grep: `RECIPES`/`build_recipe` are indeed consumed only by `src/gate3/functional_prototype.py:129-133`, **but** `build_multi_trak_mp4` is imported and used by `tests/gate3/test_stream_namespace_safety.py:32,38,48` and `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:46,220,225`. A harness for multi-trak construction exists; what is missing is (a) conformant `tkhd` bytes and (b) recipes for the missing shapes (`G-10`). That matters for `S2`'s sizing: it is not "build a harness", it is "add shapes to an existing one".

**Required edit.** Split `G-9` into "dead `RECIPES` dict (no test)" and "`build_multi_trak_mp4` is exercised by two test modules; extend, don't create". Cite the two modules.

### M-6 — The refused-predicate set (`§7.2`) is incomplete against the task's required failure modes.

Required cases and their coverage:

| Required case | Covered? | Gap |
| --- | --- | --- |
| multi-video | yes (`R-03`/`R-04`, `§7.1(8)`, `container.py:154`) | — |
| audio+video | yes (`R-02`) | — |
| alternate tracks | **partial** | Duplicate *ids* refuse (`R-08`); alternate-track **empty edits** (`elst` `media_time = -1`) refuse upstream at `container.py:130` with no named predicate or `§8` row, even though `fixturegen.RECIPES` has `elst_*` shapes. `§7.2` has no `R-ID-REFUSE-*` for "container refused the file for a timing reason unrelated to identity". |
| reordered layout | yes (`R-12`, `E-5`) | — |
| duplicated characteristics | **partial** | `R-03`/`R-04` are 2×`vide` with distinct ids and (by construction) identical timing — but the packet never says so, and there is no row for "identical characteristics, distinct ids ⇒ **ACCEPT**", which is the case that justifies `P2` over `P2u`/`P3`. |
| unsupported containers | partial (`R-18`, `R-19`) | `B-24` dangling; `R-19` mislabelled (M-8) |
| malformed metadata | `R-10`/`R-11` are `BLOCKED`, and `§7.1(3)` leaves the header form unconstrained (`B-2a`) | add large-size `tkhd`, and `tkhd` with `size == 0` |
| **VFR / source-native PTS** | **not covered, not mentioned** | `§7` never states that the identity predicate is orthogonal to the VFR/`ctts`/`duration_consistency` rules and that a proven mapping still has to pass them. `§11.6` ("adds no new derived media fact") is not a substitute for a stated non-interference rule. Add a `§7.3` bullet and one `§8` row: "VFR file, proven mapping ⇒ ACCEPT identity, timing rules unchanged (A′-7 D-2)". |
| source immutability | yes, but under-cited | The strongest evidence is not cited: `refinement_adapter.py:164` (`_sha256` before), `:268-270` (`_sha256` after ⇒ `"source changed during refinement"`), and `container.py:201` (digest over the same single buffer it parsed). `§7.1(1)` cites only `refinement.py:56-120`. |

### M-7 — `§5`/`§3` label discipline is violated by the packet's own ledger: five rows carry two classes.

`§3` line 53 defines one class per row and asserts *"No row is `MATCHED` …"*. But `E-11` = "**MEASURED** + **CODE-STATE**", `E-15` = "**CODE-STATE** / **NOT_OBSERVED** (end-to-end)", `E-22` = "**CODE-STATE** + **MEASURED**", `E-23` = "**MEASURED** / equality **NOT_OBSERVED**", `E-24` = "**MEASURED** + **DERIVED**". `AGENTS.md` rule 6 requires assertion-level classification; `§11.1` itself says "anything read from source is `CODE-STATE`". `E-11` and `E-22` are mixed because they bundle a code fact with a measurement — split them into separate rows (`E-11a`/`E-11b`, …) so each assertion has one class. Also `E-23`'s "MEASURED" and `§11.2`'s "unproven for synthetic" need one sentence distinguishing *observed* from *proved*, otherwise the ledger reads as self-contradictory at the exact point the packet is strongest.

### M-8 — The `E-17`, `E-18` and `E-22` evidence rows contain concrete factual errors (not just labels).

1. `E-17` (line 73) says a multi-video container fails closed with `QC_NAMED_BYTES_STREAM_UNMEASURED`. Measured: `src/gate3/qc.py:17` calls `parse_iso_bmff_timing(inputs[0])` with no selector; `:18` catches `ValueError` and returns **`QC_NAMED_BYTES_UNMEASURABLE`**; `QC_NAMED_BYTES_STREAM_UNMEASURED` is only reachable at `:20` for a non-int `stream_index`. So the code named for the multi-video case is the wrong one, and the "*multi-video* fails closed" conclusion is right for the wrong reason (it fails at `container.py:154`, not at the stream-type check).
2. `E-18` (line 74) says the plan "pinned-ref equality compares same-namespace integers only (`plan.py:73`)". `src/gate3/plan.py:73` is `is_binding_eligible(dict(ref))` — no integer comparison at all. The equality that exists is `plan.py:71-74` validating each pin is *currently binding-eligible*; there is no stream-index comparison there. And the second half of the sentence — "`review_bundle` compares same-probe values (`:204-208,360`)" — is printed **without a filename**, and `:360` is the cross-namespace site of `B-1`.
3. `E-22` (line 78) and `§4` line 92 say the R1 argv is "bare `-show_streams`" / "no `-show_packets`". Measured at `src/vip_fvs/real_source_probe.py:163-167`: `-show_streams -show_format -show_frames -show_packets`. Both statements are false; `-select_streams` really is absent. `E-22`'s "12 FFprobe invocations" is also unverified against a count (grep shows more than 12 argv sites across `src/`, including `src/gate0/media/probe.py:58-67`, `local_preview.py:673`, `real_preview_verifier.py:148`), so the count should either be dropped or given with a grep command.
4. `§8` `R-14` — see `B-3`.
5. `§4` line 99 says `_select_stream` "Drops video traks lacking `mdhd`/`stts` from the 'video' set" — correct (`container.py:132-139`), but `§7.1(2)` then counts *all* traks while `§7.1(8)` requires `traks[k]` be a video trak. A `vide` trak with no `stts` is counted in (2) but is not selectable — the packet should note that `k` may therefore point at an unselectable position and that the container's `stream_index` is never such a position (it is `selected["traks_index"]`, `container.py:172`).

---

## 3. MINOR findings

- **m-1 — `§10 A-1` cites a test docstring as authority.** Line 272 cites `test_stream_namespace_safety.py:1-20` for "refusal-only may be implemented as the interim rule". The authority is `authority-disposition-matrix.md:29`; the test's docstring was authored *by* PR #183 and cannot be its own source of authority.
- **m-2 — `§10 A-6` paraphrases too far.** `CHATGPT_CONTINUITY_START_HERE.md:146` names "A-7 **refusal-only negative tests** with no guessed mapping" as a READY action; the packet renders it "Documentation-only preparation of A-7 decision packets is a named READY action". The packet (docs-only) is arguably within that spirit, but the citation does not say what is claimed.
- **m-3 — `§10 A-4`'s WBS `:7` anchor is weak.** `WBS:252` supports "A-7 remains PENDING / IT-8 PARKED_BLOCKED"; `WBS:7` only says A-7 is IT-8's obstacle. Drop `:7` or cite `:252` alone.
- **m-4 — `§10 A-5`'s source does not state a NO-DELTA rule.** `src/gate3/AGENTS.md` says "T1–T11 are frozen", "obey the repair/task's exact writable ownership", and "do not widen your own scope"; the `src/gate3/**`-NO-DELTA authority is `aprime7` decision `:47` and S1 §8 (as the packet itself acknowledges in `S2`, line 248). Cite those.
- **m-5 — `§8 R-19` uses `NOT_OBSERVED` as an evidence class.** `AGENTS.md` rule 6 and the packet's own `§3` header (line 53) treat `NOT_OBSERVED` as an availability condition. A synthetic Matroska-shaped file *is* constructible, so the honest class is "not constructed here"; the row should say that, not present `NOT_OBSERVED` as a class.
- **m-6 — `§13` line 328 cites the composition design as `§6, §7, §8, §10–§13, §18` but the decisive text for A-7 is `:158`, `:306`, `:373`, `:428`, `:439`, and the packet never quotes `:439`.**

---

## 4. Axis 7 — missed prior art / unreconciled contradiction

The packet's crosswalk is thorough (it even reconciles Lane C's error via `E-15`), but it never reconciles the single most important prior statement about A-7:

`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:439` (OQ-1) defines the container side as *"`container.py`'s selector counts **timing-bearing `vide` traks**"*, and `:158` says the same (*"the container index is the *N-th timing-bearing `trak`*"*). **The code does not do that.** `src/gate3/container.py:165-170` enumerates **all** direct `moov/trak` children and assigns `traks_index` *before* the timing filter, so the published ordinal is the **all-trak** ordinal. The packet's `§2` row for "all-`trak` ordinal" (line 39) gets the code right, but nothing in the packet says *the design premise was wrong, and that is why an audio-first file has `k == j`*. As written, a reader can hold both the packet and design `:439` as true, and then the "canonical OQ-1 case" (`R-02`) looks like a displacement case that `P2` happens to rescue — rather than the much stronger statement the packet actually earns: **for a plain ISO-BMFF `moov` file where FFmpeg exposes one stream per trak, there is no ordinal displacement to resolve at all; the residual A-7 risk is (i) `id` usability and (ii) payload attribution (M-1), not integer namespace drift.**

That reframing also changes `§1 Q1`'s "two different namespaces" — they are two different *roles* (a caller-chosen FF index vs a container ordinal) that **coincide per file**; the packet should say which prior documents assumed otherwise. `§13` should list the design lines `:158,:306,:373,:428,:439` it explicitly refutes, and `§2`'s OQ-1 row should carry a "superseded premise" note. Prior-art files that also touch A-7 and are not cited: `docs/agent-runs/2026-10-25-g3-it7-it8/it7-multiplicity-and-it8-parked.md`, `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/it8-provenance-handoff.md`, `docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/independent-review.md`, `docs/agent-runs/2026-10-25-g3-it0-ffprobe9/it0-authority-trace-and-verification.md`. At least the IT-7/IT-8 lane memo should be cited or explicitly dispositioned, because `IT-8` is the consumer A-7 unblocks.

---

## 5. Axis 4 — authority: does the packet overreach?

**No, not on the adoption question.** `§10 B-1` (line 283) puts "adopt `P2`" outside covered authority; `C-1` (line 294) says "any acceptance in `src/`" is not authorized; `S3`/`S4` are gated `BLOCKED_ON_A7_ADOPTION`; `S0` is docs-only; `§9` opens "Nothing here is authorized." The frozen paths are respected in the slice write scopes (`S1` excludes `src/gate3/**` and `source_snapshot.py`; `S2`/`S3` explicitly *ask* for the `src/gate3/**` grant via `B-7`/`B-2`; `S3` freezes `container.py` and `real_source_probe.py`; global STOP at line 262 includes "editing `src/gate3/container.py`"). `src/gate3/**` and `tests/**` are untouched (`git status` at the base shows the packet and `docs/agent-runs/2026-10-25-g3-a7-positive-mapping/` untracked; no tracked modifications). So the packet does **not** implement positive mapping before its governing contract is resolved, and it does not breach `aprime7` `:47` / `container.py` immutability.

The overreach is **citation-level**, not behavioural: `A-1` (test docstring as authority), `A-6` (loose paraphrase of `continuity:146`), `A-4` (weak `WBS:7`), `A-5` (wrong source for a NO-DELTA rule) — m-1..m-4. One genuine soft spot: `§6 P2`'s verdict cell says the rule "fits the single-integer contract because positional equality forces `k == j`". That is true, but it is used to soften `B-3` ("store vs re-derive") into a mere either/or. The acceptance *value* needs no schema change; the **refusal reason** (`B-4`, typed states) and the **bundle-level proof** (`B-1`) do, and those are contract changes. The packet should not let "no schema change needed" read as "no contract change needed".

---

## 6. Axis 6 — is `S1..S4` the minimum, correctly ordered, with correct scopes?

- **Order** `S2 → S3 → S4` is right (fixtures before predicate before adoption); `S1` is correctly parallel and independent. `S0` is done.
- **`S1`** is *not* minimal as written (M-3): it needs either a re-parse decision or a field it forbids itself from adding. Its scope also contains a glob (`tests/vip_fvs/**stream*mismatch*`) that is not an "exact write scope" (§9's own promise, line 236). Name the files.
- **`S2`** is right to require the `src/gate3/**` grant, but it is **not** just fixtures: `_tkhd` is called by `_trak_bytes` (`fixturegen.py:65`), which is used by `build_mp4` and therefore by **~15 test modules** that assert `sha256`-pinned bytes. Correcting `_tkhd` changes every fixture's bytes and digest. The packet's stop-guard ("if a conformant fixture changes any existing pin's expected outcome beyond `R-01..R-04`'s documented flips, stop and report", line 248) is exactly the right guard — but the packet should say up front that **every** digest-pinned fixture moves, so the guard will almost certainly fire, and `S2` may need a `B-7`-adjacent "fixture digest rebaseline" decision. `E-25`'s 1218-test claim is `NOT_OBSERVED` (line 81), so the blast radius is unknown at base.
- **`S3`** placement (`src/gate3/stream_identity_mapping.py`) is honest about needing `A-6`/`B-2`, and the rejected alternative (a `src/vip_fvs/` reader) is correctly framed. Its signature and purity are wrong (M-2).
- **`S4`** is the only slice that touches an authoritative consumer, and it correctly keeps `stream_index` semantics and forbids an upgrade of the derivation label. Its stop-guard ("if recording the proof is required by review, stop") is good, but it should also say: *if the predicate can only be evaluated by a **new** ffprobe invocation or a probe-argv change, stop* — otherwise `S4`'s "compute the predicate from the byte-authority-resolved bytes" could be read as licence to re-probe (`real_source_probe.py` is frozen in `S3` but not in `S4`'s scope).
- **No slice silently requires a schema change** — `S4`'s non-goal ("the mapping proof … is not yet stored") is explicit. But `B-1` (bundle validator) and `B-4` (typed refusals) are contract deltas that `S4`'s stop-guard would surface; the packet should say that `S4`'s acceptance evidence `D-2` ("exact refusal reasons asserted") cannot be met with a single message prefix.

---

## 7. Verified anchors — what I checked and what is wrong

Correct as written (spot-checked against the files, not exhaustive): `container.py:140-154,155-201,165-172,190-201,199,205-283,223`; `refinement.py:56-120,87-98,612-635,613,581-593`; `refinement_adapter.py:183-193,194-217,215,218-224`; `real_source_probe.py:192-206,198-206`; `real_source_service.py:52,209-211,281,291-296`; `local_preview.py:656,685,694,706,739,741,743,886,908,920`; `real_preview_verifier.py:113,128-159,148,158,375,380`; `coordinator.py:333,352-364,417`; `gate3/receipt.py:88-94`; `source_snapshot.py:158-163,168-178,201-252,707-724,810-811,837-859`; `qc.py:17,20`; `plan.py:163`; `fixturegen.py:21,54-92,78-92`; `functional_prototype.py:129-133`; `test_stream_namespace_safety.py:38,48,58,75-95,98-113,113,116-130,130,133-145,143,148-158,157-158`; `real_preview_receipt.py:121,141,252,277,377,379,536`; `src/gate0/media/probe.py:43-56,66`; `authority-disposition-matrix.md:28,29,38`; `aprime7` decision `:24,27,32,44,45,47`; `WBS:252,253`; `continuity:137,146,148`.

Wrong or mislabelled (each with the correction):

| # | Where | Claim | Correction |
| --- | --- | --- | --- |
| 1 | `§4` line 92, `E-22` line 78 | R1 argv is bare `-show_streams` / "no `-show_packets`" | `real_source_probe.py:163-167` includes `-show_frames -show_packets`; only `-select_streams` is absent |
| 2 | `E-17` line 73 | multi-video refusal code is `QC_NAMED_BYTES_STREAM_UNMEASURED` | `QC_NAMED_BYTES_UNMEASURABLE` (`qc.py:18`); the other code is the non-int-stream branch (`:20`) |
| 3 | `E-18` line 74 | `plan.py:73` compares same-namespace integers | `plan.py:73` is `is_binding_eligible(dict(ref))`; no integer compare. File prefix also missing for `:204-208,360` |
| 4 | `E-18` line 74 / `E-15` / `G-4` | `review_bundle … :360` compares "same-probe values"; "every downstream comparison is FF↔FF" | `review_bundle.py:360` is `artifact["stream_index"]` (TR) vs `refinement["selected_stream_index"]` (FF) |
| 5 | `§6 P1` line 145, `§10 B-5` line 287 | two green pins flip (`:133-145,148-158`) | only `:133-145` binds; `:148-158` never calls `_refine` |
| 6 | `G-9` line 128 | no test consumes `build_multi_trak_mp4` | consumed at `test_stream_namespace_safety.py:38,48` and `test_temporal_evidence_v1_matrix.py:220,225`; only `RECIPES` is dead |
| 7 | `R-20` line 222 | sole-video + `None` selector "ACCEPTS without proof" | refuses at `refinement_adapter.py:218-224`; selector is a required `int` (`refinement_request.py:24`), so the sole-video branch is unreachable from the adapter |
| 8 | `R-14` line 216 | adapter refuses at `:218-224` | `container.py:149` raises first → `refinement_adapter.py:185` |
| 9 | `R-18` line 220 | expected reason `(B-24)` | no `B-24` exists; `§10 B` ends at `B-8` |
| 10 | `§3` line 53 vs `E-11/E-15/E-22/E-23/E-24` | one class per row | five rows carry two classes |
| 11 | `§7.1(3)` line 163 | structural validity of `tkhd` | does not normalise the box header; a large-size `tkhd` (witness in `B-2a`) passes while the reader reads `creation_time` |
| 12 | `§9 S3` line 252 | `(probe_json, container_bytes, k)`, "no I/O" | cannot express predicate (1); (9) requires a path-based re-measure |
| 13 | `§9 S1` line 244 | derivation + `stream_count` available | neither is in the refinement record (`refinement.py:612-635`) |
| 14 | `§10 A-1/A-5/A-6`, `A-4` | authority sources | m-1..m-4 |

---

## 8. What this review did **not** establish

- No real-media measurement; no second demuxer; the payload-attribution assumption in M-1 is argued, not measured.
- The large-size-`tkhd` witness is a hand-constructed `/tmp` file built from repo fixture code; it is not a repo fixture and must be rebuilt by `S2` if the packet adopts `R-ID-REFUSE-TKHD-HEADER-UNSUPPORTED`.
- I did not re-run the pinned tests (the task forbids pytest runs needing real media; these four tests do not, but I kept the review static plus the single `ffprobe` experiment). "Current at base" claims in `§8` that I call wrong are wrong on **code reading**, which is sufficient for `R-14`/`R-20` because the deciding lines are single comparisons.
- I did not audit the four lane memos line by line; findings are against the packet and the source/test tree.

---

*Lane E verdict: `SHIP_WITH_FIXES`. `P2` is the right answer to A-7; this packet is not yet safe to act on until `B-1`, `B-2` and `B-3` are corrected.*
