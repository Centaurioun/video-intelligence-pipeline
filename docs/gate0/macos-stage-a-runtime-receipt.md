# Stage-A native macOS runtime receipt (runtime lane)

Status: `BLOCKED_NATIVE_PYTHON_3119`

This receipt records the bounded runtime/tool preflight for
`run-20260913-macos-stage-a`. No model was loaded, no media was accessed, and
no dependency installation was attempted because the required interpreter
could not be made executable without unavailable root authorization.

## Identity and scope

- Profile: `macos_native_dev_cpu_v1`
- Host: macOS 26.6.2, Darwin 25.6.0, native `arm64`
- Runtime root: `/tmp/gate0-stage-a.FogrF4/runtime` (run-scoped external evidence; retained)
- Candidate branch: `agent/run-20260913-macos-stage-a/runtime`
- Base SHA: `4710eceb67fd42ee251077593989d6497d30ab30`
- Model/revision: not loaded (`NOT_OBSERVED`)
- Protected/archive access: none

## Python resolution

Existing candidates were inspected before installation:

```text
/opt/homebrew/bin/python3 -> Python 3.14.7, arm64
/usr/bin/python3 -> Python 3.9.6, arm64
```

Neither satisfies the exact Python 3.11.9 requirement. The only permitted
acquisition was attempted using the official installer:

- URL: `https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg`
- Downloaded package: `/tmp/gate0-stage-a.FogrF4/runtime/python-acquisition/python-3.11.9-macos11.pkg`
- SHA-256: `b6cfdee2571ca56ee895043ca1e7110fb78a878cee3eb0c21accb2de34d24b55`
- `pkgutil --check-signature`: signed by a Python Software Foundation Developer ID Installer certificate; notarization trusted by Apple notary service.
- First installation target: `CurrentUserHomeDirectory`; installer reported success, but the resulting executable at `/Users/yusuf/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11` has an absolute load reference to `/Library/Frameworks/Python.framework/Versions/3.11/Python`, which is absent. Execution therefore fails with `dyld: Library not loaded`.
- System-target installation command: `installer -pkg ... -target /` → `Must be run as root`; `sudo -n` → `a password is required`.
- `file`/runtime architecture for the broken user installation could not be observed because it cannot execute. No symlink or system repair was attempted.

The available `/Users/yusuf/.local/share/uv/python/cpython-3.11.15-macos-aarch64-none/bin/python3.11` was not accepted because 3.11.15 is not the required 3.11.9. No venv, pip resolution, wheelhouse, lock, or package installation was created.

## Dependency intent

`requirements/gate0-macos-stage-a.in` contains only the authorized direct
intent. The deterministic lock is **NOT_CREATED** because the accepted Python
3.11.9 interpreter was unavailable. Consequently binary-wheel closure,
wheel hashes, package licenses, and `pip check` are `NOT_OBSERVED`.

## FFmpeg/ffprobe

The bounded Homebrew path was available and was used:

```text
HOMEBREW_NO_AUTO_UPDATE=1 /opt/homebrew/bin/brew install ffmpeg
exit=0
```

Measured tools:

| tool | path | architecture | version | SHA-256 | provenance |
|---|---|---|---|---|---|
| ffmpeg | `/opt/homebrew/bin/ffmpeg` | Mach-O arm64 | 9.0.1 | `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1` | Homebrew bottle `ffmpeg--9.0.1_1.arm64_tahoe` |
| ffprobe | `/opt/homebrew/bin/ffprobe` | Mach-O arm64 | 9.0.1 | `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605` | same formula/bottle |

Homebrew emitted its automatic cleanup during installation; this was not an
independent cleanup command. No repository files, preservation refs, model
assets, or prior Stage-A run roots were deleted by this lane.

## Exact commands and observations

```text
uname -a; arch; sw_vers                         -> Darwin arm64; macOS 26.6.2
candidate -c 'sys.version; platform.machine()' -> 3.14.7/arm64 and 3.9.6/arm64
curl -L --fail ... python-3.11.9-macos11.pkg    -> exit 0
shasum -a 256 <pkg>                             -> b6cfdee...4d24b55
pkgutil --check-signature <pkg>                 -> signed/notarized
installer -pkg <pkg> -target CurrentUserHomeDirectory -> exit 0
user python3.11 -c ...                         -> exit 134, dyld library missing
installer -pkg <pkg> -target /                 -> blocked: must be root
sudo -n installer ...                          -> blocked: password required
HOMEBREW_NO_AUTO_UPDATE=1 brew install ffmpeg -> exit 0
```

## Blockers / NOT_OBSERVED

- `BLOCKED_NATIVE_PYTHON_3119`: executable official Python 3.11.9 cannot be
  established without root authorization; policy forbids substituting 3.11.15
  or source-building.
- `dependency_lock`, `venv`, `wheelhouse`, `pip_check`, package licenses:
  `NOT_OBSERVED`.
- Real Stage-A smoke, resource measurement, model identity, and repeatability:
  `NOT_OBSERVED` (controller/harness phase, not this lane).

## Lane verdict

`BLOCKED`: native FFmpeg tooling is available, but the required exact Python
3.11.9 prerequisite and therefore the dependency closure cannot be completed
within the authorized non-interactive privileges.

