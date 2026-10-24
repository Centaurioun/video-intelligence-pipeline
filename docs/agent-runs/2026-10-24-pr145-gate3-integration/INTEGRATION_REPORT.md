# PR #145 + PR #139 Gate-3 Integration Report (2026-10-24)

Development-policy baseline: PR #145 (`DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`,
ADR-0003). This report records the implementation candidate stacked on PR #145.

## Branch identity

| Item | Value |
| --- | --- |
| Branch | `implementation/pr145-gate3-integration-20261024` |
| Base | PR #145 head `5b3131d97db63f3c787d39badffc8fb247535127` (PR #145 still open) |
| Merge commit (PR #139 integration) | `4e4b2552a` — `git merge --no-ff refs/pr-heads/139`, zero conflicts |
| Verifier secret-scan repair | `3e6a78559` |
| Gate-3 defect repairs | `21809f850` |
| HEAD | `21809f850bb182942f6e2b0841c2151885f59ef1` |
| Tree | `06e14f46241d25ce2db36488cf4c75510ec531cf` |
| Canonical main (not merged, not touched) | `17edacbe64983ae284f09a8386377200bf538ec3` |

## Integration outcome

PR #139 (`8a6e7a7ba`, 37 files) merged cleanly onto the PR #145 baseline with no
conflict resolution. `src/vip_fvs/source_snapshot.py`, the three new schemas,
the four new Gate-3 test files, and all PR #139 module changes are byte-identical
to the PR #139 head apart from the two repairs below.

Repairs (TDD, synthetic fixtures only):

1. `scripts/verify-workspace.sh` — the `sk-[A-Za-z0-9_-]{20,}` detector matched
   the substring `sk-packet-...` inside ordinary words such as `task-packet-...`,
   turning historical evidence paths into false credentials. Ported the only
   still-compatible hardening from PR #143: require a leading non-alphanumeric
   boundary (`(^|[^[:alnum:]])sk-...`). RED→GREEN proven in
   `tests/scripts/test_verify_workspace_source_authorization.py`.
2. `src/vip_fvs/source_snapshot.py` — (a) a snapshot published by
   `os.rename` and then failing its own post-publish `verify()` was retained in
   the private store forever, consuming `max_store_bytes` quota; it is now
   discarded before re-raising. (b) the only unprefixed refusal code
   (`TEMPORAL_DECLARATION_INVALID`) is now
   `SNAPSHOT_TEMPORAL_DECLARATION_INVALID`.
3. New `tests/vip_fvs/unit/test_source_snapshot_temporal_refusals.py` (16 tests)
   covers the declaration layer, the rollback invariant, and the previously
   unasserted public `verify_temporal_authority` field/type/declaration layers.

## Tests executed

Environment: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(3.14.9, pytest 8.3.3), `PYTHONPATH=src:experiments:scripts`.

| Suite | main `17edacbe6` | branch `21809f85` |
| --- | --- | --- |
| `tests/gate0` | 477 passed / 0 failed | 477 passed / 0 failed |
| `tests/gate1` | 120 / 0 | 120 / 0 |
| `tests/gate2` | 99 / 0 | 99 / 0 |
| `tests/gate3` | 1 / 0 | 1 / 0 |
| `tests/vip_fvs` | 597 / 0 | 1007 / 0 (+410 new) |
| `tests/scripts` | 202 / 34 | 147 / 33 |

Gate-3 source-snapshot focus: `test_source_snapshot.py` 11 passed,
`test_source_snapshot_provenance_hardening.py` 8, `test_source_snapshot_temporal_safety.py`
15, `test_source_snapshot_temporal_authority_successor.py` 10,
`test_vip_fvs_schema_conformance.py` 341, `test_source_snapshot_temporal_refusals.py`
16 — `pytest tests/vip_fvs tests/gate3` = **1008 passed, 0 failed**.

Regression disposition: **no suite gained a failing test**. The branch
`tests/scripts` failure set is a strict subset of main's; the single difference is
the removal of `test_real_amendment_records_match_manifest_identity`, whose
behaviour ADR-0003 intentionally removed. The 33 remaining failures are
inherited from canonical main: 32 in `test_preflight_remaining_work_launch.py`
(stale atlas fixture without `overlay_ref`, refused by
`scripts/preflight-remaining-work-launch.py:131-137` as `overlay_ref_mismatch`)
and 1 in `test_verify_remaining_work_atlas.py`.

Workspace verifier: branch reports `DISABLED  development source authorization:
DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER` plus 4 inherited
environment/worktree failures (branch-is-not-main by design; system `python3`
3.9.6 too old for the compile check; reference-pack integrity; absent gitignored
`prototypes/google-video-analyzer/.env.local` in a fresh worktree). Canonical
main reports 5 failures — the same 4 plus the secret-scan false positive that
this branch fixes.

## PR #143 (Root-H) reconciliation

PR #143 (13 files) contains **no product/root-H source implementation**; it is
the development-authorization verifier (`scripts/verify-workspace.sh`, +1808)
plus evidence documents and admission proposals. Classification against ADR-0003:

- **A — still valuable and compatible:** the `sk-` token-boundary fix. Ported.
- **B — superseded by ADR-0003:** `SOURCE_MUTATION-AUTH`, `root-h-mutation-base.v2`,
  `root-h-owner-decision-witness`, the positive-grant hard-deny, and the
  strict-JSON/byte-read hardening of that removed block.
- **C — conflicting with the new development policy:** the mutation gate itself.
- **D — requiring a separate decision:** none remaining.

PR #143 is therefore superseded; its historical evidence is preserved untouched.

## Preserved security controls

Runtime (non-development) controls remain intact: immutable source media
(`O_NOFOLLOW` reads, private 0700/0400 store, digest-bound evidence), exact
source-native PTS/timebase from measured `stts`/`ctts`, no nominal-FPS frame
arithmetic, refusal of invalid/ambiguous temporal evidence, separation of
semantic timestamps from measured edit boundaries, evidence-class integrity,
credentials/secret scanning (tightened, not weakened), and the runtime
developer-local pilot envelope for real-source operation.

## Residual technical issues (not fixed here)

- `_validate_iso_bmff_timing_bounds` and `parse_iso_bmff_timing` each read the
  whole snapshot, so a binding peaks at 2× snapshot size (bounded by
  `max_source_bytes`); a single-read API would remove the duplication.
- `SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID` is masked to
  `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` by the broad
  `except (OSError, ValueError, struct.error)`; the specific code is only
  visible via `__cause__`, and PR #139 tests assert the generic code.
- Schema hygiene debt pinned by intentional gap tests: `source_snapshot.v1`
  evidence is unversioned, and `review_bundle.v3.json` repeats
  `record_schema_version` as a stray root keyword.
- Inherited: 33 `tests/scripts` failures on canonical main.

## Owner merge order

1. PR #145 → main (must merge first; this branch is based on its head).
2. This integration PR (base retargets to main automatically after #145).
3. Close PR #139 as superseded (content integrated and repaired here).
4. Close PR #143 as superseded (mechanism removed by ADR-0003; hardening ported).
5. Unaffected: PR #137 then PR #142.

No Gate promotion, no canonical-main merge, no real-media/provider activity was
performed by this work.
