# H3-B05 Identity and Processor Binding v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. This is the B-AUX contract/schema/verifier-support package only; canonical H3-B05/T5 execution remains with the assigned Remaining-Work controller.

**Goal:** Add strictly versioned T1/T2/T3/T4/T5 identity and processor-binding contract support for the exact `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION` purpose while preserving every v1 artifact and dispatch behavior.

**Architecture:** Add closed v2 JSON Schemas and a small Python support package for strict byte parsing, domain-separated canonical digests, record-edge validation, processor-binding validation, and typed preflight/refusal results. Keep each evidence record immutable and separate subject identity, predecessor records, final identity, owner attestation, four independent gates, and aggregation. The existing Manifest-v2 plan continues to own its manifest parser, file-set verification, staging, and publication; this plan adds only the B05 identity/processor preflight and consumes Manifest-v2 evidence through a versioned input/result contract.

**Tech Stack:** Python 3; JSON Schema Draft 2020-12 validated with `jsonschema==4.26.0` using `Draft202012Validator` and `FormatChecker`; standard-library `json`, `hashlib`, `decimal`, `base64`, `unicodedata`, and `dataclasses`; pytest; repository `src/gate0/canonical_json.py` conventions after strict raw-byte validation. `jsonschema` is a test/development validation dependency only; it is not an approved runtime dependency and must not be added to product/runtime dependency manifests without separate authority.

**Spec:** `docs/superpowers/specs/2026-10-06-h3-b05-identity-processor-binding-v2-design.md` at base `bf04ee5f461085adadbcc32b54aa5f40d6e64dc5`; controlling owner decision `docs/decisions/2026-10-06-b05-identity-processor-owner-decision.md` at `94626d7bc79194230703adcd9e806fe29bf8a4b2`.

## Global Constraints

