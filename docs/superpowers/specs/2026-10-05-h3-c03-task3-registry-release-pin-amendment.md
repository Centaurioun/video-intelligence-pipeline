# H3-C03 Task 3 Registry Release-Pin Amendment Specification

**Document:** `docs/superpowers/specs/2026-10-05-h3-c03-task3-registry-release-pin-amendment.md`  
**Status:** `FROZEN_AMENDMENT`  
**Date:** 2026-10-05  
**Base Contract (Task 1):** `a395c7f5c23ed47282954744bd7dca92bfab6a4a`  
**Product Reference (Task 2):** `c927a962ea61c2b5a6c38b1488ab91f92e09e008`  
**Governing Issue / State:** `REGISTRY_PATH_AUTHORITY_AMBIGUOUS` -> `C03_TASK3_REGISTRY_AUTHORITY_RESOLVED`  

---

## 1. Executive Summary and Authority Clarification

During H3-C03 Task 3 planning, execution paused under `REGISTRY_PATH_AUTHORITY_AMBIGUOUS` because:
1. The Task 1 contract reserved `schemas/c03/enumeration_trust_registry.v1.json` as the immutable registry artifact path and required registry digest / generation comparison against a release pin.
2. Production producer and issuer implementations and identities do not yet exist, preventing creation of an honest production registry instance.
3. Ambiguity arose regarding whether Task 3 was expected to fabricate production identities, create a hard-coded empty registry file, or wait for production implementation.

### Owner Decision
The owner approved the following bounded architecture reconciliation:
- **Mechanism Before Instance:** The Task 3 store and registry mechanism (`enumeration_store.py`, parser, schema validator, create-once store, release pin verifier) **may and must be implemented and tested** prior to the existence of a production registry instance.
- **No Fabricated Production Entities:** Production registry data and its release pin remain separate owner-controlled release artifacts and **must not be fabricated** before exact producer and issuer implementation identities exist.
- **Fail-Closed Runtime:** The production composition root fails closed if no exact registry release pin is configured or if the registry file is absent.
- **No Global Hard-Coded Empty Registry:** An empty registry is not an authority. No empty registry means trusted. An empty registry authorizes zero producers and zero issuers.

---

## 2. Separation of Mechanism vs. Production Instance & Pin

```
+-----------------------------------------------------------------------------------+
|                           TASK 3 MECHANISM (src/vip_fvs)                         |
|                                                                                   |
|  +-------------------------------------+    +----------------------------------+  |
|  |     TrustRegistryParser / Loader    |    |       EnumerationStore           |  |
|  |  - load_registry_from_bytes(...)    |    |  - create_once_* semantics       |  |
|  |  - validate_registry_schema(...)    |    |  - independent resolution        |  |
|  |  - canonical_digest calculation     |    |  - generation snapshot           |  |
|  +-------------------------------------+    +----------------------------------+  |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  |                          Release Pin Verification                           |  |
|  |  verify_registry_pin(loaded_registry, expected_generation, expected_digest) |  |
|  |  -> Matches exact bytes, generation, and digest; otherwise REGISTRY_DRIFT   |  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
                                         |
                                         | Consumes either:
                +------------------------+------------------------+
                |                                                 |
                v                                                 v
+-------------------------------+               +-----------------------------------+
|      SYNTHETIC REGISTRY       |               |     PRODUCTION REGISTRY & PIN     |
| (Tests / Adversarial Oracles) |               |  (Separate Owner Publication)    |
|                               |               |                                   |
| - Marked "synthetic-fixture"  |               | - Path: schemas/c03/              |
| - Explicit test fixtures only |               |   enumeration_trust_registry.v1.  |
| - Tests both valid match &    |               |   json                            |
|   REGISTRY_DRIFT mismatches   |               | - Published only at Gate 3.X      |
| - Never used as prod default  |               | - Release pin at composition root |
+-------------------------------+               +-----------------------------------+
```

---

## 3. Specification of Registry Mechanism

### 3.1 Registry Loader and Validation API
The registry loader in `src/vip_fvs/enumeration_store.py` (or auxiliary module) must expose:

```python
def load_trust_registry_from_bytes(
    raw_bytes: bytes,
    *,
    expected_generation: int | None = None,
    expected_digest: str | None = None,
) -> tuple[int, str, tuple[ProducerRegistryEntry, ...], tuple[IssuerRegistryEntry, ...]]:
    """
    Parses and strictly validates registry JSON bytes.
    Computes canonical registry digest over canonical UTF-8 JSON.
    Verifies registry_generation and digest against expected release pin if supplied.
    Raises ValueError on schema/field invalidity.
    Raises RegistryDriftError("REGISTRY_DRIFT") on pin mismatch.
    """
```

