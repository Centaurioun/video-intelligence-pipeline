# LANE_L_E2E — Whole-Pipeline End-to-End (Root-O Cold Falsification)

LANE_ID: `L` (whole-pipeline integrated synthetic/generated-media E2E)

SUBJECT_SHA: `458960a855800ff915a7ab26f7f511f6dcfbf557` (frozen software candidate; verified `git rev-parse HEAD` == this SHA on branch `execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`, worktree `.worktrees/software-architecture-completion-20260925-v1/root-o`)

WRITE MODE: REVIEW-ONLY. This memo is the only artifact written. No `src/**`, `tests/**`, `scripts/**`, `schemas/**`, `config/**`, `docs/**` or other `.orchestration/**` path was modified. All scratch, harness code, synthetic/generated media and outputs live under `/tmp/root-o-lane-l/`. No dependency installation, no provider/model/cloud call, no model/checkpoint download, no embedding-model download, no protected/archive media, no production render/export. Git status after the lane: `?? .orchestration/software-architecture-completion-20260925-v1/goals/root-o/` (only the pre-existing untracked lane directory).

---

## REFS/BLOBS VERIFIED

Resolved **before** consuming (all verified by `git cat-file -e` / `git rev-parse <ref>:<path>`):

| Artifact | Ref / expected blob | Observed |
|---|---|---|
| Launcher | `ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9:docs/handoffs/.../ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | present; read (full) |
| Master design | `2527dfb91b80ddd3138ecff14f3bf375c84380b8:docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md` = `bd82a8a878ff28771ff57f98ad617655869c1df7` | MATCH |
| Root-N final normalized evidence head | `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | present |
| root-n `handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | MATCH |
| root-n `VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | MATCH |
| root-n `PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | MATCH |
| Root-O HEAD | `git rev-parse HEAD` | `458960a855800ff915a7ab26f7f511f6dcfbf557` (== subject) |

Noted (not a blocker for this lane, recorded for the aggregator): the master design blob **does not exist** at the candidate tree or at `d9533a4f` — `git rev-parse 458960a8…:docs/superpowers/specs/2026-09-25-…-design.md` → `fatal: path … does not exist`. It exists only on the planning ref. This is consistent with it being a planning artifact.

Environment facts (measured): non-Gate-0 `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` = Python 3.14.7 + pytest 8.3.3; Gate-0 sanctioned `.venv-gate0/bin/python` = Python 3.11.9; `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe` = **FFmpeg/ffprobe 9.0.1**; `tempfile.gettempdir()` on this host = `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T` (NOT `/tmp`).

---

## COMMANDS

All commands run with `cwd` = `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`.

### C1 — Coordinated vertical slice E2E (the real public entrypoint), CFR + VFR
```
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/e2e_slice.py /tmp/root-o-lane-l/run-cfr cfr_4s_shape
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/e2e_slice.py /tmp/root-o-lane-l/run-vfr vfr_nonuniform
```
(`/tmp/root-o-lane-l/e2e_slice.py` calls `vip_fvs.run_vertical_slice(...)` after `tests.vip_fvs.fixtures.materialize.materialize_fixture(scenario, input_root)`; it is a thin driver over public entrypoints, no monkeypatching.)

Observed (CFR): `SRC_IMMUTABLE True`, `ALL_CHECKS_PASSED True`, `EXPORT_ELIGIBLE False`, `RECEIPT_STATUS PASS`, `LOCAL_SLICE_STATUS PASS`, `GATE3_CLAIMABILITY CLAIMABLE`, `FRESH_READBACK True`, `STAGES ['inventory','retrieval','refinement','editorial','render','verification','qc']`.

Observed (VFR): `SRC_IMMUTABLE True`, `ALL_CHECKS_PASSED True`, `EXPORT_ELIGIBLE False`, `RECEIPT_STATUS PASS`, `LOCAL_SLICE_STATUS PASS`, `GATE3_CLAIMABILITY NOT_CLAIMABLE`, `GATE3_REASON CANDIDATE_IDENTITY_UNBOUND`, `FRESH_READBACK True`.

Observed stage values from `/tmp/root-o-lane-l/run-vfr/result.json`:
```
candidate: MATCHED semantic_seconds binding_eligible=False refinement_eligibility=NOT_ELIGIBLE
refinement: pts=[0,40,80,160,280] tb={'num':1,'den':1000} nonuniform=True nominal_fps_shortcut_used=False binding_eligible=True
            source_content_digest == receipt.source_content_digest
editorial: principal_kind=SYNTHETIC_HUMAN fixture_scope=SYNTHETIC_FIXTURE principal_ref=fixture:synthetic rationale=<non-empty>
plan:      plan_scope=SYNTHETIC_FIXTURE export_eligible=False source_revision_ids=['vfr_nonuniform']
render:    production_eligible=False production_renderer_selected=False attribution_verified=True export_eligible=False
qc:        status=PASS      verifier: agreement=AGREE
receipt:   export_eligible=False scope=LOCAL_SYNTHETIC_ONLY
```
CFR equivalents: `refinement.pts=[0,13,25,38,50,63,75,88]` tb `1/25`, same candidate/editorial/plan/render/qc shape, `gate3_claimability_status=CLAIMABLE`.

### C2 — Same CLI through `python -m vip_fvs.cli run` (exit-status surface)
```
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m vip_fvs.cli run \
  --source /tmp/root-o-lane-l/cli/input/vfr_nonuniform.source.json --query "target phrase" \
  --index-root /tmp/root-o-lane-l/cli/index --fake-embedder --scenario vfr_nonuniform \
  --run-dir /tmp/root-o-lane-l/cli/artifacts > /tmp/root-o-lane-l/cli/stdout.json 2>/tmp/root-o-lane-l/cli/stderr.txt
