# G01 Milestone E Prebuild Writer / Verifier Map

**Status:** `G01_E_PREBUILD_READY` (audit packet only)
**Audit mode:** read-only against approved authority `e3385f99571590fe72319524775781e3df68c192`
**Implementation snapshot inspected:** `32e84943f0ae2d21417f418e6ac90d4e32534f5a` (`implementation/g01-convergence-matrix-v1-task09-finalization-20261004`)
**Milestone D:** not present; Milestone E must not begin until D is accepted and E receives its separate authorization.

## Frozen matrix target

The existing `convergence-matrix.v1` candidate object already has slots for the requested normalized values: `candidate_generation`, candidate/tree/base SHAs, `changed_paths`, consumed/produced contract fingerprints, feature review, stale-base state and compared integration head, Problem/delta refs, evidence refs, owner, and allowed mechanical action. The closed schema remains unchanged. `candidate_generation` remains a non-empty string; the explicit handoff `generation_id` is copied as-is.

Future input authority is the exact committed six-root selection manifest and its explicitly selected root handoffs, ledger-head snapshots, and publication checkpoints. The writer must consume the manifest as an exact input. It must not choose from branch tips, globs, current Atlas state, or “latest” records. The frozen root order is `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03`.

## Existing function ownership

| Validation / transformation | Exact existing owner at inspected snapshot | Milestone E disposition |
|---|---|---|
| Read committed input manifest and evidence blobs | `scripts/create-remaining-work-convergence.py::_read_manifest`, `_load_committed_record`, `_load_records` | WRITER: input changes to exact selection manifest; load only the six named immutable handoffs and the existing pair/adjudication/constraint records. |
| Map the six candidate records to matrix v1 | `scripts/create-remaining-work-convergence.py::build_matrix_document` | WRITER: the only normalization point for copying handoff fields into existing candidate slots and inserting exact immutable manifest/handoff/ledger/checkpoint refs into existing `evidence_refs`. |
| Verify before writing and prevent overwrite | `scripts/create-remaining-work-convergence.py::write_matrix` | WRITER: retain verify-before-write, canonical bytes, atomic create, idempotent same-byte behavior, and refusal on different existing output. Refuse before output creation if any selection input fails. |
| Verify candidate Git identity, references, and candidate evidence cross-bindings | `scripts/remaining_work_convergence.py::verify_matrix_identity_and_evidence`, `_verify_all_evidence_refs`, `_verify_candidate_bindings` | VERIFIER: validate matrix values against the exact selected handoff bytes and manifest; keep the terminal receipt as historical supporting evidence, but do not use absent receipt fields as a substitute source for G01-only normalized fields. |
| Run full schema/core/pair/action/constraint validation | `scripts/remaining_work_convergence_pairs.py::verify_complete_matrix` | VERIFIER: keep as the shared full-verification entry point; only change if a new selection invariant cannot be cleanly enforced by the core validator. No schema change. |
| Read-only CLI | `scripts/verify-remaining-work-convergence.py::verify_matrix_path`, `main` | VERIFIER: continue passing exact raw bytes into `verify_complete_matrix`; no selection discovery or mutation. |
| Validate matrix/selection against G02 binding | `scripts/remaining_work_convergence_consumer.py::_read_and_verify`, `validate_g02_candidate_binding` | TASK8/G02_PREFLIGHT: verify the selected matrix plus manifest/handoff lineage and require request binding to exact matrix/selection digests and root vector. |
| Apply G02 launch refusal before mutation | `scripts/preflight-remaining-work-launch.py::_validate_g02_convergence_matrix`, `packet_preflight`, `workspace_preflight` | TASK8/G02_PREFLIGHT: perform current-target-head and supersession checks on the frozen selection before authorizing the G02 launch. Preserve existing Task8 checks and no-mutation-on-refusal ordering. |

The exact schema slots are in `schemas/orchestration/convergence-matrix.v1.schema.json` under `$defs.candidate` (lines 257–377 at the inspected snapshot). The matrix-v1 schema, generic terminal receipt contract, Atlas schemas/data, Frozen Cores, and root task definitions are `NO_CHANGE` in Milestone E.

## Required proof chain by field family

1. **Candidate identity:** writer copies generation ID, commit, tree, base, and changed paths only from the selected handoff; verifier compares them to the selected handoff and independently resolves the commit/tree and base-to-candidate path set.
2. **Contracts:** writer copies consumed and produced fingerprint arrays from immutable launch/output snapshots; verifier validates exact values and blob identity. Empty arrays require explicit empty snapshot evidence.
3. **Review and stale-base:** writer copies review status/ref/digest and closure-time stale status, compared head, and proof. Verifier binds each evidence record to task/SHA/tree/generation. G02 re-resolves the same approved target and refuses movement or stale status; it does not refresh the selected record.
4. **Problems and deltas:** writer copies complete inventories including each ID, typed immutable ref, and SHA-256. Verifier re-reads the exact bytes and validates ID/scope/digest. Empty inventories require explicit completeness evidence.
5. **Owner/action:** writer copies only explicit handoff disposition. Verifier checks allowed action semantics and supporting refs; this mapping grants no execution permission.
6. **Selection/checkpoint/ledger provenance:** writer inserts the exact committed selection manifest plus each selected handoff, checkpoint and ledger-head evidence reference into existing evidence-ref slots. Verifier proves those refs identify the same six frozen choices and digests. G02 compares them to current authoritative history and refuses movement/supersession.

## Known interface hazard to resolve inside the authorized E diff

At the inspected snapshot, `_verify_candidate_bindings` currently reads a terminal receipt and compares normalized values such as generation, compared head, changed paths, contract arrays, Problems and deltas to that receipt. The approved handoff design makes the immutable G01 handoff the source for these G01-specific fields while leaving generic receipts unchanged. E must switch those comparisons to the selected handoff (and preserve receipt provenance checks that remain valid); requiring generic receipts to grow missing G01 fields would violate the frozen boundary.

The matrix schema has no top-level selection-manifest property. Milestone E must use existing typed `evidence_refs` without adding a property. To make the cross-root snapshot unambiguous, verifier logic must require one exact shared manifest identity/digest to bind all six candidates and must prove each row's handoff/checkpoint/ledger references match that manifest. A valid matrix whose rows point at mixed manifests must fail.

## Scope boundary

This map does not create or select root records, author the absent Milestone D manifest contract, modify writer/verifier/preflight code, run G01, or perform G02 integration. `G01_E_PREBUILD_READY` means the mapping packet is ready for the future authorized Milestone E; it is not permission or a claim that prerequisites are met today.
