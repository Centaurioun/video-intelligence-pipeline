# Native macOS Gate-0 Stage-A Feasibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` to implement this plan task-by-task. Use `superpowers:dispatching-parallel-agents` for genuinely independent lanes and `superpowers:using-git-worktrees` before implementation isolation. Every feature/behavior change uses `superpowers:test-driven-development`; unexpected failures use `superpowers:systematic-debugging`; completed tasks use `superpowers:requesting-code-review`; final claims use `superpowers:verification-before-completion`.

**Goal:** Prove, using only synthetic/non-protected inputs, that the existing Gate-0 scientific core can load the frozen SigLIP candidate and use native FFmpeg/ffprobe on the user’s Apple-Silicon Mac in a deterministic CPU-only local runtime, while measuring resource behavior and leaving the frozen Linux/bwrap line untouched.

**Architecture:** Stage A is deliberately outside scored/protected Gate-0 authority. It adds a narrow native-macOS feasibility surface around the existing adapter seams instead of rewriting the Linux launcher, sandbox schema, or scientific pipeline. A separate CPU-only runtime profile, local SigLIP adapter, native FFmpeg/ffprobe adapter, and feasibility harness produce measured evidence without claiming App-Sandbox/no-egress equivalence.

**Tech Stack:** Python 3.11.9 preferred if a native ARM64/universal2 interpreter is available; CPython virtual environment; PyTorch CPU; Hugging Face Transformers SigLIP; tokenizers; SentencePiece; safetensors; Pillow; NumPy; FFmpeg/ffprobe; pytest; macOS system tools for read-only host/resource observation.

**Spec:** `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md`

## Global Constraints

