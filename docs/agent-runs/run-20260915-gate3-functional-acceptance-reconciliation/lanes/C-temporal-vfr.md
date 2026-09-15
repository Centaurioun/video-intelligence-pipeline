# LANE C — Temporal / VFR correctness (Gate-3 functional acceptance reconciliation)

**Lane:** C (TEMPORAL / VFR CORRECTNESS) — **READ-ONLY**.
**Mode:** read-only. No file in `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` or
`/Users/yusuf/Repos/video-intelligence-pipeline` was created, modified or deleted. The only writes
are scratch files under `/tmp` and this memo. No subagents spawned.
**Date of lane run:** 2026-09-15 (local session clock).
**Candidate worktree inspected:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
**Worktree HEAD (exact SHA):** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only over the final
functional code commit)
**`FINAL_FUNCTIONAL_CODE_SHA`:** `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
**Frozen-bytes check:** `git diff 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -- src/gate3/` → **empty
output** (exit 0). Every source line cited below is byte-identical to `FINAL_FUNCTIONAL_CODE_SHA`.
**Scope of judgement:** source-native temporal correctness, VFR discrimination, half-open/tail/
duplicate semantics consistency, and nominal-FPS leakage on the honest F1/F2 path. Unsupported
hostile-timing cases are **not** reopened; security/authority surface is **out of scope**.

---

## 0. Scope-orientation facts established before judging

```
$ git rev-parse HEAD
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1
$ git diff --stat 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -- src/gate3/
(no output)                       # src/gate3 is byte-identical to FINAL_FUNCTIONAL_CODE_SHA
$ git diff --stat d36765212ecb34e0aa7565998b47969a2253d67e 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab
 ...ECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md | 243 ++++++++
 src/gate3/functional_prototype.py                  | 663 +++++++++++++++++++++
 src/gate3/render_adapter.py                        |   9 +-
 tests/gate3/test_functional_prototype_runner.py    | 223 +++++++
 .../test_reverse_resolution_half_open_boundary.py  | 115 ++++
 5 files changed, 1252 insertions(+), 1 deletion(-)
