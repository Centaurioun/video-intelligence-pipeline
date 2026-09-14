# L12 — Collision Matrix, Dependency DAG and Static-Verification Mechanics

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L12-collision-dag-verifier-mechanics` |
| Role | separate-context read-only discovery child (root's scheduling substrate) |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L12-collision-dag-verifier-mechanics` |
| Branch | `disc/L12-collision-dag-verifier-mechanics` |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Base ancestry | `b8af3378` (Candidate A / selected base) → `4db2790` (bootstrap) → `ce42080` (baseline+snapshot) = HEAD |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |
| Evidence class | `MEASURED` for every command output below; inferences marked |
| Write mode | memo only; no production/test/schema/script edit |

Verification of identity:

```
$ git rev-parse HEAD ; git rev-parse --abbrev-ref HEAD
ce4208037ea50c04984562f5e91af4e64a9f2ae2
disc/L12-collision-dag-verifier-mechanics
$ git merge-base --is-ancestor b8af3378da7c9b84a07573f5c71ca03ae86f1087 HEAD && echo ancestor
ancestor
$ git rev-list --count b8af3378da7c9b84a07573f5c71ca03ae86f1087..HEAD
2
```

## 2. Scope / question

Produce the root's scheduling substrate: (A) the exact file-collision matrix over every path
FR-01–FR-15 must modify, (B) the dependency DAG for contract §6, (C) the exact mechanics of every
static verification check the root must run at Tasks 16/18. No other lane is doing this.

## 3. Authority read