- Preserve all v1 schemas, records, readers, writers, plans, and historical results byte-for-byte; exact version dispatch only, no reinterpretation, upgrade, fallback, or down-conversion.
- The only supported purpose literal is `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`.
- Use recursively closed objects, strict UTF-8 without BOM, duplicate-key rejection at every depth, rejection of NaN/Infinity/non-finite numbers, exact JSON types (booleans are not integers), and schema/null/cross-record validation before canonicalization.
- Canonical bytes are UTF-8, Unicode-preserving, sorted object keys, preserved arrays, compact `,` and `:` separators, finite numbers only, and no final LF; do not normalize arbitrary identity strings.
- Use the exact domain strings and complete-record payloads in spec §3.2. Keep processor binding, Manifest `processor_digest`, image preprocessing digest, semantic-space identity, full Manifest digest, and candidate outputs distinct.
- Recompute `space_id` from the exact nine semantic-space fields and reject mismatch. For the one-file v1 subject only, `weights_sha256` equals raw weight content SHA-256; refuse multiple semantic weights or weight-set-digest substitution.
- Processor v1 admits only `CLOSURE_COMPLETE`; `EXACT_VERSION_FALLBACK_INCOMPLETE` and any unavailable authenticated same-execution proof fail closed. Do not invent signature-key trust, key provenance, or dynamic/native dependency-closure rules; absent separately governed verifier support must remain `NOT_OBSERVED`/refused.
- Manifest runtime mapping selects exactly one component and requires exact name, version, revision, and implementation-digest equality. Null/unobserved required source values refuse; no aliasing or aggregation.
- Pre-identity failure returns only `b05-pre-identity-refusal.v2` (`REFUSED`, stage, refusal code, code-specific details); it emits no identity, gate result, aggregation, or admission result. After identity construction, gate/criteria failures remain identity-bound and aggregate to `NOT_ADMITTED`.
- Corrections create immutable successor records and a new final identity. Trust/license records contain no final identity or embedded owner attestation; owner attestation is post-identity and excluded from the final identity digest.
- Keep the four gates independent: `PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, and `LICENSE_USE`. All bind the same non-null final identity and exact purpose. No gate implies another.
- B-AUX does not calculate candidate-224 identity/admission, dispatch canonical H3-B05/T5, edit Atlas/main/controller authority, acquire/download models, call providers, access protected/archive media, deploy, redistribute, or promote a Gate.
- Follow the bounded Manifest-v2 implementation plan at commit `734d85b9bbb7e975af231240488907135fbd2856`; do not duplicate or replace it. Consume its T4 integrity output only as Manifest-v2 evidence.

## Review Focus

- Strict byte/parser rejection before any identity or canonicalization: tests cover invalid UTF-8, BOM, malformed JSON, recursive duplicate keys, non-finite values, unknown fields, and bool-as-integer; pin in Task 1.
- Digest-domain and cycle confusion between subject, trust/license complete-record digests, final identity, attestation, gates, and aggregation: tests cover exact preimages, changed-purpose and changed-byte successors, and excluded fields; pin in Task 2.
- Pre-identity refusal incorrectly becoming a gate failure or `NOT_ADMITTED`: tests assert refusal-only shape and absence of identity/gate/aggregation/admission keys; pin in Task 4.
- Processor closure and Manifest mapping falsely passing on similarity, aliases, partial evidence, unresolved resize semantics, or untrusted envelope: tests require exact same-execution equality and `CLOSURE_COMPLETE`, otherwise `NOT_OBSERVED`/refusal; pin in Task 3.
- T5 dispatch or aggregation succeeding from incomplete, duplicated, mismatched, or non-independent gates/attestation: tests validate four unique identity-bound gate records and refuse pre-identity input as a request; pin in Task 4.

---

## Repository File Structure and Responsibilities

| Future path | Responsibility | Exclusive ownership |
|---|---|---|
| `schemas/b05-identity-processor-v2/` | Versioned closed schemas for subject, processor binding, trust, license, final identity, owner attestation, gate results, aggregation, pre-identity refusal, T4 inputs/results, and T5 request/results. No v1 schema is edited. | Task 1 schema writer, then frozen. |
| `src/b05_identity_v2/types.py` | Versioned shared Python contract types, exact fields, enums, and discriminated results consumed by Tasks 1–4. | Task 1, then frozen. |
| `src/b05_identity_v2/strict_json.py` | Strict UTF-8 and JSON byte parsing, recursive duplicate-key and finite-number checks. | Task 1. |
| `src/b05_identity_v2/schema_validation.py` | `jsonschema==4.26.0` Draft 2020-12 adapter; stable validation results and typed errors. | Task 1, then frozen. |
| `src/b05_identity_v2/canonical.py` | Typed canonical JSON bytes and domain-separated SHA-256 helpers. | Task 2. |
| `src/b05_identity_v2/processor_binding.py` | Processor payload/conditional validation, authenticated-envelope structural equality, Manifest component mapping, fail-closed closure disposition. | Task 3. |
| `src/b05_identity_v2/records.py` | Subject recomputation, immutable trust/license records, final identity, owner attestation, gate and aggregation graph validation. | Task 4. |
| `src/b05_identity_v2/preflight.py` | T4 readiness/refusal and T5 input preflight contracts; never dispatches canonical execution. | Task 4. |
| `tests/b05_identity_v2/test_strict_json.py`, `test_schema_validation.py`, `test_canonical.py`, `test_processor_binding.py`, `test_records.py`, `test_preflight.py` | Synthetic-only behavior, adversarial, compatibility, schema validation, and exact golden-vector tests; no model/runtime loading. | One test module per task as listed below. |
| `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-contract-map.json` | Durable path/schema/interface map linking T1–T5 successor identifiers to this package. | Task 1, updated additively only by the integrator. |
| `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-golden-vectors.json` | Complete synthetic canonical bytes, domain bytes, preimage hex, and expected digest for subject, trust, license, final identity, and processor binding. | Task 2. |
| `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json` | Spec attack case to exact test-name and task mapping, including Manifest-v2 consumed seam. | Task 1, frozen with final plan. |

The exact Manifest-v2 baseline remains `docs/superpowers/plans/2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md` and its `docs/agent-runs/run-20261005-h3-b05-manifest-v2-plan/test-matrix.json`, both at commit `734d85b9bbb7e975af231240488907135fbd2856`. That plan owns `experiments/persistent_local_index/model_release_manifest.py`, `experiments/persistent_local_index/protected_model_release.py`, its schemas, CLI, and file-set tests. Do not add or edit those paths in this plan. T4 adapter consumes only the exact versioned manifest verifier result/schema, once its API is frozen by that plan; until then the B05 preflight reports the Manifest input as `NOT_OBSERVED` and refuses.

### Frozen shared type and discriminant contract (`src/b05_identity_v2/types.py`)

Task 1 creates this module before Tasks 2–4 and freezes it with the contract map. Use Python 3 standard-library `dataclasses`, `Enum`/`Literal`, `Protocol`, `TypedDict` or equivalent explicit immutable records; do not use untyped `Any` or open dictionaries as cross-task contracts. Exact shared records: `AuthenticatorVerifier.verify_envelope(envelope: AuthenticatedExecutionEnvelope) -> AuthenticatorVerificationResult(status: VERIFIED|INVALID|NOT_OBSERVED|UNRESOLVED, key_ref: str | None, covered_fields: tuple[str,...], reasons: tuple[closed codes,...])`; `AuthenticatedExecutionEnvelope` has the exact design §4.1 fields: `schema='b05-same-execution-evidence.v1'`, `execution_id`, `package_identity`, `exact_version`, `distribution_build_identity`, `artifact_inventory_digest`, `use_state=USED|NOT_USED|NOT_OBSERVED|UNRESOLVED`, and `authenticator={scheme,key_id,signature}`; the signature omits only its own value from signed bytes. `ProcessorBindingInput` contains validated `payload`, optional verifier, inventory, and Manifest projection/result references; `SchemaValidationFailure` wraps only stable `schema_id` and sorted `SchemaViolation` values; `ValidationResult` is as defined in Task 1; `ManifestComponent(component_id: str, name: str, version: str | NOT_OBSERVED, manifest_runtime_revision: str | NOT_OBSERVED, implementation_digest: str | NOT_OBSERVED)`; `ManifestRuntimeProjection` is exactly `{selected_component_id: str, name: str, version: str, revision: str, implementation_digest: str}`; `ArtifactInventoryEntry(path: relative POSIX path, role: enum, sha256: lowercase 64-hex)`; `ProcessorBindingValidation(status: PASS|FAIL|NOT_OBSERVED|UNRESOLVED, processor_binding_digest: lowercase 64-hex | None, reasons: tuple[closed refusal-code enum,...])`; `SubjectIdentityResult(status: VALID|REFUSED, subject_identity_sha256: lowercase 64-hex | None, refusal: PreIdentityRefusal | None)`; `FinalIdentityResult` has corresponding final identity and digest fields; `GateResult(status: PASS|FAIL|NOT_OBSERVED|UNRESOLVED, gate_id: one of four IDs, candidate_identity_sha256: required lowercase 64-hex, purpose: exact literal, checks: gate-specific closed boolean map)`; `GateSetResult(status: VALID|INVALID, results: exactly four uniquely keyed GateResult records, errors: tuple[closed codes,...])`; `AggregationResult(status: ADMITTED|NOT_ADMITTED, candidate_identity_sha256: required lowercase 64-hex, purpose: exact literal)`; `PreIdentityRefusal(schema='b05-pre-identity-refusal.v2', status=REFUSED, stage: closed enum, refusal_code: one of `PROCESSOR_BINDING_CHECK_FAILED`, `MANIFEST_V2_CHECK_FAILED`, `SOURCE_TRUST_CHECK_FAILED`, `LICENSE_USE_CHECK_FAILED`, `REQUIRED_EVIDENCE_NOT_OBSERVED`, `INPUT_UNRESOLVED`, or the schema-specific strict-JSON/schema/cross-record refusal codes, details: refusal-code-specific closed payload)`; `T4InputBundle(manifest_result: ManifestVerifierResultV2 | NOT_OBSERVED, other_inputs: typed schema-instance refs)`; `T4Ready(status=READY, validated_input_refs: tuple, dispatch_performed=False)`; `T5PreflightResult(status=READY|NOT_ADMITTED, candidate_identity_sha256: required lowercase 64-hex, purpose: exact literal, aggregation: AggregationResult | None, dispatch_performed=False); it has no refusal field. A pre-identity failure returns only `PreIdentityRefusal`, never a T5 result. Every T5 result is identity-bound; failed post-identity checks use `NOT_ADMITTED` with the same identity and purpose. Result discriminants are closed: input/schema/cross-record failure before final identity => refusal-only `PreIdentityRefusal`; successful final identity followed by any gate/check failure => identity-bound `NOT_ADMITTED`; missing Manifest API/evidence => `NOT_OBSERVED` and pre-identity refusal; no transition maps refusal to gate failure or vice versa. `T4Ready` and `T5PreflightResult` expose no callback/dispatcher. The exact per-schema check keys are those in design §4.2.1.

