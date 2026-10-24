# Gate 3 — Synthetic End-to-End Execution Evidence and Integration Repairs

Status: `SYNTHETIC_SLICE_EXECUTED_VERIFIED` (descriptor slice) — not Gate-3 production completion.

Authority: WBS G3.1.5 (current end-to-end software reconciliation) and G3.1.6 (repair only
demonstrated integration breaks), `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`;
lane design `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-lane-gap-analysis.md`;
pilot input envelope `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md`.

Baseline: `origin/main` = `fe2e5352a284f0ce39012eb42f062cd3a47681e2`.
Execution branch: `implementation/g3-editing-qc-fvs-20261025`
Worktree: `.worktrees/g3-editing-qc` (isolated; primary checkout untouched).
Environment: Python 3.14.9 (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`),
pytest 8.3.3, FFmpeg/ffprobe 9.0.2 (`/opt/homebrew/bin`), `PYTHONPATH=src:experiments:.`.

Scope this document covers: **generated synthetic media only.** No authentic archive media was
opened, no model was acquired or executed, no provider/cloud call was made, no production edit or
export was performed, and no Gate promotion is claimed.

---

## 1. Reproducible commands and results (descriptor slice)

CFR scenario (exact `run` entrypoint; single JSON line on stdout):

```
PYTHONPATH=src:experiments:. .venv/bin/python -m vip_fvs.cli run \
  --source <tmp>/input/cfr_4s_shape.source.json \
  --query "target phrase" --index-root <tmp>/index \
  --fake-embedder --scenario cfr_4s_shape --run-dir <tmp>/run
```

Result: exit 0, `"all_checks_passed": true`, `"failures": []`, `"fresh_process_readback_ok": true`,
`"export_eligible": false`.

VFR scenario (`--scenario vfr_nonuniform`, source `vfr_nonuniform.source.json`): exit 0,
`all_checks_passed true`, refinement recorded `time_domain "source_pts"`, `pts_ticks [0, 40, 80, 160, 280]`,
`time_base {"num": 1, "den": 1000}`, `nonuniform true`, `nominal_fps_shortcut_used false`,
`evidence_class "MEASURED"`, `binding_eligible true`; plan `plan_scope "SYNTHETIC_FIXTURE"`,
`export_eligible false`; `receipt_status "PASS"`, `local_slice_status "PASS"`,
`scope "LOCAL_SYNTHETIC_ONLY"`.

Baseline test suite (before any change): `pytest tests/gate3 tests/vip_fvs -q -p no:cacheprovider`
→ **1020 passed**.

## 2. Stage trace actually observed (not inferred from module existence)

| Stage | Observed persisted/recorded value |
| --- | --- |
| semantic candidate | `evidence_class "MATCHED"`, `time_domain "semantic_seconds"`, `binding_eligible false`, `refinement_eligibility "NOT_ELIGIBLE"` |
| exact source revision | fixture `fixture_id` bound to the sealed source descriptor; `source_sha256` equal before and after the run (`a63e6cc2…75209`, unchanged) |
| measured PTS/timebase | `refinement` record `time_domain "source_pts"`, integer `pts_ticks`, `time_base {num:1, den:25}` (CFR) / `{1,1000}` (VFR), `source_content_digest` bound, `evidence_class "MEASURED"`, `binding_eligible true` |
| human decision | `principal_kind "SYNTHETIC_HUMAN"`, `fixture_scope "SYNTHETIC_FIXTURE"`, explicit rationale — never projected as a real human decision |
| versioned edit plan | `plan_id "plan-1"`, `plan_revision 1`, `plan_scope "SYNTHETIC_FIXTURE"`, `export_eligible false`, `export_plan_structurally_valid true` |
| render/preview | `render.synthetic` — a deterministic `gate3.synthetic-render.v0` metadata artifact, **not media**; `production_renderer_selected false`, `production_eligible false`, `attribution_verified true` |
| independent verification | verifier report `agreement "AGREE"`, `verdict "PASS"`, `verifier_independent true` |
| technical QC receipt | `qc_scope "technical"`, `edit_qc_status "PASS"`, exactly one check `render_attribution` (`MEASURED`, PASS) |
| receipt continuity | `receipt_status "PASS"`, `authoritative_rederivation {manifest_status PASS, qc_status PASS, verifier_report_status PASS, verifier_errors []}` |

This trace is genuine and replayable, but it terminates in a metadata-blob renderer whose QC covers
the source container plus render attribution only. It does **not** measure a rendered output stream,
so it cannot satisfy the mission's "output stream and timing verification" requirement. That gap is
handled in §4.

## 3. Persisted evidence verification (24 files)

Artifacts written under `<tmp>/run/`: `run-manifest.json`, `receipt.json`, `render.synthetic`,
`verification/{container-measurement.json,verification-report.json}`,
`inventory/{source_manifest.json,discovery_authorizations.jsonl,policy_decisions.jsonl,source-native/source-native.mp4}`,
`index/generations/<sha>/{index.sqlite,index.sqlite-shm,index.sqlite-wal,manifest.json,vectors.f32,writer.lock}`,
`receipt-evidence/{receipt.json,lease-evidence.json,module-execution-records.json,axis/discriminating-vfr-report.json,axis/fixture-vfr.mp4}`.

Verified by re-hashing the persisted bytes (independent of the writer's own claims):

- `artifact_paths` (`render`, `source_native`, `verifier_report`) all resolve to existing files.
- `output_artifact_digests` holds **47 executed module/code digests** (repo-root-relative, not output
  file digests); all 47 recomputed and matched, 0 mismatches.
- `render.synthetic` sha256 `65e5b489b14a2c289eff1ceab8819dffe26eca4d3f21d001cd23bd2705689579`
  agrees across run manifest, receipt, QC report, verifier and summary.
- `source_native_content_digest` equals sha256 of `inventory/source-native/source-native.mp4`.
- Receipt `scope "LOCAL_SYNTHETIC_ONLY"`, `gate3_claimability_status "CLAIMABLE"`,
  `gate3_receipt.maturity_claimed "M1_CONTRACTED"`, `m3_would_be_claimable true`,
  `promotion_requires "explicit owner promotion record referencing this run"`,
  `non_claims ["no real-media execution", "no editorial PASS", "no production renderer selection",
  "no AI/model QC claim", "no archive-scale readiness"]`, `gate0_suite_executed false`,
  `tests_passed 1`, `discriminating_vfr_verified true`, `verifier_independent true`.
- `production_eligible` is absent (None) and `export_eligible` is `false` in the receipt; the render
  record and plan record both carry `production_eligible false` / `export_eligible false`.

Interpretation: `CLAIMABLE`/`M1_CONTRACTED` is a local synthetic-slice claimability status. It is
**not** Gate-3 acceptance, not production eligibility, and not export eligibility.

## 4. Demonstrated integration gap and repair

### 4.1 Gap G3-EXEC-1 — synthetic entrypoint accepted ambiguous/incomplete evidence and wrong identity

Reproduced before fixing (`run` is the only supported synthetic product entrypoint):

| Probe | Pre-fix behavior |
| --- | --- |
| `--fake-embedder` **plus** `--pilot-authorization <nonexistent>` | ran successfully → silent real→synthetic downgrade |
| CFR source + `--scenario vfr_nonuniform` | ran successfully → source/scenario identity mislabel |
| `.source.json` without a `recipe` key | ran successfully with fabricated default PTS `[0,40,80,120]` and timebase 1/25 recorded as `MEASURED` |
| non-JSON source bytes named `*.source.json` | ran successfully with fabricated default PTS |
| recipe `pts_ticks [0, 13.5, 25]` | ran successfully — `int()` truncated 13.5 → 13, silently altering the measurement input |

These violate the invariants "never fabricate timestamps", "no silent evidence upgrade", and mission
objective 7 (refuse ambiguous/incomplete evidence and incorrect identity).

Repair (TDD, base → head `57aba44f5`):

- New `src/vip_fvs/synthetic_recipe.py` (`load_synthetic_recipe`, schema `vip_fvs.fixture.v1`):
  validates the exact two-key envelope, canonical `content_sha256`, `fixture_id == scenario`,
  `source_kind "synthetic"`, video stream identity, integer `{num,den}` timebase,
  `media_timescale == den`, `origin_pts_ticks == pts[0]`, strictly increasing real integer PTS
  (bools/floats rejected), and `duration_ticks == pts[-1] + tail_duration_ticks`.
- `src/vip_fvs/coordinator.py`: the synthetic service now validates the recipe **before** creating
  the run directory and uses only validated descriptor values (no `.get` fallbacks, no `int()`
  coercion, no `fixture_id → scenario` fallback).
- `src/vip_fvs/cli.py`: `run --fake-embedder` with any real-mode input
  (`--pilot-authorization`, model flags, snapshot root, quotas, non-CPU device) refuses with
  `FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS`, matching `_product_runtime`.

Post-fix refusal matrix (all verified with exit codes; no run directory is created on refusal):

| Command condition | Exit | Error |
| --- | --- | --- |
| unknown `--scenario bogus` | 1 | `vertical-slice services are not configured` |
| `--fake-embedder` + `--pilot-authorization` | 1 | `FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS` |
| source/scenario identity mismatch | 1 | `SYNTHETIC_RECIPE_IDENTITY_MISMATCH` |
| envelope without `recipe` | 1 | `SYNTHETIC_RECIPE_ENVELOPE_INVALID` |
| non-JSON source bytes | 1 | `SYNTHETIC_RECIPE_SOURCE_NOT_JSON` |
| float PTS | 1 | `SYNTHETIC_RECIPE_PTS_INVALID` |
| duplicate / non-monotonic PTS | 1 | `SYNTHETIC_RECIPE_PTS_INVALID` |
| `resume-real` missing sealed bundle | 1 | `[Errno 2] No such file or directory …` (unchanged) |

Tests: `tests/vip_fvs/unit/test_synthetic_recipe.py` (15 cases) and
`tests/vip_fvs/integration/test_synthetic_entrypoint_refusals.py` (6 cases) were written first and
observed **RED** (CLI returned 0 on incomplete/mislabelled/ambiguous input — behavioural RED, not an
import/environment error), then GREEN. Full suite after the repair: **1041 passed**.

Commit: `57aba44f5` — `fix(gate3): refuse ambiguous synthetic fixture evidence and mixed run modes`
(5 files, +412/−6).

### 4.2 Gap G3-EXEC-2 — no non-production generated-media preview + output-timing QC entrypoint

Verified gap (independent read-only lane, memo `gate3-lane-gap-analysis.md`, verdict
`H1 CONFIRMED`): the editing/QC chain that renders real generated media, independently verifies the
**output stream and timing**, and issues a technical QC receipt has **no supported non-production
product entrypoint**. Three independent locks each suffice:

1. Front half: `prepare_real_source` requires a non-fake `CheckedLocalSemanticRuntime`
   (`src/vip_fvs/real_source_service.py:451-452`) plus a `PilotAuthorization` envelope with exact
   model/source/index/output pins (`:134-230`).
2. Authority: `HumanDecisionArtifact` admits only a real human principal
   (`src/vip_fvs/human_decision.py:62-65`, revalidated on load `:112`; frozen by
   `tests/vip_fvs/unit/test_human_decision.py:81-85`), and `build_real_edit_plan` requires that type
   (`src/vip_fvs/real_plan.py:276-282`).
3. Back half: `preview-real` requires a REAL plan + human-provenance pins
   (`src/vip_fvs/real_preview_receipt.py:218-255`), and `load_real_plan` drops `fixture_scope` and
   rebuilds `plan_scope "REAL"` (`src/vip_fvs/real_plan.py:691-780`).

The synthetic CLI never imports `local_preview` / `real_preview_verifier` / `real_preview_qc` /
`real_preview_receipt`; its renderer is the metadata `SyntheticRenderAdapter`
(`src/vip_fvs/coordinator.py:380-385`) and its QC has a single `render_attribution` check (`:401-413`).
The only injection seam (`RealSourceRequest.refinement_adapter`,
`src/vip_fvs/real_source_service.py:54-55`) bypasses nothing. The capability exists only inside tests
that forge `human:test` identity and stub the FFmpeg/ffprobe executables.

Repair in progress on this branch (see §6 for the verified result after completion).

## 5. CFR/VFR, audio/no-audio, and refusal reconciliation

- CFR (`cfr_4s_shape`): PTS `[0,13,25,38,50,63,75,88]` at timebase 1/25, tail 12 ticks → 100 ticks
  = exactly 4 s; selection uses the integer-rational half-open predicate, never seconds × nominal FPS.
- VFR (`vfr_nonuniform`): PTS `[0,40,80,160,280]` at 1/1000; deltas `[40,40,80,120]` ms; the run
  records `nonuniform true` and `nominal_fps_shortcut_used false`.
- Tail interval: the last frame's closure interval is not representable as a half-open
  source-PTS interval from observed ticks alone; the code refuses with `STREAM_TAIL_NOT_SUPPORTED`
  rather than inventing an end tick (documented in the pilot spec G-4).
- Audio: non-production preview policy is `VIDEO_ONLY_DROP_AUDIO_V1`
  (`src/vip_fvs/local_preview.py:105,266`), so `AUDIO_OBSERVED` is impossible by construction and is
  recorded as `NOT_OBSERVED`. An audio pilot scenario remains a prerequisite, not an achieved result.
- Refusals verified (unchanged real-path behavior): ambiguous identity, missing sealed artifacts,
  unsupported output scope, production/export scope, path escape, digest mismatch.

## 6. Missing product integration — verified fixture preview/QC entrypoint

Repair landed in three commits on `implementation/g3-editing-qc-fvs-20261025`:

- `23fa35597` `test(gate3): pin generated-synthetic fixture preview chain contracts` (RED: 29 failed in
  0.83 s with only missing-symbol/argparse errors, no environment failures)
- `34829bd6c` `feat(gate3): add non-production preview-fixture editing/QC entrypoint` (GREEN; suite
  1070 passed)
- scope-boundary hardening of the REAL entrypoint (see §6.2; suite 1072 passed)

### 6.1 The entrypoint and its command

New CLI subcommand `preview-fixture` (`src/vip_fvs/cli.py`), ffprobe-measured generated-media source
only, no model, no pilot authorization, no archival media:

```
PYTHONPATH=src:experiments:. .venv/bin/python -m vip_fvs.cli preview-fixture \
  --source /tmp/g3fix/source.mp4 \
  --provenance /tmp/g3fix/provenance.json \
  --output-root /tmp/g3fix/out \
  --ffprobe-executable /opt/homebrew/bin/ffprobe \
  --ffmpeg-executable /opt/homebrew/bin/ffmpeg \
  --run-id verify-run-1 --attempt-id verify-attempt-1
```

Inputs: a generated MP4 (`ffmpeg -f lavfi -i testsrc=... -f lavfi -i sine=...`, 160×90, 25 fps,
5 frames, `-video_track_timescale 1000`, with an AAC audio track) plus a canonical provenance sidecar
`{"generator": ..., "sha256": ..., "source_kind": "synthetic"}` that must match the source bytes.

Observed result (exit 0, single JSON line): `status PASS`,
`scope LOCAL_FIXTURE_NON_PRODUCTION_PREVIEW`, `plan_scope SYNTHETIC_FIXTURE`,
`principal_kind SYNTHETIC_HUMAN`, `production_eligible false`, `export_eligible false`,
`verifier_status PASS`, `technical_qc_status PASS`, receipt digest
`1a3ae94a4c8b5fbd99413100198ba394f8e812f4f7749b97dbff65f26990f28d`.

Chain actually executed (all real, no monkeypatch in the CLI run): real `ffprobe` measurement of
source-native presentation PTS → `gate3.refinement.refine` over a `PtsTable` → `SYNTHETIC_HUMAN` /
`SYNTHETIC_FIXTURE` editorial decision → sealed fixture plan (`build_fixture_plan_artifacts`,
`plan_scope SYNTHETIC_FIXTURE`) → sealed v1 `PreviewAuthorization` (`scope NON_PRODUCTION_PREVIEW`,
empty human pins, real ffprobe/ffmpeg SHA-256 tool pins) → real FFmpeg trim render
(`LocalPreviewAdapter`, `-copyts`) → independent verifier (verifier attempt ≠ producer attempt) →
`TechnicalQC.evaluate` → sealed fixture preview receipt.

### 6.2 Independent verification of the persisted artifacts (re-hashed, not assumed)

Receipt schema `vip_fvs.fixture_preview_receipt.v1`, scope `LOCAL_FIXTURE_NON_PRODUCTION_PREVIEW`,
canonical sealed JSON (re-encoding the record with its `record_digest` reproduces the bytes exactly).
All of the following were independently recomputed with real `ffprobe` and the product loaders:

- `preview.output_sha256` equals the SHA-256 of `fixture-f70aff…preview.mp4` (5781 bytes);
  `receipt.verifier.digest` / `receipt.technical_qc.digest` equal the file SHA-256 of `verifier.json` /
  `technical-qc.json`; `lifecycle.plan_digest` / `placement_digest` / `mapping_digest` /
  `refinement_evidence_digest` equal the plan readback and `refinement.json` values;
  `authorization.authorization_digest` equals the sealed authorization record digest.
- Source immutability: `source.sha256_before == source.sha256_after` and byte counts equal before and
  after rendering; the source file's SHA-256 is unchanged (`f70aff31…`) after the run.
- Output stream/timing measured independently: exactly 1 video stream (h264), `time_base 1/1000`,
  `duration_ts 40`, 1 frame at PTS 0; the source's audio track is absent from the output, consistent
  with `audio_policy VIDEO_ONLY_DROP_AUDIO_V1` and with `audio observation` remaining `NOT_OBSERVED`.
- Verifier: `status PASS`, `independent_of_producer true`, `measured_output_streams 1`,
  `measured_output_timebase 1/1000`, `measured_output_duration_ticks == expected_output_duration_ticks
  == 40`, `reason_codes []`, `production_eligible false`, `export_eligible false`.
- Technical QC: `status PASS`, `evidence_class MEASURED`, checks
  `independent_verification / output_stream_identity / output_timing / nonproduction_scope /
  attempt_identity` all PASS/MEASURED, verifier and QC `attempt_id` equal the requested verifier
  attempt, `production_eligible false`, `export_eligible false`, `NOT_OBSERVED` = visual editorial
  suitability, production render correctness, audio observation, provider/cloud inference.
- Fixture receipt additionally records `NOT_OBSERVED`: human editorial authority, visual editorial
  suitability, audio observation, production render capability, provider/cloud inference.
- Plan readback: `plan_scope SYNTHETIC_FIXTURE`, `real_authority_eligible false`,
  `export_eligible false`, projected decision `principal_kind SYNTHETIC_HUMAN` with
  `fixture_scope SYNTHETIC_FIXTURE` — a fixture plan is never readable as REAL authority.
- Cross-acceptance refusals (both directions): the fixture receipt is refused by
  `load_real_preview_receipt` (`unexpected real preview receipt identity`); a fixture plan is refused
  by `preview-real` with `PLAN_SCOPE_MISMATCH` before any authorization/render side effect (defense in
  depth added after reproducing the hazard below).
- Sealed-artifact integrity: a tampered receipt is refused (`fixture preview receipt is not canonical
  sealed JSON`); loading a receipt outside its authorized output root is refused
  (`preview output outside authorized output root`); a re-run into the same output root is refused
  (`OUTPUT_EXISTS`).

### 6.3 Cross-acceptance hazard reproduced and repaired

Before the repair, `preview-real` did not inspect `plan_scope`: a sealed fixture plan plus a sealed v1
`PreviewAuthorization` was accepted, the real renderer ran, and `verifier.json` / `technical-qc.json`
(MEASURED-looking REAL attestations) were written into a REAL output root before the chain failed at
`PREVIEW_PROVENANCE_REQUIRED` (no receipt). That is an evidence-class-upgrade hazard for synthetic
editorial authority. Repair: `_preview_real` now refuses any non-REAL plan with
`PLAN_SCOPE_MISMATCH` immediately after `load_real_plan`, before authorization loading or rendering;
new RED/GREEN tests in `tests/vip_fvs/integration/test_preview_scope_refusals.py` pin both the
refusal ordering (nothing rendered, empty output root) and the fixture readback scope.

### 6.4 Refusal matrix verified on the new entrypoint (all exit 1, no artifacts)

Rerun into same output root → `OUTPUT_EXISTS`; provenance SHA mismatch → `FIXTURE_PROVENANCE_MISMATCH:
provenance sha256 does not match the source bytes`; `source_kind:"real"` →
`FIXTURE_PROVENANCE_MISMATCH: provenance source_kind must be synthetic`; source inside output root →
`PATH_ESCAPE: fixture source must live outside the output root`; `--fake-embedder` →
`FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS: fake_embedder`; `--model-root` →
`FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS: model_root`; missing provenance sidecar →
`FIXTURE_PROVENANCE_REQUIRED`; audio-only source → `NO_ELIGIBLE_VIDEO_STREAM NO_VIDEO_STREAM` (no
output root created). A 2-frame generated source completes with one output frame at PTS 0 and
`duration_ts 40`; a source whose requested interval end is the stream tail is still refused by the
verifier's `STREAM_TAIL_NOT_SUPPORTED` rule (documented tail limitation, pilot spec G-4).

### 6.5 Scope discipline

The new path writes only its own sealed artifacts; it does not touch the REAL chain's authorization,
bundle, human-decision or receipt types, and it cannot emit `production_eligible` or `export_eligible`
true anywhere. The REAL path's byte-identical round-trip is preserved (full suite green).

## 7. Remaining real-media pilot prerequisites (bounded, no authentic media opened)

Derived in `gate3-pilot-input-spec.md` §7 (P-1…P-6) and §3; the load-bearing ones:

- P-1: an owner-signed `PilotAuthorization` envelope with exact self-digest, locality, stage scope,
  source path/digest, model root/identity/revision/weights digests, index digest, output root, expiry
  and revocation semantics.
- P-2: declared `SourceSnapshotStore` quotas (`max_source_bytes`, `max_store_bytes`) — both are
  required kwargs with no defaults.
- P-3: compose the two exact-timeline authorities (gap G-3): `prepare_real_source` measures ffprobe
  frame presentation PTS (`src/vip_fvs/real_source_service.py:301`) while
  `SourceSnapshotStore.bind_temporal_authority` (`src/vip_fvs/source_snapshot.py:547`) measures
  ISO-BMFF stts/ctts/elst from retained bytes; no product path proves the two agree for one revision.
- P-4: an audio-capable non-production preview policy before any `AUDIO_OBSERVED` claim.
- P-5: a corpus-separation registry (Gate-3 pilot media/judgments vs Gate-0 held-out label evidence);
  the pilot-spec marker convention is explicitly PROPOSED, not implemented.
- P-6: a real human reviewer artifact set and real editorial decisions; `SYNTHETIC_HUMAN` decisions
  are never real authority.

## 8. Production-export limitations (documented, not implemented)

No production renderer is selected (`production_renderer_selected false`); `export_eligible` is
`false` at every layer; technical QC PASS does not imply `production_eligible` or `export_eligible`;
visual editorial suitability, audio observation, provider/cloud inference, and production render
correctness remain `NOT_OBSERVED`. Production export requires a separately approved design and
operational scope (WBS G3.4) — it was not implemented or executed here. The concrete limitation
list is in `gate3-pilot-input-spec.md` §6.

## 9. WBS disposition

- **G3.1.5** — synthetic end-to-end trace executed with persisted evidence; single supported
  synthetic entrypoint verified (`run`); demonstrated defects reproduced and repaired; real missing
  end-to-end behavior enumerated (§4.2, §7). Marked complete only for the executed synthetic scope.
- **G3.1.6** — repaired the demonstrated synthetic-entrypoint integration breaks (§4.1) plus the
  non-production fixture preview/QC entrypoint (§6); no other repair was invented.
- **G3.2.1** — bounded V1 pilot input specification delivered (`gate3-pilot-input-spec.md`).
- G3.2.2/G3.2.3, G3.3, G3.4, G3.5 remain blocked on owner authorization / real media / acceptance;
  no Gate promotion is claimed.

## NOT_OBSERVED

`NOT_OBSERVED`: real-media execution; authentic archive access; model acquisition or inference;
provider/cloud inference; audio observation; visual editorial suitability of any real source;
production render correctness; production/export eligibility; Gate-3 acceptance; real human
editorial authority; inter-rater textual agreement; archive-scale readiness.
