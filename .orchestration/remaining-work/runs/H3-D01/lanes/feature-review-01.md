# H3-D01 Feature Review — VERIFY

- **Disposition:** NEEDS_REPAIR (feature-level blockers found)
- **Lane:** H3-D01 / FEATURE-REVIEW-01
- **Exact base:** `ee376e50936be6859b4b08dbbf57dbd8642f36fd`
- **Exact candidate/head reviewed:** `afdbe45f3480ecd4fb04b9c3bd523089c596c838`
- **Diff range:** base..candidate, 8 commits, 23 changed paths
- **Changed product paths reviewed:** `src/gate1/canonical_json.py`, `src/gate1/contracts/{types.py,validator.py}`, all `schemas/gate1/*.json`, and `tests/gate1/unit/{test_canonical_json.py,test_schemas.py,test_contract_validator.py}`. Also inspected task Frozen Core, launch overlay/Atlas references, controller entrypoint, `docs/INDEX.md`, lane/sync protocols, and current canonical contract overview.
- **Focused verification:** `python3 -m compileall -q src/gate1` passed; `git diff --check <base> <candidate>` passed. Required focused pytest command did not start: `.venv-gate0/bin/python` is absent; fallback `python3 -m pytest ...` reports `No module named pytest`. No behavioral test result is claimed.
- **Problems:** 3 blockers below; no repo Problem IDs assigned in this review lane.
- **Blocker state:** Candidate should not converge until the listed validator/firewall gaps are repaired and focused tests pass.

## Findings

### BLOCKER — Extra descriptor fields can hide an undeclared changed axis

**Location:** `src/gate1/contracts/validator.py:181-190`

`common_fields` is the intersection of the two descriptor key sets. Any field supplied on both arms is compared, but an extra field present on only one arm is omitted from that intersection and never checked. For example, descriptors containing `extra_axis="A"` and `extra_axis="B"` respectively pass the one-axis loop when the declared axis remains `space_id`. `validate_comparison` accepts generic mappings/objects and does not apply JSON Schema itself, so the descriptor schema's `additionalProperties: false` is not an adequate guard here. A caller that invokes the validator directly can certify a compound comparison.

**Suggestion:** Require identical descriptor field sets (or validate each descriptor against the closed descriptor schema) before computing material-axis differences; add a regression with a field present on only one arm and a field differing on both arms outside the declared axis.

### BLOCKER — Renamed/nested unknown run-manifest data can carry labels past the firewall

**Location:** `src/gate1/contracts/validator.py:114-137`; schema constraint at `schemas/gate1/run_manifest.json:4-5`

The firewall checks label-like tokens in top-level keys and recursively scans each `candidate_production_inputs` item, but does not recursively inspect or reject other run-manifest values. An unknown neutral-named field such as `auxiliary_payload: {"metadata": {"quality_signal": "..."}}` is accepted by this function, even if it carries judgment-derived values; renamed/nested label fields avoid the token list as well. The run schema would reject unknown top-level keys if separately applied, but this path has no schema validation call or schema-validator integration in `src/gate1` (search found none). A direct validator caller can therefore pass label material as accepted candidate-run input.

**Suggestion:** Make the validator enforce the closed run-manifest allowlist itself and recursively reject label/judgment-bearing material in every candidate-production input path; alternatively make schema validation an unavoidable part of the public validation entrypoint. Add neutral-key and nested-value adversarial cases, including unknown input containers.

### BLOCKER — Representation space compatibility check is unreachable for schema-valid manifests

**Location:** `src/gate1/contracts/validator.py:196-203`; `schemas/gate1/run_manifest.json:4-5, 42-55`

The validator only checks `run_manifest["representations"]` when provided, but the closed run-manifest schema disallows that property. Therefore, a schema-valid run omits the only data the validator inspects to enforce representation `space_id` joins, and an incompatible representation cannot be rejected through the advertised manifest contract. Conversely, adding the property for validation makes the manifest schema-invalid. This leaves schema and semantic validation in disagreement on a core Frozen Core invariant.

**Suggestion:** Define a closed representation record/reference field in the manifest schema and corresponding type/validator contract, or remove the unreachable optional branch and enforce the canonical space join through a schema-valid typed input path. Test a valid and mismatched representation join through the same public validation flow.

## Non-blocking observations

- The REAL-mode refusal occurs before historical provenance inspection (`validator.py:150-155`) and appears consistent with current-authority denial.
- Policy validation checks ALLOW, revocation, expiry and descriptor-to-arm policy binding (`validator.py:68-99`).
- Synthetic manifest/descriptor backend and runtime claims are required to be `NOT_OBSERVED` (`validator.py:216-240`); schema alone is less strict, so the missing integrated schema/validator path should be resolved as part of closure.
- Registry/schema tests are structural assertions; they do not execute JSON Schema validation. The schema suite therefore does not currently prove runtime schema-validator agreement.
- No provider/network/promotion side-effect implementation was found in the reviewed Gate-1 foundation files. This review did not certify broader runtime behavior.
