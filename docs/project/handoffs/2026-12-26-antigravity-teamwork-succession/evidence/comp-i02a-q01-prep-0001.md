# COMP-I02A-Q01 — Registry characterization execution preparation

**Campaign:** VIP-AUTONOMOUS-PRODUCT-COMPLETION-01  
**Authority:** VIP-COMPLETION-RUL-011  
**Status:** preparation only; no test execution authorized or performed.

## Proposed exact selector

After an applicable Q01 execution release and candidate review, run only:

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:experiments .venv/bin/python -m pytest -q -p no:cacheprovider --basetemp=/Users/yusuf/.codex/vip-autonomous-product-completion-01/q01-basetemp tests/vip_fvs/unit/test_personal_library_registry.py
```

Run from the verified I02A candidate worktree. Do not add `-n` or otherwise run tests concurrently in the same interpreter: this test temporarily changes process-local umask. The pytest `tmp_path` fixtures should keep SQLite databases inside the dedicated basetemp directory. Verify and preserve that directory as campaign-owned scratch; it is not a repository artifact.

## Environment and startup evidence observed

- The primary checkout has a read-only reusable interpreter at `.venv/bin/python`, a symlink to `/Users/yusuf/.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python3.13`; observed version `Python 3.13.18`.
- The same project environment reports `pytest 8.3.3` from `.venv/bin/pytest --version`. No dependency installation was performed.
- Targeted file discovery found no root `pytest.ini`, `pyproject.toml`, `setup.cfg`, or `tox.ini`. The applicable tracked conftest is `tests/vip_fvs/conftest.py`; it imports only standard-library modules and pytest and defines a non-autouse `guard_selected_source_io` fixture. No root `tests/conftest.py` or nested `tests/vip_fvs/unit/conftest.py` was found.
- The transferred test imports `sqlite3`, `os`, `stat`, `threading`, `pytest`, and `vip_fvs.personal_library_registry`. It uses temporary SQLite files and threads; the reviewer found no subprocess/network/provider path. The import path above is proposed but is not observed on a candidate, which does not yet exist.
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` avoids unrelated third-party pytest plugin autoload while preserving built-in pytest and repository conftest loading. `-p no:cacheprovider` prevents a repository-local pytest cache. These options still require later command-level confirmation under a separately approved run.

## Proposed proportionate controls

- Verify candidate HEAD/tree, both transferred blobs, exact two-path status, and clean source state immediately before and after execution.
- Use only the exact selector above; one interpreter, one test process, no parallel workers.
- Isolate basetemp beneath this campaign directory; do not write databases into the repository or operational personal state.
- No network is intended by the test; static import review supports that expectation, but a command alone does not enforce network isolation.
- Propose a 120-second wall bound and 60-second CPU bound for the one test process, plus a 1 GiB memory and 100 MiB scratch ceiling if the available local wrapper can enforce them without system-wide changes. Otherwise report each unenforced control explicitly rather than implying sandboxing.
- Preserve any failure evidence; no retry without a new bounded, evidence-supported decision.

## Blocking state

The native Codex thread tool returned `create_thread received invalid arguments` for three valid project/worktree creation attempts. Under repository guidance, the write lane is stopped because the wrapper did not produce a verifiable isolated worktree/base binding. Consequently there is no I02A candidate import-resolution evidence yet. No registry test was run.
