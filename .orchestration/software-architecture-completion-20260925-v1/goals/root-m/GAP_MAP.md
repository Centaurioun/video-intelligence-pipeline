# Root M — Cycle 1 SURVEY gap map

BASE_SHA 72c71b7474968fa2dc88ecf9145489226a4cc986 · HISTORICAL_D_SHA 332bce40 · D merge base b54f6e2d
Baseline reproduced: `PYTHONPATH=src:experiments:. .venv/bin/python -m pytest tests/gate3 tests/vip_fvs -q` → **366 passed**.

Lanes: S1 human decision · S2 editorial plan · S3 render safety · S4 preview/QC/receipt/verifier ·
S5 Root-G compatibility · S6 historical D inventory (all parent-verified reports under `survey/`).

## CURRENT_MAIN_CAPABILITY

| Surface | State |
|---|---|
| `src/vip_fvs/human_decision.py` | Real, closed-payload decision artifact; coupling `decision_class → disposition/plan_action/requested_modification` enforced in PYTHON (`:76-90`). Factory derives disposition/plan_action. No create-time awaiting guard. No schema consumer. |
| `src/vip_fvs/editorial_plan.py` | Synthetic bridge into `gate3.plan.EditPlanRevision`. No `prior_revision`, no positive-int `plan_revision` guard, no `decided_on_revision == plan_revision` equality. Lineage always empty. |
| `src/gate3/render_adapter.py` | Synthetic byte-attribution render. Alias guard **integrated by M** (W1). `SyntheticRenderAdapter.render` uses a plan-scope DENYLIST and writes before validating `placement_id`. |
| `src/gate3/functional_prototype.py` | Real executable honest chain (scenario F1/F2/F3). Renders real decodable media via local ffmpeg. Also a SECOND REAL-chain producer (`refine`/`is_binding_eligible` at `:338-345`). |
| `src/vip_fvs/local_preview.py` | Genuinely fail-closed non-production preview producer (private staging, non-overwriting hard-link publication, source digest before/after, authorized output root). |
| `src/vip_fvs/real_preview_qc.py` | Technical QC; but a caller can OVERRIDE the verifier's own measured stream count. |
| `src/vip_fvs/real_preview_verifier.py` | Strong PTS/interval re-derivation; but evidence→source-byte binding is SKIPPED when the evidence omits `source_bytes_sha256`; `strict_artifact_digests` is a dead parameter. |
| `src/vip_fvs/real_preview_receipt.py` | Binds output/plan/tool digests and requires `authorized_output_root`; persists NO refinement-evidence-digest / plan-revision / refinement-id / producer-attempt-id; `load` re-verifies shapes and file digests but not attestation content. |
| `tests/gate3/**` | ONE test file, one test (`test_fvs_synthetic.py`). Gate-3 `qc`/`receipt`/`verify`/`runmanifest` effectively untested in-repo. |
| `scripts/` | `run-gate3-suite.sh`, `verify-gate3.py`, `make-gate3-receipt.py` (referenced as authoritative by M-owned `src/gate3/**`) are **ABSENT**; `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` referenced by `src/gate3/AGENTS.md` is **ABSENT**; `docs/gate3/evidence/receipt.json` ABSENT. All outside M write authority. |

## HISTORICAL_UNIQUE_ASSETS (from D @332bce40; 29 files, +884/−7)

D's ENTIRE source/schema delta is absent from current main (never merged). Unique, still-valid assets:

1. `schemas/vip_fvs/human_decision.json` — `allOf`/`if`-`then` coupling of `decision_class` to `disposition`/`plan_action`/`requested_modification`.
2. `src/vip_fvs/human_decision.py` — create-time refusal of a bundle that is not awaiting an editorial decision / already carries one.
3. `src/vip_fvs/editorial_plan.py` — `prior_revision=` route, positive-int `plan_revision`, `decided_on_revision == plan_revision`, revision-chain validation via `gate3.plan.new_revision`.
4. `src/gate3/render_adapter.py` — `_refuse_source_output_alias` (CONSUMED by W1).
5. `src/gate3/functional_prototype.py` — same alias guard in `render_media_ffmpeg` (NOT yet consumed).
6. Tests: `tests/gate3/test_render_path_safety.py` (CONSUMED, superset), `tests/vip_fvs/unit/test_editorial_plan_revision.py`, `tests/vip_fvs/unit/test_human_decision_schema.py`, plus additive cases in `test_editorial_plan.py` / `test_human_decision.py`.

D delta classification across S1/S2/S3: REUSABLE_AS_IS 7 · REUSABLE_WITH_ADAPTATION 8 · NEWLY_REQUIRED 4 ·
ALREADY_MAINLINE 4 · OBSOLETE 2 · CONFLICTS_WITH_CURRENT_AUTHORITY 2.

