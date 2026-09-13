# Native macOS Gate-0 Stage-A Python 3.14 Continuation Implementation Plan Amendment

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` with `superpowers:dispatching-parallel-agents`, isolated worktrees, TDD, review, and verification as specified below.

**Goal:** Resume the unfinished Stage-A native Apple-Silicon CPU feasibility work as a new attempt using the verified existing CPython 3.14.7 Homebrew runtime, while preserving the blocked 3.11.9 attempt and all scientific/safety boundaries.

**Architecture:** The continuation begins from the Python-3.14 diagnostic descendant of the frozen blocked Stage-A branch, integrates only the approved runtime/plan amendments, and reuses already-integrated FFmpeg work after remediation. Four independent writer lanes close runtime/lock, runtime identity, SigLIP 5.17 integration, and FFmpeg review findings; the controller then serializes the real harness, clean-process repeatability, resource evidence, regression, certification, and closeout.

**Tech Stack:** Native macOS arm64, CPython 3.14.7 from existing Homebrew `python@3.14`, PyTorch 2.14.0, Transformers 5.17.0, Tokenizers 0.23.2, SentencePiece 0.2.2, Safetensors 0.8.0, Pillow 12.3.0, NumPy 2.5.3, psutil 7.2.2, protobuf 7.36.1, pytest 8.3.3, native FFmpeg/ffprobe 9.0.1, frozen local SigLIP.

**Spec:** `docs/superpowers/specs/2026-09-13-native-macos-stage-a-python314-runtime-amendment.md`

## Global constraints

- This is a new Stage-A attempt; never rewrite `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`.
- Base implementation lineage starts from `diagnostic/python314-compat-spike-20260913@fe01c783bd21e66153e224724b57ef046e7cdfd5` and must include the approved planning amendments before production changes.
- New implementation branch: `implementation/macos-stage-a-py314-continuation-20260913`.
- New run ID: `run-20260913-macos-stage-a-py314-continuation`.
- Requested interpreter entrypoint is exactly `/opt/homebrew/bin/python3`; accepted version is exactly CPython 3.14.7; accepted architecture is exactly native `arm64`.
- Do not install, upgrade, or relink Homebrew Python. If the existing entrypoint no longer resolves to accepted identity, stop `BLOCKED_PY314_RUNTIME_IDENTITY_DRIFT`.
- Direct Stage-A dependency intent is frozen to the exact versions in Task 1, including `protobuf==7.36.1`.
- Full authoritative dependency lock remains a complete transitive hash-pinned binary-wheel closure.
- Frozen model remains `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; no model download/repair/revision change.
- CPU only; no MPS, VM, container, Linux execution, provider/cloud inference, Stage B, protected/archive media, held-out scoring, Issue #17, or Gate promotion.
- All production behavior changes use observed RED → minimal GREEN → REFACTOR → focused regression.
- Use rolling-frontier scheduling and exclusive writer ownership. The controller is sole integrator.
- Stop on genuine blockers rather than widening authority.

---

### Task 0: Continuation authority, lineage, and durable run surface

**Files:**
- Create: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/ledger.md`
- Read only: predecessor receipts/ledger, diagnostic report, runtime amendment, this plan amendment.

**Interfaces:**
- Consumes predecessor blocked head `5cf695b47ba03f96984ac955950d57c012b9cef6`, diagnostic head `fe01c783bd21e66153e224724b57ef046e7cdfd5`, and the exact planning-amendment commits supplied by the execution handoff.
- Produces one frozen controller base SHA for Wave 1 and one durable run ledger.

- [ ] Fresh-fetch and verify canonical `main`, design, planning, blocked implementation, diagnostic, and preservation refs.
- [ ] Verify `5cf695b...` is the merge base and direct parent-line ancestor of diagnostic `fe01c783...`; verify diagnostic adds only `docs/diagnostics/2026-09-13-python314-native-compatibility-spike.md`.
- [ ] Create/resume isolated `implementation/macos-stage-a-py314-continuation-20260913` from exactly `fe01c783bd21e66153e224724b57ef046e7cdfd5` without moving the historical blocked branch.
- [ ] Integrate the exact planning runtime/spec amendment commits supplied by the handoff using controlled cherry-picks; verify their changed paths are planning documentation only.
- [ ] Create the new run ledger with explicit predecessor and diagnostic links, authorization boundary, preservation identities, and planned lane ownership.
- [ ] Commit the ledger and freeze that commit as the common Wave-1 lane base.

### Task 1: Python 3.14.7 runtime identity and exact dependency closure

**Files:**
- Modify: `requirements/gate0-macos-stage-a.in`
- Create: `requirements/gate0-macos-stage-a.lock`
- Create/update for new attempt: `docs/gate0/macos-stage-a-py314-runtime-receipt.md`
- Lane memo: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/runtime-lock.md`