- Current primary target is native Apple-Silicon macOS; no Linux VM, x86 emulation, Docker guest OS, or separate Linux host belongs in Stage A.
- Stage A uses synthetic/non-protected inputs only. Do not inspect, crawl, copy, decode, index, or infer over the real/protected archive.
- Do not activate Issue #17, run a scored Gate-0 experiment, access held-out labels, or promote Gate 0.
- Do not execute Stage B/App Sandbox work in this plan.
- Preserve `archive/linux-bwrap-pre-macos-pivot-20260913`, `archive/macos-native-pivot-base-20260913`, the exact anchor tags, and all historical Linux artifacts byte-for-byte.
- Do not rewrite `scripts/gate0-run.sh`, Linux bwrap attestation, Linux schemas, or Linux fixtures merely to make macOS fit.
- The existing scientific core remains authoritative: source-native PTS/timebase, no `seconds × nominal FPS` frame identity, deterministic ranking/tie behavior, immutable source semantics, provenance, failure visibility, and `NOT_OBSERVED` discipline.
- CPU only for Stage A. Do not enable MPS; set device explicitly to CPU and fail if any Stage-A code silently selects MPS/CUDA.
- Frozen model candidate: `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; primary `model.safetensors` SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- Use the already-acquired local model bundle. Do not download a different model/revision or fall back to a provider/cloud service.
- Runtime loading must use an explicit local path, `HF_HUB_OFFLINE=1`, `local_files_only=True`, `trust_remote_code=False`, a controlled cache root, and a child environment stripped of proxy/provider credentials.
- Stage A may install only the bounded local runtime/tool prerequisites actually necessary for this feasibility work. Record source, version, architecture, digest/provenance, and license metadata. Do not broaden installation into general system maintenance.
- Prefer Python 3.11.9 to reduce simultaneous variables. If no clean native ARM64/universal2 Python 3.11.9 path can be established without disproportionate work, stop with evidence and return to architecture review rather than silently changing Python.
- Require binary/native wheel closure for Python dependencies in the first attempt; do not compile arbitrary third-party Python packages from source without a new explicit decision.
- No fixed safe concurrency is assumed. Stage A starts with one decoder/model worker and batch size 1 unless a focused test explicitly measures a larger batch.
- Stage A does not prove OS-enforced no-egress. Offline flags, static scans, and observed absence of provider calls are defense-in-depth only. Do not label them App-Sandbox or Linux-bwrap-equivalent evidence.
- Canonical `main` is not an implementation workspace. Execute from isolated worktrees/branches and integrate through one controlled Stage-A branch.

---

## File/Ownership Map

The controller must assign exclusive writers before parallel dispatch.

| Lane | Files owned | Purpose |
|---|---|---|
| Runtime lane | `requirements/gate0-macos-stage-a.in`, `requirements/gate0-macos-stage-a.lock`, `docs/gate0/macos-stage-a-runtime-receipt.md` | Native interpreter/dependency/tool closure and provenance |
| Runtime-profile lane | `src/gate0/runtime_profile.py`, `tests/gate0/unit/test_runtime_profile.py` | Platform-neutral runtime identity object used only by new Stage-A code |
| SigLIP lane | `src/gate0/adapters/siglip_local.py`, `tests/gate0/unit/test_siglip_local.py` | Frozen local CPU SigLIP embedding implementation |
| FFmpeg lane | `src/gate0/adapters/ffmpeg_native.py`, `tests/gate0/unit/test_ffmpeg_native.py`, `tests/gate0/integration/test_ffmpeg_native_pts.py` | Native ffprobe/ffmpeg identity and PTS/VFR adapter evidence |
| Harness lane | `src/gate0/feasibility/__init__.py`, `src/gate0/feasibility/macos_stage_a.py`, `scripts/gate0-macos-stage-a.py`, `tests/gate0/integration/test_macos_stage_a.py` | One-worker end-to-end synthetic feasibility harness and receipt data |
| Closeout lane | `docs/gate0/macos-stage-a-feasibility-receipt.md`, `docs/audits/2026-09-13-macos-stage-a-verification.md`, project handoff on the Stage-A branch only | Evidence synthesis; no canonical handoff mutation until independent reconciliation |

Files under frozen Linux preservation refs have no writer.

## Parallelization / Rolling Frontier

After the controller creates isolated worktrees, dispatch the following concurrently where dependencies permit:

- **Wave 1:** Runtime lane, Runtime-profile lane, SigLIP lane, and FFmpeg lane may start in parallel. The SigLIP lane writes tests/code against import seams and fakes before the runtime lane finishes real package installation. The FFmpeg lane writes adapter/tests before a native binary is installed; integration tests remain skipped/blocked until the runtime lane publishes tool paths.
- **Wave 2:** Harness lane starts when runtime-profile + SigLIP + FFmpeg interfaces are integrated. Runtime package/tool closure can continue in parallel until the first real smoke.
- **Wave 3:** Real Stage-A smoke, repeatability/resource measurement, focused reviews, full regression, and closeout are serialized through the controller because they share the final runtime and evidence directory.

Do not create duplicate tasks to occupy agents. If two lanes must edit the same path, serialize them or reassign ownership before work begins.

---

### Task 1: Establish an isolated Stage-A controller and verify immutable starting state

**Files:**
- No production file changes.
- Read: `AGENTS.md`, the approved design spec, both preservation manifests, `requirements/gate0.lock`, existing implementation receipt.

**Interfaces:**
- Consumes: approved design commit and frozen canonical base `805e1e555185c3bde97e7a2cfe2b8efd31718465`.
- Produces: one isolated Stage-A integration branch/worktree plus per-lane worktrees/branches; a recorded base SHA for all child tasks.

- [ ] **Step 1: Use `superpowers:using-git-worktrees` and create the controller worktree from the approved planning/design lineage**

Create a new implementation branch such as:

```bash
git fetch origin --prune
git worktree add ../video-intelligence-pipeline-macos-stage-a \
  -b implementation/macos-stage-a-20260913 \
  origin/planning/native-macos-gate0-execution-20260913
```

Do not reuse the canonical `main` checkout for implementation.

- [ ] **Step 2: Verify preservation refs and frozen anchors before child dispatch**

Run:

```bash
git rev-parse origin/main
git rev-parse origin/archive/linux-bwrap-pre-macos-pivot-20260913
git rev-parse origin/archive/macos-native-pivot-base-20260913
git rev-parse archive/linux-bwrap-pre-macos-pivot-20260913-main-anchor^{}
git rev-parse archive/linux-bwrap-pre-macos-pivot-20260913-planning-anchor^{}
git status --short
```

Expected anchor values:

```text
origin/main = 805e1e555185c3bde97e7a2cfe2b8efd31718465
linux main anchor = 805e1e555185c3bde97e7a2cfe2b8efd31718465
linux planning anchor = fd72fe2ad4401d64f50457dcb9c6b3ff6a106299
```

Stop if any preservation anchor moved.

- [ ] **Step 3: Record a pre-change regression baseline**

Use the existing Linux/synthetic environment if present:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

If `.venv-gate0/bin/python` is absent or cannot start, record `BASELINE_ENVIRONMENT_NOT_AVAILABLE`; do not manufacture a passing baseline with a different interpreter.

- [ ] **Step 4: Dispatch only independent Wave-1 lanes in separate worktrees**

Use `superpowers:dispatching-parallel-agents`. Each subagent receives only its owned files, exact base SHA, design constraints, expected test command, and required terminal summary. No shared writable evidence directory during Wave 1.

- [ ] **Step 5: Commit only orchestration metadata if repository policy requires it**

If the repository’s existing controller protocol requires a run ledger, create it under a new Stage-A run directory; otherwise do not add ceremony solely for this plan.

---

### Task 2: Freeze a platform-neutral Stage-A runtime identity object

**Files:**
- Create: `src/gate0/runtime_profile.py`
- Create: `tests/gate0/unit/test_runtime_profile.py`

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True)
class RuntimeIdentity:
    profile_id: str
    platform_system: str
    platform_machine: str
    python_executable: str
    python_version: str
    python_digest: str
    dependency_lock_path: str
    dependency_lock_digest: str
    ffmpeg_path: str
    ffmpeg_version: str
    ffmpeg_digest: str
    ffprobe_path: str
    ffprobe_version: str
    ffprobe_digest: str
    device: str
```

