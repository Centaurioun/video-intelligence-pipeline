# Lane host_contract

## Preflight tuple

- run_id: `run-20260913-gate0-host-model-resolution`
- lane_id: `host_contract`
- base_sha: `ab0a1118ca0437bd09ff012f218e61e236f77d14`
- role: `REVIEW_ONLY`
- write_scope: `docs/agent-runs/run-20260913-gate0-host-model-resolution/lanes/host_contract.md`
- authority: canonical repository contracts/specification/implementation at base SHA above
- prohibited: provisioning, installation, downloads, protected-media access, model inference, provider/cloud calls, external research

## Scope

Inspect frozen Gate-0 authority and report the exact host acceptance contract, separating contractual requirements from implementation constraints, empirical requirements, and `NOT_OBSERVED` state. No canonical files are modified.

## Evidence reviewed

The controlling evidence is the canonical implementation at
`main@4736b2e7ef3fa4646acc4ccfe3f767a0cc823359` (inspected with `git show`),
`config/gate0/default.json`, `schemas/gate0/config.json`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/implementation-spec-v1.1.md`, `docs/implementation-spec-v1.1.1-erratum.md`,
and `docs/plans/2026-09-12-gate0-implementation.md`.

## Exact host acceptance contract

### Platform and process boundary

- The execution host must provide Linux userspace semantics capable of running
  the checked-in launcher. `scripts/gate0-run.sh` fail-closes unless executable
  `/usr/bin/bwrap` and `/usr/bin/python3.11` exist. These are literal paths;
  macOS sandboxing, alternate Python paths, Docker, Metal, or an unverified
  substitute are not equivalent.
- The interpreter is exactly Python `3.11.9` at `/usr/bin/python3.11`; its
  version and executable SHA-256 are attested. The exact UTF-8 LF bytes of
  `requirements/gate0.lock` are required, with a separate SHA-256
  `dependency_lock_digest`.
- The exact bwrap argv and mount policy are config-bound by `argv_digest` and
  `mount_policy_digest`; any drift is `SANDBOX_ATTESTATION` (exit 20).
- Required controls are `--die-with-parent`, `--unshare-net`, `--clearenv`,
  deterministic `--chdir`, fixed `PATH=/usr/bin:/bin`,
  `PYTHONNOUSERSITE=1`, repository `PYTHONPATH`, child sentinel environment,
  and attestation transport. There is no host-network, DNS/proxy, loopback,
  process-local-only, or cloud/provider fallback.
- The child sentinel must record denial for DNS, HTTP proxy, provider, and
  loopback destinations with attempted bytes but zero transmitted bytes and no
  payload. Static/synthetic sentinel construction is not runtime observation.

### Filesystem layout and mounts

The launcher receives `REPO_ROOT`, `INPUT_ROOT`, `OUTPUT_ROOT`, `RUN_ID`,
`STAGE`, and `RUN_DIR`. The namespace must expose read-only `REPO_ROOT` and
`INPUT_ROOT`, writable `OUTPUT_ROOT`, `/dev` via `--dev`, `/proc` via `--proc`,
and read-only `/usr`, `/lib`, `/lib64`, and `/etc/ld.so.cache`. It starts in
`REPO_ROOT`. Configured read-only mounts are exactly
`REPO_ROOT`, `INPUT_ROOT`, `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache`; the
only configured writable mount is `OUTPUT_ROOT`. No additional source/media,
cache, vector-store, or host mount is authorized.

### Decoder/runtime requirements

`runtime.ffmpeg_path` and `runtime.ffprobe_path` are config fields with values
`ffmpeg` and `ffprobe`, not literal absolute paths. Inside the namespace they
must resolve through fixed `/usr/bin:/bin`; compatible tools, versions/digests,
and pinned ffprobe observations are recorded at execution. Actual decoder
behavior remains unobserved. BLAS thread count is frozen to `1`; cache policy is
`cleared_between_replays`.

### Repository and resource requirements

The repository must be available at `REPO_ROOT`, an owner-authorized local
input root at `INPUT_ROOT`, and a writable output root at `OUTPUT_ROOT`.
Config/schema/lock files must be readable from the repository mount. The run is
bounded to the 13 named persisted result files; temporary atomic-publication
paths must not survive as a fourteenth artifact. Source media is immutable.

No distro, CPU model, accelerator, minimum RAM, or minimum storage capacity is
frozen. Linux/bwrap namespace and mount semantics, literal paths, and compatible
dynamic-loader/library behavior are frozen. Provisional operability limits are
warm query p95 <=5 s, indexing <=4 h, and peak RSS <=80% of installed RAM;
storage growth, timing, thermal data, and resource use are empirical.

## Required vs NOT_OBSERVED

| Item | Frozen disposition |
|---|---|
| Linux + literal bwrap/Python paths | hard prerequisite; real availability/enforcement `NOT_OBSERVED` |
| Python 3.11.9, lock/config/argv/mount digests | exact implementation contract; host identity `NOT_OBSERVED` |
| bwrap flags, mounts, clearenv, network namespace, child sentinel | hard protocol; kernel enforcement `NOT_OBSERVED` |
| ffmpeg/ffprobe fixed-PATH resolution and behavior | implementation prerequisite; real observation `NOT_OBSERVED` |
| repo/input/output paths and source read-only policy | hard layout/policy; corpus identity/access `NOT_OBSERVED` |
| distro/kernel, CPU/GPU, RAM/storage, thermal behavior | no frozen minimum; measure later, currently `NOT_OBSERVED` |
| benchmark timings/resource limits | provisional empirical gates; currently `NOT_OBSERVED` |

## Environment classes (principle only)

An already-existing physical/local Linux host could satisfy the contract if it
meets every literal path, Python/lock, bwrap policy, mount, library,
FFmpeg/ffprobe, and no-egress observation requirement. An already-existing
local Linux VM could also satisfy it in principle: virtualization is not itself
disqualifying, provided the guest exposes the required Linux kernel features and
filesystem paths, bwrap can enforce `--unshare-net` and mounts, the guest is
isolated from unintended host/media access, and resources are measured against
the eventual model. A newly provisioned VM or separately acquired physical
machine are possible classes only in principle and remain outside this task;
neither is authorized. Cloud/provider execution and GPU rental are prohibited.
No class has been validated here.

## Conclusion

Host acceptance can be checked structurally before naming a model, but resource
adequacy and runtime compatibility cannot be accepted until the concrete model
envelope is known. The minimum valid path is therefore a coupled host/model
decision; host provisioning in isolation is premature. Host status remains
`BLOCKED_PREREQUISITE`.