**Interfaces:**
- Produces `STAGE_A_PYTHON_REQUESTED`, `STAGE_A_PYTHON_RESOLVED`, `STAGE_A_VENV_PYTHON`, lock path/digest, package/wheel provenance, and existing FFmpeg/ffprobe identities for downstream lanes.
- Owns all external runtime/venv/wheelhouse mutation for this attempt.

- [ ] Read-only preflight:

```bash
STAGE_A_PYTHON_REQUESTED=/opt/homebrew/bin/python3
"$STAGE_A_PYTHON_REQUESTED" - <<'PY'
import os, platform, sys, sysconfig
assert sys.version_info[:3] == (3, 14, 7), sys.version
assert platform.machine() == "arm64", platform.machine()
print("sys.executable=", sys.executable)
print("realpath=", os.path.realpath(sys.executable))
print("version=", sys.version)
print("machine=", platform.machine())
print("platform=", sysconfig.get_platform())
PY
file "$STAGE_A_PYTHON_REQUESTED"
/opt/homebrew/bin/brew list --versions python@3.14
/opt/homebrew/bin/brew --prefix python@3.14
/opt/homebrew/bin/brew info --json=v2 python@3.14
```

Expected: exact 3.14.7 / arm64. Any version/architecture/formula drift stops `BLOCKED_PY314_RUNTIME_IDENTITY_DRIFT`; do not upgrade or relink.

- [ ] Resolve `STAGE_A_PYTHON_RESOLVED` using filesystem realpath, hash the resolved executable with SHA-256, record requested path, `sys.executable`, fully resolved path, Homebrew formula identity, architecture evidence, and digest in the new runtime receipt.
- [ ] Replace the direct intent file with exactly:

```text
pytest==8.3.3
torch==2.14.0
transformers==5.17.0
tokenizers==0.23.2
sentencepiece==0.2.2
safetensors==0.8.0
Pillow==12.3.0
numpy==2.5.3
psutil==7.2.2
protobuf==7.36.1
```

- [ ] RED: run a deterministic intent validation script/test that fails against the inherited unpinned intent because required exact versions/protobuf are absent.
- [ ] GREEN: update only the direct intent to the exact list above and rerun the validation.
- [ ] Allocate a new unique external runtime root with `mktemp -d "${TMPDIR:-/tmp}/gate0-stage-a-py314.XXXXXX"`; create venv/wheelhouse/cache/evidence child roots without deleting earlier roots.
- [ ] Create the authoritative attempt venv from the accepted existing interpreter:

```bash
"$STAGE_A_PYTHON_REQUESTED" -m venv "$STAGE_A_RUNTIME_ROOT/venv"
STAGE_A_VENV_PYTHON="$STAGE_A_RUNTIME_ROOT/venv/bin/python"
"$STAGE_A_VENV_PYTHON" -VV
```

- [ ] Record venv interpreter requested/resolved identity and verify it is 3.14.7/arm64 and derives from the accepted base interpreter lineage.
- [ ] Resolve the exact direct intent using binary wheels only and persist a pip JSON report:

```bash
"$STAGE_A_VENV_PYTHON" -m pip install --dry-run --ignore-installed --only-binary=:all: --report "$STAGE_A_RESOLVE_REPORT" -r requirements/gate0-macos-stage-a.in
```

