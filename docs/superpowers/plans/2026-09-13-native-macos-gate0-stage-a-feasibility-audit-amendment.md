# Native macOS Gate-0 Stage-A Feasibility Plan — Audit Amendment

**Date:** 2026-09-13  
**Status:** CONTROLLING EXECUTION AMENDMENT  
**Applies to:** `docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-a-feasibility.md`  
**Approved design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Original audited planning head:** `planning/native-macos-gate0-execution-20260913@dd6bceecb322e6d8475fdaf63bf9423d9a80835f`

## 1. Purpose and precedence

This amendment corrects execution defects found during the final Stage-A plan audit. It does **not** reopen or change the approved architecture. The original plan remains historical planning evidence; where this amendment conflicts with the original plan, this amendment controls Stage-A execution.

Authority for this execution is, in descending order:

1. explicit current user authorization for Stage A;
2. approved native-macOS design at `09df2c82e860dbe9f6137471fe98b523b43026c8`;
3. design-approval receipt on this planning branch;
4. this audit amendment;
5. the original Stage-A implementation plan;
6. older pre-pivot handoff text on canonical `main`.

Canonical `main@805e1e555185c3bde97e7a2cfe2b8efd31718465` still contains a stale Linux-oriented immediate-next-action paragraph. That is a handoff-lag artifact. It does not override the later explicit user authorization and approved native-macOS design. Stage-A execution must not edit canonical `main`; independent reconciliation owns that later.

## 2. Unchanged Stage-A boundary

Stage A remains exactly `macos_native_dev_cpu_v1`:

- native Apple-Silicon macOS;
- synthetic/non-protected inputs only;
- CPU only;
- frozen local SigLIP only;
- native FFmpeg/ffprobe synthetic PTS/VFR feasibility;
- measured local resource evidence;
- no scored/held-out Gate-0;
- no protected archive access;
- no Issue #17 activation;
- no Gate promotion;
- no Stage-B/App-Sandbox execution;
- no MPS execution;
- no provider/cloud inference;
- no alternate model/revision download;
- no VM/container/Linux execution;
- no destructive cleanup, force push, hard reset, `git clean`, reflog destruction, or preservation mutation.

## 3. Mandatory orchestration correction

The Stage-A controller MUST create the durable run surface before spawning children:

- run ID: `run-20260913-macos-stage-a`;
- controller ledger: `docs/agent-runs/run-20260913-macos-stage-a/ledger.md`;
- each child memo: `docs/agent-runs/run-20260913-macos-stage-a/lanes/<lane-id>.md`.

The ledger is controller-owned. Each child owns only its unique memo plus its explicitly assigned candidate files. Every child must start in an isolated worktree/branch from the exact controller wave base SHA and record the mandatory preflight tuple from `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` before substantive work.

Every spawned child must have VERIFIED EFFECTIVE `gpt-5.6-luna` with reasoning effort `medium`. Unknown/other child model state blocks that lane.

Wave-1 candidate writers remain four genuinely independent domains:

1. runtime/dependency/tool closure;
2. platform-neutral runtime identity;
3. local CPU SigLIP adapter;
4. native FFmpeg/PTS adapter.

Use rolling-frontier scheduling. Do not wait for an unrelated slow lane when a downstream dependency has actually cleared. The controller remains the sole integrator.

## 4. Exclusive writer correction

Wave-1 ownership is:

### Runtime lane

Owns only:

- `requirements/gate0-macos-stage-a.in`;
- `requirements/gate0-macos-stage-a.lock`;
- `docs/gate0/macos-stage-a-runtime-receipt.md`;
- its unique lane memo.

It also exclusively performs any authorized Python or FFmpeg/ffprobe installation/resolution and publishes the measured absolute executable paths/provenance in its receipt. No other lane may install or mutate shared runtime/tool state.

### Runtime-profile lane

Owns only:

- `src/gate0/runtime_profile.py`;
- `tests/gate0/unit/test_runtime_profile.py`;
- its unique lane memo.

### SigLIP lane

Owns only:

- `src/gate0/adapters/siglip_local.py`;
- `tests/gate0/unit/test_siglip_local.py`;
- its unique lane memo.

### FFmpeg lane

