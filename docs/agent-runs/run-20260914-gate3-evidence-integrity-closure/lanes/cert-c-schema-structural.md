# Lane C — schema conformance, coverage, structural integrity

- Base SHA: 356c3a532f95bee0cdbffb2b3b121a36e23f6dfe
- Model limitation: this harness runs subagents on deepseek-v4-flash/high; the repository policy in AGENTS.md §21 asks for gpt-5.6-luna/medium, which this harness exposes no per-call override for. Authority governing this wave: the human's explicit instruction to run it.
- Lane role: CERTIFIER LANE C (read-only). Only repo write is this memo; all execution under `/tmp/certC/`.
- Plan under test: `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (7,940 lines, Tasks T01–T38 + Appendices A–D).
- Materialization: own materializer `/tmp/certC/materialize.py` (written after reading `/tmp/g3ev/rehearse.py` and `/tmp/g3ev/full_rehearsal.py`; not reused). Fresh tree from the frozen plan working tree. Execution order ascending with the plan's single recorded override R-15 (Task 31 before Task 30). Produced 27 source modules + `gate_guard.py`, 38 test modules, 12 schemas, fixtures, scripts. Python 3.14.7, `PYTHONPATH=src python3 -m unittest ...` only.

## Verdict: FAIL

The four headline questions largely hold — **M9 validates with 0 errors and the negative controls reject, A.13 really is 18 distinct tests, the document is structurally sound (fences/tables/JSON/placeholders clean), and the removed tail design is gone from live code** — but four claims are falsified by execution, so the plan is **not** internally consistent as certified:

1. **A.8 producer/schema vocabulary drift** — `MappingArtifact` accepts `method` tokens that the A.8 schema rejects. The plan's own comment claims this is closed ("M10: A.8 constrains method/... Enforcing them at the producer means a record cannot be emitted and only rejected later by a schema test"); that claim is **false**.
2. **Task 30 test-count mismatch** — claimed `OK (8 tests)`, the task block specifies **3**, with no split that explains it.
3. **A.6 projection is not JSON-serializable** — `EditPlanRevision.to_record()` embeds live `EditorialDecision` dataclass objects, so the "Appendix A.6 representation" cannot be persisted/round-tripped as the JSON document A.6 describes.
4. **`scripts/verify-gate3.py` has no specification** — named in the file map, in Task 30's `**Files:**` line, and in `git add`, but no fenced block anywhere in the plan defines it.

## M9 conformance verdict

Validator used: the plan's own `gate3.schema_subset.validate` (narrow stdlib subset), **cross-checked** by an independently written minimal validator (`/tmp/certC/m9_conformance.py::indep_validate`, implementing required/const/enum/type/properties/additionalProperties directly). Both agree on every case. Command and observed result (`PYTHONPATH=src python3 /tmp/certC/m9_conformance.py <tree>`):

| project | schema | plan validator | independent validator | JSON-serializable |
|---|---|---|---|---|
| `PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()` | A.2 | 0 errors | 0 errors | yes |
| `EditorialDecision(human).to_record()` | A.4 | 0 errors | 0 errors | yes |
| `EditorialDecision(SYNTHETIC_HUMAN, fixture_scope=...).to_record()` | A.4 | 0 errors | 0 errors | yes |
| `EditPlanRevision(fixture-scoped).to_record()` | A.6 | 0 errors | 0 errors | **NO** |
| `EditPlanRevision(REAL).to_record()` | A.6 | 0 errors | 0 errors | yes (empty `supersedes` branch) |
| `new_revision(...).to_record()` (`supersedes` branch) | A.6 | 0 errors | 0 errors | yes |

**A.6 defect (VERIFIED MATERIAL).** `json.dumps(plan.to_record())` raises
`TypeError: Object of type EditorialDecision is not JSON serializable` (`when serializing dict item 'ref_1'`, `when serializing dict item 'pinned_decisions'`).
Cause: `to_record()` emits `"pinned_decisions": dict(self.pinned_decisions)` — the values are the pinned `EditorialDecision` objects, not their `to_record()` projections. The plan validator cannot observe this because it never serializes. `digest` even uses `default=str`, i.e. the author was aware of serialization elsewhere. A JSON Schema's instance is by definition a JSON document, so the "REAL projection" for A.6 is **not materializable to disk** as emitted. It **does** pass the literal validation claim, so the M9 claim is not false — but it is defective.

**Negative controls — the claim is NOT vacuous.** 8/8 mutations rejected by both validators:

- A.2 drop required `record_id` → `["$: missing required 'record_id'"]`
- A.2 add unknown field `bogus` → `["$: additional property 'bogus' not admitted"]`
- A.2 `revision_resolution="RESOLVED"` → `["$.revision_resolution: expected const 'PENDING', got 'RESOLVED'"]`
- A.4 drop required `rationale` → `["$: missing required 'rationale'"]`
- A.4 add unknown field `bogus` → `["$: additional property 'bogus' not admitted"]`
- A.4 `principal_kind="model"` → `["$.principal_kind: 'model' not in enum ['human', 'SYNTHETIC_HUMAN']"]`
- A.6 drop required `digest` → `["$: missing required 'digest'"]`
- A.6 add unknown field `bogus` → `["$: additional property 'bogus' not admitted"]`

**A.2 PENDING-only enforcement — HOLDS.** `PreRevisionRecord("pr1", occurrence_ref="x", revision_resolution="RESOLVED").to_record()` raises
`ValueError: A.2 admits only PENDING pre-revision records; a resolved occurrence is a ResolvedInterval, not a prerevision record`.

**A.2 projection genuinely distinct from the resolved/A.1 projection — HOLDS.**
A.2 keys = `{interval, occurrence_ref, record_id, revision_resolution, source_revision_id, supersedes}` (all null interval/source_revision_id, per A.2).
`resolve_prerevision(...).to_candidate_fields()` = `{endpoint_semantics, evidence_assertion_refs, interval_id, source_revision_id}`; `isinstance(succ, PreRevisionRecord)` is `False`. Sets differ (overlap only `source_revision_id`). The subset is rejected by full A.1 with 16 missing-required errors, consistent with the documented "projected subset into the A.1 envelope" semantics (Task 15 admits the full interval claim).

**A.6 secondary observation (non-blocking).** A.6 declares `pinned_refinements`/`pinned_decisions` as bare `{"type":"object"}`, so schema validation cannot see their contents. Verified: A.6 **ACCEPTS** `pinned_decisions={"ref_1":"d1"}` (the exact F5 violation Task 22 rejects at runtime), `pinned_decisions={"ref_1":42}`, `pinned_refinements={"ref_1":"not-a-refinement"}`, and `pinned_refinements={}`. The F5/empty-pinning guards are runtime-only; the schema is vacuous for the load-bearing pinned content.

## A.1–A.12 coverage matrix

Command: `PYTHONPATH=src python3 /tmp/certC/coverage.py <tree>`. Every schema has a real producer; every nominal projection validates with **0 errors** (plan validator; the independent validator was used in the M9 subset above and agrees).

| schema | producer (plan task) | exists? | validates? | note |
|---|---|---|---|---|
| A.1 `ingress_candidate` | Task 15 `gate3.ingress.validate_candidate(...)["record"]` | yes | YES (0 err) | |
| A.2 `prerevision` | Task 13 `PreRevisionRecord.to_record()` | yes | YES (0 err) | PENDING-only enforced |
| A.3 `refinement` | Task 17 `gate3.refinement.refine(...)` | yes | YES (0 err) | |
| A.4 `editorial_decision` | Task 20 `EditorialDecision.to_record()` | yes | YES (0 err) | human + SYNTHETIC_HUMAN |
| A.5 `presentation_manifest` | Task 21 `build_presentation_manifest(...)` | yes | YES (0 err) | |
| A.6 `edit_plan_revision` | Task 22 `EditPlanRevision.to_record()` | yes | YES (0 err) | **not JSON-serializable** |
| A.7 `timeline_placement` | Task 23 `TimelinePlacement.to_record()` | yes | YES (0 err) | |
| A.8 `mapping_artifact` | Task 12 `MappingArtifact.to_record()` | yes | YES (0 err) nominal | **method-token drift** |
| A.9 `qc_report` | Task 24 `QCReport.to_record()` | yes | YES (0 err) | technical PASS gated by attestation |
| A.10 `verifier_attestation` | Task 30 `run_verification(...)["attestation"]` (= `build_verifier_attestation_from_re_derivation`) | yes | YES (0 err) | produced from real generated container bytes |
| A.11 `fixture_attestation` | Task 19 `build_fixture_attestation(...)` | yes | YES (0 err) | |
| A.12 `run_manifest` | Task 38 `build_run_manifest(...)` | yes | YES (0 err) | |

**A.8 producer/schema drift (VERIFIED MATERIAL).** Plan lines 1601–1602 (`mapping.py` block) define
`METHOD_TOKENS = ("exact","affine","piecewise","frame_list","quantized","identity","unverified")` and the plan comment calls these "A.8's admitted `method` vocabulary". A.8 `method` enum (plan line ~7270) is only `["identity","affine","frame_list","piecewise"]`. `exact`/`quantized`/`unverified` belong to A.8's **`exactness`** enum (plan line 7275), which `to_record()` never emits. Observed against real objects:

```
producer ACCEPTS method='exact'      -> A.8 validate: NO ["$.method: 'exact' not in enum ['identity', 'affine', 'frame_list', 'piecewise']"]
producer ACCEPTS method='quantized'  -> A.8 validate: NO ["$.method: 'quantized' not in enum [...]"]
producer ACCEPTS method='unverified' -> A.8 validate: NO ["$.method: 'unverified' not in enum [...]"]
producer ACCEPTS method='identity'   -> A.8 validate: YES
```

A real `MappingArtifact(method="unverified")` is constructible and emits a record its own normative schema rejects — falsifying the plan's stated M10 closure. No plan test constructs those tokens, so A.13 cannot catch it; A.13's closed-world token test admits them via `G3_LOCAL_TOKENS` (plan line 7454 even mislabels them "A.8 mapping form / method").

**Wrong task/line references.** (a) Task 29 `**Files:**` creates `src/gate3/gate_guard.py` (plan line 4802) and it materializes, but §1's source table (plan lines 67–97) lists only **27** modules and omits `gate_guard.py` (tree has 28). (b) `scripts/verify-gate3.py` is named at plan lines 119, 4958 and staged at 5184, but **no fenced block in the plan defines its contents**; it cannot be materialized and is absent from every rehearsal tree.

## A.13 count

- Claimed: 18 distinct runnable test methods covering 8 schemas.
- **Actual: 18** distinct `def test_` names in the Appendix A.13 module (extracted independently at plan lines 7390–7664); **0 duplicates**. Matches.
- Real-runtime vs fixture: `test_representative_RUNTIME_records_conform_to_their_schemas` constructs **real runtime objects** (`validate_candidate`, `refine`, `MappingArtifact`, `TimelinePlacement`, `QCReport`, `PreRevisionRecord.to_record`, `EditorialDecision.to_record`, `EditPlanRevision.to_record`) and validates their actual projections against the 8 named schema files — **not** hand-written stand-in records. Remaining 17 tests check schema structure/vocabulary. Verified by execution: `Ran 18 tests ... OK`.

## Structural

**none.** Commands `python3 /tmp/certC/structural.py` and the rigorous re-check (`/tmp/certC`, inline). Observed:

- Fences: 266 fence lines → 133 complete blocks; 0 malformed info strings/indents, **0 glued** (no line with >1 ```), **0 unterminated** (even parity, none left open at EOF). Languages: 76 python, 40 bash, 13 json, 4 bare.
- Tables: 9 tables; 0 malformed (every header/separator/row cell count consistent); 0 orphaned table-shaped rows — 123 `|`-leading lines outside fences, **all** belong to one of the 9 tables. (Two prose lines containing inline code-span `|` are not table rows.)
- JSON blocks: 13/13 parse.
- Python blocks: all 69 path-headered standalone blocks compile; 0 SyntaxError. (The remaining 7 python blocks are non-standalone by design: the §2 interface-contract signature sketches and Task 6's indented class-body insertion fragment.)
- Placeholders: no real `TODO`/`TBD`/`FIXME` in normative content. The only 9 matches are self-referential: plan line 6909 ("No `TBD`/`TODO`/`FIXME`"), line 7530 (the A.13 test source `for bad in ("TBD","TODO","FIXME")`), line 7733 (Appendix B scan-result row).

## Task test-count mismatches

Method: claimed value from each task's `Expected: PASS — OK (N tests...)`; actual = distinct `def test_` names in that task's own fenced test blocks (including labelled extra segments), cross-checked against runtime `Ran N tests`.

| task | claimed | actual | explained-by-split? |
|---|---|---|---|
| **Task 30** | **8** | **3** | **NO** |

- Task 30 (plan lines 4956–5184): Step 1 specifies `tests/gate3/test_verify.py` with exactly 3 methods (`test_verifier_entry_point_is_distinct_from_producer`, `test_verifier_writes_a_report_with_checks`, `test_verifier_reports_not_observed_rather_than_guessing`). Step 4 claims `OK (8 tests: the three entry-point/report cases, the four re-derivation, disagreement, entry-point-distinctness and NOT_OBSERVED cases, and the A.10 conformance case)`. No other block in the plan adds tests to `test_verify.py`. Execution: `Ran 3 tests ... OK`.
- **No other mismatch.** Every task with a count claim matches its block exactly (runtime-verified: 231 tests across 38 modules, all green once the tree is a real git repo — see below). Task 6 is `7` only because a **labelled second segment** ("The Task 6 test gains the deviation case, and every existing unpack is updated to the 4-tuple:", plan line 948) adds 2 methods to the 5 in Step 1. That is the split case flagged in the brief, and it is **not** a defect: `Ran 7 tests ... OK`.
- Task 26's count is phrased differently ("all **18** Appendix A.13 cases green", plan line 4387) and matches A.13's 18.

## Stale-reference scan

Normative region = lines 1–7779 (Appendix D begins at line 7780; excluded as intentional history).

- `_tail_is_validated` (removed helper): **0 occurrences**.
- `TAIL_DERIVATIONS`: **0 occurrences**.
- `tail: dict` / `tail: dict | None` parameter declaration: **0 occurrences**.
- `container_source_digest=` keyword: **0 occurrences**.
- `tail=` (removed `refine()` parameter): **exactly 1 occurrence — line 2670**:
  `self._refine((0, 63), attempt_id="attOld", tail={`
  This is **not** a stale call site and **not** an instruction to implement the removed design. It is the deliberate negative-control test `test_a_caller_created_tail_dict_has_no_authority_at_all`, whose comment at lines 2668–2669 reads "M4: the parameter is GONE. The old-style shape must fail loudly rather than bind", and whose body asserts `with self.assertRaises(TypeError)`. Verified by execution (`tests.gate3.test_refinement`, `Ran 18 tests ... OK`). Net: no live tail-authority channel survives; the lifecycle claim "0 live tail= call sites" is true in the sense that matters (no call site that would bind), with the one guarded reference documented here.
- Historical-only mentions, not live references: `build_verifier_attestation(` at line 3152 (Task 19 design note: "An earlier draft offered ... (F6)"); `record_wall_clock`/`record_peak_disk_mib` at line 7730 (Appendix B: "are no longer referenced"); `agreement=` at lines 3008/3152/3188/3970 (negative-control tests, a design note, and the verifier's own internal `agreement = "AGREE" if ...` assignment at 5076). `g3_pass_requires`: 0 occurrences.
- **No task instructs implementers to perform the removed thing.** Task 17's block explicitly documents the removal ("A caller-created tail dict therefore has no authority", lines 2755–2765, 2822–2823) and builds the replacement `recompute_tail()` path.

## Blockers (VERIFIED BLOCKING / VERIFIED MATERIAL)

**VERIFIED BLOCKING: none.**

**VERIFIED MATERIAL:**
1. **A.8 producer admits schema-invalid `method` tokens** (`exact`, `quantized`, `unverified`). Falsifies the plan's stated M10 producer-side enforcement; a real object emits a record A.8 rejects. Evidence: `coverage.py` output above; plan lines 1601–1602 vs A.8 `method` enum.
2. **Task 30's `OK (8 tests)` is unsatisfiable from its own block** (3 specified, 3 run). Plan lines 4963–4990 vs 5178.
3. **A.6 `to_record()` is not JSON-serializable** (`TypeError: Object of type EditorialDecision is not JSON serializable` at `pinned_decisions`). Plan lines 3645–3648.
4. **`scripts/verify-gate3.py` is a declared deliverable with no specification** — plan lines 119, 4958, 5184; no fenced block anywhere.

## Non-blocking observations

1. A.6's `pinned_refinements`/`pinned_decisions` are unconstrained `{"type":"object"}`; A.6 accepts the F5-violating `{"ref_1":"d1"}`, `{"ref_1":42}`, and `{}` pinning. The load-bearing guard is runtime-only, so "validates against A.6" is near-vacuous for exactly the content M9/Task 22 care about. Plan lines 7216–7217 and A.13 tests 7395–7412.
2. §1's source table lists 27 modules and omits `src/gate3/gate_guard.py`, which Task 29 creates (plan lines 4802, 4881). Internal file-map inconsistency.
3. The plan validator `gate3.schema_subset.validate` does not implement `minItems` (used by A.8 `parents`), so A.13's "all twelve validate" plus the runtime conformance test cannot observe a zero-parent A.8 record in the schema layer. Not exercised by any current producer.
4. Materialization environment note (not a plan defect): `tests/gate3/test_contract_compat` fails `test_generated_media_is_ignored_and_not_committed` (`git check-ignore` rc=128) in a non-git disposable tree; after `git init` + `.gitignore` it is green. All 38 modules / 231 tests pass in the git-initialized tree.

## NOT_OBSERVED

- No per-call model override surface exists in this harness (AGENTS.md §21 Luna Medium policy), so effective child model could not be verified as policy-compliant — recorded as the stated limitation, not a plan finding.
- Real-archive execution, provider/model calls, network egress, and real-media rendering were out of scope and are **NOT_OBSERVED**; all findings above are from synthetic bytes and local execution only.
- `docs/gate3/implementation-receipt.md` and `docs/gate3/run-manifest.json` are runtime outputs of Task 37/38 scripts; not produced during this lane (no full Task 38 runner execution), so their content is **NOT_OBSERVED** (production path code is present and Task 37/38 tests pass).
