# Draft PR — Source Snapshot & Gate-3 Candidate Convergence (VIP-IMPL-20261024-B)

**Branch:** `implementation/deepseek-pr-closure-20261024-source-gate3`
**Base:** `main` @ `17edacbe64983ae284f09a8386377200bf538ec3`
**Sources:** PR #121 @ `38ab121f6a6c76458c9ea5fa94eafb3578b1418a` (23 non-shared paths),
successor temporal lineage @ `e17d08f91` (child of `d6acbba8e…`).

## Summary

Reconstitutes PR #121's coherent 23-path source-snapshot / Gate-3 candidate on current
`main`, repairs the four out-of-diff tests that failed on the original PR head, and carries
the later authorized successor lineage that binds temporal authority to source snapshots.
The two shared security/verifier paths from PR #121 are intentionally **not** included —
they belong to the Root-H single-writer integration lane.

## Included

- 3 new schemas: `schemas/vip_fvs/source_snapshot.v1.json`, `review_bundle.v3.json`,
  `real_receipt.v2.json` (verbatim PR #121 bytes; 23/23 `sha256` matched R3 matrix).
- 10 source files: `src/vip_fvs/{cli,coordinator,pilot_authorization,real_receipt,`
  `real_source_probe,real_source_service,refinement_adapter,review_bundle,source_snapshot}.py`
  and `src/gate3/refinement.py` (nine PR #121 `vip_fvs` sources + `gate3/refinement.py`;
  `source_snapshot.py` is carried from the successor lineage).
- 10 PR #121 test files plus the successor integration test
  `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`.
- Note: PR #121 itself rewrites one base test intent in
  `tests/vip_fvs/unit/test_real_source_service.py` (the old
  `test_source_mutation_between_measured_probe_and_refinement_is_quarantined` becomes
  `test_source_mutation_after_capture_does_not_change_authoritative_probe_bytes`; probe-time
  mutation remains covered by
  `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py::test_source_mutation_after_probe_is_quarantined`
  and capture-time mutation by `SOURCE_CHANGED_DURING_CAPTURE`/`SOURCE_DIGEST_MISMATCH`).
  That file is byte-identical to PR #121 head and is not part of this candidate's repairs.
- The 4 original PR-head failures repaired **in tests only** (no source change): required
  `prepare-real` snapshot/quota flags; exact `_FIELDS | _PREPARE_FIELDS` authorization
  envelope with canonical recomputed `record_digest`; snapshot-bound request wiring.
- New synthetic safety coverage: Gate-3 temporal-safety (15 tests), snapshot provenance
  hardening (8 tests), schema conformance (55 functions / 341 cases).
- Evidence: `docs/agent-runs/2026-10-24-deepseek-pr-convergence/B/`.

## Excluded (Root-H lane)

- `scripts/verify-workspace.sh`
- `tests/scripts/test_verify_workspace_source_authorization.py`

## Test evidence (synthetic only)

| suite | result |
| --- | --- |
| `tests/vip_fvs` | **991 passed / 0 failed** |
| `tests/gate3` | 1 passed |
| `tests/gate2` | 99 passed |
| `tests/gate0` | 477 passed |
| `tests/gate1` | 120 passed |
| `tests/scripts` | 34 failed / 202 passed — **identical failure set to pristine `17edacbe`** (inherited) |

Original PR-head baseline was 4 failed / 613 passed; this candidate's pre-repair RED was
4 failed / 623 passed, then GREEN 8/8 in the repaired files.

## Known blocker — source admission (not bypassed)

The workspace verifier reports 49 PASS / **6 FAIL** vs pristine 49 PASS / 5 FAIL. The single
introduced failure is:

    SOURCE-AUTH current-write-root=NONE
    SOURCE-AUTH path="src/vip_fvs/source_snapshot.py" class=UNAUTHORIZED
    FAIL unexpected source file exists outside authorized paths: "src/vip_fvs/source_snapshot.py"

There is no machine-checked mutation grant (canonical-ref branch-scoped root slot + packet +
positive owner-authorization witness) for this branch, so the new source path cannot be
source-admitted from this lane. Exact admission requirements are recorded in
`AUTHORITY_ANALYSIS.md`. **This PR must not be described as verifier PASS**, and merges
require an owner-authorized admission step. The other 5 verifier failures are inherited
from `17edacbe` and are byte-identical at the pristine base.

## Temporal / evidence correctness

- Source-native PTS/timebase remains the sole authority for exact temporal boundaries.
- No nominal-FPS frame-position derivation; declared frame rate cannot rewrite measured
  positions.
- Semantic/editorial candidate timestamps remain `MATCHED`, non-binding, explicitly not
  edit boundaries; evidence-class downgrade is refused.
- Truncated/duplicated ISO-BMFF timing boxes, digest tampering, and timebase mutation
  refuse closed.

## Draft status

Draft PR for owner review. No canonical merge; owner retains merge control. Do not merge
until source admission is resolved by the authority/Root-H owner.

Independent read-only review of frozen candidate `84dcc3e9b`:
**APPROVE_CANDIDATE_PENDING_SOURCE_ADMISSION** — one blocking condition (the disclosed source
admission above), no candidate-attributable blocking defect. Memo:
`docs/agent-runs/2026-10-24-deepseek-pr-convergence/B/INDEPENDENT_REVIEW.md`.