### 3.2 Expected Registry Bytes and Canonicalization
- Raw input is parsed as UTF-8 JSON mapping.
- Top-level schema version must equal `vip_fvs.enumeration_trust_registry.v1`.
- `registry_generation` must be a positive integer in `[1, 2^63 - 1]`.
- `producers` must be a list of valid `ProducerRegistryEntry` mappings; must be identity-sorted by `producer_id` and unique.
- `issuers` must be a list of valid `IssuerRegistryEntry` mappings; must be identity-sorted by `issuer_id` and unique.
- Canonical registry bytes are produced via RFC 8785 canonical JSON formatting (`canonical_json_bytes(body)`).
- Canonical registry digest is SHA-256 hex digest of the canonical registry body:
  `canonical_digest(registry_body(registry_generation=..., producers=..., issuers=...))`

### 3.3 Release Pin Definition
A release pin is an immutable 2-tuple:
```python
@dataclass(frozen=True)
class TrustRegistryReleasePin:
    expected_registry_generation: int
    expected_registry_digest: str
```
- Both fields are mandatory when release pin verification is invoked.
- `expected_registry_generation` is a positive signed-63-bit integer.
- `expected_registry_digest` is a 64-character lowercase hex SHA-256 string.

### 3.4 Exact `REGISTRY_DRIFT` Failure Behavior
`REGISTRY_DRIFT` is raised as an unhandled refusal in any of the following conditions:
1. `loaded_generation != expected_registry_generation`
2. `loaded_digest != expected_registry_digest`
3. Stored snapshot generation/digest disagrees with the active release pin during compare-and-admit.

Diagnostics attached to `REGISTRY_DRIFT` may record `expected_generation`, `actual_generation`, `expected_digest`, `actual_digest`, but the failure code remains strictly `REGISTRY_DRIFT`.

### 3.5 Synthetic Fixture Marker & Policy
- Synthetic registries used in unit and adversarial tests must identify themselves by:
  - Setting `producer_id` or `issuer_id` with prefix `synthetic:` or `test:`, OR
  - Setting explicit mock implementation identities (e.g. `mock-producer-impl`, `sha256:0000...`).
- Synthetic fixtures are strictly scoped to `tests/` and test helpers.
- Production code must never import, fall back to, or bundle synthetic registries.

### 3.6 Production Registry Absent & Pin Absent Behaviors
- **Production Registry File Absent:**
  If the application is launched in production mode and the registry file at the configured path (e.g. `schemas/c03/enumeration_trust_registry.v1.json`) does not exist on disk, the loader raises `DURABLE_RECORD_UNRESOLVED` (or file resolution error) and halts startup.
- **Production Pin Absent:**
  If the composition root is launched in production mode without an explicit `TrustRegistryReleasePin`, it fails closed immediately (`REGISTRY_DRIFT` or configuration refusal). Startup is forbidden without a configured release pin.
- **Empty Registry Semantics:**
  An empty registry (`producers=(), issuers=()`) contains zero trusted producers and zero trusted issuers. Attempting to enumerate or issue receipts against an empty registry results in `UNKNOWN_PRODUCER` or `WRONG_ISSUER_ROLE`. An empty registry never grants `ALLOW`.

---

## 4. Production Publication Gate Contract

The production registry file `schemas/c03/enumeration_trust_registry.v1.json` is reserved unchanged. It **must not** be created in Task 3.

It shall only be created at a future publication gate when all of the following requirements are satisfied:

1. **Exact Producer Implementation Digest:**
   The exact hash of the concrete, immutable Python implementation of the registered source scope enumerator producer.
2. **Exact Configuration Digests:**
   The set of canonical SHA-256 digests of all approved configuration envelopes.
3. **Exact Issuer IDs and Roles:**
   The authenticated identity and assigned roles (`ENUMERATE_SOURCE_SCOPE_POLICY`, `ENUMERATION_RECEIPT`) for policy authority and receipt stores.
4. **Reviewed Registry Generation:**
   A monotonically increasing integer generation approved by the architecture owner.
5. **Canonical Registry Bytes:**
   The canonical JSON bytes written to `schemas/c03/enumeration_trust_registry.v1.json`.
6. **Computed Registry Digest:**
   The SHA-256 digest of the canonical registry bytes.
7. **Release / Composition-Root Pin:**
   The composition root configuration freezing `(expected_registry_generation, expected_registry_digest)`.

---

## 5. Scope and Boundaries for Task 3 Resumption

With this amendment accepted, Task 3 is authorized to implement:
- `src/vip_fvs/enumeration_store.py`:
  - `EnumerationStore` with create-once append-only semantics for:
    * `CompletedEnumerationAttempt`
    * `CompletedEnumerationArtifact` (envelope and payload)
    * `ScopePolicyDecision`
    * `RevocationRecord`
    * `CompletedEnumerationReceipt`
  - Canonical byte conflict detection (`IDENTITY_PAYLOAD_CONFLICT`).
  - Authority snapshot generation and monotonic increment counter.
  - Generic registry parser, validator, and pin comparison mechanism.
- `tests/vip_fvs/unit/test_enumeration_store.py`:
  - Tests covering store persistence, create-once idempotency, payload conflicts.
  - Tests covering registry parsing, canonical digest calculation, valid pin match, `REGISTRY_DRIFT` on generation mismatch, and `REGISTRY_DRIFT` on digest mismatch using synthetic fixtures.
- **No production registry data file is created.**
- Task 3 must not invent fake production producer or issuer identities.