- [ ] Generate `requirements/gate0-macos-stage-a.lock` deterministically from the report: normalized package name, exact `==version`, selected artifact SHA-256 hash(es), sorted by normalized package name. The lock must include protobuf and the complete transitive closure; do not assume the diagnostic distribution count.
- [ ] Download only the hash-pinned binary lock artifacts into the run-scoped wheelhouse and install only from that wheelhouse with `--no-index --find-links --no-deps --require-hashes`.
- [ ] Run `pip check`; require clean exit.
- [ ] Record exact package versions, wheel filenames/hashes/tags, index/source provenance, dependency licenses, lock digest, venv interpreter identity, and no-source-build result.
- [ ] Re-observe existing FFmpeg/ffprobe paths/versions/digests and measure executable architecture from the executable itself rather than `platform.machine()`; no reinstall is required if identity matches preserved evidence.
- [ ] Commit only the intent, lock, receipt, and lane memo; never commit venv/wheels/cache/raw logs.

### Task 2: Platform-neutral runtime identity for Python 3.14.7

**Files:**
- Create/modify: `src/gate0/runtime_profile.py`
- Create/modify: `tests/gate0/unit/test_runtime_profile.py`
- Lane memo: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/runtime-profile.md`

**Interfaces:**
- Consumes the accepted requested/resolved interpreter paths and lock identity from Task 1.
- Produces deterministic `RuntimeIdentity` evidence for the Stage-A harness.

- [ ] RED tests must cover: accepted 3.14.7/arm64 resolved executable, rejected 3.11/3.14.x-other version, rejected non-arm64, rejected MPS/device other than CPU, missing lock, lock-digest mismatch, and requested-path drift to a different resolved executable.
- [ ] The canonical executable identity stored by the runtime profile is the fully resolved executable path plus digest; the receipt separately retains `/opt/homebrew/bin/python3` as the requested entrypoint and the resolution chain.
- [ ] GREEN implementation must require profile `macos_native_dev_cpu_v1`, exact version 3.14.7, native arm64, device `cpu`, exact resolved executable digest, and exact lock digest.
- [ ] Do not modify or reinterpret historical Linux runtime/sandbox schemas.
- [ ] Run focused unit tests RED and GREEN under the authoritative new Stage-A venv when available.
- [ ] Commit focused code/tests/memo.

### Task 3: Frozen Transformers 5.17.0 SigLIP adapter with protobuf-backed tokenizer

**Files:**
- Create/modify: `src/gate0/adapters/siglip_local.py`
- Create/modify: `tests/gate0/unit/test_siglip_local.py`
- Later real-runtime coverage remains in `tests/gate0/integration/test_macos_stage_a.py`
- Lane memo: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/siglip.md`

**Interfaces:**
- Implements existing `EmbeddingAdapter.embed(kind, value) -> EmbeddingResult`.
- Supported Stage-A kinds: `"text"` with `str`; `"pixels"` with deterministic encoded image bytes accepted by Pillow.
- Produces raw finite pooled vectors; existing scientific core owns normalization/pooling/ranking semantics.

- [ ] RED test: mocked/fake frozen-API image feature return is a `BaseModelOutputWithPooling`-compatible object whose `.pooler_output` contains a numeric tensor; prove treating the whole return object as a tensor/vector fails the required seam.
- [ ] RED test: same requirement for text feature path.
- [ ] RED tests: missing `pooler_output`, non-finite pooled tensor, wrong input kind/type, and non-CPU configuration fail closed with named reasons.
- [ ] GREEN implementation for frozen `transformers==5.17.0`: extract exactly `.pooler_output` from both `get_image_features()` and `get_text_features()`, detach/CPU-convert the pooled tensor, require finite non-zero numeric values, and return only that vector via `EmbeddingResult`.
- [ ] Loading is absolute local model path only, `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True` where supported, explicit CPU, `.eval()`, `torch.inference_mode()`, offline environment, no provider/model-ID fallback.
- [ ] No speculative compatibility branches for future Transformers versions.
- [ ] Real-runtime integration later must instantiate the frozen tokenizer/processor under the exact lock, thereby exercising the explicit protobuf dependency, and record observed image/text dimension 768.
- [ ] Commit focused code/tests/memo after RED→GREEN evidence.