The exact Manifest input mapping remains deliberately unavailable: the immutable Manifest-v2 plan SHA above defines a release verifier and evidence result concept but does not freeze a result schema/version or field list. Record `ManifestVerifierResultV2` as `NOT_OBSERVED` until the Manifest-owning plan freezes that API; then pin the schema/version and field-to-`ManifestComponent`/projection mapping here in an authorized plan successor before implementation.

Read-only compatibility inputs, with exact provenance, are:

- T1 policy decision and map: `docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md` and `docs/agent-runs/run-20261005-h3-b05-trust-license-t1-policy-contract/contract-map.json` at `cab6a51e9018330012c77d495ddcc9b0955a9e8f`.
- T2 v1 schema/record: `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json` and `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root-record.json` at `007049681d9fb24133f9a1d8bd626eef58829053`.
- T3 v1 schema/record: `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json` and `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition-record.json` at `67a0a405c436395f9d38e767479d8b8bce3044e2`.
- T5 current plan: `docs/superpowers/plans/2026-10-05-h3-b05-source-trust-license-implementation-plan.md` at `e94e1125630836ada8ef219305da47f9e6ba8b27`.
- Approved design review: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/design-independent-review-008.md` at `083fc35961f8c8f8233de44e36bd0d86266c0fe8`; exact verification: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/design-exact-verification-003.md` at `2a9b7bcfc7e04a35a03eca775bccbb3d9e8552fc`.
- Runtime policy: `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md` at base `bf04ee5f461085adadbcc32b54aa5f40d6e64dc5`.

## Ordered Implementation Tasks

Future implementation starts from a fresh accepted execution base and isolated exclusive write domains. For every behavior test, first run it against pre-implementation code and confirm the named assertion fails; import/collection/environment errors are not RED. Use only synthetic in-memory/temporary fixtures. Commands below are the exact focused targets; use `python3` with pytest available in the authorized project environment. No model loading or network access is part of any command.

### Task 1: Add strict parser, closed v2 schemas, and contract map

**Files:**

- Create: `src/b05_identity_v2/__init__.py`
- Create: `src/b05_identity_v2/types.py`
- Create: `src/b05_identity_v2/strict_json.py`
- Create: `src/b05_identity_v2/schema_validation.py`
- Create: `schemas/b05-identity-processor-v2/` with one Draft 2020-12 schema per successor record identified in design §5: `subject-identity.v2.json`, `processor-binding.v1.json`, `source-trust-root.v2.json`, `license-disposition.v2.json`, `admission-candidate-identity.v2.json`, `owner-attestation.v2.json`, `admission-gate-result.v2.json`, `admission-aggregation.v2.json`, `pre-identity-refusal.v2.json`, `identity-processor-preflight.v2.json`, `identity-processor-verifier-input.v2.json`, `identity-processor-verifier-result.v2.json`, `admission-preflight.v2.json`, `admission-request.v2.json`, and `admission-result.v2.json`.
- Create: `tests/b05_identity_v2/test_strict_json.py`
- Create: `tests/b05_identity_v2/test_schema_validation.py`
- Create: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-contract-map.json`
- Create: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json`
- Read-only: design §§1–5 and exact T1/T2/T3/T5 source refs listed above.

