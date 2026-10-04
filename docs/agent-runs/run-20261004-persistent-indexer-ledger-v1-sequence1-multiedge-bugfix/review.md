# Independent Code Review — Sequence 1 Multi-Edge Ledger Fix

## Strengths

- The schema now treats `sequence` as a snapshot identifier: sequence 1 still requires `previous_snapshot: null`, later snapshots still require a committed predecessor reference, and the fixed ordered edge definitions allow either one- or two-edge snapshots ([schema](../../../schemas/orchestration/remaining-work-contract-transition-ledger.schema.json:44)).
- The validator no longer equates sequence number with edge count. It still rejects duplicate edge IDs and producer/candidate identities, competing successors, ordinal gaps, missing first edges, and broken predecessor chains ([remaining_work_contracts.py](../../../scripts/remaining_work_contracts.py:394)).
- Immutable Git provenance, approved B01/B02 producer/candidate identities, dependency evidence, registry-tip binding, and later-snapshot digest/prefix checks remain in the production validator ([remaining_work_contracts.py](../../../scripts/remaining_work_contracts.py:433), [remaining_work_contracts.py](../../../scripts/remaining_work_contracts.py:464), [remaining_work_contracts.py](../../../scripts/remaining_work_contracts.py:481)).
- The added regression uses the repository's approved B01/B02 evidence to validate a sequence-1 V1 → V2 → V3 history with a null prior snapshot; it also checks missing-middle rejection, sequence-1 prior-snapshot rejection, and unchanged-prefix acceptance for later snapshots ([test_remaining_work_contracts.py](../../../tests/scripts/test_remaining_work_contracts.py:97), [test_remaining_work_contracts.py](../../../tests/scripts/test_remaining_work_contracts.py:122), [test_remaining_work_contracts.py](../../../tests/scripts/test_remaining_work_contracts.py:207)). Schema-level cases cover the sequence-1 two-edge shape and later one-edge prefix shape ([test_contract_transition_ledger_schema.py](../../../tests/scripts/test_contract_transition_ledger_schema.py:131)).

## Issues

### Critical

None found.

### Important

None found.

### Minor

None found.

## Recommendations

- Run the focused tests in the Goal's managed Python environment before accepting the candidate. Attempted commands in this review checkout could not start because `pytest` is unavailable; see command evidence below.
- `git diff --check` completed successfully for the candidate diff.

## Behaviors considered and declined as outside scope

None. The review checked the requested duplicate edge/producer, ordinal/missing-middle, competing successor/fork, digest, immutable Git provenance, registry-tip, and history-rewrite behaviors against the changed production code and regressions.

## Assessment

**Ready to merge: With fixes.** No code defect was found in the reviewed diff, and the approved sequence-1 two-edge history is represented in the added validator regression. Focused execution evidence is still missing because this isolated checkout has no pytest installation; rerun the two targeted files in the Goal environment before accepting.

## Command evidence

- `git diff --name-only afdced28b96844150d19bfb832f73f98ef09f0c0 0f09d20f015e31b3a2933bb978b4bb7671a5a9e2`: four changed paths, limited to the schema, validator, and two targeted test files.
- `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py`: not run; shell reported `zsh:1: command not found: pytest`.
- `python3 -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py`: not run; Python reported `No module named pytest`.
- `git diff --check afdced28b96844150d19bfb832f73f98ef09f0c0 0f09d20f015e31b3a2933bb978b4bb7671a5a9e2`: passed.
