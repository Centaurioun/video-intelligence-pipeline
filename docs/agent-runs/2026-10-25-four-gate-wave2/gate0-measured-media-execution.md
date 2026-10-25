# Gate 0 — Measured Local-Media Sampling Path (Wave 2)

Status: **IMPLEMENTED + VERIFIED, NOT A GATE-0 PASS.**

This report records the Wave-2 advance of Gate 0 from an executable
synthetic-descriptor experiment to a genuinely measured local-media sampling
path, using only locally generated, non-protected MP4 fixtures.

## 1. Base, isolation and scope

- Base commit: `4144733cc3de04e928bff0c862693474a0a04c11` (`origin/main`,
  "Merge pull request #164 from Centaurioun/tracking/four-gate-evidence-20261025").
- Wave-1 product baseline merged through PR #163 (report:
  `docs/agent-runs/2026-10-25-four-gate-first-wave/gate0-diagnostic-execution.md`).
- Execution branch: `implementation/g0-measured-decoder-wave2-20261025`,
  isolated worktree `.worktrees/g0-wave2-20261025`.
- Wave-1 pre-change baseline in this worktree: `509 passed`.
- Write ownership respected: `src/gate0/**`, `tests/gate0/**`, Gate-0 execution
  reports. `src/vip_fvs/**`, `src/gate3/**`, shared canonical schemas, the WBS and
  `backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe`
  (`17edacbe64983ae284f09a8386377200bf538ec3`) were not modified.

## 2. What is now genuinely measured

A real local sampling path now exists, backed by a real FFprobe probe, a real
presentation-order frame listing, and exact-rational time-base conversion.

### 2.1 Tool identity (measured on this host)

- `ffprobe`: `/opt/homebrew/Cellar/ffmpeg/9.0.2/bin/ffprobe`,
  banner `ffprobe version 9.0.2 Copyright (c) 2007-2026 the FFmpeg developers`,
  `version_stdout_digest
  =77d70151c217e31ea81b22abeea5e5d09718d2c36c99691cc75bbf1aec705976`,
  `identity_digest
  =d3ee70fbd71a8edf050cb0f8f1497957963342a8ca10c7c984aa247fa06ac094`.
- `ffmpeg`: same 9.0.2 Homebrew build, `--enable-gpl --enable-libx264
  --enable-libx265 --enable-libvpx --enable-libsvtav1 --enable-videotoolbox`.
  FFmpeg is **not** invoked for sampling; frame evidence comes from
  `ffprobe -show_frames`. Its identity is recorded for provenance only.
- Every probe records tool role, resolved executable, version banner,
  configuration line, stdout digest and identity digest; `probe_ref` is an opaque
  digest of `{tool identity, raw output digest, source digest, argv}` and is
  reproducible across repeats.

### 2.2 Generated fixtures (ALL synthetic, generated at test time)

`tests/gate0/media/generated_media.py` generates fixtures into a temporary
directory with libx264/yuv420p/faststart; nothing is committed.

| fixture | params | measured facts (ffprobe 9.0.2) |
| --- | --- | --- |
| `cfr_25` | 160x120, 100 frames, 25 fps | 142951 B, time_base `1/12800`, `nb_frames 100`, duration 4.000000 |
| `cfr_30` | 160x120, 120 frames, 30 fps | 177204 B, time_base `1/15360`, `nb_frames 120` |
| `vfr_concat` | 10 declared frames, nonuniform durations | 19265 B, time_base `1/12800`, presentation ticks `0,512,1536,3072,3584,6144,7168,7680,9216,10240,10752` |
| `bframes` | 100 frames, 25 fps, `-preset veryfast -bf 3 -g 12` | 147304 B, time_base `1/12800`, `has_b_frames=2`, packets reordered `(0,-1024),(2048,-512),(1024,0),(512,512),(1536,1024),(3072,1536)…`, presentation ticks strictly increasing `0,512,…,50688` |
| `multi_stream` | 2 video streams + silent AAC | video tb `1/12800`, audio tb `1/44100` |
| `short` | 5 frames | 10927 B |
| `single_frame` | 1 frame | 5579 B |
| `corrupt_truncated` | truncated MP4 | rc 1, `moov atom not found` |
| `corrupt_empty` | zero-byte file | rc 1, empty JSON |
| `corrupt_truncated_faststart` | moov-first MP4 truncated to 60% | rc 0 partial success (silent partial decode) |