**Consumes:** raw input bytes, schema-ID registry mapping each stable `schema_id` to exactly one local Draft 2020-12 JSON schema, and the shared discriminants in `types.py`. Schema test matrix covers all fifteen named schema files individually (subject identity, processor binding, source trust, license disposition, final identity, owner attestation, gate result, aggregation, pre-identity refusal, T4 preflight, verifier input, verifier result, T5 preflight, admission request, admission result): each gets at least one valid and one invalid instance, and every conditional branch gets both accepting and rejecting instances. Add exact gate checks-key-set cases for each of PROCESSOR_BINDING, MANIFEST_V2, SOURCE_TRUST, and LICENSE_USE.

**Produces:** parsed JSON value or typed `StrictJSONError`; validated instance as `ValidationResult(status=VALID, schema_id, errors=())` or `ValidationResult(status=INVALID, schema_id, errors=tuple[SchemaViolation,...])`; infrastructure absence raises `SchemaValidatorUnavailable` and yields task/workflow `BLOCKED/NOT_READY`, never an unvalidated value.

**Interfaces:** `parse_json_bytes(raw: bytes) -> object` raises typed `StrictJSONError(code: str, offset: int | None)`; it validates strict UTF-8/no BOM, recursive duplicate keys, JSON syntax, and non-finite values before returning a value. `validate_instance(instance: object, schema_id: str) -> ValidationResult` resolves only a registered local schema ID, first calls `Draft202012Validator.check_schema(schema)` at registry load, constructs `Draft202012Validator(schema, format_checker=FormatChecker())`, calls `iter_errors(instance)`, and sorts violations by instance path then schema path for a stable result. Each `SchemaViolation` contains `code`, `instance_path`, `schema_path`, and `message`; no raw exception escapes for ordinary invalid instances. Call order is strict byte parse → schema validation → cross-record/domain validation → canonicalization/digest. Every schema has `$schema` Draft 2020-12, a unique stable `$id`, exact required properties, `additionalProperties: false` at every object, and no external `$ref`.

- [ ] **Step 1: Write parser RED tests.** Add `test_rejects_invalid_utf8_and_bom`, `test_rejects_duplicate_keys_at_nested_depth`, `test_rejects_nonfinite_json_constants`, `test_accepts_unicode_without_normalization`, and `test_rejects_malformed_json`; assert stable error codes and no returned partial object.
- [ ] **Step 2: Run RED.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_strict_json.py`; expected result is assertion failures against missing parser behavior, not import or collection failure.
- [ ] **Step 3: Implement the minimal parser.** Use `object_pairs_hook` to detect duplicate keys recursively and `parse_constant` to reject NaN/Infinity; strictly decode bytes as UTF-8, reject BOM before JSON parse, and reject any parsed non-finite float. Do not canonicalize in this module.
- [ ] **Step 4: Add v2 schemas and contract map.** Encode exact schema identifiers, closed key sets, enumerations, required/null/conditional rules, and nested T2/T3 fields copied only from their pinned v1 schemas as directed by the design. Add the exact T1/T2/T3/T4/T5 successor identifiers and links in `v2-contract-map.json`; do not modify historical input artifacts.
- [ ] **Step 5: Validate schemas executablely.** Pin test/development-only `jsonschema==4.26.0`; use an existing compatible Goal/project environment first. At this repair's current inspection, `/opt/homebrew/opt/python@3.14/bin/python3.14` has no importable `jsonschema`, and `.venv-gate0` is absent in this worktree; historical installation evidence is not current availability. If unavailable during implementation, follow `AGENTS.md` and `docs/portfolio/portfolio-v1/resource-policy-v5.yaml` routine prerequisite recovery: reuse compatible local/cache, then create/repair a Goal-local environment or project-local test dependency setup; do not add it as an approved runtime dependency. Run schema validation through `validate_instance`, and fail the verification task as BLOCKED/NOT_READY if the pinned validator remains unavailable. Add named representative valid/invalid instance tests for every schema family listed in Task 1, including Draft 2020-12 `if`/`then`/`else` branches, unknown keys, bool-as-integer, required/null/status combinations, and `FormatChecker` formats. Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_strict_json.py tests/b05_identity_v2/test_schema_validation.py`; parse every schema and contract-map JSON with `python3 -m json.tool`. Record validator version/environment, hashes, and Task 1 checkpoint SHA.
- [ ] **Step 6: Commit Task 1.** `git add src/b05_identity_v2/__init__.py src/b05_identity_v2/types.py src/b05_identity_v2/strict_json.py src/b05_identity_v2/schema_validation.py schemas/b05-identity-processor-v2 tests/b05_identity_v2/test_strict_json.py tests/b05_identity_v2/test_schema_validation.py docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-contract-map.json docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json && git commit -m "feat(b05): add identity v2 strict parser and schemas"`.

### Task 2: Implement canonical bytes, digest domains, and synthetic golden vectors

**Files:**

