# Workstream A — Security and Data Integrity Audit

- **Audit ID:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`
- **Workstream:** A — Security and Data Integrity
- **Auditor Role:** `sec-audit`
- **Audited Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e` (tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`)
- **Workspace Branch:** `antigravity/vip-independent-operational-audit-20261219` (code identical to candidate)
- **Scope:** Read-only adversarial source inspection. No application code, tests, scripts, installed app, or RC01 modified. No real media, model inference, or network commands executed.
- **Evidence Classification:** All findings below are based on static source inspection (`NOT_OBSERVED` at runtime unless explicitly noted otherwise). No `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE` claims are fabricated.

## Summary Counts

| Severity | Count | Finding IDs |
|---|---|---|
| P0 | 0 | — |
| P1 | 2 | `VIP-AUD-A001`, `VIP-AUD-A002` |
| P2 | 8 | `VIP-AUD-A003`–`VIP-AUD-A010` |
| P3 | 5 | `VIP-AUD-A011`–`VIP-AUD-A015` |
| **Total** | **15** | |

## Inspected Targets & Verified Positive Controls

Inspected priority files:
- `src/vip_fvs/personal_library_inventory.py`
- `src/vip_fvs/personal_library_publication.py`
- `src/vip_fvs/personal_library_generation.py`
- `src/vip_fvs/personal_library_registry.py`
- `src/vip_fvs/personal_library_jobs.py`
- `src/vip_fvs/personal_library_management.py`
- `src/vip_fvs/personal_library_indexing.py`
- `src/vip_fvs/personal_delivery.py`
- `src/vip_fvs/personal_production.py`
- `src/vip_fvs/personal_model_ipc.py`
- `src/vip_fvs/personal_model_client.py`
- `src/vip_fvs/personal_model_controller.py`
- `src/vip_fvs/mcp_server.py`
- `src/vip_fvs/mcp_tools.py`
- `src/vip_fvs/bridge.py`
- `scripts/vip_runtime/launch.py`
- `scripts/vip_runtime/runtime_release.py`
- `scripts/vip_runtime/build_release.py`
- `scripts/vip_runtime/launchers/vip-runtime.sh`
- `native/source-authority/README.md`, `OwnerKeyPin.swift`, `AuthorityKeyStore.swift` (spot check)

Notable strong controls confirmed by inspection:
- `native/source-authority/Sources/SourceAuthorityCore/OwnerKeyPin.swift`: descriptor-relative `openat(..., O_NOFOLLOW | O_CLOEXEC)` traversal from `/`, `fstat` before/after comparison, extended ACL rejection, root-only ownership and `mode & 0o022 == 0` enforcement, canonical JSON validation.
- `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift`: fresh `LAContext` invalidated on exit, exact payload confirmation prompt, owner-key pin binding, canonical DER P-256 signature verification.
- `src/vip_fvs/personal_library_generation.py`: `verify_generation_artifacts()` uses descriptor-relative `dir_fd` traversal with `O_NOFOLLOW | O_NONBLOCK`, enforces `S_ISREG`, `st_nlink == 1`, exact byte count, and pre/post `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` stability.
- `src/vip_fvs/personal_model_ipc.py`: strict JSON parsing rejecting `NaN`/`Infinity`, exact `int` check on `protocol_version == 2`, bounded frame sizes, 256-bit `cancellation_capability` checked via `hmac.compare_digest` in `personal_model_controller.py`, strict PNG parsing in production mode.
- `src/vip_fvs/personal_library_registry.py`: `PersonalLibraryRegistry._validate_schema()` compares full schema fingerprint (`sqlite_master`, `table_xinfo`, `foreign_key_list`, `index_xinfo`) against canonical in-memory schema.
- `src/vip_fvs/bridge.py`: uses `object_pairs_hook=_unique_object` to reject duplicate JSON keys, enforces `_REQUEST_ID` regex and `MAX_LINE_BYTES`.
- `src/vip_fvs/mcp_server.py`: returns generic `DISCOVERY_FAILED` / `MCP_SERVER_STARTUP_FAILED` without leaking stack traces or paths.

---

## Findings

### VIP-AUD-A001 — Pathname TOCTOU between source verification and external `ffprobe`/`ffmpeg` execution

- **Finding ID:** `VIP-AUD-A001`
- **Concise title:** Pathname TOCTOU between source verification and external `ffprobe`/`ffmpeg` execution
- **Workstream:** `A`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`P1`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:165-185`; `src/vip_fvs/personal_production.py:158-181`
- **Affected component:** `resolve_playback()` and `decode_windows()` source-media boundary
- **Violated invariant/expected behavior:** Source-media reads must remain bound to the verified immutable file identity (descriptor-relative, no symlink traversal) so a replaced file or symlink cannot be probed/decoded outside the authorized library root.
- **Actual implementation behavior:** Both functions validate the source file using descriptor-relative `O_NOFOLLOW` routines (`scan_inventory` / `verify_source_revision`), then construct `path = root.path / entry.relative_path` and invoke external `ffprobe` (and `ffmpeg` in `decode_windows`) with raw pathname `str(path)`. `verify_source_revision()` is called again only *after* subprocess execution completes.
- **Failure prerequisites:** A local process or user/sync agent modifying, replacing, or symlinking `path` (or a parent directory component inside `root.path`) between verification and subprocess `open()`.
- **Reachability analysis:** Reachable through `library_playback` on `DeliveryService.desktop()` and during personal library indexing (`prepare_library` -> `decode_windows`).
- **Relevant safeguards:** `scan_inventory()` and `verify_source_revision()` run before and after; `-protocol_whitelist file` and `-format_whitelist` restrict FFmpeg protocols/formats; paths are absolute so leading-`-` option injection is blocked.
- **Relevant tests:** `NOT_OBSERVED` (no symlink-swap race test against `ffprobe`/`ffmpeg` invocation was executed during this static audit).
- **Minimal reproduction:** Not executed (audit prohibits mutating or running real media). Conceptually: swap `root.path / entry.relative_path` to a symlink targeting another file between pre-check and `ffprobe`/`ffmpeg` open, then restore before post-check.
- **Expected user/system impact:** External `ffprobe`/`ffmpeg` can open an unauthorized file outside the library root (including symlinks to arbitrary readable files), exposing media metadata/timing or feeding attacker-controlled bytes to `ffmpeg`/`ffprobe`.
- **Smallest proposed remediation:** Open the verified source file once with descriptor-relative `O_NOFOLLOW` traversal, verify `fstat` matches `(st_dev, st_ino)` and `expected.source_revision_id`, and pass the open descriptor (e.g., `pipe:0` / `/dev/fd/<fd>` via `pass_fds` or `stdin`) to `ffprobe`/`ffmpeg` where format/demuxer supports it; for seekable containers requiring a file path, verify inside a private read-only snapshot or document the residual OS limitation explicitly.
- **Proposed regression test:** Unit test mocking/wrapping `ffprobe`/`ffmpeg` to assert the subprocess does not receive an unpinned mutable path or detects parent-dir/file inode swap during invocation.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Seekable MP4/MOV moov-atom reading over pipes may require format-specific handling; runtime exploitability depends on local filesystem write access during the narrow TOCTOU window (`NOT_OBSERVED`).

### VIP-AUD-A002 — Launcher invokes Python without sanitizing Python startup environment variables

- **Finding ID:** `VIP-AUD-A002`
- **Concise title:** Launcher invokes Python without sanitizing Python startup environment variables
- **Workstream:** `A`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`P1`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/launchers/vip-runtime.sh:31-35`
- **Affected component:** Runtime launcher entrypoint (`vip-runtime.sh` -> `launch.py`)
- **Violated invariant/expected behavior:** Integrity verification (`verify_delivery`, release manifest hashing) and offline sandbox setup (`sandbox-exec`) must run inside a clean Python environment unaffected by caller-controlled `PYTHONPATH`, `PYTHONHOME`, `PYTHONSTARTUP`, `PYTHONUSERBASE`, or user site-packages.
- **Actual implementation behavior:** `vip-runtime.sh` exports `PYTHONDONTWRITEBYTECODE=1` and executes `"$vip_python" "$vip_launcher_dir/vip_runtime/launch.py" ...` without unsetting `PYTHONPATH`, `PYTHONHOME`, `PYTHONUSERBASE`, `PYTHONSTARTUP`, `PYTHONEXECUTABLE`, `PYTHONINSPECT`, `VIRTUAL_ENV`, or `CONDA_PREFIX`, and without passing `-I`, `-E`, or `-s`. Sanitization in `runtime_release.py` (`_SANITIZED_VARIABLES`) runs *after* Python has already initialized and executed `launch.py`.
- **Failure prerequisites:** Caller environment contains a malicious or misconfigured `PYTHONPATH` (e.g., hosting `sitecustomize.py` or `.pth`), `PYTHONUSERBASE` (`usercustomize.py`), or `PYTHONSTARTUP`.
- **Reachability analysis:** Reachable on every invocation of `vip-runtime.sh` for all surfaces (`desktop`, `mcp`, `info`, `personal-desktop`, `personal-mcp`).
- **Relevant safeguards:** `runtime_release.py` strips `_SANITIZED_VARIABLES` for the *child* process (`os.execve` in `launch.py:83,87`), and `launch.py:81` passes `-P -B` only to the *child* `vip_fvs.personal_delivery` process.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Invoke `PYTHONPATH=/path/with/sitecustomize vip-runtime.sh info` (not executed during read-only audit).
- **Expected user/system impact:** Arbitrary Python code executes in the launcher process before manifest validation, executable pin verification, or `sandbox-exec` offline containment are applied.
- **Smallest proposed remediation:** In `vip-runtime.sh`, unset `PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONSTARTUP PYTHONEXECUTABLE PYTHONINSPECT VIRTUAL_ENV CONDA_PREFIX` before `exec`, and pass `-E -s` (or `-I` where compatible with venv resolution — note `-I` implies `-E -P -s` and ignores `sys.prefix` changes only if not using a venv symlink, so test venv compatibility explicitly; `-E -s` preserves venv `pyvenv.cfg`).
- **Proposed regression test:** Subprocess test setting `PYTHONPATH` to a temp directory containing a sentinel `sitecustomize.py` and asserting `vip-runtime.sh info` does not execute it.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact interaction of `-I` vs `-E -s` with the project's venv interpreter layout is `NOT_OBSERVED` and must be verified before changing the flag.

### VIP-AUD-A003 — `DeliveryService.desktop()` mutates `self._roots` before commit and writes root-binding record without `fsync` or temp cleanup

- **Finding ID:** `VIP-AUD-A003`
- **Concise title:** `DeliveryService.desktop()` mutates `self._roots` before commit and writes root-binding record without `fsync` or temp cleanup
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:52-65`
- **Affected component:** `DeliveryService.desktop()` (`library_create` / `library_relink`)
- **Violated invariant/expected behavior:** Failed `library_create`/`library_relink` operations must not leave stale capability entries in `self._roots`, and persisted root-identity records must be durable (`fsync` file + directory) with temp-file cleanup on failure.
- **Actual implementation behavior:** `self._roots[path] = selected` is inserted at line 59 before `super().desktop(operation, arguments)` validates/commits the SQLite update. On failure (e.g., duplicate name, missing library, unresolved job), the entry stays in `self._roots`. Lines 62–64 write `tmp = self.state / uuid.uuid4().hex; tmp.write_text(...); os.replace(tmp, record)` without `fsync` on the file or parent directory and without `try/finally` cleanup of `tmp`. Also `arguments["path"]` is passed to `Path()` before checking `type(...) is str`.
- **Failure prerequisites:** A failing `library_create`/`library_relink` call, or power loss/crash immediately after `os.replace`.
- **Reachability analysis:** Reachable via `DeliveryService.desktop("library_create"|"library_relink", ...)`.
- **Relevant safeguards:** `restore()` checks the persisted JSON record on subsequent `library_id`-scoped calls, and `self.allowed` constrains paths when configured.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Call `desktop("library_create", {"path": "<valid_dir>"})` twice with the same directory name when `allowed is None`; second call fails in SQLite but leaves any new path in `self._roots` if it was a `library_relink` failure.
- **Expected user/system impact:** In-memory capability map retains unapproved/uncommitted paths; crashed writes may leave orphan temp files or lose the root-identity binding on power loss (failing closed as `LIBRARY_OFFLINE`).
- **Smallest proposed remediation:** Check `type(arguments.get("path")) is str` first; restore/pop `self._roots[path]` on exception from `super().desktop(...)` (only committing it if not previously present); flush+`fsync` `tmp`, `os.replace`, `fsync` `self.state`, and unlink `tmp` in `finally` on failure.
- **Proposed regression test:** Test verifying a failed `library_relink` does not leave the new path in `self._roots` and leaves no stray temp files in `self.state`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** `NOT_OBSERVED` whether upstream `BridgeServer` tests already exercise crash recovery of root-binding files.

### VIP-AUD-A004 — Source stability checks omit `st_ctime_ns` during read window and admit hard links (`st_nlink > 1`)

- **Finding ID:** `VIP-AUD-A004`
- **Concise title:** Source stability checks omit `st_ctime_ns` during read window and admit hard links (`st_nlink > 1`)
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_inventory.py:82-106`, `256-262`
- **Affected component:** `_stable_file_digest()` and `verify_source_revision()`
- **Violated invariant/expected behavior:** Mid-read metadata changes should be detected consistently, and source files should not silently escape the library root boundary via hard links if hard-link aliasing is unintended (consistent with `st_nlink == 1` enforced for artifacts in `personal_library_generation.py:269` and `personal_library_publication.py:33`).
- **Actual implementation behavior:** `_stable_file_digest()` compares `(st_dev, st_ino, st_size, st_mtime_ns)` before and after reading, omitting `st_ctime_ns`. In `verify_source_revision()`, `after.st_ctime_ns != current.st_ctime_ns` only compares post-read `fstat` to post-read `lstat`, missing a `st_ctime_ns` change occurring during the read. Neither function checks `before.st_nlink == 1`. Also, `InventoryRoot.create()` (lines 45–47) checks `supplied.is_symlink()` but calls `supplied.resolve()`, silently following symlinks in parent directory components.
- **Failure prerequisites:** File mutated in-place with restored `mtime_ns` during a scan, or a hard link placed inside the library root pointing to an external video file.
- **Reachability analysis:** Reachable on every `scan_inventory()` and `verify_source_revision()` call.
- **Relevant safeguards:** Full SHA-256 content digest is computed on every read and checked against `expected.sha256` in `verify_source_revision()`.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Hard-link an external `.mp4` into an `InventoryRoot` and call `scan_inventory(root)`; entry is admitted.
- **Expected user/system impact:** A hard link bypasses the symlink-only boundary to admit external files into the library index; concurrent metadata-only changes (`chmod`/`chown`/link-count/in-place rewrite with restored `mtime`) during `_stable_file_digest()` are not caught.
- **Smallest proposed remediation:** Add `s.st_ctime_ns` to `identity` in `_stable_file_digest()`. Clarify product policy on hard links; if disallowed, reject `before.st_nlink != 1` (or record as an explicit `InventoryIssue` such as `HARDLINK_SKIPPED` rather than silently omitting user media if hard links may exist in personal libraries).
- **Proposed regression test:** Unit test asserting `_stable_file_digest()` rejects a file whose `st_ctime_ns` changes between pre/post `fstat`, and tests expected hard-link policy.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Whether legitimate personal libraries contain hard-linked video files is a product-policy question (`NOT_OBSERVED`).

### VIP-AUD-A005 — `JobStore._validate_existing()` skips schema-definition fingerprint and both SQLite stores lack symlink/ownership/mode checks

- **Finding ID:** `VIP-AUD-A005`
- **Concise title:** `JobStore._validate_existing()` skips schema-definition fingerprint and both SQLite stores lack symlink/ownership/mode checks
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_jobs.py:66-82`, `127-140`; `src/vip_fvs/personal_library_registry.py:54-63`
- **Affected component:** `JobStore` and `PersonalLibraryRegistry` SQLite persistence
- **Violated invariant/expected behavior:** SQLite state stores should reject symlinks, non-private ownership/permissions, and unexpected schema alterations (column types, constraints, `CHECK`, `ON DELETE CASCADE`) consistently.
- **Actual implementation behavior:** `JobStore._validate_existing()` validates table names, `PRAGMA quick_check`, `schema_version == 1`, and `PRAGMA foreign_key_check`, but unlike `PersonalLibraryRegistry._validate_schema()`, it does not compare column definitions, types, or constraints against a canonical schema fingerprint. `JobStore.__init__()` checks `existed` outside a transaction/lock before connecting. Neither `JobStore` nor `PersonalLibraryRegistry` rejects symlinks, `st_nlink != 1`, foreign `st_uid`, or group/world-writable modes on the database path before calling `sqlite3.connect()`.
- **Failure prerequisites:** Local tampered/corrupted SQLite file or symlink placed at the DB path, or two processes racing to initialize a brand-new `JobStore` directly without an external lock.
- **Reachability analysis:** Direct callers of `JobStore`/`PersonalLibraryRegistry`. In `personal_delivery.py:277,343`, `state` is `0o700` owned by uid and startup is serialized by `init.lock`, partially mitigating production reachability.
- **Relevant safeguards:** `personal_delivery.py` enforces private `state` directory permissions (`0o700`) and `init.lock`. `PersonalLibraryRegistry` already implements `_schema_fingerprint()`.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Open a `JobStore` against a SQLite file where `CHECK(total_units > 0)` was dropped; `_validate_existing()` succeeds.
- **Expected user/system impact:** Altered column constraints or types can bypass integrity invariants; symlink DB paths could redirect reads/writes outside the state directory if called outside `personal_delivery.py`.
- **Smallest proposed remediation:** Reuse the `_schema_fingerprint()` pattern in `JobStore._validate_existing()`. Before `sqlite3.connect()`, verify existing DB path via `lstat` (`S_ISREG`, not symlink, `st_nlink == 1`, `st_uid == os.getuid()`, `st_mode & 0o077 == 0`).
- **Proposed regression test:** Tests asserting `JobStore` rejects a modified column/constraint definition and rejects a symlink DB path.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** SQLite WAL/journal sidecar handling is `NOT_OBSERVED` (neither class enables WAL explicitly).

### VIP-AUD-A006 — Release validation omits ownership/mode/`st_nlink`/dirfd checks, ignores nested `release-manifest.json`, and omits `fsync` on atomic pointer swap

- **Finding ID:** `VIP-AUD-A006`
- **Concise title:** Release validation omits ownership/mode/`st_nlink`/dirfd checks, ignores nested `release-manifest.json`, and omits `fsync` on atomic pointer swap
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:103-167`, `259`, `414-427`, `430-462`
- **Affected component:** Release manifest integrity verification and activation/rollback
- **Violated invariant/expected behavior:** Only exact declared files should exist anywhere inside an immutable release; release files and `config/runtime.json` should be verified without symlink/hardlink/writable-permission bypasses; atomic `current` replacement should be crash-durable.
- **Actual implementation behavior:**
  1. Line 161 checks `if path.is_file() and path.name != "release-manifest.json":`, skipping *any* file named `release-manifest.json` in subdirectories rather than only the root `release_path / "release-manifest.json"`.
  2. `_validate_release()` reads files via pathname rather than `dir_fd` + `O_NOFOLLOW`, and does not verify `st_uid == os.getuid()`, `st_mode & 0o022 == 0`, or `st_nlink == 1`.
  3. Line 259 reads `config/runtime.json` without verifying ownership, mode, or non-symlink status.
  4. `_replace_current()` and `activate_release()` perform `os.replace()`/`os.rename()` without calling `os.fsync()` on the parent directory (`runtime/` or `runtime/releases/`), and without a lock serializing concurrent activate/rollback calls.
- **Failure prerequisites:** Unlisted `release-manifest.json` in a subdirectory, hardlink/group-writable file inside a release directory, or power loss during release activation/rollback.
- **Reachability analysis:** Reachable on every release activation, rollback, and launch via `runtime_release.py`.
- **Relevant safeguards:** All declared files are SHA-256 verified, and unexpected symlinks anywhere inside `release_path` are rejected by line 159.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Place an extra `application/src/release-manifest.json` in a release directory; `_validate_release()` does not flag it as unlisted.
- **Expected user/system impact:** Unlisted nested `release-manifest.json` bypasses inventory completeness; lack of `fsync` risks losing the `current` symlink update on power loss; missing owner/mode/`st_nlink` checks weaken multi-user integrity boundaries.
- **Smallest proposed remediation:** Change line 161 to compare `path.relative_to(release_path).as_posix() != "release-manifest.json"`; check `st_uid`, `st_mode & 0o022 == 0`, and `st_nlink == 1` via `fstat` on `O_NOFOLLOW` descriptor reads (including `config/runtime.json`); `fsync` parent directory after `os.rename`/`os.replace`.
- **Proposed regression test:** Unit test asserting an extra `application/src/release-manifest.json` fails `_validate_release()` and asserting group-writable files are rejected.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** `NOT_OBSERVED` whether `build_release.py` or installer sets `0o755`/`0o644` permissions uniformly on existing installations.

### VIP-AUD-A007 — `OFFLINE_PROFILE` allows non-IP egress and non-personal `desktop`/`mcp` launch paths omit `verify_delivery()` and offline sandbox

- **Finding ID:** `VIP-AUD-A007`
- **Concise title:** `OFFLINE_PROFILE` allows non-IP egress and non-personal `desktop`/`mcp` launch paths omit `verify_delivery()` and offline sandbox
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/launch.py:15-19`, `71-88`; `scripts/vip_runtime/runtime_release.py:285-286`
- **Affected component:** Launcher offline containment and executable pinning
- **Violated invariant/expected behavior:** Offline containment should minimize unintended egress channels, and `desktop`/`mcp` launch surfaces should enforce integrity/executable pins rather than trusting caller `PATH` unconditionally.
- **Actual implementation behavior:**
  1. `OFFLINE_PROFILE` uses `(allow default)` with only `(deny network-outbound (remote ip "*:*"))` and `(deny network-inbound (local ip "*:*"))`. It leaves Unix-domain sockets (needed for `owner.sock`, but also `/var/run/mDNSResponder`), Mach lookups, and arbitrary filesystem writes/exec unrestricted.
  2. Non-personal `desktop` and `mcp` surfaces (lines 85–88) bypass `verify_delivery()`, do not run under `sandbox-exec`, and do not set `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` / `HF_HUB_DISABLE_TELEMETRY=1`. `runtime_release.py:285-286` resolves `ffmpeg`/`ffprobe` from caller `PATH` without sanitization.
  3. On personal surfaces, `launch.py:30-33` pins `python`/`ffmpeg`/`ffprobe` SHA-256 at startup only; `resolve_playback` and `decode_windows` re-exec `VIP_FFPROBE`/`VIP_FFMPEG` later by pathname without re-checking.
- **Failure prerequisites:** Caller with a modified `PATH` invoking non-personal `desktop`/`mcp`, or code inside personal surfaces invoking system daemons via Mach/IPC for indirect network access.
- **Reachability analysis:** Direct on `vip-runtime.sh desktop|mcp` (no `verify_delivery`/sandbox) and `vip-runtime.sh personal-desktop|personal-mcp` (Seatbelt `(allow default)`).
- **Relevant safeguards:** Personal surfaces *do* verify `delivery_pins` SHA-256 for manifest, `python`, `ffmpeg`, and `ffprobe` at launch, set `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE`/`DO_NOT_TRACK`, and deny direct IP sockets via Seatbelt.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static code observation; no network or sandbox command executed.
- **Expected user/system impact:** Non-personal surfaces run unsandboxed and accept arbitrary `ffmpeg`/`ffprobe` from `PATH`. Personal surfaces block direct IP sockets but retain indirect egress paths via system services if compromised.
- **Smallest proposed remediation:** Document `OFFLINE_PROFILE` as direct-IP containment (not full air-gap) and evaluate denying `com.apple.mDNSResponder` / restricting `network-outbound` to the explicit `owner.sock` path if supported by the pinned macOS version. Apply `verify_delivery()` (or explicit non-personal pin check) and offline env vars consistently on non-personal `desktop`/`mcp` where intended.
- **Proposed regression test:** Launcher unit test asserting `desktop`/`mcp` surfaces reject missing/mismatched `PATH` hijacks or explicitly document non-personal exemption.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact Seatbelt syntax compatibility on the target macOS release is `NOT_OBSERVED`.

### VIP-AUD-A008 — Transitive dependency versions from `vip04-mcp.lock` are not enforced at runtime resolution

- **Finding ID:** `VIP-AUD-A008`
- **Concise title:** Transitive dependency versions from `vip04-mcp.lock` are not enforced at runtime resolution
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:316-345`
- **Affected component:** `_locked_dependencies()` runtime dependency pinning
- **Violated invariant/expected behavior:** Runtime dependency verification should detect drift in all locked transitive dependencies, not only direct pins.
- **Actual implementation behavior:** `_locked_dependencies()` sets `enforce_version=False` for `vip04-mcp.lock`, enforcing exact versions only for `vip-eg2-mps-py313-darwin-arm64-v2.lock`, `vip04-mcp.in`, `mcp`, and `mcp-types`. All other transitive packages from `vip04-mcp.lock` only require presence (any installed version). The docstring notes the two separately resolved locks disagree on three versions.
- **Failure prerequisites:** Upgrade or downgrade of an unpinned transitive MCP dependency in the Python environment.
- **Reachability analysis:** Reachable on every runtime resolution (`resolve_current`, `activate_release`).
- **Relevant safeguards:** `vip-eg2-mps-py313-darwin-arm64-v2.lock`, `mcp`, and `mcp-types` are exact-version pinned.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static observation of lines 325–326 and 340.
- **Expected user/system impact:** Silent version drift in transitive MCP dependencies (e.g., `anyio`, `pydantic`, `starlette`, `httpx`) is not rejected at launch.
- **Smallest proposed remediation:** Reconcile the three conflicting transitive versions into a unified lockfile or explicitly allowlist only those three documented version differences while enforcing exact versions for all remaining entries in `vip04-mcp.lock`.
- **Proposed regression test:** Unit test asserting drift in a non-conflicting transitive entry of `vip04-mcp.lock` fails `_locked_dependencies()` / `_validate_python()`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Which three packages currently conflict between the two lockfiles is `NOT_OBSERVED` (lockfiles were not read in full during this turn).

### VIP-AUD-A009 — `mcp_server.py` omits `_validate_cli_input_file_nofollow` for optional config JSON arguments

- **Finding ID:** `VIP-AUD-A009`
- **Concise title:** `mcp_server.py` omits `_validate_cli_input_file_nofollow` for optional config JSON arguments
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/mcp_server.py:289-295`, `329`, `375-377`
- **Affected component:** `mcp_server._build_server()` startup input validation
- **Violated invariant/expected behavior:** All operator-supplied configuration files at MCP startup should undergo the same no-follow validation enforced by `bridge.py` (`bridge.py:1401,1405`).
- **Actual implementation behavior:** `_build_server()` validates `manifest_path`, `index_root`, `profile_path`, and `source_manifests` with `_validate_cli_input_file_nofollow` / `_validate_cli_dir_nofollow`, but passes `video_cfg_path` (including from env var `VIP_FVS_VIDEO_CONFIG`), `hybrid_config_json`, `visual_rag_config_json`, and `image_reference_config_json` directly to downstream loaders without calling `_validate_cli_input_file_nofollow` first.
- **Failure prerequisites:** Symlink or non-regular file supplied for one of the four optional config paths or `VIP_FVS_VIDEO_CONFIG`.
- **Reachability analysis:** Reachable in non-personal `mcp_server.py` startup mode.
- **Relevant safeguards:** Downstream loaders may perform their own checks (not exhaustively verified for all four loaders in this pass).
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static comparison with `src/vip_fvs/bridge.py:1400-1406`.
- **Expected user/system impact:** Inconsistent symlink rejection across optional config files and between `bridge.py` and `mcp_server.py`.
- **Smallest proposed remediation:** Call `_validate_cli_input_file_nofollow` on `video_cfg_path`, `hybrid_config_json`, `visual_rag_config_json`, and `image_reference_config_json` when non-None in `mcp_server._build_server()`.
- **Proposed regression test:** Unit test passing a symlink for each optional config flag / `VIP_FVS_VIDEO_CONFIG` and asserting startup fails closed.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact symlink checks inside `load_trusted_video_config`, `load_server_visual_rag_context`, and `load_image_reference_serving_context` were not read in full (`NOT_OBSERVED`).

### VIP-AUD-A010 — Unfiltered exception prefixes returned to Bridge callers in `search_personal_local`, `_desktop`, and `_media_dispatch`

- **Finding ID:** `VIP-AUD-A010`
- **Concise title:** Unfiltered exception prefixes returned to Bridge callers in `search_personal_local`, `_desktop`, and `_media_dispatch`
- **Workstream:** `A`
- **Severity:** `P2`
- **Confidence:** Medium
- **Verification disposition:** Proposed (`P2`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/bridge.py:503-506`, `684-685`, `765-766`
- **Affected component:** `BridgeServer` error-code sanitization
- **Violated invariant/expected behavior:** Error codes returned across the Bridge IPC boundary should be restricted to safe machine-readable tokens (matching `re.fullmatch(r"[A-Z0-9_]{1,64}", code)` or an explicit allowlist, as done in `bridge.py:545,563` and `mcp_tools.py:131`).
- **Actual implementation behavior:** `search_personal_local` (line 505), `_desktop` (line 685), and `_media_dispatch` (line 766) return `str(exc).partition(":")[0]` directly as `error_code` without regex or allowlist filtering.
- **Failure prerequisites:** A `ValueError` (or `TypeError`/`KeyError` in `_media_dispatch`) raised with free-form message text containing sensitive details (paths, queries, identifiers) before any `:` character.
- **Reachability analysis:** Reachable through `BridgeServer.handle_line()` for those operations.
- **Relevant safeguards:** `search_personal_local_library` (line 545), `search_actual_pilot_video` (line 563), and `handle_line` top-level `ValueError` handler (line 299) already filter error codes properly.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static observation of lines 505, 685, and 766.
- **Expected user/system impact:** Potential leakage of internal paths, query text, or exception text inside `error_code` on unexpected `ValueError` messages.
- **Smallest proposed remediation:** Apply `if re.fullmatch(r"[A-Z0-9_]{1,64}", code) is None: code = <fallback>` (or allowlist) at all three sites, matching lines 545 and 563.
- **Proposed regression test:** Unit test raising `ValueError("/private/path leaked")` inside mocked handlers and asserting `error_code` is sanitized.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** No specific downstream handler is confirmed to currently include private paths in `ValueError` prefixes (`NOT_OBSERVED`).

### VIP-AUD-A011 — Publication `_read()` lacks descriptor-relative intermediate checks; `publish()` does not verify existing directory owner/mode

- **Finding ID:** `VIP-AUD-A011`
- **Concise title:** Publication `_read()` lacks descriptor-relative intermediate checks; `publish()` does not verify existing directory owner/mode
- **Workstream:** `A`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`P3`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:27-38`, `175`
- **Affected component:** `personal_library_publication._read()` and `publish()`
- **Violated invariant/expected behavior:** Consistent with `verify_generation_artifacts()` in `personal_library_generation.py:252-266`, publication reads should traverse intermediate directories via `dir_fd` + `O_NOFOLLOW`, and `publish()` should confirm an existing library directory has private ownership and mode (`0o700`).
- **Actual implementation behavior:** `_read()` checks `path.resolve(strict=True) != path.absolute()` and calls `os.open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK)` (final component only). `publish()` calls `directory.mkdir(mode=0o700, exist_ok=True)` without checking existing directory ownership or mode.
- **Failure prerequisites:** Local attacker with write access to parent index directory (already constrained to `0o700` owned by user in `personal_delivery.py`).
- **Reachability analysis:** Low in production due to `state` `0o700` boundary; relevant to defense-in-depth and direct callers.
- **Relevant safeguards:** `st_nlink == 1`, `S_ISREG`, size check, and full SHA-256 verification are enforced.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static inspection.
- **Expected user/system impact:** Narrow theoretical intermediate-symlink TOCTOU window and unverified pre-existing directory permissions.
- **Smallest proposed remediation:** Walk intermediate components with `O_DIRECTORY | O_NOFOLLOW` `dir_fd` in `_read()`, and verify `directory.stat()` ownership/mode after `mkdir(exist_ok=True)`.
- **Proposed regression test:** Unit test passing a pre-existing `0o755` directory to `publish()` and asserting rejection.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

### VIP-AUD-A012 — Controller socket `bind()` precedes `chmod(0o600)` and lacks `LOCAL_PEERCRED` check

- **Finding ID:** `VIP-AUD-A012`
- **Concise title:** Controller socket `bind()` precedes `chmod(0o600)` and lacks `LOCAL_PEERCRED` check
- **Workstream:** `A`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`P3`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_controller.py:241-244`, `285-288`
- **Affected component:** `PersonalModelController` AF_UNIX IPC
- **Violated invariant/expected behavior:** Socket should never be created with permissive mode even momentarily, and peer UID should be verified on accept where supported.
- **Actual implementation behavior:** `self._server.bind(str(self.path))` runs before `os.chmod(self.path, 0o600)`. No `LOCAL_PEERCRED` / `SO_PEERCRED` check is performed in `_accept()`/`_client()`. `client_id` is self-asserted per connection (though cross-client `CANCEL` is blocked by the 256-bit capability token and `hmac.compare_digest`, and production global limits cap connections and queued requests at 4).
- **Failure prerequisites:** Calling `PersonalModelController` directly with a permissive process `umask` (e.g., `0o022`) in a non-`0o700` parent directory.
- **Reachability analysis:** Mitigated in production by `os.umask(0o077)` in `personal_delivery.py:322` and `0o700` `state` directory.
- **Relevant safeguards:** `personal_delivery.py:322` sets `umask(0o077)`; `CANCEL` uses 256-bit random capability verified with `hmac.compare_digest`; production mode caps active connections and queued requests at 4.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static inspection.
- **Expected user/system impact:** Brief socket-permission window for direct callers using default `umask`.
- **Smallest proposed remediation:** Temporarily verify/require private `parent` dir permissions (`mode & 0o077 == 0`) before `bind()`, and optionally verify peer UID via `LOCAL_PEERCRED` on macOS.
- **Proposed regression test:** Unit test asserting `PersonalModelController` rejects a group/world-accessible socket parent directory.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

### VIP-AUD-A013 — MCP argument validator omits string length caps and `call_tool()` silently swallows `commit_session_history()` errors

- **Finding ID:** `VIP-AUD-A013`
- **Concise title:** MCP argument validator omits string length caps and `call_tool()` silently swallows `commit_session_history()` errors
- **Workstream:** `A`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`P3`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/mcp_server.py:103-139`, `191-196`
- **Affected component:** `mcp_server._valid_arguments()` and `call_tool()`
- **Violated invariant/expected behavior:** Boundary validation should bound string inputs before dispatching to downstream handlers, and unexpected exceptions during session history commit should not be silently discarded without diagnostics.
- **Actual implementation behavior:** `_valid_arguments()` checks `type(value) is str` for `query`, `library_id`, `candidate_ref`, and `reference_id` without a byte-length cap. `call_tool()` catches `Exception: pass` on `commit()` (line 195–196).
- **Failure prerequisites:** Oversized string argument sent by MCP client, or runtime exception inside `commit_session_history()`.
- **Reachability analysis:** Reachable on any MCP `call_tool` request.
- **Relevant safeguards:** Downstream handlers such as `personal_library_publication.search()` enforce `len(query.encode()) <= 4096` and `LibraryId` enforces exact regex.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static inspection.
- **Expected user/system impact:** Minor defense-in-depth gap for handlers without early length checks; silent loss of session history state on commit failure.
- **Smallest proposed remediation:** Add explicit bounded byte-length checks in `_valid_arguments()` (matching downstream limits) and emit a safe diagnostic counter/stderr code on `commit()` failure.
- **Proposed regression test:** Unit test sending an oversized `query` string and asserting `MCP_ARGUMENTS_INVALID` before handler dispatch.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

### VIP-AUD-A014 — `owner.log` opened in append mode without `O_NOFOLLOW`

- **Finding ID:** `VIP-AUD-A014`
- **Concise title:** `owner.log` opened in append mode without `O_NOFOLLOW`
- **Workstream:** `A`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`P3`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:266`
- **Affected component:** `run_surface()` owner subprocess launch
- **Violated invariant/expected behavior:** Log files written by privileged/state-owning processes should be opened with `O_NOFOLLOW` and `0o600` mode.
- **Actual implementation behavior:** `with (state / "owner.log").open("ab") as log:` opens without `O_NOFOLLOW`.
- **Failure prerequisites:** Pre-existing symlink placed at `state / "owner.log"` (requires write access to `0o700` `state` directory).
- **Reachability analysis:** Low due to `0o700` `state` directory owned by user.
- **Relevant safeguards:** `personal_delivery.main()` verifies `state` is not a symlink, owned by uid, and `mode & 0o077 == 0`, and sets `umask(0o077)`.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static inspection.
- **Expected user/system impact:** Defense-in-depth symlink-following risk inside the private state directory.
- **Smallest proposed remediation:** Use `os.open(state / "owner.log", os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)` wrapped in `os.fdopen(..., "ab")`.
- **Proposed regression test:** Unit test asserting `launch()` refuses a symlink at `state / "owner.log"`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

### VIP-AUD-A015 — `verify_release_startup()` omits `vip_fvs.bridge` and `vip_fvs.mcp_server` from `required_roots` origin check

- **Finding ID:** `VIP-AUD-A015`
- **Concise title:** `verify_release_startup()` omits `vip_fvs.bridge` and `vip_fvs.mcp_server` from `required_roots` origin check
- **Workstream:** `A`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`P3`); final set by verifier
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:368-370`, `398-403`
- **Affected component:** `verify_release_startup()` module-origin verification
- **Violated invariant/expected behavior:** Every entrypoint module imported in the startup probe should have its resolved origin verified to reside inside the release directory.
- **Actual implementation behavior:** `names` imports `vip_fvs.bridge` and `vip_fvs.mcp_server`, but `required_roots` checks only `vip_fvs`, `vip_fvs.personal_local_model_worker`, `vip_fvs.source_adapter`, `gate0.canonical_json`, `gate3.authority`, and `persistent_local_index`.
- **Failure prerequisites:** Namespace/import manipulation causing `vip_fvs.bridge` or `vip_fvs.mcp_server` to resolve outside `application/src/vip_fvs`.
- **Reachability analysis:** Low because `vip_fvs` itself is checked and is a regular package directory inside the release.
- **Relevant safeguards:** `vip_fvs` origin is verified; `PYTHONPATH` is overridden to the release roots during the probe.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction:** Static inspection of lines 368 and 398–403.
- **Expected user/system impact:** Minor gap in explicit origin assertions for the two primary IPC/MCP entrypoints.
- **Smallest proposed remediation:** Add `"vip_fvs.bridge"` and `"vip_fvs.mcp_server"` mapped to `application / "src" / "vip_fvs"` in `required_roots`.
- **Proposed regression test:** Unit test asserting `verify_release_startup()` rejects out-of-release origins for `vip_fvs.bridge` and `vip_fvs.mcp_server`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.
