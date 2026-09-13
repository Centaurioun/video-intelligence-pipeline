# Lane: host-runtime

- Run: `run-20260913-gate0-prereq-preflight`
- Lane: `host-runtime`
- Base SHA: `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`
- Mode: `REVIEW_ONLY`
- Scope: non-invasive current-host/runtime inventory and literal Linux/bwrap prerequisite assessment; no protected media access, network, installation, or production changes.

## Evidence (measured locally, 2026-09-13 Europe/Istanbul)

All observations below used local OS/repository commands only. No network, installation, model/media access, or unrelated user-directory crawl was performed.

### Host/runtime inventory

| Fact | Observation | Class | Evidence command/source |
|---|---|---|---|
| OS/version | macOS `26.6.2`, Darwin kernel `25.6.0`, build `25G83` | `MEASURED` | `sw_vers`; `uname -a` |
| Architecture | `arm64` | `MEASURED` | `uname -m` |
| Installed RAM | `25769803776` bytes = 24 GiB | `MEASURED` | `sysctl -n hw.memsize` |
| Workspace-volume storage | `/dev/disk3s5`, 926 GiB total, 450 GiB used, 448 GiB available (51%) for both repository and `/tmp` | `MEASURED` | `df -h /Users/yusuf/Repos/vip-host-runtime /tmp` |
| CPU | Apple M5 Pro; 15 configured/15 logical CPUs | `MEASURED` | `sysctl hw.model`, `hw.ncpu`, `hw.logicalcpu`, `machdep.cpu.brand_string` |
| Accelerator | Apple M5 Pro GPU, 16 cores, Metal 4; `hw.optional.arm64=1` | `MEASURED` | `system_profiler SPDisplaysDataType`; `sysctl` |
| Shell | `/bin/zsh` (`SHELL=/bin/zsh`) | `MEASURED` | shell environment/process command |
| Git | `/opt/homebrew/bin/git`, version `2.55.0` | `MEASURED` | `command -v git`; `git --version` |
| Python | `/opt/homebrew/bin/python3` resolves to `/opt/homebrew/opt/python@3.14/bin/python3.14`, `Python 3.14.7`; `/usr/bin/python3` resolves to Xcode Python, `Python 3.9.6` | `MEASURED` | `command -v`, `--version`, `sys.executable` |
| Required `/usr/bin/python3.11` | Path absent | `BLOCKED_PREREQUISITE` | exact `-e/-x` check |
| Required `/usr/bin/bwrap` | Path absent; no `bwrap` on PATH | `BLOCKED_PREREQUISITE` | exact path and `command -v` checks |
| FFmpeg/ffprobe | Neither on PATH; required `/usr/bin/ffmpeg` and `/usr/bin/ffprobe` also absent | `BLOCKED_PREREQUISITE` | `command -v`, exact path checks |
| `uv` | `/opt/homebrew/bin/uv`, `0.12.10` (Homebrew, aarch64-apple-darwin) | `MEASURED` | `command -v`; `uv --version` |
| pip | `/opt/homebrew/bin/pip3`, pip `26.2.1` for Python 3.14 | `MEASURED` | `command -v`; `pip3 --version` |
| virtualenv/environment tools | `virtualenv`, `conda`, `mamba`, `rye`, and `poetry` not observed | `NOT_OBSERVED` | PATH checks |
| Existing repo environment/lock | `requirements/gate0.lock` exists and contains only `pytest==8.3.3`; `.venv-gate0`, `.venv`, and `venv` absent | `MEASURED` / `NOT_OBSERVED` | targeted `find`, file read |

The two already-present interpreters do not import `pytest` or `gate0`; no repository-local environment was found. No package installation was attempted.

### Frozen Linux/bwrap determination

The frozen contract and readiness plan require literal `/usr/bin/bwrap` plus `/usr/bin/python3.11`, an actual child process boundary, `--clearenv`, network namespace denial, and child-network sentinel. Current evidence is macOS/Darwin arm64 with both required absolute paths absent. Therefore:

- A: **No** — this host does not currently satisfy the requirement.
- B: **Yes** — it is `BLOCKED_PREREQUISITE` as currently configured; no macOS path/container/synthetic attestation is equivalent.
- C: **NOT_OBSERVED** — no already-existing local Linux execution environment was observed or probed; the current host itself is not Linux.
- D: **Required by current evidence** — a separate eligible Linux execution host (or an already-existing, user-identified local Linux environment) is needed to observe the frozen boundary. Identifying/provisioning one is outside this preflight and requires separate authorization if it entails environment creation.

The repository's literal absolute-path and Linux/bwrap semantics are preserved; no reinterpretation was made.

### Resource-envelope preflight

Installed RAM and free workspace are measured (24 GiB; 448 GiB free), but no corpus/model execution occurred. Thus peak RSS `<80%` RAM, indexing `<=4 h`, warm p95 `<=5 s`, and thermal behavior remain `NOT_OBSERVED`; hardware capacity alone cannot claim them. The host has enough measured free workspace for a bounded run in the abstract, but actual sufficiency is `NOT_OBSERVED` until corpus/model footprint is authorized and measured.

### Scope boundary

No protected/archive media, corpus root, model cache, unrelated user directories, providers, cloud/API endpoints, or external network were accessed. This lane did not inspect or identify any model. User-dependent corpus/authorization/labels/query prerequisites remain outside scope.

## Compact handoff

- Status: `BLOCKED_PREREQUISITE`
- Base/head before commit: `5ff21c8b68ce8af3e181656d3df77c24795e6e3d` / pending
- Memo: this file only
- Verdict: current macOS host cannot satisfy frozen Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` boundary; eligible Linux host or user-identified existing Linux environment is needed.
- Blockers: absent bwrap, required Python 3.11 path, FFmpeg/ffprobe; exact lock environment not locally satisfied.
