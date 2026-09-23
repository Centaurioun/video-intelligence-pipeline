# V4 pre-runtime authorization RED lane

- Lane: `v4-auth-red`
- Base SHA: `3c7582ff325115129ad58f7baf9e8da149417f69`
- Executor policy: `gpt-5.6-luna` / `medium`
- Scope: tests only; no production edits.

## Delivered

Added `tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py`.
The tests patch `vip_fvs.cli._real_runtime` with a trap and assert that owner
authorization failures are raised before runtime acquisition for source,
revision, query, model, and index scope mismatches, expired and revoked
authorization, and insufficient operation scope. A valid owner authorization
case asserts that the runtime seam is reached.

## Verification

- `python3 -m py_compile tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py` — PASS.
- `git diff --check` — PASS.
- `pytest -q tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py` — NOT RUN: `pytest` is unavailable in this lane environment (`command not found`).

The negative tests are intentionally RED against the base because
`_prepare_real` currently invokes `_real_runtime` before validating these
owner fields. They become GREEN when the V4 pre-runtime authorization gate is
implemented.