- Create: `src/b05_identity_v2/canonical.py`
- Create: `tests/b05_identity_v2/test_canonical.py`
- Create: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-golden-vectors.json`
- Read-only: `src/gate0/canonical_json.py`, design §3.2, Task 1 schemas.

**Consumes:** `ValidationResult(status=VALID, ...)` schema-approved values, frozen `types.py` digest record types, and the exact domains in design §3.2. Invalid/unvalidated values cannot enter canonicalization.

**Produces:** canonical bytes and typed digest values (`DigestResult(status=VALID, digest: lowercase 64-hex)`); unsupported record kind or invalid finite-number/type input is a typed failure, never a fallback digest.

**Exclusive write ownership:** canonical helper and golden-vector writer own only the three listed paths; no schema or parser changes after Task 1 freeze.

**Interfaces:** `canonical_json_bytes(value: object) -> bytes`; `domain_digest(domain: str, value: object) -> str`; `record_digest(record_kind: str, value: object) -> str`. `record_kind` maps only the exact design domains for subject, trust record, license record, final identity, owner attestation, gate result, aggregation, and processor binding. Trust/license record digests cover complete canonical payloads, with external digest envelopes excluded from the payload.

- [ ] **Step 1: Write golden tests.** Add `test_canonical_bytes_unicode_sorted_compact_no_lf`, `test_object_key_order_invariant_and_array_order_sensitive`, `test_boolean_is_not_integer_in_schema_validation`, and one expected-digest test for each of subject, trust, license, final identity, and processor binding. Assert exact canonical bytes, domain bytes, preimage hex, and lowercase SHA-256.
- [ ] **Step 2: Run RED.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_canonical.py`; expected assertion failures name missing canonical or domain digest results.
- [ ] **Step 3: Implement canonical/digest helpers.** Serialize only already parsed and schema-validated values; use Unicode-preserving compact sorted-key JSON, finite-number enforcement, UTF-8, and no terminal newline. Hash `ASCII(domain) || 0x00 || canonical_bytes` with the exact domain strings in design §3.2.
- [ ] **Step 4: Freeze synthetic golden vectors.** Store full synthetic source JSON bytes, typed payload, canonical bytes and UTF-8, domain bytes, preimage hex, expected digest, and per-field explanation. Do not use or compute candidate-224 values.
- [ ] **Step 5: Run GREEN and v1 regressions.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_canonical.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_identity.py`; expected all pass and existing canonical helper outputs remain unchanged.
- [ ] **Step 6: Commit Task 2.** `git add src/b05_identity_v2/canonical.py tests/b05_identity_v2/test_canonical.py docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-golden-vectors.json && git commit -m "feat(b05): add v2 identity digest vectors"`.

### Task 3: Validate processor binding and exact Manifest mapping

**Files:**

- Create: `src/b05_identity_v2/processor_binding.py`
- Create: `tests/b05_identity_v2/test_processor_binding.py`
- Read-only: processor v4 owner choices in `docs/decisions/2026-10-06-b05-identity-processor-owner-decision.md`; design §§4, 6–9; Manifest-v2 exact plan and matrix at `734d85b9bbb7e975af231240488907135fbd2856`.

**Consumes:** `ProcessorBindingInput` composed of validated `processor-binding.v1` payload, optional `AuthenticatorVerifier` protocol, `Sequence[ManifestComponent]`, `ManifestRuntimeProjection`, and `Sequence[ArtifactInventoryEntry]`, all as defined in frozen `types.py`. Inspection of immutable Manifest-v2 plan `734d85b9bbb7e975af231240488907135fbd2856` found no frozen verifier-result schema/version or field list. Therefore the exact present input contract is `ManifestVerifierResultV2 = NOT_OBSERVED` (no parseable result fields may be assumed). The Manifest-owned plan/API must first freeze its schema/version and exact output fields; only then may the B05 adapter map those fields in `types.py`. Until that plan-owned API freeze and an observed instance are available, adapter status is `NOT_OBSERVED` and refuses; no field is guessed or synthesized.

**Produces:** `ProcessorBindingValidation` discriminant `PASS|FAIL|NOT_OBSERVED|UNRESOLVED` with optional digest and closed reasons; typed `SchemaValidationFailure`/`PreIdentityRefusal` on invalid required input.

**Interfaces:**

- `validate_processor_binding(payload: object, *, authenticator_verifier: AuthenticatorVerifier | None = None) -> ProcessorBindingValidation`
- `map_manifest_runtime_component(inventory: Sequence[ManifestComponent], projection: ManifestRuntimeProjection) -> ManifestComponent`; require every inventory `component_id` to be a nonempty stable string and globally unique, select by exact `projection.selected_component_id`, reject unknown IDs, and require exactly one match before comparing name, version, revision, and implementation digest byte-for-byte. Never select by matching field values alone.
- `compute_artifact_inventory_digest(inventory: Sequence[ArtifactInventoryEntry]) -> str`
- `ProcessorBindingValidation` carries `status` (`PASS`, `FAIL`, `NOT_OBSERVED`, `UNRESOLVED`), `processor_binding_digest: str | None`, and closed `reasons: tuple[str, ...]`.

**Shared type definitions:** `AuthenticatorVerifier` exposes `verify_envelope(envelope: AuthenticatedExecutionEnvelope) -> AuthenticatorVerificationResult`; the envelope fields and statuses are defined in `types.py`. `ManifestComponent` fields are `component_id` (nonempty stable string), `name`, `version`, `manifest_runtime_revision`, and `implementation_digest`, each string or explicit `NOT_OBSERVED` only where the shared type allows it. `ManifestRuntimeProjection` is exactly `{selected_component_id, name, version, revision, implementation_digest}`. Selection matches `selected_component_id` to exactly one unique inventory ID before the four projected runtime values are compared byte-for-byte. `ArtifactInventoryEntry` contains normalized relative `path`, `role`, and lowercase `sha256`.

**Exclusive write ownership:** this task alone owns processor module and test; the Manifest-v2 plan owns its parser/verifier and test files.

- [ ] **Step 1: Write processor RED cases.** Add named tests `test_exact_v1_literal_and_integer_version`, `test_component_absent_and_present_conditionals`, `test_fallback_incomplete_never_passes`, `test_same_execution_envelope_must_match_component`, `test_present_components_share_execution_id`, `test_envelope_authentication_unavailable_is_not_observed`, `test_artifact_inventory_digest_domain_formula`, `test_manifest_mapping_selects_matching_component_id`, `test_manifest_mapping_rejects_unknown_component_id`, `test_manifest_mapping_rejects_duplicate_component_ids`, `test_manifest_mapping_distinguishes_equal_fields_by_component_id`, `test_manifest_revision_is_not_model_revision`, `test_enabled_resize_unresolved_refuses`, `test_disabled_rescale_and_padding_null_rules`, and `test_runtime_compatibility_versions_match_components`. Include bool-as-version, non-finite values, inventory duplicates/order, and no-Python-evidence cases.
- [ ] **Step 2: Run RED.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_processor_binding.py`; expected named assertion failures, with no imports from a model or provider package.
- [ ] **Step 3: Implement conditional validation and digest.** Apply exact root/component/envelope shapes, uniqueness and equality conditions, sorted inventory paths, `SHA256(UTF8("b05:artifact-inventory:v1") || 0x0A || canonical_json(inventory))`, and deterministic Manifest mapping by exact selected component ID. Reject unknown and duplicate inventory IDs, require exactly one selected-ID match, and compare projected fields only after ID selection; equal field values under distinct IDs must not make selection ambiguous or cause value-based substitution. The Manifest verifier integration accepts only its frozen versioned output; missing/unfrozen API is `NOT_OBSERVED` and refusal.
- [ ] **Step 4: Keep unresolved trust/closure fail-closed.** Validate envelope structure and equality, but return `NOT_OBSERVED` unless a separately governed `AuthenticatorVerifier` is supplied and verifies the complete envelope/signature against trusted key provenance. Do not create a key-trust implementation. Dynamic/native closure beyond the exact declared evidence remains `NOT_OBSERVED`; never infer `CLOSURE_COMPLETE` from versions, a successful run, or plausibility.
- [ ] **Step 5: Run GREEN.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_processor_binding.py tests/b05_identity_v2/test_canonical.py`; expected all synthetic cases pass, including refusals for unresolved evidence.
- [ ] **Step 6: Commit Task 3.** `git add src/b05_identity_v2/processor_binding.py tests/b05_identity_v2/test_processor_binding.py && git commit -m "feat(b05): validate processor binding v1 evidence"`.

### Task 4: Construct identity/evidence graph and typed T4/T5 preflight

**Files:**

- Create: `src/b05_identity_v2/records.py`
- Create: `src/b05_identity_v2/preflight.py`
- Create: `tests/b05_identity_v2/test_records.py`
- Create: `tests/b05_identity_v2/test_preflight.py`
- Modify additively: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json` only if a spec case was omitted during implementation mapping.
- Read-only: all schemas/maps/vectors from Tasks 1–3 and design §§2, 2.1–2.2, 5, 7–9.

