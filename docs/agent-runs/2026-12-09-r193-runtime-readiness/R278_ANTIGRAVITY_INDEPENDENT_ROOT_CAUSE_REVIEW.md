# R278 Independent Root-Cause Investigation Review

- **Investigation Date:** 2026-12-12
- **Investigator:** Antigravity (Independent Review)
- **Target Execution Branch:** `codex/vip07-r277-personal-local-readiness-20261212`
- **Verified Base HEAD:** `4c1b52cf5c625ea0247261700bd04195124f2eaa` (local `codex/vip07-r277-personal-local-readiness-20261212`; note `origin/codex/vip07-r277-personal-local-readiness-20261212` was observed at `8340aefdb9e78de628ca8caf2c3cf8dc5b4aea0b`, 1 commit behind local)
- **Accepted Repair Candidate Verified as Ancestor:** `7a7115e12cb5f1c339e9c760d724e24d2a896ad5` (`fix(vip): preserve personal local search projection`)
- **Investigation Branch:** `antigravity/r278-independent-root-cause-review-20261212`
- **Scope:** Investigation only; no product source, existing tests, or historical receipts modified; no real S07 workload, real model construction, or dependency downloads executed.

---

## 1. Executive Findings

| ID | Classification | Finding |
|---|---|---|
| F1 | `CONFIRMED_BLOCKER` | `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` in `personal-local-run` originates exclusively from `_open_absolute_directory_nofollow(Path(args.artifact_root))` during pre-consent preview regeneration (`src/vip_fvs/cli.py:691-697` -> `src/vip_fvs/personal_local_video.py:1457-1479` -> `src/vip_fvs/ordinary_v2_build.py:1092-1109, 1031-1040, 909-928`). |
| F2 | `CONFIRMED_DEFECT` | The historical receipt `R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md` misattributes the failure to *"The missing output root"*. Source inspection and synthetic CLI reproduction prove `output_root` is never opened or validated before `AWAITING_ONE_TIME_CONFIRMATION`; creating `output_root` would not fix `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` and would violate the unused-destination invariant. |
| F3 | `CONFIRMED_DEFECT` | `R278_A07_SYNTHETIC_RELEASE_PREFLIGHT.py` omits `artifact_root` from its 15 `FIELDS` (`lines 15-21`) and performs only in-memory canonical JSON record-consistency checks—never executing `_open_absolute_directory_nofollow` or `preview_personal_local_video_workload`. Meanwhile, A09 only executed `personal-local-run --help`, which exits in `argparse` before `--artifact-root` is validated. |
| F4 | `NOT_ESTABLISHED` | The exact `--artifact-root` string passed in R278 attempt-002 resides in the restricted local dry-launch record (`55211264e6c38f5937aa19012bfe879d4c683657af1e1efdfd04f97462913432`) and is not in Git. However, because A09 successfully generated a fresh preview (`4d4947bd...`) and A10 reported prepared frames were revalidated right before dispatch, the strongest hypothesis is a binding error in the dry-launch arguments record (e.g., binding `--artifact-root` to the absent `output_root` or to a relative/symlinked path). |
| F5 | `POTENTIAL_RISK` | Existing CLI tests (`tests/vip_fvs/integration/test_personal_local_cli.py`) do not invoke the real package-module subprocess (`python -m vip_fvs.cli`) and do not test `personal-local-run` with missing, relative, or symlinked `--artifact-root` arguments. |
| F6 | `NON_BLOCKING` | `src/vip_fvs/cli.py:602, 616` defines `--artifact-root` with `required=True` and no `help=` text, increasing operator risk of confusing `--artifact-root` (existing prepared-input frames directory) with `output_root` (absent destination in `startup.json`). Also, `_open_absolute_directory_nofollow` collapses `ENOENT`, `ELOOP`, `ENOTDIR`, and `EACCES` into a single `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` code. Neither requires a product-code change to unblock R278. |

**Minimum Recommended Recovery:** **Alternative B** — (1) Local Controller inspects the restricted dry-launch record (`55211264...`) and binds `--artifact-root` to the canonical, symlink-free, absolute prepared-input directory while keeping `output_root` absent; and (2) extend the execution preflight procedure to include `artifact_root` and invoke existing production `preview_personal_local_video_workload(...)` (asserting `current_preview.sha256 == preview.sha256`) with zero model construction.

---

## 2. Priority A — Exact Failure Mechanism & Source Trace

### 2.1 Confirmed Production Call Chain (`CONFIRMED_BLOCKER`)

