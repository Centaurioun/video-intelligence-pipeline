# Independent Review — G01 Milestone E Prebuild Audit

**Review disposition:** `APPROVE_WITH_PREREQUISITE`
**Disposition meaning:** the field map is suitable as a Milestone E prebuild packet; Milestone E itself is not startable until Milestone D is accepted and separate E authorization exists.
**Review mode:** separate adversarial read-only pass by the top-level auditor; no subagent was used.
**Authority:** G01 approved implementation plan at `e3385f99571590fe72319524775781e3df68c192`.
**Inspected implementation snapshot:** `32e84943f0ae2d21417f418e6ac90d4e32534f5a`.
**Review date:** 2026-10-05 (Europe/Istanbul).

## Review checks

| Challenge | Result | Evidence / consequence |
|---|---|---|
| Matrix v1 stays closed and unchanged | PASS | Existing candidate slots represent the requested handoff values. `field-map.json` classifies the schema and frozen generic/Atlas/root contracts as `NO_CHANGE`. |
| Generation identity is explicit | PASS | Mapping copies handoff `generation_id` to the existing non-empty `candidate_generation` string; branch/SHA/time inference is expressly rejected. |
| Snapshot boundary cannot drift | PASS WITH E REQUIREMENT | Milestone D manifest is the selection cut. Matrix v1 has no top-level manifest field, so E must use existing typed evidence refs and the verifier must enforce one identical manifest binding across all six rows. Mixed manifests must refuse. |
| Source of normalized fields is coherent | FINDING RECORDED | Current `_verify_candidate_bindings` compares many normalized values to generic terminal-receipt fields. The approved handoff proposal assigns G01-specific values to the handoff while preserving generic receipts. E must retarget those comparisons to the selected handoff and retain only receipt checks for fields receipts actually govern. This is an explicit implementation hazard, not permission to edit receipts. |
| Stale-base semantics prevent integration after movement | PASS | Closure-time status remains historical. G02 re-resolves the exact approved target and refuses movement or STALE state before mutation; it never edits the old matrix. |
| Supersession cannot be silently adopted | PASS | Refusal oracle requires a unique current leaf and exact selected generation; post-selection closure creates a new attempt rather than changing selection/matrix. |
| Ledger/checkpoint rollback and replacement fail closed | PASS | Oracles bind exact heads, checkpoint refs/digests, ancestry continuity, and prohibit branch/latest fallback or ordinal reset. |
| Problems, deltas, review, and contracts are byte-bound | PASS | Mappings require exact immutable locators/digests, task/scope bindings, and explicit proofs for empty inventories/snapshots. |
| Shared file ownership is serial | PASS | `serial-write-map.json` places writer, verifier and Task8/G02 surfaces under one E integrator and keeps A–D schemas as inputs. |
| Prebuild status could be read as implementation readiness | MITIGATED | All artifacts state `G01_E_PREBUILD_READY` means audit packet only, and explicitly gate actual E on D acceptance plus separate authorization. |

## Findings

### F1 — Existing verifier source assumptions must be changed narrowly in E

**Severity:** `HIGH`
**Location:** `scripts/remaining_work_convergence.py::_verify_candidate_bindings` in source snapshot `32e84943f0ae2d21417f418e6ac90d4e32534f5a`.
**Scenario:** if E adds handoff copying in the writer but leaves existing receipt equality checks as the authoritative binding, valid G01 handoffs can be rejected because generic terminal receipts do not own every normalized G01 field; alternatively a future receipt extension would violate the frozen design boundary.
**Required E handling:** validate all mapped fields against the exact selected handoff; keep the receipt as immutable supporting provenance and verify only its defined, present contract fields. Do not edit receipt schemas/templates or historical receipts.

### F2 — Matrix v1 has no dedicated manifest property

**Severity:** `MEDIUM`
**Location:** matrix v1 candidate schema and approved Milestone E writer/verifier integration.
**Scenario:** separate rows can otherwise carry different selection manifests while still satisfying structural v1 schema and ordinary row-local checks.
**Required E handling:** use the existing evidence-ref slots and enforce a single exact shared manifest ref/digest across all six rows; cross-check every candidate's selected handoff/checkpoint/ledger evidence against it. Do not add a top-level or candidate property.

### F3 — Current G02 request binding is matrix-oriented

**Severity:** `MEDIUM`
**Location:** `scripts/remaining_work_convergence_consumer.py::validate_g02_candidate_binding` and `scripts/preflight-remaining-work-launch.py::_validate_g02_convergence_matrix`.
**Scenario:** a request currently binds matrix digest, root IDs, constraints, and requested actions; if E does not also bind the exact selection/manifest lineage, current target movement and selected-record supersession can escape the preflight boundary.
**Required E handling:** extend the existing G02 preflight validation path to consume the exact selection/manifest and re-resolve current target and ledger/checkpoint state before mutation, while retaining all Task8 gates. Do not broaden into product integration.

## Final disposition

The artifacts are coherent as a read-only prebuild audit. No implementation was modified and no D selection or root handoff was created. The three findings are actionable constraints for a separately authorized Milestone E implementation, not unresolved defects in this documentation-only audit. Actual E execution remains gated by the absent Milestone D and separate authorization.

## Repository verifier evidence

Ran `bash scripts/verify-workspace.sh` from the isolated audit branch before push. Result: exit code `1`, with 2 failures among the repository-wide checks:

- `FAIL local branch is not main` — expected for this dedicated requested execution branch; the script was run without its special Task Mode because this audit is not an Atlas launch packet.
- `FAIL reference-pack source/map integrity status is INPUT_NOT_AVAILABLE` — source/map inputs were unavailable on this frozen authority checkout; the verifier explicitly treats this as not verified.

The verifier reported `PASS high-confidence secret scan has no tracked-file matches`; source-authorization completed with `unauthorized-count=0`. The audit does not change reference-pack inputs or unrelated repository state to clear those baseline checks. Artifact JSON parsing and `git diff --check` passed separately.
