# Certifier B — pre-registered independent attack list (BEFORE reading the gen-2 claim)

Written before reading `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`.
Derived only from the execution contract §2/§3/§4 and the code at
`a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932` (branch tip `5cb60cf`, docs-only delta).

Verdicts are filled in only after execution; predictions below are pre-registered so that a
surprise (EXPLOIT where REJECT was predicted, or vice-versa) is visible rather than rationalised.

## S1 Named-byte / FR-01
- B01 measurement artifact: declared digest, NO declared byte source -> predict REJECT
- B02 artifact: real digest of fixture A + pts/duration of fixture B -> predict REJECT
- B03 artifact: `files_hashing_to_declared_digest` non-empty but wrong paths -> predict REJECT
- B04 artifact: `source_path` names bytes that do NOT hash to the declared digest -> predict REJECT
- B05 artifact passed as dict vs as persisted file: behaviour must be identical -> predict REJECT both
- B06 `recompute_tail` second consumer with a strict contiguous sub-table -> predict REJECT
- B07 `refine` forged table enumeration against honest digest -> predict REJECT (named non-binding)

## S2 Temporal / FR-02
- B08 reordered (`ctts`) bytes: can an honest refinement bind at all? (functional probe)
- B09 `source_frame` endpoint beyond the retained enumeration -> predict REJECT
- B10 bool/float endpoints -> predict REJECT
- B11 bool/float stream identity -> predict REJECT
- B12 duplicate-PTS retained ordinals: distinct ordinals, binding retained -> predict ACCEPT-honest
- B13 `source_frame` tail end expressed as duration ticks (not ordinal count) -> predict REJECT
- B14 stripped `dts_ticks` on a reorder-required record -> predict REJECT (T8)
- B15 decode-order enumeration presented as presentation order -> predict REJECT

## S3 Evidence / QC / FR-06 / FR-14
- B16 fabricated MATCHED support with no C2 byte authority -> predict REJECT
- B17 MEASURED support stripped of C2 byte authority -> predict REJECT
- B18 support bound to a different byte source digest -> predict REJECT
- B19 forged/absent/empty `named_input_digest` -> predict REJECT
- B20 observation naming a different digest / tampered measured stream -> predict REJECT
- B21 coercible bool/float stream identities in observation -> predict REJECT
- B22 `MATCHED` relabelling of a byte-blocked record -> predict REJECT

## S4 Receipt / run / FR-07 / FR-08 / FR-09
- B23 wholly fabricated but arithmetically consistent manifest + honest aux evidence (library API) -> predict EXPLOIT (admitted residual)
- B24 same through the shipped `scripts/make-gate3-receipt.py` -> predict EXPLOIT (admitted residual)
- B25 candidate-SHA-shaped value used as `idempotency_key` only -> predict REJECT
- B26 absent / empty `output_artifact_digests` -> predict REJECT
- B27 forged digest entry -> predict REJECT
- B28 unresolvable inventory path -> predict REJECT
- B29 incomplete inventory -> predict REJECT
- B30 manifest attempt id not cross-bound to verifier attempt -> predict REJECT
- B31 empty resource evidence -> predict REJECT
- B32 contradictory/absent resource ceilings -> predict REJECT
- B33 pass count exceeds modules_executed -> predict REJECT
- B34 manifest omits `tests_passed` while attestation carries `expected_total_tests` -> predict REJECT (suspected attribution bypass)

## S5 Relations / FR-12
- B35 bare caller dict mapping (no digest/parents/provenance) licenses cross-space DUPLICATE -> predict REJECT
- B36 unverified mapping (`residual=None`) -> predict REJECT
- B37 `exact` mapping connecting neither record's domain pair -> predict REJECT
- B38 explicit `from_domain`/`to_domain` swapped against `hop` -> predict REJECT
- B39 mapping-like object whose `.get` raises -> predict REJECT without exception
- B40 records missing `start`/`end` -> predict REJECT (named deterministic)
- B41 non-mapping record (None) -> predict REJECT (named deterministic)

## S6 Plan / chain / FR-11 / FR-13 / FR-15
- B42 REAL plan with empty `source_revision_ids` -> predict REJECT
- B43 refinement with `None`/empty `source_revision_id` in a REAL plan -> predict REJECT
- B44 plan pinned to an unlisted source revision -> predict REJECT
- B45 overlapping same-track placements -> predict REJECT
- B46 A.6 placement id resolved from a partial record -> predict REJECT
- B47 A.6 id resolved from a record contradicting plan_id/plan_revision -> predict REJECT
- B48 plan record omitting plan_id/plan_revision (cross-bind skipped) -> predict REJECT
- B49 two materially different revisions sharing one `digest` (projection omits refinement content) -> predict REJECT/no-collision
- B50 SYNTHETIC_FIXTURE plan with empty source set -> predict ACCEPT (non-authoritative by scope)

## S7 Real / synthetic boundary
- B51 caller-authored `human` decision flips `export_eligible` -> predict REJECT
- B52 `build_fixture_attestation` never real-authority -> predict REJECT-of-authority (False)
- B53 production-scoped plan to the synthetic render adapter -> predict REJECT
- B54 rendered artifact forced `production_eligible=True` -> predict REJECT
- B55 plan record with omitted `plan_scope` rendered by the synthetic adapter -> predict ACCEPT-as-synthetic (no production leak)
