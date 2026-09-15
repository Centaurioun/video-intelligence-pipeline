# Gate-3 Functional Prototype Completion Reconciliation

**Date:** 2026-09-15
**Owner:** independent canonical reconciliation agent (admin/canonical role only)
**Disposition:** `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`
**Authorization:** explicit, bounded, documentation-only owner authorization for one canonical-`main`
reconciliation commit. No code, contract, schema, test, or media change; no repair; no promotion; no push
beyond the authorized canonical reconciliation.

---

## 1. Trigger

The Gate-3 local synthetic functional-prototype epoch reached its owner functional finish line.

Terminal claim: a Gate-3 functional prototype runs end-to-end locally on synthetic input, produces
decodable output media, and emits a chain-scoped receipt. The claim was checked against the exact local
candidate and runtime evidence by a fresh read-only reconciler
(`run-20260915-gate3-functional-acceptance-reconciliation`, eight lanes A–H). No repair and no
security re-open was performed.

This audit performs the separate canonical-`main` reconciliation step for that accepted epoch. It is
additive: it does not rewrite, supersede, or reinterpret any Gen-1/Gen-2/Gen-3 static freeze or
certification artifact.

## 2. Frozen facts recorded

| Field | Value |
| --- | --- |
| Accepted functional code SHA | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| Accepted evidence head (docs-only over the code SHA) | `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` |
| Base / frozen candidate | `d36765212ecb34e0aa7565998b47969a2253d67e` |
| Functional branch / worktree | `experiment/gate3-functional-prototype-v1` in `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` |
| Corrected docs preservation tip | `d02186627ddb48113b79ddd97022dfc5062200bf` |
| Independent acceptance audit ref/SHA | `audit/gate3-functional-acceptance-reconciliation-20260915` @ `30ba82a8cc7dcec0273b072f8b828c6deae086ba` |
| Gate-3 controller ref/SHA after update | `controller/gate3/portfolio-v1` @ `3ba8bc1f8975fca77f206e7089d65c794201ebee` |
| Preserved remote authority / plan refs | `origin/experiment/gate3-authority-protocol-v1` @ `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7`; `origin/planning/gate3-authority-protocol-v1` @ `c926195b19edea00171f1824299dbb9d4cbdde02` |
| Functional remote ref | `origin/experiment/gate3-functional-prototype-v1` @ `d02186627ddb48113b79ddd97022dfc5062200bf` |
| Functional disposition | `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED` |
| Historical static-security disposition | `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` (unchanged) |
| Deferred-hardening marker | `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` (unchanged) |
| Current authorized maturity | `M1_CONTRACTED` |
| `M3_SYNTHETIC_READY` | `EVIDENCE_SUPPORTED` |
| `M3_PROMOTION` | `OWNER_RULING_PENDING` |
| Gate-3 functional development | `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE` |
| Gate-3 frontier | `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` |

## 3. Canonical base

| Item | Value |
| --- | --- |
| `CANONICAL_MAIN_START_SHA` | `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1` |
| Admin worktree / branch | `/Users/yusuf/Repos/video-intelligence-pipeline` / `main` |
| `CANONICAL_MAIN_END_SHA` | recorded in the terminal report for this reconciliation; a commit cannot cite its own identity |

`origin/main` was not advanced or overwritten. No force push, hard reset, `git clean`, or destructive
branch/worktree operation occurred. Only documentation paths changed.

## 4. What was verified and how

Items below are `MEASURED`/`MATCHED` in the independent reconciler's own runs unless noted; nothing is
inferred from the builder's prose.

1. **Lineage/scope (`MATCHED`).** The three SHAs exist in the order `d367652 → 1eddef9 → dadbcfc`;
   exactly five paths changed across the epoch; the contract blob
   `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` is unchanged at all three revisions; no
   provider/network/model code and no committed binary media; canonical `main` untouched.
2. **Real output media (`MEASURED`).** The prototype's own chain spawns local `ffmpeg` and writes an
   actual decodable H.264 output. Independently reproduced: `ffprobe` exit `0` (`h264`, time base
   `1/15360`, `1.000000 s`, 30 frames), `ffmpeg -f null -` exit `0`, output
   `sha256 8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966`. This is not
   external-fixture manufacture: the tests call the prototype chain/CLI and only observe.
3. **Temporal/VFR (`MEASURED`).** `F1 = (16384 − 1024)/15360 = 1` exactly from measured PTS; the naive
   `779*25//1000 = 19` alternative is reproduced as wrong against the measured ordinal `4`; half-open
   semantics are frozen in `docs/architecture/CANONICAL_CONTRACTS.md` (lines 101–102).
4. **Placement / mapping / reverse (`MEASURED`).** tick `9216 → p2`; tick `18432 → none`; the production
   `check_no_overlap` path is in use; reverse resolution `p1 → [1024, 10240]`, `p2 → [15360, 24576]`.
5. **Verifier / technical QC (`MEASURED`).** The verifier is in-chain and re-derives over the produced
   `source.mp4`; a byte-flip control fails closed; QC cannot PASS without re-measured attested support.
6. **Terminal receipt (`MEASURED`).** The chain-scoped receipt's only blocked axis is
   `SUITE_COMPLETENESS_NOT_DERIVED` (108 named errors = 97 `MODULE_EXECUTION_RECORD_MISSING` + 11
   `harness-local:` `NOT_IN_INVENTORY`; zero resource/verifier/manifest/discriminating errors). The
   blocking decision is made by the **production** inventory cross-check (`receipt.py:324-326` via
   `runmanifest.module_execution_errors`). The authoritative `docs/gate3/evidence/receipt.json` is
   reproducibly claimable at `1eddef9` (`m3_would_be_claimable: true`, `m3_blocked_by: null`,
   `evidence_errors: []`), reproduced by the root in a fresh detached `1eddef9` worktree. The
   two-artifact separation is designed, not fabricated.
