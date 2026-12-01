# T5 Representation Admission and Activation Implementation Plan

> **For agentic workers:** Execute the tasks in order; each task ends with a focused verification.

**Goal:** Route pre-index reuse/build decisions through verified evidence, create isolated synthetic candidates through canonical storage, and select only freshly attested builds through a workspace SQLite activation catalog.

**Architecture:** Keep `decide_representation_admission()` as the compatibility component. Add an orchestration layer that returns reuse, separate-build, insufficient-evidence, or refusal before indexing. Store catalog identity above physical index roots; activation and rollback use monotonic compare-and-swap epochs and canonical attestation checks. Existing explicit-spec discovery remains available.

**Tech Stack:** Python standard library, SQLite, existing `persistent_local_index` storage and provenance APIs, pytest fixtures.

**Spec:** ADR-019 in `docs/decisions/2026-12-01-adr-015-retrieval-and-ownership.md`; Principal Architect ruling in designated browser conversation (2026-12-01).

## Global Constraints

- Synthetic fixtures only; no real EG2 inference, protected index access, model acquisition, production activation, destructive migration, or remote publication.
- Different semantic spaces use separate physical index roots; do not weaken root isolation or v2 write permits.
- Compatibility, build completion, and activation remain separate decisions.
- Unknown historical evidence returns `INSUFFICIENT_EVIDENCE`; do not invent missing provenance.
- Catalog-selected retrieval must revalidate its pinned candidate through canonical read/attestation paths.
- Preserve existing explicit-spec discovery behavior.

## Review Focus

- Caller-supplied digest without a trusted attestation: cannot activate; test in catalog activation task.
- Stale activation epoch or concurrent CAS: cannot overwrite current pointer; test in catalog task.
- Reused generation ID with different build snapshot: candidate identity remains distinct; test in catalog task.
- Activation away and back: old discovery references remain invalid; test in retrieval integration task.
- Incompatible or legacy-incomplete representation: no reuse; test in coordinator task.

### Task 1: Pre-index admission coordinator

**Files:** Create `src/vip_fvs/representation_lifecycle.py`; extend `tests/vip_fvs/unit/test_representation_admission.py`; use `representation_admission.py` unchanged.

**Interface:** `evaluate_preindex_request(requested, existing_candidates) -> AdmissionPlan`. Require validated `GenerationSpec`, source manifest entry, inventory/timing evidence and authorization inputs. Return `REUSE_EXACT`, `BUILD_SEPARATE_CANDIDATE`, `ADAPTATION_REQUIRES_QUALIFICATION`, `INSUFFICIENT_EVIDENCE`, or `REFUSED`. Do not perform indexing.

**Checks:** prove exact compatible existing candidate avoids embedding; unknown legacy evidence cannot reuse; incompatible space requests separate root; invalid/denied evidence is refused. Every reuse decision requires an internal attestation-trust callback that authenticates the canonical attestation, because the existing writer only records (and does not authenticate) reviewer identity.

### Task 2: Workspace activation catalog

**Files:** Create `src/vip_fvs/activation_catalog.py`; extend `tests/vip_fvs/unit/test_representation_admission.py` with storage-backed synthetic activation tests.

**Interface:** register completed candidate references bound to one slot, exact source-manifest digest and sample/timing identity, plus trusted root, generation/space/build identities, attestation identities and committed geometry. `activate_candidate(slot_id, candidate_ref, *, expected_epoch)` and guarded rollback revalidate canonical candidate state, then atomically CAS the SQLite row. Maintain one active and one previous candidate per slot; increment epoch on each successful transition.

**Checks:** successful activation and rollback; stale epoch; invalid/missing/corrupt candidate; syntactically valid but untrusted digest; transaction interruption; candidate roots remain isolated.

### Task 3: Shared retrieval integration and qualification

**Files:** Modify `src/vip_fvs/discovery_service.py` only if a common catalog-selected entry point can preserve explicit-spec callers; test `tests/vip_fvs/integration/test_activation_catalog_retrieval.py`.

**Checks:** every catalog-selected retrieval revalidates candidate, activation switches stale reference scopes even on switch-away/back, unavailable active candidate fails explicitly, explicit-spec discovery regressions remain green. Exercise interrupted build-before-activation and stale reference behavior.

### Final evidence

Run each task's focused pytest command, then the complete T5 selection and adjacent discovery/recovery regressions. Record exact selected/passed/failed/deselected results and candidate file identities in the execution ledger and source manifest. No remote write is part of this plan.