and:

```python
def sha256_file(path: Path) -> str: ...
def observe_runtime_identity(..., device: str = "cpu") -> RuntimeIdentity: ...
```

- Does not modify or reinterpret the Linux `sandbox` schema.

- [ ] **Step 1: Write failing unit tests**

Tests must prove:

```python
def test_runtime_identity_rejects_non_cpu_stage_a_device(tmp_path):
    ...
    with pytest.raises(ValueError, match="STAGE_A_CPU_ONLY"):
        observe_runtime_identity(..., device="mps")


def test_sha256_file_is_content_stable(tmp_path):
    p = tmp_path / "tool"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
```

Also test that missing executables or malformed digests fail closed with named errors instead of returning `NOT_OBSERVED` as if valid.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_runtime_profile.py -q
```

Expected: collection/import failure because `gate0.runtime_profile` does not exist.

- [ ] **Step 3: Implement the minimal runtime identity module**

Use `platform.system()`, `platform.machine()`, `sys.executable`, `sys.version_info`, `subprocess.run([...,'-version'], capture_output=True, text=True, check=True)`, and SHA-256 of resolved executable files. Do not shell-parse command strings.

`observe_runtime_identity()` must require `device == "cpu"` for Stage A and absolute executable paths.

- [ ] **Step 4: Run GREEN and existing nearby tests**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_runtime_profile.py \
  tests/gate0/unit/test_config.py -q
```

- [ ] **Step 5: Commit**

```bash
git add src/gate0/runtime_profile.py tests/gate0/unit/test_runtime_profile.py
git commit -m "feat: add Gate0 native runtime identity"
```

---

### Task 3: Resolve the native ARM64 Stage-A Python dependency closure without source builds

**Files:**
- Create: `requirements/gate0-macos-stage-a.in`
- Create: `requirements/gate0-macos-stage-a.lock`
- Create: `docs/gate0/macos-stage-a-runtime-receipt.md`

**Interfaces:**
- Produces: an exact, hash-pinned Stage-A dependency set and a project-local virtual environment path such as `.venv-gate0-macos-stage-a`.
- Consumes: existing local Python 3.11.9 candidate if native; otherwise bounded acquisition of a native 3.11.9 interpreter.

- [ ] **Step 1: Inspect the existing Python 3.11.9 environment before installing anything**

Run read-only:

```bash
if [ -x .venv-gate0/bin/python ]; then
  .venv-gate0/bin/python - <<'PY'
import platform, sys, sysconfig
print(sys.version)
print(platform.machine())
print(sys.executable)
print(sysconfig.get_platform())
PY
  file .venv-gate0/bin/python
fi
```

Accept it as a base interpreter only if it executes natively as `arm64` or a universal2 binary running arm64 and reports Python 3.11.9. Do not accept Rosetta/x86_64 silently.

- [ ] **Step 2: If no acceptable interpreter exists, acquire only Python 3.11.9 from an approved official/native source and record provenance**

The controller must persist the exact source URL/package identity, SHA-256, architecture observation, and install location before using it. If only a disproportionate source-build path is available, stop `BLOCKED_NATIVE_PYTHON_3119` and return to architecture review.

- [ ] **Step 3: Create a dedicated Stage-A virtual environment**

```bash
<accepted-python-3.11.9> -m venv .venv-gate0-macos-stage-a
.venv-gate0-macos-stage-a/bin/python -m pip install --upgrade pip
```

The final receipt must replace `<accepted-python-3.11.9>` with the measured absolute executable path; this token is an instruction in the plan, not persisted implementation content.

