# R197 Runtime Bootstrap Remediation Receipt

## Disposition requested

`READY_FOR_R197_FINAL_ADOPTION_REVIEW`

This is a remediation candidate for the Principal Architect's final adoption review. It is not product qualification, formal certification, model execution authority, or canonical-main integration.

## Scope and identity

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task: `VIP07-R197-RUNTIME-BOOTSTRAP-HARDENING`
- Required base: `8859646249c72a506c629c26513b1053adfb0b40`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Writable paths used: `scripts/vip-runtime-bootstrap.py`, `tests/scripts/test_vip_runtime_bootstrap.py`, `docs/architecture/PERSISTENT_RUNTIME_FOUNDATION.md`, and this receipt.
- No dependency lock, product retrieval, historical R195/R196 receipt, or canonical-main product code was changed.

## Remediations

- Validate the exact expected runtime ID, lock commitment, environment location, and interpreter path before subprocess execution. The interpreter must be at that environment's `bin/python`; a symlink target is restricted to uv's managed Python root. Out-of-root and symlink-escape cases are refused before invoking subprocesses.
- Accept only the tracked, byte-for-byte approved runtime profile; CLI config, registry, and runtime-root overrides were removed.
- Package recovery uses a constructed minimal environment, fixed PyPI index, project-local uv cache and staging directory, and disables ambient uv configuration. Model fetching bypasses ambient proxies and rejects non-HTTPS or non-allowlisted redirects.
- Validate runtime paths and lock/cache/staging/registry destinations against the fixed persistent root. A missing registry is reconstructed from the profile's canonical model and environment paths. Read-only verification does not write it; explicit recovery can persist discovery state before resuming repair.
- Create nested parents before staging nested artifacts, verify the complete candidate with the normal model verifier before publication, and inspect all 48 package pins in the exact dependency lock.
- Existing published environments are not replaced on failed recovery; publication remains versioned and registry updates atomic.

## Verification

- TDD: R197 regressions were run red before the implementation changes. The observed red included the previously accepted alternate artifact manifest, environment escapes reaching or failing before expected checks, absent transitive-lock parser/reconstruction behavior, and incomplete recovery guards. R196's chronological pre-implementation RED remains `NOT_OBSERVED` as recorded in its receipt.
- Focused suite: `python3 -m unittest tests.scripts.test_vip_runtime_bootstrap -q` — 23 tests passed.
- Static checks: `python3 -m py_compile scripts/vip-runtime-bootstrap.py` and `git diff --check` passed.
- Actual model-free bootstrap: `python3 scripts/vip-runtime-bootstrap.py` twice returned `READY_MODEL_FREE`. The model inventory was `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; the environment reported Python `3.13.18`, Darwin arm64, all 48 exact package versions, dependency consistency and MPS availability. Both outputs explicitly report `model_load: NOT_PERFORMED` and `inference: NOT_PERFORMED`.
- Local registry SHA-256 before and after both read-only invocations remained `480c8a40db7ca3b9b6366bd475a14129230f3af3c7692a41b10c9c6104e5c35a`.
- `pytest` was unavailable in both the host Python 3.14 and registered runtime. The standard-library unittest suite above was used; no package was installed to run pytest.

## Limits and remaining adjudication

No model weights were loaded; no inference, real-media access/indexing, provider/cloud request, model download, production activation, Gate promotion, or canonical-main integration occurred. This verifies bootstrap hardening and current model-free readiness only. Model compatibility under actual loading, semantic retrieval, pilot corpus permission, and evaluation authority remain unestablished and require their applicable future directives.

The Architect's R197 findings were implemented within the exact authorized file scope. Candidate SHA, tree, remote checkpoint, and independent final adjudication are recorded after checkpointing and sent directly through the existing Architect conversation.