Owns only:

- `src/gate0/adapters/ffmpeg_native.py`;
- `tests/gate0/unit/test_ffmpeg_native.py`;
- `tests/gate0/integration/test_ffmpeg_native_pts.py`;
- its unique lane memo.

The FFmpeg lane does **not** install FFmpeg. It develops against fakes/pure parser tests and consumes the runtime lane's resolved tool identities for real integration.

### Harness / real-runtime / closeout

These start only after the relevant Wave-1 candidate commits have been reviewed and integrated. `tests/gate0/integration/test_macos_stage_a.py` has one active writer at a time. Do not create the optional `conftest_macos_stage_a.py` in Stage A.

Stage-A execution MUST NOT modify `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; that belongs to later independent reconciliation.

## 5. RuntimeIdentity interface correction

The platform-neutral Stage-A identity must not duplicate FFmpeg ownership. The controlling interface is:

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
    device: str
```

`observe_runtime_identity()` consumes absolute Python/lock paths and `device="cpu"`; it must reject non-CPU Stage-A devices with `STAGE_A_CPU_ONLY`. FFmpeg/ffprobe identity remains exclusively in `FFmpegToolIdentity` from the FFmpeg adapter task.

## 6. No destructive wheelhouse cleanup

The original `rm -rf .stage-a-wheelhouse` instruction is revoked.

The runtime lane must allocate a unique run-scoped wheelhouse without deleting any prior path:

```bash
STAGE_A_TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/gate0-stage-a.XXXXXX")"
STAGE_A_WHEELHOUSE="$STAGE_A_TMP_ROOT/wheelhouse"
STAGE_A_RESOLVE_REPORT="$STAGE_A_TMP_ROOT/pip-resolve-report.json"
mkdir "$STAGE_A_WHEELHOUSE"
printf '%s\n' "$STAGE_A_TMP_ROOT" "$STAGE_A_WHEELHOUSE" "$STAGE_A_RESOLVE_REPORT"
```

Do not auto-delete this directory during Stage A. Record its classification in the runtime receipt; it is temporary execution evidence, not a Git artifact.

## 7. Python 3.11.9 resolution correction

First inspect already-installed candidate interpreters without changing the system. An accepted interpreter must report exactly Python 3.11.9 and execute natively as arm64 (or universal2 running arm64).

If no acceptable interpreter exists, the only pre-authorized acquisition path for this plan is the official CPython 3.11.9 macOS universal2 installer from Python.org:

`https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg`

Before installation record download URL, local SHA-256 and `pkgutil --check-signature` output. Do not source-build CPython and do not substitute a different Python version. If installation requires unavailable privilege/interactive authorization or the signed official package cannot be established, stop with `BLOCKED_NATIVE_PYTHON_3119`.

Resolve the accepted interpreter into a shell variable before dependent commands:

```bash
: "${STAGE_A_PYTHON:?set STAGE_A_PYTHON to the measured absolute Python 3.11.9 executable}"
"$STAGE_A_PYTHON" -c 'import platform,sys; assert sys.version_info[:3] == (3,11,9); assert platform.machine() == "arm64"; print(sys.executable)'
"$STAGE_A_PYTHON" -m venv .venv-gate0-macos-stage-a
```

Do not run an unpinned `pip install --upgrade pip`. Record the venv's bootstrap pip version. If that pip cannot perform the required dry-run/report/hash workflow, stop and record the tooling blocker rather than upgrading to an unspecified latest version.

## 8. Exact dependency-resolution and lock procedure

The direct intent file remains limited to Stage-A dependencies named in the original plan. Resolve against the accepted Stage-A interpreter using binary wheels only:

```bash
.venv-gate0-macos-stage-a/bin/python -m pip install \
  --dry-run \
  --ignore-installed \
  --only-binary=:all: \
  --report "$STAGE_A_RESOLVE_REPORT" \
  -r requirements/gate0-macos-stage-a.in
```

If resolution selects any source distribution or lacks a binary-compatible artifact, stop `BLOCKED_ARM64_WHEEL_CLOSURE`.