- [ ] **Step 4: Create the direct dependency intent file**

`requirements/gate0-macos-stage-a.in` must contain only the Stage-A direct runtime/test dependencies:

```text
pytest==8.3.3
torch
transformers
tokenizers
sentencepiece
safetensors
Pillow
numpy
psutil
```

Do not add ASR, video-vector DBs, provider SDKs, cloud SDKs, or MPS-only packages.

- [ ] **Step 5: Prove binary-wheel availability before install**

Use a clean wheelhouse:

```bash
rm -rf .stage-a-wheelhouse
mkdir .stage-a-wheelhouse
.venv-gate0-macos-stage-a/bin/python -m pip download \
  --only-binary=:all: \
  --dest .stage-a-wheelhouse \
  -r requirements/gate0-macos-stage-a.in
```

If pip requires an sdist for any Python dependency, stop with `BLOCKED_ARM64_WHEEL_CLOSURE`; do not add a compiler workaround automatically.

- [ ] **Step 6: Generate an exact hash-pinned lock from the downloaded wheel set**

Record every filename and SHA-256:

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib
for p in sorted(Path('.stage-a-wheelhouse').iterdir()):
    if p.is_file():
        print(hashlib.sha256(p.read_bytes()).hexdigest(), p.name)
PY
```

Use the resolver’s exact selected package versions and `pip hash`/wheel hashes to write `requirements/gate0-macos-stage-a.lock` with `==` pins and `--hash=sha256:...` for every installed distribution. Do not copy loose unpinned names from the `.in` file into the lock.

- [ ] **Step 7: Install only from the frozen wheelhouse and lock**

```bash
.venv-gate0-macos-stage-a/bin/python -m pip install \
  --no-index \
  --find-links .stage-a-wheelhouse \
  --require-hashes \
  -r requirements/gate0-macos-stage-a.lock
.venv-gate0-macos-stage-a/bin/python -m pip check
```

Expected: `pip check` reports no broken requirements.

- [ ] **Step 8: Record runtime package and architecture evidence**

Capture:

```bash
.venv-gate0-macos-stage-a/bin/python - <<'PY'
import platform, sys, torch, transformers
print(sys.version)
print(platform.machine())
print(torch.__version__)
print(transformers.__version__)
print("mps_available", torch.backends.mps.is_available())
PY
```

`mps_available` is observational only. Stage-A code must still force CPU.

- [ ] **Step 9: Commit lock + receipt, not the wheelhouse or virtualenv**

```bash
git add requirements/gate0-macos-stage-a.in \
        requirements/gate0-macos-stage-a.lock \
        docs/gate0/macos-stage-a-runtime-receipt.md
git commit -m "build: freeze Gate0 native macOS Stage-A runtime"
```

Ensure `.stage-a-wheelhouse` and `.venv-gate0-macos-stage-a` are not committed.

---

### Task 4: Establish native FFmpeg/ffprobe identity and a real PTS-preserving adapter

**Files:**
- Create: `src/gate0/adapters/ffmpeg_native.py`
- Create: `tests/gate0/unit/test_ffmpeg_native.py`
- Create: `tests/gate0/integration/test_ffmpeg_native_pts.py`

**Interfaces:**
- Consumes: existing `RevisionRef`, `DecodedFrame`, `DecoderAdapter`.
- Produces:

```python
@dataclass(frozen=True)
class FFmpegToolIdentity:
    ffmpeg_path: str
    ffmpeg_version_line: str
    ffmpeg_digest: str
    ffprobe_path: str
    ffprobe_version_line: str
    ffprobe_digest: str


def observe_ffmpeg_tools(ffmpeg_path: Path, ffprobe_path: Path) -> FFmpegToolIdentity: ...

class FFmpegDecoderAdapter(DecoderAdapter):
    def __init__(self, ffmpeg_path: Path, ffprobe_path: Path): ...
    def iter_frames(self, source: RevisionRef, stream_index: int) -> Iterator[DecodedFrame]: ...
```

- [ ] **Step 1: Write failing tool-identity tests using temporary fake executables**

Tests must prove absolute-path enforcement, SHA-256 binding, `-version` observation, and fail-closed behavior when either executable is missing/non-executable.

- [ ] **Step 2: Write failing frame-mapping unit tests around parsed ffprobe JSON**

Factor parsing into a pure helper such as:

```python
def frames_from_ffprobe_json(payload: Mapping[str, object], stream_index: int) -> tuple[DecodedFrame, ...]: ...
```

Test rational time-base parsing and presentation sequence. Explicitly assert that frame identity is derived from source PTS/timebase/presentation evidence, never `seconds * fps`.

- [ ] **Step 3: Run RED**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_ffmpeg_native.py -q
```