### Task 4: Close the preserved FFmpeg review findings

**Files:**
- Modify: `src/gate0/adapters/ffmpeg_native.py`
- Modify: `tests/gate0/unit/test_ffmpeg_native.py`
- Modify: `tests/gate0/integration/test_ffmpeg_native_pts.py`
- Lane memo: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/ffmpeg-remediation.md`

**Interfaces:**
- Reuses the already-integrated native FFmpeg adapter; does not replace it.
- Produces executable architecture evidence and exact deterministic native fixture PTS/time-base oracle required by Stage-A certification.

- [ ] RED: add a test proving architecture cannot be populated from host `platform.machine()` when executable architecture has not been measured.
- [ ] GREEN: measure/parse architecture from the resolved executable itself using a deterministic macOS-native read-only mechanism such as `file` argv output; record distinct ffmpeg and ffprobe results.
- [ ] RED: strengthen the native synthetic fixture test so it fails unless exact generation argv metadata and exact expected `time_base`/PTS oracle are asserted.
- [ ] GREEN: use one deterministic synthetic fixture generation command under the run-scoped synthetic root and assert the exact independently declared expected time-base/PTS sequence produced for that command/tool identity. Persist generation argv, fixture SHA-256, stream index, time-base, and expected/observed PTS evidence in the test metadata/receipt.
- [ ] Preserve source-native PTS/timebase semantics and absolute selected stream index; never derive frame identity from FPS.
- [ ] Run focused unit/integration tests under the authoritative Stage-A runtime and commit remediation/memo.

### Task 5: Integrate Wave 1 and build the Stage-A harness

**Files:**
- Create/modify: `src/gate0/feasibility/__init__.py`
- Create/modify: `src/gate0/feasibility/macos_stage_a.py`
- Create/modify: `scripts/gate0-macos-stage-a.py`
- Create/modify: `tests/gate0/integration/test_macos_stage_a.py`
- Lane memo: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/harness.md`

**Interfaces:**
- Consumes integrated runtime identity, exact lock, SigLIP adapter, FFmpeg identity/PTS adapter, frozen model root, explicit synthetic root/media, and output receipt path.
- Produces one receipt per process plus a pure receipt-comparison helper.

- [ ] Controller reviews and integrates Tasks 1–4 as they complete; no lane result is accepted merely because the child reports success.
- [ ] Harness RED tests cover explicit required paths, synthetic-root containment, CPU-only rejection of MPS, protected/unapproved root rejection, missing/mismatched model assets, offline/local-only assertions, and receipt-comparison first-difference reporting.
- [ ] Implement one-process/one-receipt Stage-A harness and `compare_stage_a_receipts(first, second) -> tuple[bool, str | None]`.
- [ ] Receipt identity comparison includes interpreter requested/resolved identity/digest, lock digest, model/processor/preprocessing identities, FFmpeg/ffprobe identities, synthetic-input identity, image/text vector digests/dimension, and PTS/time-base evidence. Timing/RSS may differ and is excluded from identity equality.
- [ ] Do not claim App Sandbox/OS-enforced no-egress evidence in Stage A.
- [ ] Commit focused harness/tests/memo.

### Task 6: Real local CPU Stage-A attempt and clean-process repeatability

**Files:**
- Update: `docs/gate0/macos-stage-a-py314-feasibility-receipt.md`
- Run-scoped external evidence: two JSON receipts, synthetic image/media, resource observations; do not commit binaries/raw caches.

**Interfaces:**
- Consumes the fully integrated candidate SHA and authoritative runtime from Tasks 1–5.
- Produces measured Stage-A eligibility evidence, not scored/protected Gate-0 evidence.