Generate `requirements/gate0-macos-stage-a.lock` deterministically from the pip JSON report: one normalized package name per resolved distribution, exact `==version`, and at least the SHA-256 hash for the artifact selected by the resolver. Sort entries by normalized package name. The lock generator may be a run-scoped script/one-shot Python command but must be persisted in the lane memo or receipt sufficiently to reproduce the lock; do not leave “write the lock appropriately” as an implementation decision.

Then download exactly the frozen lock artifacts and install only from the wheelhouse:

```bash
.venv-gate0-macos-stage-a/bin/python -m pip download \
  --only-binary=:all: \
  --no-deps \
  --require-hashes \
  --dest "$STAGE_A_WHEELHOUSE" \
  -r requirements/gate0-macos-stage-a.lock

.venv-gate0-macos-stage-a/bin/python -m pip install \
  --no-index \
  --find-links "$STAGE_A_WHEELHOUSE" \
  --no-deps \
  --require-hashes \
  -r requirements/gate0-macos-stage-a.lock

.venv-gate0-macos-stage-a/bin/python -m pip check
```

Record exact distribution versions, filenames, wheel hashes, architecture/platform tags, source/index provenance and dependency-license metadata in `docs/gate0/macos-stage-a-runtime-receipt.md`. Do not commit wheels or the venv.

## 9. FFmpeg/ffprobe tooling and adapter correction

Runtime lane first resolves existing native tools. If valid absolute arm64/native paths already exist, use them and record provenance.

If FFmpeg/ffprobe are absent and `/opt/homebrew/bin/brew` is already installed, the bounded allowed install is:

```bash
HOMEBREW_NO_AUTO_UPDATE=1 /opt/homebrew/bin/brew install ffmpeg
```

Do not install Homebrew itself, run a general update/upgrade, or modify unrelated packages. If no valid existing tools and no already-installed Homebrew are available, stop `BLOCKED_NATIVE_FFMPEG_TOOLING`.

The FFmpeg lane consumes absolute measured paths from the runtime receipt. For ffprobe, `RevisionRef.selected_stream_index` is an **absolute stream index**. Therefore the selected-stream argv must use the absolute numeric specifier, not `v:N`:

```python
[
    str(ffprobe_path),
    "-v", "error",
    "-select_streams", str(stream_index),
    "-show_streams",
    "-show_frames",
    "-show_entries",
    "stream=index,codec_type,time_base:frame=stream_index,best_effort_timestamp,pts,pkt_dts,pict_type",
    "-of", "json",
    source.locator,
]
```

All subprocesses use argv arrays with `shell=False`. The parser must validate that the selected stream metadata exists, is video, and provides a valid rational `time_base`; missing/ambiguous PTS evidence fails closed. Frame identity remains source PTS/timebase/presentation evidence, never FPS multiplication.

## 10. Frozen model-bundle validation and SigLIP adapter correction

Before any real model load, verify the historical model root exists exactly at:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Do not crawl parent directories. Verify the eight acquired repository files against the acquisition manifest at frozen planning/acquisition anchor `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`:

| File | Expected SHA-256 |
|---|---|
| `README.md` | `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3` |
| `config.json` | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` |
| `model.safetensors` | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` |
| `preprocessor_config.json` | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` |
| `special_tokens_map.json` | `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` |
| `spiece.model` | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` |
| `tokenizer.json` | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` |
| `tokenizer_config.json` | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` |

If any file is absent or mismatched, stop `BLOCKED_FROZEN_MODEL_ASSET_IDENTITY`; do not download or repair the bundle.

The real adapter must lazy-import heavyweight `torch`/`transformers` dependencies so fake/unit tests can still run under the light historical environment. The real loader must use the absolute local path, `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True` where the selected Transformers API supports it, explicit CPU device, `.eval()`, and `torch.inference_mode()` for embedding. It must never pass the Hugging Face model ID to `from_pretrained` during Stage A.

Define identity evidence consistently:

- `processor_digest`: SHA-256 of canonical sorted JSON mapping each processor/tokenizer asset filename above (except `README.md`, `config.json`, and `model.safetensors`) to its measured SHA-256;
- `preprocessing_digest`: SHA-256 of canonical JSON bytes parsed from the frozen `preprocessor_config.json`;
- representation dimension: measured from real image/text vectors and compared with the frozen config expectation; the receipt must record the observed value rather than substituting the expected value.

