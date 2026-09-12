# T00 sandbox-config downstream regression

Run/lane: `run-20260912-issue12` / `t00-sandbox-regression`
Branch: `agent/run-20260912-issue12/t00-regression`
Base SHA: `6bf1c0ca34006d34db020fd99483c56ce056de41`
Model/reasoning: `gpt-5.6-luna` / `medium`
Mode: candidate implementation; exclusive paths were the T00 config/schema,
config unit test, golden config, and this memo.

## Preflight and scope

- T00 and T01 remain accepted/canonical; this lane reopened only the concrete
  T04 dependency regression documented in the Issue 12 ledger.
- Gate-0 remains local-only and synthetic: no network, model/provider/cloud,
  archive/media execution, dependency changes, or package installation.
- Existing `.venv-gate0/` was used with Python 3.11.9 and pytest 8.3.3.

## Root cause

The accepted T00 sandbox object had `bwrap`/interpreter digests but omitted the
normative `argv_digest` and `mount_policy_digest` fields required by the T04
config-bound attestation comparison. T04 consequently failed on missing-key
access before producing attestation evidence.

## TDD evidence

- RED: added `test_sandbox_attestation_digest_fields_are_config_bound`; exact
  focused command failed with `KeyError: 'argv_digest'` (1 failed, 6 passed).
- GREEN: added both fields to the closed loader required tuple, JSON schema, and
  canonical default (zero SHA-256 placeholders), and refreshed the config
  golden digest. Focused command: `7 passed`.
- REFACTOR/regression: full synthetic Gate-0 suite command completed with
  `59 passed`; `git diff --check` passed.
- Verifier: `PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py
  --config --digests` exited 0 and emitted config digest
  `bd96cbc1c0874039c79a42a92dd8f15f2ebeff2a8de389fce5e2a8a2615b8bd2` and
  lock digest `bfe36fb15e17f245e9cd8f133e25d6939546c63d0ded7d11868b26bbd3c2e9ec`.

## Changed paths

- `config/gate0/default.json`
- `schemas/gate0/config.json`
- `src/gate0/config.py`
- `tests/gate0/unit/test_config.py`
- `tests/gate0/fixtures/golden/config.json`

## Handoff

Status: DONE. The parent should verify this commit, integrate it in
dependency-safe order, and rerun T04 focused tests because the fix changes the
canonical config digest.
