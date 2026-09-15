# Certifier C — INTEGRATION / COMPLETENESS (sealed, independent, fresh)

**Verdict: `BLOCKERS`** — one blocker (see §11). Everything else reconciles.

| Field | Value |
| --- | --- |
| Frozen SHA verified | `d36765212ecb34e0aa7565998b47969a2253d67e` (`git rev-parse HEAD` == exact string) |
| Branch / worktree | `cert3/C` @ `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-cert/C` |
| Epoch branch point | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| `merge-base(HEAD, 96b1ba4)` | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |
| Commits since branch point | 75 |
| Scope of epoch diff | only `src/gate3/**`, `tests/gate3/**`, `schemas/gate3/**`, `scripts/**`, `docs/agent-runs/**` |

## 0. Sealing statement

I did not read any file under `docs/agent-runs/` and did not read any
`docs/gates/gate3/*FREEZE*.md` artifact, with **one** exception that the task explicitly directed:
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py`
(task item 10 orders me to read its diff against the branch point and to run probes against it). I
read only that file (diff + the `check_scope` / `check_properties` / `main` bodies needed to run it).
I read no lane memo, no ledger, no prior certification memo, no freeze artifact. I permitted myself
`git diff --name-status` / `--name-only` *path listings* under `docs/agent-runs/` because the task
requires me to confirm scope; path names are not file contents.

No production file and no candidate test was modified. All probes ran under `/tmp`
(`/tmp/certC/**`). The mandated runner and receipt CLI were run once, in the worktree, as item 8
requires; their outputs land in the untracked `docs/gate3/**` evidence directory.

---

## 1. Test discovery completeness — three independent numbers

```console
$ ls tests/gate3/test_*.py | wc -l
95
$ python3 - <<'PY'   # count of `def test_` methods across the 95 modules
... re.findall(r'^\s*def (test_[A-Za-z0-9_]+)', src, re.M)
PY
sum def test_ = 870
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
----------------------------------------------------------------------
Ran 870 tests in 5.769s

OK (skipped=1, expected failures=2)
```

**Reconciliation: 95 modules = 95; 870 `def test_` = 870 enumerated = 870 executed.** No difference
to explain. Verified three ways, not by trusting one command:

1. `unittest.TestLoader().discover('tests/gate3', pattern='test_*.py')` → **870 leaf tests, 870
   unique ids, 0 duplicate ids, 95 distinct contributing modules**.
2. Per-module: **no module contributes zero tests** (`modules with ZERO executed tests: []`).
3. The authoritative runner executed **95 modules, 95 passed, `failures: []`, exit 0** (all 95
   `test_*.py` stems — `mods=sorted(p.stem for p in (ROOT/'tests/gate3').glob('test_*.py'))`).

`tests/gate3/protocol_fixtures.py` is a shared helper (no `test_` prefix) and is correctly **not**
collected as a module — it holds 0 `def test_`.

**Documented skips / expected failures (all accounted for; none hides a required behaviour):**

| Kind | Count | Identity | Determination |
| --- | --- | --- | --- |
| `skipped` | 1 | `test_suite_budget.T.test_persisted_evidence_if_present` — `skipTest('authoritative runner not executed in this workspace')` | **Conditional**, not permanent: it skips only when `docs/gate3/evidence/lease-evidence.json` is absent (`test_suite_budget.py:7-8`). After the mandated runner persisted that file I re-ran the module: `Ran 3 tests ... OK` (no skip) — the assertions execute. Not unreachable. |
| `expected failures` | 2 | `test_gen2_r7_integration_seams.py:556` (MINOR-1: decode-order `pts_ticks`) and `:705` (MINOR-3: `importlib`-mediated forbidden-gate import not detected) | Pre-existing at the branch point (base has the same two `@unittest.expectedFailure`, at base lines 418/567). Design §26 declares them **out of scope**. Both bodies still execute and still assert; an XPASS forces marker removal. Not introduced by this epoch, not concealment. |
| `FAIL` / `ERROR` / `unexpected success` | 0 / 0 / 0 | — | — |

**No module and no method is unreachable.**

> Methodology note (recorded for honesty): my first pass counted module names by scanning the
> verbose log and reported 871 for `test_fr11_plan_chain`, because module names also appear inside
> printed docstrings. Re-deriving by AST/loader gave 870, matching `def` count and `Ran 870` exactly.
> The discrepancy was an artifact of my own counting, not of the candidate.

---

## 2. No assertion loss on the tests the epoch modified

Counts are `assert` tokens and `assert*` call sites, computed from `git show <base>:<file>` vs the
worktree file (`git diff 96b1ba4 d367652 -- tests/gate3`). **Every modified file's `assert` token
count is greater than or equal to the base. There is no decrease anywhere.**

| st | file | asserts base → head | `assert*` calls base → head |
| --- | --- | --- | --- |
| M | `test_editorial.py` | 0 → 0 | 2 → 3 |
| M | `test_fr09_resource_recovery.py` | 1 → 1 | 37 → 37 |
| M | `test_fr10_appendix_a_conformance.py` | 13 → 13 | 74 → 74 |
| M | `test_fr11_plan_chain.py` | 8 → 9 | 40 → 42 |
| M | `test_fr12_match_comparability.py` | 21 → 21 | 26 → 27 |
| M | `test_fr13_no_overlap_invariant.py` | 3 → 4 | 12 → 12 |
| M | `test_fr14_technical_qc_coverage.py` | 2 → 4 | 37 → 38 |
| M | `test_fr15_full_chain.py` | 2 → 3 | 67 → 69 |
| M | `test_fx01_absent_typed_fields.py` | 1 → 1 | 15 → 15 |
| M | `test_fx01_receipt_binding.py` | 3 → 3 | 6 → 6 |
| M | `test_fx02_authoritative_binding.py` | 1 → 2 | 15 → 15 |
| M | `test_fx05_policy_decision_authority.py` | 1 → 4 | 9 → 17 |
| M | `test_fx06_principal_authority.py` | 2 → 3 | 11 → 11 |
| M | `test_fx_fr07_manifest_completeness.py` | 2 → 4 | 13 → 28 |
| M | `test_gen2_r2_evidence_qc_identity.py` | 1 → 2 | 49 → 51 |
| M | `test_gen2_r3_receipt_run_integrity.py` | 0 → 5 | 7 → 20 |
| M | `test_gen2_r4_tail_schema_conformance.py` | 2 → 3 | 56 → 56 |
| M | `test_gen2_r5_relation_mapping_authority.py` | 44 → 44 | 37 → 37 |
| M | `test_gen2_r6_plan_chain_provenance.py` | 1 → 4 | 43 → 46 |
| M | `test_gen2_r7_integration_seams.py` | 9 → 13 | 56 → 71 |
| M | `test_m3_end_to_end.py` | 0 → 0 | 2 → 2 |
| M | `test_plan.py` | 1 → 2 | 1 → 1 |
| M | `test_receipt.py` | 2 → 2 | 2 → 2 |
| M | `test_schemas.py` | 7 → 7 | 30 → 30 |
| | **TOTAL (modified files)** | **127 → 154** | — |

**Every decrease: none.** I hand-read the diffs of the three files where the token count is flat but
the file changed (`test_editorial.py`, `test_m3_end_to_end.py`, `test_receipt.py`) plus `test_plan.py`:

* `test_editorial.py` — one **new** test added (`test_bare_human_principal_has_no_authority_evidence`);
  the surviving `test_human` assertion is byte-identical.
* `test_m3_end_to_end.py` — the single unchanged assertion is preserved; the only edit adds
  `pinned_evidence_digests={...}` to the fixture construction (a fixture correction required by the
  new `(refinement_id, evidence_digest)` pin).
* `test_plan.py` / `test_receipt.py` — assertions unchanged; fixture values corrected
  (`passed=1` → `passed=len(_EXECUTED_MODULES)`, and an honest attempt-bound collection is now
  persisted). Making a fixture honest is the opposite of weakening it.

No assertion was deleted, weakened, loosened, inverted, or made unreachable by a new guard.

---

## 3. Vacuity / over-determination findings

### 3.1 Scan results

```console
$ grep -rn "skipTest|unittest.skip|expectedFailure|xfail|@skip" tests/gate3/ --include=*.py
test_gen2_r7_integration_seams.py:556:    @unittest.expectedFailure
test_gen2_r7_integration_seams.py:705:    @unittest.expectedFailure
test_gen3_t8_both_domains.py:4:   (docstring: records that the PRIOR skipTest was removed)
test_gen3_t8_both_domains.py:17:  (docstring: "No early return, no skipTest, no xfail ...")
test_suite_budget.py:8:  if not p.exists():self.skipTest('authoritative runner not executed in this workspace')
$ grep -rn "assertTrue(True)|assertIsNotNone(None)|assertIn(x,(A,B))" ...
tests/gate3/test_authority_traversal.py:80, test_gen3_attack_origins.py:26,78, test_gen3_export_authority.py:118
$ grep -rn "return$" tests/gate3/test_*.py
tests/gate3/test_fr02_presentation_ordinal.py:279,300 ; tests/gate3/test_gen3_attack_temporal.py:88
```

| # | Hit | Location | Verdict |
| --- | --- | --- | --- |
| V1 | `assertIn(p.export_plan_structurally_valid, (True, False))` — **always-passing** | `tests/gate3/test_gen3_export_authority.py:118` | **VACUOUS ASSERTION, not load-bearing.** The only reachable values are `True`/`False`, so it cannot fail. I probed the property directly: `PROBE1 export_plan_structurally_valid = True` for a `SYNTHETIC_FIXTURE`-scope plan — i.e. the test's own name (`..._is_not_structurally_valid_if_scope_is_fixture`) asserts a claim that is **false in reality**, and the tautology hides it. The behaviour the name claims is **not required** (spec §20.3 explicitly permits `export_plan_structurally_valid == true` with `export_eligible == false`), so nothing required is concealed; the name is a misnomer inherited from the plan's Step-1 block. Recommendation: assert the real value (`assertTrue(...)`), or rename. |
| V2 | Unconditional-early-return shape: `if not is_binding_eligible(r): return` | `tests/gate3/test_fr02_presentation_ordinal.py:220-221` | **Silent-pass path, taken.** Probe: `binding_eligible: False`, `blocked: SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION` → the branch is taken, so the following `assertNotEqual(r.get("start_ticks"), 5)` never runs and the refusal **reason is never verified**; any unrelated deterministic refusal would also satisfy the test. File is **not modified by this epoch** (pre-existing frozen test); reported as an observation, not an epoch blocker. |
| V3 | Conditional early return ("generator-incapacity guard") | `tests/gate3/test_gen3_attack_temporal.py:88` | **NOT taken in this environment.** Probe: `has_b_frames = 0`, `pts_equals_dts = True` → the guard condition is false, so `is_binding_eligible(...)` **is** asserted. Not vacuous here; the residual risk is a silent pass if the generator ever changes. |
| V4 | `assertIn(reason, (R_CYCLE, R_DEPTH_EXCEEDED))` | `test_authority_traversal.py:80`, `test_gen3_attack_origins.py:78` | **Legitimate disjunction, not over-determination.** At a 2-cycle with bound 2 either bound-violation may legitimately fire first; both are refusals and neither is "always true". |
| V5 | `assertIn(out.refusal.reason, (R_NOT_PRESENT, R_KIND_NOT_ADMITTED))` | `test_gen3_attack_origins.py:26` | Legitimate: spec §28 N1's Expected column names exactly this pair. |
| V6 | Bare `assertTrue(errs)` on an error list — 22 sites | `test_gen3_attack_run.py:63,74,80,88,94,103,110,117,123,131`; `test_gen3_receipt_derivation.py:18,25,32,39,47`; `test_gen3_run_evidence.py:73,79,84,91,96,102,108` | **BLOCKER — over-determined negative controls.** See §3.2/§3.3. |

### 3.2 Over-determination proof (item 3's required demonstration)

**N34 / N35 / N42** (`test_gen3_attack_run.py:55-63, 114-117`) call
`suite_completeness_errors(..., module_execution=None, ...)`. Neutralising the attacked field does
not change the outcome — the controls refuse for a *different* reason than the one they name:

```console
$ python3 /tmp/certC/probe_overdetermination.py
### N34/N35/N42 path: suite_completeness_errors(..., module_execution=None) ###
N34: passed=100000 manifest_tests_passed=100000 -> ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
N35: passed=2 manifest_tests_passed=(2) -> ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
N42: passed=99 manifest_tests_passed=99 -> ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']

### over-determination proof: NEUTRALISE the attacked field (make aggregate agree), control still refuses ###
N35-neutralised suite_completeness_errors(module_execution=None): ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
N42-neutralised suite_completeness_errors(module_execution=None): ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
```

The refusal is `MODULE_EXECUTION_EVIDENCE_ABSENT` (receipt.py:136 early return), **never** the
`PASS_COUNT_NOT_ATTRIBUTABLE` reason §28's N42 row names. N42 therefore exercises nothing about
aggregate/derived disagreement. (The intended path *does* work — with a real collection I get
`['SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:1!=2']` — but no permanent regression
asserts it.)

**N36** (`test_gen3_attack_run.py:67-74`) builds its out-of-inventory record with
`"record_digest": "0"*64`. Neutralising inventory membership still refuses:

```console
### N36 over-determination: the extra record also carries record_digest='0'*64 ###
attack as written (not in inventory): ['MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:not_in_inventory', 'MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:not_in_inventory', 'MODULE_EXECUTION_MODULES_EXECUTED_NOT_ATTRIBUTABLE:2!=3', 'SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:2!=3']
NEUTRALISED (module IS in inventory): ['MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:not_in_inventory', 'MODULE_EXECUTION_MODULES_EXECUTED_NOT_ATTRIBUTABLE:2!=3', 'SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:2!=3']
```

### 3.3 Mutation matrix — full 870-test corpus, in an isolated scratch copy (`/tmp/certC/mutant`)

This is the decisive evidence: each mutant deletes one production fail-closed check; the **entire**
candidate corpus is then re-run.

| Mutant (scratch copy only) | Corpus result | Control that should have caught it |
| --- | --- | --- |
| **M2** delete `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY` emission (`runmanifest.py:257-258`) | `Ran 870 tests ... OK (expected failures=2)` | N36 — **did not fail** |
| **M3** delete duplicate-module detection (`runmanifest.py:245-246`) | `Ran 870 tests ... OK (expected failures=2)` | N37 — **did not fail** |
| **M4** delete record-level `record_digest` check (`runmanifest.py:249-250`) | `Ran 870 tests ... OK (expected failures=2)` | N40 — **did not fail** |
| **M5** delete collection `evidence_digest` check (`runmanifest.py:236-237`) | `FAILED (failures=1)` on N41 | N41 — **caught** (this one is protected) |
| **M1** delete `receipt.py:146-147` caller-vs-derived pass-count cross-check | all targeted controls stayed `ok` | compensated by receipt.py:177-179 and runmanifest.py:269 (defence in depth — not a defect) |

Verbatim M2/M4 output:

```console
===== FULL CORPUS under mutant M2 =====
Ran 870 tests in 5.761s

OK (expected failures=2)
===== FULL CORPUS under mutant M4 =====
Ran 870 tests in 5.708s

OK (expected failures=2)
```

Corroborating token census: `PASS_COUNT_NOT_ATTRIBUTABLE`, `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY`,
`MODULE_EXECUTION_DUPLICATE_RECORD`, `MODULE_EXECUTION_RECORD_DIGEST_MISMATCH`,
`MODULE_EXECUTION_RECORD_MISSING`, `MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH` and
`CANDIDATE_REVISION_IDENTITY_UNBOUND` each occur **0 times** anywhere in `tests/gate3/**`.

Note: `AUTHORITY_*` reasons are asserted by **imported constant symbol** (`out.reason ==
R_ORIGIN_NOT_PRESENT`), not by literal string — those controls *are* specific. The token census above
therefore only indicts the run/receipt axis.

---

## 4. Producer → consumer chain

Traced by reading producers/consumers and confirmed by the green P14 chain
(`test_gen3_full_chain.py`) and the shipped-CLI end-to-end run (§8).

| # | Hop | Producer (file:symbol) | Schema | Consumer (file:symbol) | Agreement |
| --- | --- | --- | --- | --- | --- |
| 1 | source bytes → measurement | `fixturegen.build_mp4` / `container.parse_iso_bmff_timing` | — | `refinement.refine` | ok: `source_bytes_sha256`, `stream_index`, `pts_ticks`, `media_timescale`, `nb_frames`, `duration_ts` |
| 2 | measurement → refinement | `refinement.refine` (emits `evidence_digest`, `refinement.py:508`) | `schemas/gate3/refinement.json` (`evidence_digest` **declared**) | `authority.assert_evidence_digest`, `plan.EditPlanRevision.__post_init__` | ok |
| 3 | refinement → decision | `editorial.EditorialDecision.to_record` | `editorial_decision.json` (unchanged) | `plan` pinning, `principal_authority_evidence` boundary | ok |
| 4 | decision+refinement → plan | `plan.EditPlanRevision.to_record:166` (emits `export_plan_structurally_valid`, `pinned_evidence_digests`) | `edit_plan_revision.json` (both **declared**) | `plan.__post_init__:101` recomputes/compares pin | ok |
| 5 | plan → placement | `plan`/`placement.validate_placement_set` | `timeline_placement.json` (unchanged) | `render_adapter` | ok |
| 6 | plan → render | `render_adapter.SyntheticRenderAdapter.render` | — | `mapping` / reverse mapping | ok |
| 7 | render → mapping | `mapping.MappingArtifact` (`digest` **is** the mapping `evidence_digest`, spec §22) | `mapping_artifact.json` (unchanged, all provenance fields already declared) | `relations.determine_relations` → `authority.resolve_origin(ORIGIN_MAPPING_ARTIFACT)` | ok |
| 8 | mapping → reverse mapping | `relations` emit `{"mapping_artifact_ref","mapping_id","evidence_digest"}` (`relations.py:170`) | **no relation schema exists** (spec §22 keeps all other schemas unchanged) | `test_gen3_mapping_authority.test_artifact_emits_an_unambiguous_reference` | ok (schema-less record; see observation O4) |
| 9 | refinement → verifier | `verify.run_verification` (emits `att["evidence_digest"]`, `verify.py:135`; observations carry `observed_evidence_ref`, `verify.py:61`) | `verifier_attestation.json` (**both declared**) | `qc.py:72-73` reads `observed_evidence_ref`; `authority.assert_evidence_digest` | ok |
| 10 | verifier → technical QC | `qc.QCReport` (status is a **derived** read-time projection) | `qc_report.json` (unchanged) | `receipt.build_receipt` | ok |
| 11 | QC → run evidence | `runmanifest.build_module_execution_records` (emits `run_id/attempt_id/idempotency_key/candidate_revision/records[]/evidence_digest`) | `module_execution_records.json` (**new**) | `receipt.suite_completeness_errors` → `runmanifest.module_execution_errors` | ok; see observation O2 |
| 12 | run evidence → manifest | `runmanifest.build_run_manifest` (`tool_runtime_observations` now **derived**) | `run_manifest.json` (unchanged) | `receipt.manifest_identity_errors`, `manifest_inventory_errors`, `expected_module_inventory` | ok |
| 13 | manifest → receipt | `scripts/make-gate3-receipt.py` (reads `manifest.attempt_id` at `:34`; passes `module_execution_path` at `:52`) | — | `receipt.build_receipt` | ok — verified live, §8 |

**Producer/consumer disagreements: none found on field names or types.** All three new/changed
fields are declared where emitted and read. Observations O2/O4 in §5 are representational deviations
from spec prose, not disagreements between producer and consumer.

---

## 5. Schema / producer / consumer agreement

Every file under `schemas/gate3/` checked; `required` and `additionalProperties` compared to the
branch point field by field.

| Schema | `required` base→head | `additionalProperties` base→head | Epoch change | Verdict |
| --- | --- | --- | --- | --- |
| `refinement.json` | identical (16 keys) | `False` → `False` | `+ evidence_digest` (optional) | **not weakened** — matches §22 exactly |
| `verifier_attestation.json` | identical (13 keys) | `False` → `False` | `+ evidence_digest`; observation **items** `{"type":"object"}` → `{"type":"object","properties":{"observed_evidence_ref":…}}` | **not weakened** — item level was already fully permissive (no `additionalProperties:false` inside), so this is properties-only additive |
| `edit_plan_revision.json` | identical (8 keys) | `False` → `False` | `+ export_plan_structurally_valid`, `+ pinned_evidence_digests` | **not weakened** |
| `mapping_artifact.json` | identical | `False` → `False` | none | **unchanged** (existing `digest` is reused as the evidence digest, §22) |
| `run_manifest.json` | identical | `False` → `False` | none | **unchanged** |
| `module_execution_records.json` | new file (`required`: run_id, attempt_id, idempotency_key, candidate_revision, records, evidence_digest; per-record required: module, phase, executed, returncode, outcome, stdout_sha256, stderr_sha256, record_digest) | `false` (top and per-record) | **added** | new artifact, not a `required` *growth* on an existing schema (M-8 respected) |
| `editorial_decision.json`, `fixture_attestation.json`, `ingress_candidate.json`, `prerevision.json`, `presentation_manifest.json`, `qc_report.json`, `timeline_placement.json` | identical | identical | none | **unchanged** |

Producer/consumer spot-checks: `refine` emits `evidence_digest` → declared in `refinement.json`;
`verify` emits `evidence_digest` + `observed_evidence_ref` → both declared; `plan.to_record` emits
`export_plan_structurally_valid` + `pinned_evidence_digests` → both declared; the collection producer
emits exactly the declared record keys (no extras, so `additionalProperties:false` holds).

**Observations (non-blocking, representational):**

* **O2 — `spec §17.2(3)` prose vs shipped record shape.** §17.2(3) says "Each record carries
  `attempt_id` and its own `record_digest` over `(attempt_id, module, …)`", and §17.2(2) lists
  `stderr_summary` (bounded). The shipped record **omits both fields** and instead binds
  `attempt_id` *into* the digest preimage (`runmanifest.record_digest(attempt_id=…, record=…)`).
  Behaviour is preserved — a record produced under another attempt fails
  `MODULE_EXECUTION_RECORD_DIGEST_MISMATCH`, and the collection-level `attempt_id` is bound to the
  manifest (`MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`) — but note that per §17.2(3)'s
  literal wording a record *carrying* `attempt_id` would violate the schema's
  `additionalProperties: false`. Producer/consumer agree with each other and with the schema; only
  the spec prose is unrepresented.
* **O4 — relation record has no schema.** `relations.py:170` emits a mapping-evidence identity in a
  relation record that no `schemas/gate3/*` file describes. Spec §22 keeps all other schemas
  unchanged and no relation schema exists at the branch point, so this is inherited, not introduced.
* **O5 — `real_authority_eligible` naming residue.** `editorial.EditorialDecision.real_authority_eligible`
  still returns `True` for a bare `('human', 'e', None)` literal (and `test_editorial.test_human`
  asserts exactly that), and `EditPlanRevision.real_authority_eligible` returns `plan_scope=="REAL"`.
  The owner naming ruling (§20.3) fixed `export_eligible` vs `export_plan_structurally_valid`, and
  the authority-bearing `EditPlanRevision.export_eligible` correctly fails closed via the
  `principal_authority_evidence` capability boundary (`plan.py:150-160`), which returns `None` by
  construction. So no authority is conferred — but an identifier reading "real authority eligible"
  still evaluates `True` from a caller struct literal. Naming hazard only; recorded, not a violation
  of §20.3's required pair.

---

## 6. Branch / base correctness

```console
$ git rev-parse HEAD
d36765212ecb34e0aa7565998b47969a2253d67e
$ git merge-base HEAD 96b1ba41f52e34fd4c7b6bdafce895cb4703960a
96b1ba41f52e34fd4c7b6bdafce895cb4703960a
$ git log --oneline 96b1ba4 -1
96b1ba4 gen2: final A/B/C union adjudication -- BLOCKED (3 root-confirmed blockers, shared root cause)
$ git rev-list --count 1ac03aa..96b1ba4
21
$ ls -d src/gate3_challenger_b tests/gate3_challenger_b
ls: src/gate3_challenger_b: No such file or directory
ls: tests/gate3_challenger_b: No such file or directory
$ git ls-files | grep -i challenger_b
(empty)
```

* Branch point is **exactly `96b1ba4`** — it is the merge base of HEAD and the frozen base, and the
  epoch's 75 commits sit on top of it.
* **No challenger namespace exists** (`src/gate3_challenger_b/`, `tests/gate3_challenger_b/`: absent
  from the worktree and from the index).
* Stale selected-candidate branch `experiment/gate3-selected-candidate-v1` (`1ac03aa`, 21 commits
  behind `96b1ba4`) was **not** the base: HEAD's merge base with the frozen base is `96b1ba4`, and
  the epoch diff is computed against `96b1ba4`. `1ac03aa` is only an unrelated deep ancestor.
* **No scope expansion.** Full unfiltered `git diff --name-status 96b1ba4 d367652` restricted to
  paths outside `src/gate3/`, `tests/gate3/`, `schemas/gate3/`, `scripts/`, `docs/agent-runs/`
  returns **empty**. `docs/gates/gate3/**` is **untouched** (empty diff), and the only
  `docs/agent-runs/**` non-epoch path is the one declared static-checker file in §10.

---

## 7. Canonical contract, T-rules, evidence classes

```console
$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse 96b1ba4:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git diff 96b1ba4 d367652 -- docs/architecture/CANONICAL_CONTRACTS.md docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md
(empty)
```

* Canonical contract blob is `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` at HEAD, at the branch
  point, and on disk — **unchanged**, and the epoch touched nothing under `docs/architecture/`.
* **T1–T11 text unmodified**: no path containing the T-rule sources was changed (§6 scope listing:
  `docs/` outside `docs/agent-runs/` is untouched), so every T1–T11 source — including
  `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` and
  `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` — is byte-identical.
* **Five evidence classes unmodified**:
  `src/gate3/ingress.py:13 CANONICAL_EVIDENCE_CLASSES=("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE")`
  — still exactly five; `NOT_OBSERVED` remains an availability marker, not a sixth class. No sixth
  class and no `authoritative: true` field exists anywhere in the new code (spec §4 non-goals).

---

## 8. Runner / receipt integration (and adversarial probes)

**Lease check before running:** no `unittest`/`pytest`/`run-gate3-suite` process was live
(`ps aux | grep -i "unittest|pytest"` empty), so the machine-global lease was free. The runner was
executed exactly once.

```console
$ bash scripts/run-gate3-suite.sh
{
  "modules_executed": 95,
  "modules_expected": 95,
  "modules_passed": 95,
  "complete_suite_wall_clock_seconds": 9.670660624979064,
  "attempt_id": "attempt-20260915T150225Z-63182-2c11a96de690d091",
  "idempotency_key": "gate3-synthetic-implementation-suite",
  "candidate_revision": "d36765212ecb34e0aa7565998b47969a2253d67e",
  "manifest_path": "docs/gate3/run-manifest.json",
  "manifest_sha256": "fa64dd5fdf551f3b56cbac7d144e4ef252b458e7f16d051c2e9fecd307050154",
  "module_execution_path": "docs/gate3/evidence/module-execution-records.json",
  "module_execution_sha256": "0b1aad2e5834584c4a39b9cb97254427366d6c6096c20c1e4356eebb4cfa9e36",
  "module_execution_records": 95,
  "staging": [ "docs/gate3/run-manifest.json", "docs/gate3/evidence/lease-evidence.json",
               "docs/gate3/evidence/module-execution-records.json" ],
  "resource": { "observed_wall_clock_seconds": 9.633, "observed_peak_disk_mib": 2.661,
                "observed_max_heavy_children": 1, "configured_concurrency": 1,
                "ceilings": {"wall_clock_seconds":300,"disk_mib":256,"concurrency":1},
                "resource_failure": null, "suite_completed": true },
  "failures": []
}
EXIT=0
```

`candidate_revision` equals the frozen SHA; `modules_executed == modules_expected == modules_passed
== 95`; the collection carries 95 records; `failures` is empty; exit 0.

```console
$ python3 scripts/make-gate3-receipt.py --candidate-sha "$(git rev-parse HEAD)" --passed 95
{
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "run_manifest": "docs/gate3/run-manifest.json",
  "run_manifest_present": true,
  "module_execution": "docs/gate3/evidence/module-execution-records.json",
  "module_execution_present": true,
  "evidence_errors": []
}
RECEIPT_EXIT=0
```

**The receipt reaches `m3_would_be_claimable: true` through the shipped CLI**, reading the runner's
persisted `attempt_id` (no literal) and the persisted collection.

### 8.1 Adversarial integration probes

Run in an isolated copy of the candidate (`/tmp/certC/cand`), baseline reproduced first
(`m3_would_be_claimable: true`, exit 0). `--passed 95`.

| Attack | Refused? | Specific token (verbatim from `m3_blocked_by` / `evidence_errors`) |
| --- | --- | --- |
| **(a)** mutate one persisted module record (`outcome: PASS→FAILED`), digest untouched | **YES**, exit 1 | `m3_blocked_by: SUITE_COMPLETENESS_NOT_DERIVED`; `["RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH", "MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH", "MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:test_fixturegen", "SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:95!=94"]` |
| **(a2)** same mutation **and** the record's own `record_digest` recomputed | **YES**, exit 1 | `["RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH", "MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH", "SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:95!=94"]` |
| **(b)** truncate the collection (drop 1 record), recompute the collection `evidence_digest`, and fix up the manifest aggregates | **YES**, exit 1 | `m3_blocked_by: SUITE_COMPLETENESS_NOT_DERIVED`; `["RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH", "MODULE_EXECUTION_RECORD_MISSING:test_fixturegen"]` |
| **(c1)** substitute a fabricated-but-internally-consistent collection (all 95 records rebuilt with correct `record_digest`s and a correct collection `evidence_digest`), manifest untouched | **YES**, exit 1 | `m3_blocked_by: CANDIDATE_IDENTITY_UNBOUND`; `["RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH"]` |
| **(c2)** as (c1) **plus** refreshing the manifest's `output_artifact_digests` entry for the collection to the fabricated bytes' sha256 | **NO** — exit 0, `m3_would_be_claimable: true`, `evidence_errors: []` | — |

**Interpretation of (c2) — declared limitation, not an undeclared escape.** The manifest is the root
of the derivation chain and is itself not bound by anything the receipt re-derives, so an attacker
who rewrites both the collection *and* the manifest inventory entry is admitted. Spec §17.4 states
this explicitly and in advance ("To fabricate claimability an attacker must now fabricate an
internally consistent, attempt-bound, per-module collection **whose digest matches the manifest
inventory** … This design **does not** claim to close the same-trust-domain problem"), and the
receipt itself discloses `"provenance_scope": "structural-content-addressed (NOT cryptographic
non-forgeability)"`. I record it as a **stated limitation that I independently reproduced**, not as
a blocker.

---

## 9. Historical migration

* **No historical Gen-1/Gen-2 artifact was rewritten.** `git diff --name-only 96b1ba4 d367652`
  contains no `src/`, `tests/`, `schemas/`, `scripts/`, `docs/gates/`, `docs/architecture/` or
  freeze artifact outside the epoch's authorized write set; no `*FREEZE*`, `*RECERT*`,
  `*round-1*` path appears. The only pre-existing files touched are `tests/gate3/test_gen2_*.py`
  **test** modules (re-shaped, assertions preserved or increased per §2) and the one declared
  static-checker file (§10).
* **Historical records remain readable and non-authoritative.** `test_gen3_historical_compat.py`
  (green in the 870) exercises exactly this: a record without `evidence_digest` is still readable
  (`test_record_without_evidence_digest_is_readable`) and has **no** authority
  (`test_record_without_evidence_digest_has_no_authority`,
  `test_historical_bare_mapping_still_has_no_relation_authority`,
  `test_historical_matched_shape_has_no_authority`,
  `test_evidence_digest_absence_is_never_silently_upgraded`).
* History-only status is preserved: persisted Gen-1/Gen-2 run evidence and receipts are not
  re-validated against the new protocol, and no bulk regeneration was performed.

---

## 10. Declared static-checker registry edits — independent strictness probe

The epoch's only `docs/agent-runs/` non-memo edit is
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py`:
`AUTHORIZED_PREFIXES += "docs/agent-runs/run-20260915-gate3-authority-protocol-v1/"` and
`SANCTIONED_ADDITIVE` += `refinement.evidence_digest`, `verifier_attestation.{evidence_digest,
observed_evidence_ref}`, `edit_plan_revision.{export_plan_structurally_valid, pinned_evidence_digests}`.
The check bodies are unchanged: `extra = declared - expected - sanctioned` (any other property still
FAILs) and `OUTSIDE authorized scope` for any non-matching prefix.

I built my own probes (scratch git repos under `/tmp/certC/...`), not the epoch's:

```console
===== PROBE A: unsanctioned schema property =====
[properties] FAIL
  refinement: UNEXPECTED extra properties (no sanctioning ruling): ['totally_unsanctioned_prop']
  FR-10 restoration is INCOMPLETE — the coarse `schemas` check cannot see this
OVERALL: FAIL                      (exit 1)   # probe: refinement.json + "totally_unsanctioned_prop"

===== PROBE B1: committed path outside authorized scope =====
[scope] FAIL
  OUTSIDE authorized scope: foo/bar.txt
  integrated paths checked: 1
OVERALL: FAIL                      (exit 1)   # probe: committed foo/bar.txt

===== PROBE B2: other-run docs/agent-runs path (must still fail) =====
[scope] FAIL
  OUTSIDE authorized scope: docs/agent-runs/run-20260915-gate3-authority-protocol-v1-EVIL/m.md
  OUTSIDE authorized scope: docs/agent-runs/run-20260999-other-run/m.md
OVERALL: FAIL                      (exit 1)   # the new prefix is NOT a blanket docs/agent-runs/ allowance

===== PROBE B3: THIS epoch's run dir (must PASS scope) =====
[scope] PASS
OVERALL: PASS                      (exit 0)   # docs/agent-runs/run-20260915-gate3-authority-protocol-v1/lanes/T1.md
```

**Conclusion: neither registry edit weakens a check.** An unsanctioned schema property still fails;
a committed path outside the authorized scope still fails; a sibling run directory (including a
near-miss prefix `…-v1-EVIL/`) still fails; only this epoch's own run id is admitted. The edits are
strictly additive allow-list entries, and the epoch's own `AUTHORITATIVE` inventory/scope behaviour
is unaffected.

---

## 11. Verdict: `BLOCKERS`

### B1 — The §28 run/receipt permanent negative regressions are vacuous / over-determined

**Requirement violated.** Implementation plan Task 18 Step 4 (approved authority): *"Expected: green
once Tasks 19–21 land. **Every control must assert a specific refusal path.**"* Design spec §28
(approved authority): *"**Each becomes a permanent regression. Each must fail closed with the reason
given.**"* Design spec §29: *"Property-level attacks become permanent regressions (§28)"* and lane C
must reconcile the corpus against them.

**Exact locations.**

| Control | §28 named reason (not asserted) | Assertion shipped |
| --- | --- | --- |
| N34 | `SUITE_COMPLETENESS_NOT_DERIVED:*` | `tests/gate3/test_gen3_attack_run.py:58` `assertTrue(errs)` |
| N35 | `SUITE_COMPLETENESS_NOT_DERIVED:*` | `:63` `assertTrue(errs)` |
| N36 | `AUTHORITY_SUBJECT_MISMATCH:module` | `:74` `assertTrue(errs)` |
| N37 | `AUTHORITY_SUBJECT_MISMATCH:module` | `:80` `assertTrue(errs)` |
| N38 | `AUTHORITY_SUBJECT_MISMATCH:run_attempt` | `:88` `assertTrue(errs)` |
| N39 | refused (stale) | `:94` `assertTrue(errs)` |
| N40 | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` | `:103` `assertTrue(errs)` |
| N41 | FR-08 recompute fails | `:110` `assertTrue(errs)` |
| N42 | `SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE` | `:117` `assertTrue(errs)` |
| N43 | refused | `:123` `assertTrue(errs)` |
| N44 | `CANDIDATE_REVISION_IDENTITY_UNBOUND` / `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` | `:131` `assertTrue(errs)` |

Same bare-truthiness shape at `tests/gate3/test_gen3_receipt_derivation.py:18,25,32,39,47` and
`tests/gate3/test_gen3_run_evidence.py:73,79,84,91,96,102,108`. No test anywhere in `tests/gate3/**`
contains the literal tokens `PASS_COUNT_NOT_ATTRIBUTABLE`,
`MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY`, `MODULE_EXECUTION_DUPLICATE_RECORD`,
`MODULE_EXECUTION_RECORD_DIGEST_MISMATCH`, `MODULE_EXECUTION_RECORD_MISSING`,
`MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH` or `CANDIDATE_REVISION_IDENTITY_UNBOUND`.

N40 additionally does not produce its §28-named reason at all: the implementation emits
`MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:<module>` + `MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH`
(`runmanifest.py:250`, `:237`), never `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`.

**Minimal reproduction (over-determination of N42 — the attacked field is neutralised and the control
still refuses for a different reason):**

```console
$ python3 -c "
import sys; sys.path[:0]=['src','tests/gate3']
import test_gen3_attack_run as T
from gate3.receipt import suite_completeness_errors
print('attack  :', suite_completeness_errors(T.manifest(tests_passed=99), None, 99))
print('neutral :', suite_completeness_errors(T.manifest(tests_passed=2),  None, 2))
"
attack  : ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
neutral : ['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']
```

Both print the same token: N42 refuses because `module_execution=None`, **not** because the aggregate
disagrees with the derived per-module counts. N36 is the same shape (`record_digest="0"*64` makes it
refuse even when the module *is* in the inventory); see §3.2 for the verbatim output of both.

**Minimal reproduction (deletion of the required behaviour leaves the whole suite green):** in an
isolated copy of the candidate, delete one production check and run the full corpus —

```console
$ # /tmp/certC/mutant = rsync of the candidate; src/gate3/runmanifest.py edited only there
$ # M2: delete `errors.append(f"MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:{module}")`  (runmanifest.py:258)
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 870 tests in 5.761s
OK (expected failures=2)
$ # M3: delete the duplicate-module detection (runmanifest.py:245-246)
Ran 870 tests in 5.714s
OK (expected failures=2)
$ # M4: delete the record-level record_digest check (runmanifest.py:249-250)
Ran 870 tests in 5.708s
OK (expected failures=2)
```

**Why it is load-bearing.** The permanent negative regressions *are* the mechanism §28/§29 rely on to
keep the fixed class closed, and the run-evidence surface is the one the owner created by ruling
(OD-5 / R-12) to replace "green suite ⇒ claimable". As shipped:

1. `N36`'s reason — *a record for a module absent from the inventory is refused* — can be deleted
   from production and **no test fails** (M2, full corpus green).
2. `N37`'s reason — *duplicate module records are refused* — can be deleted from production and
   **no test fails** (M3, full corpus green). A duplicate then survives whenever the manifest
   aggregate is made to agree, which is precisely the forgery §17.5 says the design must defeat.
3. `N40`'s reason — *a per-record `record_digest` mismatch is refused* — can be deleted and **no
   test fails** (M4, full corpus green). Since the collection `evidence_digest` also covers record
   content, the record-level check is the *only* remaining detector once an attacker recomputes the
   collection digest (as probe (c2) shows is possible), so this is the last line of defence for
   record-level tamper evidence — and it is unprotected.
4. Four of the eleven run/receipt controls (`N34`, `N35`, `N36`, `N42`) do not refuse for the reason
   they name, so they cannot detect regression of that reason. N42's behaviour is exercised only by
   prefix (`test_gen3_run_evidence.py:67`, `"PASS_COUNT" in e or "NOT_ATTRIBUTABLE" in e`) through the
   *other* code path (`runmanifest.py:269`), never by the receipt's own caller-vs-derived check.

**Scope note (so the blocker is not over-read).** The production code is *not* shown to admit
anything it should refuse under an honest manifest: I reproduced every specific token end-to-end
through the shipped CLI in §8.1, and the four refusal behaviours exist and work. The defect is on the
certification-completeness axis the epoch itself mandates: the required permanent regressions do not
fail when the required behaviour is removed or when the attack is neutralised. Remediation is
test-side (add exact-token assertions and neutralise the fixtures' incidental second defects) and is
permitted — `tests/gate3/**` is in scope and tests are part of the candidate.

### Blocker count: 1 (B1). No other blocker found.

---

## 12. Non-load-bearing observations (recorded, not blockers)

| # | Observation | Where |
| --- | --- | --- |
| V1 | Always-passing `assertIn(value, (True, False))` whose test name asserts the opposite of reality (`export_plan_structurally_valid` is `True` for a `SYNTHETIC_FIXTURE` plan); the claimed behaviour is not required by §20.3, so nothing required is concealed. Prefer `assertTrue(...)` or rename. | `tests/gate3/test_gen3_export_authority.py:118` |
| V2 | Silent early return leaves a refusal's *reason* unverified; branch is taken in this environment. File unmodified by this epoch. | `tests/gate3/test_fr02_presentation_ordinal.py:220-221` |
| V3 | "Generator-incapacity" early return is not taken here (`has_b_frames=0`, `pts_equals_dts=True`), so the assertion does execute; residual silent-pass risk if the generator changes. | `tests/gate3/test_gen3_attack_temporal.py:88` |
| O2 | Spec §17.2(2)/(3) list `stderr_summary` and a per-record `attempt_id`; the shipped record/schema omit both (attempt identity is bound into the record digest instead). Behaviour preserved; spec prose unrepresented. | `schemas/gate3/module_execution_records.json`, `src/gate3/runmanifest.py:168-194` |
| O3 | N40's §28-named reason `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` is never produced on that path (actual: `MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:<module>`). | `src/gate3/runmanifest.py:250` |
| O4 | The relation record carries a mapping `evidence_digest` (`relations.py:170`) but no `schemas/gate3/` file describes relation records. Inherited (no relation schema at the branch point). | `src/gate3/relations.py:170` |
| O5 | `real_authority_eligible` still computes `True` from a bare caller literal, although `export_eligible` (the authority-bearing property) correctly fails closed via the `principal_authority_evidence` capability boundary. Naming hazard only. | `src/gate3/editorial.py:26`, `src/gate3/plan.py:110` |
| O6 | Probe (c2) — a fully consistent fabricated collection *plus* a refreshed manifest inventory digest is admitted. Independently reproduced, but **declared in advance** by spec §17.4 and disclosed in the receipt as `provenance_scope: structural-content-addressed (NOT cryptographic non-forgeability)`. | `docs/gate3/run-manifest.json` / receipt output |
| O7 | Both `@unittest.expectedFailure` markers are pre-existing at the branch point and are declared out of scope by design §26. | `tests/gate3/test_gen2_r7_integration_seams.py:556,705` |

## 13. Limitations I hit

* I could not read any lane memo, ledger, or prior certification memo (sealing), so I reconciled
  everything from the frozen artifact, the two primary authority documents, and my own probes.
  Where a control's *intent* is only expressed in a lane memo, I judged it from the spec/plan text
  instead.
* One authorized read of a `docs/agent-runs/` file was required by task item 10 (the static checker);
  recorded in §0.
* The mandated runner writes its evidence into the untracked `docs/gate3/**` directory (not ignored,
  not tracked at the branch point). It is present in this worktree as a side effect of §8 and is
  deliberately **not** committed; my commit is docs-only (the memo).
* The `default` `unittest` reporter hides which assertion produced a pass, so all vacuity and
  over-determination conclusions above are backed by direct API probes and mutation runs rather than
  by reading the suite transcript alone.