**Interfaces:**

- `build_subject_identity(payload: object) -> SubjectIdentityResult` recomputes `space_id` before digesting subject.
- `build_final_identity(subject_digest: str, purpose: str, trust_record: Mapping[str, object], license_record: Mapping[str, object]) -> FinalIdentityResult` verifies exact subject/purpose and complete-record digest edges.
- `validate_owner_attestation(attestation: Mapping[str, object], final_identity: FinalIdentity, license_digest: str) -> bool`.
- `validate_gate_set(gates: Sequence[Mapping[str, object]], final_identity: FinalIdentity) -> GateSetResult` requires exactly one of each four gate IDs and matching identity/purpose.
- `aggregate_admission(final_identity: FinalIdentity, gates: GateSetResult, attestation: Mapping[str, object]) -> AggregationResult` emits only identity-bound `ADMITTED` or `NOT_ADMITTED`.
- `refuse_pre_identity(stage: str, refusal_code: str, details: Mapping[str, object]) -> PreIdentityRefusal` emits only the closed refusal object.
- `preflight_t4(inputs: T4InputBundle) -> T4Ready | PreIdentityRefusal`; `preflight_t5(request: object) -> T5PreflightResult | PreIdentityRefusal`. These validate presence/status and schemas only; they never invoke the canonical H3-B05/T5 dispatcher.

**Consumes:** validated subject/trust/license/final-identity/attestation/gate schema instances; `T4InputBundle` with `manifest_result: ManifestVerifierResultV2 | NOT_OBSERVED`; `T5Request` as defined in `types.py`. Task 4 names use the exact frozen discriminants: `PreIdentityRefusal`, `T4Ready`, `T5PreflightResult`, and `AggregationResult`; no anonymous union or untyped mapping is accepted as a public result.