1. **CLI Dispatch & Error Formatting (`src/vip_fvs/cli.py:2675-2683`):**
   - `main()` dispatches `personal-local-run` to `_handle_personal_local_run(args)`.
   - Any `(OSError, TypeError, ValueError, RuntimeError)` raised before completion is caught and formatted as compact JSON on stdout:
     ```json
     {"command":"personal-local-run","error_code":"BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID","status":"ERROR"}
     ```
     followed by `\n` (102 bytes, SHA-256 `b4a379db6ea4059fd271137855b6a139bcd279a81fe0607862c6ef135c723d89`) and exits with code `1`.
   - This 102-byte payload and SHA-256 match `R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md` byte-for-byte.

2. **Pre-Consent Preview Regeneration (`src/vip_fvs/cli.py:665-704`):**
   - `_handle_personal_local_run(args)` loads `workload`, `startup`, `preview`, and `direct_modality_identity`.
   - **Before** emitting `AWAITING_ONE_TIME_CONFIRMATION` (line 704), it calls `preview_personal_local_video_workload(..., artifact_root=Path(args.artifact_root), ...)` (lines 691-697) to regenerate the preview and confirm its digest matches the pinned `--preview-sha256`.
   - `startup.output_root` is **never** opened, `stat`'d, or passed to `_open_absolute_directory_nofollow` in this path.

3. **Prepared-Input Reconstruction (`src/vip_fvs/personal_local_video.py:1457-1479` -> `src/vip_fvs/ordinary_v2_build.py:1092-1109`, `1031-1040`):**
   - `preview_personal_local_video_workload` calls `prepare_personal_local_video_inputs`, which calls `reconstruct_ordinary_v2_prepared_windows(verified, artifact_root=artifact_root)`.
   - `reconstruct_ordinary_v2_prepared_windows` calls `_open_absolute_directory_nofollow(artifact_root)` (line 1031) and catches `OSError` (lines 1039-1040), converting it to `OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")`.
   - *(Other call site check: `_read_pinned_build_file` at `src/vip_fvs/ordinary_v2_build.py:938` also calls `_open_absolute_directory_nofollow(path.parent)` and converts `OSError` to `BUILD_PINNED_FILE_UNAVAILABLE`, not `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID`, and is not invoked before consent in `_handle_personal_local_run`.)*

4. **Filesystem No-Follow Validator (`src/vip_fvs/ordinary_v2_build.py:909-928`):**
   `_open_absolute_directory_nofollow(path)` fails with `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` (directly or via `OSError` conversion at line 1040) under any of these conditions:
   - **Relative or root-only path:** `not path.is_absolute()` or `len(path.parts) < 2` (lines 910-911). *(Note: `str(path) != str(Path(path))` at line 910 is a no-op when `path` is already a `Path`.)*
   - **Traversal or empty segments:** Any path part in `("", ".", "..")` (lines 915-916).
   - **Component-by-component `os.open(part, O_RDONLY | O_DIRECTORY | O_NOFOLLOW, dir_fd=directory_fd)` (lines 917-920):**
     - `ENOENT`: missing directory or intermediate component (e.g., passing an absent `output_root` as `--artifact-root`).
     - `ELOOP`: any intermediate or final component is a symbolic link (on macOS, `/tmp` -> `/private/tmp`, `/var` -> `/private/var`, `/etc` -> `/private/etc`, or any symlinked workspace parent).
     - `ENOTDIR`: any component is a regular file or non-directory.
     - `EACCES` / `EPERM`: insufficient traverse/read permissions on any component.
   - **Final `fstat` directory check:** `not stat.S_ISDIR(os.fstat(directory_fd).st_mode)` (lines 923-924).

### 2.2 Refutation of Historical Receipt Attribution (`CONFIRMED_DEFECT`)

- `R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md` attributes the exit-1 failure to *"The missing output root"*.
- This attribution is **falsified** by both source analysis (`cli.py:665-704`, `personal_local_video.py:1457-1514`) and synthetic CLI reproduction (Section 4, Case 1): when `--artifact-root` is a valid, symlink-free, absolute prepared-input directory and `output_root` does **not** exist, `personal-local-run` cleanly passes preview regeneration and reaches `AWAITING_ONE_TIME_CONFIRMATION`.
- Creating `output_root` before launch would **not** resolve `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` and would violate the unused-destination requirement.

### 2.3 Competing Hypotheses for Historical Attempt-002 (`NOT_ESTABLISHED`)