```
Observed: `CLI_EXIT_CODE=0`; stderr byte count `0`; from the printed document: `all_checks_passed: True`, `export_eligible: False`, `receipt_status: PASS`, `local_slice_status: PASS`, `gate3_claimability_status: NOT_CLAIMABLE`, `gate3_non_claimability_reason: CANDIDATE_IDENTITY_UNBOUND`, `fresh_process_readback_ok: True`.

### C3 — Real-source preparation E2E on generated media with real local tools (DEF-8 input side)
```
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/def8_e2e.py
```
Generated input: `ffmpeg -f lavfi -i testsrc=size=160x90:rate=25 -frames:v 3 -c:v mpeg4 -g 3 -pix_fmt yuv420p -video_track_timescale 1000 /tmp/root-o-lane-l/def8/generated-real-source.mp4` (6594 bytes, sha256 `6cecf4c7…12bb`). Runtime = `vip_fvs.local_semantic.checked_runtime(fake=False)` with injected unit-norm constant embedders (no model, no download, no network). `probe_executable=/opt/homebrew/bin/ffprobe`.

Observed:
```
GENERATED_MEDIA …/generated-real-source.mp4 6594 6cecf4c70cd302edb2b1968cfea29727adb64f57f974a1b54fde2a0b6f7612bb
traceback:
  File ".../src/vip_fvs/real_source_service.py", line 389, in prepare_real_source
    source_pts = _source_pts_interval(hits[0], probe)
  File ".../src/vip_fvs/real_source_service.py", line 258, in _source_pts_interval
    raise _refuse("SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED")
vip_fvs.real_source_service.RealSourcePreparationRefusal: SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED
```
A first attempt of this harness also produced `VECTOR_NOT_UNIT_NORM` (my injected embedder was unnormalised) and then `NO_SEMANTIC_MATCH`; after normalising the embedder the retrieval succeeded (real index + real search over the real generated media) and the chain advanced to the PTS refusal above. That ordering is itself evidence that indexing/retrieval/embedding of real generated media works.

### C4 — Discriminating experiment: identical real ffprobe 9.0.1 measurement, keys re-projected
```
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/def8_e2e_reshape.py
```
`reshaping_runner` invokes the **real** `/opt/homebrew/bin/ffprobe` with the production argv and only moves the measured `packets_and_frames` entries into `frames`/`packets` (`type == "frame"` / `"packet"`). No value is invented; it is a pure key re-projection of measured bytes, used solely to isolate the defect.

Observed:
```
PREPARE_OK bundle_status=None
PROBE tb=1/1000 stream=0 frames=3 packets=3
BIND_OK revision=rev-generated-1 sha_match=True custody=PRESERVED
ORDER_OK n=1 rev=rev-generated-1
MULTISOURCE complete=True sources=[('rev-generated-1', 'SKIPPED_UNCHANGED')] hits=1
  HIT rank=1 score=0.0206 pts=0 tb=1/1000 rev=rev-generated-1 sha_ok=True
BINDING_MISMATCH_REFUSAL_TEST:
  refused: ValueError SOURCE_BINDING_POLICY_INVALID: policy must be an effective Gate-0 ALLOW/DISCOVER PolicyDecision; a Root-G authorization object is not policy
```
This exercises, end to end and with real local tools + real generated media: `prepare_real_source` (measured probe → persistent-index → semantic retrieval → measured refinement → sealed ReviewBundle) → Gate-0 `inventory_source` → **DEF-8 `bind_prepared_real_source`** → **`order_source_bindings`** → `run_multi_source` (index/search + provenance attribution), plus a fail-closed bind refusal.

### C5 — Deterministic final verification composition, run TWICE
```
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/verify_twice.py
```
Two independent `gate3.verify.run_verification(evidence_dir=…, subjects=[same refinement], container_path=same generated mp4, attempt_id="lane-l-fixed-attempt")` runs.
Observed:
```
RUN_a: verdict=PASS agreement=AGREE attempt=lane-l-fixed-attempt att_id=att_39771bf4fe9d5caa digest=7b34d6478783f6aee90cf70603c571806d26a3c47053a0a91283f41fa1a5d7ce
RUN_b: verdict=PASS agreement=AGREE attempt=lane-l-fixed-attempt att_id=att_39771bf4fe9d5caa digest=7b34d6478783f6aee90cf70603c571806d26a3c47053a0a91283f41fa1a5d7ce
BYTE_IDENTICAL: True
SHA_A: d72f7d12423a9de0197ebaf2a834c5808bf20c9d5d12c1ebd12e11e3c9ff3e95
SHA_B: d72f7d12423a9de0197ebaf2a834c5808bf20c9d5d12c1ebd12e11e3c9ff3e95
```

### C6 — Whole-composition double run (same input path + same run root) and structural diff
```
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/determinism_same_path.py cfr_4s_shape
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/determinism.py <run-a/artifacts> <run-b/artifacts>
```
Observed (`same input path, same run_dir`, snapshot after each invocation): `FILES 20 20`, `BYTE_DIFFERING 3` → `receipt-evidence/lease-evidence.json`, `receipt-evidence/receipt.json`, `receipt.json`.
Structural diff of the differing leaves:
```
receipt-evidence/lease-evidence.json: /observed_peak_disk_mib, /observed_wall_clock_seconds, /phase_windows[0]/seconds   (genuine runtime measurement)
receipt-evidence/receipt.json:        /resource_evidence_digest  (transitively includes the lease evidence bytes)
receipt.json:                         /gate3_receipt/resource_evidence_digest
```
Observed (`different input root`, `run-cfr` vs `run-cfr-2`): `BYTE_DIFFERING 8`; the extra differences are absolute run-root paths, path-derived opaque ids (`inventory/source_manifest.json` `content_id`/`occurrence_id`), and `verification/verification-report.json` `attestation.named_inputs[0]`. `receipt-evidence/module-execution-records.json` was byte-identical across runs (subprocess stdout/stderr are stored as sha256 digests only, `src/gate3/runmanifest.py:189-193`).

### C7 — Gate-2 evidence bundle: real producer bundle, forged workload member
```
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/root-o-lane-l/gate2_forge.py
```
Harness builds a **valid** bundle with the real producer (`gate2.artifacts.write_bundle` via the accepted test fixture builder `tests/gate2/integration/test_bundle_verifier.py`, with the documented `gate2.preregistration.resolve_execution_identity` seam pinned), then rewrites **only** `workload.json` to canonical bytes with `sources: []`, `queries: []`, `dimension_bounds: {}` and reconciles the `bundle.json` artifact `digest`/`byte_count` for that member.
Observed:
```
BASELINE valid=True failures=[]
BASELINE workload.sources_len=3 queries_len=3
FORGED valid=True failures=[]
FORGED protocol_validity=ProtocolValidity.VALID recomputed_disposition=Disposition.NO_DEFICIT_OBSERVED
FORGED_WORKLOAD_MEMBER_SHA256=26331b0993a961dc782dec407ae95ab8c405f048a85081f9ae50ee01aebc9f14
```
(A first attempt using non-canonical `indent=2` bytes was correctly refused with `NON_CANONICAL_BYTES: workload.json`; the accepted forgery above uses canonical bytes, so the refusal was the byte-form check, not the schema.)

### C8 — ffprobe 9.0.1 output-shape minimal reproduction
```
/opt/homebrew/bin/ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets <generated.mp4> | \
  .venv/bin/python -c "import json,sys;d=json.load(sys.stdin);print('TOP_LEVEL_KEYS=',sorted(d.keys()));print('has frames key:','frames' in d);print('has packets_and_frames key:','packets_and_frames' in d)"