Return raw finite vectors through the existing `EmbeddingResult`; scientific normalization/pooling remains in the existing core.

## 11. Synthetic fixture boundary correction

Stage A must create one dedicated run-scoped synthetic fixture root; it must not scan arbitrary media roots. The harness CLI must additionally require:

`--synthetic-root`

and require `--synthetic-media` to resolve beneath that root. Directory crawling is prohibited.

The fixture-generation command and exact expected stream/time-base/PTS evidence must be persisted in test metadata or the run ledger. Only deterministic synthetic colors/shapes/test sources are permitted. Protected/archive paths are prohibited.

## 12. Clean-process repeatability correction

One Stage-A harness invocation is one process and one receipt. Do not use two iterations within one Python process to satisfy the clean-process requirement.

After all interfaces/runtime dependencies are integrated, the controller runs the complete harness in **two separate OS processes** with identical frozen inputs/configuration, producing two distinct receipts, e.g. `repeat-1.json` and `repeat-2.json` in one run-scoped evidence directory.

Implement and unit-test a pure comparison helper in the harness module:

```python
def compare_stage_a_receipts(first: Mapping[str, object], second: Mapping[str, object]) -> tuple[bool, str | None]: ...
```

It must compare at least model/processor/preprocessing identities, runtime/lock identities, FFmpeg identities, synthetic-input identity, observed image/text vector digests/dimension, and PTS/time-base fixture evidence. Runtime/RSS/timing values are observations and may differ; they are not repeatability identity.

Any identity-bearing difference yields `NEEDS_WORK` with the first differing field. Do not hide nondeterminism by averaging or tolerance unless the approved scientific contract already defines that field as non-identity.

## 13. Resource measurement correction

For each harness process record:

- wall duration using `time.perf_counter()`;
- Python-process `ru_maxrss` using `resource.getrusage(resource.RUSAGE_SELF)`;
- completed child-process `ru_maxrss` using `resource.getrusage(resource.RUSAGE_CHILDREN)` after FFmpeg/ffprobe children exit;
- host installed memory via `sysctl hw.memsize`;
- `vm_stat` snapshot before and after;
- `sysctl vm.swapusage` before and after.

Record exact methods and units. Do not sum separate process/child maxima and call them a simultaneous combined peak. If the run cannot establish a true combined peak, record combined peak as `NOT_OBSERVED`.

`psutil` may be used only as an additional sampled observation; import it lazily in the measurement path so light fake tests do not require the Stage-A environment.

## 14. Offline-control evidence correction

Stage A must set a controlled Hugging Face cache root and strip proxy/provider credential variables from the child/model environment before real loading. Record the exact allow/deny environment policy without recording secret values.

The receipt may assert only observed facts such as:

- `hf_hub_offline=true`;
- `transformers_offline=true`;
- `local_files_only=true`;
- `trust_remote_code=false`;
- `model_path_is_local=true`;
- `provider_fallback_invoked=false` when supported by executed code/log evidence;
- `os_enforced_network_denial=NOT_OBSERVED`.

Do not claim `provider_sdk_present=false` unless that property is actually measured, and never claim `zero_egress=true` from Stage-A evidence.

## 15. Dynamic path resolution — no persisted placeholders

The angle-bracket commands in the original plan are examples only and are superseded for execution. Before any dependent command, the controller must resolve measured paths into shell variables and fail if absent:

```bash
MODEL_ROOT='/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed'
: "${MODEL_ROOT:?}"
: "${STAGE_A_FFMPEG:?runtime lane must publish absolute STAGE_A_FFMPEG}"
: "${STAGE_A_FFPROBE:?runtime lane must publish absolute STAGE_A_FFPROBE}"
: "${STAGE_A_SYNTHETIC_ROOT:?controller must publish absolute Stage-A synthetic root}"
STAGE_A_SYNTHETIC_MEDIA="$STAGE_A_SYNTHETIC_ROOT/stage-a-synthetic-vfr.mp4"
: "${STAGE_A_EVIDENCE_ROOT:?controller must publish absolute non-protected evidence root}"
```

