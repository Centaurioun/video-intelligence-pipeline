# Owner Implementation Authorization — G01 Convergence Matrix v1

**Task:** `G01-CONVERGENCE-MATRIX-V1-DURABLE-IMPLEMENTATION-AUTHORIZATION`
**Status:** AUTHORIZED, BOUNDED INFRASTRUCTURE IMPLEMENTATION
**Recorded:** 2026-10-04
**Authority source:** explicit owner authorization in the task request

## Bound planning authority

- Canonical main at authorization start: `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
- Approved planning branch: `planning/g01-convergence-matrix-v1-20261003`
- Exact approved planning head: `5e8f70bdd0b0742b17d6e43d3d61a805e90cf7ad`
- Approved design spec: `docs/superpowers/specs/2026-10-03-g01-convergence-matrix-v1.md`
- Design spec SHA-256: `389921d66bd309e691f1c55a38f73cfb2463e99d74eee77b62bef27f7038bfef`
- Approved corrected implementation plan: `docs/superpowers/plans/2026-10-03-g01-convergence-matrix-v1-implementation-plan.md`
- Corrected plan SHA-256: `b0321c43e9496f3991a254a2257288a32202c20441fe12d7e3d6bfca6895011c`
- Plan/spec contents were read from the exact approved planning head above. The plan digest matches the owner-supplied digest.

## Authorized identity and artifact paths

The six exact future root tasks, in the approved order, are:

1. `H3-A07`
2. `H3-B05`
3. `H3-C05`
4. `H3-D05`
5. `H3-E05`
6. `H3-F03`

- Schema path: `schemas/orchestration/convergence-matrix.v1.schema.json`
- Runtime matrix path: `.orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json`

The runtime path names a future output location only. This authorization does not assert that the six exact root candidates or their evidence currently exist and does not authorize successful real matrix generation now.

## Authorized infrastructure operation classes

Within the bound spec and corrected plan, implementation may create or modify only the infrastructure needed for these classes:

- closed convergence-matrix v1 schema;
- canonical JSON serialization and matrix digest computation;
- immutable Git candidate and evidence binding;
- root, candidate, evidence, and digest semantic validation;
- exact 15-pair completeness, adjudication, and integration-order validation;
- fail-closed G01 matrix writer infrastructure;
- read-only matrix verifier;
- G02 exact-matrix consumer and preflight infrastructure;
- launch-preflight wiring for G02;
- adversarial, historical, and current orchestration verification.

Any source, schema, test, fixture, verifier, preflight, or bounded declarative configuration/lockfile change must implement one of those classes and remain inside the approved plan's ownership and path boundaries. This authorization does not itself authorize creation of the future runtime matrix.

## Explicit exclusions

This authorization excludes:

- successful real G01 matrix generation before all six exact roots have concrete `BUILD_GREEN` candidate commit/tree identities and required evidence;
- fabricated, placeholder, inferred, or branch-name-only candidates, reviews, evidence, or pair findings;
- G02 product integration;
- G03 final verification;
- dependency installation or environment provisioning;
- network egress, provider/cloud calls, or any other external service use;
- protected/archive execution or retrieval;
- model download or model execution;
- production, export, or rendering activity;
- Gate promotion;
- canonical-main integration or merge;
- Atlas mutation (the approved plan explicitly prohibits it);
- G01/G02/G03 Frozen Core mutation or rewriting;
- destructive Git operations.

Only authority/evidence files may be changed in the present authorization-record task. The future implementation authority above is bounded to the approved spec and plan; it does not widen any excluded activity.

## Required authorization flags

| Flag | Value |
|---|---:|
| `IMPLEMENTATION_AUTHORIZED` | `true` |
| `REAL_G01_MATRIX_GENERATION_AUTHORIZED_NOW` | `false` |
| `G02_PRODUCT_INTEGRATION_AUTHORIZED` | `false` |
| `G03_FINAL_VERIFICATION_AUTHORIZED` | `false` |
| `DEPENDENCY_INSTALLATION_AUTHORIZED` | `false` |
| `NETWORK_EGRESS_AUTHORIZED` | `false` |
| `CANONICAL_MAIN_INTEGRATION_AUTHORIZED` | `false` |

## Change and review boundary

This record grants implementation authority for the listed infrastructure operation classes only. It does not perform that implementation. The current task's change set is limited to durable authority/evidence records. Exact-diff review and push evidence, if added, are supporting records and do not alter the exclusions or authorize canonical-main integration.