**Produces:** discriminated `T4Ready | PreIdentityRefusal`; `T5PreflightResult(status=READY|NOT_ADMITTED, ...) | PreIdentityRefusal`. Pre-identity failures are refusal-only with no identity/result fields; after identity exists, gate/criteria failure is identity-bound `NOT_ADMITTED`, never converted to pre-identity refusal. `T4Ready` contains validated input references and readiness status only; it does not dispatch. `T5PreflightResult` has no dispatcher/callback field.

**Required synthetic matrix entries (exact module and test target):**

| Requirement | Target | Named tests |
|---|---|---|
| APPROVED timestamp and authority required | `test_schema_validation.py`, `test_records.py` | `test_approved_attestation_requires_timestamp`; `test_approved_attestation_requires_authority_ref` |
| DECLINED timestamp and authority required | same | `test_declined_attestation_requires_timestamp`; `test_declined_attestation_requires_authority_ref` |
| REVOKED timestamp and authority required | same | `test_revoked_attestation_requires_timestamp`; `test_revoked_attestation_requires_authority_ref` |
| PENDING/UNRESOLVED timestamp rules | same | `test_pending_attestation_allows_null_timestamp`; `test_unresolved_attestation_allows_null_timestamp`; `test_pending_attestation_accepts_valid_timestamp`; `test_unresolved_attestation_accepts_valid_timestamp` |
| Unknown attestation/gate keys | `test_schema_validation.py` | `test_attestation_rejects_unknown_key`; `test_gate_rejects_unknown_check_key` |
| Exact check-key sets | `test_schema_validation.py`, `test_records.py` | `test_processor_binding_gate_requires_exact_check_keys`; `test_manifest_v2_gate_requires_exact_check_keys`; `test_source_trust_gate_requires_exact_check_keys`; `test_license_use_gate_requires_exact_check_keys` |
| PASS cannot include false or unavailable required evidence | `test_records.py` | `test_gate_pass_rejects_false_required_check`; `test_gate_pass_rejects_unobserved_required_check` |
| Post-identity gate failure remains identity-bound | `test_records.py`, `test_preflight.py` | `test_identity_bound_failed_gate_aggregates_not_admitted`; `test_identity_bound_not_admitted_retains_candidate_identity` |

The matrix is mirrored by exact rows in `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json`; Task 5 must check every row has a concrete named test and must fail readiness if a row is absent. These are planned synthetic tests only; no tests are created or run by this plan-repair task.

**Exclusive write ownership:** records/preflight modules and their separate tests only; v1 files, T4 manifest implementation, and controller files remain read-only.

- [ ] **Step 1: Write identity/evidence RED tests in `tests/b05_identity_v2/test_records.py`; schema conditional cases belong in `test_schema_validation.py` and are referenced by exact name in `v2-test-matrix.json`. Cover space-id recompute/mismatch; exact five-field final identity; trust/license complete-record digest, purpose, and subject equality; no embedded owner/final identity in v2 trust/license records; post-identity owner attestation equality; immutable changed-byte/purpose successor behavior; exactly four independent gates; digest edge validation; and `ADMITTED` iff all gates PASS plus valid exact-purpose owner attestation. Add exact rows in `v2-test-matrix.json` mapping schema family, module, and every named case to the exact test. See the required synthetic matrix immediately below for exact test names and target modules.
- [ ] **Step 2: Write refusal/preflight RED tests.** Cover each pre-identity required-input failure as `PreIdentityRefusal` only and assert its exact five keys with no `candidate_identity_sha256`, purpose, gate results, aggregation, or admission result. Cover T4 missing Manifest status and T5 pre-identity refusal as non-requests; assert no T5 result, dispatch callback, or dispatch invocation. Cover post-identity failed T5 criteria as `T5PreflightResult(status=NOT_ADMITTED)` with required identity and exact purpose, and assert `T5PreflightResult` has no `REFUSED` status or refusal field.
- [ ] **Step 3: Run RED.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_records.py tests/b05_identity_v2/test_preflight.py`; expected assertion failures on required record/preflight behavior.
- [ ] **Step 4: Implement identity graph checks.** Use Task 2 digest domains; recompute the exact nine-field `SemanticSpace` `space_id`; require one raw semantic weight; exclude attestation, gate results, timestamps, verifier outcomes, and aggregation from final identity; preserve four gate-local statuses and non-null identity bindings after identity exists.
- [ ] **Step 5: Implement typed pre-identity outcome and preflight.** Enforce refusal-only before identity construction: return only `PreIdentityRefusal` with no identity/result fields. T4 preflight consumes only local input schemas/status and a versioned Manifest-v2 result; it does not reimplement Manifest integrity. T5 preflight accepts only identity-bound request objects; valid post-identity requests with failed criteria return `NOT_ADMITTED` bound to the request identity and exact purpose. There is no `REFUSED` T5 result. No canonical dispatch, no admission computation for candidate 224.
- [ ] **Step 6: Run GREEN and compatibility checks.** Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2/test_schema_validation.py tests/b05_identity_v2/test_records.py tests/b05_identity_v2/test_preflight.py tests/b05_identity_v2/test_processor_binding.py`; validate existing T1/T2/T3 v1 fixture bytes against their pinned source SHAs and assert no v1 file diff. Expected all new synthetic tests pass and historical bytes remain identical.
- [ ] **Step 7: Commit Task 4.** `git add src/b05_identity_v2/records.py src/b05_identity_v2/preflight.py tests/b05_identity_v2/test_records.py tests/b05_identity_v2/test_preflight.py docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-test-matrix.json && git commit -m "feat(b05): validate v2 identity evidence graph"`.