- [ ] **Step 4: Implement minimal adapter and parser**

Invoke ffprobe with a JSON-only argv similar to:

```text
ffprobe -v error -select_streams v:<selected> -show_streams -show_frames -show_entries frame=best_effort_timestamp,pkt_pts,pkt_dts,pict_type -of json <source>
```

Use the selected stream’s exact `time_base`. Reject missing/ambiguous timestamp evidence with named failure instead of inventing frame positions.

For pixel extraction, use a separate deterministic ffmpeg argv that decodes in presentation order to a fixed pixel format needed by the SigLIP processor. Keep subprocess invocation as an argv list; no shell interpolation.

- [ ] **Step 5: Install/acquire native FFmpeg only if the runtime lane confirmed it is absent**

Use one bounded native package source. Record package/formula version, resolved absolute paths, `file` architecture output, `ffmpeg -version`, `ffprobe -version`, and executable SHA-256. Do not update unrelated Homebrew packages.

- [ ] **Step 6: Generate or reuse only repository synthetic media**

The integration fixture must be generated from synthetic colors/shapes/testsrc and deliberately include a non-uniform timestamp cadence or equivalent VFR/B-frame condition. Do not use any archive video.

Persist the generation command and expected PTS sequence in the test/fixture metadata. If a binary fixture is generated at test time, do not commit it unless repository policy already permits tiny deterministic media fixtures.

- [ ] **Step 7: Run native integration parity**

```bash
PYTHONPATH=src .venv-gate0-macos-stage-a/bin/python -m pytest \
  tests/gate0/unit/test_ffmpeg_native.py \
  tests/gate0/integration/test_ffmpeg_native_pts.py -q
```

Expected: exact declared PTS/time-base mapping and no FPS-derived frame identity.

- [ ] **Step 8: Commit**

```bash
git add src/gate0/adapters/ffmpeg_native.py \
        tests/gate0/unit/test_ffmpeg_native.py \
        tests/gate0/integration/test_ffmpeg_native_pts.py
git commit -m "feat: add native FFmpeg Gate0 feasibility adapter"
```

---

### Task 5: Implement the frozen local CPU SigLIP embedding adapter

**Files:**
- Create: `src/gate0/adapters/siglip_local.py`
- Create: `tests/gate0/unit/test_siglip_local.py`

**Interfaces:**
- Consumes: existing `EmbeddingAdapter`, `EmbeddingResult`.
- Produces:

```python
@dataclass(frozen=True)
class SiglipAssetIdentity:
    model_root: str
    revision: str
    weights_sha256: str
    processor_digest: str
    preprocessing_digest: str
    dimension: int

class LocalSiglipEmbeddingAdapter(EmbeddingAdapter):
    @classmethod
    def load_cpu(cls, model_root: Path, *, expected_weights_sha256: str) -> "LocalSiglipEmbeddingAdapter": ...
    def embed(self, kind: str, value: object) -> EmbeddingResult: ...
```

- [ ] **Step 1: Write RED tests with monkeypatched Transformers objects**

Tests must prove:

```python
def test_load_cpu_uses_local_only_and_no_remote_code(...): ...
def test_adapter_rejects_weights_digest_mismatch(...): ...
def test_adapter_rejects_unknown_kind(...): ...
def test_adapter_returns_finite_vector_for_text_with_fake_model(...): ...
def test_adapter_returns_finite_vector_for_pixels_with_fake_model(...): ...
def test_stage_a_adapter_forces_cpu(...): ...
```

Patch `from_pretrained` and assert calls include an explicit local path, `local_files_only=True`, and no remote-code execution. The test must fail if a model ID string could trigger Hub lookup.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_siglip_local.py -q
```

- [ ] **Step 3: Implement local-only loader**

At import/load time set or require:

```python
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
```

Use a caller-supplied absolute local model directory. Validate `model.safetensors` SHA-256 before model construction. Use `SiglipModel`/`SiglipProcessor` or the exact standard Transformers SigLIP classes present in the resolved lock; do not use `AutoModel(..., trust_remote_code=True)`.

Move the model explicitly to CPU and call `.eval()`.

- [ ] **Step 4: Preserve project representation semantics**

Return raw finite frame/text vectors through `EmbeddingResult`; keep L2 normalization/mean pooling in the existing Gate-0 scientific core (`normalize_vector`, `embed_windows`). Do not replace existing float64 canonical aggregation with provider/model logits or sigmoid scores.

- [ ] **Step 5: Run unit GREEN under the existing light test environment**

Tests using fakes must not require the heavyweight Stage-A runtime to import unless the test specifically marks real-runtime behavior.

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_siglip_local.py \
  tests/gate0/unit/test_arms.py -q
```

