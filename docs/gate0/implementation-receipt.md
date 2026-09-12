# Gate-0 T00–T11 synthetic implementation receipt

## Scope and boundary

This receipt records local, synthetic verification for the bounded Gate-0
implementation authorized by Issue #12. No real archive or media run, model
download, model/provider inference, cloud call, external network egress,
Google Drive materialization, or later Gate 1–3 execution was performed.
Those runtime, model-feasibility, archive-scale, and host-enforcement facts
remain `NOT_OBSERVED`.

The run contract retains exactly 13 persisted result artifacts. The canonical
control input `config/gate0/default.json`, schemas, fixtures, logs, temporary
files, and this receipt are not runtime result artifacts. `policy.json` is not
a result artifact and is not accepted as a second policy control path.

## Observed checks

The following evidence was observed in the Issue #12 implementation lanes and
revalidated by the T11 lane where noted:

| Area | Evidence state |
| --- | --- |
| T00 configuration/lock contract | ACCEPTED and canonical from Issue #11; downstream regression checks remained green |
| T01 IDs, canonical serialization, envelopes, and 13-artifact schemas | ACCEPTED and canonical from Issue #11; downstream regression checks remained green |
| T02 inventory/authorization | focused and cumulative synthetic tests passed in its lane |
| T03 split/labels | focused and cumulative synthetic tests passed in its lane |
| T04 policy/egress | synthetic policy/egress checks passed; host runtime enforcement remains `NOT_OBSERVED` |
| T05 temporal extraction | seven-fixture temporal oracle checks passed; real decoder/media behavior remains `NOT_OBSERVED` |
| T06 representation arms | synthetic metadata/semantic seams passed; model feasibility/inference remains `NOT_OBSERVED` |
| T07 ranking | deterministic synthetic ranking checks passed |
| T08 evaluation/report | synthetic metrics/decision checks passed; malformed mapping/origin/time-base/uncertainty evidence now fails closed as protocol-invalid and report metrics are digest/owner bound |
| T09 lifecycle/rollback | synthetic retry, invalidation, retention, and rollback checks passed |
| T10 repeatability/CLI/verifier | synthetic repeatability and verifier checks passed; partial or malformed comparison maps fail with exit 20; legal non-repeat stages remain explicit `NOT_OBSERVED`; host enforcement remains `NOT_OBSERVED` |
| T11 acceptance projections | exact seven-entry catalog, six minimum roles, closed 13-artifact inventory, no duplicate policy path, and receipt-boundary checks passed |

The T11 acceptance test is a projection over checked-in contracts and
synthetic inputs. It does not claim that real runtime execution occurred.

Final integrated-main observations at SHA `e49265b`:

- `.venv-gate0/bin/python --version`: Python 3.11.9; pytest 8.3.3; `pip check` reported no broken requirements.
- `PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q`: `143 passed`.
- Full synthetic Gate-0 verifier with deny-network, schemas, structural foreign keys, exact artifact count, secrets, redaction, prohibited-artifact, no-provider, repeatability, and comparison-closure flags: all PASS; `artifact_count=13`.
- `git diff --check`: PASS; `bash scripts/verify-workspace.sh`: PASS.
- Whole-branch recertification: policy/security PASS; specification and determinism/test certifiers NEEDS_WORK on remaining launcher process-boundary attestation and verifier/stage-order contract gaps. No further remediation generation was authorized.

## Reproducibility

Use the repository-local Python 3.11.9 environment and no package
installation or network access:

```text
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13 --synthetic-only
```

The final pushed-state check remains a synchronization property and is
recorded in the Issue #12 ledger after the non-force push. Host bwrap/Python
process-boundary execution, model/provider feasibility, and real archive/media
execution remain `NOT_OBSERVED`.
