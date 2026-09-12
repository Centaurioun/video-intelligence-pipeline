# Issue 11 remediation — FK/cardinality validator

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11-remediation` / `fk-validator` |
| Mode | `CANDIDATE_WRITE` |
| Base SHA | `c4aa220ba1b56e976771059d725f7ffedc963410` |
| Effective model | VERIFIED `gpt-5.6-luna` / `medium` |
| Owned paths | `src/gate0/contracts/validator.py`; this memo |

## Implementation

Replaced the rejected ad-hoc policy-ID-list check with typed candidate-set
validation. `validate_artifact_set` now requires the complete closed 13-file
mapping and rejects the old compatibility shape unless the second argument is
itself a complete typed candidate under `artifacts` (an ID list is never
accepted as FK evidence). The discovery graph checks:

* one resolved serialized `DISCOVER`/`ALLOW` decision for one-to-many scalar
  authorization rows;
* no embedded/copied policy decision in an authorization row;
* exact ordered non-empty source revision scope;
* exact `("source_manifest", "discovery_authorization")` allowlist;
* expiration and revocation fail-closed behavior;
* identical scalar decision IDs on both discovery envelopes when present;
* typed envelope input references, artifact-type ownership, and payload digest
  resolution (when envelopes are present); and
* closed operation-to-purpose mapping, including `HASH`/`PROBE` mapping to
  `DISCOVER` and rejection of discovery authorization for processing/read
  purposes.

The validator is intentionally independent of schemas/types owned by other
lanes and supports record wrappers (`payload`), JSONL lists, and the planned
`source_records`/`artifact_envelopes` wire forms.

## Verification

The frozen base contains no `tests/` implementation oracle or pytest runtime
for T01, so the authoritative pytest RED/GREEN sequence is `NOT_OBSERVED` in
this isolated lane. Performed checks:

```text
PYTHONPATH=src python3 focused valid + per-row FK + embedded-policy + purpose checks: PASS
python3 -m py_compile src/gate0/contracts/validator.py: PASS
git diff --check: PASS
```

## Interfaces recorded for integration

Schema/types lanes must preserve the 13 artifact filenames, scalar
`policy_decision_id` in authorization rows, ordered `source_records` revision
identity, and typed `artifact_envelopes` with `input_artifact_refs`. The
verifier should call `validate_artifact_set(candidate)` with the complete
candidate mapping, not with `policy_decision_ids` and
`available_policy_decision_ids` lists.

## Verdict

`CANDIDATE_READY` — focused cross-artifact checks pass; integration must run
the exact T01 pytest/verifier gates after schemas, fixtures, and caller wiring
are present.

## Follow-up fix

The integrated focused suite exposed an entry-point diagnostic-order defect:
`validate_artifact_set(ARTIFACT_FILENAMES[:-1], {})` reported the legacy typed
graph API error before checking the required 13-artifact closure. The validator
now performs cardinality/unknown-name validation first for sequence-shaped
legacy inputs, then applies the typed candidate-graph requirement.

Regression evidence:

```text
cardinality-before-typed-graph regression: PASS
python3 -m py_compile src/gate0/contracts/validator.py: PASS
git diff --check: PASS
```