- [ ] **Step 6: Commit**

```bash
git add src/gate0/adapters/siglip_local.py tests/gate0/unit/test_siglip_local.py
git commit -m "feat: add local CPU SigLIP Gate0 adapter"
```

---

### Task 6: Build a bounded Stage-A feasibility harness with measured resource evidence

**Files:**
- Create: `src/gate0/feasibility/__init__.py`
- Create: `src/gate0/feasibility/macos_stage_a.py`
- Create: `scripts/gate0-macos-stage-a.py`
- Create: `tests/gate0/integration/test_macos_stage_a.py`

**Interfaces:**
- Consumes: `RuntimeIdentity`, `LocalSiglipEmbeddingAdapter`, `FFmpegDecoderAdapter`, frozen model path, synthetic media path.
- Produces a JSON receipt object with exact evidence fields and a terminal verdict.

Required receipt shape:

```python
{
  "schema": "gate0.macos_stage_a.v1",
  "status": "PASS|NEEDS_WORK|BLOCKED",
  "profile_id": "macos_native_dev_cpu_v1",
  "host": {...},
  "runtime": {...},
  "model": {...},
  "ffmpeg": {...},
  "offline_controls": {...},
  "embedding": {...},
  "pts_fixture": {...},
  "repeatability": {...},
  "resources": {...},
  "source_mutation": {...},
  "non_actions": {...}
}
```

- [ ] **Step 1: Write RED integration tests against fake adapters**

Prove:

- profile ID is fixed to `macos_native_dev_cpu_v1`;
- device is CPU;
- protected-media path inputs are rejected by requiring explicitly declared synthetic fixture roots;
- model/fixture before/after SHA-256 values must match;
- two clean process results with unequal vector digests produce `NEEDS_WORK`;
- absent required measured fields cannot produce `PASS`;
- receipt never claims App Sandbox/bwrap/network-namespace evidence.

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/integration/test_macos_stage_a.py -q
```

- [ ] **Step 3: Implement one-worker harness**

The CLI must require explicit arguments:

```text
--model-root
--synthetic-media
--ffmpeg
--ffprobe
--output-receipt
--repeat-count 2
```

It must reject batch/concurrency arguments greater than the Stage-A default unless the code has a separately tested measurement mode. No implicit directory crawling.

- [ ] **Step 4: Measure process-level resource evidence**

Use `time.perf_counter()` plus `psutil.Process()` for process RSS, and macOS read-only commands such as `vm_stat`/`sysctl hw.memsize` for host context. Record measurement method and units. Do not infer whole-run peak memory from model weight size.

If exact peak RSS cannot be observed with the chosen method, label it `NOT_OBSERVED`; do not synthesize a value.

- [ ] **Step 5: Record offline controls honestly**

The receipt may record:

```json
{
  "hf_hub_offline": true,
  "transformers_offline": true,
  "local_files_only": true,
  "provider_sdk_present": false,
  "os_enforced_network_denial": "NOT_OBSERVED"
}
```

Do not write `zero_egress=true` from Stage-A evidence alone.

- [ ] **Step 6: Run GREEN with fakes and existing scientific-core tests**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/integration/test_macos_stage_a.py \
  tests/gate0/unit/test_arms.py \
  tests/gate0/unit/test_ranking.py -q
```

- [ ] **Step 7: Commit**

```bash
git add src/gate0/feasibility scripts/gate0-macos-stage-a.py \
        tests/gate0/integration/test_macos_stage_a.py
git commit -m "feat: add native macOS Gate0 Stage-A feasibility harness"
```

---

### Task 7: Integrate Wave-1 commits and run the first real local-only CPU SigLIP smoke

**Files:**
- No new code required unless integration reveals a defect; defects follow systematic-debugging + TDD.
- Output: run-scoped receipt under a non-protected Stage-A evidence directory; only sanitized summary is committed later.

**Interfaces:**
- Consumes: frozen local SigLIP bundle at the acquired revision, native Stage-A env, native FFmpeg/ffprobe, synthetic media.
- Produces: measured model/runtime/PTS/resource evidence.

- [ ] **Step 1: Controller reviews each child commit before integration**