```
Observed: `TOP_LEVEL_KEYS= ['format', 'packets_and_frames', 'streams']`, `has frames key: False`, `has packets_and_frames key: True`.
Controls on the same file/version: `-show_frames` → `['frames']`; `-show_packets` → `['packets']`; `-show_streams -show_frames` → `['frames','streams']`. Inside `packets_and_frames`, frame records carry `"type": "frame"` and `best_effort_timestamp` (e.g. `{"type":"frame","stream_index":0,"pts":0,"best_effort_timestamp":0,…}`), so the required evidence **is** measured and present — under a merged key.

### C9 — Non-hermetic generated-media E2E test, standalone vs. in-suite
```
# remove the OS-temp scratch files, then run the E2E file alone
.venv/bin/python -c "import tempfile,pathlib;[ (p.unlink() if p.exists() else None) for p in (pathlib.Path(tempfile.gettempdir())/n for n in ('vip-fvs-v3-plan-refinement.json','vip-fvs-v3-plan-fixture.mp4','vip-fvs-v3-plan-probe.json'))]"
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest \
  tests/vip_fvs/integration/test_local_preview_real_tools_generated.py --import-mode=importlib -q -p no:cacheprovider -rf
```
Observed standalone: `1 failed in 0.09s` — `FileNotFoundError: [Errno 2] No such file or directory: '/var/folders/7v/…/T/vip-fvs-v3-plan-refinement.json'` at `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:65`.
Observed in the canonical suite (same removed state, `tests/vip_fvs` run as a tree): `726 passed, 11 xfailed`, i.e. green.

### C10 — Subtree suites (targeted; the whole-tree suite is Root O's central run and was NOT run here)
```
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest tests/vip_fvs --import-mode=importlib -q -p no:cacheprovider -rf   → 726 passed, 11 xfailed
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest tests/gate2   --import-mode=importlib -q -p no:cacheprovider -rf   → 231 passed
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest tests/gate3   --import-mode=importlib -q -p no:cacheprovider -rf   → 1629 passed
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest \
   tests/vip_fvs/adversarial/test_editorial_authority.py tests/vip_fvs/adversarial/test_editorial_authority_hardening.py \
   tests/gate3/test_receipt_honest_path_preservation.py tests/gate3/test_aprime_honest_path.py \
   --import-mode=importlib -q -p no:cacheprovider                                                            → 232 passed
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider -rf  → 721 passed
```

### C11 — K public-interface digest (read-only, public-surface cross-check)
```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments .venv/bin/python \
  .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py
