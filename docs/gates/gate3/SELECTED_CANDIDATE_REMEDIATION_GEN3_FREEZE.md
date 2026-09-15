# Gate-3 Evidence-Origin Authority Protocol — Static Freeze (Gen-3)

**Additive artifact.** This document creates a **new** freeze for the Gen-3 authority-protocol
candidate. It does **not** rewrite, supersede, or reinterpret any Gen-1 or Gen-2 freeze artifact.
`SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md` and
`SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md` remain historical evidence.

| Field | Value |
| --- | --- |
| Run id | `run-20260915-gate3-authority-protocol-v1` |
| Implementation branch | `experiment/gate3-authority-protocol-v1` |
| Branch point (exact) | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| **`GEN3_CANDIDATE_SHA`** | **`d36765212ecb34e0aa7565998b47969a2253d67e`** |
| Certified production payload at the branch point | `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932` |
| Authoritative design spec commit | `b974582134f193bdd262edc4f80eadca5bf74d3e` (blob `ecda1a42a81e30cb8d575363e7949c501bc533a2`) |
| Authoritative implementation-plan commit | `c926195b19edea00171f1824299dbb9d4cbdde02` (blob `2545ad20ee109eec347439e34e03592cdd96c1ed`) |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (**unchanged** at base, at the planning tip, and at the candidate) |
| Preserved historical lineage | `gen2/integration` = `96b1ba4` (immutable); `experiment/gate3-selected-candidate-v1` = `1ac03aa` (preserved, **not** the implementation base) |
| Canonical `main` | `d7ad5a66dec14524de330384fba981b90d62e069` — contains **no** `src/gate3/**`; no selected-candidate or Gen-2/authority-protocol mutation |

## Tree identities at `GEN3_CANDIDATE_SHA`

| Surface | Git tree |
| --- | --- |
| `src` | `39e0f745a78cd2922c9292d028d305ae0ede1fee` |
| `tests` | `f83dd32dd6ad068a37f334f1ffecaed34388f811` |
| `schemas` | `d4a93265ce4106b5c90247faef8748f42babae23` |
| `scripts` | `36c56c99a50f1f088923194562bbd7176641a4bd` |

Documentation/evidence tip relationship: the run ledger, lane memos and this freeze are **docs-only**
descendants of the candidate; the `src tests schemas scripts` diff between the candidate and any such
docs-only tip is empty (verified by `git diff --name-only <candidate> <tip> -- src tests schemas scripts`).

## Task closure matrix — 27 / 27

| # | Task | Disposition |
| --- | --- | --- |
| 0 | Implementation branch from exact base | DONE |
| 1 | Protocol module core (origins, obligations, reasons) | DONE |
| 2 | Bounded origin traversal + cycle refusal | DONE |
| 3 | Evidence identity (`evidence_digest`) | DONE |
| 4 | Shared protocol test fixtures | DONE |
| 5 | MEASURED/refinement admission + digest emission | DONE |
| 6 | T8 evidence presence in BOTH binding domains | DONE |
| 7 | FR-01 preserved-gain regression lock | DONE |
| 8 | MATCHED authority (subject + match origins) | DONE |
| 9 | Mapping / FR-12 attributable artifacts | DONE (+ T9b digest narrowing, R-P18) |
| 10 | Verifier evidence observation | DONE |
| 11 | QC / FR-14 per-item admission | DONE |
| 12 | Export authority split | DONE |
| 13 | Plan pinning `(refinement_id, evidence_digest)` | DONE |
| 14 | RED corpus — origins | DONE |
| 15 | RED corpus — evidence identity | DONE |
| 16 | RED corpus — temporal / T8 | DONE |
| 17 | RED corpus — QC laundering | DONE |
| 18 | RED corpus — run / receipt / identity | DONE |
| 19 | Module execution evidence: schema + producer | DONE |
| 20 | Receipt derives completeness/success from records | DONE |
| 21 | Receipt CLI surfaces | DONE |
| 22 | CLI + discriminating typed attempt identity | DONE |
| 23 | Runner persists the collection (root-reserved) | DONE |
| 24 | Typed identity consolidation | DONE |
| 25 | Full-chain integration (root-reserved) | DONE |
| 26 | Historical compat, AGENTS, inventory, freeze prep | DONE |

## Gen-2 remediation / architecture closure matrix

