# Lane RC1-A evidence index

Base `CERTIFICATION_SHA`: `32eb36438149ed307f8044425005838bf0c2c1f3`
Lane: `RC1-A` (authority / spec compliance). Certifier: fresh sealed static certifier RC1-A.
Run ID: `run-20260915-gate3-static-recert-v1`.

All probes are read-only: they construct objects from the frozen `src/gate3/**` only, write fixtures into
a temporary directory, and modify no tracked path. They derive the repository root from `__file__`, so
they can be run from any working directory.

| Probe | Reproduces |
| --- | --- |
| `probe_fr02_ctts_reorder.py` | container measurement of the `ctts_reorder_signed` fixture; finding C-1 |
| `probe_fr02_reorder_refine.py` | a reordered source cannot be refined; `PtsTable` refuses; finding C-1 |
| `probe_fr07_candidate_identity.py` | receipt accepts a non-candidate SHA as candidate identity; finding B-1 |

Run:

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/lanes/RC1-A-authority-spec
export TMPDIR=$PWD/.lane-tmp && mkdir -p "$TMPDIR"
L=docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-A
/opt/homebrew/bin/python3 "$L/probe_fr02_ctts_reorder.py"
/opt/homebrew/bin/python3 "$L/probe_fr02_reorder_refine.py"
/opt/homebrew/bin/python3 "$L/probe_fr07_candidate_identity.py"
```

Focused `unittest` reproduction paths for the two BLOCKER findings:

```
# B-1: receipt candidate identity (the two modules whose fixture manifests set
#      idempotency_key == the selected candidate SHA, masking the defect)
PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest -v tests.gate3.test_fr07_receipt_claimability
PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest -v tests.gate3.test_fx_fr07_manifest_completeness

# B-2: FR-15 full chain does not reach a positive receipt
PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest -v tests.gate3.test_fr15_full_chain
```

Full-frozen-suite baseline for this certification:

```
$ PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 486 tests in 2.513s

OK (skipped=1)
```

The one skip is `test_suite_budget.T.test_persisted_evidence_if_present`
(`authoritative runner not executed in this workspace`), which is the correct behaviour for a lane that
is forbidden to run `bash scripts/run-gate3-suite.sh`.