7. **Rerun / durability / suite (`MEASURED`, partial).** `F3`, 888 tests, 97 modules, 4/4 media digests
   and the static PASS were reproduced. The receipt axis fails only *at the docs-only evidence head*
   (the HEAD-binding property recorded under limitation `F-1`-adjacent notes below); that is a
   HEAD-binding property of the receipt CLI, not a claim-path defect.

## 5. Non-claims

`NOT_CLAIMED`: production readiness.
`NOT_AUTHORIZED` / `NOT_OBSERVED`: protected/archive media editing, export, or validation; real-media
validation.
`NOT_AUTHORIZED` / `NOT_EXECUTED`: provider, cloud, or model execution for Gate 3.
`NOT_AUTHORIZED`: Gate promotion; maturity promotion beyond the current authorized ceiling.
Also not claimed: hostile-input authority/provenance security, trust-root or real-principal
authentication, `M4` readiness, and any rewrite or reinterpretation of Gen-1/Gen-2/Gen-3 static freeze or
certification artifacts.

`AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` remains the historical static-security disposition and
is not cleared, softened, or superseded by this functional acceptance.

## 6. Known non-blocking limitations

Recorded, **not repaired**; each requires a separately authorized epoch.

- `F-1` The harness exit gate does not consume the verifier verdict (`functional_prototype.py:577-578`):
  a non-repo-root invocation can exit `0` with `all_checks_passed: true` while its own verifier report
  says `FAIL`. No false claim propagates (the summary records `verdict: FAIL` and the receipt stays
  blocked), and canonical repo-root runs are genuinely PASS/PASS. Medium gate weakness, not a
  claim-path defect.
- `F-2` The decodable output media is produced and digest-staged but not semantically bound to the
  mapping/QC chain (mapping is envelope-bound). The MP4 digest is recompute-verified fail-closed in the
  run manifest, but no Gate-3 semantic consumes it.
- `F-3` Self-declared QC check labels (`functional_prototype.py:423,425`) write literal `"PASS"`; the
  underlying facts are computed but the labels are not re-derived by `qc.py`.
- `F-4` The chain-lease `observed_wall_clock_seconds` is implausible (~6e-05 s) because the lease wraps a
  near-no-op; it is non-null, so substance checks pass, but the figure is not a credible wall clock.
- `F-5` `render_adapter.py:328-337` contradiction precheck is inclusive and iterates a per-segment
  cross-product; it is fail-closed and unreachable on the honest path (`params == {}`).
- `F-6` (documentation accuracy only; **corrected** by the docs-only tip `d021866…`): the functional
  handoff §3 plan citation range was `:6484-6486` but the predicate is at line `:6487`; and §6 did not
  state that the step-5 receipt command is reproducible only with worktree HEAD at `1eddef9`, nor that
  the eight recorded digests are run-scoped snapshot values of untracked `docs/gate3/**` files. The
  first-pass reconciliation note that `verification-report.json 3716a3e3…` was missing or a duplicate
  was **withdrawn**: `3716a3e3…` is the handoff-run `verifier_report_digest`, a value distinct from
  `container_measurement_digest` `86dd06c5…`. The `dde6045` commit message saying "6 controls" where
  the final SHA has 7 is unrewritable historical metadata.
- `F-7` No local owner "functional-prototype completion brief" exists; the governing finish line used is
  the execution contract plus the functional handoff.

None of `F-1`–`F-5` or `F-7` is a deferred security/authority finding, and none prevents the supported
local synthetic Gate-3 functional prototype from operating end-to-end at `1eddef9` from the repository
root. All `docs/gate3/**` digests are run-scoped and not replay-stable except `container-measurement.json`.

## 7. Maturity ruling

`M1_CONTRACTED` remains the current authorized maturity. `M3_SYNTHETIC_READY` is `EVIDENCE_SUPPORTED` by
the authoritative receipt, but the receipt records `maturity_claimed = M1_CONTRACTED` and
`promotion_requires = "explicit owner promotion record referencing this run"`. Therefore
`M3_PROMOTION = OWNER_RULING_PENDING`; no self-promotion occurs here.

## 8. Stop rule

Gate-3 functional development is `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`; the frontier is
`FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`. No further Gate-3 audit or repair
campaign is authorized. The next movement requires new explicit owner direction. Protected/real media,
provider/cloud/model execution, and Gate promotion remain unauthorized.

## 9. Canonical documents updated by this reconciliation

1. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — Gate-3 functional epoch, refs, dispositions,
   non-claims, stop rule.
2. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` — Gate-3 section/frontier and next-action row.
3. This audit file.

`docs/project/00_PROJECT_CHARTER.md` is unchanged (durable mission/invariants unaffected).

## 10. Evidence pointers

- Acceptance run ledger and lane memos (preserved on `audit/gate3-functional-acceptance-reconciliation-20260915`,
  not on canonical `main`): `docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/ledger.md`
  and `lanes/`.
- Gate-3-local functional handoff (functional worktree, not canonical `main`):
  `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` at evidence head `dadbcfc4…`,
  corrected at `d021866…`.
- Gate-3-local state index: `docs/gates/gate3/COORDINATOR_STATE.md` on `controller/gate3/portfolio-v1`.
- Historical static-security adjudication at the authority tip:
  `origin/experiment/gate3-authority-protocol-v1` → `ROOT_ADJUDICATION.md`.

Paths in this section that live in a Gate worktree are literal paths, not canonical-`main` relative links.