- [ ] Reverify all eight frozen model asset hashes before loading. Mismatch stops `BLOCKED_FROZEN_MODEL_ASSET_IDENTITY` with no download/repair.
- [ ] Create deterministic synthetic image and synthetic video only under the explicit run-scoped synthetic root.
- [ ] Construct controlled offline environment: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, controlled cache roots, proxy/provider credentials stripped without logging secret values.
- [ ] Run the complete harness in clean OS process #1 and persist `repeat-1.json`.
- [ ] Run the complete harness in a new clean OS process #2 with identical frozen identity/config and persist `repeat-2.json`.
- [ ] Require image/text representations finite and non-zero, dimensions equal and exactly 768, and receipt identity comparison equal.
- [ ] The diagnostic image/text digests are reference evidence only; Stage-A records its own authoritative digests under the final lock and does not require equality to diagnostic digests unless inputs/preprocessing identity are proven byte-identical.
- [ ] Require exact FFmpeg/ffprobe provenance and exact native synthetic PTS/time-base oracle evidence.
- [ ] Measure wall time, process/child `ru_maxrss`, `hw.memsize`, `vm_stat`, `vm.swapusage`, and method/units. Do not invent simultaneous combined peak if not observed.
- [ ] Verify model/synthetic input bytes unchanged before/after.

### Task 7: Regression, review, certification, and closeout

**Files:**
- Create/update: `docs/audits/2026-09-13-macos-stage-a-py314-verification.md`
- Update: `docs/gate0/macos-stage-a-py314-feasibility-receipt.md`
- Update: `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/ledger.md`
- Create unique review/certifier lane memos.

**Interfaces:**
- Produces `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, remote durability state, and exactly one Stage-A terminal disposition.

- [ ] Run focused Stage-A tests under the exact Stage-A Python 3.14.7 hash-pinned runtime.
- [ ] Run the full historical Gate-0 suite under the preserved historical baseline environment if still available; do not replace it with the new runtime and call that historical parity.
- [ ] Rerun both platform-neutral `verify-gate0.py` commands and persist unambiguous command/output/exit-code evidence, explicitly resolving the predecessor run's ledger/audit documentation conflict.
- [ ] Run `git diff --check`, changed-path ownership checks, tracked-secret scan, and workspace verifier; distinguish expected branch-only/pre-existing failures from new failures.
- [ ] Use `requesting-code-review` for completed candidates and `receiving-code-review` before remediation.
- [ ] Freeze one integrated candidate SHA, then dispatch three independent Luna Medium certifiers in parallel for authority/safety, interfaces/science/TDD, and runtime/evidence.
- [ ] If blockers remain, allow at most one bounded remediation plus one recertification generation by default.
- [ ] Terminal disposition must be exactly one of `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`, `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_NEEDS_WORK`, or `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`.
- [ ] Distinguish `CERTIFIED_CANDIDATE_SHA`, later documentation `CLOSEOUT_HEAD_SHA`, and `REMOTE_DURABILITY`.
- [ ] Normal non-force push only to `implementation/macos-stage-a-py314-continuation-20260913`; fresh-fetch and verify exact remote equality.
- [ ] STOP after Stage-A closeout. Do not begin or plan Stage B automatically.

## Self-review result

- **Spec coverage:** Python 3.14 runtime selection, provenance/drift detection, exact direct stack, protobuf, Transformers 5.17 pooled-output behavior, predecessor/diagnostic lineage, FFmpeg review findings, harness, repeatability, resources, regression, reviews/certification, and hard Stage-B stop are all mapped to executable tasks.
- **Placeholder scan:** no `TBD`, `TODO`, unresolved angle-bracket command arguments, or implementation placeholders are required. Runtime-specific filesystem values are explicitly measured before use.
- **Type/interface consistency:** existing `EmbeddingAdapter`/`EmbeddingResult` seam is preserved; runtime identity stays separate from `FFmpegToolIdentity`; receipt comparison consumes the identities produced by Tasks 1–5.
- **Dependency ordering:** Tasks 1–4 are parallel after the new controller base; Task 5 starts as relevant code dependencies integrate; Tasks 6–7 serialize real runtime, shared-state evidence, certification, and closeout.
- **Scope correctness:** no Stage B, MPS, protected media, scored Gate-0, Issue #17, Gate promotion, Linux/preservation mutation, alternate model, or destructive cleanup is included.