### 2.3 Measured presentation PTS / time base evidence (end-to-end run)

Generated media corpus used in the integration test and in the Lead's independent
smoke run (4 revisions, `window_count=1`, four-second windows):

| revision | fixture | time_base | frames decoded | presentation PTS range |
| --- | --- | --- | --- | --- |
| `rev_eval_sunrise` | `cfr_30` | `(1, 15360)` | 120 | `0 … 60928` |
| `rev_eval_office` | `cfr_25` | `(1, 12800)` | 100 | `0 … 50688` |
| `rev_eval_night` | `bframes` | `(1, 12800)` | 100 | `0 … 50688`, 100 distinct presentation PTS |
| `rev_dev_probe` | byte copy of `cfr_25` | `(1, 12800)` | 100 | identical source digest, no re-encode |

32 window sample targets were emitted (4 revisions × 1 window × 8 ticks). Every
`raw_pts.ticks` is an integer member of the real decoded presentation-PTS set and
equals the first real frame at/after `tick/2` seconds inside the half-open
four-second window. Anti-synthesis proof asserted in the integration test: 12
samples land off the nominal-FPS grid (e.g. 25 fps sources give tick 1 = 6656 vs a
naive 6400, tick 7 = 45056 vs 44800; 30 fps 0.5 s offsets coincide with real
frame boundaries and are covered by the exact-frame assertion instead).

### 2.4 Adapter behaviour that is now enforced

- **No FPS→frame-index inference.** Targets are matched only against measured
  integer presentation ticks with exact rational arithmetic
  (`normalized_pts` → `Rational`, half-open predicate by cross-multiplication).
- **No DTS substitution.** Frame-level `pkt_dts` from `ffprobe -show_frames` is a
  PTS copy (98/100 frames) and absent on EOF-flushed frames, so `dts_ticks` is
  always `None`; real DTS would require `-show_packets`, which the adapter does
  not consume.
- **Explicit stream selection only.** Absolute stream indexes are resolved to the
  video-ordinal and probed with `-select_streams v:<ordinal>`; returned
  `stream_index`/`media_type` are validated. `-select_streams <absolute>` can
  silently return audio frames and is never used.
- **Source immutability.** The source is digested before and after every probe and
  every decode (`SOURCE_MUTATED` on mismatch); digests are bound into
  `ProbeEvidence`, `MediaMeasurement` and the run manifest.
- **Bounded subprocess.** All tool calls go through a sanitized environment
  (`LC_ALL=C`, `LANG=C`, `TZ=UTC`, no ambient variables), per-stream output caps
  and a hard timeout; nonzero exits are observed, never raised.
- **Fail-closed evidence.** Missing / malformed / ambiguous evidence produces a
  stable reason code rather than a guess: `SOURCE_UNREADABLE`,
  `PROBE_TOOL_FAILED`, `PROBE_TOOL_TIMEOUT`, `PROBE_OUTPUT_TRUNCATED`,
  `PROBE_OUTPUT_MALFORMED`, `PROBE_OUTPUT_AMBIGUOUS`, `TIME_BASE_INVALID`,
  `SELECTED_STREAM_NOT_ELIGIBLE`, `AMBIGUOUS_STREAM`, `SELECTED_STREAM_MISMATCH`,
  `TIME_BASE_MISMATCH`, `FRAME_COUNT_MISMATCH`, `PARTIAL_STREAM_EVIDENCE`,
  `INCOMPLETE_STREAM_EVIDENCE`, `MISSING_PTS`, `INVALID_WINDOW_COVERAGE`,
  `DURATION_EVIDENCE_MISSING`.

## 3. Code changes

New:
- `src/gate0/media/proc.py` — bounded subprocess seam (`run_bounded`,
  `sanitized_environment`, `resolve_executable`).
- `src/gate0/media/tool_identity.py` — `ToolIdentity`, `measure_tool`.
- `src/gate0/media/probe.py` — `FfprobeAdapter`, `ProbeCapture`, `ProbeStream`,
  `ProbeFailure`; produces real `ProbeEvidence`.
- `src/gate0/media/decode.py` — `decode_frames`, `FfprobeFrameDecoder`,
  `FrameSequence`, `DecodeFailure`; presentation-order `DecodedFrame` sequence.
- `src/gate0/media_experiment.py` — generated-media corpus contract
  (`gate0.media-corpus.v1`), `MediaRevision`, `MediaCorpus`, `MediaMeasurement`,
  `load_media_corpus`, `measure_revision`, `measure_corpus`.