| Finding | Disposition | Evidence at the candidate |
| --- | --- | --- |
| `GEN2-BLK-1` fabricated MATCHED authority | **CLOSED** | `evidence.py::matched_support_authority`; `test_gen3_matched_authority.py`; negatives `N1`,`N2`,`N3`,`N4`; `test_fr14_technical_qc_coverage.py` and `test_gen2_r2_evidence_qc_identity.py` re-shaped under R-9/R-P19; `test_gen3_historical_compat.py` |
| `GEN2-BLK-2` T8 enforced only in `source_frame` | **CLOSED** | `refinement.py::_byte_authority_covers` / `is_structurally_eligible` (R-6); `test_gen3_t8_both_domains.py` (12 tests, 3-part design per R-P1); negatives `N20`–`N26` |
| `GEN2-BLK-3` bare scalar mapping authorizes FR-12 | **CLOSED** | `relations.py::_mapping_proof` + `mapping.py::mapping_is_attributable`; T10 recomputation retained; R-P18 narrowed the digest rule to re-derivable identities; `test_gen3_mapping_authority.py` (15 tests); negatives `N11`,`N12` |
| `ADJ-1` same structural ID / different evidence | **CLOSED** | `authority.py::evidence_digest`; §16 pin pair in `plan.py`; `test_authority_evidence_identity.py`, `test_gen3_plan_pinning.py`, negatives `N13`–`N19` |
| `MAJOR-A1` CLI hard-codes `receipt-attempt` | **CLOSED** | `scripts/make-gate3-receipt.py::_load_manifest_attempt`; `test_gen3_cli_identity.py`; end-to-end CLI claimability verified |
| `MAJOR-A2` self-reported aggregate authorizes claimability | **CLOSED** | `runmanifest.py` collection + `receipt.py::suite_completeness_errors(module_execution=…)`; `scripts/run-gate3-suite.sh` persists it and derives aggregates; negatives `N34`–`N44` |
| `F-C1` `last_frame_extent` never read by `_tail_evidence_ok` | **CLOSED-FOR-THE-REACHABLE-PATH** | The design spec §21 / Global Constraint 19 rule `last_frame_extent` to be **non-binding informational state**; `extent_state` and `tail_measurement_ref` remain the load-bearing tail surfaces and FR-03 is not reopened. The predicate's silence is correct by ruling, not an unaddressed defect. |
| `B55` caller-authored human decision confers export authority | **CLOSED** | `plan.py::export_plan_structurally_valid` vs authority-bearing `export_eligible` gated on `editorial.py::principal_authority_evidence` (§20.4 capability boundary, not a literal `False`); `test_gen3_export_authority.py`; `test_fr11_plan_chain.py`, `test_fx05_policy_decision_authority.py`, `test_gen2_r6_plan_chain_provenance.py` re-shaped under R-P19/R-P22 |
| `B53` plan revision digest did not cover pinned evidence | **CLOSED** | `plan.py::digest` projects `(refinement_id, evidence_digest)`; `test_gen3_plan_pinning.py::test_revision_digest_covers_pinned_evidence`; negative `N17` |
| `B60` shipped-CLI self-check depended on the caller's cwd | **CLOSED** | Registry check `B60_shipped_cli_cwd_relative_selfcheck` (`receipt/run/FR-06`) is present and green in the candidate suite; the CLI now derives its run identity from the persisted manifest rather than its working directory. |
| `MINOR-1` decode-order enumeration must not hide behind a stable digest | **CLOSED** | Spec §15.3 makes ordered sequences order-sensitive; `test_authority_evidence_identity.py::test_reordered_enumeration_changes_the_digest`; negative `N15`-family. The residual `@unittest.expectedFailure` markers in `test_gen2_r7_integration_seams.py` are preserved **byte-unchanged** and remain counted in the suite's `expected failures=2`. |
| `MINOR-3` (second pre-existing expected-failure) | **CHARACTERIZED-RESIDUAL** | Preserved exactly as the frozen Gen-2 `@unittest.expectedFailure` control in `test_gen2_r7_integration_seams.py` (2 markers, unchanged). Not silently removed, not converted, not weakened. |

## Permanent regression inventory

Cross-task property regressions (permanent, at the candidate):