No committed file, receipt, test invocation, or terminal report may contain unresolved angle-bracket command placeholders.

## 16. Exact verification commands

The integrated candidate must run the original plan's focused Stage-A tests under the frozen Stage-A environment and the historical full Gate-0 regression under `.venv-gate0` when that historical environment is available.

Platform-neutral existing verifier commands are:

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --config --digests --schemas --artifact-count 13

PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --repeatability --repeat-comparison-closure --synthetic-only \
  --secrets --redaction --prohibited-artifacts --no-provider
```

`--deny-network` remains a Linux/bwrap static regression check and must not be presented as Stage-A macOS no-egress evidence. If historical `.venv-gate0` is unavailable, record the exact unavailable baseline rather than substituting another interpreter and claiming parity.

Before push, also run `git diff --check`, the repository workspace verifier/secret audit applicable to an implementation branch, and a changed-path check proving preservation refs/history were not modified.

## 17. Review/certification correction

Every candidate-writing lane follows RED → GREEN → REFACTOR with the exact failing and passing command/results recorded in its memo. Unexpected failures trigger `superpowers:systematic-debugging` before a fix proposal.

After Wave-1 integration, review each accepted candidate through `superpowers:requesting-code-review`. Apply justified feedback through `superpowers:receiving-code-review`; never widen scope merely to satisfy a review comment.

After the real two-process Stage-A smoke and one integrated remediation pass, freeze one immutable candidate SHA and dispatch **three independent Luna Medium certifier lanes in parallel** from that same SHA:

1. **authority/safety certifier** — protected-media exclusion, frozen model identity, CPU-only/no-MPS, no provider/cloud fallback, Stage-B exclusion, preservation integrity;
2. **interfaces/scientific certifier** — adapter/type consistency, TDD evidence, existing scientific-core regression, PTS/time-base correctness, no FPS-derived frame identity;
3. **runtime/evidence certifier** — exact runtime/tool/dependency closure, clean-process repeatability, resource-measurement semantics, receipt/audit completeness and `NOT_OBSERVED` discipline.

The controller unions findings once. If blockers exist, perform at most one bounded remediation plus one recertification generation unless the user separately authorizes more. Do not enter an unbounded review loop.

## 18. Preservation gate before child dispatch and before closeout

Verify both preservation branch tips, all four tag dereferences, and both manifest blobs at start and again before final push:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- both main-anchor tags dereference to `805e1e555185c3bde97e7a2cfe2b8efd31718465`;
- both planning-anchor tags dereference to `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`;
- Linux manifest blob `7780261426986991ff4295abf3e1e3db14be179d`;
- macOS baseline manifest blob `dbb4a2e80435c485dab15ca97a49176a7ee18e05`.

Any movement/mismatch is a hard blocker. Do not repair preservation refs.

## 19. Worktree/branch pre-existence rule

Before `git worktree add -b`, inspect existing worktrees and branch refs. If `implementation/macos-stage-a-20260913` or its intended worktree already exists, do not delete/reset/recreate it automatically. Resume only if its base/state is attributable to this authorized Stage-A task and safe; otherwise stop with an exact worktree/branch conflict blocker.

The same rule applies to lane branches/worktrees. No `git clean`, hard reset, destructive worktree removal, or branch destruction is authorized to make the plan fit local state.

## 20. Stage-A closeout semantics

The implementation branch produces exactly one terminal disposition:

- `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`;
- `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_NEEDS_WORK`;
- `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`.

A PASS still means only native synthetic CPU feasibility. It does not authorize Stage B, protected/scored Gate-0, Issue #17, MPS, or Gate promotion.

The final report must distinguish:

- substantive `CERTIFIED_CANDIDATE_SHA` on which final tests/smoke/certification ran;
- later `CLOSEOUT_HEAD_SHA`, if documentation bookkeeping follows certification;
- `REMOTE_DURABILITY` based on a fresh post-push fetch/compare.

Push only `implementation/macos-stage-a-20260913` using a normal fast-forward-safe non-force push. Do not push or modify canonical `main` in Stage-A execution.

After Stage-A closeout, STOP. Stage-B planning/execution may begin only after independent reconciliation of Stage-A evidence and separate user authorization.