- `tests/gate0/media/generated_media.py` — deterministic fixture generation.
- `tests/gate0/media/test_bounded_process.py` (16), `test_real_probe.py` (25),
  `test_real_decode.py` (39).
- `tests/gate0/fixtures/generated-media/build_media_corpus.py` — deterministic
  media input builder.
- `tests/gate0/integration/test_media_end_to_end.py` (5),
  `tests/gate0/integration/test_verifier_payload_schema.py` (6).

Modified:
- `src/gate0/execution.py` — media-mode dispatch alongside the Wave-1 synthetic
  dispatcher (dispatcher not rewritten): `has_media_input`, media measurements,
  decoded-frame extraction, evidence-state routing, media tool provenance,
  evidence-class boundary projection, media-specific stop reason.
- `src/gate0/cli.py` — one-line dispatch condition extension.
- `src/gate0/labels.py` — gold uncertainty persisted as exact rationals
  (`{start:{numerator,denominator},end:{…}}`), canonical eight
  `time_domain` values, fail-closed on non-exact or non-canonical input.
- `scripts/verify-gate0.py` — new `--schema-payloads` that applies the checked-in
  closed schemas to real artifact payloads (`jsonschema` Draft 2020-12): per-record
  `payload` for `.jsonl`, parsed document for `.json`, LF-only non-empty text for
  `gate_decision.md`; prints per-artifact `PASS|FAIL`, `schema_payloads=PASS` or
  `schema_payloads=FAIL:<artifact>` with exit 30; fails closed on missing
  candidate root / registry mismatch / non-local `$ref` / missing `jsonschema`.
- `.gitignore` — re-include `src/gate0/media/` and `tests/gate0/media/` (the
  generic generated-media `media/` rule hid tracked implementation code).
- `tests/gate0/unit/test_split_labels.py` — +22 exact-rational uncertainty and
  canonical time-domain tests.

## 4. Evidence-class separation (what the run may and may not claim)

The media run manifest states this explicitly:

```json
{
  "evidence_class": "MEASURED",
  "corpus_kind": "generated_synthetic_media_not_experiment_evidence",
  "media_measurement_origin": "LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS",
  "evidence_class_boundary": {
    "media_sampling": "MEASURED",
    "embedding": "SYNTHETIC_FIXTURE",
    "ground_truth": "SYNTHETIC_FIXTURE",
    "experiment_result": "NOT_OBSERVED"
  },
  "run_decision": {
    "benchmark_status": "NOT_RUN",
    "gate_decision": "NOT_RUN",
    "stop_reason": "NOT_RUN",
    "stop_reason_detail": "GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS"
  }
}
```

- Generated-media sampling (probe, PTS, time base, window targets) is
  `MEASURED`.
- Embeddings are a deterministic SHA-256 stand-in, not model inference, and are
  labeled `SYNTHETIC_FIXTURE`.
- Gold labels are reused synthetic reviewer labels, `SYNTHETIC_FIXTURE`; the media
  run cannot and does not produce a Gate-0 acceptance decision. `report` exits
  20/`NOT_RUN` with a media-specific stop reason.
- Real-corpus experiment results remain `NOT_OBSERVED`.
- Host sandbox attestation remains `NOT_OBSERVED` (no bwrap execution on this
  host); the preflight path is unchanged and still requires the attestation
  environment bindings.

## 5. Test evidence

- Wave-1 suite before changes in this worktree: `509 passed` (235.42 s).
- After Wave 2, final Lead run of the full Gate-0 suite:
  `PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q`
  → **622 passed in 182.72 s (0:03:02)**, zero failures.
  (`python 3.11.9`, `pytest 8.3.3`, `jsonschema`, macOS arm64.)
- Static verifier: `scripts/verify-gate0.py --schemas --artifact-count=13`
  → `artifact_count=13`, `schemas=PASS`.
- New payload verifier against a real generated-media run:
  `scripts/verify-gate0.py --schema-payloads --candidate-root <run>`
  → 13 artifacts reported (`gate_decision.md=PASS`, `queries.jsonl=PASS`,
  `discovery_authorizations.jsonl=PASS`, `policy_decisions.jsonl=PASS`,
  `window_judgments.jsonl=PASS`), exit 30 with
  `schema_payloads=FAIL:source_manifest.json`. Remaining failing set
  (`source_manifest.json`, `split_manifest.json`, `gold_events.jsonl`,
  `window_sample_manifest.jsonl`, `run_manifest.json`, `ranked_candidates.jsonl`,
  `runtime_and_failure_ledger.json`, `metrics.json`) is exactly the
  contract-owner delta set, now detected instead of silent.
