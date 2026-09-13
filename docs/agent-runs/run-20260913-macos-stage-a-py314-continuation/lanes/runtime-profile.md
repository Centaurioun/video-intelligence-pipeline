# Runtime-profile lane memo

run_id=run-20260913-macos-stage-a-py314-continuation
lane_id=runtime-profile
base_sha=4908ae37725e5e4428152db9fc77470424337e83
model=gpt-5.6-luna
reasoning=medium
allowed_write_paths=src/gate0/runtime_profile.py, tests/gate0/unit/test_runtime_profile.py, docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/runtime-profile.md

## Preflight tuple

requested_python=/opt/homebrew/bin/python3
sys.executable=/opt/homebrew/opt/python@3.14/bin/python3.14
resolved_python=/opt/homebrew/Cellar/python@3.14/3.14.7/Frameworks/Python.framework/Versions/3.14/bin/python3.14
python_version=3.14.7
machine=arm64
sysconfig_platform=macosx-26.0-arm64
file_requested=Mach-O 64-bit executable arm64
homebrew_formula=python@3.14 3.14.7
homebrew_prefix=/opt/homebrew/opt/python@3.14
base_sha=4908ae37725e5e4428152db9fc77470424337e83

## TDD evidence

RED was attempted with `PYTHONPATH=src python3 -m pytest tests/gate0/unit/test_runtime_profile.py -q`; it could not collect because the available Python 3.14.7 environment has no pytest (`No module named pytest`). The required `.venv-gate0` baseline is unavailable in this lane. Tests cover strict profile, CPU, Darwin/arm64, exact Python version, requested-to-resolved identity and executable digest, lock existence/digest, and deterministic SHA-256.

GREEN implementation adds `RuntimeIdentity`, `sha256_file`, and `observe_runtime_identity`. It stores the resolved executable as canonical `python_executable` and separately records `requested_python_path`; it rejects profile/device/platform/version/architecture/resolution/digest/lock mismatches with named failures. No historical Linux schema was changed.

Validation: `git diff --check` passed; `python3 -m py_compile src/gate0/runtime_profile.py` passed. Focused pytest remains pending authoritative venv availability.
