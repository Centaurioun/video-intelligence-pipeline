# T00 sandbox alignment

- Run/lane: `run-20260912-issue12` / `t00-sandbox-alignment`
- Base SHA: `336a692c8076d0393bc3ec754958811b6722c9a4`
- Model/reasoning: `gpt-5.6-luna` / `medium` (verified effective)
- Scope: align canonical T00 sandbox config and golden digest with the literal Gate-0 launcher after concrete downstream T04 regression.
- Exclusive paths: `config/gate0/default.json`, `tests/gate0/unit/test_config.py`, `tests/gate0/fixtures/golden/config.json`, this memo.
- Constraints: local-only; no network, dependencies, model/provider/cloud access; do not alter schema/config loader.

## Preflight tuple

- Base SHA: `336a692c8076d0393bc3ec754958811b6722c9a4`
- Task: add config/launcher alignment assertions, observe RED, then minimally align canonical config and golden digest.
- Read scope: launcher, preflight implementation/tests, config loader/tests, canonical config/golden, plan/issue evidence.
- Write scope: exclusive paths above only.
- Expected acceptance: exact launcher path and mount lists; focused/full config tests and verifier pass; scoped commit.

## Execution evidence

- RED: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_config.py::test_canonical_sandbox_config_matches_literal_launcher_contract -q` failed as expected: configured `bwrap` differed from required `/usr/bin/bwrap`.
- GREEN: updated only the canonical config and golden config digest; no schema or loader changes.
- Focused GREEN: `... pytest tests/gate0/unit/test_config.py -q` -> `8 passed`; `... pytest tests/gate0/integration/test_preflight_egress.py -q` -> `12 passed`.
- Verifier: `... python scripts/verify-gate0.py --config --digests` -> matching config/lock digests, `runtime_feasibility=NOT_OBSERVED`.
- Available-suite regression: `... pytest tests/gate0/unit tests/gate0/integration -q` -> `72 passed`.
- The plan's exact `tests/gate0/unit tests/gate0/media tests/gate0/integration` command is not runnable in this checkout because `tests/gate0/media` does not exist; this is pre-existing and unrelated to the scoped change.
- `git diff --check` passed.
