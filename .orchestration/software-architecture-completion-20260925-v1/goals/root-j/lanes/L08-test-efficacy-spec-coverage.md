# L08 test-efficacy + spec-coverage
BASE_SHA=187baad58939c7cfc961c31958d11f5dfd34f263
VERDICT=CONFIRMED_DEFECTS

Lane scope: whole-package test efficacy (mutation-style falsification) and 13-capability
spec coverage for the Gate-1 synthetic benchmark framework. READ-ONLY on the repository;
every mutation was applied to a `/tmp` copy of `git archive 187baad5 -- src/gate1 tests/gate1
schemas/gate1`, never in the worktree. The only in-repo write is this memo.

Baseline reproduced: `PYTHONPATH=<base>/src .venv-gate1/bin/python -m pytest tests/gate1 -q`
-> **269 passed in 0.82s** on the frozen base tree (matches the plan's recorded `269 passed`).

## PART_A_MUTATION_RESULTS
- mutations_total=51 killed=25 survived=26

Method: one minimal mutation per run against a fresh copy of the frozen base tree; the full
`tests/gate1` suite (269 tests) run per mutation with `PYTHONPATH=<copy>/src`. A mutation is
KILLED if any test fails/errors, SURVIVED if all 269 still pass. Every survivor was then
re-probed with a differential probe (real tree vs mutated tree) to prove the invariant is
real and the mutation silently disabled it, i.e. the survivor is an efficacy gap and not an
equivalent-mutant artifact. Survivor probes are recorded in `## EVIDENCE`.

### SURVIVING_MUTATIONS

#### M03 | FILE=src/gate1/lineage.py:289-294 | MUTATION=delete the sealed-artifact integrity block (`if node.sealed_bytes is not None: actual_digest = sha256(...); if node.sealed_digest != actual_digest: _fail(SEALED_ARTIFACT_DIGEST_MISMATCH)` / `elif node.sealed_digest is not None: _fail(SEALED_ARTIFACT_BYTES_MISSING)`) | INVARIANT_DISABLED=an artifact's declared seal digest must equal SHA-256 of its sealed bytes, and a digest without bytes is refused | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `SEALED_ARTIFACT_DIGEST_MISMATCH` and `SEALED_ARTIFACT_BYTES_MISSING` are never named in `tests/gate1`; probe P03a/P03b (real: RAISED, mutated: ACCEPTED)

#### M04 | FILE=src/gate1/control.py:226-228 | MUTATION=delete the closed-request guard (`unknown = set(spec) - _ALLOWED_SPEC_KEYS; if unknown: _invalid("unknown fields ...")`) | INVARIANT_DISABLED=a synthetic request is closed: an undeclared top-level key is refused with `INVALID_SYNTHETIC_REQUEST` | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/integration/test_synthetic_roundtrip.py::test_real_or_unknown_mode_with_any_gate0_sha_is_rejected_before_path_access` passes only because the mode guard fires first (its `gate0_sha` extra key with `mode="SYNTHETIC"` is never exercised); probe P04 (real: RAISED `INVALID_SYNTHETIC_REQUEST`, mutated: full `VerifiedRun` written)

#### M05 | FILE=src/gate1/descriptors.py:153-155 | MUTATION=delete `if kind in _PRE_EVALUATION and labels: _invalid("LABEL_FIELD_FORBIDDEN", ...)` | INVARIANT_DISABLED=the pre-evaluation envelope label-field firewall as a distinct machine-readable refusal | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_descriptors.py:167-174` (`test_each_pre_evaluation_envelope_rejects_label_fields_and_label_refs`) uses a bare `pytest.raises(Gate1Error)` and passes for `UNKNOWN_ENVELOPE_FIELD`/`MISSING_ENVELOPE_FIELD`; probe P05 (real: `LABEL_FIELD_FORBIDDEN`, mutated: `UNKNOWN_ENVELOPE_FIELD` — the same input, a different code, and no test can tell)

#### M06 | FILE=src/gate1/descriptors.py:125 | MUTATION=delete the input-modality mode clause (`or (field == "input_modalities" and (not isinstance(item.get("mode"), str) or item.get("mode") not in {...}))`) | INVARIANT_DISABLED=every **input** modality must carry a closed mode tag (`query|source|context|candidate`) | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_descriptors.py:110-111` only exercises `output_modalities`; probe P06 (real: RAISED `INVALID_TAGGED_MODALITY`, mutated: descriptor ACCEPTED)

#### M07 | FILE=src/gate1/verify.py:123-127 | MUTATION=delete the persisted claim-LANGUAGE scan (`for key, value in result.items(): text = str(value).lower(); if any(term in text for term in _CLAIM_TERMS): _fail(SYNTHETIC_NONCLAIM_VIOLATION)`) | INVARIANT_DISABLED=claim language (`winner|promoted|promotion|superior`) in a `result.json` value is rejected even under an innocuous key | TESTS_THAT_SHOULD_HAVE_FAILED=`test_synthetic_nonclaims_reject_real_performance_claims` passes via the separate claim-KEY scan (`real_performance_claim`), and `test_invalid_protocol_cannot_verify_pass_or_winner` passes via `RECOMPUTATION_MISMATCH`; probe P07 (real: RAISED, mutated: forged root fully verified)

#### M12 | FILE=src/gate1/artifacts.py:277-279 | MUTATION=delete `for entry in walk: if entry.kind != "file": _fail("ARTIFACT_CLOSURE", ...)` | INVARIANT_DISABLED=a closed run root contains only declared **regular files**; a declared path may not be a directory or a symlink | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_artifacts.py:102-126` only ever adds *extra* entries, where the path-set inequality already fails; probe P12 shows a `result.json` symlinked to identical bytes **outside** the run root verifying successfully after the mutation (real: `ARTIFACT_CLOSURE`), and P12b shows a `result.json` directory escaping as an untyped `IsADirectoryError`

#### M18 | FILE=src/gate1/types.py:100-102 | MUTATION=`if not isinstance(self.value, str) or not self.value or self.value.strip() != self.value:` -> `if False:` | INVARIANT_DISABLED=every opaque identifier (`UnitId`, `ArtifactId`, `SourceOccurrenceId`, ...) is a non-empty, trimmed string (`INVALID_IDENTIFIER`) | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `INVALID_IDENTIFIER` never appears in `tests/gate1`; probe P18 (real: RAISED, mutated: `UnitId("")` and `UnitId(" padded ")` constructed)

#### M24 | FILE=src/gate1/artifacts.py:293-294 | MUTATION=delete `if manifest.get("registry_digest") != registry.digest: _fail("UNSUPPORTED_SCHEMA_VERSION", ...)` | INVARIANT_DISABLED=the persisted manifest must reference the code-shipped registry (the "root trust anchor" of `artifacts.py:1-6`) | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_artifacts.py:200-205` only tests an extra *file*; probe P24 (real: RAISED, mutated: root with `registry_digest="f"*64` loaded, 13 payloads accepted)

#### M31 | FILE=src/gate1/lineage.py:259-260 | MUTATION=delete `if node.artifact_id != artifact_id: _fail("ARTIFACT_REGISTRY_ID_MISMATCH", ...)` | INVARIANT_DISABLED=a registry that resolves a requested id to a node with a different identity is refused (defence against a non-conforming `ArtifactRegistryProtocol`) | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `ARTIFACT_REGISTRY_ID_MISMATCH` never appears in `tests/gate1`; no test uses a registry other than `lineage.ArtifactRegistry`; probe P31 (real: RAISED, mutated: hostile registry's node accepted)

#### M32 | FILE=src/gate1/lineage.py:325-326 | MUTATION=delete `if root_node.stage is not stage: _fail("ARTIFACT_STAGE_MISMATCH", ...)` | INVARIANT_DISABLED=a lineage root must be at the stage being validated | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `ARTIFACT_STAGE_MISMATCH` never appears in `tests/gate1`; every test's root already matches its requested stage; probe P32 (real: RAISED, mutated: `Stage.CANDIDATE` validation of a `RANKING` root returns normally)

#### M33 | FILE=src/gate1/lineage.py:321-322 | MUTATION=delete `if not root_list: _fail("EMPTY_ARTIFACT_ROOTS")` | INVARIANT_DISABLED=an empty root set fails closed instead of vacuously certifying | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `EMPTY_ARTIFACT_ROOTS` never appears in `tests/gate1`; probe P33 (real: RAISED, mutated: returns `()` — a vacuous pass)

#### M34 | FILE=src/gate1/accounting.py:116-117 | MUTATION=delete `if len(set(attempt_ids)) != len(attempt_ids): raise _invalid("ATTEMPT_HISTORY", ...)` | INVARIANT_DISABLED=attempt ids are unique within one unit's attempt history | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `ATTEMPT_HISTORY` never appears in `tests/gate1`; probe P34 (real: RAISED, mutated: duplicate-id history accepted, `attempts==2`)

#### M35 | FILE=src/gate1/accounting.py:123-124 | MUTATION=delete `if attempt.execution_status == ExecutionStatus.FAILED and not attempt.reason: raise _invalid("ATTEMPT_REASON", ...)` | INVARIANT_DISABLED=a failed attempt must carry an explicit reason | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_accounting.py:184-188` covers only `DISPOSITION_REASON`; `ATTEMPT_REASON` never appears in `tests/gate1`; probe P35 (real: RAISED, mutated: reason-less failed attempt accepted)

#### M36 | FILE=src/gate1/evaluation.py:112-113 | MUTATION=delete `if not isinstance(metrics, Mapping) or rules.metric_name not in metrics: _fail("MISSING_METRIC", rules.metric_name)` | INVARIANT_DISABLED=a missing preregistered metric is a named refusal, not an untyped lookup failure | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `MISSING_METRIC` never appears in `tests/gate1`; probe P36 (real: `MISSING_METRIC`, mutated: untyped `KeyError: 'mean_label'`)

#### M38 | FILE=src/gate1/comparison.py:119-120 | MUTATION=delete `if not isinstance(arms, (list, tuple)) or len(arms) != len(spec.arm_ids): _fail("COMPARISON_ARM_COUNT_MISMATCH")` | INVARIANT_DISABLED=the supplied arms must equal the preregistered arm-id count | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `COMPARISON_ARM_COUNT_MISMATCH` never appears in `tests/gate1`; probe P38 (real: `COMPARISON_ARM_COUNT_MISMATCH`, mutated: `TREATMENT_AXIS_NOT_VARYING` — the invariant survives only as an accidental side effect of a different check)

#### M43 | FILE=src/gate1/artifacts.py:116-117 | MUTATION=delete `if spec.path in paths: _fail("DUPLICATE_ARTIFACT_PATH", spec.path)` | INVARIANT_DISABLED=registry artifact paths are unique | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `DUPLICATE_ARTIFACT_PATH` never appears in `tests/gate1`; probe P43 (real: RAISED, mutated: two specs sharing `same.json` validated)

#### M45 | FILE=src/gate1/splits.py:34-35 | MUTATION=delete `if len(set(self.leakage_groups)) != len(self.leakage_groups): _fail("INVALID_SOURCE_RECORD", "duplicate leakage-group membership")` | INVARIANT_DISABLED=a source record may not declare duplicate leakage-group membership | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `INVALID_SOURCE_RECORD` never appears in `tests/gate1`; probe P45 (real: RAISED, mutated: duplicate-group record constructed)

#### M46 | FILE=src/gate1/artifacts.py:325-326 | MUTATION=delete `if entry.get("kind") != spec.kind: _fail("INVALID_ARTIFACT_KIND", ...)` | INVARIANT_DISABLED=the manifest entry kind must equal the registry-declared artifact kind | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: `INVALID_ARTIFACT_KIND` never appears in `tests/gate1`; probe P46 (real: RAISED, mutated: `result.json` relabelled `RANKING` loads and verifies)

#### M48 | FILE=src/gate1/descriptors.py:141-143 | MUTATION=delete the `_OBS_STATUS` loop (`if field in raw and (... raw[field] not in _OBS_STATUS): _invalid("INVALID_OBSERVATION_STATUS", field)`) | INVARIANT_DISABLED=provider/model/backend/runtime/api/timing/validation status values come from the closed `NOT_OBSERVED|REQUESTED|OBSERVED` set | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_descriptors.py:104-107` only passes *integers* (caught by the unrelated nullable-string check); `INVALID_OBSERVATION_STATUS` never appears in `tests/gate1`; probe P48 (real: RAISED for `runtime_status="BOGUS"` on an `OBSERVED` fixture, mutated: descriptor accepted)

#### M50 | FILE=src/gate1/verify.py:296-297 | MUTATION=delete `if status is ExecutionStatus.FAILED: return "FAIL"` in the verifier's own `_recompute_outcome` | INVARIANT_DISABLED=the **verifier** can never certify a PASS for a FAILED execution (E plan Task-8 state matrix, independently reimplemented by Task 10) | TESTS_THAT_SHOULD_HAVE_FAILED=no test ever runs `run_synthetic` with `execution_status != "SUCCEEDED"`; probe P50: real rejects a forged PASS on a FAILED run (`RECOMPUTATION_MISMATCH`), mutated ACCEPTS it (`{'execution_status': 'FAILED', ..., 'outcome': 'PASS'}`); the mutation also makes a *legitimate* FAILED round trip unverifiable, unnoticed

#### M51 | FILE=src/gate1/verify.py:291-292 | MUTATION=delete `if status in (ExecutionStatus.NOT_RUN, ExecutionStatus.BLOCKED): return "NO_CONCLUSION"` | INVARIANT_DISABLED=the verifier cannot convert a missing prerequisite into a quality verdict | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS (verifier side); probe P51: real rejects a forged PASS on a `NOT_RUN` run, mutated ACCEPTS it

#### M52 | FILE=src/gate1/verify.py:289-290 | MUTATION=delete `if validity == "INVALID_PROTOCOL": return "NO_CONCLUSION"` | INVARIANT_DISABLED=the verifier cannot certify PASS/FAIL for an invalid protocol (quarantined unit population) | TESTS_THAT_SHOULD_HAVE_FAILED=`test_invalid_protocol_cannot_verify_pass_or_winner` passes via `result.validity` comparison, not via this branch; probe P52: real rejects a quarantined run forged to `validity=INVALID_PROTOCOL, outcome=PASS`, mutated ACCEPTS it

#### M56 | FILE=src/gate1/verify.py:213-214 | MUTATION=delete `if projection.get("digest") != digest: _fail("FROZEN_POPULATION", ...)` in `_frozen_population` | INVARIANT_DISABLED=the persisted `frozen_population.json` digest must match its own members | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS (no test rewrites `frozen_population.json` in a run root); probe P56 (real: RAISED `FROZEN_POPULATION`, mutated: `digest="0"*64` accepted and the run verifies)

#### M59 | FILE=src/gate1/descriptors.py:185 | MUTATION=`return {..., "evaluation": EvaluationEnvelope}[kind](dict(raw))` -> `return RankingEnvelope(dict(raw))` | INVARIANT_DISABLED=the validated envelope carries its declared kind's concrete type (E plan Task 2 line 194: "Keep ranking, candidate, arm-output, and downstream evaluation envelope variants separate") | TESTS_THAT_SHOULD_HAVE_FAILED=NONE EXISTS: 0 `isinstance(..., *Envelope)` assertions in `tests/gate1`; the four envelope classes are never named there

#### M60 | FILE=src/gate1/descriptors.py:149-150 | MUTATION=force `kind = 'ranking'` for every non-evaluation kind | INVARIANT_DISABLED=(nominal) ranking/candidate/arm_output are distinct envelope policies | TESTS_THAT_SHOULD_HAVE_FAILED=NONE, and none can: `_PRE_EVALUATION` gives all three kinds the identical field policy, so this is a behaviour-equivalent mutant. Reported as evidence that the three pre-evaluation envelope variants are **name-only** distinctions on the current closed field set (only the returned class differs — see M59)

#### M61 | FILE=src/gate1/verify.py:16 | MUTATION=add a module-level `from . import ranking` to the verifier | INVARIANT_DISABLED=the verifier is independent of producer entry-point modules (`verify.py:4-7`) | TESTS_THAT_SHOULD_HAVE_FAILED=`tests/gate1/unit/test_framework_verifier.py:259-264` (`test_verifier_does_not_import_runner_producer_entrypoints`) checks three hard-coded substrings (`"from .ranking import rank"`, `"from .evaluation import"`, `"from .synthetic import"`) against the source text; a semantically coupling import written any other way (module import, alias, `importlib`, re-export) passes

## PART_A_OTHER_EFFICACY_FINDINGS

**self-comparisons / tautological assertions**
- `tests/gate1/unit/test_artifacts.py:76` — `assert registry_digest(registry) == registry.digest`; `ArtifactRegistry.digest` (artifacts.py:97-98) *is* `registry_digest(self)`. The assertion cannot fail.
- `tests/gate1/unit/test_comparison.py:160` — `json.loads(json.dumps(projection, sort_keys=True)) == json.loads(json.dumps(projection))`; a JSON round-trip of one object compared to itself.
- `tests/gate1/unit/test_canonical.py:32-34` — asserts `Disposition.SUCCEEDED.value == "SUCCEEDED"` (StrEnum member name vs its own literal) — a name/value restatement.
- `tests/gate1/unit/test_control.py:139` — `assert REAL_PREREQUISITE_STATUS == "NOT_OBSERVED"` restates the module constant.
- `tests/gate1/unit/test_error_codes.py:75` — `assert caught.value.code is not ErrorCode.INVALID_DOMAIN_VALUE` is true for all five parametrized codes; inert as a negative control.

**`pytest.raises` that would pass for the wrong exception**
- `tests/gate1/unit/test_framework_verifier.py:338` — 5-alternative `match="MISSING_ENVELOPE_FIELD|INVALID_COMPARISON|MISSING_DESCRIPTOR_FIELD|KeyError|INVALID_DOMAIN_VALUE"`; `KeyError` can never appear in `str(Gate1Error)` and five unrelated codes satisfy it.
- `tests/gate1/unit/test_framework_verifier.py:347` — 3-alternative match for a test whose docstring claims one specific invariant ("two changed material axes").
- `tests/gate1/unit/test_framework_verifier.py:208` — 2-alternative match (`RECOMPUTATION_MISMATCH|SYNTHETIC_NONCLAIM_VIOLATION`), so the invalid-protocol invariant is not distinguished from the non-claim check.
- Bare (code-blind) `pytest.raises(Gate1Error)`: `tests/gate1/unit/test_descriptors.py:35,43,86,90,100,106,108,110,115,117,173`; `tests/gate1/unit/test_accounting.py:178,180`; `tests/gate1/unit/test_canonical.py:67`; `tests/gate1/unit/test_artifacts.py:222`. Proven code-blind by M05/P05.

**tests with no assertion (4)**
- `tests/gate1/unit/test_comparison.py:67` and `:222` — call `validate_comparison` and assert nothing (they only fail if an exception escapes).
- `tests/gate1/unit/test_framework_verifier.py:329` — `test_valid_synthetic_descriptor_is_accepted` calls `verify_run(root)` with no assertion and duplicates the coverage of `:131`.
- `tests/gate1/unit/test_splits.py:82` — the shadowing redefinition of `test_matched_without_preregistered_edge_does_not_merge_sources` (see duplicated bodies).

**shape-only claims where the contract demands a recomputation or an independent observation**
- `tests/gate1/unit/test_descriptors.py:54-56` (`result.runtime_status == "NOT_OBSERVED"`) and `:65-67` (`values["operation"] == "embed_text"`) echo their own input; the "unresolved"/"does not imply support" claims have no independent oracle.
- `tests/gate1/unit/test_splits.py:96-97,117-118` assert the `custody`/`canonicality` dataclass defaults, not the "byte identity does not establish custody" contract.
- `tests/gate1/unit/test_ranking_evaluation.py:71` `assert rank(left[0]).canonical_bytes` is a truthiness check on non-empty bytes.
- Type-only claims: `tests/gate1/unit/test_framework_verifier.py:134`, `tests/gate1/unit/test_ranking_evaluation.py:216`, `tests/gate1/unit/test_error_codes.py:77`.
- `tests/gate1/unit/test_control.py:84-89` asserts `not (tmp_path / "out").exists()` for a path nothing in the exercised code can create (the guard takes no destination) — a vacuous pass.

**duplicated test bodies / redundant parametrization**
- `tests/gate1/unit/test_splits.py`: `test_matched_without_preregistered_edge_does_not_merge_sources` is defined twice (`:65-74` with four assertions, `:82-84` without). Python keeps the later definition; **17 test functions are defined but only 16 are collected** (verified with `--collect-only`), so the assertion-bearing body never runs. This is a real efficacy loss, not just cosmetic.
- `tests/gate1/unit/test_framework_verifier.py:131` vs `:329` — the second adds no assertion.
- `tests/gate1/unit/test_control.py:70-95` — four tests repeat the same subprocess audit for overlapping mode sets (`REAL` appears in three of them).
- `tests/gate1/integration/test_synthetic_roundtrip.py:63-76` — 20 parametrized cases (4 modes × 5 `gate0_sha` values). Every case takes the identical first branch: `require_synthetic_mode` rejects before `gate0_sha` is read (`_ALLOWED_SPEC_KEYS` does not even contain it), so the SHA variation contributes no distinct evidence.

**loops that silently skip**
- `tests/gate1/unit/test_artifacts.py:265-274` (`test_registry_payload_versions_agree_with_the_shipped_schemas`) contains `if not schema_path.exists(): continue` keyed on `f"{spec.artifact_id}.v1.json"`. Instrumented result: **7 of 14 registry specs are silently skipped** — `capability_descriptors` (schema is `capability_descriptor.v1.json`), `ranking_inputs`/`candidate_outputs`/`arm_outputs`/`ranked_outputs` (schemas are `*_envelope.v1.json`), `unit_dispositions` (`unit_disposition.v1.json`), `frozen_evaluation_inputs` (`evaluation_inputs.v1.json`). Only 7 assertions actually execute.

**order dependence / state leaks**
- **No order dependence detected.** 269 pass in file order, in a seeded shuffled whole-suite order (`random.Random(20260925)`), and in reverse order; each of the 12 test files passes in isolation; a 25-test sample of individual node ids passes. `pytest-randomly` is not installed (confirmed `ModuleNotFoundError`), so no random ordering is in play and `-p no:randomly` is a no-op.
- **State leak (filesystem):** `tests/gate1/unit/test_artifacts.py:58-62` `tmp_path_run()` uses `tempfile.mkdtemp()` and never removes it. Measured with `TMPDIR` redirected: 2 orphan `tmp*` directories per full-suite run (the two callers at `:287` and `:297`).
- **Environment-relative import assumption:** `tests/gate1/unit/test_control.py:12,57-63` sets `REPO_ROOT = Path(__file__).parents[3]` and runs audit subprocesses with `PYTHONPATH="src"`. This is correct (and is why the mutation harness works), but it means the guard audit does not pin *which* `gate1` is under test; it silently follows the tree it lives in.
- `tests/gate1/unit/__pycache__/test_verifier.cpython-314-pytest-8.3.3.pyc` is a stale bytecode artifact of the pre-ADAPT-1 filename (no matching `.py`). Harmless for collection, but it is untracked residue in the shipped tree.

## PART_B_CAPABILITY_COVERAGE

| CAPABILITY | IMPLEMENTED_AT | TESTED_BY | COVERAGE |
|---|---|---|---|
| 1. typed capability descriptors | `src/gate1/descriptors.py:36` (`CapabilityDescriptor`), `:96` (`validate_descriptor`), `:10-28` (closed field partitions); `schemas/gate1/capability_descriptor.v1.json` | `tests/gate1/unit/test_descriptors.py:29-136`; `tests/gate1/unit/test_error_codes.py:50-53`; `tests/gate1/unit/test_comparison.py:18-36` | STRONG (note: "typed" = closed field vocabulary + per-field validation over `dict[str, Any]`; M48 shows the observation-status domain is unasserted, and `INVALID_TAGGED_MODALITY` is only tested for **output** modalities, M06) |
| 2. material / identity / treatment-axis classification | `src/gate1/descriptors.py:19-25` (`MATERIAL_DESCRIPTOR_FIELDS`), `src/gate1/comparison.py:16-17` (`_TREATMENT_FORBIDDEN_FIELDS`/`_TREATABLE_FIELDS`), `:104` (`material_projection`), `:114` (`validate_comparison`) | `tests/gate1/unit/test_comparison.py:58-277` (34 tests: two-axis, non-varying axis, omitted pin, opaque-ID hiding, policy/arm/path treatment, compound bypass, space/representation incompatibility, model/runtime/backend/config treatment); `tests/gate1/unit/test_framework_verifier.py:342-348` | STRONG at API level; code-identity gaps: `COMPARISON_ARM_COUNT_MISMATCH` (M38), `TREATMENT_VALUES_MISMATCH`, `INVALID_TREATMENT_VALUES`, `TREATMENT_FIELD_ALSO_PINNED` never asserted |
| 3. stage envelopes | `src/gate1/descriptors.py:49-85` (`CommonEnvelope` + 4 variants), `:147` (`validate_envelope`), `:156-185` (kind-dependent field policy); `schemas/gate1/{ranking,candidate,arm_output,evaluation}_envelope.v1.json` | `tests/gate1/unit/test_descriptors.py:81-183`; `tests/gate1/unit/test_lineage.py:97-105`; `tests/gate1/unit/test_ranking_evaluation.py:90-101`; `tests/gate1/unit/test_framework_verifier.py:351-356` | STRONG with 3 blind spots: `LABEL_FIELD_FORBIDDEN` never distinguished (M05), envelope class identity never asserted (M59), pre-evaluation variants are name-only today (M60); `LABEL_FIELD_FORBIDDEN` and `INVALID_ENVELOPE*` never appear in tests |
| 4. source split / freeze contracts | `src/gate1/splits.py:18` (`SourceRecord`), `:69` (`FrozenSplit`), `:125` (`frozen_split_state`), `:137` (`frozen_split_digest`), `:165` (`validate_split`), `:240` (`validate_frozen_split_unchanged`) | `tests/gate1/unit/test_splits.py:38-232` (16 collected of 17 defined); `tests/gate1/unit/test_framework_verifier.py:219-228`; `tests/gate1/unit/test_error_codes.py:62-69` | STRONG for the validator; blind spots: `INVALID_SOURCE_RECORD` duplicate-group membership (M45), `frozen_split_state` never referenced by tests, and the persisted `source_split.json.relations_digest` is never verified (CD-02) |
| 5. label / evaluation leakage firewall | `src/gate1/lineage.py:99-217` (label-term discovery), `:275-288` (stage + content + sealed-preimage refusal); `src/gate1/descriptors.py:81-84,153-155`; `src/gate1/ranking.py:108-115`; `src/gate1/verify.py:43,102-111`; `src/gate1/artifacts.py:69-83` (stage tags) | `tests/gate1/unit/test_lineage.py:24-229` (38 tests across 6 contaminant channels × 3 stages, transitive/alias/nested/preimage cases); `tests/gate1/unit/test_ranking_evaluation.py:90-123`; `tests/gate1/unit/test_framework_verifier.py:298-303,381-388`; `tests/gate1/unit/test_descriptors.py:167-183` | STRONG (the strongest surface in the package; M02 and M23 both killed 21 and 1 tests respectively) |
| 6. deterministic ranking | `src/gate1/ranking.py:118` (`rank`), `:127` (descending score, candidate-identity tie-break), `:94`/`:101` (label-free identity and cache identity) | `tests/gate1/unit/test_ranking_evaluation.py:62-145`; `tests/gate1/integration/test_synthetic_roundtrip.py:34-60`; `tests/gate1/unit/test_framework_verifier.py:162-168` | STRONG in-process. At BASE_SHA all determinism assertions are same-process; a cross-process byte-determinism test was added by a concurrent lane at `6afbbf24` (not part of this base) |
| 7. downstream recomputation | producer: `src/gate1/evaluation.py:124` (`recompute_outcome`), `:183` (`evaluate`); verifier-owned: `src/gate1/verify.py:242` (`_recompute_ranking`), `:269` (`_recompute_metric`), `:283` (`_recompute_outcome`) | producer: `tests/gate1/unit/test_ranking_evaluation.py:167-264`; verifier: `tests/gate1/unit/test_framework_verifier.py:162-197,275-296,371-378` | **WEAK**: the producer's closed state matrix is well tested (`SUCCEEDED/FAILED/NOT_RUN/BLOCKED × VALID/INVALID_PROTOCOL`), but the verifier's *independent reimplementation* of that matrix is exercised only in the `(SUCCEEDED, VALID)` cell. M50/M51/M52 all survive and each turns a forged PASS into a verified PASS (probes P50/P51/P52). No test ever runs a round trip with `execution_status != "SUCCEEDED"` |
| 8. frozen population / accounting | `src/gate1/accounting.py:24` (`FrozenPopulation`), `:94` (`freeze_population`), `:106` (`_validate_row`), `:144` (`account_units`), `:185` (`_validated_measured`) | `tests/gate1/unit/test_accounting.py:28-207` (25 tests: bijection before conservation, retries/terminal linkage, quarantine vs omission, measured-not-successful, independent denominators); `tests/gate1/unit/test_framework_verifier.py:212-217,291-295` | STRONG for construction/accounting; code-identity gaps: `ATTEMPT_HISTORY` (M34), `ATTEMPT_REASON` (M35), `POPULATION_ID`, `MEASURED_UNIT`, `INVALID_ACCOUNTING` never asserted; the persisted population digest is unbound on the verify path (M56/P56) |
| 9. artifact registry and manifest semantics | `src/gate1/artifacts.py:37` (`ArtifactSpec`), `:69` (`SYNTHETIC_V1_SPECS`, 14 artifacts), `:107` (`validate_registry`), `:147` (`registry_digest`), `:169` (`walk_run_root`), `:227` (`write_run`), `:270` (`load_closed_run`) | `tests/gate1/unit/test_artifacts.py:71-302` (21 tests); `tests/gate1/unit/test_framework_verifier.py:140-159,359-366`; `tests/gate1/unit/test_error_codes.py` | **WEAK**: 4 fail-closed registry/manifest guards survive mutation (`ARTIFACT_CLOSURE` file-type check M12, registry-digest binding M24, `DUPLICATE_ARTIFACT_PATH` M43, `INVALID_ARTIFACT_KIND` M46); the schema cross-check silently skips 7/14 specs (CD-06); the `registry=` extension point of `write_run`/`load_closed_run` is never exercised (0 occurrences in tests) and `verify_run` hard-codes `synthetic_v1_registry()` (`verify.py:304`); `INVALID_REGISTRY`, `INVALID_ARTIFACT_KIND`, `UNSUPPORTED_RUN_SHAPE`, `INVALID_ARTIFACT_CHANNEL`, `DUPLICATE_ARTIFACT_PATH` never appear in tests |
| 10. independent synthetic verification | `src/gate1/verify.py:301` (`verify_run`), `:94` (`_verify_evidence_classes`), `:130` (`_verify_payload_versions`), `:147` (`_verify_descriptors`), `:157` (`_verify_comparison`), `:179` (`_verify_split`), `:205` (`_frozen_population`) | `tests/gate1/unit/test_framework_verifier.py:131-388` (30 tests: re-digested semantic forgery, forged conclusion/metric/outcome/ranking, duplicate rows, label leak, schema drift, mode, non-claims); `tests/gate1/unit/test_ranking_evaluation.py:258-264` | **WEAK**: four verifier guards survive mutation with forged-acceptance probes (`SEALED_*` M03, frozen-population digest M56, and the state-matrix branches M50/M51/M52); the "does not import producer entry points" claim is enforced by a 3-substring source scan that M61 evades; `source_split.json.relations_digest` is never verified (CD-02) |
| 11. fail-closed mode guards | `src/gate1/control.py:36` (`Mode`), `:38` (`_SYNTHETIC_MODE`), `:41` (`REAL_PREREQUISITE_STATUS`), `:53` (`require_synthetic_mode`), `:220-225` (`run_synthetic` guards before any path access) | `tests/gate1/unit/test_control.py:57-145` (22 tests: `sys.addaudithook` subprocess proving no `open`/socket/path sentinel effect for 6 rejected modes; no SHA/eligibility parameter; no provider SDK reachable); `tests/gate1/integration/test_synthetic_roundtrip.py:63-93` | STRONG (the guard itself is genuinely instrumented; M4's gap is the *request* contract after the guard, not the guard) |
| 12. machine-readable error / refusal behaviour | `src/gate1/errors.py:12` (`ErrorCode`, 116 members), `:131` (`Gate1Error` with `.code` + `.detail`) | `tests/gate1/unit/test_error_codes.py:40-84` (7 tests: vocabulary closure over emitted literals, 5 trigger sites asserted by `exc.value.code`, `INVALID_DOMAIN_VALUE` negative control) | **WEAK**: only 5 of 116 codes are asserted by identity; **59 of 116 code names never appear anywhere in `tests/gate1`**; removing several guards either downgrades to a different code (M05, M38) or escapes as an untyped exception (M36 `KeyError`, CD-01 `KeyError`/`ValueError`), which is exactly what this capability forbids |
| 13. synthetic round-trip fixtures | `src/gate1/synthetic.py:20` (`SyntheticSpec`), `:31` (`produce_synthetic_arms`); `src/gate1/control.py:142` (`_build_payloads`), `:220` (`run_synthetic`); `tests/gate1/fixtures/README.md` (nonclaims; the directory contains no data files by design — fixtures are in-memory) | `tests/gate1/integration/test_synthetic_roundtrip.py:34-106` (26 tests at BASE_SHA); `tests/gate1/unit/test_ranking_evaluation.py:62-72,125-145` | STRONG for the shipped canonical fixture (repeatable bytes, evaluation revision does not re-rank, mode-first creation, closed-spec composition). Limitation: the harness can exercise exactly one treatment axis (`config_digest`) — see PART_B_MISSING_CAPABILITIES |

**Capabilities / code that exist but have NO test at all**
- `src/gate1/descriptors.py:57-70` — the concrete `RankingEnvelope`/`CandidateEnvelope`/`ArmOutputEnvelope`/`EvaluationEnvelope` types: 0 `isinstance` assertions; M59 survives.
- `src/gate1/descriptors.py:185` — the kind→class mapping itself.
- `src/gate1/splits.py:125` `frozen_split_state` — public, defines the freeze digest preimage, never referenced by `tests/gate1`.
- `src/gate1/lineage.py:78` `ArtifactRegistryProtocol` — never used by a test; only `ArtifactRegistry` is exercised, so the identity-mismatch defence (M31) is untested.
- `src/gate1/artifacts.py:227,270` — the `registry:` parameter of `write_run`/`load_closed_run`: 0 test occurrences.
- `src/gate1/types.py:27,42,49,58` — `AssertionStatus`, `ReviewStatus`, `BenchmarkStatus`, `EditQCStatus`: declared, referenced by nothing in `src/gate1` (outside `types.py`) and by nothing in `tests/gate1`. Unwired vocabulary.
- `src/gate1/types.py:34` `EvidenceClass` — declared and closedness-tested (`tests/gate1/unit/test_canonical.py:40`), but used by **no validator**: the five-class domain is re-declared as literals at `src/gate1/splits.py:180-182` and `src/gate1/verify.py:34-36` and twice in `schemas/gate1/source_split.v1.json:53,65` — four independent copies of one closed vocabulary, three of them not enum-backed.
- `src/gate1/verify.py` `_verify_split` ignores the persisted `source_split.json.relations_digest` field entirely (CD-02).
- 59 of 116 `ErrorCode` members are never named in the suite (list in EVIDENCE); the following are also never *reachable* by any test: `ARTIFACT_REGISTRY_ID_MISMATCH`, `ARTIFACT_STAGE_MISMATCH`, `EMPTY_ARTIFACT_ROOTS`, `ATTEMPT_HISTORY`, `ATTEMPT_REASON`, `DUPLICATE_ARTIFACT_PATH`, `INVALID_ARTIFACT_KIND`, `INVALID_OBSERVATION_STATUS`, `MISSING_METRIC`, `SEALED_ARTIFACT_BYTES_MISSING`, `SEALED_ARTIFACT_DIGEST_MISMATCH`, `INVALID_IDENTIFIER`, `LABEL_FIELD_FORBIDDEN` (as a sole refusal), `COMPARISON_ARM_COUNT_MISMATCH` (as a sole refusal).

## PART_B_MISSING_CAPABILITIES

All items are scoped to the 13 capabilities above and to the binding spec's Root-J outcomes
(`docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md` blob
`bd82a8a8`, §6.1 mission + §6.3 bullets). No new requirement is invented.

- **GAP-1 (capabilities 2/3/13) — the end-to-end round trip can exercise exactly one treatment axis.**
  `src/gate1/control.py:104` hard-codes `axis = "config_digest"`, and the request surface
  (`_ALLOWED_SPEC_KEYS`, `control.py:43-46`) admits no axis/pin/treatment key — probe GA3 shows an
  axis key is refused with `INVALID_SYNTHETIC_REQUEST`, and GA0 shows none of the 13 accepted keys
  mentions axis/treatment/pin/representation. `comparison.py` itself *can* represent other axes
  (34 unit tests), so this is a harness-surface limitation, not a missing primitive: only the
  in-code fixture, not a caller, chooses the treatment.
- **GAP-2 (capabilities 1/2/3) — the fixture descriptors omit 17 of 25 material fields.**
  `src/gate1/control.py:166-178` emits only `operation`, `input_modalities`, `output_modalities`,
  `config_digest`, `provenance_refs`, `fixture_kind`, `capability_id`, `capability_revision`.
  Probe GA1: `canonical_space_ref`, `canonical_representation_ref`, `input_mode`, all
  observation/identity fields, and `requested_model`/`resolved_model`/`runtime`/`backend` are never
  emitted, and only `config_digest` varies across arms. Probe GA2: building a comparison whose
  treatment is `canonical_representation_ref` (or `requested_model`, or `runtime`) from a shipped
  round trip is refused with `INVALID_TREATMENT_VALUES`. A future representation-space or
  model/runtime-axis benchmark can therefore be *unit*-exercised but not *synthesized end-to-end*
  through the shipped harness (spec §6.1 "capable of representing and synthetically exercising
  future capability/representation benchmarks").
- **GAP-3 (capability 9) — the artifact registry is single-shape and its extension point is dead.**
  `src/gate1/artifacts.py:30` `RUN_SHAPE = "synthetic-v1"`; `:157` `synthetic_v1_registry()` is the
  only registry constructor; `verify.py:304` hard-codes it, so a caller cannot verify a different
  run shape. `write_run`/`load_closed_run` accept `registry: ArtifactRegistry | None` but no test
  ever passes one (0 occurrences). A future benchmark needing a different artifact set must edit
  product code; the registry abstraction stops one level short of being usable.
- **GAP-4 (capability 4) — the producer fixture cannot represent a byte-identical or
  leakage-grouped corpus.** `src/gate1/control.py:161-164` emits `byte_identity: None` and
  `leakage_groups: []` for the only two `source_split.json` members, so
  `_qualifying_edge_projection` is always empty in a produced run root. Cross-split byte/leakage
  enforcement is covered only by unit tests and by hand-forged splits fed to the verifier
  (`tests/gate1/unit/test_framework_verifier.py:219-228`).
- **GAP-5 (capabilities 1/3/12) — declared-but-unwired status vocabulary.** `AssertionStatus`,
  `ReviewStatus`, `BenchmarkStatus`, `EditQCStatus` (`src/gate1/types.py:27,42,49,58`) have no
  consumer and no test; `EvidenceClass` (`:34`) is unwired and the same five-class domain is
  hand-copied into `splits.py:180-182`, `verify.py:34-36` and the schema. If a future capability
  benchmark is to represent review/benchmark status, that vocabulary currently has no validation
  or artifact surface.
- **Explicitly NOT gaps (checked, not required):** `config/gate1/**` is intentionally unused and a
  CLI is deliberately not shipped (historical Gate-1 plan line 90); `run_synthetic` is deliberately
  a fixed canonical fixture; `tests/gate1/fixtures/` intentionally holds only a nonclaims README.

## CONFIRMED_DEFECTS

### CD-01 | SEVERITY=IMPORTANT | FILE=src/gate1/control.py:70-92 (and `:142-158`)
- INVARIANT_AT_RISK: the synthetic request is closed and every malformed-but-mode-valid request is
  refused with the machine-readable `INVALID_SYNTHETIC_REQUEST` (spec §6.3 "deterministic
  machine-readable errors/refusals"; capability 12). Today a whole class of malformed requests
  escapes as untyped Python exceptions.
- REPRODUCTION (real tree, no mutation; `/tmp/l08/probe4.py`):
  `run_synthetic({...valid spec minus "labels"...}, dest)` -> `KeyError: 'labels'`;
  `drop("execution_status")` -> `KeyError: 'execution_status'`; `drop("label_version")` ->
  `KeyError: 'label_version'`; `scores={"arm-a":{"q1":{"c1":"abc",...}}}` -> `ValueError: could not
  convert string to float: 'abc'`; `labels={"u1":"abc"}` -> same `ValueError`;
  `threshold="abc"` -> same `ValueError`. By contrast `comparison="!="` correctly yields
  `INVALID_METRIC_RULES: comparison`.
- OBSERVED: untyped `KeyError`/`ValueError`; `INVALID_SYNTHETIC_REQUEST` is one of only two emitted
  codes never named anywhere in `tests/gate1`. Root cause: `_arm_inputs` catches only
  `(KeyError, TypeError, AttributeError)` (`control.py:90`) — `ValueError` is not caught — and
  `_build_payloads` reads `spec["labels"]`, `spec["label_version"]`, `spec["metric_name"]`,
  `spec["threshold"]`, `spec["comparison"]`, `spec["execution_status"]` outside any closed
  validation (`control.py:147-158`).
- EXPECTED: `Gate1Error(ErrorCode.INVALID_SYNTHETIC_REQUEST)` with a detail naming the offending
  field for every malformed request shape, and no partially-created destination.
- SUGGESTED_BOUNDED_FIX: in `run_synthetic`, after the mode guard, validate the request against a
  closed required-key/type table (`_REQUIRED_SPEC_KEYS` + per-field type/coercion checks) and route
  every failure through `_invalid(...)`; widen `_arm_inputs`' `except` clause to include
  `ValueError`. Add one TDD test per malformed shape asserting `exc.value.code is
  ErrorCode.INVALID_SYNTHETIC_REQUEST`.

### CD-02 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:179-202 (`_verify_split`), artifact field written at `src/gate1/control.py:186-189`
- INVARIANT_AT_RISK: every persisted provenance digest in a closed run root is independently
  verified; the frozen-split binding contract (spec §6.3 "frozen source/split contracts") is only
  meaningful if the frozen digest is checked.
- REPRODUCTION (`/tmp/l08/relprobe.py`, real tree): build a valid run, rewrite
  `source_split.json["relations_digest"]` to `"0"*64`, repair the manifest digest, call
  `verify_run(root)` -> **ACCEPTED**. `grep relations_digest src/gate1/verify.py` -> no match.
- OBSERVED: `verify_run` validates `members`/`relations` semantically but never compares the
  `relations_digest` field (or recomputes it via `SourceRelation.relations_digest` /
  `splits.frozen_split_state`) against the persisted membership and relations; the field can carry
  any value.
- EXPECTED: `RECOMPUTATION_MISMATCH` (or a named `FROZEN_SPLIT_CHANGED`) when the persisted
  `relations_digest` differs from the digest recomputed over the persisted relations, exactly as
  `evaluation_envelope.ranking_artifact_digest` is recomputed at `verify.py:332`.
- SUGGESTED_BOUNDED_FIX: in `_verify_split`, recompute
  `SourceRelation.relations_digest(tuple(relations))` from the parsed relations and fail closed on
  mismatch; optionally extend the projection to the full `frozen_split_state` digest. Add a
  hand-forged-`relations_digest` test mirroring `test_forged_envelope_ranking_digest_is_rejected`.

### CD-03 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:283-298 (`_recompute_outcome`), `:289-297`
- INVARIANT_AT_RISK: the verifier's independently recomputed outcome state matrix. The historical
  Gate-1 plan requires the closed matrix (`FAILED + VALID` may be `FAIL` and **can never** be
  `PASS`; `INVALID_PROTOCOL` => `NO_CONCLUSION`; `NOT_RUN`/`BLOCKED` => no quality verdict) and
  requires the verifier to recompute with its own formulas rather than trust producer summaries.
  Nothing in the package tests that the verifier's reimplementation agrees with the producer's for
  any cell other than `(SUCCEEDED, VALID)`.
- REPRODUCTION (`/tmp/l08/probe3.py` + mutations M50/M51/M52 in `/tmp/l08/mutbase3`): with each of
  the three branches deleted, the full 269-test suite still passes; and for each deletion a forged
  run root that the real verifier rejects with `RECOMPUTATION_MISMATCH` becomes **ACCEPTED**:
  `execution_status=FAILED, outcome=PASS` (M50), `execution_status=NOT_RUN, outcome=PASS` (M51),
  `validity=INVALID_PROTOCOL, outcome=PASS` (M52). With M50 the suite also fails to notice that a
  *legitimate* `run_synthetic(..., execution_status="FAILED")` round trip becomes unverifiable.
- OBSERVED: `grep -c 'execution_status="FAILED"\|"NOT_RUN"\|"BLOCKED"' tests/gate1/integration` == 0;
  every integrated round trip uses `SUCCEEDED`. The producer-side matrix *is* tested
  (`tests/gate1/unit/test_ranking_evaluation.py:167-198`), which is precisely why the missing
  verifier-side coverage is invisible.
- EXPECTED: at least one persisted-root test per matrix cell (`FAILED`, `NOT_RUN`, `BLOCKED`,
  `INVALID_PROTOCOL`) asserting the verifier's verdict, plus a divergence test that forces the
  producer and verifier formulas apart.
- SUGGESTED_BOUNDED_FIX: add four integration tests that run `run_synthetic` with each
  `execution_status`/quarantine shape and assert the verified `report["outcome"]`; add a
  table-driven unit test over `verify._recompute_outcome` covering all six `(status, validity)`
  cells so a future edit to either matrix fails immediately.

### CD-04 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:242-244 (`write_run`), reached from `src/gate1/control.py:230`
- INVARIANT_AT_RISK: machine-readable refusal on a bad destination (spec §6.3
  "deterministic machine-readable errors/refusals").
- REPRODUCTION (real tree, `/tmp/l08/probe4.py`): create a regular file `p`; call
  `write_run(payloads, p)` -> untyped `NotADirectoryError: [Errno 20] Not a directory: ...`.
  Likewise `run_synthetic(spec, <regular file>/run)` -> the same untyped error.
- OBSERVED: `if destination.exists() and any(destination.iterdir())` (`:243`) itself raises before
  the typed `ARTIFACT_CLOSURE` can fire; `destination.mkdir(parents=True, ...)` (`:250`) raises the
  same way when a parent is a file.
- EXPECTED: `Gate1Error(ARTIFACT_CLOSURE)` for any destination that is not an empty-or-absent
  directory.
- SUGGESTED_BOUNDED_FIX: guard with `if destination.exists() and not destination.is_dir():
  _fail("ARTIFACT_CLOSURE", ...)` before the emptiness check, and wrap `mkdir` in
  `try/except OSError -> _fail("ARTIFACT_CLOSURE", ...)`. Add a one-line test per shape.

### CD-05 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_splits.py:65-74 and :82-84
- INVARIANT_AT_RISK: a test asset that appears to pin "a bare MATCHED relation neither merges nor
  reallocates a source" actually pins nothing.
- REPRODUCTION: `ast` count -> 17 defined test functions in the module; `pytest --collect-only`
  -> 16 collected. The `:82-84` redefinition shadows the assertion-bearing `:65-74` body, which
  never executes.
- OBSERVED: 1 lost test body, silently.
- EXPECTED: the assertions in `:71-74` (`frozen.source_ids == membership_before`,
  `frozen.records == records_before`, exact membership) actually run.
- SUGGESTED_BOUNDED_FIX: delete the `:82-84` duplicate (or rename it), keeping the `:65-74` body.

### CD-06 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_artifacts.py:265-274
- INVARIANT_AT_RISK: the shipped registry's payload-local `schema_version` values agree with the
  shipped JSON Schemas. The test claims to check all registry specs but silently skips half.
- REPRODUCTION (instrumented against the real tree): 7 of 14 specs find a schema file
  (`comparison`, `source_split`, `frozen_population`, `evaluation_envelope`, `evaluation_report`,
  `result`, `artifact_manifest`); 7 hit `continue` (`capability_descriptors`,
  `ranking_inputs`, `candidate_outputs`, `arm_outputs`, `ranked_outputs`, `unit_dispositions`,
  `frozen_evaluation_inputs`) because their schema filenames differ
  (`capability_descriptor.v1.json`, `*_envelope.v1.json`, `unit_disposition.v1.json`,
  `evaluation_inputs.v1.json`).
- OBSERVED: the `continue` is indistinguishable from a pass; no test asserts that every spec found
  a schema.
- EXPECTED: either map `artifact_id -> schema filename` explicitly or assert
  `schema_path.exists()` instead of `continue`.
- SUGGESTED_BOUNDED_FIX: replace `if not schema_path.exists(): continue` with an explicit
  `artifact_id -> schema file` mapping and `assert schema_path.exists()`.

### CD-07 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_artifacts.py:58-62
- INVARIANT_AT_RISK: a test suite that leaves no uncontrolled state; repeated runs stay
  reproducible and the workspace stays compact.
- REPRODUCTION: `TMPDIR=$(mktemp -d) pytest tests/gate1/unit/test_artifacts.py` ->
  `find $TMPDIR -mindepth 1 -maxdepth 1` shows two `tmp*` directories after the run (the two
  `tmp_path_run()` callers at `:287` and `:297`). The whole-suite run likewise leaves two.
- OBSERVED: `tempfile.mkdtemp()` results are never removed; they accumulate one pair per run.
- EXPECTED: the pytest `tmp_path` fixture (auto-retained and bounded by pytest) rather than an
  unmanaged `mkdtemp`.
- SUGGESTED_BOUNDED_FIX: change `tmp_path_run()` to take the `tmp_path` fixture and return
  `tmp_path / "run"`.

## EVIDENCE

Environment / reproducibility
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j`.
- Frozen base tree: `git archive 187baad58939c7cfc961c31958d11f5dfd34f263 src/gate1 tests/gate1 schemas/gate1 | tar -x -C /tmp/l08/base`.
- Interpreter: `.venv-gate1/bin/python` = Python 3.14.7, pytest 8.3.3 (numpy 2.5.3, pillow 12.3.0; `pytest-randomly` absent).
- Base baseline: `.venv-gate1/bin/python -m pytest tests/gate1 -q` -> `269 passed in 0.82s`.
- Mutation harness: `/tmp/l08/run_mutations.py` + `/tmp/l08/mutations{,2,3,4,5}.py`; each mutation is applied to a fresh copy of `/tmp/l08/base` at `/tmp/l08/mutbase/<ID>` (waves 3-5: `/tmp/l08/mutbase{3,4,5}/<ID>`), then the full suite is run with `PYTHONPATH=<copy>/src`. Results: `/tmp/l08/results.json`; per-kill failing test lists: `/tmp/l08/mutbase/<ID>/FAILED_TESTS.txt`; per-survivor output: `/tmp/l08/mutbase/<ID>/SURVIVED.txt`.
- Total: 51 mutations; 25 killed; 26 survived. Representative kill evidence:
  M01 (remove `_crosses`) -> 8 failures incl. `test_same_exact_byte_triple_cross_split_is_rejected`;
  M02 (neuter `_find_label_channel`) -> 21 failures incl. `test_pre_evaluation_stages_reject_label_on_every_channel[...]`;
  M13 (remove the row bijection) -> 7 failures incl. `test_balanced_missing_plus_duplicate_is_rejected_before_count_conservation`;
  M16 (remove undeclared-drift) -> 3 failures incl. `test_omitted_pin_does_not_hide_material_drift[operation-embed_video]`;
  M23 (remove the sealed-preimage label scan) -> `test_label_content_in_sealed_bytes_is_rejected`.
- Differential probes (real tree `/tmp/l08/tmpl_base` vs mutated tree, same probe, same input):
  - `/tmp/l08/probe.py` (wave 1-2 survivors): P03a/P03b, P04, P05, P06, P07, P12, P12b, P18, P24.
  - `/tmp/l08/probe2.py` (wave 2 survivors): P31, P32, P33, P34, P35, P36, P38, P43, P45, P46, P48.
  - `/tmp/l08/probe3.py` (wave 3, forged-run acceptance): P50, P51, P52, P56 with the `VERIFY <root>` mode used to separate forging (real tree) from verification (real vs mutated tree).
  - `/tmp/l08/probe4.py` (live defects, unmutated tree): Q1, Q1b, Q1c, Q2, Q3, Q4, Q4b, Q5, Q5b.
  - `/tmp/l08/q6.py` (quality vs operational denominator); `/tmp/l08/relprobe.py` (forged `relations_digest`); `/tmp/l08/gap_probe.py` (GA0-GA3 round-trip axis expressiveness).
- Order/state probes: 269 pass in file order, in `random.Random(20260925)`-shuffled order, and in reverse order; 12 test files pass individually (`25/21/9/34/22/21/7/30/38/20/16/26`); a 25-id individual sample passes; `TMPDIR`-redirected runs leave exactly 2 `tmp*` directories.
- Static counts: 59 of 116 `ErrorCode` names never appear in `tests/gate1`; 4 tests have no assertion and no `raises`; 17 defined vs 16 collected tests in `test_splits.py`; 0 `registry=` usages in tests; 0 envelope `isinstance` assertions; 7/14 registry specs silently skipped.
- Concurrent-tree note (NOT authored by L08): while this lane ran, the shared worktree advanced
  from the mandated base `187baad5` to `a02c8f94` -> `64d7c9f8` -> `8d19ee23` on
  `execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure`
  (`a02c8f94` docs/plan; `6afbbf24` adds
  `test_run_root_bytes_are_identical_across_separate_interpreter_processes`, 269 -> 270 tests;
  `64d7c9f8` "close the verifier read path against untyped failures and open payload shapes";
  `8d19ee23` "close lineage discovery, sealed-input, and structural-depth gaps"). At the time of
  writing, `git status` additionally shows an uncommitted, in-flight edit by another lane to
  `src/gate1/verify.py` (+46/-2: `_COMPARISON_OPERATORS`, `_metric_operator`, `_metric_threshold`,
  `_EVALUATION_REPORT_KEYS`) and `tests/gate1/unit/test_framework_verifier.py` (+53).
  L08 authored none of those changes and did not touch them.
  `git diff 187baad5 6afbbf24 -- src/gate1 schemas/gate1` is **empty**, so every mutation anchor,
  probe, and line number above is valid at BASE_SHA and at `6afbbf24`. From `64d7c9f8` onward the
  verifier read path is actively changing, so **all four L08 verifier findings (CD-02, CD-03,
  M03/M50/M51/M52/M56/M61) must be re-checked against the repair HEAD before disposition**; CD-01
  (`control.py` request-refusal paths) is outside that dirty set as of this writing.
  Observed status at that dirty repair HEAD (335 tests collected, up from 269): CD-02 still open
  (`grep -c relations_digest src/gate1/verify.py` == 0); CD-03 still open (all three
  `_recompute_outcome` branches present at `verify.py:391,393,398`, and still no test that runs a
  round trip with a non-`SUCCEEDED` `execution_status`); CD-01 still open
  (`control.py:90` still `except (KeyError, TypeError, AttributeError)` with no required-key
  validation). This lane wrote nothing in the repository except this memo and ran no mutating git
  command.
- Binding-authority checks used to avoid inventing requirements:
  `git cat-file -p 54a882314f2abcb3e9dacb18c0fd478837591373` (execution plan, Task 3) and
  `git cat-file -p bd82a8a878ff28771ff57f98ad617655869c1df7` (design spec, §6.1/§6.3), plus
  historical `9b49e35a:docs/superpowers/plans/2026-09-24-gate1-framework-implementation-plan.md`.
- Verdict basis: the suite is not inert — 25/51 load-bearing mutations are killed, the label
  firewall and mode guards are strongly instrumented, and no test is order-dependent. It is however
  not trustworthy as an *acceptance* oracle: 26 load-bearing guards survive, four of them
  (M50/M51/M52/M56) demonstrably let a forged `PASS` or a forged population digest verify under a
  fully green suite, and two live refusal-contract defects (CD-01, CD-02) exist in the shipped
  code with no covering test. Hence `VERDICT=CONFIRMED_DEFECTS`.