## OBSOLETE_ASSETS

- D-era variants that would let a synthetic/fixture principal reach `plan_scope=REAL` or `export_eligible` (current main is stricter).
- D's `test_editorial_plan_revision.py` as written (superseded by the stronger `tests/vip_fvs/unit/test_real_plan_revision_binding.py`).
- D's adapter test `test_synthetic_adapter_refuses_source_path_output_alias` verbatim (dies with `KeyError: 'placement_id'` on main; the working shape is D's other three cases).
- D's blanket `decided_on_revision == plan_revision` equality applied to Gate-3's constructor (conflicts with the protected REAL rule).
- D's `pinned_evidence_digests` inheritance on the prior route (drops ancestor pins; conflicts with Root-G lineage-readback discipline).

## CONTRACT_CONFLICTS

- `gate3.plan.EditPlanRevision.__post_init__` enforces only `1 <= decided_on_revision <= plan_revision`; an absolute equality predicate is missing → **PRODUCED_CONTRACT_DELTA M-DELTA-01** (module shared with protected `real_plan.py`; M does not edit it).
- REAL `plan_revision > 1` is unreachable from the K-owned CLI (`cli.py:235` passes no `prior_revision`) → **M-DELTA-02**.
- Two revision-chain implementations coexist (protected `real_plan.py`; synthetic bridge) → **M-DELTA-03**.
- `src/gate3/**` is nominally M-writable yet holds the only enforcement of Root-G invariants → self-restriction accepted (A5): M writes only `render_adapter.py` and `functional_prototype.py` there.
- `src/vip_fvs/real_source_probe.py` is unowned in every root packet → **UNPLANNED_SHARED_SURFACE**.
- Authoritative `scripts/run-gate3-suite.sh` / `verify-gate3.py` / `make-gate3-receipt.py` are absent while M-owned code cites them → out-of-authority gap for N/O.

## MISSING_SOFTWARE (the M build frontier)

| id | gap | evidence | lane |
|---|---|---|---|
| G-1 | Render output can alias and destroy the immutable source | S3-01, S3-02 (runtime-proven) | W1 (done) / W4 |
| G-2 | Plan-scope DENYLIST admits missing/lowercase/unknown scopes; write precedes validation | S3-04, S3-06 | W5 |
| G-3 | Harness exit gate ignores the verifier verdict → exit 0 with `all_checks_passed: true` while the verifier says FAIL | M-F1-EXIT-GATE-FAIL-OPEN (reproduced) | W7 |
| G-4 | Produced decodable media timing is recorded but never verified against the requested exact source-native intervals | S3-15, F-2 | W4 |
| G-5 | QC check records are producer-declared literal `"PASS"` rather than derived from measured facts | F-3 | W7 |
| G-6 | Synthetic bridge accepts a STALE decision revision and builds empty lineage | S2-1..S2-3, S2-9, S2-15 | W2 |
| G-7 | `human_decision.json` coupling is unenforced and the schema has no consumer; create-time awaiting guard absent; whitespace-prefixed fixture principal admitted as a real human | S1-F2, S1-F5, S1-F8 | W3 |
| G-8 | Preview QC can be overridden by the caller against the verifier's own measurement | S4-F02 (proven) | W6 |
| G-9 | Verifier evidence→source binding skipped when `source_bytes_sha256` is omitted; dead `strict_artifact_digests` knob | S4-F09, S4-F07 (proven) | W6 |
| G-10 | Gate-3 QC/receipt/run-manifest have no in-repo negative-control coverage | S4-F20 | W8 |
| G-11 | Receipt persists no refinement/plan-revision/producer-attempt identity and `load` does not re-verify attestation content | S4-F01, S4-F03, S4-F04 | deferred (see OPEN) |

## RISK / DEPENDENCY_MAP

- W1 → W4, W5 (render_adapter helper is the single source of truth; no duplication).
- W4 → W7 (both own `src/gate3/functional_prototype.py`; strictly serialized).
- W2, W3, W6, W8 independent of all others.
- Do-not-break (S5): `gate3/refinement.py`, `gate3/temporal.py`, `gate3/authority.py`, `gate3/plan.py`, `src/vip_fvs/real_source_service.py`, `src/vip_fvs/real_plan.py`, `cli.py`, `coordinator.py`, `review_bundle.py`, `local_preview.py` publication path.
- Inherited residuals treated as load-bearing G guarantees: the evidence digest does not cover `source_revision_id`/`refinement_id`, so the explicit cross-checks are digest-invisible (S5-F16); `time_base` key set is closed `{num,den}` (S5-F17).
- Tick→float-seconds conversion is legal ONLY inside an ffmpeg argv, never as an interval identity (S5-F15).