* `N1`,`N2`,`N3`,`N4`,`N9`–`N12`,`N49`,`N50` — `tests/gate3/test_gen3_attack_origins.py`
* `N13`–`N19` — `tests/gate3/test_gen3_attack_identity.py`
* `N20`–`N26` — `tests/gate3/test_gen3_attack_temporal.py`
* `N27`–`N33` — `tests/gate3/test_gen3_attack_qc.py`
* `N34`–`N44` — `tests/gate3/test_gen3_attack_run.py`
* `tests/gate3/test_gen3_t8_both_domains.py` — `source_pts` end-to-end RED, `source_frame`
  preserved-gain lock, and the **shared-predicate symmetry** regression (R-P1)
* `tests/gate3/test_gen3_measured_authority_preserved.py` — FR-01 preserved-gain lock, with the
  required predicate-substitution proof (one control flips when `is_binding_eligible` is replaced by
  `is_structurally_eligible`)
* `tests/gate3/test_gen3_mapping_authority.py` — six R-P18 digest-admission regressions
* `tests/gate3/test_gen3_historical_compat.py` — historical records readable but non-authoritative
* `tests/gate3/test_gen3_full_chain.py` — honest synthetic end-to-end chain

## Verification results at `GEN3_CANDIDATE_SHA` (fresh, serialized, one SHA)