- Media run target conservation: `planned 32 / succeeded 32 / failed 0 /
  omitted 0 / quarantined 0`.
- Media lane specifics: `tests/gate0/media` 94 passed;
  `tests/gate0/integration/test_media_end_to_end.py` 5 passed;
  `tests/gate0/integration/test_verifier_payload_schema.py` 6 passed;
  verifier/schema subset 35 passed.
- Negative paths exercised: `INVALID_WINDOW_COVERAGE` (0.88 s VFR stream cannot
  fill a four-second window), `PROBE_TOOL_FAILED` (truncated MP4),
  `SOURCE_UNREADABLE` (zero-byte file), `PARTIAL_STREAM_EVIDENCE` (silent partial
  decode of a faststart-truncated MP4), `SELECTED_STREAM_MISMATCH`,
  `AMBIGUOUS_STREAM`, `TIME_BASE_MISMATCH`, `MISSING_TIE_EVIDENCE`.
- TDD record: RED observed before each implementation (e.g.
  `ModuleNotFoundError: No module named 'gate0.media.probe'`; verifier payload
  tests failed against `git show HEAD:scripts/verify-gate0.py`).

## 6. Schema / contract reconciliation (Objective D)

The executable synthetic path was verifier-green while 8 of 13 artifacts did not
satisfy the checked-in schemas, because `scripts/verify-gate0.py --schemas` only
checked schema-file existence. Wave 2 closes that verification hole
(`--schema-payloads`) and fixes the in-lane implementation defects it exposed or
that were safely fixable inside Gate-0 code:

In-lane, fixed under the approved contract:
1. PROCESS policy `allowed_artifact_types` now uses record types, not filenames.
2. Gold uncertainty persisted as exact rationals; canonical eight `time_domain`
   values; fail-closed on non-exact/non-canonical declarations.
3. `blinding.access_scope = "T08_only"` added to the prepared manifest.
4. Redundant ledger `timestamp` dropped.
5. Verifier payload-vs-schema validation added with positive/negative controls.

Needs a contract-owner / shared-schema change (NOT applied — outside Gate-0 write
ownership, and frozen thresholds untouched): see
`docs/agent-runs/2026-10-25-four-gate-wave2/contract-owner-proposal.md` for exact
JSON-pointer deltas D1–D8 (ranked-candidate interval identity, window sample
status/homes, rational gold uncertainty, canonical time domains, manifest/ledger
artifact-type enums, representation vocabulary, multi-record document schemas,
frozen dotted metric ids, spec §9.2 matrix sync).

Also deferred, in-lane but not regressible this wave: `temporal.py` status
renames (`SUCCEEDED`→`SELECTED`, `MISSING_PTS`→`MISSING`), unique per-window
`interval_id`, and dropping duplicated interval fields from ranked candidates once
D1 lands. These are recorded, not silently changed, because the sampling status
vocabulary is consumed by the frozen sampler tests.

## 7. WBS status (reported, not edited)

- **G0.1.4** (readiness reconciliation): substantially advanced — a real
  probe/decoder sampling path now exists and is exercised end to end on generated
  media; schema drift is inventoryed exactly and split into in-lane vs
  contract-owner work. Not closed: contract-owner deltas D1–D8 remain open.
- **G0.1.1–G0.1.3, G0.2.1**: remain complete (unchanged).
- **G0.1.5** (authorized corpus), **G0.2.2/2.3**, **G0.3.x**, **G0.4.x**: unchanged
  / still open. Real Gate-0 experiment evidence is still `NOT_OBSERVED`.

## 8. Non-claims

- No Gate-0 PASS, no benchmark decision, no threshold change, no protocol change.
- No protected archive access, no model download or provider call, no authentic
  embedding inference, no real-source edit/export, no Gate promotion.
- Generated-media success is **not** completion of the real Gate-0 experiment; it
  is the measured local sampling substrate the real corpus will later be run on.
- Next dependency-safe work: contract-owner adjudication of D1–D8, then a
  schema-valid media run; G0.2.2 query preparation can proceed in parallel.