Two historical facts narrow the candidate causes:
- `R278_A09_ATTEMPT_002_EXACT_READINESS_RECEIPT.md` records that A09 generated a **fresh preview** (`4d4947bd279525e6f2805938c300f9f0f59ec7e1580c51469801ac861d9e9520`), which in production (`preview_personal_local_video_workload`) necessarily passed `_open_absolute_directory_nofollow(artifact_root)` on a valid prepared-input directory.
- `R278_A10_ATTEMPT_002_TERMINAL_RECEIPT.md` states *"prepared frames... were revalidated"* immediately prior to dispatch.

Because the restricted local dry-launch arguments record (`55211264e6c38f5937aa19012bfe879d4c683657af1e1efdfd04f97462913432`) is not in Git, the exact historical value of `--artifact-root` is `NOT_ESTABLISHED`. Ranked hypotheses for the local Controller to verify:

1. **Input/output directory binding confusion (strongest hypothesis):** The dry-launch record bound `--artifact-root` to the absent `attempt-002/output/` directory instead of the existing prepared-input directory, triggering `ENOENT` in `_open_absolute_directory_nofollow`.
2. **macOS symlinked path prefix or symlinked parent (`ELOOP`):** `--artifact-root` used an un-canonicalized path traversing `/var/...`, `/tmp/...`, or a symlinked workspace parent, rejected by `O_NOFOLLOW`.
3. **Relative path or `..` segment:** `--artifact-root` was passed as a relative path or contained `..`, rejected at `ordinary_v2_build.py:910-916`.
4. **Directory moved/removed or permission-changed** between A09 preview generation and A10 launch (`ENOENT` / `EACCES`).

---

## 3. Priority B — Why Preflight Failed to Detect the Problem (`CONFIRMED_DEFECT`)

Inspection of `docs/agent-runs/2026-12-09-r193-runtime-readiness/R278_A07_SYNTHETIC_RELEASE_PREFLIGHT.py` and `R278_A09_ATTEMPT_002_EXACT_READINESS_RECEIPT.md` reveals three compounding gaps:

1. **`artifact_root` is omitted from preflight field checks:** `R278_A07_SYNTHETIC_RELEASE_PREFLIGHT.py:15-21` defines 15 `FIELDS` (`schema_id`, `workload_manifest_sha256`, `output_root`, etc.), none of which is `artifact_root`.
2. **Record-consistency only, no operational validation:** `preflight()` only compares canonical JSON dictionaries in memory across the release commitment, startup, preview, and dry-launch records. It never touches the filesystem, never calls `_open_absolute_directory_nofollow(Path(artifact_root))`, and never calls `preview_personal_local_video_workload(...)`.
3. **CLI readiness check was `--help` only:** `R278_A09_ATTEMPT_002_EXACT_READINESS_RECEIPT.md` only ran `personal-local-run --help`, which terminates inside `argparse` without parsing or validating `--artifact-root`.

### Smallest Reliable Preflight Correction
- Include `artifact_root` (explicitly distinct from `output_root`) in the preflight launch-argument validation.
- Reuse existing production `preview_personal_local_video_workload(...)` against the exact effective CLI arguments (`workload`, `artifact_root`, `startup`, `preview` inputs) and assert `current_preview.sha256 == preview.sha256`. This exercises `_open_absolute_directory_nofollow`, prepared-frame reconstruction, and digest pinning with **zero model construction**.

---

## 4. Priority C — Test Coverage & Synthetic Reproduction

### 4.1 Existing Test Suite Execution
Executed against `4c1b52cf5c625ea0247261700bd04195124f2eaa` using the local Python virtualenv (`PYTHONPATH=src:experiments`):

```bash
PYTHONPATH=src:experiments /Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/siglip2_alpha_campaign/.venv/bin/pytest -q \
  tests/vip_fvs/integration/test_personal_local_cli.py \
  tests/vip_fvs/integration/test_personal_local_workflow.py \
  tests/vip_fvs/unit/test_video_serving.py
```

- **Observed result:** `26 passed in 1.36s`.
- **Coverage assessment:** `test_personal_local_cli.py` covers in-process `main([...])` for `personal-local-preview`, `personal-local-run` cancellation before consent with valid `artifact_root` and absent `output_root` (lines 78-130), and mocked workflow success (lines 133-184).
- **Coverage gaps (`POTENTIAL_RISK`):** No test exercises (a) real `python -m vip_fvs.cli` subprocess invocation, (b) `personal-local-run` with missing/absent `--artifact-root` (e.g., passing `output_root`), (c) relative `--artifact-root`, or (d) symlinked intermediate directory components (macOS `/var` -> `/private/var` class).