$ git show d367652:src/gate3/render_adapter.py | grep -n "lo<=int(frame)"
340:            if lo<=int(frame)<=hi:          # BASE_CODE_SHA: INCLUSIVE (the R1 defect)
$ git show d367652:src/gate3/fixturegen.py | grep -c vfr_nonuniform
1                                          # the recipe is frozen candidate code, not prototype-added
$ git show d367652:src/gate3/discriminating.py | head -1
"""Persisted B2 discriminating-VFR evidence re-measured from named container bytes."""
```

The temporal surface (`temporal.py`, `pts.py`, `ordinal.py`, `placement.py`, `container.py`,
`discriminating.py`, `refinement.py`, `fixturegen.py`) is **frozen candidate code**, not new
harness code. The only frozen-module change in the functional epoch is the one-line R1 predicate fix
in `render_adapter.py` (diff: 9 lines changed, 1 deletion), which is item C6 below.

---

## 1. Command + observed-output log

All commands run with `cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`, with
`PYTHONDONTWRITEBYTECODE=1` and `sys.path` prepended with `src/`, unless a path is shown. `docs/gate3/**`
and `.gate3-artifacts/**` are pre-existing untracked/local-only outputs; they were read only.

### C1 — boundary provenance is the measured PTS enumeration (index-addressed)

```
$ grep -rn "def select_intervals" src/gate3/functional_prototype.py
src/gate3/functional_prototype.py:143:def select_intervals(measurement, interval_indices):
$ sed -n '52,66p' src/gate3/functional_prototype.py
# Scenario case table.  Every interval is expressed as INDEXES INTO THE MEASURED presentation PTS
# enumeration, so no boundary is ever derived from seconds multiplied by a nominal frame rate.
CASES = {
    ("F1", "real"): {"recipe": None, "real": {"rate": 30, "duration": 2.0, "size": "64x48"},
                     "interval_indices": [(2, 32)]},
    ...
    ("F2", "recipe"): {"recipe": "vfr_nonuniform", "real": None, "interval_indices": [(0, 3)]},
    ("F2", "real"): {"recipe": None, "real": {"rate": 30, "duration": 2.0, "size": "64x48"},
                     "interval_indices": [(2, 20), (30, 48)]},
$ sed -n '332,340p' src/gate3/functional_prototype.py
    m = measure_source(source["path"])
    timescale = int(m["media_timescale"])
    intervals = select_intervals(m, case["interval_indices"])
    table = PtsTable(TimeBase(1, timescale), tuple(m["pts_ticks"]))
```

`select_intervals` (`functional_prototype.py:143-158`) reads `measurement["pts_ticks"]`, validates
`0 <= i < j < len(ticks)`, and returns `(ticks[i], ticks[j])` — a pure index lookup into the measured
enumeration, with an explicit `PrototypeError` if the enumeration is absent
(`:150-151`) or the pair is out of range (`:155-156`). No seconds literal and no frame-rate value
enters the function; `rate` appears only as the ffmpeg `lavfi` **generator** argument
(`:109-124`) and as an unbound advisory `declared_rate` provenance string.

### C2 — F1 interval independently re-measured from the persisted artifact and from `source.mp4`

```
$ python3 -c "... parse_iso_bmff_timing('.gate3-artifacts/.../F1-real/source.mp4') ..."
F1 timescale 15360 nb 60
F1 ticks[2],ticks[32] = 1024 16384
F1 delta_seconds = 1 ==1? True
$ ffprobe -v error -select_streams v:0 -show_entries stream=time_base,nb_frames,duration \
    -of json .gate3-artifacts/.../F1-real/source.mp4
{"streams":[{"time_base":"1/15360","duration":"2.000000","nb_frames":"60"}]}
$ ffprobe ... -show_entries packet=pts -of csv=p=0 .gate3-artifacts/.../F1-real/source.mp4 | head -35
0 512 1024 1536 2048 2560 3072 3584 4096 4608 5120 5632 6144 6656 7168 7680 8192 8704 9216 9728
10240 10752 11264 11776 12288 12800 13312 13824 14336 14848 15360 15872 16384 16896 17408
```

Persisted `F1-real/container-measurement.json`: `media_timescale = 15360`, `nb_frames = 60`,
`duration_ts = 30720`, `duration_consistency = "MATCH"`,
`pts_ticks = [0, 512, 1024, …, 16384, …, 30208]` — identical to the ffprobe packet PTS sequence.

**Exact rational math (independent):**
`(16384 − 1024) / 15360 = 15360 / 15360 = 1` exactly in ℚ → **1.0 s**, and
`refine`'s own record agrees: `chain-evidence.json` → `refinement.start_ticks = 1024`,
`end_ticks = 16384`, `time_base = {num: 1, den: 15360}`, `endpoint_semantics = "half_open"`,
`precision = "source-pts"`, `evidence_class = "MEASURED"`,
`produced_by_gate3_refinement_attempt = true`; `chain-summary.json` →
`refined_interval = {"ticks": [1024, 16384], "duration_seconds": 1.0}`.

**Index-notation note (not a defect).** `CASES[("F1","real")]["interval_indices"] = (2, 32)` are
**0-based** indices (code: `ticks[i]`), so the selected values are the PTS at 0-based index 2 and 32,
i.e. the **3rd and 33rd** presentation PTS in 1-based ordinal counting. The lane brief's
"2nd and 32nd measured presentation PTS" is correct only under 0-based index notation; the
substantive claim ("measured PTS (1024, 16384)") is exactly right.

### C3 — F2a re-measured from bytes; 19-vs-4 re-derived from code and from the persisted report

```
$ python3 -c "... parse_iso_bmff_timing F2-vfr/source.mp4 + gate3.discriminating arithmetic ..."
F2 fixture timescale 1000 pts (0, 40, 80, 160, 280) dur 780
F2 classify_vfr(declared=None) = true
F2 target_ticks 779 target_ms 779 naive 19 covering_tick 280 correct_ordinal 4 frame_count 5
F2 interval ticks[0],ticks[3] = 0 160 secs 4/25
$ ffprobe ... -show_entries stream=time_base,nb_frames,duration -of json .gate3-artifacts/.../F2-vfr/source.mp4
{"streams":[{"time_base":"1/1000","duration":"0.780000","nb_frames":"5"}]}
```

Persisted `.gate3-artifacts/.../F2-vfr/container-measurement.json`: `media_timescale = 1000`,
`pts_ticks = [0, 40, 80, 160, 280]`, `nb_frames = 5`, `duration_ts = 780`,
`duration_consistency = "MATCH"`; `source_bytes_sha256 = 56bbe0b4…` = sha256 of the persisted
`F2-vfr/source.mp4`. `chain-summary.json` → `refined_interval = {"ticks": [0, 160],
"duration_seconds": 0.16}`, `temporal = {"vfr": "true", "period": "Rational(70, 1)",
"basis": "measured_span", "discriminating": true}`,
`reverse_mapping[0].source_interval = [0, 160]`, `mapping.exactness = "exact"`.

Persisted `docs/gate3/evidence/discriminating-vfr-report.json`:
`fixture_measurement.vfr = "true"`, `fixture_measurement.pts_ticks = [0,40,80,160,280]`,
`fixture_measurement.media_timescale = 1000`, `control_measurement.vfr = "false"`,
`discriminating_vfr_verified = true`, `mandatory_checks_passed = true`, and
`checks[fixture_is_discriminating].detail = {"target_ticks": 779, "naive_ordinal": 19,
"correct_ordinal": 4, "frame_count": 5}`.

**Exact re-derivation of 19 and 4** from `src/gate3/discriminating.py:18-19`
(`_naive_vs_lookup_discriminates`):

- `target_ticks = max(0, duration_ts − 1) = max(0, 780 − 1) = 779`
- `target_ms = 779 * 1000 // 1000 = 779`
- `naive = 779 * 25 // 1000 = 19475 // 1000 = ` **19**
- `covering_tick(779)` = largest retained tick ≤ 779 = **280** (`pts.py:19-21`, `bisect_right`)
- `ordinal_of(280)` = **4** (index 4 of `(0,40,80,160,280)`; unique, so no occurrence argument is
  required — `pts.py:29-41`)

Both numbers reproduce exactly. 19 ≠ 4 → `disc` true. Note also that **19 is outside the 5-frame
retained enumeration**, so a nominal-FPS implementation does not merely disagree, it produces an
unresolvable ordinal.

### C4 — F2a source bytes and the two report copies

```
$ find .gate3-artifacts -name "*.mp4" -exec shasum -a 256 {} \;
56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b  F2-vfr/source.mp4
56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b  F2-vfr/vfr.mp4
56ab06f32f6975e7d2a2776b6fdf8c300377a63deea9fc87f66a336977fef88a  F2-vfr/receipt-axis/receipt-control.mp4
a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8  F1-real/source.mp4
8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966  F1-real/rendered_media.mp4
$ diff <(json.tool docs/gate3/evidence/discriminating-vfr-report.json) \
       <(json.tool .../F2-vfr/receipt-axis/discriminating-vfr-report.json)
153,154c153,154
<     "report_id": "dvr_a006d89875f53781",
<     "verifier_attempt_id": "attempt-20260915T155321Z-72496-aee02b1ed6a4ab72"
---
>     "report_id": "dvr_c43c6fc7784c838e",
>     "verifier_attempt_id": "att-F2-vfr"
```

All measurement blocks, shas, checks and the 19/4 detail are **identical** between the two copies;
only `report_id`/`verifier_attempt_id` differ. The canonical `docs/gate3/evidence` copy is an
independent invocation, not the F2-vfr chain attempt — see §4 observation O2.

### C5 — frozen semantic suites and the R1 control, executed on a `/tmp` copy

```
$ (copy of repo → /tmp/lanec-full) PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
    python3 -m unittest tests.gate3.test_reverse_resolution_half_open_boundary -v
Ran 7 tests ... OK
$ # same copy, predicate reverted to `lo<=int(frame)<=hi` (render_adapter.py only, /tmp only)
Ran 7 tests ... FAILED (failures=4)
AssertionError: 'p1' is not None : the exclusive end of the only placement is outside it and must not resolve
$ # restored, then all gate3 modules:
Ran 888 tests in 7.922s — OK (expected failures=2)
$ python3 -m unittest tests.gate3.test_functional_prototype_runner
Ran 11 tests ... OK
```

The R1 fix is **non-vacuous**: reverting the single predicate character flips 4/7 boundary controls
RED. The real candidate worktree was never written to —
`git status --porcelain` after all runs shows only the pre-existing untracked `?? docs/gate3/`.

### C6 — nominal-FPS leakage grep over the source tree

```
$ grep -rn "nominal\|\* *rate\|/ *fps\|fps\b\|frame_rate\|nominal_fps" src/gate3/ | grep -v .pyc
src/gate3/temporal.py:1:"""T1–T11 temporal semantics. Exact rational, source-native, no nominal-FPS frame inference."""
src/gate3/discriminating.py:16:    # ... Nominal-25-fps arithmetic is intentionally only
src/gate3/functional_prototype.py:54,81,146,196,590   # comments + check name + report flag only
$ grep -rn "\* *rate\|/ *fps\|fps *\*\|nominal" src/ scripts/ --include=*.py
src/gate0/adapters/decoder.py:4   # out-of-gate comment
(only the above gate3 lines)
```

**No occurrence of `seconds × nominal FPS` or `/ fps` exists anywhere in `src/gate3`.** The only
multiplication by a rate constant is the explicitly-labelled adversarial comparator
`discriminating.py:18` (`target_ms * 25 // 1000`), which never produces a binding (its own comment at
`:16-17` says so, and its result is recorded only inside the `fixture_is_discriminating` detail). See
also `render_media_ffmpeg` (`functional_prototype.py:192-216`): the ffmpeg `trim` bounds are
`float(_seconds(start_ticks, timescale))` — ticks divided by the **measured** timescale, formatted to
9 decimals — never a frame count over a nominal rate.

---

## 2. Per-claim classification

| # | Claim under test | Classification | Governing citation |
| --- | --- | --- | --- |
| C1 | Boundaries come from measured PTS enumeration indices; never `seconds × nominal FPS`; `CASES` `interval_indices` index `pts_ticks` | **VERIFIED** | `functional_prototype.py:52-54, 143-158, 332-337`; `container.py:11, 147, 175-178` |
| C2 | F1 refined interval `(1024, 16384)` at `1/15360` = exactly 1.0 s; ticks are the measured PTS at index 2/32 | **VERIFIED** | `F1-real/container-measurement.json`; `F1-real/chain-evidence.json`; ffprobe `time_base=1/15360`, 60 frames |
| C3 | F2a recipe `vfr_nonuniform`, measured `vfr == "true"`, PTS `(0,40,80,160,280)` @ `1/1000`, refined `(0,160)`, `discriminating_vfr_verified == True`, naive 19 vs measured 4 @ tick 779 | **VERIFIED** | `fixturegen.py:81`; `F2-vfr/container-measurement.json`; `docs/gate3/evidence/discriminating-vfr-report.json`; `discriminating.py:14-20, 24` |
| C4 | `classify_vfr` semantics; discrimination genuinely detects a nominal-FPS implementation | **PARTIALLY_VERIFIED** — semantics and the 19≠4 discriminator reproduce exactly; the comparator's rate is a hard-coded `25` rather than a fixture-declared nominal, and the criterion is inequality only (see Observation O3) | `temporal.py:20, 22-31`; plan `2026-09-13-gate3-editing-qc-implementation.md:906, 921-946` |
| C5 | Duplicate / tail / half-open semantics match frozen T1–T11 with no silent redefinition | **VERIFIED** | `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:21, 22, 25, 27, 34, 64, 66-70`; `CANONICAL_CONTRACTS.md:101-105`; `pts.py:19-41`; `temporal.py:37-51, 53-60`; `refinement.py:484-487` |
| C6 | `placement.py` freezes `endpoint_semantics == "half_open"`; R1 `lo <= frame < hi` matches authorized plan wording | **VERIFIED** | `placement.py:7, 12`; `render_adapter.py:347`; plan `…editing-qc-implementation.md:6484-6488` (`lo <= output_tick < hi` at `:6487`) |
| C7 | No `seconds × nominal FPS` derivation remains on the F1/F2 honest path | **VERIFIED** (no such derivation found); residual inclusive-endpoint precheck at `render_adapter.py:336` is **off the honest path** (Observation O1) | grep in C6; `render_adapter.py:276-281, 330-337` |
| C8 | Every temporal claim in the handoff §4 verifiable from code + evidence | **VERIFIED for F1/F2a/F2b/F3**; one provenance item **NOT_OBSERVED** (O2); no temporal claim refuted | handoff §4; artifacts under `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/` |

---

## 3. Frozen wording quotes (item C5 / C6)

Half-open — **`docs/architecture/CANONICAL_CONTRACTS.md:101-102`**:

> `Intervals are half-open `[start, end)` unless a named external standard requires`
> `another endpoint rule.`

and **`:105`**:

> ``VFR media may never derive source frames from `seconds × FPS` alone.``

Frozen invariant list — **`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:21-34`**:

> `- T1 half-open interval/tail rule;`
> `- T2 `source_frame` = 0-based retained presentation-order ordinal, duplicates retained;`
> `- T5 duration=end-start, last-frame extent separate;`
> `- T7 measured-span-primary VFR classification;`
> `…`
> `- no seconds × nominal FPS for exact VFR frame positions;`

Duplicate acceptance — **`:64`**: `**Acceptance:** duplicate PTS retain distinct ordinals; decode
order cannot masquerade as source-frame; unsupported timing cannot become binding.`
Tail — **`:69-70`**: `**Required result:** explicit tail marker, measured derivation, uncertainty/
assertion state and measurement references remain distinct from last-frame extent.` /
`**Acceptance:** tail records cannot silently upgrade to binding exactness without admissible
measured end-boundary evidence.`

**Implementation match — no silent redefinition:**

- Half-open: `temporal.py:54-56` (`Interval.__post_init__` raises
  `"only half-open endpoint semantics are admissible"`); `placement.py:7` default
  `endpoint_semantics:str="half_open"` and `:12` refusal `ValueError("outside initial scope")`.
  Recorded on every artifact: `F1-real/chain-evidence.json` →
  `refinement.endpoint_semantics == "half_open"` and `placements[0].endpoint_semantics == "half_open"`.
- Duration vs extent: `temporal.py:59-62` `duration_ticks = end_ticks − start_ticks` (raises on
  `end <= start`), `TailEnd` carries `end_is_stream_tail`/`extent_state` separately
  (`temporal.py:35-51`); `refinement.py:497-499` writes `extent_state` and an explicit
  `tail_measurement_ref` for tail records. F1/F2a both have `end_is_stream_tail == false`
  (`1024` and `160` are retained boundary members, `refinement.py:417-419`), so the tail path is not
  silently exercised.
- Duplicates retained: `pts.py:21-28` `ordinals_of` returns **every** ordinal whose PTS equals the
  tick (occurrence-aware), `:29-41` `ordinal_of` **raises** `"presentation PTS is retained more than
  once; occurrence required"` rather than collapsing; `ordinal.py:1-16` refuses any non-`RETENTION`
  dedupe policy and any non-presentation ordering for `source_frame`.
- VFR classification: implemented verbatim from the authorized plan —
  `temporal.py:22-31` is character-for-character the plan's `classify_vfr`
  (`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:921-946`), including
  `_within_one_tick` (`plan:906` / `temporal.py:20`), `p_measured = (ticks[-1]-ticks[0])/(n-1)`,
  `basis = "measured_span"`, the `DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE` deviation
  record with `governing_basis = "measured_span"`, and
  `verdict = "false" if all(_within_one_tick(d, p) …) else "true"`.

**`classify_vfr` semantics (item C4).** `(vfr, p, basis, deviation)`:
`n < 2 → ("unknown", None, "insufficient_sequence", None)`; otherwise the governing period is the
**measured mean span** `p = (ticks[-1] − ticks[0]) / (n − 1)` with `basis = "measured_span"`; a
supplied `declared_rate` only **confirms** (within one tick → `basis = "declared_rate_confirmed"`) or
is **recorded as a deviation** while the measured span stays governing. Deviation is therefore a
recorded inconsistency of a *declared* rate, never the VFR verdict itself; the verdict is
`"true"` (VFR) iff at least one consecutive delta differs from `p` by more than **one tick**
(integer cross-multiplied comparison, `temporal.py:20`). The prototype always calls it with
`declared_rate = None` (`functional_prototype.py:435`), so `deviation` is `null` in all runs.

R1 plan authority — **`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:6484-6488`**:

> `    def resolve_output_frame(self, out: dict, output_tick: int) -> dict:`
> `        for s in out["segments"]:`
> `            lo, hi = s["rendered"]`
> `            if lo <= output_tick < hi:`

The shipped predicate `src/gate3/render_adapter.py:347` is `if lo<=int(frame)<hi:` — the same
half-open rule against the identical hop; the accompanying authority comment at `:340-346` states
"every `TimelinePlacement` is frozen to `endpoint_semantics` `"half_open"`, so a placement owns
`[lo, hi)`". `placement.py:33-45` (comment on `validate_placement_set`) independently documents
"[0,100)/[100,200) are adjacent, not overlapping, so only `b.start < a.end` rejects."

---

## 4. Residual observations (non-defects)

**O1 — off-path inclusive endpoint in a fail-closed precheck.**
`src/gate3/render_adapter.py:336`: `if int(rendered[0])<=int(frame)<=int(rendered[1]) and …: raise
ValueError("mapping contradicts the rendered output segments")`. This is the **only** surviving
inclusive endpoint comparison in `src/gate3`, and it is evaluated **only** over caller-declared
mapping segments from `params["segments"]`/`params["samples"]`
(`render_adapter.py:276-281`). The F1/F2 render path's mapping is the identity hop with
`params = {}` (`F1-real/chain-evidence.json` → `mapping.params == {}`,
`mapping_form == "affine"`, `residual == 0`), so `_declared_segments` returns `[]` and line 336 is
**unreachable** for every scenario in this epoch. It is a refusal guard (raises), not a
selection/mapping decision, so it cannot mis-bind a boundary. The handoff §3 R3 already records this
as a deliberate decline ("It is a refusal path with no production writer … not required by an
honest-path defect"). **Assessment: not on the honest path; no temporal defect.**

**O2 — provenance mismatch on the canonical discriminating report.**
`docs/gate3/evidence/discriminating-vfr-report.json` carries
`verifier_attempt_id = "attempt-20260915T155321Z-72496-aee02b1ed6a4ab72"` and
`report_id = "dvr_a006d89875f53781"`, whereas the F2-vfr receipt-axis copy carries
`verifier_attempt_id = "att-F2-vfr"` / `report_id = "dvr_c43c6fc7784c838e"`. Everything substantive
(both source shas, both measurement blocks, all five checks, the 19/4 detail,
`discriminating_vfr_verified = true`) is identical. The F2-vfr receipt binds its own axis copy
(`F2-vfr/receipt-axis/discriminating-vfr-report.json`: `report_id dvr_c43c6fc7784c838e`), so no
receipt is bound to the stale digest. **Assessment: a provenance/attempt-identity observation for
the integration lane, not a temporal defect.**

**O3 — scope of the `fixture_is_discriminating` comparator.**
The comparator fixes the nominal rate at `25` (`discriminating.py:18`) instead of deriving a nominal
rate from the fixture; the `vfr_nonuniform` recipe declares none (`chain-evidence.json` →
`source.declared_rate == null`), so no fixture-declared nominal exists to compare against. Its
criterion is `naive != correct` only. This is sufficient to detect the class "ordinal derived from
seconds × nominal FPS" — for tick 779 the measured answer is 4 and the nominal-25-fps answer is 19,
which is not even a valid ordinal of a 5-frame enumeration — but it does not validate any specific
nominal rate. The comparator is explicitly and correctly quarantined from binding
(`discriminating.py:16-17`), and T7 (`contract:27`) plus `CANONICAL_CONTRACTS.md:105` make the
measured span the governing basis. **Assessment: adequate for the claims made; noted for precision.**

---

## 5. NOT_OBSERVED

- **NOT_OBSERVED — handoff §4 F1 "rendered output media … decodes cleanly (`ffmpeg -v error -i … -f
  null -` exit 0)" as a persisted artifact.** Reproduced here by re-running the decode
  (`decode_exit=0`) against `F1-real/rendered_media.mp4`; the *decode transcript* itself is not
  persisted under `.gate3-artifacts/`. The claim is functionally reproducible but its evidence is a
  re-execution, not a stored record.
- **NOT_OBSERVED — a declared-rate deviation case in the F1/F2 path.** `classify_vfr` is always
  called with `declared_rate = None` (`functional_prototype.py:435`), so
  `DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE` never fires in this epoch; the deviation
  record is exercised only by frozen unit tests, not by the persisted functional evidence.
- **NOT_OBSERVED — the F2a `vfr.mp4` and `source.mp4` are byte-identical** (both `56bbe0b4…`). This
  is by construction (`functional_prototype.py:436` regenerates the same `vfr_nonuniform` recipe
  into the same directory), and the discriminating axis pairs the **fixture** with the CFR control
  (`control_path`), not with `source.mp4` — but it means F2a's "fixture/control" separation is
  carried entirely by the separate `receipt-axis/receipt-control.mp4` (`56ab06f3…`, ts 25).
- **NOT_OBSERVED — hostile/unsupported timing cases** (duplicate PTS, non-zero origin, reordered
  `ctts`, multi-track ambiguity, empty/negative/multi-segment `elst`). Out of scope by instruction;
  only the frozen `pts.py`/`ordinal.py`/container refusal semantics were read, not executed.
- **NOT_OBSERVED — real-archive / provider / model timing.** No such surface exists in this epoch;
  every run's own `NOT_OBSERVED` list says so.

---

## 6. Lane verdict

Every temporal claim on the F1/F2 honest path — boundary provenance, the F1 exact-rational interval,
the F2a VFR measurement, the 19-vs-4 discrimination, T1/T2/T5/T7 conformance, the R1 half-open
repair and its non-vacuousness, and the absence of `seconds × nominal FPS` derivation — was
independently reproduced from the frozen bytes and the real modules. The two residuals (O1, O3) are
off-path/scope-bound, and O2 is a provenance note for integration. No temporal defect was found.

LANE_C_VERDICT: SOUND — F1 `(16384−1024)/15360 = 1` exactly and F2a `779*25//1000 = 19` vs measured `covering_tick(779)→280→ordinal 4` both reproduce from `FINAL_FUNCTIONAL_CODE_SHA` bytes, with the only inclusive-endpoint survivor (`render_adapter.py:336`) unreachable on the F1/F2 path.
