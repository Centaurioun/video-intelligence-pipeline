# COMP-I02A-Q01 corrected static preparation

**Ruling:** VIP-COMPLETION-RUL-012  
**Candidate:** `e1f41b043b684b537605b9bd81bc954fb0f5770e`  
**Mode:** preparation only; no test execution  
**Attempt requested:** 0 until a separate Q01 execution release

## Candidate and imports

- Candidate worktree: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a`
- Exact target test: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a/tests/vip_fvs/unit/test_personal_library_registry.py`
- Use `PYTHONPATH` containing only `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a/src`. The test imports `vip_fvs.personal_library_registry`; no `experiments` path is needed.
- Test imports are `sqlite3`, `os`, `stat`, `threading`, `pytest`, and the candidate module. The module itself imports only Python standard library modules.
- Static search found no subprocess, network, or external-service path. One test changes the process-local umask and restores it. Tests create SQLite DBs via `tmp_path`; there are no pytest parallel-worker flags. Run only this file in one process.
- Exact candidate blobs remain `21f5bae94ffae50d86feb301cfdae0154309246c` and `cf1b474e1d42e6e9ba034dd4252494c8389415d4`.

## Interpreter startup and pytest

- Absolute interpreter: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`, symlink to CPython 3.13.18 under `/Users/yusuf/.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python3.13`.
- `pyvenv.cfg` has `include-system-site-packages = false`.
- The only `.pth` file found in this environment is `distutils-precedence.pth`. It conditionally imports `_distutils_hack` when `SETUPTOOLS_USE_DISTUTILS=local`; it does not refer to project code or the network. No `sitecustomize.py` or `usercustomize.py` was found.
- Pytest 8.3.3 is already installed. `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` disables third-party plugin autoload. `tests/vip_fvs/conftest.py` imports pytest and defines a non-autouse source-I/O guard fixture; the selected test does not request it.
- No root `pytest.ini`, `pyproject.toml`, `setup.cfg`, or `tox.ini` was observed in prior prep. Candidate-side import resolution has not been executed.
- `PYTHONDONTWRITEBYTECODE=1` prevents `.pyc` writes. `-p no:cacheprovider` disables `.pytest_cache` writes.

## Temporary state and limits

- Proposed unique campaign path: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/q01-run-0001`; it was absent at preparation time. Pytest's `--basetemp` directs test DBs and temporary files there.
- Proposed wrapper command:

```sh
env PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a/src /bin/zsh -c 'ulimit -t 60; exec /usr/bin/perl -e "alarm 120; exec @ARGV" /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider --basetemp=/Users/yusuf/.codex/vip-autonomous-product-completion-01/q01-run-0001 /Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02a/tests/vip_fvs/unit/test_personal_library_registry.py'
```
 `ulimit -t 60` enforces a 60-second CPU ceiling; Perl `alarm 120` sends SIGALRM to terminate the process after 120 seconds wall time. No hard memory or aggregate scratch limit is available in this wrapper; the unique basetemp is the write boundary, not an OS sandbox. No network sandbox is active. Static source inspection found no intended network path.

## Execution acceptance and failure handling

Only after separate Q01 release: verify candidate HEAD/tree/blobs and clean status immediately before and after, run exactly the single selector above once with no parallel pytest workers, preserve stdout/stderr and exit status, and inspect only the named temp directory. Do not retry after failure without a new disposition. No test has been run in this preparation.
