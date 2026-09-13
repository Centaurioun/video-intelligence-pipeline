# Resource-envelope preflight lane

- Run: `run-20260913-gate0-prereq-preflight`
- Lane: `resource-envelope`
- Base SHA: `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`
- Effective model/reasoning: `gpt-5.6-luna` / `medium`
- Mode: `REVIEW_ONLY`; this lane may write only this memo.
- Read scope: host-observable RAM/storage/CPU/resource facts and repository lock/environment metadata.
- Write scope: this memo only; no production/runtime or canonical artifacts.

## Findings

### Bounded host observation (2026-09-13, Europe/Istanbul)

Commands used were read-only (`sw_vers`, `uname`, `sysctl`, `df`, `system_profiler`, `command -v`, version probes, and bounded repository searches). No network, install, model/media access, or inference occurred.

| Fact | Observation | Classification |
|---|---|---|
| OS/version | macOS 26.6.2; Darwin 25.6.0 | `MEASURED` |
| Architecture | `arm64` | `MEASURED` |
| Installed RAM | `hw.memsize=25769803776` bytes = 24 GiB (26,844,545,024 decimal bytes) | `MEASURED` |
| CPU | Apple M5 Pro; `hw.ncpu=15`, `hw.logicalcpu=15`, `hw.physicalcpu=15` | `MEASURED` |
| GPU/accelerator | Apple M5 Pro GPU, 16 GPU cores; Metal 4 reported by `system_profiler SPDisplaysDataType` | `MEASURED` |
| Candidate non-media workspace storage | `/` and `/System/Volumes/Data`: 926 GiB total, 448 GiB available (3% and 51% capacity respectively); `/tmp` is on the Data volume | `MEASURED` |
| Shell | `/bin/zsh` | `MEASURED` |
| Git | `/opt/homebrew/bin/git`, version 2.55.0 | `MEASURED` |
| Python | `/opt/homebrew/bin/python3`, Python 3.14.7 | `MEASURED` |
| Required `/usr/bin/python3.11` | absent/not executable | `MEASURED` (requirement unmet) |
| bubblewrap | `bwrap` not found | `MEASURED` (requirement unmet) |
| FFmpeg/ffprobe | neither executable found on PATH | `MEASURED` (requirement unmet) |
| uv | `/opt/homebrew/bin/uv`, 0.12.10 | `MEASURED` |
| pip | `/opt/homebrew/bin/pip3`, pip 26.2.1 for Python 3.14; bare `pip` absent | `MEASURED` |
| virtualenv | not found | `MEASURED` |

No claim is made about swap pressure, thermal headroom, or runtime contention; those were not needed for this bounded resource inventory and are `NOT_OBSERVED`.

### Repository lock/environment evidence

- `requirements/gate0.lock` exists and contains exactly `pytest==8.3.3`; its header states runtime feasibility remains `NOT_OBSERVED`.
- `config/gate0/default.json` binds the frozen runtime to `/usr/bin/python3.11` version `3.11.9`, `requirements/gate0.lock`, and `ffmpeg`/`ffprobe`; it binds sandbox `bwrap` and `/usr/bin/python3.11` with `clearenv`, `net_unshared`, and child network sentinel requirements.
- No `pyproject.toml`, `uv.lock`, `poetry.lock`, `Pipfile*`, `.python-version`, `.tool-versions`, or repository-local `.venv*`/`.gate0*` directories were present in this worktree at bounded depth. The repository has no declared alternate interpreter contract that would supersede `config/gate0/default.json`.
- `.env.example` contains only a placeholder `GEMINI_API_KEY`; no provider use was performed.
- `uv cache dir` reports `/Users/yusuf/.cache/uv`; cache contents were not enumerated because this lane is limited to resource-envelope and lock/environment evidence.

### Conservative resource-envelope assessment

The frozen provisional RAM gate is peak RSS `<80%` of installed RAM. For this host, 80% of 24 GiB is 19.2 GiB (approximately 20,615,843,021 bytes against the exact 25,769,803,776-byte reading; use the contract's installed-RAM convention at execution). No experiment process ran, so peak RSS is `NOT_OBSERVED`; hardware capacity alone cannot establish the gate.

Free storage of 448 GiB on the candidate Data volume is `MEASURED`, but whether it is sufficient for a bounded 60–120 minute run is `NOT_OBSERVED`: corpus size, derived artifact volume, and authorized workspace allocation are intentionally unavailable in this preflight. No unsupported throughput or runtime estimate is made.

The indexing budget (`≤4 hours`) and warm query p95 (`≤5 seconds`) are execution measurements, not hardware-spec claims; both are `NOT_OBSERVED` until an authorized run with the frozen model/input protocol.

| Provisional resource prerequisite | State | Evidence / next action |
|---|---|---|
| Installed RAM known for later RSS denominator | `READY` | `sysctl hw.memsize` measured 24 GiB; record exact host facts in authorized run |
| Candidate non-media free storage observed | `READY` | `df -h` measured 448 GiB available on Data volume; user must still provide authorized workspace/corpus sizing |
| Peak RSS `<80%` | `NOT_OBSERVED` | Requires authorized scored/repeat execution and process accounting; new corpus-processing authorization applies |
| Indexing `≤4h` | `NOT_OBSERVED` | Cannot infer from hardware; requires authorized run |
| Warm query p95 `≤5s` | `NOT_OBSERVED` | Requires model/index execution and warm passes; requires model and corpus authorization |
| Resource sufficiency for 60–120 minute bounded experiment | `NOT_OBSERVED` | Requires user-authorized workspace/corpus allocation and execution; do not infer from free-space alone |
| Frozen Python/FFmpeg runtime available | `BLOCKED_PREREQUISITE` | Required `/usr/bin/python3.11`, `ffmpeg`, and `ffprobe` are absent; separate authorization is needed for any environment provisioning or host selection |
| Literal Linux/bwrap boundary available | `BLOCKED_PREREQUISITE` | Current host is macOS and has no `bwrap`; cannot be established from this host |

### Lane verdict

Resource facts are partially measured and show ample nominal RAM/storage, but no performance gate is cleared. The current host does not satisfy the frozen runtime/sandbox prerequisites. A separate eligible Linux execution host (or separately authorized pre-existing Linux environment) is required to observe literal `/usr/bin/bwrap` + `/usr/bin/python3.11` and the required network-deny child boundary; macOS paths must not be treated as equivalent. No protected media, model, scored run, or production behavior was accessed or changed.