Use `superpowers:requesting-code-review` on each lane. Reject any lane that edits another lane’s owned files or weakens Linux tests/contracts.

- [ ] **Step 2: Integrate dependency-safe lane commits into the Stage-A controller branch**

Use normal merge/cherry-pick policy already accepted by the repository. No force-push/rebase of preservation refs.

- [ ] **Step 3: Run full light regression before heavyweight smoke**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

This must not regress the frozen synthetic Gate-0 implementation.

- [ ] **Step 4: Verify the local model asset identity before load**

Compute and compare:

```bash
shasum -a 256 <model-root>/model.safetensors
```

Expected:

```text
2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8
```

Stop on mismatch.

- [ ] **Step 5: Run the Stage-A harness twice in clean processes**

Example shape:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
.venv-gate0-macos-stage-a/bin/python scripts/gate0-macos-stage-a.py \
  --model-root <absolute-frozen-local-model-root> \
  --synthetic-media <absolute-synthetic-fixture> \
  --ffmpeg <absolute-ffmpeg> \
  --ffprobe <absolute-ffprobe> \
  --output-receipt <run-scoped-receipt.json> \
  --repeat-count 2
```

The execution prompt must replace every angle-bracket argument with an observed absolute local path before running; no angle-bracket token may appear in committed artifacts.

- [ ] **Step 6: Required smoke assertions**

The controller must verify from the receipt/logs:

- model loaded from the exact local frozen directory;
- CPU device only;
- no model/provider fallback path invoked;
- image and text vectors are finite, non-zero, and share one observed dimension;
- observed dimension is recorded rather than inferred; if it differs from the expected SigLIP configuration, stop `NEEDS_WORK`;
- two clean-process vector/representation digests match under the frozen Stage-A profile;
- FFmpeg fixture PTS/time-base mapping matches the deterministic expected sequence;
- source/model asset hashes are unchanged after the run;
- measured runtime/resource fields are present or explicitly `NOT_OBSERVED`;
- no protected/archive path appears in receipt/logs.

- [ ] **Step 7: If any assertion fails, use systematic debugging before proposing a fix**

Do not widen scope, enable MPS, relax offline flags, change the model revision, or touch protected media to “make the smoke pass.”

---

### Task 8: Add a real-runtime integration test gated by explicit local prerequisites

**Files:**
- Modify: `tests/gate0/integration/test_macos_stage_a.py`
- Optionally create: `tests/gate0/integration/conftest_macos_stage_a.py` if fixtures warrant separation.

**Interfaces:**
- Produces: a deterministic test that is skipped unless explicit Stage-A environment variables point to the frozen local model and native FFmpeg tools.

- [ ] **Step 1: Add a prerequisite-gated real-runtime test**

Use environment variables such as:

```text
GATE0_STAGE_A_MODEL_ROOT
GATE0_STAGE_A_FFMPEG
GATE0_STAGE_A_FFPROBE
```

If absent, mark the real-runtime test skipped with a clear reason; unit/fake tests must still run everywhere.

- [ ] **Step 2: The real-runtime test must enforce local-only loading and CPU**

It should instantiate `LocalSiglipEmbeddingAdapter.load_cpu(...)`, embed one synthetic image and one short text query, assert finite non-zero same-dimensional vectors, then run the synthetic PTS fixture through `FFmpegDecoderAdapter`.

- [ ] **Step 3: Run the focused real-runtime test under the Stage-A environment**

```bash
GATE0_STAGE_A_MODEL_ROOT=<absolute-path> \
GATE0_STAGE_A_FFMPEG=<absolute-path> \
GATE0_STAGE_A_FFPROBE=<absolute-path> \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
.venv-gate0-macos-stage-a/bin/python -m pytest \
  tests/gate0/integration/test_macos_stage_a.py -q
```

- [ ] **Step 4: Commit**

```bash
git add tests/gate0/integration/test_macos_stage_a.py
git commit -m "test: certify native macOS Stage-A runtime smoke"
```

---

### Task 9: Stage-A verification, review, and evidence closeout

**Files:**
- Create: `docs/gate0/macos-stage-a-feasibility-receipt.md`
- Create: `docs/audits/2026-09-13-macos-stage-a-verification.md`
- Do not update canonical `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` in the implementation branch unless a separately assigned reconciliation task owns that update.

**Interfaces:**
- Produces: one terminal Stage-A disposition:
  - `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`
  - `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_NEEDS_WORK`
  - `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`

- [ ] **Step 1: Run all focused tests with the exact Stage-A runtime**

```bash
PYTHONPATH=src .venv-gate0-macos-stage-a/bin/python -m pytest \
  tests/gate0/unit/test_runtime_profile.py \
  tests/gate0/unit/test_siglip_local.py \
  tests/gate0/unit/test_ffmpeg_native.py \
  tests/gate0/integration/test_ffmpeg_native_pts.py \
  tests/gate0/integration/test_macos_stage_a.py -q
