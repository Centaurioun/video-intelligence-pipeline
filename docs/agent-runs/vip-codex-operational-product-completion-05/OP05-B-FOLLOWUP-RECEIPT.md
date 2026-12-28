# OP05-B Follow-up: Lock Compatibility and Manifest Discovery

## Scope and candidate identity

This follow-up is bound to base `2a6410f37ccb8f8da165106559bbc77a34d4fc83` (tree `2783bdb122e7f32275ded9688bf34947054abee3`). The lane already contains the lock-only remediation commit `766a8dea8a76da60bed9675b911da51e3758e004` (tree `688c4555e458e872cff48f23bfbbab319b91aa95`). This follow-up changed no source, test, or lock file; it adds only this receipt.

## Python environment inventory

Available interpreters were Python `3.11.15` and `3.14.9`. The initial inventory covered all 919 registered Git worktrees and found seven project `.venv` roots (deduplicating the `python`/`python3` aliases): four Python `3.13.18` environments and three Python `3.14.9` environments. The `3.14.9` worktree environments had pytest `9.2.0` and no MCP; the existing `3.13.18` project environments with pytest `8.3.3` had MCP, but were not used for this cross-version check. The `3.11.15` interpreter also had an existing separate fixture environment with pytest `8.3.3`, NumPy, Pillow, and jsonschema but no MCP. Thus no existing 3.11 or 3.14 environment met the lock and MCP requirements. No shared environment was mutated.

Created isolated lane environments for Python `3.11.15` and `3.14.9` using `uv 0.13.6`, then installed from the committed lock with hash enforcement:

```text
uv pip install --python <lane-venv-python> --require-hashes -r requirements/ci-synthetic.lock
```

Both installs exited successfully and resolved/installed 34 packages from the lock. Package registry access was used for routine test dependency installation. Common installed versions were: `mcp 2.3.0`, `mcp-types 2.3.0`, `pytest 8.3.3`, `jsonschema 4.26.0`, `Pillow 12.3.0`, `pydantic 2.14.4`, `pydantic-core 2.50.5`, `numpy` (version-specific below), `rpds-py` (version-specific below), `sse-starlette 5.0.0`, `starlette 1.11.2`, and `uvicorn 0.58.0`. The full package inventory is pinned with hashes in the referenced lock.

| Interpreter | NumPy | rpds-py | MCP import location |
| --- | ---: | ---: | --- |
| Python 3.11.15 | 2.4.6 | 2026.9.1 | isolated lane venv site-packages |
| Python 3.14.9 | 2.5.5 | 2026.12.2 | isolated lane venv site-packages |

## Targeted test result

The previously failing test passed in both isolated environments:

```text
PYTHONPATH=src:experiments:scripts PYTHONDONTWRITEBYTECODE=1 <lane-venv-python> -B -m pytest -q -rs tests/vip_fvs/integration/test_mcp_shared_parity.py::test_e12_and_e21_multi_query_cli_mcp_parity_fallback_and_refusals
```

- Python `3.11.15`: `1 passed in 3.00s`.
- Python `3.14.9`: `1 passed in 3.73s`.

The lock was installed with `--require-hashes` under both interpreters, exercising the platform and Python version markers. The earlier deterministic `uv pip compile --universal --python-version 3.11 --generate-hashes --no-header` regeneration with the five declared direct inputs (`pytest==8.3.3`, `jsonschema==4.26.0`, `numpy>=2.3,<3`, `pillow>=11.1,<13`, and `mcp==2.3.0`) matched the committed lock body byte-for-byte. No broad test suite was run.

## Exact manifest discovery

At the exact assigned base, the manifest auditor scans sorted files matching `tests/**/test_*.py`, excludes the manifest's `tests/gate3/` prefix, and compares that discovered set one-to-one with manifest paths. Command:

```text
python3 scripts/audit_active_synthetic_ci_manifest.py audit --repo-root <exact-base-worktree> --manifest <exact-base-worktree>/docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json
```

Result: `PASS: 312/312`, with no unclassified or dangling paths. The exact sorted manifest/discovery path set SHA-256 is `c6a427121c492b41addd441b5d558716d0c5148561824011dc22453e31203d81`.

The 312 modules partition as follows:

- `linux-synthetic-fast`: 190 across shards of 40, 26, 98, and 26 modules.
- `linux-synthetic-media`: 23.
- `linux-dedicated-workflow`: 69.
- `macos-native`: 2.
- `manual-qualification`: 28.

The 311/311 historical result reproduces at `e49139e5329d42b7023114fde17cad9994b3dd50` (tree `5d546f93a2ae3536306139a5d81ec11bc09885f3`). Its exact sorted path set SHA-256 is `d4c8f9a7ec6ec9ef5a163f34142a05c49f703cc3ce87e3838f5fc7d83cb97f67`. Comparing the two exact sets shows one added module, `tests/vip_fvs/unit/test_stream_hash_manifest_filter_rank1.py`, and no removed modules. Two existing modules were reclassified from manual qualification to Linux fast CI: `tests/gate1/integration/test_generated_cli.py` and `tests/scripts/test_verify_workspace.py`.

The 231/231 figure could not be tied to a repository artifact or command: searches of the current relevant receipts, testing docs, and workflow found no `231/231` or `PASS: 231/231` record. The current four fast shards plus media shard resolve to 213 paths; the remaining 99 are assigned to dedicated workflows (69), macOS native (2), and manual qualification (28), totaling 312. Without the source tree, filter, or command that produced 231, its intended discovery set and relationship to this 312-path audited set remain `NOT_OBSERVED`; no subset is inferred from the number alone.

## Changed paths and exclusions

Changed path in this follow-up commit: `docs/agent-runs/vip-codex-operational-product-completion-05/OP05-B-FOLLOWUP-RECEIPT.md` only. No source, test, lock, workflow, protected media, model, or provider operation was performed. CodeScene was not run.