```
Observed: `K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18` and `MISSING_SYMBOLS=none` — character-for-character equal to the frozen expected digest.

---

## STATIC EVIDENCE

* `src/vip_fvs/real_source_probe.py:158-165` — production probe argv requests stream+format+frames+packets **in one invocation**:
  `"-show_streams", "-show_format", "-show_frames", "-show_packets"`.
* `src/vip_fvs/real_source_service.py:191-206` — `_frame_presentation_pts` (the *authoritative* endpoint source, per its own docstring at :191-204) reads `frames = payload.get("frames") if isinstance(payload, Mapping) else None` and returns `()` when absent. Only the aliases `best_effort_timestamp`/`pts`/`pkt_pts` are read, and `packets_and_frames` is never mentioned anywhere in `src/`.
* `src/vip_fvs/real_source_service.py:248-258` — `_source_pts_interval` raises `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` when `_frame_presentation_pts` is empty; `prepare_real_source` calls it at `:389` unconditionally whenever retrieval produced hits (`:383-389`), so no real-source run can avoid it.
* `src/vip_fvs/real_source_service.py:142-189` — `_observed_pts`, the other merged-key victim, is documented "for diagnostics only" and has no production caller; `tests/vip_fvs/unit/test_real_source_temporal_authority.py:442-454` asserts endpoint selection never calls it.
* Every test that reaches the probe injects a runner: `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py:4` ("They must never invoke ffprobe, touch real media"), `:42`, `:118-119` (fixture asserts `ffprobe_json["frames"][0]` / `["packets"][0]`), `tests/vip_fvs/unit/test_real_source_probe.py:57-132`. Repo-wide `grep -rn "packets_and_frames" src tests docs` → **no hits** in the candidate tree.
* `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task3-pts-fix.md:14-26,44-50` — the lane that added `-show_frames -show_packets` verified only "generated/injected fixtures; no real media, providers, models, network…" (18 passed), i.e. the key-shape assumption was never measured against a real ffprobe.
* `src/vip_fvs/coordinator.py:624-653` — the public synthetic receipt deliberately separates `receipt_status`/`local_slice_status` from `gate3_claimability_status`/`gate3_non_claimability_reason`/`NOT_OBSERVED`; `:663` derives `fresh_process_readback_ok` from `receipt_status` alone; `:417` in `src/vip_fvs/cli.py` (`return 0 if result.get("all_checks_passed") is True else 1`) is the process-exit consumer.
* `src/gate3/receipt.py:929` — the authoritative receipt declares `"promotion_requires":"explicit owner promotion record referencing this run"`; repo-wide grep shows **no code consumer** of that field (declarative only).
* `src/gate2/verify.py:732-741` — `_validate_workload` performs exactly two checks: key-set equality against `_WORKLOAD_REQUIRED_FIELDS` and `schema_version == "1.0"`. Nothing else. Called at `:1552` from `verify_bundle` (`:1340`).
* `schemas/gate2/workload.json:277-292` — `sources.minItems: 1` and `queries.minItems: 1`; `:55-58` — `dimension_bounds` `minProperties: 1` plus a 15-key `required`. Verified `set(_WORKLOAD_REQUIRED_FIELDS) == set(schema["required"])` (equal), so the divergence is *semantic*, not a field-set drift.
* `src/gate2/contracts.py:88-91` — documented invariant: the hand-written validator "can never be WIDER than `schemas/gate2/preregistration.json` (the sanctioned direction is always to make the validator stricter)". The workload validator violates that invariant.
* `src/gate2/artifacts.py:76-79` — "The hand-written strict-closed validator … is pinned against `schemas/gate2/evidence_bundle.json` by a structural test". That test is `tests/gate2/integration/test_bundle_verifier.py:1471-1527`; it pins the manifest, measurement (attempt/observation/sentinel), fault_recovery, preregistration and decision schemas — it **omits `schemas/gate2/workload.json`**.
* `src/gate2/verify.py:1112-1180` — `_recompute_disposition` consumes preregistration + attempt rows + observation cells + recovery assessments; there is no workload branch. Repo-wide `grep -rn "verify_bundle"` outside `tests/` returns only the definition itself: **no runtime caller, no CLI**.
* `src/gate3/plan.py:137-160` — `export_eligible` requires `principal_authority_evidence` on the pinned decision, a capability the module states is "UNREACHABLE by construction" in this epoch; `src/gate3/editorial.py:27` derives `real_authority_eligible` from `principal_kind=="human" and fixture_scope is None and not fixture-prefixed principal_ref`. `src/vip_fvs/human_decision.py:94` requires `principal_kind == "human"`; `src/vip_fvs/editorial_plan.py:34,134-138` require `SYNTHETIC_HUMAN` + `SYNTHETIC_FIXTURE` for synthetic plans, and `:149-159` *downgrades* (never promotes) a non-`real_authority_eligible` human-shaped decision to the synthetic scope.
* `tests/gate3/test_receipt_honest_path_preservation.py:236-279` — the accepted suite asserts **both** the CFR claimable path **and** the VFR `all_checks_passed is True` + `gate3_claimability_status == "NOT_CLAIMABLE"` + `m3_blocked_by == "CANDIDATE_IDENTITY_UNBOUND"` semantics.
* `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:65` reads `Path(tempfile.gettempdir())/"vip-fvs-v3-plan-refinement.json"`, written only by `tests/vip_fvs/unit/test_real_plan.py:45` (inside the `_bundle()` helper), which in the canonical suite is first triggered by `tests/vip_fvs/adversarial/test_real_plan_authority.py:6` (`from tests.vip_fvs.unit.test_real_plan import _accept, _binding_fixture, _bundle`). Collection order confirms `…/integration/test_local_preview_real_tools_generated.py` is collected **before** `…/unit/test_real_plan.py`.

---

## FINDINGS

### Stage-by-stage E2E table

| # | Chain stage (mission item) | Status | Evidence / reason |
|---|---|---|---|
| 1 | Integrated synthetic/generated-media path (coordinator public entrypoint) | **OBSERVED** | C1: `vip_fvs.run_vertical_slice` completed all 7 stages for both recipes; real MP4 materialised at `inventory/source-native/source-native.mp4` via `gate3.fixturegen.build_mp4`; `run_dir` artifacts written under `/tmp`. |
| 2 | Source identity / provenance — Gate-0 inventory + custody + digest stability | **OBSERVED** | C1: descriptor sha256 before == after == `source_stage.source_sha256`; `custody_state=PRESERVED`; `inventory_digest` + `policy_decision_ref` present; test also asserts the source descriptor file is byte-unchanged. |
| 3 | Source identity / provenance — **DEF-8 `bind_prepared_real_source`** cross-binding | **OBSERVED** | C4: `BIND_OK revision=rev-generated-1 sha_match=True custody=PRESERVED`, binding built from a real Gate-0 `inventory_source` payload + a real `PolicyDecision`, fed by a `RealSourcePreparationResult` produced from the real ffprobe measurement of generated media. Refusal path observed: non-ALLOW policy → `SOURCE_BINDING_POLICY_INVALID`. |
| 3b | Source identity / provenance — **unmodified** measured probe → prepare link | **NOT_OBSERVED** | C3: blocked by **L-1**. `prepare_real_source` refuses `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` before it can return the `RealSourcePreparationResult` that DEF-8 consumes, because ffprobe 9.0.1 merges `-show_frames -show_packets` into `packets_and_frames` and `_frame_presentation_pts` reads only `frames`. |
| 4 | `order_source_bindings` (stable order, identity guards) | **OBSERVED** | C4: `ORDER_OK n=1 rev=rev-generated-1`. Guard code paths are unit-covered (duplicate revision/location, `AMBIGUOUS_DUPLICATE_CONTENT`, `SOURCE_DIGEST_MISMATCH`) and are inside the 726-passed FVS subtree. |
| 5 | Semantic candidate | **OBSERVED** | C1: `evidence_class=MATCHED`, `time_domain=semantic_seconds`, `binding_eligible=False`, `refinement_eligibility=NOT_ELIGIBLE`, Gate-3 ingress disposition recorded. C4: `run_multi_source` hit with `semantic_timestamp_status=CANDIDATE_ONLY`, revision + bytes sha matching the real source. |
| 6 | Measured refinement (source-native PTS) | **OBSERVED** | C1: `time_domain=source_pts`, `precision=source-pts`, integer `pts_ticks`, `time_base`, `nonuniform=True`, `nominal_fps_shortcut_used=False`, `binding_eligible=True`, digest-bound to the source. C4 additionally shows the real measured-refinement path through `refine_retrieval_candidate` producing a binding-eligible `MEASURED` record. |
| 7 | Editorial decision — explicit **synthetic** human boundary | **OBSERVED** | C1: `principal_kind=SYNTHETIC_HUMAN`, `fixture_scope=SYNTHETIC_FIXTURE`, non-empty rationale, `principal_ref=fixture:synthetic`; plan-scope gates refuse synthetic plans whose decision is not synthetic-human/fixture-scoped. |
| 7b | Editorial decision — **real human** editorial authority | **NOT_OBSERVED** | Deliberate explicit boundary: `human_decision.py:94` requires `principal_kind=="human"`; `gate3/plan.py:137-160` makes `export_eligible` reachable only through an evidence-backed `principal_authority_evidence` capability the source declares UNREACHABLE this epoch. No real human editorial decision exists in this review-only, non-owner lane and none may be fabricated. This is the *correct* fail-closed state, not a defect. |
| 8 | Edit plan / version / digest binding | **OBSERVED** | C1: `plan_scope=SYNTHETIC_FIXTURE`, `export_plan_structurally_valid=True`, `export_eligible=False`, `source_revision_ids` non-empty, refinement evidence digest carried. |
| 9 | Render (non-production) | **OBSERVED** | C1: `gate3.render_adapter.SyntheticRenderAdapter` produced `render.synthetic`, file exists, `render.digest == sha256(file)`, `production_eligible=False`, `production_renderer_selected=False`, `attribution_verified=True`, `export_eligible=False`. |
| 10 | QC | **OBSERVED** | C1: `technical_qc.status=PASS`, `supporting_evidence_refs` = the refinement evidence digest, `verifier_attestation` embedded, `source_content_digest` = measured container digest. |
| 11 | Receipt chain (Gate-3 authoritative + FVS receipt) | **OBSERVED** | C1/C2: authoritative `receipt-evidence/receipt.json` built by `gate3.receipt.build_receipt` from persisted verifier report, container measurement, resource lease, discriminating VFR report, run manifest and module-execution records; FVS `receipt.json` carries `receipt_status`/`local_slice_status`/`gate3_claimability_status`/reason/`NOT_OBSERVED`/`export_eligible=False`/`scope=LOCAL_SYNTHETIC_ONLY`. |
| 12 | Deterministic final verification composition, run twice | **OBSERVED (byte-identical)** | C5: two `gate3.verify.run_verification` compositions over the same subject/named container with a caller-supplied `attempt_id` and `config_digest` produced byte-identical `verification-report.json` (`d72f7d12…3e95`), same `attestation_id` and `evidence_digest`. |
| 13 | Whole-composition determinism (full coordinator run twice) | **OBSERVED (content-bound deterministic; runtime measurements not byte-identical)** | C6: with the same input path and run root, 17/20 artifacts byte-identical; the 3 that differ are the resource lease (wall clock / peak disk / phase seconds) and the two receipts that transitively embed its digest. Absolute run-root paths and path-derived opaque ids explain the rest across different roots. See REJECTED_FALSE_POSITIVES #2. |
| 14 | Gate-2 evidence-bundle path (Lane G adjudication) | **OBSERVED** | C7: real producer bundle verifies `valid=True, protocol_validity=VALID, recomputed_disposition=NO_DEFICIT_OBSERVED` **before and after** forging `workload.json` to `sources=[] / queries=[] / dimension_bounds={}`. Finding **L-2**. |
| 15 | Gate-0 runtime E2E (sanctioned Python 3.11) | **OBSERVED (suite level)** | C10: `env -u PYTHONPATH .venv-gate0/bin/python -m pytest tests/gate0` → 721 passed. The 20-axis Gate-0 verifier battery is deliberately **NOT_OBSERVED** here (hard rule 5 / Root O central run). |
| 16 | Provider/model/cloud semantic runtime | **NOT_OBSERVED** | Forbidden prerequisite. The real path was exercised with an injected deterministic, unit-norm, `fake=False` runtime (`vip_fvs.local_semantic.checked_runtime`); no model weights, no checkpoint, no embedding-model download, no provider call. Exact missing prerequisite: an owner-authorized local model root + `--model-identity/--model-revision/--weights-sha256` + `persisted_local_index.local_model.open_local_model` assets, which do not exist in this worktree and may not be downloaded. |
| 17 | Protected/archive media, production render/export | **NOT_OBSERVED** | Forbidden prerequisite: owner authorization for protected/real-archive media and a production renderer. `export_eligible` is `False` on every artifact observed and is unreachable by construction (`gate3/plan.py:137-160`). |
| 18 | Archive-scale Gate-2 reliability | **NOT_OBSERVED** | Explicitly deferred by design/plan (Chapter-2 / benchmark-scale work); the local synthetic Gate-2 bundle path is what exists. |

### L-1 — GOAL_BLOCKING, LOAD_BEARING = YES

**Title:** The real-source FVS preparation entrypoint cannot complete end to end on the recorded local toolchain: ffprobe 9.0.1 merges `-show_frames -show_packets` output into `packets_and_frames`, but the authoritative frame-presentation reader reads only a top-level `frames` key.

**Observed:** C3 (traceback, `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`) and C8 (raw ffprobe key set). The measured frame evidence with `best_effort_timestamp` **is present** in the payload, inside `packets_and_frames`; it is simply never read.

**Why it is load-bearing (not merely empirical deferral):**
1. `prepare_real_source` is the only producer of `RealSourcePreparationResult`, the exact input the Root-N DEF-8 seam (`bind_prepared_real_source`) is defined to consume. With ffprobe 9.0.1, that input cannot be produced from real measurement at all (there is no branch that skips `_source_pts_interval` when hits exist).
2. It also breaks the public CLI surface `vip-fvs prepare-real` (`src/vip_fvs/cli.py:_prepare_real` → `prepare_real_source`), i.e. the documented real-source lifecycle (prepare → editorial → preview-real) is dead at step 1.
3. The repo itself measures in this environment: `/opt/homebrew/bin/ffprobe` is 9.0.1, `config/gate0/default.json` names `ffprobe`, and committed agent-run evidence records "ffmpeg version 9.0.1" (`docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/lanes/lane-01-cold-systematic-debugger.md:41`, `lane-06-remediation-challenger.md:32,51`). Generated-media execution with real local tools is in scope elsewhere in the repo (`tests/vip_fvs/integration/test_exact_interval_generated_media.py`, `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`).
4. It is invisible to the accepted suite: every probe/prepare test injects an ffprobe runner with hand-shaped `{"frames": …}` JSON (STATIC EVIDENCE above), so 726 FVS tests pass while the production probe shape is unverified.

**Honest scope qualifier:** I could only test ffprobe **9.0.1** (the only binary installed; installing another is not authorized). If an older ffprobe emitted separate top-level `frames`/`packets` keys, this defect would not reproduce there. I record that as DEFERRED, not as a mitigation: the shipped code has no fallback for the merged key, and the recorded environment for this repository is 9.0.1.

**Narrowest remediation (NOT performed — review-only lane):** in `src/vip_fvs/real_source_service.py:_frame_presentation_pts` (and `_observed_pts` for consistency), accept ffprobe's merged `packets_and_frames` list by filtering `record.get("type") == "frame"`, or change `src/vip_fvs/real_source_probe.py:161` to obtain frames and packets from separate invocations. Owner-authorized mutation required; a regression test must drive the **real** ffprobe binary on generated media (no injected runner).

### L-2 — MATERIAL_NONBLOCKING, LOAD_BEARING = NO

**Title:** The Gate-2 evidence bundle's `workload.json` member is semantically unenforced; a schema-violating workload verifies as valid.

**Observed:** C7. A real producer-written bundle with `sources: []`, `queries: []`, `dimension_bounds: {}` (canonical bytes; `bundle.json` digest/byte_count reconciled) reports `valid=True`, `protocol_validity=VALID`, `recomputed_disposition=NO_DEFICIT_OBSERVED`, `failures=[]`, while `schemas/gate2/workload.json` requires `sources.minItems: 1`, `queries.minItems: 1`, `dimension_bounds.minProperties: 1` plus 15 required subkeys.

**Downstream consumer question (explicitly asked):** none. `verify_bundle` has **zero callers** in `src/`, `scripts/` or `experiments/` (all call sites are tests); the recomputed disposition has no workload branch; the producer write path only checks `isinstance(source.workload, Mapping)`; and the shipped schema is referenced by no runtime code. **A forged/empty workload therefore flows to no downstream consumer and changes no disposition, no QC result and no promotion decision.**

**Adjudication note vs. Lane G:** Lane G classified the same behavior `GOAL_BLOCKING, load-bearing`. I independently **reproduce the behavior** but do not reproduce its load-bearing claim as a *behavioral* blocker, because the forged member has no consumer and the verifier is not wired into any runtime path. I do concur it is a real evidence-integrity contract breach: `src/gate2/contracts.py:88-91` states the hand-written validator may never be WIDER than the shipped schema, and the one structural guard that pins validators to schemas (`tests/gate2/integration/test_bundle_verifier.py:1471-1527`) systematically omits `workload.json`, which is why the gap is a false green. Root O should adjudicate the severity divergence; the affected surface is one member validator plus one structural test.

### L-3 — MATERIAL_NONBLOCKING, LOAD_BEARING = NO

**Title:** The real-tools generated-media preview E2E test is non-hermetic; it depends on OS-temp scratch files written by an unrelated unit test.

**Observed:** C9 — standalone (after clearing the scratch files) `1 failed in 0.09s` with `FileNotFoundError: …/T/vip-fvs-v3-plan-refinement.json`; the same test is green inside the canonical `tests/vip_fvs` tree (`726 passed, 11 xfailed`) because `tests/vip_fvs/adversarial/test_real_plan_authority.py:6` imports and runs `_bundle()` from `tests/vip_fvs/unit/test_real_plan.py:45` earlier in collection order, which writes the file into `tempfile.gettempdir()`.

**Impact:** the product code is unaffected (I re-ran the chain cleanly with the file restored), but the *evidence* that "the real tools generated-media lifecycle passes" is order-dependent and cannot be produced by running that file alone — a false-green risk for any future single-file or reordered verification. No helper cleanup/reset exists.

### L-4 — MATERIAL_NONBLOCKING, LOAD_BEARING = NO

**Title:** `receipt_status` / `local_slice_status` / process exit status can read PASS/0 while `gate3_claimability_status` is `NOT_CLAIMABLE`; the exit-status consumer keys on the former alone.

**Observed:** C1 + C2 exactly as the sibling lane reported: `receipt_status=PASS`, `local_slice_status=PASS`, `gate3_claimability_status=NOT_CLAIMABLE`, `gate3_non_claimability_reason=CANDIDATE_IDENTITY_UNBOUND`, `export_eligible=False`, CLI `exit code 0`.

**Consumer analysis (the asked question):**
* `src/vip_fvs/cli.py:417` — `return 0 if result.get("all_checks_passed") is True else 1`. A shell/CI consumer keying on the **process exit status alone** sees "success" for a non-claimable slice. This is a real namespace collision (local execution success vs Gate-3 claimability).
* `src/vip_fvs/coordinator.py:663` — `fresh_process_readback_ok` is derived from `receipt_status == "PASS"` alone and is returned to callers.
* **No in-repo consumer treats it as claimable.** The same receipt object carries `gate3_claimability_status`, `gate3_non_claimability_reason` and an explicit `NOT_OBSERVED: ["Gate-3 M3 promotion for VFR candidate"]` (`coordinator.py:646-653`); the authoritative Gate-3 receipt carries `m3_would_be_claimable=False` / `m3_blocked_by`; `promotion_requires="explicit owner promotion record referencing this run"` (`gate3/receipt.py:929`) has no code consumer; `export_eligible` is `False`; and the accepted suite asserts this exact split (`tests/gate3/test_receipt_honest_path_preservation.py:273-279`, `src/vip_fvs/coordinator.py:624-644` comment block). The printed JSON is a single machine-readable document that contains the claimability field, so a consumer reading the document (rather than the exit byte) is not misled.

**Verdict:** intentional, documented and test-asserted behaviour, not a coordinator defect. The residual hazard is confined to consumers that read the process exit status or `receipt_status` in isolation; I record it as material-but-non-blocking rather than a false positive because such consumers demonstrably exist (the CLI exit path itself).

### L-5 — NOT_A_FINDING

Determinism. The verification composition is byte-identical across repeated runs (`d72f7d12423a9de0197ebaf2a834c5808bf20c9d5d12c1ebd12e11e3c9ff3e95`, C5) and the coordinator's non-resource artifacts are byte-identical under a fixed input path/run root (C6). The only non-reproducible bytes are genuine runtime resource measurements (wall clock, peak disk) and their transitive `resource_evidence_digest`. No artifact claims byte-identical determinism for runtime measurements (`gate3/receipt.py:929` `provenance_scope="structural-content-addressed (NOT cryptographic non-forgeability)"`, no receipt self-digest), and no claim was broken. Where determinism *is* claimed — content-bound, source-native identity — it holds. Recorded as a determinism boundary, not a defect.

---

## SEVERITY

| ID | Severity | LOAD_BEARING |
|---|---|---|
| L-1 ffprobe 9 `packets_and_frames` vs `frames` → real-source path refuses | **GOAL_BLOCKING** | **YES** |
| L-2 Gate-2 `workload.json` semantics unenforced | MATERIAL_NONBLOCKING | NO |
| L-3 non-hermetic real-tools generated-media E2E test | MATERIAL_NONBLOCKING | NO |
| L-4 `receipt_status`/exit-status vs `NOT_CLAIMABLE` interface aliasing | MATERIAL_NONBLOCKING | NO |
| L-5 determinism of the verification composition | NOT_A_FINDING | NO |

Allowed set used: `CRITICAL`, `GOAL_BLOCKING`, `MATERIAL_NONBLOCKING`, `DEFERRED_EMPIRICAL`, `NOT_A_FINDING`. No `CRITICAL` was found; no item was classified `DEFERRED_EMPIRICAL` as a finding (deferrals are listed under DEFERRED_ITEMS with their exact missing prerequisite).

---

## LOAD_BEARING

`L-1 = YES`. Exact reason: the frozen candidate's real-source software path (`vip-fvs prepare-real` → `prepare_real_source` → sealed `ReviewBundle` → Root-N DEF-8 `bind_prepared_real_source` → `order_source_bindings` → `run_multi_source`) cannot be executed end to end with the recorded local toolchain. The failure is not a missing authorization, a missing model, or a protected resource: it is a payload-key mismatch between two shipped modules, reproduced with generated media and real local tools, and it is masked because every probe test injects a fake ffprobe runner. Per the master design §11.4 terminal condition ("no known load-bearing software defect inside the current software-completion scope"), this is a stop-and-propose-remediation item.

`L-2`, `L-3`, `L-4 = NO` (no product-affecting or disposition-affecting consumer was observed), with the caveats recorded in each finding.

---

## AFFECTED_PATHS

* **L-1:** `src/vip_fvs/real_source_service.py:191-206` (`_frame_presentation_pts` key read at `:206`), `src/vip_fvs/real_source_service.py:248-258` (refusal at `:258`, caller at `:389`), `src/vip_fvs/real_source_probe.py:158-165` (argv at `:161`); secondary: `src/vip_fvs/real_source_service.py:142-189` (`_observed_pts`, diagnostics-only), `src/vip_fvs/cli.py` (`prepare-real` path). Test-coverage gap: `tests/vip_fvs/unit/test_real_source_probe.py`, `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py`, `tests/vip_fvs/integration/test_real_source_prepare.py` (all inject runners).
* **L-2:** `src/gate2/verify.py:732-741` + call site `:1552`; guard gap `tests/gate2/integration/test_bundle_verifier.py:1471-1527`; contract `schemas/gate2/workload.json:55-58,277-292`; documented invariant `src/gate2/contracts.py:88-91`; producer write path `src/gate2/artifacts.py:660-700`.
* **L-3:** `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:13,65`; `tests/vip_fvs/unit/test_real_plan.py:27-46`; `tests/vip_fvs/adversarial/test_real_plan_authority.py:6`.
* **L-4:** `src/vip_fvs/coordinator.py:624-663`; `src/vip_fvs/cli.py:414-417`; `src/gate3/receipt.py:929`. (Behavioural assertion: `tests/gate3/test_receipt_honest_path_preservation.py:236-279`.)

No path was modified.

---

## REPRODUCTION

Everything below is copy-pasteable from the worktree root `…/root-o`. Harnesses live under `/tmp/root-o-lane-l/`; generated media is created by the harnesses with `/opt/homebrew/bin/ffmpeg`. No protected/archive media, no model, no network.

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o
PP=src:experiments:experiments/persistent_local_index/tests:.
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python

# L-1 step 1: raw ffprobe 9.0.1 output shape (any generated mp4)
/opt/homebrew/bin/ffprobe -v error -of json -show_streams -show_format -show_frames -show_packets \
  /tmp/root-o-lane-l/def8d/generated.mp4 | $PY -c \
  "import json,sys;d=json.load(sys.stdin);print(sorted(d.keys()),'frames' in d,'packets_and_frames' in d)"
# -> ['format', 'packets_and_frames', 'streams'] False True

# L-1 step 2: real-source preparation on generated media
PYTHONPATH=$PP $PY /tmp/root-o-lane-l/def8_e2e.py
# -> vip_fvs.real_source_service.RealSourcePreparationRefusal: SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED
#    (real_source_service.py:389 -> :258)

# L-1 step 3: discriminating experiment (same measurement, keys re-projected)
PYTHONPATH=$PP $PY /tmp/root-o-lane-l/def8_e2e_reshape.py
# -> PREPARE_OK / BIND_OK / ORDER_OK / MULTISOURCE complete=True hits=1 / refusal on non-ALLOW policy

# E2E vertical slice + receipt/claimability split + CLI exit status
PYTHONPATH=$PP $PY /tmp/root-o-lane-l/e2e_slice.py /tmp/root-o-lane-l/run-vfr vfr_nonuniform
# (repeat the CLI form in COMMAND C2 and check `echo $?` == 0)

# Determinism: verification composition twice, and whole composition twice
PYTHONPATH=$PP $PY /tmp/root-o-lane-l/verify_twice.py
PYTHONPATH=$PP $PY /tmp/root-o-lane-l/determinism_same_path.py cfr_4s_shape

# L-2: forge a Gate-2 workload member in a real produced bundle
PYTHONPATH=src:experiments:. $PY /tmp/root-o-lane-l/gate2_forge.py
# -> BASELINE valid=True ; FORGED valid=True protocol_validity=VALID NO_DEFICIT_OBSERVED

# L-3: non-hermetic preview E2E test
$PY -c "import tempfile,pathlib
d=pathlib.Path(tempfile.gettempdir())
[p.unlink() for p in (d/n for n in ('vip-fvs-v3-plan-refinement.json','vip-fvs-v3-plan-fixture.mp4','vip-fvs-v3-plan-probe.json')) if p.exists()]"
PYTHONPATH=$PP $PY -m pytest tests/vip_fvs/integration/test_local_preview_real_tools_generated.py \
  --import-mode=importlib -q -p no:cacheprovider -rf
# -> 1 failed (FileNotFoundError); the same file is green inside `pytest tests/vip_fvs`

# Subtree suites actually run by this lane (whole-tree suite deliberately NOT run)
PYTHONPATH=$PP $PY -m pytest tests/vip_fvs --import-mode=importlib -q -p no:cacheprovider -rf   # 726 passed, 11 xfailed
PYTHONPATH=$PP $PY -m pytest tests/gate2   --import-mode=importlib -q -p no:cacheprovider -rf   # 231 passed
PYTHONPATH=$PP $PY -m pytest tests/gate3   --import-mode=importlib -q -p no:cacheprovider -rf   # 1629 passed
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider -rf   # 721 passed
```

