# Linux coupling inventory — lane `linux-inventory`

## Preflight tuple

- run: `run-20260913-macos-native-transition-codex`
- lane: `linux-inventory`
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/linux-inventory`
- branch: `agent/run-20260913-macos-native-transition-codex/linux-inventory`
- expected base SHA: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- observed HEAD SHA: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- write mode: `REVIEW_ONLY` (this memo only)
- preflight result: `PASS`

## Scope and method

Targeted `rg` inventory across source, docs, tests, configuration, fixtures,
and verifiers. No implementation, installs, model/media execution, or external
research performed.

## Findings

### MACOS_REPLACEMENT_REQUIRED (the frozen real Gate-0 launcher boundary)

| Surface | Evidence | Coupling and transition implication |
|---|---|---|
| Launcher executable/runtime | `scripts/gate0-run.sh:11-17`; `config/gate0/default.json:7,17`; `src/gate0/stages/preflight.py:71-88` | Requires executable `/usr/bin/bwrap` and `/usr/bin/python3.11`, with Python reporting 3.11.9. Both are literal Linux paths and preflight fails closed with `SANDBOX_ATTESTATION`/exit 20 when absent. A macOS-native launcher must be a separately approved replacement contract; do not silently substitute `/usr/bin/env`, Homebrew Python, or a local virtualenv. |
| bwrap namespace/network controls | `src/gate0/launcher_attestation.py:12-35`; `scripts/gate0-run.sh:13-17`; `docs/plans/2026-09-12-gate0-implementation.md:580-616` | Linux `bwrap --die-with-parent --unshare-net --clearenv` is the exact process/child boundary. `--unshare-net`, `--clearenv`, `/dev`, `/proc`, and exact order are attested through normalized `argv_digest`; macOS has no drop-in bwrap namespace equivalent. Preserve the security invariant but replace the backend and attestation fields explicitly. |
| Linux dynamic-library/runtime mounts | `src/gate0/launcher_attestation.py:14-18,26-35`; `config/gate0/default.json:17`; `tests/gate0/unit/test_config.py:45-52` | Exact read-only mounts `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache` are Linux loader assumptions. They are part of the mount-policy digest, not incidental paths. macOS replacement must define its own library/resource visibility and digest domain; do not carry these paths as nominal config. |
| Python process invocation/environment | `src/gate0/launcher_attestation.py:18-24`; `src/gate0/cli.py:61-76`; `scripts/gate0-run.sh:15-17` | Child receives only contract-defined `PATH=/usr/bin:/bin`, `PYTHONNOUSERSITE=1`, `PYTHONPATH=REPO_ROOT/src`, `GATE0_CHILD_NETWORK_SENTINEL=1`, and canonical `GATE0_SANDBOX_ATTESTATION_JSON`; interpreter is literal `/usr/bin/python3.11`. A macOS backend needs an equivalent allowlisted environment and transport, with a new digest contract. |
| Linux launcher attestation | `src/gate0/launcher_attestation.py:102-151,168-176`; `src/gate0/stages/preflight.py:16-64`; `schemas/gate0/run_manifest.json:24-26` | Attestation contains bwrap path/version/digest, interpreter path/version/digest, mount lists, clearenv/net-unshared/sentinel booleans, and argv/mount-policy digests. `decode_attestation` rejects noncanonical JSON or expected-digest drift. On macOS, retain the audit/provenance role but use a versioned replacement schema/fields rather than falsifying Linux values. |

### LINUX_BACKEND_DETAIL (portable contract intent, Linux-specific implementation)

| Surface | Evidence | Classification rationale / required handling |
|---|---|---|
| Child network sentinel | `src/gate0/launcher_attestation.py:178-183`; `src/gate0/egress.py:114-127`; `tests/gate0/integration/test_preflight_egress.py:49-56,103-107`; `tests/gate0/fixtures/semantic-closure/runtime_and_failure_ledger.json` | The four sentinel protocol rows (DNS, HTTP_PROXY, PROVIDER, LOOPBACK) and zero transmitted bytes are platform-invariant security evidence. The current child-process mechanism is Linux-backend detail; a macOS replacement must prove the same rows, not merely set `net_unshared=true`. |
| Mount/read-write policy | `MOUNT_POLICY` in `src/gate0/launcher_attestation.py:26-35`; config line 17; `tests/gate0/unit/test_launcher_attestation.py:43-58` | Source/input read-only, output writable, `/dev`/`/proc` and system-library visibility are bwrap mechanics. Preserve the high-level filesystem policy and source immutability; replace mount implementation and update policy digest/attestation for macOS. |
| Launcher mutation tests | `tests/gate0/integration/test_preflight_egress.py:149-155`; `tests/gate0/unit/test_launcher_attestation.py:30-151`; `tests/gate0/unit/test_config.py:31-54` | Tests assert literal bwrap tokens, mount mode/order, env binding, interpreter invocation, and config-bound digests. They are Linux contract tests. Port the invariant tests to a macOS backend and retain Linux tests as backend-specific coverage or historical evidence. |
| Fail-closed preflight | `src/gate0/stages/preflight.py:121-169`; `src/gate0/contracts/validator.py:299-330`; `docs/gate0/implementation-receipt.md:91-95` | `BLOCKED_PREREQUISITE` on missing/unobservable sandbox and mandatory attestation/sentinel are platform-invariant. Current observation is Linux-specific and explicitly `NOT_OBSERVED` on the macOS planning host. |
| Run-manifest sandbox envelope | `schemas/gate0/run_manifest.json:24-26`; fixture `tests/gate0/fixtures/semantic-closure/run_manifest.json` | Schema requires sandbox fields and exact booleans/digests. The envelope/provenance requirement is invariant; bwrap/path/mount field semantics are Linux backend detail and must be versioned for a native macOS execution mode. |

### PLATFORM_INVARIANT (must survive a backend transition)

- Source/input read-only and output-only write policy; no source deletion or
  rewrite (`scripts/gate0-run.sh:14-15`, `docs/plans/2026-09-12-gate0-implementation.md:595`).
- Deny-by-default egress, child inheritance, redacted blocked-attempt records,
  `attempted_bytes` versus `transmitted_bytes=0`, and no provider/network
  fallback (`src/gate0/egress.py`, `src/gate0/contracts/validator.py:316-330`,
  `docs/plans/2026-09-12-gate0-implementation.md:43,232`).
- Canonical attestation and digest binding: runtime/tool identity, config,
  launcher policy, run/attempt/artifact provenance, and fail-closed mismatch
  handling (`src/gate0/launcher_attestation.py`, run-manifest schema).
- Explicit allowlisted environment, no inherited secrets, deterministic
  `PYTHONPATH`/module invocation semantics, and stage-boundary policy checks.
- FFmpeg/ffprobe identity and behavior must be recorded and resolved inside the
  sandbox; actual behavior is not observed (`config/gate0/default.json:7`,
  `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:176-190`).
- Synthetic fixtures, run manifests, semantic-closure artifacts, and handoff
  language remain portable evidence artifacts. Their `NOT_OBSERVED` values must
  not be upgraded merely by changing host OS.

### FFmpeg/ffprobe and media surfaces

`config/gate0/default.json:7` names `ffmpeg`/`ffprobe` without absolute paths;
the frozen runtime contract says they must resolve inside the Linux sandbox and
their executable/version bytes and digests feed provenance (`docs/plans/2026-09-12-gate0-implementation.md:513-547`).
The current source decoder is intentionally only a `SyntheticDecoder`
(`src/gate0/adapters/decoder.py:1-45`); no production FFmpeg invocation exists
in `src/`. Media tests (`tests/gate0/media/test_ffprobe_adapter.py`,
`test_pts.py`, `test_windows.py`, `test_sampler.py`) exercise injectable/fake
seams. Classification: path resolution and ELF/library closure are
`LINUX_BACKEND_DETAIL`; selected-stream, pinned probe JSON, PTS/timebase,
source-frame identity, and failure/conservation semantics are
`PLATFORM_INVARIANT`. A macOS native path must not claim real media readiness
until a separately authorized probe demonstrates equivalent evidence.

### SAFE_TO_REMOVE / HISTORICAL_ONLY / UNCERTAIN

| Surface | Classification | Evidence / note |
|---|---|---|
| `docs/plans/2026-09-12-gate0-implementation.md` Linux tech-stack and exact bwrap prose | `HISTORICAL_ONLY` for implementation instructions after a native-mode decision; preserve as historical design evidence | Lines 9, 43, 580-616 are authoritative for the current Linux mode but must not be edited silently during transition. Add a versioned native-mode decision instead. |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` FFmpeg/provider/UI references | `HISTORICAL_ONLY` | AGENTS.md explicitly says the report is historical, not current architecture. Its repeated FFmpeg mentions do not establish runtime or platform facts. |
| Generic shell shebangs (`#!/usr/bin/env python3`, `#!/usr/bin/env bash`) in reference/bootstrap/verifier scripts | `SAFE_TO_REMOVE` from the Linux coupling inventory if no longer used as execution entry points; not part of Gate-0 child boundary | `scripts/bootstrap-references.py`, `build-reference-pack.py`, `verify-gate0.py`, `verify-workspace.sh`; these are host tooling and have no bwrap path contract. Keep only if still supported by workflow. |
| `requirements/gate0.lock` | `UNCERTAIN`/incomplete for real runtime | It pins only `pytest==8.3.3` (`requirements/gate0.lock:1-2`), while handoff names Python/Transformers/PyTorch/tokenizer/native-library closure as unresolved. Do not infer Linux or macOS compatibility from this lock. |
| `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache` field values in synthetic fixtures | `SAFE_TO_REMOVE` only from a native macOS fixture/profile; never rewrite existing Linux fixture evidence | Fixture `SandboxAttestation.synthetic()` and semantic-closure manifest intentionally encode Linux-shaped contract values, including `NOT_OBSERVED` binaries. Preserve fixture provenance; create a separate native fixture/profile. |
| Actual host execution/readiness | `UNCERTAIN` → currently `NOT_OBSERVED`, not a platform claim | `docs/gate0/implementation-receipt.md:91-95` and `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:168-192` explicitly report no eligible Linux host and no real boundary/media/runtime observation. |

### Handoff language that must be preserved or revised explicitly

Current handoff correctly says the planning host is macOS/arm64, the frozen
real boundary is Linux with literal bwrap/Python paths, Linux host/runtime
installation and FFmpeg/ffprobe resolution are blocked, and no provisioning or
installation is authorized (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md:168-216`).
The transition should add a versioned decision that either (a) keeps Linux as
the only real Gate-0 backend, or (b) defines an approved macOS-native backend
with equivalent sandbox, environment, filesystem, network, attestation, and
tool-resolution proofs. It must not relabel the current Linux fields as
macOS-observed. Existing receipt language that actual Linux execution remains
`NOT_OBSERVED` is accurate and should remain until measured.

## Inventory verdict

`NEEDS_EXPLICIT_MACOS_BACKEND_CONTRACT`: Linux coupling is concentrated in the
launcher/attestation path, config/schema fields, test oracles, and handoff
requirements. The evidence and policy semantics are portable, but bwrap,
Linux absolute interpreter/library paths, mount namespace, and child network
boundary are not portable implementation details. Safe transition work is
contract design plus parallel backend-specific tests; no current evidence
authorizes deleting or weakening the Linux contract, installing runtimes, or
claiming native execution.
