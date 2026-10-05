# H3-C03 Task 3 Revised Implementation Plan: Store & Trust Registry Mechanism

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the trusted immutable enumeration persistence and generic trust registry parsing/verification mechanism without fabricating production registry instances.

**Architecture:** Provides `EnumerationStore` in `src/vip_fvs/enumeration_store.py` for create-once record persistence, generation tracking, and independent resolution. Provides strict trust registry schema validation and release-pin verification mechanism supporting synthetic fixtures in tests while failing closed if production pins or files are absent or drifted.

**Tech Stack:** Python 3.11+, dataclasses, hashlib, json, pytest.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-c03-task3-registry-release-pin-amendment.md` and `docs/superpowers/specs/2026-10-05-h3-c03-source-scope-enumeration-contract.md`.

## Global Constraints
- Task 1 frozen contract: `a395c7f5c23ed47282954744bd7dca92bfab6a4a`.
- Task 2 contract values: `c927a962ea61c2b5a6c38b1488ab91f92e09e008`.
- Path `schemas/c03/enumeration_trust_registry.v1.json` is reserved unchanged; DO NOT create it in Task 3.
- No production producer or issuer implementation identities may be fabricated.
- Tests use synthetic fixtures explicitly marked/scoped for testing.
- Runtime composition fails closed on missing pin, missing file, or `REGISTRY_DRIFT`.

## Review Focus
1. Create-once idempotency vs. payload conflict (`IDENTITY_PAYLOAD_CONFLICT`).
2. Independent resolution from isolated store instances.
3. Strict registry validation according to `vip_fvs.enumeration_trust_registry.v1`.
4. Release-pin mismatch detection triggering exact `REGISTRY_DRIFT`.
5. Monotonic authority generation incrementing across decisions and revocations.

---

### Task 1: Trust Registry Parsing, Validation, and Release-Pin Verifier

**Files:**
- Create: `src/vip_fvs/enumeration_store.py` (Registry parsing and verification functions)
- Test: `tests/vip_fvs/unit/test_enumeration_store.py`

**Interfaces:**
- Consumes: `ProducerRegistryEntry`, `IssuerRegistryEntry`, `registry_body`, `registry_digest` from `vip_fvs.enumeration_contracts`.
- Produces: `TrustRegistryReleasePin`, `load_trust_registry_from_bytes`, `verify_registry_pin`, `RegistryDriftError`.

- [ ] **Step 1: Write failing unit test for registry parsing and pin matching**
  In `tests/vip_fvs/unit/test_enumeration_store.py`, define synthetic fixtures (e.g. `synthetic-producer-1`, `synthetic-issuer-1`), test parsing valid registry bytes, computing canonical digest, verifying valid pin, and asserting `REGISTRY_DRIFT` on generation or digest mismatch.

- [ ] **Step 2: Run test to verify it fails**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_registry -v`
  Expected: FAIL with `ModuleNotFoundError` or `ImportError`.

- [ ] **Step 3: Implement minimal registry loader and pin verifier**
  In `src/vip_fvs/enumeration_store.py`, implement `TrustRegistryReleasePin`, `RegistryDriftError`, `load_trust_registry_from_bytes`, and `verify_registry_pin`.

- [ ] **Step 4: Run test to verify it passes**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_registry -v`
  Expected: PASS.

---

### Task 2: Create-Once Storage for Enumeration Records and Artifacts

**Files:**
- Modify: `src/vip_fvs/enumeration_store.py`
- Modify: `tests/vip_fvs/unit/test_enumeration_store.py`

**Interfaces:**
- Consumes: Contract types from `vip_fvs.enumeration_contracts` (`CompletedEnumerationAttempt`, `CompletedEnumerationArtifact`, `ScopePolicyDecision`, `RevocationRecord`, `CompletedEnumerationReceipt`).
- Produces: `EnumerationStore` with methods:
  * `put_attempt(attempt)` / `get_attempt(attempt_id)`
  * `put_artifact(envelope, artifact)` / `get_artifact(artifact_id)`
  * `put_policy_decision(decision, authenticated_writer)` / `get_policy_decision(decision_id)`
  * `put_revocation(revocation, authenticated_writer)` / `get_revocation_status(decision_id)`
  * `put_receipt(receipt, authenticated_writer)` / `get_receipt(receipt_id)`

- [ ] **Step 1: Write failing unit tests for create-once store and conflict detection**
  In `tests/vip_fvs/unit/test_enumeration_store.py`, add tests verifying:
  - Storing record succeeds and can be retrieved.
  - Storing identical record bytes is idempotent.
  - Storing different payload under same ID raises `ValueError("IDENTITY_PAYLOAD_CONFLICT")`.
  - Independent resolution works in fresh store instances.

- [ ] **Step 2: Run test to verify it fails**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_store -v`
  Expected: FAIL with `AttributeError` or `ImportError`.

- [ ] **Step 3: Implement minimal EnumerationStore**
  Implement storage backend in `src/vip_fvs/enumeration_store.py` using `create_once_bytes` and memory/filesystem persistence.

- [ ] **Step 4: Run test to verify it passes**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_store -v`
  Expected: PASS.

---

### Task 3: Authority Generation Tracking and Monotonicity

**Files:**
- Modify: `src/vip_fvs/enumeration_store.py`
- Modify: `tests/vip_fvs/unit/test_enumeration_store.py`

**Interfaces:**
- Produces: `EnumerationStore.snapshot_authority() -> AuthoritySnapshot` containing `(authority_generation, registry_generation, trust_registry_digest)`.

- [ ] **Step 1: Write failing unit tests for authority generation incrementing**
  Verify that adding a policy decision increments `authority_generation` by 1. Adding a revocation increments it by 1. Re-putting identical records does not increment the generation.

- [ ] **Step 2: Run test to verify it fails**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_authority_generation -v`
  Expected: FAIL.

- [ ] **Step 3: Implement authority generation logic**
  In `src/vip_fvs/enumeration_store.py`, maintain `authority_generation` starting at 1, incrementing on each new decision or revocation.

- [ ] **Step 4: Run test to verify it passes**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_store.py -k test_authority_generation -v`
  Expected: PASS.

---

### Task 4: Complete Test Suite Run & Verifications

- [ ] **Step 1: Run complete unit test suite for enumeration contracts and store**
  Run: `PYTHONPATH=src:experiments ./.venv/bin/pytest tests/vip_fvs/unit/test_enumeration_contracts.py tests/vip_fvs/unit/test_enumeration_store.py -v`
  Expected: All tests pass.

- [ ] **Step 2: Commit Task 3 implementation**
  Commit message: `feat(vip-fvs): implement enumeration store and registry mechanism`