### Task 5: Complete adversarial coverage, package verification, and implementation handoff

**Files:**

- Modify only assigned Task 1–4 package/test files for evidence-supported fixes.
- Create: `docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-implementation-receipt.json` and any unique review memo required by the assigned implementation packet.
- Read-only: this plan, spec, owner decision, source refs, Manifest-v2 plan/matrix, all task outputs.

**Ownership:** one integrator owns final consistency/receipt; review findings repair only within the exact affected implementation/test ownership. Do not modify the two planning artifacts from this plan-writing task.

- [ ] **Step 1: Complete test matrix mapping.** Map every applicable row of design §7 and golden/compatibility requirement in §8 to exact test names; include T1/T2/T3 v1 no-rewrite checks, all processor conditional/evidence cases, pre-identity absence-of-output assertions, and separate identity-bound `NOT_ADMITTED` cases.
- [ ] **Step 2: Run focused and full assigned suites.** Ensure `jsonschema==4.26.0` is importable in the authorized test/development environment and verify `jsonschema.__version__`; if unavailable after v5 recovery, mark BLOCKED/NOT_READY and stop schema-validity claims. Run `PYTHONPATH=src python3 -m pytest -q tests/b05_identity_v2`; then run `PYTHONPATH=src python3 -m pytest -q tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_identity.py`. Validate all new schemas and vectors through `validate_instance` backed by `jsonschema==4.26.0` Draft202012Validator and FormatChecker; missing validator availability is BLOCKED/NOT_READY and cannot be recorded as pass.
- [ ] **Step 3: Run static package checks.** Run `python3 -m compileall -q src/b05_identity_v2 tests/b05_identity_v2`; `python3 -m json.tool` for every schema, map, vector, matrix, and receipt; `git diff --check`; verify every path-at-commit reference in this plan exists using `git cat-file -e <full-sha>:<path>`.
- [ ] **Step 4: Run coverage and placeholder/type self-review.** Check every spec §2–§9 requirement maps to a schema, function, or named test. Search assigned files for `TODO`, `TBD`, `NOT_IMPLEMENTED`, `pass`, broad `Any`, untyped object members, nullable final identity, unknown fields, test skips, and model/network calls. Remove implementation placeholders; preserve only explicit `NOT_OBSERVED`/fail-closed verifier prerequisites required by the spec.
- [ ] **Step 5: Review limits and non-claims.** Confirm no candidate-224 identity/admission computation, no T4/T5 execution dispatch, no Atlas/controller mutation, no Manifest-v2 parser/file-set implementation duplication, and no v1 edits. Signature-key trust, key provenance, complete dynamic/native closure, unresolved Manifest API status, Python runtime version, effective processor defaults, enabled resize semantics, local component inventory, candidate trust/license successor records, gates, and T5 aggregate remain explicitly `NOT_OBSERVED` unless separately governed authorized evidence exists.
- [ ] **Step 6: Write implementation receipt.** Record exact implementation base/head/tree, changed paths, schema and vector digests, focused/full commands and results, review disposition, v1 compatibility evidence, open Problems, and explicit `NOT_RUN` for candidate identity/admission, canonical H3-B05/T5 dispatch, model execution/download, providers, protected/archive media, deployment, redistribution, Gate promotion, and canonical-main integration.
- [ ] **Step 7: Commit final receipt and package.** Commit only package-owned implementation/schema/test/receipt paths with a descriptive message. Do not push or integrate to canonical main under this plan.

## Dependency and Checkpoint Rules

Tasks are ordered T1 strict parsing/schemas → T2 canonical digests/vectors → T3 processor validation → T4 records and preflight → T5 full adversarial verification/receipt. Commit after each task. Freeze the exact schemas and public Python interfaces after T1/T2; later changes require updating the versioned contract map, affected vectors/tests, and downstream candidate fingerprints before continuation. There are no concurrent writers on shared paths. Read-only audits can proceed independently, but no worker may edit files outside the task's explicit ownership.

The Manifest-v2 implementation remains its own independent contract and plan. Its publication-integrity result does not satisfy processor binding, trust, license, candidate identity, or T5. When its verifier API is not yet frozen or available in the accepted state, B05 T4 preflight must return `NOT_OBSERVED`/typed refusal and must not create an adapter guess.

## Acceptance and Handoff

The versioned support package is implementation-ready for a separate independent implementation review and exact verification only when every schema is closed and parses, all synthetic golden vectors match exact preimages/digests, parser rejection cases pass, record graph and processor/refusal adversarial cases pass, v1 artifacts remain byte-identical, test matrix coverage is complete, and the receipt records all unresolved state. That result is a B-AUX support-package handoff, not canonical H3-B05 execution readiness. Canonical T4/T5 dispatch remains deferred to the correctly owning/assigned Remaining-Work controller after separate review, exact verification, candidate identity input availability, and owner-listed prerequisites.