| # | Command | Exit | Result |
| --- | --- | --- | --- |
| 1 | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | 0 | `Ran 870 tests` — `OK (skipped=1, expected failures=2)` |
| 2 | `bash scripts/run-gate3-suite.sh` | 0 | `modules_executed=95 == modules_expected=95`, `modules_passed=95`, `failures=[]`; collection persisted at `docs/gate3/evidence/module-execution-records.json`; attempt ids match; `evidence_digest` recomputes |
| 3 | `python3 scripts/verify-gate3.py` | 0 | `verify-gate3: PASS`; `agreement: AGREE` |
| 4 | `gate3_static_checks.py --check placeholders,scope,blob,schemas,properties,inventory` | 0 | `OVERALL: PASS` (all six sub-checks PASS) |
| 5 | `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` | 0 | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| 6 | Changed-path scope audit | 0 | only `src/gate3/**`, `tests/gate3/**`, `schemas/gate3/**`, `scripts/{run-gate3-suite.sh,make-gate3-receipt.py}`, `docs/gates/gate3/**`, `docs/agent-runs/run-20260915-…/**` — no forbidden challenger namespace |
| 7 | Inventory reconciliation | 0 | modules `95` = `ls tests/gate3/test_*.py`; `def test_` `870` = `Ran 870` executed |
| 8 | `python3 scripts/make-gate3-receipt.py --candidate-sha <SHA> --passed 95` | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` — positive control **P16** |
| 9 | `bash scripts/verify-workspace.sh` | 1 | **4 failures, all proven byte-identical at the approved base `96b1ba4`** — pre-existing Gate-0-scope conditions, characterized below |

Test counts: **modules 95**, **test methods 870**, **executed 870**, **skips 1** (pre-existing
`test_suite_budget.T.test_persisted_evidence_if_present`, conditional on the authoritative runner
artifact), **expected failures 2** (pre-existing `MINOR-1`/`MINOR-3` markers), **failures 0**,
**errors 0**.

### The four `verify-workspace.sh` failures (pre-existing, characterized)

Reproduced **identically** at the approved base `96b1ba4` in a detached worktree:

1. `local branch is not main` — the epoch works on an implementation branch by design.
2. `reference-pack source/map integrity check failed` — pre-existing.
3. `prototype .env.local is absent or not ignored` — pre-existing.
4. `unexpected source file exists outside authorized paths: src/gate3/plan.py` — the script's
   allowlist is **Gate-0-scoped** (`src/README.md` and authorized `src/gate0/` paths) and predates
   Gate-3 entirely; `src/gate3/plan.py` exists at the base too.

`verify-workspace.sh` is therefore **not a valid gate for this epoch**; its failure set is
base-equal, not epoch-induced. Recorded, not waived.

## Static-checker registry edits (declared)

Two registries in the Gen-2 checker were extended, with authority recorded inline:

* `SANCTIONED_ADDITIVE` — registered this epoch's **approved** additive-optional properties
  (`refinement.evidence_digest`; `verifier_attestation.evidence_digest`;
  `edit_plan_revision.export_plan_structurally_valid`, `edit_plan_revision.pinned_evidence_digests`)
  per the approved plan's Schema Plan table (`c926195`) and design spec `b974582` §22.
  `verifier_attestation.observed_evidence_ref` is an `observations` **item** property (not a
  top-level one); it is additionally listed in the registry defensively so that a future move to the
  top level cannot pass unregistered, and registering it affects no current check.
* `AUTHORIZED_PREFIXES` — registered this epoch's mandated durable-evidence surface
  (`docs/agent-runs/run-20260915-gate3-authority-protocol-v1/`) per repository `AGENTS.md` §24 and
  plan Task 26.

**Neither edit widens a check.** `extra = declared - expected - sanctioned` is unchanged: an
unsanctioned-property probe (adding `UNSANCTIONED_PROBE` to `refinement.json`) still fails with exit
`1` and the property named. A scope probe (a committed `docs/probe/out_of_scope.md` on a scratch
branch) still fails with `OUTSIDE authorized scope` and exit `1`. `FORBIDDEN_PREFIXES` is untouched.
Four prose uses of the checker's own placeholder-scan token were **reworded** rather than exempted
(avoiding the literal token here as well), so the placeholder scan retains full strictness.

## Historical compatibility state

Gen-1/Gen-2 artifacts remain **readable and schema-valid** but cannot confer authority on the new
binding surfaces when they lack the required origin/evidence binding. Nothing historical was
rewritten, demoted, or deleted. This is the intended fail-closed migration (spec §24), exercised by
`tests/gate3/test_gen3_historical_compat.py`: a record without `evidence_digest` reads fine and is
refused `AUTHORITY_EVIDENCE_DIGEST_ABSENT`; a historical bare mapping still yields
`NO_DETERMINATION`; a historical relabelled MATCHED shape still yields `BLOCKED`; absence is never
silently upgraded.

## NOT_OBSERVED / non-claims

* **RT-01, RT-02, RT-03, RT-04 were NOT executed.** No runtime epoch was begun.
* No protected/archive media, no real-media editing or export, no production execution.
* No provider, cloud or model call; no model download; no network access.
* No Gate promotion and no maturity promotion. Maturity remains `M1_CONTRACTED`; ceiling
  `M3_SYNTHETIC_READY`.
* Real-human principal authority is **`NOT_OBSERVED`**; `export_eligible` is consequently `False` for
  every synthetic/structural/merely-`REAL`-scoped plan. `export_plan_structurally_valid` may be
  `True` while `export_eligible` is `False`.
* No principal registry or principal-attestation subsystem exists (future separately authorized
  capability). A bare principal string, a `principal_kind` declaration, a non-fixture prefix,
  `SYNTHETIC_HUMAN`, and fixture scope none of them confer export authority.
* The five evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
  `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` remains a state marker only.
* No canonical-main write, no canonical-contract change, no `T1`–`T11` redesign, no evidence-class
  change, no source-media mutation, no destructive Git operation.
* **Architectural observation carried forward for certification (not silently reinterpreted):**
  spec §11.1 states the mapping artifact's existing `digest` field *is* its `evidence_digest`
  ("one digest, not two"), which is inconsistent with the frozen production
  `MappingArtifact.digest` semantics (`render_adapter.py` sets it to the rendered-output byte
  digest). Because `render_adapter.py` and `mapping_artifact.json` are frozen for this programme and
  the render chain's mapping is never consumed through FR-12, the root ruled (R-P18) that the
  declared digest must be a **re-derivable identity** of the artifact — the recomputed evidence
  identity or `sha256(mapping_id)` — with the proof always emitting the recomputed evidence digest
  (§11.3). The residual (form 2 admits an artifact without binding its transform evidence) is
  mitigated by T10 recomputation and is **explicitly flagged for Certifier A adjudication**.
* `AUTHORITY_ORIGIN_ALIAS_FORBIDDEN` / `R_ORIGIN_ALIAS_FORBIDDEN` is defined in `authority.py` as the
  plan's Task-12 alias-guard token; no code path currently consumes it because the export split is
  realized structurally (two distinct properties that cannot be aliased) rather than by an alias
  detector. Recorded as a declared, unconsumed vocabulary token.

## Freeze status

`GEN3_STATIC_FREEZE_CREATED` — pending fresh sealed A/B/C certification from exactly
`d36765212ecb34e0aa7565998b47969a2253d67e`. This freeze does **not** by itself promote Gate 3 or
maturity, and does **not** authorize runtime.