### 4.2 Isolated Synthetic CLI Reproduction (Executed)
Using isolated temporary directories and synthetic fixtures from `_cli_fixture` (no real S07 workload, no real model, no downloads), `python -m vip_fvs.cli personal-local-run ...` was invoked as a real subprocess:

| Case | `--artifact-root` Input | Exit Code | Observed Output / Behavior |
|---|---|---|---|
| **Case 1** | Valid absolute symlink-free `artifact_root`; `output_root` **absent**; stdin `"n\n"` | `0` | Emitted `AWAITING_ONE_TIME_CONFIRMATION`, cancelled cleanly (`"status":"CANCELLED"`), `output_root` remained absent, 0 constructors. |
| **Case 2** | Absent `output_root` passed as `--artifact-root` (`ENOENT`) | `1` | 102-byte stdout `{"command":"personal-local-run","error_code":"BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID","status":"ERROR"}\n`, SHA-256 `b4a379db6ea4059fd271137855b6a139bcd279a81fe0607862c6ef135c723d89` (byte-for-byte match with A10 receipt). |
| **Case 3** | Relative path to valid `artifact_root` | `1` | Identical 102-byte stdout and SHA-256 `b4a379db...` before consent. |
| **Case 4** | Symlinked intermediate directory to valid `artifact_root` (`ELOOP`) | `1` | Identical 102-byte stdout and SHA-256 `b4a379db...` before consent. |

---

## 5. Priority D — Minimum Recovery Recommendation & Rejected Alternatives

| Alternative | Assessment | Disposition |
|---|---|---|
| **A. Correct launch arguments only** | Necessary if `55211264...` bound `--artifact-root` incorrectly, but **insufficient alone** because preflight remains blind to `--artifact-root` validity and symlink/path errors. | **REJECTED (incomplete)** |
| **B. Correct launch arguments + extend execution preflight with production `preview_personal_local_video_workload`** | **Smallest sufficient solution.** Fixes the immediate binding (if confirmed in `55211264...`) and closes the preflight gap by reusing existing production validation with zero model construction. | **RECOMMENDED** |
| **C. Product-code change** | `_open_absolute_directory_nofollow` is enforcing intended security/custody semantics. No other material product-code blocker was found on `4c1b52cf`. *(Optional non-blocking UX improvement for later: add `help=` text to `--artifact-root` in `cli.py:602, 616`.)* | **REJECTED for R278 unblock** |

---

## 6. Required Acceptance Tests (for Future Implementation)

1. Real subprocess `python -m vip_fvs.cli personal-local-run` with valid symlink-free absolute `--artifact-root` and **absent** `output_root`, declining consent (`"n\n"`), asserting exit `0`, `AWAITING_ONE_TIME_CONFIRMATION` present, `"status":"CANCELLED"`, and `output_root` still absent.
2. Real subprocess `personal-local-run` with absent directory (e.g., `output_root`) passed as `--artifact-root`, asserting exit `1`, `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID`, and `AWAITING_ONE_TIME_CONFIRMATION` absent.
3. Real subprocess `personal-local-run` with relative `--artifact-root` and with a symlinked intermediate directory component, asserting exit `1` and `BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID` before consent.
4. Preflight test asserting that `preflight()` rejects a dry-launch record whose `--artifact-root` is missing, relative, symlinked, or fails `preview_personal_local_video_workload` digest pinning.

---

## 7. Remaining Unknowns & Missing Local Evidence

1. **Exact `--artifact-root` argument in R278 attempt-002 (`NOT_ESTABLISHED`):** Held in the restricted local dry-launch arguments record (`55211264e6c38f5937aa19012bfe879d4c683657af1e1efdfd04f97462913432`). The local Controller must inspect this record to confirm which of Hypotheses 1–4 occurred before re-launching.
2. **Remote branch lag on `origin/codex/vip07-r277-personal-local-readiness-20261212`:** Local `codex/vip07-r277-personal-local-readiness-20261212` (`4c1b52cf`) is 1 commit ahead of `origin/codex/vip07-r277-personal-local-readiness-20261212` (`8340aefd`). The Draft PR from `antigravity/r278-independent-root-cause-review-20261212` targets `codex/vip07-r277-personal-local-readiness-20261212` as requested.
