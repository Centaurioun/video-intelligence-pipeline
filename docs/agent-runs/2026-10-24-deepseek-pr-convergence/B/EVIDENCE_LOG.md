# Evidence Log — Goal VIP-IMPL-20261024-B

All commands were run from
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/vip-impl-b-source-gate3`
unless stated otherwise, with:
`PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src:experiments`, `-p no:cacheprovider`,
interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(Python 3.14.9, pytest 8.3.3, jsonschema 4.26.0). Synthetic fixtures only.

## 1. Frozen identities

| item | value |
| --- | --- |
| branch | `implementation/deepseek-pr-closure-20261024-source-gate3` |
| base | `17edacbe64983ae284f09a8386377200bf538ec3` (tree `2f44c4da3bb7b5fa68d1760d1a01d20988690417`) |
| source PR | #121 head `38ab121f6a6c76458c9ea5fa94eafb3578b1418a` (tree `c99b027233ae65e63a2aa4b11c4fb1d35c8c4f44`) |
| R3 report commit | `7d5ed9b1884a61512ab4c88ca263cc21f5cf02e4` |
| successor temporal commit | `e17d08f914...` (`fix(vip-fvs): refuse truncated timing boxes`; child of `d6acbba8e414829f082ffc7bcd0804d28a01d1ec`) |
| authority admin ref | `execution/execution-portfolio-20260924-v1/bootstrap` = `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` |
| worktree | `.worktrees/vip-impl-b-source-gate3` (isolated; not the dirty canonical checkout) |

## 2. Candidate composition and source-byte identity

- 23 non-shared paths checked out from `38ab121f6`; `sha256(content)` compared against
  R3 `DECISION_MATRIX.json` `content_sha256` for all 23: **23/23 match, 0 mismatches**.
- Shared paths from PR #121 deliberately excluded (R3 `DEFER_TO_SHARED_SECURITY_CONVERGENCE`):
  `scripts/verify-workspace.sh`, `tests/scripts/test_verify_workspace_source_authorization.py`.
- Successor temporal lineage carried from `e17d08f91`:
  `src/vip_fvs/source_snapshot.py` (+`VerifiedSourceTemporalBinding`,
  `bind_temporal_authority`/`verify_temporal_authority`, ISO-BMFF timing-box bounds
  validation, `SNAPSHOT_DECODE_TIMESTAMPS_INVALID`,
  `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`) and the successor integration test
  `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`.
  Resulting `source_snapshot.py` sha256
  `8ab9b75881710a5ce6589a9d8dfe7f01c795d44b13bb8adcd1eb5166616200e6`
  (git blob `946e20314f3868c8f651656289f60befac7eefb1`).

## 3. TDD evidence

**RED (candidate tree before any repair, before worker edits):**

    pytest tests/vip_fvs -q
    -> exit 1, 4 failed, 623 passed
    failures: test_real_cli_isolation.py::test_real_cli_dispatch_does_not_enter_synthetic_or_gate3
              (argparse SystemExit 2: new required prepare-real snapshot/quota flags),
              test_real_prepare_plan_authority_v3.py::test_prepare_calls_refinement_adapter_and_persists_full_record,
              test_real_preview_cli.py::test_public_preview_real_executes_full_generated_fixture_chain,
              test_real_preview_cli.py::test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch
              (all three: RealSourcePreparationRefusal PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED
              at src/vip_fvs/real_source_service.py:145)

This reproduces R3's PR-head finding (4 failed / 613 passed; +10 successor tests here).

**GREEN (after the three-file repair lane; no src change):**

    pytest tests/vip_fvs/adversarial/test_real_cli_isolation.py \
           tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py \
           tests/vip_fvs/integration/test_real_preview_cli.py -q
    -> exit 0, 8 passed (run twice, identical); baseline for those files was 4 failed / 4 passed

Repair nature: call sites brought to the already-frozen strict contract (required CLI flags;
exact 23-field `_FIELDS | _PREPARE_FIELDS` authorization envelope with canonical recomputed
`record_digest`; snapshot-bound request/probe/retrieval wiring). No assertion removed,
weakened, skipped, or xfailed by this candidate's repair delta. Separately, PR #121's own
bytes rewrite one base test intent in `tests/vip_fvs/unit/test_real_source_service.py`
(byte-identical to PR #121 head; probe-time mutation remains covered by
`tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py`); that difference is
PR #121 provenance, not candidate-attributable.

## 4. Test matrix (candidate)

| suite | result |
| --- | --- |
| `tests/vip_fvs` | **991 passed**, 0 failed (6.57 s) |
| `tests/gate3` | 1 passed |
| `tests/gate2` | 99 passed |
| `tests/gate0` | 477 passed (174.87 s) |
| `tests/gate1` | 120 passed |
| `tests/scripts` (PYTHONPATH adds `scripts`) | 34 failed, 202 passed |
| `pytest tests` in one process | collection errors (gate0/gate1 duplicate basenames; `scripts` not on path) — harness limitation, suites run individually |

`tests/scripts` candidate failures are **inherited**: the pristine `17edacbe` worktree
produced the identical 34-failure set (byte-for-byte identical `FAILED` list), including
`test_verify_workspace_source_authorization.py::test_real_amendment_records_match_manifest_identity`
(shared Root-H test, not edited here). No test regression is attributable to this candidate.

New coverage added by this candidate (all synthetic, no media/network):

| file | tests | focus |
| --- | --- | --- |
| `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py` | 15 | measured PTS/timebase only; VFR/reorder; nominal-FPS refusal; semantic class stays non-binding; evidence-class no-upgrade; truncated/duplicated timing boxes; digest/timebase tamper refusal |
| `tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py` | 8 | byte identity, revision-vs-digest authority, no-follow/regular-file, TOCTOU verify→consume boundary, bundle/receipt provenance round-trip |
| `tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py` | 55 functions / 341 cases | Draft 2020-12 conformance of `source_snapshot.v1`, `review_bundle.v3`, `real_receipt.v2`; negative cases; version segregation; cross-schema structural linkage; pinned schema gaps |
| `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py` | 10 | carried successor lineage |

## 5. Workspace verifier (source-authorization boundary)

Pristine `17edacbe`:

    bash scripts/verify-workspace.sh -> exit 1, 49 PASS, 5 FAIL

Candidate:

    bash scripts/verify-workspace.sh -> exit 1, 49 PASS, 6 FAIL

    SOURCE-AUTH current-root-identity=NOT_OBSERVED
    SOURCE-AUTH current-write-root=NONE
    SOURCE-AUTH unauthorized-count=1
    SOURCE-AUTH path="src/vip_fvs/source_snapshot.py" class=UNAUTHORIZED
    FAIL  unexpected source file exists outside authorized paths: "src/vip_fvs/source_snapshot.py"

Inherited failures present byte-identically at pristine base: local branch not main;
bootstrap/curation script compile; reference-pack integrity; prototype `.env.local` absence;
secret-scan match on `docs/audits/2026-10-08-branch-preservation-recovery-certification.json`.
The only introduced failure is the known source-admission blocker. Full analysis and exact
admission requirements: `AUTHORITY_ANALYSIS.md` in this directory. **Never report verifier
PASS for this candidate.**

## 6. Execution lanes (DeepSeek Harness teammates)

| lane | shared task | files (exclusive) | result |
| --- | --- | --- | --- |
| `repair-regressions` | task-1 | 3 existing test files | 8 passed twice; 0 failed |
| `temporal-tests` | task-2 | new `test_source_snapshot_temporal_safety.py` | 15 passed; adversarial package 128 passed |
| `provenance-tests` | task-3 | new `test_source_snapshot_provenance_hardening.py` | 8 passed; adjacent snapshot/probe tests 153 passed |
| `schema-conformance` | task-4 | new `test_vip_fvs_schema_conformance.py` + `SCHEMA_VERSION_POLICY.md` | 341 passed |

Each writer verified `git status` showed only its authorized paths; no writer touched
`src/`, `schemas/`, existing tests, docs outside its scope, or the shared files. No writer
used a writing git command. Model on every lane was `deepseek-flash` (see §7).

## 7. Model / reasoning policy evidence

- Root session config `~/.dsh/profiles/desktop/cordis.patch.yml`:
  provider `deepseek-official`, model `deepseek-flash`, `reasoningEffort: low`;
  plugin `subagent-model-selection-settings` `enabled: false` (children inherit root).
- `spawn_teammate` returned `"model": "deepseek-flash"` for all four children;
  `list_agents` reports model `deepseek-flash` for lead and all children.
- No HIGH/MEDIUM/MAX/OFF model, no other family, no escalation was requested or observed.
  LOW is enforced by profile inheritance (no per-child selection plugin).

## 8. Boundary compliance

- No canonical merge, no force-push, no destructive Git; no edits to `main`.
- No real-media edit, no protected/archive execution, no model download, no provider call.
- No schema mutation: the three schemas are PR #121 bytes verbatim.
- No source hardening invented beyond the carried successor; writers reported gaps instead
  of changing `src/`.
- Evidence published under `docs/agent-runs/2026-10-24-deepseek-pr-convergence/B/`.

## 9. Known limitations / reported gaps (not fixed in this candidate)

- Schema gaps G1–G8 (see `SCHEMA_VERSION_POLICY.md`): e.g. `source_revision_id` not bound to
  embedded snapshot evidence; digest fields format-only in schema; `source_snapshot.v1` has
  no version const; receipt lacks `byte_count <= max_source_bytes` cross-field constraint.
- Snapshot evidence has **no `captured_at`** field; `prepare_real_source` currently uses
  `"1970-01-01T00:00:00Z"` as bundle `created_at`. Recorded as provenance gap, not fabricated.
- `_candidate_from_hit` semantic width (+1.0 s) remains coarse and non-authoritative
  (R-13); semantic timestamps remain non-binding by test.
- Reorder detection is conservative (`observed_reordering = pts != dts` on sorted
  presentation enumeration); fails closed, cannot upgrade an unsupported claim.
- Verifier boundary and inherited failures as in §5.
