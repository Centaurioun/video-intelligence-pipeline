# T01 contracts review

Run/lane: `run-20260912-issue9` / `T01-review`  
Reviewed range: `55fa0fd2d608da626c076cc3b566b14f902dae85..9de52ea`  
Model/reasoning: VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`  
Write mode: review memo only; no implementation paths changed.

## Verdict

`REJECTED` — T01 is not spec-compliant. The exact 13-name registry exists, but
the registered schemas and validator do not implement the required contracts,
and the envelope shape is incompatible with the normative v1.1 annex.

## Findings

### 🔴 Blocker — registered schemas are placeholders and accept arbitrary records

The 13 registered schema files (for example
`schemas/gate0/source_manifest.json`, `policy_decisions.json`, and
`window_sample_manifest.json`) contain only `type: object` and
`additionalProperties: true`; they define no required fields, types, ID/status
namespaces, finite-number constraints, payload/envelope shape, or foreign-key
fields. `validate_record()` therefore accepts `{}`, arbitrary unknown fields,
wrong IDs/statuses/types, and non-finite values (the empty schemas do not reach
the canonical serializer). This directly fails implementation-spec §8 and
§9.2's required-field matrix and T01's RED/GREEN contract.

Evidence: `git show 9de52ea:schemas/gate0/source_manifest.json` (and each
peer schema); `src/gate0/contracts/validator.py:82-93`.

### 🔴 Blocker — artifact envelope is the wrong contract and is not validated by record validation

`ArtifactEnvelope` only emits `artifact_type`, `schema_version`,
`record_digest`, `payload_digest`, and `payload` (`src/gate0/contracts/types.py:11-27`).
The normative envelope requires `artifact_id`, `artifact_type`,
`schema_version`, `digest_algorithm`, `payload_digest`, `producer_attempt_id`,
`input_artifact_refs`, `policy_decision_id`, `retention_class`,
`availability_status`, and `created_at`; JSONL records additionally require
`record_id`, `record_type`, `record_schema_version`, `record_digest`, and
`payload`. `validate_record()` never invokes `validate_envelope()` and thus
does not enforce any digest/envelope fields at all.

Evidence: `src/gate0/contracts/types.py:11-27`,
`src/gate0/contracts/validator.py:41-51,82-93`,
`docs/implementation-spec-v1.1.md:281-305`.

### 🔴 Blocker — foreign-key verifier is vacuous and only handles one ad-hoc key

`validate_artifact_set()` checks only an optional `policy_decision_ids` list;
it does not validate the required cross-artifact IDs/digests or the v1.1.1
discovery decision scope/owner/FK rules. The verifier calls it with `{}`
(`scripts/verify-gate0.py:40-41`), so `--foreign-keys` passes without checking
any foreign key. The T01 test only exercises the ad-hoc missing-policy-ID
branch and cannot establish the required FK contract.

Evidence: `src/gate0/contracts/validator.py:54-66`,
`scripts/verify-gate0.py:26-48`, `tests/gate0/unit/test_schemas.py:26-30`;
erratum §Cardinality, scope, and foreign keys.

### 🟡 Important — opaque-ID implementation contradicts its own test and does not enforce digest-like IDs

The regex permits hyphens and arbitrary short suffixes
(`src/gate0/identity.py:10,28-31`). The committed test expects
`validate_opaque_id("run_not-hex")` to raise, but direct execution of the
reviewed commit returns `True`. The required pytest command could not be run
because this host has no `pytest` module; this contradiction is independently
reproducible with Python 3.14. The implementation must settle the intended
ID syntax against the normative lowercase ASCII contract and make the test
actually pass.

### 🟡 Important — TDD evidence is incomplete and RED/GREEN was not observed

The lane memo records `python` missing and `python3` lacking pytest, then
substitutes compile/manual assertions for the mandated pytest RED → GREEN →
REFACTOR cycle. The direct ID check above shows at least one committed test
would fail, so the manual checks cannot be accepted as GREEN evidence.

## Positive observations

- The registry enumerates exactly the 13 runtime artifact names in the required
  order and maps each to a schema path.
- Canonical serialization rejects non-finite floats and produces deterministic
  sorted UTF-8 JSONL bytes; envelope digest mismatch and unknown top-level
  envelope fields have basic negative checks.
- The implementation does not add a fourteenth runtime artifact.

## Required disposition

Return T01 to implementation for a complete machine-readable schema/validator
implementation, normative envelope and digest/FK checks, verifier fixtures that
exercise invalid records, and a real pytest RED/GREEN/REFACTOR run in an
environment with the declared test dependency. No T01 acceptance until those
blockers are fixed and reviewed.