Read in full at the exact base SHA: worktree `AGENTS.md`; `src/gate3/AGENTS.md` (17 L);
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` (268 L, §4 repair register, §5 adoption
matrix, §6 dependency constraints, §7 orchestration, §8 test discipline, §10 static gate);
`docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md` (436 L,
file-structure/ownership map, rolling-frontier scheduler contract, Tasks 16/18);
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` (108 L, §2 authorized writes);
`docs/architecture/CANONICAL_CONTRACTS.md` (168 L); `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
§10.2; `tests/gate3/AGENTS.md`; `schemas/gate3/AGENTS.md`;
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md` (root baseline).
Source read: `scripts/{run-gate3-suite.sh,verify-gate3.py,verify-workspace.sh,make-gate3-receipt.py,gate_guard.py}`,
`src/gate3/{verify,evidence,mapping,placement,qc,receipt,plan,attestation}.py`, all 38
`tests/gate3/test_*.py` import maps, `schemas/gate3/*.json` inventory.
Contract §7 ("one active Gate-3 writer controller … writer isolation via exclusive paths or
temporary worktree") and plan L43 ("The root recomputes the actual file-collision matrix from the
selected base before spawning writers") are this lane's direct authority.

## 4. File collision matrix

63 distinct paths derived from the contract §4 "Affected" lists, expanded to concrete paths via
plan Tasks 2–15, and **cross-checked against the base tree**.

```
$ (existence loop over all 63 paths)
MISSING at base: []
```
Every path named or implied by the contract's Affected lists exists at this base. There are
**no dangling contract paths**.

Totals: **29 contended paths (≥2 FRs)** · **34 contention-free paths (exactly 1 FR)**.

### 4.1 Contended paths (ROOT must serialise or reserve)

Grouped `count · path → FRs` (`P`=production, `T`=test, `S`=schema, `X`=script):

- **S** `schemas/gate3/refinement.json` (4) → FR-01, FR-02, FR-03, FR-10
- **S** `schemas/gate3/mapping_artifact.json` (4) → FR-04, FR-10, FR-12, FR-15
- **P** `src/gate3/evidence.py` (3) → FR-01, FR-06, FR-14
- **P** `src/gate3/receipt.py` (3) → FR-07, FR-09, FR-15
- **P** `src/gate3/refinement.py` (3) → FR-01, FR-02, FR-03
- **P** `src/gate3/verify.py` (3) → FR-01, FR-02, FR-06
- **S** `schemas/gate3/edit_plan_revision.json` (3) → FR-10, FR-11, FR-15
- **S** `schemas/gate3/qc_report.json` (3) → FR-10, FR-14, FR-15
- **T** `tests/gate3/test_refinement.py` (3) → FR-01, FR-02, FR-03
- (2 each) **S** `editorial_decision.json` → 10,11 · **S** `ingress_candidate.json` → 05,10 ·
  **S** `prerevision.json` → 10,11 · **S** `run_manifest.json` → 08,10 ·
  **S** `timeline_placement.json` → 10,15 · **S** `verifier_attestation.json` → 06,10
- (2 each) **X** `scripts/run-gate3-suite.sh` → 08,09
- (2 each) **P** `container.py` → 01,02 · `mapping.py` → 04,15 · `placement.py` → 13,15 ·
  `plan.py` → 11,13 · `pts.py` → 01,02 · `qc.py` → 14,15
- (2 each) **T** `test_contract_compat.py` → 06,10 · `test_evidence.py` → 06,14 ·
  `test_m3_end_to_end.py` → 13,15 · `test_plan.py` → 11,13 · `test_render_roundtrip.py` → 04,15 ·
  `test_suite_budget.py` → 08,09 · `test_verify.py` → 06,14

### 4.2 Contention-free paths (safe for concurrent single writers)

Compact form: `path → owner`, grouped by FR.

- **FR-02:** `src/gate3/fixturegen.py`, `src/gate3/ordinal.py`, `tests/gate3/fixtures/catalog.json`, `tests/gate3/test_catalog.py`, `test_container_timing.py`, `test_fixturegen.py`, `test_ordinal.py`, `test_pts.py`
- **FR-03:** `src/gate3/temporal.py`, `tests/gate3/test_temporal_discontinuity.py`, `test_temporal_tail.py`
- **FR-04:** `tests/gate3/test_mapping.py` · **FR-05:** `src/gate3/ingress.py`, `tests/gate3/test_ingress.py`
- **FR-06:** `scripts/verify-gate3.py`, `tests/gate3/test_attestation.py` · **FR-07:** `scripts/make-gate3-receipt.py`, `tests/gate3/test_receipt.py`
- **FR-08:** `src/gate3/runmanifest.py` · **FR-09:** `src/gate3/lease.py`, `tests/gate3/test_lease.py`
- **FR-10:** `schemas/gate3/fixture_attestation.json`, `schemas/gate3/presentation_manifest.json`, `src/gate3/schema_subset.py`, `tests/gate3/test_schemas.py`
- **FR-11:** `src/gate3/editorial.py`, `src/gate3/prerevision.py`, `tests/gate3/test_editorial.py`, `test_prerevision.py`
- **FR-12:** `src/gate3/relations.py`, `tests/gate3/test_relations.py` · **FR-13:** `tests/gate3/test_placement.py`
- **FR-14:** `tests/gate3/test_qc.py` · **FR-15:** `src/gate3/render_adapter.py`

### 4.3 Files owned by no FR (root regression-only; no FR may claim them)

`src/gate3/`: `AGENTS.md`, `__init__.py`, `attestation.py`, `discriminating.py`, `gate_guard.py`,
`presentation.py`, `rational.py`, `refinement_request.py`, `timeline.py`.
`tests/gate3/`: `AGENTS.md`, `__init__.py`, `test_m3_discriminating_vfr.py`,
`test_m3_origin_and_rate.py`, `test_m3_revision.py`, `test_presentation.py`, `test_rational.py`,
`test_refinement_request.py`, `test_smoke.py`, `test_temporal_duration.py`,
`test_temporal_precision.py`, `test_temporal_snapping.py`, `test_temporal_vfr.py`,
`test_timeline.py`.
All execute inside `scripts/run-gate3-suite.sh`, so they are load-bearing regressions. Two are
consumed by in-scope FRs and are **potential unlisted scope**: `attestation.py`
(`build_fixture_attestation`, FR-06) and `discriminating.py` (`verify_discriminating_report`,
FR-07/FR-15 `receipt.py`).

### 4.4 Shared-path function/hunk map

| path | FR → exact function / hunk needed |
| --- | --- |
| `src/gate3/evidence.py` (20 L) | **FR-01** → `may_consume_for_binding` (L18) must require named-byte-bound C2 derivation, not the three boolean flags. **FR-06** → `VERIFIER_PROVENANCE_FIELDS` (L3), `A10_REQUIRED_FIELDS` (L4), `is_verifier_produced` (L7–14), `attestation_covers` (L16–17): add runtime/tool identity + contract-blob binding. **FR-14** → `may_consume_for_pass` (L19–20): require admissible verification of *every* consumed support item. **3 owners / 20 lines → ROOT-RESERVED.** |
| `src/gate3/verify.py` (48 L) | **FR-01** → `_re_derive` (L7–21: `source_bytes_match`, `measured_source_digest`, `declared_source_digest`), `build_verifier_attestation_from_re_derivation` (L22–30: `named_input_digest`). **FR-02** → `_re_derive` L12–13 stream/digest, L19–20 endpoint policy, tail branch. **FR-06** → `MANDATORY_VERIFIER_CHECKS` (L6) must gain the canonical-contract blob check; `build_verifier_attestation_from_re_derivation` (L22–30) must add runtime/tool identity + agreement/residual/tolerance; `run_verification` (L38–48) fail-closed + blob self-check; `mandatory_checks_passed` (L31–37). **ROOT-RESERVED.** |
| `src/gate3/refinement.py` (69 L) | **FR-01** → `refine` (L36–64) + `is_binding_eligible` (L65) byte-bound C2 authority. **FR-02** → `refine` presentation-ordinal/selected-stream separation. **FR-03** → `recompute_tail` (L12–35) + `refine` tail/derivation state. **Contract §6: FR-01 precedes FR-02/03 → serial handoff, one writer at a time. ROOT-RESERVED.** |
| `src/gate3/container.py` (51 L) | **FR-01** → `parse_iso_bmff_timing` (L35–51) named-byte digest/stream derivation. **FR-02** → `_parse_elst` (L31–34) edit-list origin, `_parse_stts` (L26–30) `ctts`/timing-track fail-closed, `_find_path` (L16–22). **FR-01 then FR-02, serial. ROOT-RESERVED** (same for `src/gate3/pts.py` L7–23: FR-01 measurement backing, FR-02 retained-presentation-ordinal separation / duplicate PTS distinct ordinals). |
| `src/gate3/mapping.py` (24 L) | **FR-04** → `validate_hop` (L21–24) must compute `exact/quantized/unverified` from transform eligibility + actual sampled round-trip; `MappingArtifact.__post_init__` (L9–16) sampled-evidence guards. **FR-15** → `MappingArtifact.to_record` (L19) reverse-resolution/rendered-output fields + new reverse hop. **ROOT-RESERVED.** |
| `src/gate3/placement.py` (19 L) | **FR-13** → `TimelinePlacement.__post_init__` (L7–11) enforce same-track no-overlap by construction; `check_no_overlap` (L13–19) becomes a mandatory validation path, not an optional helper. **FR-15** → `to_record` (L12) rendered-output mapping ref. **ROOT-RESERVED.** |
| `src/gate3/qc.py` (26 L) | **FR-14** → `QCReport.__post_init__` (L6–12) + `status` (L13–21): every deterministic support item consumed for technical PASS independently admissible. **FR-15** → `to_record` (L22–25) chain consumption. **ROOT-RESERVED.** |
| `src/gate3/receipt.py` (46 L) | **FR-07** → `build_receipt` (L30–46): manifest-derived claimability, gates L38, digest inventory L40–43. **FR-09** → `build_receipt` resource gates L31/L38 (`NO_RESOURCE_EVIDENCE`, `RESOURCE_FAILURE`). **FR-15** → `verify_verifier_report` (L15–29) + `build_receipt` call chain for mapping/reverse resolution. **3 owners → ROOT-RESERVED.** |
| `src/gate3/plan.py` (31 L) | **FR-11** → `EditPlanRevision.__post_init__` (L9–18) deep immutability + exact cross-links, `digest` (L24–26), `to_record` (L27–30), `new_revision` (L31) supersession. **FR-13** → `__post_init__` (L9–18) must invoke no-overlap validation on `placements`. **Contract §6: FR-11 precedes FR-13 → serial. ROOT-RESERVED.** |
| `scripts/run-gate3-suite.sh` (37 L) | **FR-08** → L8 (`mods`, attempt identity), L32–35 (digest-inventory scope, `attempt_id`/`idempotency_key`, manifest write path). **FR-09** → L10–31 (phase A/B/C timing, lease, ceilings), L26–29 (whole-suite wall clock including final phase), stale-lease recovery. **ROOT-RESERVED.** |
| `schemas/gate3/*.json` (12) | **FR-10** is the schema owner for all 12; FR-01/02/03/04/05/06/08/11/12/14/15 only *request* shapes. **ROOT-RESERVED, single sequential schema pass.** |
| `tests/gate3/test_refinement.py` | FR-01/02/03 — FR-01 lane owns it; FR-02/03 append cases through it |
| `tests/gate3/test_verify.py`, `test_evidence.py` | FR-06 (verifier/evidence) + FR-14 (QC/evidence) — ROOT-RESERVED |
| `tests/gate3/test_suite_budget.py` | FR-08 + FR-09 — ROOT-RESERVED |
| `tests/gate3/test_contract_compat.py` | FR-06 + FR-10 — ROOT-RESERVED |
| `tests/gate3/test_plan.py`, `test_m3_end_to_end.py`, `test_render_roundtrip.py` | FR-11/13, FR-13/15, FR-04/15 — serial in dependency order |

### 4.5 Recommended maximal concurrent-writer grouping

Conflict graph (pairwise shared-path): FR-01↔{02,03,06,10,14}; FR-02↔{01,03,06,10};
FR-03↔{01,02,10}; FR-04↔{10,12,15}; FR-05↔{10}; FR-06↔{01,02,10,14}; FR-07↔{09,15};
FR-08↔{09,10}; FR-09↔{07,08,15}; FR-10↔{01,02,03,04,05,06,08,11,12,14,15}; FR-11↔{10,13,15};
FR-12↔{04,10,15}; FR-13↔{11,15}; FR-14↔{01,06,10,15}; FR-15↔{04,07,09,10,11,12,13,14}.

Theoretical maximum pairwise-disjoint set (ignores dependencies) = **7** (12 such sets exist,
e.g. `FR-02,FR-04,FR-05,FR-07,FR-08,FR-11,FR-14`). That is **not** admissible as a wave because
FR-04 needs FR-02, FR-07 needs FR-06/08/09, FR-11 needs FR-01.

Dependency- and collision-respecting **optimal minimum-wave schedule = 7 waves, max 4 concurrent
writers** (exhaustive DP over 2^15 states):

| Wave | Concurrent writers | Notes |
| --- | --- | --- |
| 1 | FR-01, FR-05, FR-09 | FR-01 is foundational; FR-09 can run before FR-08 |
| 2 | FR-02, FR-08, FR-11 | FR-02 after FR-01; both writers disjoint |
| 3 | FR-03, FR-04, FR-06, FR-13 | **peak concurrency 4** |
| 4 | FR-10 | schema-owner sweep, must reflect FR-03/04/06/08/11 shapes |
| 5 | FR-12, FR-14 | disjoint |
| 6 | FR-07 | claimability closure after FR-06/08/09/10/14 |
| 7 | FR-15 | full chain after FR-01/02/04/06/07/11/13/14 |

Two scheduling caveats the root must apply:
1. Every wave member must be `READY_WRITE` (deps integrated *and* own RED observed) **and** must
   have *no* shared path with any other active writer. Because 29 paths are contended, the safe
   operational rule is: **within a wave, one writer per contended path; all residual shared hunks
   in §7 are ROOT-RESERVED-INTEGRATION and are not child-owned at all.**
2. **Recommended cap: 4 concurrent writers.** Higher fan-out is possible for read-only RED/review
   lanes (they own only their memo), and the root should use that for Tasks 2/5/8/11/14/17; but
   production writers are bounded by the 7-wave schedule above.

## 5. Dependency DAG

### 5.1 Edge list (contract §6, encoded literally)

```
FR-01 → FR-02, FR-03, FR-07, FR-11, FR-15      # FR-01 precedes FR-02/03 and is foundational for 07/11/15
FR-02 → FR-04, FR-12, FR-15                    # FR-02 precedes FR-04 and downstream source-attribution consumers
FR-04 → FR-10, FR-12, FR-15                    # FR-04 precedes FR-12 and FR-15 mapping use
FR-06 → FR-07, FR-10, FR-14, FR-15
FR-08 → FR-07, FR-10
FR-09 → FR-07
FR-03 → FR-10
FR-11 → FR-10, FR-13, FR-15
FR-10 → FR-07, FR-14
FR-14 → FR-07, FR-10, FR-15
FR-15 → FR-07
FR-13 → FR-15
FR-07 → FR-15
```
Public-gate edge (not an FR edge): *no target-Mac certification before all static repair acceptance
suites are green for the exact selected bytes.*

### 5.2 Observed authority defect — two cycles in §6 (MEASURED)

```
$ python3 /tmp/l12/dag.py
SCCs with >1 member (cycles): [['FR-07', 'FR-15'], ['FR-10', 'FR-14']]
total SCCs: 13
```

- Cycle 1: `FR-15 → FR-07` ("FR-06/08/09/10/14/15 precede final FR-07 claimability closure") vs
  `FR-07 → FR-15` ("FR-01/02/04/06/07/11/13/14 precede FR-15").
- Cycle 2: `FR-10 → FR-14` ("FR-06 and FR-10 precede FR-14") vs `FR-14 → FR-10` ("FR-10 must
  reflect repaired record shapes from FR-03/04/06/08/11/14").

**Resolution (ROOT-RESERVED integration ruling, required before spawning writers):** the
"shape-reflection" edges (`FR-14 → FR-10`, `FR-07 → FR-15`) are *interface-freeze* precedences, not
*write* precedences. The root must (a) freeze FR-14's QC record shape and FR-07's receipt interface
as a written interface note before FR-10/FR-15 writers start, and (b) perform a final schema/receipt
reconciliation pass after FR-14/FR-07 land. Keeping the opposite edges
(`FR-10 → FR-14`, `FR-15 → FR-07`) makes the DAG acyclic and yields the topological order below.

### 5.3 Topological order (SCC-condensed, cycles broken as in §5.2)

```
 1. FR-01      6. FR-06     11. FR-12
 2. FR-02      7. FR-08     12. FR-13
 3. FR-03      8. FR-09     13. FR-07 → FR-15 (final closure; root-reconciled)
 4. FR-04      9. FR-11
 5. FR-05     10. FR-10 → FR-14
```

### 5.4 Frontier state at this base SHA

| Class | FRs | Blocked on |
| --- | --- | --- |
| **READY_RED immediately** (RED test authoring needs no integrated predecessor) | FR-01, FR-02, FR-03 (one packet, Task 2), FR-05, FR-10 (Task 5), FR-06, FR-08, FR-09 (Task 8), FR-11, FR-12, FR-14 (Task 11) | nothing |
| **RED-READY but write-blocked** | FR-04 | accepted FR-01/02 source-coordinate representation (write-blocked); mapping RED can be drafted but must be re-observed against the post-FR-02 base |
| | FR-13 | accepted FR-11 plan interface |
| | FR-07 | integrated FR-06 + FR-08 + FR-09 (RED port is also dep-gated per plan Task 10) |
| | FR-15 | accepted FR-01/02/04/06/07/11/13/14 |
| **Write-blocked by authority cycle** | FR-10, FR-14, FR-07, FR-15 | §5.2 reconciliation ruling |
| **Write-blocked by serialisation** | FR-02, FR-03 on FR-01; FR-13 on FR-11; FR-15 on FR-04/FR-13/FR-14 | shared `refinement.py`/`verify.py`/`plan.py`/`placement.py` |

## 6. Static verification mechanics

### 6.1 `scripts/run-gate3-suite.sh` (37 L) — what it actually does

```
$ bash scripts/run-gate3-suite.sh
EXIT=0
{"modules_executed": 38, "modules_expected": 38, "complete_suite_wall_clock_seconds": 1.4267,
 "resource": {"observed_wall_clock_seconds": 1.3866, "observed_peak_disk_mib": 0.02932,
              "observed_max_heavy_children": 1, "configured_concurrency": 1,
              "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
              "resource_failure": null},
 "failures": []}
```

Mechanics (`set -euo pipefail`; embedded `PYTHONPATH=src python3 - <<PY` heredoc):
1. `mods` = sorted stems of `tests/gate3/test_*.py` → **38 modules**; `phase_a='test_lease'`, `phase_c='test_suite_budget'`.
2. Phase A: `test_lease` **outside** the lease (timeout 120 s). Then `Lease(evidence_dir=docs/gate3/evidence, watched_dir=<mkdtemp gate3-artifacts-*>)`.
3. Phase B: all other modules in sorted order inside the lease, one heavy child at a time, timeout = remaining wall clock, `sample_disk()` per module.
4. Lease released; Phase C: `test_suite_budget` (timeout 120 s).
5. `fails` aggregates phase-A failure, phase-B per-module failure, `WALL_CLOCK_EXCEEDED`, `DISK_EXCEEDED`, `CONCURRENCY_EXCEEDED`, phase-C failure.
6. `output_artifact_digests` = `sha256(path):hex` for `glob('*')` (**non-recursive**) in `src/gate3`, `tests/gate3`, `schemas/gate3` → **83 entries**.
7. `build_run_manifest(run_id='gate3-synthetic-implementation', attempt_id='sandbox-linux', idempotency_key='sandbox-linux', …)`; writes `docs/gate3/evidence/run-manifest.json` (via `out_dir=E`) **and** `docs/gate3/run-manifest.json`.
8. Prints the JSON summary. **Exit 0 iff `fails == []`, else 1.** A crash/import error in the heredoc exits non-zero via `set -e`; a live lease raises out of `with lease:`.

Writes (all untracked; `docs/gate3/` is **not** gitignored):
```
$ find docs/gate3 -type f | sort            $ git status --porcelain
docs/gate3/evidence/lease-evidence.json     ?? docs/gate3/
docs/gate3/evidence/run-manifest.json
docs/gate3/run-manifest.json
```
I ran the runner 3× for this lane (allowed: read-only w.r.t. tracked files) and left `docs/gate3/`
untracked, matching the root ledger's documented practice. No tracked file was touched.

Catches: every Gate-3 unittest module failing or timing out; disk/wall-clock/concurrency ceiling
breach; lease conflict.
Does **not** catch (MEASURED gaps, all FR-08-relevant):
- `modules_executed` ≠ `modules_expected` — printed but never asserted.
- Digest-inventory completeness: non-recursive `glob('*')` omits `tests/gate3/fixtures/catalog.json`
  (`grep -c "tests/gate3/fixtures" docs/gate3/run-manifest.json` → `0`) and the whole `docs/` tree.
- Attempt identity: `attempt_id`/`idempotency_key` are the literal `'sandbox-linux'`; two consecutive
  runs gave identical values (`run1 attempt_id sandbox-linux … n_digests 83` / `run2 … 83`),
  contradicting FR-08 acceptance "repeated runs have distinct attempts".
- No digest **re-computation/readback** consumer exists:
  `grep -rn "output_artifact_digests" --include=*.py --include=*.sh . | grep -v '^./docs/'` returns
  only the producer (`run-gate3-suite.sh:34`) and the builder (`runmanifest.py:4-5`).
- No canonical-contract blob check; no `verify.py` invocation.

### 6.2 `scripts/verify-gate3.py` + `src/gate3/verify.py::run_verification`

```
$ python3 scripts/verify-gate3.py ; echo "EXIT=$?"
EXIT=0
{"NOT_OBSERVED":["protected-media processing","provider inference","model execution"],
 "attestation":{"agreement":"DISAGREE"},
 "checks":[{"check":"gate3_does_not_import_other_gates","result":"PASS"},
           {"check":"independent_re_derivation","result":"FAIL"},
           {"check":"source_stream_and_tail_identity","result":"FAIL"}], ...}
```

**Critical false-GREEN defect.** `main()` ends with `return 0` unconditionally and never calls
`mandatory_checks_passed`. So the CLI exits **0 while 2 of 3 mandatory checks are FAIL**; plan
Task 16 L373 "require exit 0" is unsatisfiable as a gate. The CLI also has no
`--subjects`/`--container` flags, so with no subjects `run_verification` can only produce
`agreement='DISAGREE'` — the CLI can **never** reach `AGREE` at this base.

Content assertion that is actually required (observed to FAIL at base, as it must):
```
$ python3 -c 'import json,sys;r=json.load(open("/tmp/l12-v.json"));ok=r["attestation"].get("agreement")=="AGREE" and all(c["result"]=="PASS" for c in r["checks"]);print("verify content assertion ->","PASS" if ok else "FAIL");sys.exit(0 if ok else 1)'
verify content assertion -> FAIL
ASSERT EXIT=1
```

What `run_verification(evidence_dir, subjects=None, container_path=None, config_digest=…)` consumes
and asserts:
- Consumes `subjects` (refinement records) + `container_path` (named media bytes). With no subjects it
  emits a diagnostic `NOT_OBSERVED` report that is **not** certification authority.
- `_re_derive` re-parses the container and asserts `endpoints_are_pts_members` (`start in pts`; for
  tail records `derived_tail == end` via `PtsTable`/`TimeBase`/`tail_end`), `source_bytes_match`
  (`refinement.source_content_digest == measured sha256`), `stream_identity_matches`
  (`refinement.stream_index == measured stream_index`).
- Writes `<evidence_dir>/verification-report.json` with checks `gate3_does_not_import_other_gates`
  (via `gate_guard.scan_gate_sources` + `find_forbidden_gate_imports` over `src/gate3/**`),
  `independent_re_derivation`, `source_stream_and_tail_identity`. **There is no canonical-contract
  blob self-check** (`MANDATORY_VERIFIER_CHECKS` L6 lists only those three) — FR-06 must add it.

### 6.3 `scripts/verify-workspace.sh` (280 L) — exact scope, and why it cannot gate Gate-3

```
$ PATH="/tmp/l12-ghstub:$PATH" bash scripts/verify-workspace.sh     # gh replaced by a local non-network stub
FAIL  local branch is not main
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
FAIL  unexpected source file exists outside authorized paths: src/gate3/plan.py
FAIL  GitHub repository privacy could not be verified
Verification failed with 5 failure(s).    EXIT=1
```
47 further checks PASS, including `authoritative v1.0 report matches pre-bootstrap SHA-256`,
`high-confidence secret scan has no tracked-file matches`, `no tracked credential environment file`,
`external/ is ignored`, `no external checkout is tracked`,
`reference bootstrap safely re-verifies all pinned sparse checkouts`, and every `docs/**` /
`reference-pack/**` presence/count/heading check.

Gate-3-relevant facts:
- **Asserts `git branch --show-current == main`** (L70) → hard-fails from any Gate-3 lane or
  selected-branch worktree.
- **Forbids `src/gate3/**` entirely.** L244–255 requires every `src` file to match `src/README.md`
  or `src/gate0/*`; `src/gate3/plan.py` is reported as "unexpected source file exists outside
  authorized paths". This Gate-0-era boundary check is **stale** for Gate-3 and must become
  `src/README.md` ∪ `src/gate0/**` ∪ `src/gate3/**`.
- **Secret audit: yes.** Tracked-env-file check (L221–226) plus `git grep --cached -IlE` over 9
  high-confidence patterns (Google `AIza`, `AKIA`, `ASIA`, `gh[pousr]_`, `github_pat_`, `sk-`,
  `tlk_`, `xox[baprs]-`, PEM private key) at L228–242. Both PASS at this base.
- **No Gate-3 path, task, schema count, digest inventory or placeholder check at all.**
- Two checks need network/environment a Gate-3 lane must not use: `gh repo view` (L258) and, with
  `--require-pushed`, `git ls-remote` (L266). Two of the failures above are environmental:
  `external/` is absent (`python3 scripts/build-reference-pack.py --check` →
  `copied=0 verified=0 failed=132`, EXIT=1) and no prototype `.env.local` exists in a fresh worktree.

**Applicable invocation for Gate-3 work from a non-main worktree:** there is *no* supported
whole-script invocation — no flag relaxes the `main`-branch or `src/gate0`-only assertions. Run the
applicable offline subset explicitly (all observed PASS at this base):

```bash
cd <gate3-worktree> && \
shasum -a 256 -c docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256 && \
git check-ignore -q external/.phase0-ignore-sentinel && \
test -z "$(git ls-files external)" && \
test -z "$(git ls-files | rg '(^|/)\.env($|\.)' | rg -v '^\.env\.example$')" && \
test -z "$(git grep --cached -IlE -e 'AIza[0-9A-Za-z_-]{20,}' -e 'AKIA[0-9A-Z]{16}' \
  -e 'ASIA[0-9A-Z]{16}' -e 'gh[pousr]_[A-Za-z0-9_]{20,}' -e 'github_pat_[A-Za-z0-9_]{20,}' \
  -e 'sk-[A-Za-z0-9_-]{20,}' -e 'tlk_[A-Za-z0-9_-]{20,}' -e 'xox[baprs]-[A-Za-z0-9-]{20,}' \
  -e '-----BEGIN( [A-Z]+)? PRIVATE KEY-----')" && \
python3 -m json.tool scripts/reference-sources.json >/dev/null && \
python3 -m json.tool reference-pack/selection-manifest.json >/dev/null && \
python3 -m py_compile scripts/bootstrap-references.py scripts/build-reference-pack.py && \
python3 scripts/bootstrap-references.py --dry-run && \
ruby -ryaml -e 'd=YAML.load_file(ARGV[0]); abort unless d.is_a?(Hash) && d.fetch("references").length == 15' reference-pack/manifest.yaml
```
Plus the Gate-3 replacement boundary check:
`test -z "$(find src -type f ! -path 'src/README.md' ! -path 'src/gate0/*' ! -path 'src/gate3/*' -print -quit)"`.

`build-reference-pack.py --check` must be recorded `NOT_OBSERVED` (no `external/` checkouts in a lane
worktree) rather than claimed green.

### 6.4 Canonical contract blob

Authority: `docs/architecture/CANONICAL_CONTRACTS.md`, blob digest
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (contract §4 FR-10 acceptance: "canonical contract blob
is unchanged"). Exact recomputation is the **git blob SHA-1**, i.e. `git hash-object`:

```
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ python3 -c "import hashlib,pathlib;b=pathlib.Path('docs/architecture/CANONICAL_CONTRACTS.md').read_bytes();print(hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest(), len(b))"
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b 9755
$ git cat-file -s c0b665d70b311dd98b7ff9f4f564b2d5750ed17b   # 9755
$ shasum -a 256 docs/architecture/CANONICAL_CONTRACTS.md
87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa
$ git hash-object docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md
351a03d896d1b0171b6c66b3e6713d4791e62de3
```

**Result: the blob at the selected base still MATCHES** (`c0b665d7…`), and the sibling immutable
proposal blob also matches (`351a03d8…`). Gate: `test "$(git hash-object
docs/architecture/CANONICAL_CONTRACTS.md)" = c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`. The git-blob
SHA-1 is **not** the file SHA-256; the SHA-256 `87d3b05e…` is recorded so a non-git re-implementation
(FR-06 self-check) can be validated.

### 6.5 Correct unittest invocation for Task 16

```
$ python3 -m unittest discover -s tests/gate3 -p 'test_*.py'          # literal Task 16 L371 / Task 0 L81 command
ModuleNotFoundError: No module named 'gate3'
Ran 38 tests in 0.001s     FAILED (errors=38)      EXIT=1
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 79 tests in 0.078s     OK (skipped=1)         EXIT=0
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -p 'test_*.py'
Ran 79 tests in 0.077s     OK (skipped=1)         EXIT=0
$ python3 -m unittest discover -t . -s tests/gate3 -p 'test_*.py'     # -t does not help
FAILED (errors=38)        EXIT=1
$ PYTHONPATH=src python3 -m unittest discover -s tests -t . -p 'test_*.py'
ImportError: Start directory is not importable: '<repo>/tests'   EXIT=1
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -q
Ran 3 tests in 0.033s     OK             EXIT=0
```

**Correct invocations:** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v`
(or equivalently for Gate-3 only, `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -p 'test_*.py' -v`).
Do **not** use `-s tests` (fails: `tests/` has no top-level `__init__.py`). The repository's own runner
already sets `PYTHONPATH=src` and uses `python3 -m unittest tests.gate3.<module>`. The root ledger §5
records B1/B2/B3 identically — this lane independently reproduces them.

### 6.6 Required Task 16 command set (exact, with observed base results)

```bash
cd <frozen-gate3-worktree>
# 16.1 focused static suite — MUST be exit 0
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v      # base EXIT=0 (79 tests, 1 skip)
# 16.2 authoritative runner — MUST be exit 0
bash scripts/run-gate3-suite.sh                                                    # base EXIT=0 (38/38 modules)
# 16.3 independent verifier — exit code is NOT sufficient
python3 scripts/verify-gate3.py > /tmp/v.json                                      # base EXIT=0 (untrustworthy)
python3 -c 'import json,sys;r=json.load(open("/tmp/v.json"));sys.exit(0 if (r["attestation"].get("agreement")=="AGREE" and all(c["result"]=="PASS" for c in r["checks"])) else 1)'   # base EXIT=1 -> root must fix FR-06 wiring
# 16.4 workspace/static + secret checks
shasum -a 256 -c docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256
<the §6.3 Gate-3-safe subset>
# 16.5 canonical contract blob
test "$(git hash-object docs/architecture/CANONICAL_CONTRACTS.md)" = c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
# 16.6 schema inventory
python3 -c 'import pathlib;n={p.stem for p in pathlib.Path("schemas/gate3").glob("*.json")};exp={"ingress_candidate","prerevision","refinement","editorial_decision","presentation_manifest","edit_plan_revision","timeline_placement","mapping_artifact","qc_report","verifier_attestation","fixture_attestation","run_manifest"};assert n==exp,(sorted(exp-n),sorted(n-exp))'
# 16.7 undefined refs / importability
PYTHONPATH=src python3 -c '
import importlib,pkgutil,pathlib,gate3
for m in (x.name for x in pkgutil.iter_modules(gate3.__path__)): importlib.import_module("gate3."+m)
for p in sorted(pathlib.Path("tests/gate3").glob("test_*.py")): importlib.import_module("tests.gate3."+p.stem)
print("imports OK")'
# 16.8 placeholder / stale-reference check (no dedicated tool exists — see 6.7)
test -z "$(grep -rnE 'PLACEHOLDER|TODO|FIXME|XXX|TBD' src/gate3 tests/gate3 schemas/gate3 scripts/run-gate3-suite.sh scripts/verify-gate3.py scripts/make-gate3-receipt.py)"
# 16.9 unauthorized-scope check (authorization §2 allow-list)
git diff --name-only b8af3378da7c9b84a07573f5c71ca03ae86f1087..HEAD | rg -v '^(src/gate3/|tests/gate3/|schemas/gate3/|scripts/|docs/gates/gate3/|docs/agent-runs/run-20260914-gate3-selected-implementation-v1/|docs/superpowers/(plans|specs)/2026-09-14-gate3-selected-candidate-)' || echo "scope clean"
```

Observed base results: 16.1 EXIT=0, 16.2 EXIT=0, 16.3 EXIT=0 **but 16.3-content EXIT=1**,
16.4 subset PASS (47 PASS/5 FAIL on the whole script; the 5 are branch/`src/gate0` boundary/
environment/network — see §6.3), 16.5 match, 16.6 `count 12 missing [] extra []`,
16.7 `modules 28 import_failures []` and `import_failures []` for tests, 16.8 `placeholder_hits=0`,
16.9 `(none)` → `scope clean` at this base.

### 6.7 Inventory / placeholder / stale-reference check availability

| Check | Exists? | Exact command | Observed at base |
| --- | --- | --- | --- |
| Gate-3 digest inventory re-verification | **NO** | — | `output_artifact_digests` has no consumer anywhere outside its producer; `tests/gate3/fixtures/catalog.json` missing from the 83-entry inventory |
| Gate-3 schema count/path | **NO dedicated tool**; only `tests/gate3/test_schemas.py::test_all_present` (existence + `additionalProperties` only) | `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v` | PASS; count 12, no missing/extra (my own probe) |
| Canonical-contract blob | **NO Gate-3 check in-repo** (prior Gate-3 plan Task 29 had one; FR-06 must add it) | `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` | matches `c0b665d7…` |
| Authoritative report SHA-256 | **YES** — `docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256` | `shasum -a 256 -c docs/audits/AUTHORITATIVE_REPORT_INTEGRITY.sha256` | `Video_Intelligence_Pipeline_Raporu_v1.0.md: OK`, EXIT=0 |
| Reference-pack digest/selection integrity | **YES** — `scripts/build-reference-pack.py --check` | `python3 scripts/build-reference-pack.py --check` | `copied=0 verified=0 failed=132`, EXIT=1 — `external/` absent. Record `NOT_OBSERVED` |
| Reference bootstrap re-verification (offline dry run) | **YES** — `scripts/bootstrap-references.py --dry-run` | `python3 scripts/bootstrap-references.py --dry-run` | PASS (no network; `dry_run` short-circuits before `git clone`) |
| Undefined refs / importability | **NO dedicated tool** | §6.6 16.7 | 28 modules import clean; all 38 test modules import clean |
| Placeholder / TODO text | **NO dedicated tool** (`grep -rln "placeholder\|PLACEHOLDER\|TODO\|FIXME\|stale" scripts/` → only `verify-workspace.sh`'s two Gate-0 ad-hoc regex checks) | §6.6 16.8 | 0 hits in Gate-3 scope |
| Stale references in authority docs | **NO dedicated tool** | backtick-path extraction from `docs/gates/gate3/*.md` vs tree | all 63 contract-derived paths exist; no dangling path found |
| Cross-gate import guard | **YES** — `src/gate3/gate_guard.py` via check `gate3_does_not_import_other_gates` | `PYTHONPATH=src python3 -c 'from gate3.gate_guard import scan_gate_sources,find_forbidden_gate_imports as f;print(f(scan_gate_sources()[0]))'` | `[]` (PASS) |

Placeholder/TODO/stale-reference detection therefore must be **written by the root** before Task 17;
it is exactly the kind of mechanical defect the plan L375 and
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md` §10.2 require the root to fix pre-certification.

## 7. ROOT-RESERVED-INTEGRATION hunk list

Reserve these to the root (no concurrent child ownership). Every item is a contended path (§4.1).

1. **All 12 `schemas/gate3/*.json`** — single sequential schema-owner pass (FR-10), executed **twice**: after the FR-03/04/05/06/08/11 shapes freeze, and a reconciliation pass after FR-14.
2. **`src/gate3/evidence.py` L3–5, L7–14, L16–20** — FR-01 + FR-06 + FR-14 in one edit.
3. **`src/gate3/verify.py` L6, L7–21, L22–30, L38–48** — FR-01 + FR-02 + FR-06, including the new canonical-contract blob mandatory check and `mandatory_checks_passed` wiring.
4. **`src/gate3/refinement.py` L12–35, L36–65** — FR-01 → FR-02 → FR-03 serial.
5. **`src/gate3/container.py` L16–51 + `src/gate3/pts.py` L7–23** — FR-01 then FR-02 serial.
6. **`src/gate3/mapping.py` L9–16, L19, L21–24** — FR-04 then FR-15. **`src/gate3/placement.py` L7–11, L12, L13–19** — FR-13 then FR-15.
7. **`src/gate3/qc.py` L6–12, L13–21, L22–25** — FR-14 then FR-15.
8. **`src/gate3/receipt.py` L15–29, L30–46** — FR-09 resource gates, then FR-07 claimability, then FR-15 chain consumption.
9. **`src/gate3/plan.py` L9–18, L24–31** — FR-11 then FR-13.
10. **`scripts/run-gate3-suite.sh` L8, L10–31, L32–35** — FR-08 digest/attempt identity + FR-09 whole-suite timing/stale-lease in one file.
11. **`scripts/verify-gate3.py`** — FR-06 must make `main()` exit non-zero when `mandatory_checks_passed(rep)[0]` is false and accept real subjects; this is the Task-16 gate, so the root owns it despite nominal single ownership.
12. **Contended tests** — `test_refinement.py` (01/02/03), `test_verify.py` + `test_evidence.py` (06/14), `test_suite_budget.py` (08/09), `test_contract_compat.py` (06/10), `test_plan.py` (11/13), `test_m3_end_to_end.py` (13/15), `test_render_roundtrip.py` (04/15).
13. **Authority-cycle ruling** — write the FR-14 QC shape and FR-07 receipt interface as a frozen interface note before FR-10/FR-15 writers start (§5.2).

## 8. Risks / NOT_OBSERVED

- **BLOCKER (MEASURED):** `python3 scripts/verify-gate3.py` exits 0 with 2/3 mandatory checks FAIL and
  the CLI cannot be given subjects. Task 16's "require exit 0" for it is a guaranteed false GREEN;
  root must implement the §6.6 16.3-content assertion (and FR-06 the exit semantics).
- **BLOCKER (authority defect, MEASURED):** contract §6 has two cycles ({FR-07,FR-15},
  {FR-10,FR-14}). Without the §5.2 interface-freeze ruling, no writer lane can be declared
  `READY_WRITE` for FR-10/FR-14/FR-07/FR-15.
- **RISK:** `scripts/verify-workspace.sh` cannot pass from any Gate-3 worktree (branch != main;
  `src/gate3/**` treated as unauthorized). Never report it as a Gate-3 gate; use the §6.3 subset and
  classify the two environmental failures as environment, not regression.
- **RISK:** FR-08 acceptance "repeated runs have distinct attempts" is empirically false
  (`attempt_id` constant `'sandbox-linux'` across consecutive runs).
- **RISK:** the load-bearing digest inventory omits `tests/gate3/fixtures/catalog.json` and all of
  `docs/` (non-recursive `glob('*')`, 83 entries).
- **RISK (unlisted scope):** `src/gate3/attestation.py` (FR-06) and `src/gate3/discriminating.py`
  (FR-07/FR-15 via `receipt.py`) are in **no** FR Affected list but are on the critical path. Root
  must assign or reserve them.
- **RISK:** `tests/gate3/AGENTS.md` mandates preserving the historical B2 wrong-byte-with-real-wrong-
  digests regression as normative, while contract §5 classifies the B2 adversarial matrix `TEST_ONLY`
  and B2-as-parallel-authority `REJECT`. No lane may convert it into authority.
- **NOT_OBSERVED:** `python3 scripts/build-reference-pack.py --check` cannot be green in a lane
  worktree — `external/` absent, 132 failures.
- **NOT_OBSERVED:** the real `gh repo view` remote-privacy check; I neutralised it with a local
  non-network stub (no network was used anywhere in this lane), so its real result is unknown from a
  lane worktree.
- **NOT_OBSERVED:** any target-Mac runtime certification evidence (RT-01–RT-04 are a later epoch);
  no FR-08 digest-inventory verifier exists to run.
- FR→path expansion of descriptive contract phrases ("refinement schema/tests", "fixture
  generation/catalog", "related schemas") is `EDITORIAL_INFERENCE` from plan Tasks 2–15, not a
  verbatim contract enumeration; §4 counts are `MEASURED` from the base tree.

## 9. Handoff

| Item | Value |
| --- | --- |
| Memo path | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L12-collision-dag-verifier-mechanics.md` |
| Base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Changed paths | memo only (plus untracked `docs/gate3/` runner output, deliberately not added) |
| Contended paths | **29** |
| Contention-free paths | **34** (63 total) |
| Contended-path owners | FR-10 (11), FR-15 (10), FR-01 (7), FR-02/FR-06 (6), FR-11/FR-14 (5), FR-13 (4), FR-03/FR-04/FR-08/FR-09 (3), FR-05/FR-07/FR-12 (1) |
| Recommended max concurrent writers | **4** (7-wave dependency+conflict-optimal schedule) |
| Canonical contract blob | **MATCHES** — `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (git blob SHA-1); SHA-256 `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa`; size 9755 |
| Correct unittest invocation | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v` |
| Verdict | Static scheduling substrate complete; 2 blocking mechanics defects found |
| Blockers for the root | (1) `verify-gate3.py` false-GREEN exit semantics; (2) §6 two dependency cycles need a root interface-freeze ruling; (3) `verify-workspace.sh` is unusable as a Gate-3 gate |
| Next root actions | apply §7 reservations; publish interface-freeze note; use §6.6 as the Task 16 command set; write a Gate-3 placeholder/stale-reference/digest-inventory check before Task 17 |