---

## REJECTED_FALSE_POSITIVES

1. **"`receipt_status`/`local_slice_status` PASS with `NOT_CLAIMABLE` is a coordinator defect."** Rejected as a *product* defect. The split is deliberate (`src/vip_fvs/coordinator.py:624-644` comment block + `:645-653`), independently ratified by the earlier `run-20260921-fvs-closure-v1` closure lane (`docs/agent-runs/run-20260921-fvs-closure-v1/lanes/inventory_fix_isolated.md:35-40`), asserted by the accepted suite (`tests/gate3/test_receipt_honest_path_preservation.py:236-279`), and the receipt itself carries the claimability field, the reason and the `NOT_OBSERVED` promotion status while `export_eligible` stays `False`. Only the isolated exit-status/`receipt_status` reading is hazardous → recorded as L-4 (MATERIAL_NONBLOCKING), not as a false positive.
2. **"The coordinator chain is not deterministic."** Rejected. Cross-run byte differences decompose exactly into (a) absolute run-root paths, (b) opaque ids derived from the *input locator path*, and (c) genuine runtime resource measurements (wall clock, peak disk) plus the digest that transitively embeds them (COMMAND C6, with same-path control). Content-bound identities (source digest, render digest, measured refinement, attestation `evidence_digest`, module-execution record digests) are stable, the verification composition is byte-identical under a fixed attempt identity (C5), and no artifact claims byte-identical determinism for runtime measurements.
3. **"`_observed_pts` is also broken by the merged ffprobe key."** Rejected as a *separate* finding: it is diagnostics-only with no production caller, and a test asserts endpoint selection never consults it. It is folded into L-1 as a secondary affected path only.
4. **"The forged Gate-2 workload reaches a downstream consumer / changes the disposition."** Rejected: `verify_bundle` has no non-test caller, `_recompute_disposition` has no workload branch, and the producer write path only type-checks the member. The finding stands as an evidence-integrity contract breach (L-2), not as a disposition-integrity breach.
5. **"The `vip_fvs.receipt.v1` schema name is reused with disjoint key sets."** Observed (`src/vip_fvs/coordinator.py:381` for the injectable `FunctionalVerticalSliceServices` receipt vs `:646` for the public slice receipt), but rejected as a finding: no `schemas/vip_fvs/*.json` file declares `vip_fvs.receipt.v1`, the two producers are never mixed (the public entrypoint always installs `SyntheticVerticalSliceServices` for the two supported scenarios), and no consumer dispatches on that schema string. Recorded here for completeness rather than as a defect.
6. **"The CFR fixture's `nonuniform=True` mislabels the CFR control."** Rejected as a finding: the CFR discriminator uses its own separately generated CFR control (`control_path = measured_path` for `cfr_4s_shape`), the `nonuniform` field is a descriptor projection, and the accepted tests assert `nonuniform` only for the VFR recipe. Cosmetic, no claim depends on it.