```

- [ ] **Step 2: Run the full existing Gate-0 suite in its established synthetic environment**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

Do not substitute the heavyweight Stage-A env for historical Linux/synthetic regression if doing so changes the frozen baseline environment.

- [ ] **Step 3: Run repository verifier(s) that are platform-neutral**

Run the existing verifier modes that do not falsely require bwrap for the Stage-A profile. Preserve Linux-specific verifier failures as expected/non-applicable rather than deleting checks. If the verifier has no profile-neutral mode, record that as a Stage-B/vNext contract migration item instead of weakening it ad hoc.

- [ ] **Step 4: Use `superpowers:requesting-code-review` on the integrated Stage-A candidate**

At least one reviewer must specifically check:

- protected media was not accessed;
- model identity remained frozen;
- no provider/cloud fallback exists;
- Linux frozen code/contracts were not silently rewritten;
- Stage-A receipt does not claim App Sandbox or zero-egress enforcement;
- CPU is explicit;
- PTS logic remains source-native.

- [ ] **Step 5: Apply review feedback using `superpowers:receiving-code-review`**

Do not blindly apply a suggestion that widens scope or weakens an invariant.

- [ ] **Step 6: Use `superpowers:verification-before-completion` and write the two closeout documents**

The receipt must include exact commands, exit codes, package/tool versions, interpreter/FFmpeg/model digests, measured host facts, observed embedding dimension, repeat digests, resource measurements, synthetic fixture identity, and all `NOT_OBSERVED` fields.

The audit must explicitly state whether Stage B is eligible to be planned/executed. Stage-A PASS authorizes only the next architecture/security feasibility decision; it does not activate scored/protected Gate-0.

- [ ] **Step 7: Commit and push the Stage-A branch normally**

```bash
git add docs/gate0/macos-stage-a-feasibility-receipt.md \
        docs/audits/2026-09-13-macos-stage-a-verification.md
git commit -m "docs: close native macOS Gate0 Stage-A feasibility"
git push -u origin implementation/macos-stage-a-20260913
```

Then independently verify remote SHA/diff before any completion claim.

---

## Stage-A PASS Criteria

Stage A may report `PASS` only if all of the following are freshly verified:

1. Native Apple-Silicon interpreter/runtime closure is exact and attributable; Python is 3.11.9 unless the architecture was explicitly re-approved for a different version before execution.
2. Python dependency closure installs from exact hash-pinned binary wheels with `pip check` clean.
3. Native FFmpeg/ffprobe paths, versions, architecture, and digests are measured.
4. The frozen SigLIP `model.safetensors` digest matches the acquired SHA before and after execution.
5. SigLIP loads only from the local frozen path with offline/local-only controls and CPU device.
6. One synthetic image and one text query yield finite, non-zero vectors in the same observed representation dimension.
7. Two clean-process repeats under the same Stage-A profile produce identical declared representation/vector digests and deterministic PTS fixture evidence.
8. The native FFmpeg synthetic fixture demonstrates source-native PTS/timebase behavior and no FPS-derived frame identity.
9. Model and synthetic input artifacts remain byte-identical after execution.
10. Real resource/timing observations are recorded with methods/units; missing measurements are explicit `NOT_OBSERVED` rather than fabricated.
11. No protected/archive media was accessed or crawled.
12. No provider/cloud inference, new model download, MPS execution, VM/container, scored Gate-0 run, Issue #17 activation, or Stage-B App Sandbox execution occurred.
13. Existing Gate-0 synthetic regression remains passing or any unrelated pre-existing failure is independently proven unchanged.
14. Review and verification-before-completion are complete, and the final Stage-A candidate is remotely durable.

If any criterion fails, return `NEEDS_WORK` or `BLOCKED` with exact evidence. Do not promote by interpretation.

## Explicitly Deferred After Stage A

Even after Stage-A PASS, do not automatically implement Stage B. The next task is to reconcile Stage-A evidence, then write/approve the **Stage-B minimal App Sandbox feasibility plan** using the actual measured Python/FFmpeg/model/runtime paths and closure. Stage B remains a separate evidence-dependent work packet. A scored/protected Gate-0 run remains later still.
