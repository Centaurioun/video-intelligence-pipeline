# Gate-3 Functional Prototype Completion — Durable Local Handoff

**Run id:** `run-20260915-gate3-functional-prototype-v1`

**Additive artifact.** This document records a *functional* execution epoch. It does **not** rewrite,
supersede, or reinterpret any Gen-1/Gen-2/Gen-3 static freeze or certification artifact, and it does
**not** change the historical terminal state `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`.

| Field | Value |
| --- | --- |
| Isolation worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` |
| Functional branch | `experiment/gate3-functional-prototype-v1` |
| `BASE_CODE_SHA` | `d36765212ecb34e0aa7565998b47969a2253d67e` (`GEN3_CANDIDATE_SHA`) |
| `FINAL_FUNCTIONAL_CODE_SHA` | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| `EVIDENCE_HEAD_SHA` | the docs-only commit carrying this file; resolve with `git log -1 --format=%H -- docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` |
| Commit order | `d367652` (base) → `dde6045` (repairs + harness) → `f8b031d` (handoff v1, docs-only) → `1eddef9` (review integration, code) → docs-only head |
| Preserved historical terminal state | `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` (unchanged) |
| Unresolved hardening state | `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` |
| Frozen candidate / authority branch / canonical `main` | unmodified (`experiment/gate3-authority-protocol-v1` = `edd4732…`, `main` = `d7ad5a6…`) |

## 1. Local state identity — `LOCAL_STATE_VERIFICATION = VERIFIED`

Verified by direct local Git evidence, not by remote assumption:

| Reported identity | Local evidence |
| --- | --- |
| Branch point `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` | exists; merge-base of the planning chain and the implementation chain; ancestor of the candidate |
| Design spec `b974582134f193bdd262edc4f80eadca5bf74d3e` | exists on `planning/gate3-authority-protocol-v1`; descendant of the branch point |
| Implementation plan `c926195b19edea00171f1824299dbb9d4cbdde02` | exists on `planning/gate3-authority-protocol-v1`; descendant of `b974582` |
| Frozen candidate `d36765212ecb34e0aa7565998b47969a2253d67e` | exists; `GEN3_CANDIDATE_SHA` per `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN3_FREEZE.md`; on `experiment/gate3-authority-protocol-v1`; ancestor of `edd4732`; 75 commits after the branch point |
| Docs/evidence tip `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` | exists; branch tip of `experiment/gate3-authority-protocol-v1`; docs-only over the candidate |
| `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` | recorded in `ROOT_ADJUDICATION.md` (sealed A/B/C all `BLOCKERS`). That file is **not** on this functional branch; read it at the authority tip: `git show edd4732:docs/agent-runs/run-20260915-gate3-authority-protocol-v1/certification/ROOT_ADJUDICATION.md` |

The spec/plan commits live on the **planning** branch and are *not* ancestors of the implementation
candidate (both fork from the same branch point). The candidate is therefore used as the functional
code base and the planning docs are read as authority — no substitution occurred.

## 2. F0 — environment and executable-path preflight

| Item | Value |
| --- | --- |
| Python | `3.14.7` at `/opt/homebrew/bin/python3` |
| FFmpeg | `9.0.1` at `/opt/homebrew/bin/ffmpeg` |
| FFprobe | `9.0.1` at `/opt/homebrew/bin/ffprobe` |
| Base worktree state | clean at `d367652…` |
| Artifact convention | `.gate3-artifacts/` (git-ignored) for chain artifacts; `docs/gate3/**` is the authoritative runner's local-only output directory and is deliberately kept untracked |

**Supported executable surfaces at the candidate:** `scripts/run-gate3-suite.sh` (authoritative suite
runner: run manifest + per-module execution records + lease evidence), `scripts/verify-gate3.py`
(subject-bearing independent verifier), `scripts/make-gate3-receipt.py` (receipt CLI), and
`gate3_static_checks.py`. F0 smoke: `python3 scripts/verify-gate3.py` → exit `0`, `AGREE`, all four
checks `PASS`.

**Executable-path gap found (in scope).** The `RT-03` chain
(`fixture → refinement → synthetic decision → plan → placement → render → mapping → reverse
resolution → verifier → technical QC → receipt`) existed **only as unit-test choreography**
(`test_fr15_full_chain.py`, `test_gen3_full_chain.py`, `test_m3_end_to_end.py`). No shipped entry
point executed the chain. The owner brief classifies this as an in-scope functional gap; it is
remedied by the thin prototype runner in §5.

**Media observation.** `render_adapter.render_synthetic` is, by contract, a *synthetic attribution*
render (`RENDER_KIND = "SYNTHETIC_TEST_HARNESS"`): it writes a deterministic metadata envelope, not
decodable pixels. This is the frozen `RT-03` "synthetic non-production render" semantics. The
committed fixture recipes are container-structure ISO-BMFF (no decodable samples) but **are**
ffprobe-readable as a video stream. The owner brief additionally requires actually decodable source
and output media, which is delivered at the harness layer with local `ffmpeg` — no frozen Gate-3
module or T1–T11 semantic was changed.

## 3. Functional repairs

Three repairs were made under systematic-debugging + TDD (observed RED → minimal GREEN → adjacent
regression). R1 is a frozen-module bug; R2/R3 are defects in the new harness.

### R1 — reverse resolution used an inclusive upper bound against half-open placements

* **Root cause.** `src/gate3/render_adapter.py::SyntheticRenderAdapter.resolve_output_frame` selected
  a segment with `lo <= frame <= hi`, while `src/gate3/placement.py:12` freezes every
  `TimelinePlacement` to `endpoint_semantics == "half_open"` (any other value raises
  `ValueError("outside initial scope")`). A placement therefore owns `[lo, hi)`.
* **Corroborating authority (independently found in review).** The authorized implementation plan
  `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:6484-6487` itself specifies
  `if lo <= output_tick < hi:` for `resolve_output_frame`; `placement.py:33-45` documents
  "[0,100)/[100,200) are adjacent"; `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:21` lists
  "T1 half-open interval/tail rule" among the frozen rules that are **not** reopened. R1 therefore
  aligns a selection predicate with frozen T1; it does not reopen or redesign T1.
* **Observed defect.** With two valid contiguous placements `[0,100)` and `[100,200)`, rendered
  coordinate `100` (placement 2's inclusive origin, placement 1's exclusive end) reverse-mapped to
  placement 1, and coordinate `200` (outside every half-open placement) still resolved to placement
  2. Both are wrong reverse mappings on a supported path.
* **Fix.** Selection predicate is now `lo <= frame < hi` (single line, root cause).
* **Tests.** `tests/gate3/test_reverse_resolution_half_open_boundary.py` — 7 controls over real
  `TimelinePlacement` records and the real adapter. RED at the candidate (4 failures), GREEN after the
  fix. Non-vacuousness independently re-proved by reverting the one-line fix: 4/7 boundary controls
  fail and the F2 multi-placement control fails. All pre-existing reverse-resolution controls probe
  interior coordinates or inclusive origins and stayed green (59 focused adjacent tests).

### R2 — harness-side defects in the new runner

* **R2a.** `lease.evidence()` was observed *inside* the lease context, so
  `observed_wall_clock_seconds` was `null` and the receipt failed closed with
  `RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:OBSERVATION_ABSENT:observed_wall_clock_seconds`. Fix mirrors the
  authoritative runner (`run-gate3-suite.sh` observes the lease after its `with` block).
* **R2b.** The discriminating-VFR control was not the container the receipt's measurement named, so
  the receipt failed closed with `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`. The receipt
  axis is now chain-bound when the chain source is CFR, and grounded on its own committed CFR control
  when the chain deliberately runs a VFR source.

### R3 — self-referential / self-reported steps in the harness (found by bounded code review)

A bounded independent code review of `dde6045` returned **no blockers** and five non-blocking
corrections. The three that removed a real self-referential or self-reported step were integrated;
the optional frozen-module change was declined because it is off the honest path.

* **C1.** The plan was built from bare placement-id strings, which made `plan.py`'s FR-13
  construction invariant (`validate_placement_set`) vacuous — exactly what `plan.py:38-45` warns
  against — while the harness substituted its own overlap predicate. Now the complete A.7 placement
  records are built first and handed to `EditPlanRevision`, and the reported
  `same_track_overlap_absent` check is the **production** `gate3.placement.check_no_overlap`
  (track grouping + timeline-domain identity).
* **C2.** Segments, mapping and the attributed artifact now come from
  `SyntheticRenderAdapter.render()` over the frozen A.6→A.7 seam, instead of the harness
  hand-writing the adapter's checked segment shape. Reverse resolution and T10 exactness are computed
  over production output.
* **C3.** The harness's own chain-step records are named `harness-local:` so they can never be read
  as suite modules, and the control now asserts the receipt refusal is decided by the **production**
  inventory cross-check (`MODULE_EXECUTION_RECORD_MISSING` / `..._NOT_IN_INVENTORY`) rather than by
  the harness's own pass count.
* **Declined (recorded).** `render_adapter.py`'s contradiction precheck for caller-declared
  `piecewise` mapping segments is still inclusive. It is a refusal path with no production writer
  (`params.segments` has none), so changing it is not required by an honest-path defect and was not
  taken.

## 4. F1 / F2 / F3 — functional execution (final code SHA)

All four runs bind `base_code_sha = 1eddef9…` and each uses a distinct attempt identity.

### F1 — control end-to-end (real locally generated synthetic media)

* Source: `testsrc2=64x48@30`, 2 s, H.264, generated locally. ffprobe: video stream, `1/15360`,
  `2.000000` s, 60 frames.
* Refined interval: measured PTS `(1024, 16384)` = exactly `1.0` s at time base `1/15360`.
  Boundaries come from the **measured** enumeration, never seconds × nominal FPS.
* Frozen render (production): `SyntheticRenderAdapter.render()` produced artifact
  `render_755ada52e176f755`, attributed by the bytes it wrote, re-measured by
  `verify_rendered_output`; `mapping.digest == artifact.digest` (`755ada52…`) — the R-02.g.1
  attribution rule.
* Rendered output media (harness materialization): real H.264, `1/15360`, `1.000000` s, 30 frames,
  decodes cleanly (`ffmpeg -v error -i … -f null -` exit `0`), separately digest-attributed
  (`8343db06…`).
* Mapping `timeline_to_rendered`, `identity`, `residual = 0`, `validated_sample = [0, 15360]`,
  `validate_hop == "exact"`.
* Reverse resolution: rendered tick 0 → `source_interval [1024, 16384]`, placement `p1`.
* Verifier: `AGREE`, verdict `PASS`, mandatory checks `True`; its own `NOT_OBSERVED` is
  `["protected-media processing", "provider inference", "model execution"]`.
* Technical QC: `PASS`. Plan: `export_plan_structurally_valid = True`, `export_eligible = False`,
  `real_authority_eligible = False` (`plan_scope = SYNTHETIC_FIXTURE`).
* All 26 observed checks true; all 23 required checks passed; no failed checks.

### F2 — temporal-discriminating cases

**F2a — committed VFR/non-uniform recipe (`vfr_nonuniform`).** Measured `vfr = "true"`, PTS
`(0,40,80,160,280)` at `1/1000`, refined interval `(0,160)`. The discriminating report passes all
five checks with `discriminating_vfr_verified = True`; the naive-vs-measured comparison shows nominal
FPS arithmetic yielding ordinal `19` where the measured enumeration yields ordinal `4` for target
tick `779` — nominal-FPS reasoning is demonstrably inadequate. Mapping `exact`; reverse mapping
`(0,160)`.

**F2b — two valid disjoint intervals, multiple placements (real media).** Intervals `(1024,10240)`
and `(15360,24576)`; placements `p1 [0,9216)` and `p2 [9216,18432)` on track `V1`, `order_index`
`0,1`, same-track overlap absent per the production FR-13 check. Render succeeded; real output
`1.200000` s = exactly `(9216+9216)/15360`; mapping `exact` over sample `[0,9216,18432]`; reverse
mapping resolves `p1 → [1024,10240]` and `p2 → [15360,24576]` — the `p2` origin is precisely the
shared boundary tick that R1 fixed. The placement/edit-plan interface does support more than one
placement, so this scenario is exercised rather than recorded as unsupported.

### F3 — fresh-process rerun / restart

F1 re-run from a fresh process, new attempt identity (`att-F3-rerun`), separate output directory.
No stale lease blocked execution (no lock file remained after F1/F2; the lease is released and
observed after release). Results: source bytes byte-identical (`a9fc788b…`), rendered bytes
byte-identical (`8343db06…`), identical refined interval, identical `source_pts`/`MEASURED`
refinement semantics, `exact` mapping, identical reverse-mapped source interval, verifier `AGREE`,
QC `PASS`, manifest digest different (as expected — the attempt differs) and readable from a fresh
process with its referenced resource evidence present.

## 5. Delivered code

| Path | Role |
| --- | --- |
| `src/gate3/functional_prototype.py` | Thin executable `RT-03` harness. Orchestrates only; every Gate-3 semantic step calls a real production module and the render/mapping/reverse/FR-13 surfaces are production output. Owns no Gate-3 logic, mints no suite evidence, no network/provider/model surface. |
| `src/gate3/render_adapter.py` | R1 fix (one-line predicate) + authority comment. |
| `tests/gate3/test_reverse_resolution_half_open_boundary.py` | 7 R1 controls. |
| `tests/gate3/test_functional_prototype_runner.py` | 11 harness controls. |

**New controls:** 18. **Scope:** changed paths vs `BASE_CODE_SHA` are exactly those four files plus
this handoff document. `docs/architecture`, `docs/gates` and `schemas` carry no other change; the
canonical contract blob remains `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

## 6. F4 — final verification on `FINAL_FUNCTIONAL_CODE_SHA`

| # | Command | Exit | Result |
| --- | --- | --- | --- |
| 1 | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | 0 | `Ran 888 tests` — `OK (expected failures=2)`, zero skips; 870 base + 18 new controls; inventory reconciles exactly (`ls tests/gate3/test_*.py` = 97 modules, `def test_` = 888 = executed) |
| 2 | `bash scripts/run-gate3-suite.sh` | 0 | `modules_executed=97 == modules_expected=97`, `modules_passed=97`, `failures=[]`, `candidate_revision=1eddef9…`, wall `12.16` s (ceiling 300), peak disk `2.70` MiB (ceiling 256), concurrency `1` |
| 3 | `python3 scripts/verify-gate3.py` | 0 | `verify-gate3: PASS`; `agreement=AGREE`; all four checks `PASS` |
| 4 | `gate3_static_checks.py --base d367652 --check placeholders,scope,blob,schemas,properties,inventory` | 0 | `OVERALL: PASS` (all six sub-checks `PASS`; canonical contract blob `c0b665d7…`; 5 integrated paths, none outside authorized scope) |
| 5 | `python3 scripts/make-gate3-receipt.py --candidate-sha 1eddef9… --passed 97` | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` |

**Reproducibility precondition (rows 2 and 5).** `scripts/run-gate3-suite.sh:61-62` records
`candidate_revision = git rev-parse HEAD` in the run manifest, and `scripts/make-gate3-receipt.py`
binds `--candidate-sha` against that persisted value (`manifest_identity_errors`). Rows 2 and 5 are
therefore reproducible only with the worktree HEAD at `FINAL_FUNCTIONAL_CODE_SHA` `1eddef9…` (for
example a detached `1eddef9` worktree). At the docs-only evidence head `dadbcfc`, the identical
step-5 command returns `m3_would_be_claimable: false`,
`m3_blocked_by: CANDIDATE_IDENTITY_UNBOUND`, `evidence_errors: ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]`.
The `true`/`null`/`[]` result reported in row 5 is unchanged; it is the result obtained at `1eddef9`.

Skip-count note: the pre-existing conditional control
`test_suite_budget.T.test_persisted_evidence_if_present` skips only while
`docs/gate3/evidence/lease-evidence.json` is absent, i.e. before step 2 has run in a workspace. After
step 2 it executes and asserts the persisted resource record is sound. The value above is therefore
the post-runner, strictly stronger state.

Authoritative durable evidence (local-only by frozen convention; the digests below are the
handoff-run (`1eddef9`) snapshot `sha256` values of the untracked `docs/gate3/**` files):
`docs/gate3/run-manifest.json` `4efcc576…`;
`docs/gate3/evidence/receipt.json` `14331157…`;
`docs/gate3/evidence/module-execution-records.json` `2a468e30…`;
`docs/gate3/evidence/lease-evidence.json` `8a8b8b69…`;
`docs/gate3/evidence/verification-report.json` `3716a3e3…`;
`docs/gate3/evidence/container-measurement.json` `86dd06c5…`;
`docs/gate3/evidence/discriminating-vfr-report.json` `5b644810…`;
`docs/gate3/implementation-receipt.md` `221389e2…`.

**Digest stability.** Of the eight, only `container-measurement.json` `86dd06c5…` is deterministic
(`receipt.measurement_record` emits structural fields only) and was independently reproduced
byte-for-byte. The other seven are run-scoped and overwritten in place by every suite/verifier/receipt
execution: `run-manifest.json` (generated `attempt_id` plus `git rev-parse HEAD`),
`module-execution-records.json` (attempt-bound record digests and stdout hashes),
`lease-evidence.json` (observed wall clock/disk), `verification-report.json` (verifier attempt
identity; also rewritten by `scripts/verify-gate3.py` and by the receipt CLI), `receipt.json` (bound
attempt/attestation digests), `discriminating-vfr-report.json` (`verifier_attempt_id`) and
`implementation-receipt.md` (renders the receipt outcome). `verification-report.json` `3716a3e3…` is
the handoff-run digest the handoff-run receipt `14331157…` binds as `verifier_report_digest`; it is a
**distinct** value from `container-measurement.json` `86dd06c5…`, which the same receipt binds
separately as `container_measurement_digest`. Both remain correct values of the handoff run; neither
is recoverable from the current working tree because these untracked files were overwritten after the
handoff run.

## 7. Generated media

Local-only under `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/`; **not committed**.

| Run | Source (`source.mp4`) | Rendered (`rendered_media.mp4`) |
| --- | --- | --- |
| F1-real | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` |
| F2-vfr | `56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b` (container fixture; no decodable samples by design) | n/a |
| F2-multi | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `3bc2862d4b26911c1acf88ba89bfd20ed242712b89e3c424217a726e264aa80d` |
| F3-rerun | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` |

Every rendered output decodes cleanly, carries a video stream on `1/15360`, and its measured duration
equals its refined source interval (`1.000000` s for F1/F3; `1.200000` s for F2b).

## 8. Receipt result — two distinct, both explicit

1. **Chain-scoped receipt** (`<run>/receipt.json`, from `build_receipt` over the chain's own
   attributable evidence): exists; candidate/attempt/subject/container identities all consistent;
   verifier `AGREE` and independent; discriminating VFR verified; no `RESOURCE`, `VERIFIER`,
   `MANIFEST` or `DISCRIMINATING` errors. Its sole named blocker is
   `SUITE_COMPLETENESS_NOT_DERIVED`, decided by the **production** inventory cross-check refusing the
   `harness-local:` chain-step records. `build_run_manifest` completes `output_artifact_digests` to
   the repo-wide load-bearing inventory, so the suite-completeness axis requires the full per-module
   suite collection. That axis belongs to `scripts/run-gate3-suite.sh`; this harness does not
   fabricate records for modules it never executed.
2. **Authoritative receipt** (`docs/gate3/evidence/receipt.json` via
   `scripts/make-gate3-receipt.py`, over the authoritative runner's manifest and collection):
   `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`, exit `0`.

## 9. Unresolved functional limitations

* The frozen `render_adapter` render output is a *synthetic attribution envelope*, not decodable
  media. This is the frozen `RT-03` semantics and was **not** changed; decodable source and output
  media are supplied at the harness layer, and `production_renderer_selected` remains `False`.
* The chain runner's own receipt is suite-blocked by construction (§8.1); the authoritative receipt
  is the shipped CLI's (§8.2).
* The `piecewise` contradiction precheck in `render_adapter.py` remains inclusive (declined above).
* Real-media frame accuracy beyond the measured source-native PTS enumeration remains
  `NOT_OBSERVED`; no OTIO/Premiere round-trip precision is claimed.

## 10. Deferred hardening (not solved, not claimed)

`DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`: caller-authored MATCHED origin resolution,
caller-supplied resolver/trust context, hostile fabrication of MATCHED authority, presence-only
verifier coverage, receipt success from a self-declared outcome token, over-determined §28 negatives,
real human/principal authentication, and trust-root design. These remain exactly as recorded by
`AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`. The old `RT-02` adversarial-authority campaign was
**not** executed and no A/B/C security certification wave was started.

## 11. Non-claims

No production readiness; no protected/archive or real-media validation; no hostile-input authority or
provenance security; no Gate promotion; no maturity promotion (remains `M1_CONTRACTED`); no
provider/cloud/model readiness; no M4 readiness; no push and no canonical-`main` mutation.