---

## DEFERRED_ITEMS

| # | Deferred item | Exact missing prerequisite / reason |
|---|---|---|
| D1 | L-1 behaviour on ffprobe versions other than 9.0.1 | Only `/opt/homebrew/bin/ffprobe` 9.0.1 is installed (`which -a ffprobe` → one path; `ls /opt/homebrew/Cellar/ffmpeg` → `9.0.1_1`). Installing another ffprobe is not authorized (no dependency installation). Not an assumption in L-1's favour: the shipped code has no merged-key fallback. |
| D2 | Gate-0 20-axis verifier battery, whole-tree non-Gate-0 partition, Gate-1 subtree, persistent-local-index subtree, Root-G 132-node surface, A-prime negative controls | Out of lane scope by hard rule 5 and Root O's central-run ownership. This lane ran `tests/gate0` (721) / `tests/gate2` (231) / `tests/gate3` (1629) / `tests/vip_fvs` (726) only. |
| D3 | Real human editorial decision and the REAL edit-plan/preview path (`vip-fvs preview-real`) | No human principal exists in this review-only lane; `human_decision.py:94` requires `principal_kind=="human"` and `gate3/plan.py:137-160` requires an evidence-backed principal capability that the module declares unreachable this epoch. Deliberate boundary, not a software gap. |
| D4 | Provider/model/cloud semantic runtime; local embedding-model execution | `src/vip_fvs/cli.py` real mode requires `--model-root/--model-identity/--model-revision/--weights-sha256` plus `persisted_local_index.local_model` assets; no model root or weights exist in this worktree and model/checkpoint downloads are forbidden. The real path was exercised only through an injected deterministic `fake=False` checked runtime, which is exactly what the accepted integration fixture does. |
| D5 | `--pilot-authorization` owner artifact flow (`vip_fvs.pilot_authorization.require_pilot_authorization`) | No owner pilot-authorization artifact exists in this worktree and minting one is owner authority, not lane authority. `prepare_real_source`'s own local-only authorization envelope validator **was** satisfied; the outer CLI pilot gate was not exercised. |
| D6 | Production render/export and protected/real-archive media | Forbidden by hard rules 4 and the owner authority; `export_eligible` is `False`/unreachable by construction. |
| D7 | Archive-scale Gate-2 reliability behaviour | Explicitly deferred by the approved design/plan to Chapter-2 benchmark work; the local synthetic bundle path is what exists (COMMAND C7). |
| D8 | `DEFERRED_EMPIRICAL` classification of the *whole* real-source lifecycle | Follows directly from D1/D4/D5; if L-1 is repaired, the lifecycle becomes fully executable with generated media and no model, and I verified that with the key re-projection experiment (C4). |

