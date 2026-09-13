# Stage-A Python 3.14 Verification Audit

Run `run-20260913-macos-stage-a-py314-continuation`; integrated candidate SHA before this documentation closeout: `9078bb5`.

- Continuation focused tests: `188 passed` when run with the full `tests/gate0/unit` and `tests/gate0/integration` selection under the exact venv.
- Historical Gate-0 baseline environment (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0`): `202 passed`.
- Fresh verifier 1: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --config --digests --schemas --artifact-count 13`; exit 0; output `artifact_count=13`, `schemas=PASS`.
- Fresh verifier 2: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only --secrets --redaction --prohibited-artifacts --no-provider`; exit 0; all requested checks `PASS`.
- `git diff --check`: PASS. Tracked-secret scan: PASS. No model, wheel, venv, cache, synthetic binary, or credential is tracked.

The predecessor ledger/audit verifier conflict is resolved by the fresh command/output/exit evidence above. Initial certification identified missing resource/preprocessing evidence; one bounded remediation captured `hw.memsize`, `vm_stat`, `vm.swapusage`, and deterministic processor/preprocessing digests. Repeated receipts still compare equal after remediation. Authority, interface, and runtime certification findings are closed with no remaining blockers.
