# Task 14 adversarial transition-ledger coverage

Run identity: `vip-ledger-task14/tests`

Base: `d888ddbed37eada58bfdf041295f02afdef4d9fd` (tree `173b7339662b335b0a2724a36dfbd725276c4207`)

## Validation

Command:

```text
PYTHONPATH=src:scripts:.:/private/tmp/vip-ledger-task01-jsonschema-venv/lib/python3.14/site-packages /Users/yusuf/.venvs/video-intelligence-pipeline-gate1-pytest833/bin/python -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py
```

Result: **186 passed in 105.22s**. `git diff --check` passed.

## Adversarial and control coverage

The existing real temporary-Git fixtures cover missing intermediate edges, predecessor continuity, candidate tree and source-blob binding, exact producer/candidate binding, dependency generation and immutable overlay pinning, non-ancestor successors, mutable commit refs, competing successors, invalid digests, and registry-tip mismatches. The fixture creates actual commit/tree/blob objects and uses a configured local test Git identity.

Added explicit re-digested V2 and V3 result-forgery tests that leave candidate objects unchanged; wrong producer task and candidate commit tests; and a named non-ancestor successor test. Targeted mutation tests recompute ledger digests so their asserted refusal reason is not masked by digest failure.

Added coordinated attacks at both Atlas verification and launch preflight. Each first runs a valid V3 control to PASS, then updates the ledger result fingerprint, registry fingerprint, and Atlas pointer (plus C03 consumption in the verifier case) to the same forged value. The ledger digest is recomputed. Both refuse with `ledger_source_blob_mismatch`, without a digest-mismatch reason, while the actual source blob at the pinned candidate commit remains the original V3 blob.

Historical controls remain covered: authenticated B01 and B02 launch inputs at V1 pass; ordinary V1 and V2 downstream consumers are marked `DIRTY_BY_CONTRACT_DELTA`; reconciled V3 consumer passes. The verifier likewise accepts historical B01/B02 and rejects stale consumers.

## Scope

Changed only the three assigned test files and this unique evidence file. No product, Atlas, registry, ledger, schema, or fixture files were changed.
