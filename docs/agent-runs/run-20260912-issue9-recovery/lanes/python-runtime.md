# Python-runtime recovery lane

## Preflight tuple

`run_id=run-20260912-issue9-recovery; lane_id=python-runtime; branch=agent/run-20260912-issue9-recovery/python-runtime; base_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4; head_sha_at_start=594fa1930fee995d5449a23af3f5461b8d0edcd4; model=gpt-5.6-luna; reasoning=medium; mode=REVIEW_ONLY`

Working tree was clean at lane start. This lane writes only this memo.

## Scope and network boundary

Inventory was limited to already-present local interpreters, virtual environments,
uv/pip caches, and the local Docker client. No package index, network request,
package download, container pull, or provider request was performed. Offline uv
resolution/install commands used `UV_NO_CONFIG=1` and `--offline`; installation
was into disposable `/tmp` virtual environments, not the repository.

## Existing runtime inventory

| Resource | Observation |
|---|---|
| `/opt/homebrew/bin/python3` | Python 3.14.7; `pytest` is not importable. |
| `/Users/yusuf/.local/bin/python3.12` | Python 3.12.13 (uv-managed); `pytest` is not importable. |
| `/Users/yusuf/.local/share/uv/python/cpython-3.11.15-macos-aarch64-none/bin/python3.11` | Existing Python 3.11.15 interpreter. |
| `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` | Existing project venv, Python 3.14.7; no pytest executable/module. |
| `pyenv`, `conda` | Not installed/on PATH. |
| Homebrew | `python@3.14` 3.14.7 only; no 3.11 formula installed. |
| Exact Python 3.11.9 | Not observed in uv's installed list or checked system/Homebrew paths. |
| Docker | Client exists, but daemon/socket is unavailable; no local image inventory was available. |

`uv python list` reported installed runtimes for 3.10.20, 3.11.15, 3.12.13,
and 3.14.7 (plus system 3.9.6), but no 3.11.9. The repository currently has
no `requirements/gate0.lock` and no `tests/gate0/` directory at this base.

## Offline pytest capability probe

The local uv cache can resolve pytest and its dependency closure without egress:

```text
pytest==9.1.1
iniconfig==2.3.0
packaging==26.3
pluggy==1.6.0
pygments==2.21.0
```

Fresh disposable venv probes, both strict-offline, succeeded:

```text
Python 3.11.15 + UV_NO_CONFIG=1 uv pip install --offline pytest
Installed 5 packages in 4ms
pytest 9.1.1

Python 3.14.7 + UV_NO_CONFIG=1 uv pip install --offline pytest
Installed 5 packages in 9ms
pytest 9.1.1
```

The T01 declared focused command is therefore runnable once T01 files exist,
using a local 3.11.15 venv and the cached pytest wheel set:

```bash
python -m pytest tests/gate0/unit/test_identity.py \
  tests/gate0/unit/test_canonical_json.py \
  tests/gate0/unit/test_schemas.py -q
```

It is not runnable at this base because the test paths and implementation are
absent, not because pytest cannot be established offline.

## Contract interpretation / handoff

The canonical plan names Python 3.11.9 as the planned/pinned runtime and also
declares the runtime shape as `Literal["3.11.9"]`. That exact interpreter was
not observed locally. Separately, an existing strict-offline cached Python +
pytest environment is demonstrably available (Python 3.11.15, pytest 9.1.1).

**Lane verdict:** `PYTEST_AVAILABLE_OFFLINE; EXACT_PINNED_PYTHON_3.11.9_NOT_OBSERVED`.

Main-agent ruling is required on whether the exact 3.11.9 pin is an environment
gate (which would block implementation) or whether the authorized test gate may
use the existing 3.11.15 interpreter while preserving the declared runtime
validation for T00. No production or test behavior was changed by this lane.

