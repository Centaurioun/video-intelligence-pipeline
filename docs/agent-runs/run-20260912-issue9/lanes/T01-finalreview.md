# T01 final scoped re-review

Run/lane: `run-20260912-issue9` / `T01-finalreview`  
Reviewed fix range: `b2ba4a5..1dbf1d5` (implementation at `970a3ad`; `1dbf1d5` records the handoff)  
Review mode: scoped review against `T01-review.md` and `T01-rereview.md`; no implementation paths changed.  
Effective reviewer requirement: VERIFIED `gpt-5.6-luna` / `medium`.

## Verdict

`REJECTED` — the final fix does not resolve the load-bearing T01 contract
findings. It adds a required-key table and typed reference shape, but the
registered schemas remain generic, payload values are not type/enum validated,
the erratum discovery FK/cardinality contract is still not implemented, and
the validator rejects valid optional fields. The pytest RED/GREEN evidence is
also still unavailable.

## Prior finding disposition

### 🔴 Blocker — field-level schemas and value validation are still absent

**NOT ADDRESSED.** Every registered schema still has only a generic object
payload (`schemas/gate0/source_manifest.json:1`, same shape for all peers),
with no properties, required payload keys, nested types, enums, finite-number
constraints, or artifact-specific record type. `validate_record()` adds only a
Python key-set check (`src/gate0/contracts/validator.py:141-150`). Therefore a
source record can supply arbitrary wrong-typed values (for example
`byte_count="not-an-integer"`, `source_status="INVALID"`, or a string for
`stream_refs`) and still validate if the required keys and digest are present.
This fails the normative Section 9.2 field/type/enum/unknown-field contract
and the plan's field-level closure requirement.

### 🔴 Blocker — erratum discovery FK/cardinality/scope checks remain vacuous

**NOT ADDRESSED.** `validate_artifact_set()` only receives/compares two lists
of policy IDs (`src/gate0/contracts/validator.py:99-113`). It does not inspect
candidate policy records, source-manifest revisions, authorization rows, or
either discovery envelope. It cannot enforce one discovery decision, the exact
ordered revision scope, `purpose=DISCOVER`, `decision=ALLOW`, exact allowed
artifact types, duplicate/per-row decisions, expiration/revocation, or the
same scalar policy ID on both discovery envelopes required by
`docs/implementation-spec-v1.1.1-erratum.md`. The verifier's matching and
mismatching list fixture (`scripts/verify-gate0.py`) therefore proves only the
ad-hoc list helper, not the required cross-file FK graph.

### 🔴 Blocker — required/optional field matrix is incorrectly narrowed

**NEW/NOT ADDRESSED.** `PAYLOAD_FIELDS` is treated as both the required and
complete field set (`validator.py:141-148`). That rejects fields explicitly
marked optional in Section 9.2, including `custody`, `confidence`, `uncertainty`,
`adjudication_ref`, `selected_frame_id`, `raw_pts`, `normalized_pts`,
`decoder_ordinal`, `presentation_order`, `duplicate_reason`, and other
owner-specific optional fields. It also omits the erratum-required scalar
`policy_decision_id` from discovery-authorization rows (`validator.py:21`).
This means valid normative records fail closed while an invalid incomplete
contract is presented as complete.

### 🟡 Important — envelope validation remains incomplete

**PARTIALLY ADDRESSED.** `ArtifactRef` is now typed and its three fields are
checked, but `validate_envelope()` does not validate that `schema_version` is
the registered version, `created_at` is a valid timestamp, or the envelope's
`payload_digest` is lowercase 64-hex (`validator.py:79-81`; it checks only
length). It also does not bind the envelope payload digest to a supplied
payload, nor does `validate_record()` invoke envelope validation (the two are
separate contracts). These omissions leave digest and typed-envelope oracles
under-specified even after the shape correction.

### 🟡 Important — schema ID regex contradicts the normative ID syntax

**NOT ADDRESSED.** `identity.validate_opaque_id()` correctly uses the
normative `[a-z0-9][a-z0-9_-]{0,127}` syntax, but every registered schema still
requires a digest-shaped suffix (`^[a-z][a-z0-9]{0,31}_[0-9a-f]{32,64}$`). A
valid normative ID such as `revision_a-b` or `run_1_extra` is rejected by the
schema checker before the Python validator can accept it. The schema and
identity contracts must use one authoritative syntax.

### 🟡 Important — mandated pytest RED/GREEN evidence remains unavailable

**NOT ADDRESSED.** The T01 lane memo still records that `python` is absent and
the available `python3` has no `pytest` module. Compile/manual checks and the
verifier are useful but do not establish the plan-mandated exact pytest command
or durable RED → GREEN → REFACTOR execution.

## Checks performed

- Inspected the complete prior review and scoped rereview findings and the
  entire `b2ba4a5..1dbf1d5` range.
- Reviewed all 13 registered schema files, registry metadata, envelope/types,
  validator, identity, tests, verifier, and the updated T01 lane memo.
- Executed a direct Python probe against the implementation: generic payload
  values are not type-checked; `run_not-hex` is accepted by identity (as the
  normative syntax requires); and the artifact-set helper rejects only based
  on filename cardinality plus the ad-hoc ID lists.
- No implementation code was changed by this review.

## Required disposition

Return T01 to implementation. Replace the generic schemas with the complete
field-level owner contracts (including optional/null/enum/type rules), model
the erratum's discovery decision and authorization records, enforce the
candidate-record/envelope FK graph and cardinality/scope rules, reconcile all
schema/identity ID syntax, complete envelope digest/timestamp checks, and
record a real pytest RED/GREEN/REFACTOR run when the dependency is available.