No deferred item was silently upgraded to OBSERVED, and no unobserved state was labelled VERIFIED.

---

## LANE_DISPOSITION

`LANE_L_COMPLETE_WITH_GOAL_BLOCKING_FINDING`

* Lane L exercised the whole integrated pipeline end to end with public entrypoints and generated/local-only inputs. Stages 1–14 of the table are OBSERVED; stages 16–18 are NOT_OBSERVED for explicitly forbidden or explicitly deferred prerequisites (named above); stage 3b is NOT_OBSERVED because of a confirmed load-bearing defect.
* One **GOAL_BLOCKING, load-bearing** defect (**L-1**) and three **MATERIAL_NONBLOCKING, non-load-bearing** findings (**L-2**, **L-3**, **L-4**) are reported; determinism is **NOT_A_FINDING**.
* Per the no-repair rule, **no repair was attempted and no repository path was modified**. L-1 requires owner-authorized mutation (narrowest: the merged-key read in `src/vip_fvs/real_source_service.py` / the probe argv in `src/vip_fvs/real_source_probe.py`) plus a real-ffprobe regression test.
* L-2's severity diverges from Lane G (GOAL_BLOCKING/load-bearing there; MATERIAL_NONBLOCKING/non-load-bearing here based on the zero-consumer evidence). Flagged for Root O adjudication rather than resolved unilaterally.
* Nothing in this lane promotes a gate, claims production readiness, certifies evidence, or asserts canonical-main integration.
