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
| `FINAL_FUNCTIONAL_CODE_SHA` | `dde6045570ccf621e22d24ae613199f5ec05eb23` |
| `EVIDENCE_HEAD_SHA` | the docs-only commit adding this file; resolve exactly with `git log -1 --format=%H -- docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` (parent is `dde6045…`; controller's terminal report names the concrete value) |
| Preserved historical terminal state | `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` (unchanged) |
| Unresolved hardening state | `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` |
| Frozen candidate / branch / canonical `main` | unmodified (`experiment/gate3-authority-protocol-v1` = `edd4732…`, `main` = `d7ad5a6…`) |

## 1. Local state identity (`LOCAL_STATE_VERIFICATION = VERIFIED`)

Verified by direct local Git evidence, not by remote assumption:

| Reported identity | Local evidence |
| --- | --- |
| Branch point `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` | exists; is the merge-base of the planning chain and the implementation chain; ancestor of the candidate |
| Design spec `b974582134f193bdd262edc4f80eadca5bf74d3e` | exists on `planning/gate3-authority-protocol-v1`; descendant of the branch point |
| Implementation plan `c926195b19edea00171f1824299dbb9d4cbdde02` | exists on `planning/gate3-authority-protocol-v1`; descendant of `b974582` |
| Frozen candidate `d36765212ecb34e0aa7565998b47969a2253d67e` | exists; `GEN3_CANDIDATE_SHA` per `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN3_FREEZE.md`; on `experiment/gate3-authority-protocol-v1`; ancestor of `edd4732`; 75 commits after the branch point |
| Docs/evidence tip `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` | exists; branch tip of `experiment/gate3-authority-protocol-v1`; docs-only over the candidate |
| `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` | recorded in `docs/agent-runs/run-20260915-gate3-authority-protocol-v1/certification/ROOT_ADJUDICATION.md` (sealed A/B/C all `BLOCKERS`) |

The spec/plan commits are on the **planning** branch and are *not* ancestors of the implementation
candidate (they fork from the same branch point). The candidate is therefore used as the functional
code base, and the planning docs are read as authority — no substitution took place.

## 2. F0 — environment and executable-path preflight

| Item | Value |
| --- | --- |
| Python | `3.14.7` at `/opt/homebrew/bin/python3` |
| FFmpeg | `9.0.1` at `/opt/homebrew/bin/ffmpeg` |
| FFprobe | `9.0.1` at `/opt/homebrew/bin/ffprobe` |
| Base worktree state | clean at `d367652…` |
| Artifact convention | `.gate3-artifacts/` (ignored) for chain artifacts; `docs/gate3/**` is the authoritative runner's local-only output directory and is deliberately kept untracked |

**Supported executable surfaces found at the candidate.** `scripts/run-gate3-suite.sh` (authoritative
suite runner: run manifest + per-module execution records + lease evidence), `scripts/verify-gate3.py`
(subject-bearing independent verifier), `scripts/make-gate3-receipt.py` (receipt CLI), and the
`gate3_static_checks.py` checker. Smoke: `python3 scripts/verify-gate3.py` → exit `0`,
`AGREE`, all four checks `PASS`.

**Executable-path gap found (in scope).** The `RT-03` chain
(`fixture → refinement → synthetic decision → plan → placement → render → mapping → reverse
resolution → verifier → technical QC → receipt`) existed **only as unit-test choreography**
(`test_fr15_full_chain.py`, `test_gen3_full_chain.py`, `test_m3_end_to_end.py`). No shipped entry
point executed the chain. Per the owner brief this is an in-scope functional gap, remedied by the
thinnest prototype runner described in §5.

**Media observation.** `render_adapter.render_synthetic` is, by contract, a *synthetic attribution*
render ("synthetic non-production render", `RENDER_KIND = SYNTHETIC_TEST_HARNESS`); it writes a
deterministic metadata envelope, not decodable media. The committed fixture recipes are
container-structure ISO-BMFF (no decodable samples) but **are** ffprobe-readable as a video stream.
The owner brief additionally requires actually decodable source and output media, which is delivered
at the harness layer using local `ffmpeg` — no frozen Gate-3 module or T1–T11 semantic was changed.

## 3. Functional repairs

Two honest-path functional defects were found by execution and repaired under
systematic-debugging + TDD (observed RED → minimal GREEN → adjacent regression).

### R1 — reverse resolution used an inclusive upper bound against half-open placements

* **Root cause.** `src/gate3/render_adapter.py::SyntheticRenderAdapter.resolve_output_frame`
  selected a segment with `lo <= frame <= hi`, while `src/gate3/placement.py:12` freezes every
  `TimelinePlacement` to `endpoint_semantics == "half_open"` (any other value raises
  `ValueError("outside initial scope")`). A placement therefore owns `[lo, hi)`.
* **Observed defect.** With two valid contiguous placements `[0,100)` and `[100,200)` the rendered
  coordinate `100` (placement 2's inclusive origin, placement 1's exclusive end) reverse-mapped to
  placement 1, and coordinate `200` (outside every half-open placement) still resolved to placement
  2. Both are wrong reverse mappings on a supported path.
* **Fix.** Selection predicate is now `lo <= frame < hi` (single-line, root-cause).
* **Tests.** `tests/gate3/test_reverse_resolution_half_open_boundary.py` — 6 controls over real
  `TimelinePlacement` records and the real adapter. RED at the candidate (4 failures: boundary tick
  and exclusive-end tick), GREEN after the fix. All existing reverse-resolution controls probe
  interior coordinates only and stayed green.

### R2 — harness-side defects in the new runner

* **R2a.** `lease.evidence()` was observed *inside* the lease context, so
  `observed_wall_clock_seconds` was `null` and the receipt failed closed with
  `RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:OBSERVATION_ABSENT:observed_wall_clock_seconds`. RED captured by
  strengthening the receipt control; fix mirrors the authoritative runner (`run-gate3-suite.sh`
  observes the lease after its `with` block).
* **R2b.** The discriminating-VFR control was not the container the receipt's measurement named, so
  the receipt failed closed with `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`. The receipt
  axis is now chain-bound when the chain source is CFR and grounded on its own committed CFR control
  when the chain deliberately runs a VFR source.

These are harness defects in new code, not changes to frozen Gate-3 semantics.

## 4. F1 / F2 / F3 — functional execution

### F1 — control end-to-end (real locally generated synthetic media)

* Source: `testsrc2=64x48@30`, 2 s, H.264, locally generated. ffprobe: video stream, `1/15360`,
  `2.000000` s, 60 frames.
* Refined interval: measured PTS `(1024, 16384)` = exactly `1.0` s at timebase `1/15360`
  (boundaries taken from the **measured** enumeration, never seconds × nominal FPS).
* Rendered output media: real H.264, `1/15360`, `1.000000` s, 30 frames, decodes cleanly
  (`ffmpeg -f null -` exit `0`), digest-attributed and equal to the mapping digest.
* Frozen synthetic render also executed and re-verified by its own written bytes.
* Mapping `timeline_to_rendered`, `identity`, `residual=0`, `validated_sample=[0,15360]`,
  `validate_hop == "exact"`.
* Reverse resolution: rendered tick 0 → `source_interval [1024,16384]`, placement `p1`.
* Verifier: `AGREE`, verdict `PASS`, mandatory checks `True`.
* Technical QC: `PASS`.
* Plan: `export_plan_structurally_valid=True`, `export_eligible=False`,
  `real_authority_eligible=False` (`plan_scope=SYNTHETIC_FIXTURE`).
* All 22 required checks passed; no failed checks.

### F2 — temporal-discriminating cases

**F2a — committed VFR/non-uniform recipe (`vfr_nonuniform`).** Measured `vfr = "true"`, PTS
`(0,40,80,160,280)` at `1/1000`, refined interval `(0,160)`. Discriminating report all five checks
`PASS`, `discriminating_vfr_verified = True`, with the naive-vs-measured comparison showing nominal
FPS arithmetic yields ordinal `19` where the measured enumeration yields ordinal `4` for target tick
`779` — i.e. nominal-FPS reasoning is demonstrably inadequate. Mapping `exact`; reverse mapping
`(0,160)`.

**F2b — two valid disjoint intervals, multiple placements (real media).** Intervals
`(1024,10240)` and `(15360,24576)`; placements `p1 [0,9216)` and `p2 [9216,18432)` on track `V1`,
`order_index` `0,1`, same-track overlap absent. Render succeeded (real output `1.200000` s = exactly
`(9216+9216)/15360`); mapping `exact` over sample `[0,9216,18432]`; reverse mapping resolves
`p1 → [1024,10240]` and `p2 → [15360,24576]` — the `p2` origin is precisely the shared boundary tick
that repair **R1** fixed. The placement/edit-plan interface does support more than one placement, so
this scenario is exercised rather than recorded as unsupported.

### F3 — fresh-process rerun / restart

Same scenario re-run from a fresh process with a new attempt identity (`att-F3-rerun`) and a separate
output directory. No stale lease blocked execution (no lock file remained after F1/F2; the lease is
released and observed after release). Results: source bytes byte-identical
(`a9fc788b…`), rendered bytes byte-identical (`8343db06…`), identical refined interval, identical
`source_pts`/`MEASURED` refinement semantics, `exact` mapping, identical reverse-mapped source
interval, verifier `AGREE`, QC `PASS`, manifest digest different (as expected — the attempt differs)
and readable from a fresh process with its referenced resource evidence present.

## 5. Delivered code

| Path | Role |
| --- | --- |
| `src/gate3/functional_prototype.py` | Thin executable `RT-03` harness. Orchestrates only; every Gate-3 semantic step calls a real production module. Owns no Gate-3 logic, mints no suite evidence, no network/provider/model surface. |
| `src/gate3/render_adapter.py` | R1 fix (one-line predicate) + authority comment. |
| `tests/gate3/test_reverse_resolution_half_open_boundary.py` | 6 R1 controls. |
| `tests/gate3/test_functional_prototype_runner.py` | 11 harness controls (executable-as-process, real media generation, both source kinds, decodable output, reverse mapping, no-production-authority, fresh-process readback, receipt identity binding, F2 VFR and multi-placement). |

**Scope:** changed paths vs `BASE_CODE_SHA` are exactly those four files. `docs/architecture`,
`docs/gates`, and `schemas` are untouched; the canonical contract blob remains
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

## 6. F4 — final verification on `FINAL_FUNCTIONAL_CODE_SHA`

| # | Command | Exit | Result |
| --- | --- | --- | --- |
| 1 | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | 0 | `Ran 887 tests` — `OK (expected failures=2)`, zero skips; 870 base + 17 new controls; inventory reconciles exactly (`ls tests/gate3/test_*.py` = 97 modules, `def test_` = 887 = executed) |
| 2 | `bash scripts/run-gate3-suite.sh` | 0 | `modules_executed=97 == modules_expected=97`, `modules_passed=97`, `failures=[]`, wall `12.16` s (ceiling 300), peak disk `2.70` MiB (ceiling 256), concurrency `1`; manifest `c56780ed…`, collection `f2ea5897…` |
| 3 | `python3 scripts/verify-gate3.py` | 0 | `verify-gate3: PASS`; `agreement=AGREE`; all four checks `PASS` |
| 4 | `gate3_static_checks.py --base d367652 --check placeholders,scope,blob,schemas,properties,inventory` | 0 | `OVERALL: PASS` (all six sub-checks `PASS`; canonical contract blob `c0b665d7…`) |
| 5 | `python3 scripts/make-gate3-receipt.py --candidate-sha dde6045… --passed 97` | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` |

Skip-count note: the pre-existing conditional control
`test_suite_budget.T.test_persisted_evidence_if_present` skips (`skipped=1`) only while
`docs/gate3/evidence/lease-evidence.json` is absent, i.e. before step 2 has run in a workspace. After
step 2 it executes and asserts the persisted resource record is sound (`resource_failure` null, disk
and heavy-concurrency within ceiling). The value recorded above is therefore the post-runner,
strictly stronger state, not the pre-runner one.

Authoritative durable evidence (local-only by frozen convention, digests recorded here):
`docs/gate3/run-manifest.json` `c56780ed…`; `docs/gate3/evidence/receipt.json` `46de2966…`;
`docs/gate3/evidence/module-execution-records.json` `f2ea5897…`;
`docs/gate3/evidence/lease-evidence.json` `a2eae04c…`;
`docs/gate3/evidence/verification-report.json` `2efbc3ea…`;
`docs/gate3/evidence/container-measurement.json` `86dd06c5…`;
`docs/gate3/evidence/discriminating-vfr-report.json` `b3e6a4f9…`;
`docs/gate3/implementation-receipt.md` `221389e2…`.

## 7. Generated media (§14 digests)

Local-only, under `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/`; **not committed**.

| Run | Source (`source.mp4`) | Rendered (`rendered_media.mp4`) |
| --- | --- | --- |
| F1-real | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` |
| F2-vfr | `56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b` (container fixture) | n/a (container fixture has no decodable samples by design) |
| F2-multi | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `3bc2862d4b26911c1acf88ba89bfd20ed242712b89e3c424217a726e264aa80d` |
| F3-rerun | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` |

Every rendered output decodes cleanly (`ffmpeg -v error -i … -f null -` exit `0`), carries a video
stream on `1/15360`, and its measured duration equals its refined source interval.

## 8. Receipt result — two distinct, both explicit

1. **Chain-scoped receipt** (`<run>/receipt.json`, produced by `build_receipt` from the chain's own
   attributable evidence): exists; candidate/attempt/subject/container identities all consistent;
   verifier `AGREE` and independent; discriminating VFR verified; no `RESOURCE`, `VERIFIER`,
   `MANIFEST`, or `DISCRIMINATING` errors. Its sole named blocker is
   `SUITE_COMPLETENESS_NOT_DERIVED`, because `build_run_manifest` completes `output_artifact_digests`
   to the repo-wide load-bearing inventory, so the suite-completeness axis requires the **full**
   per-module suite collection. That axis belongs to `scripts/run-gate3-suite.sh`; the chain runner
   does not fabricate records for modules it never executed.
2. **Authoritative receipt** (`docs/gate3/evidence/receipt.json` via
   `scripts/make-gate3-receipt.py`, over the authoritative runner's manifest and collection):
   `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`, exit `0`.

## 9. Unresolved functional limitations

* The frozen `render_adapter.render_synthetic` output is a *synthetic attribution envelope*, not
  decodable media. This is the frozen `RT-03` "synthetic non-production render" semantics and was
  **not** changed. Decodable source and output media for this epoch are supplied at the harness
  layer; `production_renderer_selected` remains `False`.
* The chain runner's own receipt is suite-blocked by construction (§8.1); the authoritative receipt
  is the shipped CLI's (§8.2).
* The contradiction detector for declared `piecewise` mapping segments still compares rendered
  ranges inclusively. It is a refusal path, not the resolver, and was deliberately left unchanged
  (minimum fix; no opportunistic refactor).
* Real-media frame accuracy beyond the measured source-native PTS enumeration remains
  `NOT_OBSERVED`; no OTIO/Premiere round-trip precision is claimed.

## 10. Deferred hardening (not solved, not claimed)

`DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`: caller-authored MATCHED origin resolution, caller-
supplied resolver/trust context, hostile fabrication of MATCHED authority, presence-only verifier
coverage, receipt success from a self-declared outcome token, over-determined §28 negatives, real
human/principal authentication, and trust-root design. These remain exactly as recorded by
`AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`; the old `RT-02` adversarial-authority campaign was
**not** executed and no A/B/C security certification wave was started.

## 11. Non-claims

No production readiness; no protected/archive or real-media validation; no hostile-input authority or
provenance security; no Gate promotion; no maturity promotion (remains `M1_CONTRACTED`); no
provider/cloud/model readiness; no M4 readiness; no push and no canonical-`main` mutation.
