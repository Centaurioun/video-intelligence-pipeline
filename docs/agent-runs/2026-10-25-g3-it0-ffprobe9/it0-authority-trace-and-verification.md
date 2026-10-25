# G-3 IT-0 — FFprobe 9.x merged payload-shape repair (authority trace + verification)

- **Run/lane:** `run-2026-10-25-g3-cprime-v1` / `lane-it0-ffprobe9`
- **Owner goal:** VIP-G3-CPRIME-STRICT-V1-IMPLEMENTATION (2026-10-25 session direction)
- **Base SHA:** `4144733cc3de04e928bff0c862693474a0a04c11` (`origin/main`, merge of PR #164)
- **Branch/worktree:** `implementation/g3-it0-ffprobe9-merged-frames-20261025` in
  `.g3cprime-worktrees/it0` (isolated worktree; single writer: lead)
- **Related:** design PR #165 @ `91461b69f24461540235cddb49a7d176f2180bbf` (Dv-9 / IT-0),
  plan PR #167 @ `51629849d9687e6345e2f69e10e4b62b671551f9` (Task 1)
- **Scope class:** demonstrated integration break repaired only; no C′ composition
  behaviour, no schema/refusal/namespace change, no real media, no model/provider,
  no export/render, no Gate promotion.

## 1. Why this is authorized now

The Owner's authoritative scope clarification (PR #165 comment, 2026-10-25T00:25:24Z)
requires every remaining detailed delta to be traced to preexisting governing authority
or to receive an explicit bounded disposition. IT-0 is traceable, and does **not** depend
on the still-open C′ design/plan PRs:

1. **`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` (OWNER-APPROVED),
   G3.1.6 "Repair only demonstrated integration breaks"** (lines 216–220) — the repair
   class already used for `57aba44f5`, `23fa35597`, `34829bd6c`; it preserves "exact
   streams/PTS/timebase" and "fail-closed ambiguity". Dv-9 is a measured integration
   break: on the installed FFprobe 9.0.2 the approved endpoint projection observes **0**
   presentation ticks and a real preparation fails closed at
   `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`.
2. **Root G frozen spec** `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
   §3.2 (lines 124–136) requires endpoint candidates to be "derived only from measured
   frame presentation evidence of the selected stream", fixes the alias order
   (`best_effort_timestamp → pts → pkt_pts`), requires exactly one tick per frame, and
   requires duplicate multiplicity to be preserved. Those normative clauses are unchanged
   here; only the JSON container key that carries the *same* frame records is tolerated.
3. **No frozen interface changes.** This lane does not alter: the probe argv
   (`src/vip_fvs/real_source_probe.py` untouched), canonical probe artifact bytes,
   `RealSourceProbeBinding`, any public function signature, any refusal code, any
   evidence class, any timebase/coordinate rule, any plan/receipt schema, or
   `src/gate3/**`. `_observed_pts` remains diagnostics-only. The new module is private
   (`src/vip_fvs/ffprobe_frame_rows.py`) and additive.
4. **Owner direction to prioritize IT-0** (PR #165 comment 6391314845 recommendation,
   carried into the current session direction) is consistent with the trace above; it is
   not treated as an independent grant for any other A-item.

**Deliberately excluded from this lane** (per the authority disposition matrix,
`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md`):

- `src/vip_fvs/cli.py` — the design/plan claim that `_fixture_source_probe` breaks on
  FFprobe 9.x is **not reproducible**: its argv requests only `-show_frames`
  (no `-show_packets`), so the 9.x merge is not triggered; it still receives legacy
  `frames`. Root G §1.3/§8 additionally exclude `cli.py`. No demonstrated break ⇒ no
  repair. If that argv ever requests packets, a separate disposition is required.
- IT-1/IT-3/IT-4/IT-5/IT-6 and all C′ composition behaviour (blocked on A-1/A-3/A-5/A-6/
  A-7/A-12 contract dispositions).
- Any `elst` origin application (strict V1; nonzero origin remains refused).

## 2. Measured defect (reproduction)

Toolchain observed: FFmpeg/FFprobe **9.0.2** (`/opt/homebrew/bin`), Python 3.14.9
(`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`).

```
ffmpeg -v error -f lavfi -i testsrc=size=160x120:rate=30:duration=2 \
  -c:v libx264 -pix_fmt yuv420p /tmp/g3it0/cfr.mp4
ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets /tmp/g3it0/cfr.mp4
```

Payload keys: `['format', 'packets_and_frames', 'streams']`; 120 merged rows
= 60 `type=="frame"` + 60 `type=="packet"`; **no** `frames` / `packets` keys.
Frame rows carry `best_effort_timestamp`, `pts`; packet rows carry `pts`, `dts`
(frames carry no `dts`; decode timestamps only appear on packets).

Pre-repair reader behaviour on this payload: `real_source_service._frame_presentation_pts`
⇒ `()` (reads `payload["frames"]`), so a real preparation refuses with
`SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`; `real_preview_verifier._evidence_facts`
raises `SOURCE_PTS_EVIDENCE_INVALID`; `local_preview` readers observe no PTS.
Legacy `{"frames": [...], "packets": [...]}` payloads were unaffected — the break is
specifically the merged layout produced by the production probe argv.

Post-repair, through the real production probe seam
(`probe_real_source(...)` on the generated clip, captured in `/tmp/g3it0-real-e2e.txt`):

```
payload_keys: ['format', 'packets_and_frames', 'streams']
merged_rows: 120  frame_count: 60  packet_count: 60
frame_presentation_pts: 60  first: (0, 512, 1024, 1536, 2048)  last: (29184, 29696, 30208)
observed_inventory: 60
```

## 3. RED → GREEN

**RED** (`/tmp/g3it0-red.txt`, captured before the module existed):

```
E   ModuleNotFoundError: No module named 'vip_fvs.ffprobe_frame_rows'
ERROR tests/vip_fvs/unit/test_ffprobe_frame_rows.py
```

**GREEN** after implementation:

```
PYTHONPATH=src:experiments:scripts python -m pytest \
  tests/vip_fvs/unit/test_ffprobe_frame_rows.py -q
34 passed
```

The new test module includes a real-tool case (skipped only when the binaries are absent)
that generates the two-second clip, verifies the merged layout is actually emitted, and
asserts 60 frame rows / 60 packet rows / 60 exact `best_effort_timestamp` ticks through
`_frame_presentation_pts`.

Canonical repository-wide invocation (no root pytest config exists; convention recorded in
`docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-synthetic-execution.md:43`):

```
PYTHONPATH=src:experiments:scripts python -m pytest tests/gate3 tests/vip_fvs \
  -q -p no:cacheprovider
=> 1105 passed in 5.19s
```

Pre-change baseline measured in a detached worktree at exactly
`4144733cc3de04e928bff0c862693474a0a04c11`:
`1072 passed in 6.08s` for the same canonical selection; post-change `1105 passed`
(+33 new adapter/reader tests). The historical 1072 recorded for the four-gate wave is
therefore re-confirmed at this base, and no pre-existing test regressed.

Workspace verifier (`bash scripts/verify-workspace.sh`) on the isolated worktree reports
four failures that are **environmental and pre-existing**, proven by running the identical
script on an unmodified detached worktree at `4144733cc`: the same four failures occur
there — `local branch is not main` (a feature worktree by construction), `py_compile`
blocked from writing the macOS Python bytecode cache under the file sandbox,
`reference-pack source/map integrity check failed` because pinned `external/` sparse
checkouts are not materialized in a fresh worktree, and `prototype .env.local is absent`
(both it and the prototype directory exist only in the primary local checkout). This change
touches none of the surfaces these checks inspect. The tracked-file high-confidence secret
scan and credential-file checks **pass** on the change set.

## 4. Change inventory

- `src/vip_fvs/ffprobe_frame_rows.py` (new, private shape adapter):
  `FRAME_PRESENTATION_ALIASES`, `PACKET_PRESENTATION_ALIASES`,
  `FfprobePayloadShapeError(ValueError)`,
  `normalized_frame_rows(payload) -> tuple[Mapping, ...]`,
  `normalized_packet_rows(payload) -> tuple[Mapping, ...]`.
  Accepts legacy `frames`/`packets` and merged `packets_and_frames` (discriminator
  `type == "frame" | "packet"`); returns raw row mappings in payload order, so alias
  precedence, multiplicity, stream admission and de-duplication stay with each owning
  reader. Fails closed on: non-object payload, non-array layout, non-object row, unknown or
  missing merged `type`, and conflicting layouts when both are present (per-row
  `stream_index` + first valid presentation-alias tick must agree).
- `src/vip_fvs/real_source_service.py`: `_frame_presentation_pts` reads via the adapter and
  maps a shape error to the existing `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` refusal;
  `_observed_pts` (diagnostics only, no product caller) reads via the adapter. Alias order,
  one-tick-per-frame, order and duplicate multiplicity unchanged.
- `src/vip_fvs/real_preview_verifier.py`: `_evidence_facts` reads via the adapter and maps
  a shape error to the existing `SOURCE_PTS_EVIDENCE_INVALID` refusal. Existing per-row
  stream rules and `sorted(set(...))` collapse are **unchanged** (IT-7 is not in this lane).
- `src/vip_fvs/local_preview.py`: both same-payload readers (the membership-only reader near
  `:649` and the measured-PTS reader near `:878`) read via the adapter inside their existing
  fail-closed `try` blocks; no semantic change.
- `tests/vip_fvs/unit/test_ffprobe_frame_rows.py` (new): adapter contracts, conflict and
  malformed refusals, duplicate multiplicity, the four migrated readers, and the guarded
  real-tool measurement.
- `docs/agent-runs/2026-10-25-g3-it0-ffprobe9/` (this memo): durable verification record.

## 5. Accepted limitations / NOT_OBSERVED

- Real/archive media, authentic models/providers, production preview/render/export and Gate
  promotion were **NOT_OBSERVED** and are not authorized here. Only locally generated
  synthetic MP4s were measured.
- Only the two FFprobe layouts actually observed (legacy split arrays; 9.x merged
  `packets_and_frames`) are accepted. Any other future shape is refused, not guessed.
- `cli.py` remains on the legacy reader shape by decision (see §1) — not a defect at the
  current argv.
- The composition endpoint (C′), `elst` origin handling, stream-index→trak mapping and
  tail policy are untouched; IT-0 alone does not produce composed temporal authority.
- Multiplicity/stream-rule divergence (IT-7) and vacuous provenance guards (IT-8) were
  observed as preexisting code facts but deliberately left unchanged here.
- Real B-frame/VFR merged payloads were not separately measured in this lane (only the CFR
  30 fps generated clip); the adapter is layout-only and does not interpret timing, so this
  is a coverage limitation, not a behavioural assumption. Dv-9 was likewise measured by the
  design lane on its synthetic corpus.

## 6. Next READY tasks (from the authority disposition matrix)

1. **IT-7** multiplicity restoration (`real_preview_verifier.py` and `local_preview.py`
   `sorted(set(...))` collapse) + recorded admission-rule decision (projection excludes,
   verification refuses). Trace: Root G §3.2(7)/§9.4/§12.
2. **IT-8** refusal-only non-vacuous provenance requirements in `real_preview_verifier.py`
   (do not derive byte/stream/timescale facts without a separate disposition).
3. **A-2/IT-2 RED evidence capture** (synthetic ISO-BMFF payload) — measurement only until
   the v2 evidence-schema disposition (A-3) lands.
4. A-9 strict-V1 rule recorded as settled authority (no code).
5. Blocked pending explicit Owner/contract-owner disposition: A-1, A-3, A-5, A-6, A-7,
   IT-6, A-12/IT-5 receipt field, A-11 derivation subset.
