# Gate-1 Framework Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement and independently verify a closed LOCAL/SYNTHETIC Gate-1 comparison framework against current canonical contracts, without running a real benchmark or selecting a winner.

**Architecture:** Gate-1 owns closed schemas and focused Python modules for typed projections, preregistration, split and information-flow invariants, fixed-population accounting, sealed ranking artifacts, downstream evaluation, and deterministic verification. A synthetic-only control entry point rejects every other mode before touching inputs or outputs; an independent verifier recomputes semantic results from a closed artifact registry.

**Tech Stack:** Python 3.11-compatible standard library, repository pytest, JSON Schema draft 2020-12, UTF-8 canonical JSON with sorted keys and compact separators, SHA-256, and temporary-directory fixtures. No new package, provider SDK, model runtime, FFmpeg work, or system tool is required.

**Spec:** `docs/superpowers/specs/2026-09-24-gate1-framework-current-contracts-delta-design.md`, frozen blob `aee89d889cc1d699e07a1d660be88c1cb0de973e`.

## Global Constraints

- Product base is `d3b477db97541d7cd2775e7c42381eb4875de519`; the spec and this plan advance planning history only and do not change the frozen product base.
- Resource authority is `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` blob `f3def71662197d6699714ecba1b7561e6b97263e`.
- Current-main Gate-1 implementation surface is absent; reimplement only within `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, and `config/gate1/**` only if a concrete, Gate-1-local configuration is required. No dependency or lockfile change is planned.
- Gate-0, VIP-FVS, Gate-2, Gate-3, canonical shared contracts, global verifier/configuration, and all other docs are read-only. A necessary shared change is recorded as `PRODUCED_CONTRACT_DELTA` with path/interface, reason, invariants, consumers, compatibility risk, and proposed convergence disposition; implementation stops at that boundary.
- Execution mode accepts exactly `SYNTHETIC`. `REAL` and unknown values fail before input open/read, model/provider resolution/loading, network activity, or output-root creation. There is no dormant real-mode route.
- No provider/cloud calls, credentials, model/checkpoint downloads, protected/archive media, real benchmark, real performance assertion, winner declaration, Gate promotion, or production execution.
- Keep canonical identities, evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`), status namespaces, and temporal domains unchanged. `NOT_OBSERVED` is status/availability only.
- Use only synthetic vectors/records in tests. Synthetic values cannot substantiate real capability, provider, runtime, corpus, archive, superiority, winner, or promotion claims.
- Every behavior change follows a behavior-level RED test, minimal implementation, GREEN, focused regression, and scoped commit. Because Gate-1 packages are absent, each task first adds importable minimal stubs at its owned paths; stubs are deliberately permissive/no-op or return neutral output so the named invariant fails by assertion (for example, `pytest.raises` receives no exception), never because a symbol/module is missing. An import/collection/environment error is not RED; recover routine prerequisites under v4 and prove the behavioral failure before implementation.
- The main agent is the only integrator. Concurrent writers require disjoint paths, exact base/head handoffs, and independent acceptance; reviewers are read-only. Do not force-push, rebase, merge siblings, or mutate canonical `main`.

## Review Focus

1. Label data hidden behind aliases, nested manifests, digests, or intermediate artifact references must be found transitively; Task 5 tests literal and aliased transitive contamination.
2. Identity changes, omitted pin entries, or authorization changes must not disguise multiple material treatment changes; Task 3 mutates underlying values as well as IDs and digests.
3. A split that becomes connected by newly discovered byte or preregistered relation evidence must be invalidated, not silently reallocated; Task 4 tests post-freeze mutation.
4. Balanced aggregate counts must not hide one missing plus one duplicate unit, and failed attempts must not shrink denominators; Task 6 tests row-level bijection before conservation.
5. A re-digested but semantically forged ranking/report and an invalid protocol carrying a PASS/winner must fail at the appropriate pure-state or persisted-artifact boundary; Tasks 8 and 10 test these separately.
6. Real or unknown mode must be rejected before observable filesystem/provider/model effects, including an output path that does not exist; Task 11 installs sentinels for each forbidden effect.

---

## File-Structure Design

The current exact base has no Gate-1 source, schema, or test package. Follow the existing Python package plus `schemas/<gate>` and `tests/<gate>` organization without modifying sibling packages.

### Planned files and responsibilities

Create under the authorized product domains:

```text
src/gate1/__init__.py                         public, deliberately small exports
src/gate1/errors.py                            stable protocol/verification error codes
src/gate1/canonical.py                         canonical JSON bytes and SHA-256 helpers
src/gate1/types.py                             closed enums and frozen typed records
src/gate1/descriptors.py                       canonical identity projections, common envelope base, and descriptor validation
src/gate1/comparison.py                        treatment-axis and exhaustive pin validation
src/gate1/splits.py                            occurrence/revision/content/leakage graph and frozen split validation
src/gate1/lineage.py                           artifact lineage traversal and stage label firewall
src/gate1/accounting.py                        frozen unit population and one-disposition mapping
src/gate1/synthetic.py                         deterministic in-memory synthetic arm fixture producer
src/gate1/ranking.py                           label-free deterministic ranking over the declared candidate universe
src/gate1/evaluation.py                        downstream metrics, validity/outcome recomputation, report projection
src/gate1/artifacts.py                         closed registry, canonical serialization, refs, digests, run-root closure
src/gate1/verify.py                             independent fail-closed verifier; does not call runner orchestration
src/gate1/control.py                            mode-first synthetic-only control entry point
schemas/gate1/registry.v1.json                  closed artifact kinds and run-shape registry
schemas/gate1/capability_descriptor.v1.json     closed capability projection
schemas/gate1/comparison.v1.json                preregistration, treatment, pins, and allowed field roles
schemas/gate1/source_split.v1.json              separate source identities and leakage constraints
schemas/gate1/ranking_envelope.v1.json           label-free ranking stage envelope
schemas/gate1/candidate_envelope.v1.json         label-free candidate-production stage envelope
schemas/gate1/arm_output_envelope.v1.json        label-free arm-output stage envelope
schemas/gate1/evaluation_envelope.v1.json        downstream-only frozen label references
schemas/gate1/evaluation_inputs.v1.json           closed local synthetic label/judgment inputs
schemas/gate1/unit_disposition.v1.json           planned-unit identity and terminal disposition
schemas/gate1/frozen_population.v1.json           frozen evaluation-unit universe and denominator basis
schemas/gate1/evaluation_report.v1.json           downstream recomputed metrics and report projection
schemas/gate1/result.v1.json                     execution, validity, outcome, and synthetic nonclaims
schemas/gate1/artifact_manifest.v1.json          exact refs, schema versions, producers, and digests
tests/gate1/conftest.py                          local typed builders; no shared conftest edits
tests/gate1/unit/test_canonical.py               canonical serialization invariants
tests/gate1/unit/test_descriptors.py              descriptor closure and projection invariants
tests/gate1/unit/test_comparison.py               one-axis and pin adversaries
tests/gate1/unit/test_splits.py                   source/disjointness graph adversaries
tests/gate1/unit/test_lineage.py                  transitive label firewall and metamorphic identity
tests/gate1/unit/test_accounting.py               planned-unit bijection and denominator invariants
tests/gate1/unit/test_ranking_evaluation.py        synthetic ranking/evaluation stage separation
tests/gate1/unit/test_artifacts.py                 registry/serialization/closure invariants
tests/gate1/unit/test_verifier.py                  independent recomputation and forged artifacts
tests/gate1/unit/test_control.py                   pre-I/O fail-closed mode entrypoint
tests/gate1/integration/test_synthetic_roundtrip.py complete deterministic valid/invalid synthetic case
tests/gate1/fixtures/README.md                     fixture provenance and nonclaim statement
```

`config/gate1/**` is intentionally unused: schemas and explicit preregistration data are inputs, and one extra config surface would duplicate authorities. Do not add a CLI under `scripts/` or register a global verifier. Use `python -m gate1.control` only if the package entry point is needed; the tested callable API is `run_synthetic(spec, destination)`.

### Exact LOCAL/SYNTHETIC run closure

The initial `synthetic-v1` run shape contains exactly these fourteen files (this count is chosen for the current stage-partitioned artifact closure; it is not inherited from historical scaffolding):

```text
comparison.json
capability_descriptors.jsonl
source_split.json
frozen_population.json
ranking_inputs.jsonl
candidate_outputs.jsonl
arm_outputs.jsonl
ranked_outputs.jsonl
unit_dispositions.jsonl
frozen_evaluation_inputs.json
evaluation_envelope.json
evaluation_report.json
result.json
artifact_manifest.json
```

The shipped `registry.v1.json` defines this exact set, artifact kind/schema version, producer, parent/input refs, and stage for `synthetic-v1`; there are no undeclared optional extensions in this initial run shape. `frozen_evaluation_inputs.json` is downstream-only, schema-closed by `evaluation_inputs.v1.json`, and contains explicitly synthetic test labels plus references/digests needed for deterministic recomputation; it asserts no canonical label truth or real evidence. The ranking/input/candidate/arm-output artifacts have no label refs or label digests. `evaluation_report.json` is schema-validated and recomputed; `result.json` holds the three independent status fields and synthetic nonclaims. The root manifest lists and hashes the other thirteen artifacts using the Task 9 nonrecursive digest rule.

### Public interfaces, frozen for task boundaries

```python
Mode = Literal["SYNTHETIC"]
Disposition = Literal["SUCCEEDED", "FAILED", "OMITTED", "QUARANTINED"]
ExecutionStatus = Literal["SUCCEEDED", "FAILED", "NOT_RUN", "BLOCKED"]
Validity = Literal["VALID", "INVALID_PROTOCOL", "UNKNOWN"]
Outcome = Literal["PASS", "FAIL", "NO_CONCLUSION"]
ArtifactKind = Literal["COMPARISON", "CAPABILITY", "SOURCE_SPLIT", "RANKING", "EVALUATION", "DISPOSITIONS", "RESULT"]

validate_descriptor(raw: Mapping[str, object]) -> CapabilityDescriptor
validate_comparison(spec: ComparisonSpec, arms: Sequence[CapabilityDescriptor]) -> None
validate_split(split: FrozenSplit, relations: Sequence[SourceRelation]) -> None
validate_lineage(registry: ArtifactRegistry, root_ids: Sequence[str], stage: Stage) -> None
account_units(planned: Sequence[UnitId], rows: Sequence[UnitDisposition]) -> AccountingSummary
produce_synthetic_arms(spec: SyntheticSpec) -> tuple[RankingInput, ...]
ranking_identity(input: RankingInput) -> str
ranking_cache_identity(input: RankingInput) -> str
rank(input: RankingInput) -> SealedRankingArtifact
evaluate(ranking: SealedRankingArtifact, labels: FrozenLabels,
         rules: MetricRules, accounting: AccountingSummary,
         execution_status: ExecutionStatus) -> EvaluationReport
write_run(run: Gate1Run, destination: Path) -> ArtifactManifest
verify_run(root: Path) -> VerifiedRun
require_synthetic_mode(raw_mode: str) -> None
run_synthetic(spec: Mapping[str, object], destination: Path) -> VerifiedRun
```

All material types are frozen dataclasses or enums with explicit closed fields. `SourceOccurrenceId`, `SourceRevisionId`, `ByteIdentity`, `LeakageGroupId`, `ArtifactId`, `UnitId`, and `AttemptId` are distinct wrappers/validated string types. `MATCHED` relations create graph edges only when the preregistration names that exact relation class and its evidence/threshold rule. The synthetic fixture is deterministic data arithmetic, not a model or provider adapter.

## Task Plan

### Task 1: Closed domain types, status namespaces, and canonical bytes

**Dependencies:** none. **Concurrency class:** serial foundation. **Writer-owned paths:** `src/gate1/{__init__.py,errors.py,canonical.py,types.py}`, `schemas/gate1/result.v1.json`, `tests/gate1/{conftest.py,unit/test_canonical.py}`. No other task writes these paths.

**Files:**
- Create the seven source/schema/test files above (four Python source files, one schema, and two test support files).
- Modify: none.
- Test: `tests/gate1/unit/test_canonical.py`.

**Interfaces:**
- Consumes: Python stdlib, current canonical vocabularies read-only.
- Produces: `canonical_json_bytes(value) -> bytes`, `sha256_hex(value) -> str`, closed `Gate1Error(code, detail)`, and domain enums/IDs used by Tasks 2–13.

- [ ] **Step 1: Write the failing behavior tests.** First create importable minimal package/modules and schema/test support; `canonical_json_bytes` is a scaffold returning `b""` so imports succeed and behavioral RED is deterministic. Then add `test_canonical_json_is_utf8_sorted_compact_and_stable`, `test_canonical_rejects_nan_and_non_string_keys`, `test_status_namespaces_do_not_alias_disposition_and_stage_status`, and `test_result_schema_keeps_three_statuses_independent`. The exact essential assertion is `assert canonical_json_bytes({"b": 2, "a": "é"}) == b'{"a":"\xc3\xa9","b":2}'`; NaN/non-string keys assert `NON_CANONICAL_VALUE`; `NOT_OBSERVED` must fail evidence-class enum validation.

```python
def test_canonical_json_is_utf8_sorted_compact_and_stable():
    assert canonical_json_bytes({"b": 2, "a": "é"}) == b'{"a":"\xc3\xa9","b":2}'
```

- [ ] **Step 2: Prove behavioral RED.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical.py -q`. Expected: the importable bootstrap runs and the canonical-byte assertion fails because the scaffold does not encode the sorted UTF-8 representation. If imports/pytest fail, recover the routine environment under v4, then rerun; that failure is not RED.
- [ ] **Step 3: Implement the minimum.** Add explicit status enums, validated ID wrappers, closed error codes, sorted compact UTF-8 JSON encoding with `allow_nan=False`, duplicate-key rejection in parser, and digesting of exact canonical bytes. JSONL requires one canonical JSON value plus exactly one LF per row; reject CRLF, blank/trailing rows, duplicate keys, and noncanonical row bytes. Do not accept generic dataclass serialization with undeclared fields.
- [ ] **Step 4: GREEN and focused regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical.py tests/gate0/unit -q`; expected: Gate-1 canonical tests pass and current Gate-0 unit tests remain unchanged/pass.
- [ ] **Step 5: Commit.** `git add src/gate1/__init__.py src/gate1/errors.py src/gate1/canonical.py src/gate1/types.py schemas/gate1/result.v1.json tests/gate1/conftest.py tests/gate1/unit/test_canonical.py && git commit -m "feat(gate1): add closed domain and canonical types"`.

### Task 2: Capability descriptor projection and common-envelope schemas

**Dependencies:** Task 1. **Concurrency class:** after Task 1; Task 3 waits for this task’s frozen material-field catalogue. **Writer-owned paths:** `src/gate1/descriptors.py`, `schemas/gate1/capability_descriptor.v1.json`, `schemas/gate1/ranking_envelope.v1.json`, `schemas/gate1/candidate_envelope.v1.json`, `schemas/gate1/arm_output_envelope.v1.json`, `schemas/gate1/evaluation_envelope.v1.json`, `schemas/gate1/evaluation_inputs.v1.json`, `tests/gate1/unit/test_descriptors.py`.

**Files:**
- Create: listed writer-owned files.
- Modify: none.
- Test: `tests/gate1/unit/test_descriptors.py`.

**Interfaces:**
- Consumes: Task 1 IDs/enums/canonical helpers; canonical contracts as read-only authority.
- Produces: `CapabilityDescriptor`, `CommonEnvelope`, `RankingEnvelope`, `CandidateEnvelope`, `ArmOutputEnvelope`, `EvaluationEnvelope`, `validate_descriptor`, and explicit `to_canonical_projection()`. The common fields are comparison/protocol, arm, capability, typed source/revision/split/query, non-label execution inputs, run/attempt/invocation, exact policy decision refs, output artifact refs, namespaced execution/provider status, coverage/failure refs, and observed resource refs.

- [ ] **Step 1: Write tests.** Bootstrap schema/module/test imports, then add `test_descriptor_requires_capability_revision_and_tagged_modalities`, `test_descriptor_rejects_missing_operation_or_config_digest`, `test_closed_descriptor_rejects_unknown_field`, `test_unobserved_runtime_backend_and_timing_remain_unresolved`, `test_synthetic_fixture_cannot_claim_resolved_provider_or_measured_timing`, `test_provider_family_does_not_imply_operation_support`, `test_descriptor_provenance_refs_are_typed_and_resolvable`, `test_descriptor_references_canonical_space_without_redefining_it`, and `test_each_pre_evaluation_envelope_rejects_label_fields_and_label_refs`. Parameterize resolved claims across provider/model/backend/runtime/API/timing/validation evidence. Evaluation envelope alone binds labels after ranking is sealed. Essential oracle: `assert validate_descriptor(raw).runtime_status == "NOT_OBSERVED"` and `assert set(raw) <= ALLOWED_DESCRIPTOR_FIELDS`.

```python
def test_unobserved_runtime_backend_and_timing_remain_unresolved():
    with pytest.raises(Gate1Error, match="SYNTHETIC_RESOLUTION_FORBIDDEN"):
        validate_descriptor(synthetic_descriptor(resolved_backend="vendor-x"))
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_descriptors.py -q`. Expected: bootstrap imports succeed and the first missing required-field assertion fails behaviorally, never with `ModuleNotFoundError` or collection error.
- [ ] **Step 3: Implement.** Define exact allowed descriptor keys and tagged modality fields, requested versus resolved identities and observation state, config digest, policy-reference location (run/comparison, never treatment), and typed source/provenance refs. Keep ranking, candidate, arm-output, and downstream evaluation envelope variants separate. Validate schema and runtime projection without asserting provider-family capability.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_descriptors.py tests/gate1/unit/test_canonical.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/descriptors.py schemas/gate1/capability_descriptor.v1.json schemas/gate1/ranking_envelope.v1.json schemas/gate1/candidate_envelope.v1.json schemas/gate1/arm_output_envelope.v1.json schemas/gate1/evaluation_envelope.v1.json schemas/gate1/evaluation_inputs.v1.json tests/gate1/unit/test_descriptors.py && git commit -m "feat(gate1): define projected capability envelopes"`.

### Task 3: Preregistered comparison types and pinned-control schema

**Dependencies:** Tasks 1–2. **Concurrency class:** serial after descriptor catalogue is frozen; then independent of Tasks 4 and 6. **Writer-owned paths:** `src/gate1/comparison.py`, `schemas/gate1/comparison.v1.json`, `tests/gate1/unit/test_comparison.py`.

**Files:**
- Create: listed writer-owned files.
- Modify: none.
- Test: `tests/gate1/unit/test_comparison.py`.

**Interfaces:**
- Consumes: Task 1 types and Task 2’s frozen descriptor field catalogue.
- Produces: `ComparisonSpec`, `TreatmentAxis`, `PinnedControls`, `validate_comparison(spec, arms)`, and `material_projection(descriptor)`.

- [ ] **Step 1: Write tests.** Parameterize Bootstrap imports/schema, then test two axes, non-varying axis, omitted pin, opaque-ID/digest hiding, policy/auth treatment, arm/path/order/record treatment, generic compound bypass, incompatible space/representation, unequal measured observations without pin failure, and applicable model/runtime/backend/config identity as treatment. Assert normalized underlying material projections and complete drift fields. Each asserts a named `Gate1Error` code and the full offending field set. Essential oracle: `with pytest.raises(Gate1Error, match="UNDECLARED_MATERIAL_DRIFT"): validate_comparison(spec, arms)`.

```python
def test_omitted_pin_does_not_hide_material_drift():
    with pytest.raises(Gate1Error, match="UNDECLARED_MATERIAL_DRIFT"):
        validate_comparison(spec_without_preprocess_pin, arms_with_different_preprocessing)
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_comparison.py -q`. Expected: bootstrap imports succeed; `validate_comparison` fails the material-drift assertion behaviorally. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Declare a closed allowlist of material fields and non-treatment identity/authorization fields. Require one axis with at least two values, compare complete normalized material projections across every preregistered arm, and require a pin for every non-axis material value. Validate every pin against every arm. Requested/resolved model/runtime/backend/configuration may be a treatment only if expressly allowed and applicable. Treat measured latency, wall-clock, memory, and runtime resources as observations/outcomes, not numeric pins by default. Compound mode is not a flag in the schema or validator.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_comparison.py tests/gate1/unit/test_descriptors.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/comparison.py schemas/gate1/comparison.v1.json tests/gate1/unit/test_comparison.py && git commit -m "feat(gate1): enforce one-axis pinned comparisons"`.

### Task 4: Source occurrence, revision, byte identity, and split validation

**Dependencies:** Task 1. **Concurrency class:** independent after Task 1; integrate before Tasks 6 and 11. **Writer-owned paths:** `src/gate1/splits.py`, `schemas/gate1/source_split.v1.json`, `tests/gate1/unit/test_splits.py`.

**Files:**
- Create: listed writer-owned files.
- Modify: none.
- Test: `tests/gate1/unit/test_splits.py`.

**Interfaces:**
- Consumes: Task 1 `SourceOccurrenceId`, `SourceRevisionId`, `ByteIdentity`, `LeakageGroupId`, relation/evidence vocabularies.
- Produces: `FrozenSplit`, `SourceRelation`, `validate_split(split, relations)`, and `validate_frozen_split_unchanged(frozen_digest, current_relations)`.

- [ ] **Step 1: Write tests.** `test_same_exact_byte_triple_cross_split_is_rejected` hashes `(algorithm,digest,byte_count)` and expects overlap rejection; `test_same_revision_and_occurrence_are_distinct_from_byte_identity` proves IDs do not imply equal bytes; `test_declared_leakage_group_crossing_split_is_rejected`; `test_matched_without_preregistered_edge_does_not_merge_sources`; `test_matched_edge_requires_preregistered_class_evidence_threshold_and_review_rule`; `test_byte_identity_does_not_establish_custody_or_canonicality`; `test_matched_never_implies_source_identity_canonicality_deletion_demotion_exclusion_or_scheduler_skip`; `test_new_qualifying_edge_after_freeze_invalidates_split_without_reallocation`; `test_unknown_identity_evidence_fails_closed`; `test_contradictory_identity_evidence_fails_closed`; `test_split_membership_is_complete_unique_and_all_refs_resolve`. Use small in-memory records and exact expected graph components. Essential oracle: `assert split.source_ids == frozen_membership` after invalidation; validation raises instead of reallocating.

```python
def test_same_exact_byte_triple_cross_split_is_rejected():
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(split, [same_byte_identity_in_dev_and_eval])
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_splits.py -q`. Expected: scaffold imports succeed and a cross-split link is incorrectly accepted. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Keep occurrence, revision, byte identity, and leakage group as separate typed fields. Build edges only for exact byte equality, explicitly declared leakage-group membership, and separately preregistered non-leakage constraints. A MATCHED edge requires the preregistered relation class plus its evidence, threshold, and review rule. Digest equality does not establish custody or canonicality. Refuse unknown/conflicting evidence for a claim of disjointness. Freeze the edge set/digest; any newly qualifying edge after freeze marks that split version invalid; never auto-reallocate, delete, demote, exclude, or scheduler-skip a source.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_splits.py tests/gate1/unit/test_canonical.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/splits.py schemas/gate1/source_split.v1.json tests/gate1/unit/test_splits.py && git commit -m "feat(gate1): validate frozen source splits"`.

### Task 5: Artifact lineage graph and label firewall

**Dependencies:** Tasks 1–2. **Concurrency class:** independent after envelope types are frozen. **Writer-owned paths:** `src/gate1/lineage.py`, `tests/gate1/unit/test_lineage.py`.

**Files:**
- Create: listed writer-owned files.
- Modify: none.
- Test: `tests/gate1/unit/test_lineage.py`.

**Interfaces:**
- Consumes: Task 1 artifact IDs/types; Task 2 stage envelopes.
- Produces: closed `ArtifactRef`, `ArtifactNode`, `ArtifactRegistry` protocol; `validate_lineage(registry, root_ids, stage)` resolving every parent and input transitively.

- [ ] **Step 1: Bootstrap, then write tests.** Create importable module/test scaffolds and add `test_pre_evaluation_stages_reject_label_on_every_channel`, parameterized across ranking/candidate/arm-output × direct field/envelope/intermediate lineage/artifact identity/digest preimage/cache identity; every label/judgment/reviewer/adjudication/label-version/metric/report contaminant raises `LABEL_FIREWALL_VIOLATION`. Also test nested aliases, evaluation envelope references sealed ranking, and two post-seal label versions leave ranking bytes/digest/identity unchanged. Candidate-production, arm-execution-input, and arm-output seal boundaries must invoke lineage validation before inputs are passed or outputs are returned/persisted. Ranker signature and injected-input tests belong to Task 7.

```python
def test_transitive_label_ref_is_rejected_through_intermediate():
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry_with_rank_to_transform_to_judgment, ["rank-1"], Stage.RANKING)
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_lineage.py -q`. Expected: scaffold imports succeed and the transitive-label input is incorrectly accepted. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Resolve actual typed artifact identities and all transitive `input_refs`; reject dangling/cyclic references and any evaluation-only class in ranking/candidate/arm-output lineage, envelope fields, identity, digest inputs, or cache identity. Permit labels/judgments/reviewer/adjudication only in the evaluation stage after sealed ranking. Do not infer safety from filenames or function signatures. Require downstream envelope attachment to leave sealed bytes, digest, and identity untouched.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_lineage.py tests/gate1/unit/test_descriptors.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/lineage.py tests/gate1/unit/test_lineage.py && git commit -m "feat(gate1): enforce downstream-only label lineage"`.

### Task 6: Frozen evaluation population and explicit unit accounting

**Dependencies:** Task 1. **Concurrency class:** independent after Task 1; integrate before evaluation/verifier. **Writer-owned paths:** `src/gate1/accounting.py`, `schemas/gate1/unit_disposition.v1.json`, `schemas/gate1/frozen_population.v1.json`, `tests/gate1/unit/test_accounting.py`.

**Files:**
- Create: listed writer-owned files.
- Modify: none.
- Test: `tests/gate1/unit/test_accounting.py`.

**Interfaces:**
- Consumes: Task 1 `UnitId`, `AttemptId`, `Disposition`.
- Produces: `FrozenPopulation(ids, digest)`, `UnitDisposition`, `AccountingSummary`, `account_units(planned, rows)`, and distinct query-quality and operational-coverage denominator fields.

- [ ] **Step 1: Write tests.** `test_every_planned_unit_has_one_terminal_disposition`; `test_missing_duplicate_and_unplanned_unit_rejected`; `test_balanced_missing_plus_duplicate_is_rejected_before_count_conservation`; `test_multiply_classified_unit_is_rejected`; `test_failed_attempt_does_not_leave_units_unaccounted`; `test_failure_does_not_shrink_frozen_denominator`; `test_omitted_is_not_measured_zero`; `test_quarantined_is_not_ordinary_omission`; `test_quality_and_operational_denominators_are_distinct` uses four queries and eight planned invocation slots and asserts distinct denominators 4 and 8. Unit IDs are scoped by comparison, arm, and unit. Retries yield one final disposition row per frozen unit referring to the terminal attempt. Essential oracle: `Counter(row.unit_id for row in rows) == Counter(planned)` and `len(planned) == frozen_denominator`, before any aggregate equation. Dispositions are exactly `SUCCEEDED`, `FAILED`, `OMITTED`, or `QUARANTINED`; each non-success has explicit reason/provenance. These names do not enter canonical stage status. Essential oracle: `assert Counter(r.unit_id for r in rows) == Counter(planned)` before denominator/count checks.

```python
def test_balanced_missing_plus_duplicate_is_rejected_before_count_conservation():
    with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
        account_units(["u1", "u2"], [row("u1"), row("u1")])
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_accounting.py -q`. Expected: scaffold imports succeed and the balanced missing/duplicate population is incorrectly accepted. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Freeze sorted unique unit IDs and digest before run; enforce a one-to-one row mapping; calculate fixed quality and operational denominators separately; keep attempt execution status independent. A quarantine resulting from protocol invalidation is not reclassified as an ordinary omission. Never impute omitted as zero.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_accounting.py tests/gate1/unit/test_splits.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/accounting.py schemas/gate1/unit_disposition.v1.json schemas/gate1/frozen_population.v1.json tests/gate1/unit/test_accounting.py && git commit -m "feat(gate1): conserve frozen evaluation units"`.

### Task 7: Deterministic synthetic arm and label-free ranking

**Dependencies:** Tasks 1–3 and 5. **Concurrency class:** sequential after Tasks 2, 3, and 5; Task 8 then extends the same test file. **Writer-owned paths:** `src/gate1/synthetic.py`, `src/gate1/ranking.py`, `tests/gate1/unit/test_ranking_evaluation.py` (ranking portion only; Task 8 adds evaluation tests to same file after sequential integration).

**Files:**
- Create: the two source modules and `tests/gate1/unit/test_ranking_evaluation.py`.
- Modify: none.
- Test: ranking section of the named file.

**Interfaces:**
- Consumes: validated descriptors/comparison, fixed non-label synthetic records, source split IDs.
- Produces: `RankingInput`, `SealedRankingArtifact`, `produce_synthetic_arms(spec)`, `rank(input)`. The ranker accepts no label/evaluation envelope.

- [ ] **Step 1: Write tests.** `test_synthetic_arm_outputs_are_repeatable`; `test_ranker_uses_frozen_candidate_universe_and_tie_order`; `test_ranker_has_no_label_parameter`; `test_rank_input_rejects_eval_envelope_and_label_ref`; `test_ranking_identity_preimage_excludes_label_digest`; `test_ranking_cache_identity_excludes_label_digest`; `test_synthetic_provider_shaped_descriptor_does_not_resolve_provider`; `test_measured_resources_are_outcomes_not_ranker_controls`. Core assertion: identical synthetic non-label inputs yield byte-identical sealed ranking outputs and digest; changing labels cannot be passed or referenced. Essential oracle: `assert rank(input_a).canonical_bytes == rank(input_b).canonical_bytes` and `ranking_cache_identity(input_a) == ranking_cache_identity(input_b)` for equal frozen inputs; label digests are not accepted fields for either identity projection. No cache backend is created.

```python
def test_rank_input_rejects_eval_envelope_and_label_ref():
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        rank(input_with_evaluation_envelope)
```


- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_ranking_evaluation.py -q`. Expected: scaffold imports succeed and injected evaluation/label input is accepted or deterministic ranking assertion fails. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Use explicit in-memory deterministic records and a declared candidate/query universe. Implement a transparent ranking rule sufficient for exercising recomputation (deterministic vector dot product or fixed fixture scores); do not fetch/load a model and do not call it a real capability. Apply a deterministic tie break using candidate identity. Seal canonical ranking bytes before evaluation inputs exist.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_ranking_evaluation.py tests/gate1/unit/test_lineage.py -q`; expected ranking tests and firewall tests pass.
- [ ] **Step 5: Commit.** `git add src/gate1/synthetic.py src/gate1/ranking.py tests/gate1/unit/test_ranking_evaluation.py && git commit -m "feat(gate1): add deterministic synthetic ranking"`.

### Task 8: Downstream metrics and validity/outcome recomputation

**Dependencies:** Tasks 1, 5–7. **Concurrency class:** sequential after Task 7 because it extends the shared ranking/evaluation test file and consumes sealed ranking type. **Writer-owned paths:** `src/gate1/evaluation.py`, `schemas/gate1/evaluation_report.v1.json`, `tests/gate1/unit/test_ranking_evaluation.py`.

**Files:**
- Create: `src/gate1/evaluation.py`, `schemas/gate1/evaluation_report.v1.json`.
- Modify: `tests/gate1/unit/test_ranking_evaluation.py` (evaluation section only).
- Test: same test file.

**Interfaces:**
- Consumes: sealed ranking, frozen labels/judgments, explicit metric rules, accounting summary.
- Produces: `EvaluationReport`, `recompute_outcome(execution_status, validity, rules, metrics)`, `evaluate(ranking, labels, rules, accounting, execution_status)`; outcome text is generated from enums, never trusted as an input.

- [ ] **Step 1: Write tests.** `test_invalid_protocol_cannot_emit_pass_or_conclusion`; `test_valid_negative_result_is_valid_fail`; `test_valid_execution_failure_can_remain_valid_fail`; `test_missing_prerequisite_is_not_run_not_quality_fail`; `test_unknown_validity_fails_closed`; `test_pure_recomputation_does_not_accept_caller_conclusion`; `test_label_revision_changes_evaluation_result_without_reranking`. Assertions: invalid => `NO_CONCLUSION`; valid completed threshold miss => `VALID` plus `FAIL`; a fully accounted `FAILED + VALID` execution/resource failure may yield `VALID` plus `FAIL` under its frozen failure rule and never `PASS`; absent prerequisite => `NOT_RUN`/`BLOCKED` without a quality failure; unknown validity raises `UNKNOWN_VALIDITY`. Essential oracle: `assert recompute_outcome("NOT_RUN", "VALID", rule, metrics).outcome == "NO_CONCLUSION"` and invalid completed runs cannot yield `PASS`.
```python
def test_valid_negative_result_is_valid_fail():
    result = recompute_outcome("SUCCEEDED", "VALID", rule, below_threshold_metrics)
    assert (result.validity, result.outcome) == ("VALID", "FAIL")
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_ranking_evaluation.py -q`. Expected: scaffold imports succeed and the execution/validity/outcome state-matrix assertion fails behaviorally. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Compute metrics over the declared fixed unit set and explicit missingness rules. Apply the closed state matrix: `SUCCEEDED + VALID` may yield `PASS` or `FAIL` by preregistered rule; `FAILED + VALID` may yield `FAIL` when the frozen failure rule and complete accounting make it admissible negative evidence, and can never yield `PASS`; `SUCCEEDED or FAILED + INVALID_PROTOCOL` yields `NO_CONCLUSION`; `NOT_RUN` or `BLOCKED` yields no quality outcome; unknown status/validity yields verifier rejection. Keep fields independent and never emit winner/promotion decisions. The pure API accepts no caller-supplied conclusion or free-text aggregate; persisted report forgery belongs to Task 10.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_ranking_evaluation.py tests/gate1/unit/test_accounting.py -q`; expected pass.
- [ ] **Step 5: Commit.** `git add src/gate1/evaluation.py schemas/gate1/evaluation_report.v1.json tests/gate1/unit/test_ranking_evaluation.py && git commit -m "feat(gate1): recompute downstream outcomes"`.

### Task 9: Closed artifact registry, serialization, and exact run-root closure

**Dependencies:** Tasks 1–8. **Concurrency class:** serial integration foundation for verifier. **Writer-owned paths:** `src/gate1/artifacts.py`, `schemas/gate1/registry.v1.json`, `schemas/gate1/artifact_manifest.v1.json`, `tests/gate1/unit/test_artifacts.py`.

**Files:**
- Create: `src/gate1/artifacts.py`, both listed schemas, artifact tests.
- Modify: none. Task 3 is sole owner of comparison schema; this registry references it read-only.
- Test: `tests/gate1/unit/test_artifacts.py`.

**Interfaces:**
- Consumes: all typed Gate-1 payloads and canonical serializer.
- Produces: closed versioned `ArtifactRegistry`, `ArtifactManifest`, `write_run(run, destination)`, and `load_closed_run(root)` with unique IDs, parent/input refs, producer attempt, schema version, digest, and declared required/optional status.

- [ ] **Step 1: Bootstrap, then write tests.** Bootstrap module/schema/test imports. Add `test_synthetic_v1_registry_has_exact_fourteen_artifacts` asserts `set(registry.expected_paths) == {"comparison.json", "capability_descriptors.jsonl", "source_split.json", "frozen_population.json", "ranking_inputs.jsonl", "candidate_outputs.jsonl", "arm_outputs.jsonl", "ranked_outputs.jsonl", "unit_dispositions.jsonl", "frozen_evaluation_inputs.json", "evaluation_envelope.json", "evaluation_report.json", "result.json", "artifact_manifest.json"}`; `test_registry_requires_every_declared_artifact`; `test_missing_required_and_unexpected_file_or_directory_rejected`; `test_canonical_serialization_digest_and_reference_integrity`; `test_duplicate_and_dangling_identity_rejected`; `test_unsupported_schema_version_rejected`; `test_noncanonical_json_and_jsonl_rejected`; `test_duplicate_json_keys_and_trailing_data_rejected`; and `test_exact_walk_matches_manifest_path_set_including_symlinks_and_empty_dirs`. The code-shipped `schemas/gate1/registry.v1.json` is the root trust anchor; the verifier never trusts a registry supplied by the run directory. The manifest digest excludes its own digest field and is separately framed by the registry digest. Compare full filesystem walk (relative path and file/directory type) against the registry-derived exact path set. Create only a hand-authored synthetic test manifest, not a benchmark execution. Essential oracle: `assert set(walk_run_root(root)) == registry_expected_paths(manifest)` including directory/file types.

```python
def test_missing_required_and_unexpected_file_or_directory_rejected(tmp_path):
    remove_required_artifact(tmp_path)
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(tmp_path)
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_artifacts.py -q`. Expected: scaffold imports succeed and an undeclared path or noncanonical byte stream is accepted. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Registry determines exact expected files and schema versions. Serialize through Task 1 canonical bytes, verify SHA-256 over exact bytes and reference closure, reject symlinks, every undeclared file/directory including empty nested directories, and duplicate IDs. Write atomically only within the supplied synthetic destination; validation happens before final rename.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_artifacts.py tests/gate1/unit/test_canonical.py -q`; expected pass.
- [ ] **Step 5: Commit.** `git add src/gate1/artifacts.py schemas/gate1/registry.v1.json schemas/gate1/artifact_manifest.v1.json tests/gate1/unit/test_artifacts.py && git commit -m "feat(gate1): close synthetic artifact registry"`.

### Task 10: Independent verifier and semantic recomputation

**Dependencies:** Tasks 1–9. **Concurrency class:** serial verifier owner; read-only oracle review may occur concurrently. **Writer-owned paths:** `src/gate1/verify.py`, `tests/gate1/unit/test_verifier.py`.

**Files:**
- Create: `src/gate1/verify.py` and `tests/gate1/unit/test_verifier.py`.
- Modify: none.
- Test: `tests/gate1/unit/test_verifier.py`.

**Interfaces:**
- Consumes: `load_closed_run`, schemas, comparison/split/lineage/accounting validators, separately implemented verifier-side ranking/metric/report formulas.
- Produces: `verify_run(root) -> VerifiedRun`, returning typed `artifact_bytes`, verified report, and manifest projection or stable failure code. It parses persisted artifacts and recomputes from them; it does not trust the runner’s in-memory report or call runner orchestration.

- [ ] **Step 1: Write tests.** `test_forged_ranking_rejected_after_digest_recomputed`; `test_forged_metric_and_report_rejected`; `test_forged_persisted_aggregate_conclusion_rejected`; `test_semantic_forgery_still_rejected_when_outer_digest_recomputed`; `test_missing_required_artifact_and_unexpected_artifact_rejected`; `test_dangling_reference_rejected`; `test_comparison_split_label_accounting_and_frozen_denominator_revalidated`; `test_invalid_protocol_cannot_verify_pass_or_winner`; `test_synthetic_nonclaims_reject_real_performance_claims`; `test_not_observed_rejected_as_evidence_class`; `test_real_and_unknown_persisted_mode_rejected`. Mutate a valid persisted report/conclusion, evaluation report, or ranking artifact, recompute every affected outer SHA and manifest SHA, then require semantic recomputation mismatch rather than digest mismatch. Also change producer and evaluator output to a self-consistent wrong value while leaving frozen inputs/rules unchanged; the verifier’s separate formula must reject it.

```python
def test_semantic_forgery_still_rejected_when_outer_digest_recomputed(run_root):
    forge_report_and_recompute_all_digests(run_root)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(run_root)
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_verifier.py -q`. Expected: scaffold imports succeed and a semantically forged artifact with recomputed digests is accepted. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Load only exact closed-run files; validate schema/version, canonical bytes, digests/refs, descriptor/comparison, split, transitive label firewall, frozen unit mapping, denominators, and status. Independently recompute rankings from frozen non-label inputs, metrics from rankings plus downstream labels, and report fields from verified validity/rules using verifier-owned formulas, not producer/evaluator result functions. Reject free-text conclusions inconsistent with recomputed enum state. Do not call the producer or trust its summaries.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_verifier.py tests/gate1/unit/test_artifacts.py tests/gate1/unit/test_lineage.py -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/verify.py tests/gate1/unit/test_verifier.py && git commit -m "feat(gate1): independently verify run semantics"`.

### Task 11: Synthetic-only mode-first control entry point

**Dependencies:** Tasks 1 and 9–10. **Concurrency class:** serial control-boundary owner. **Writer-owned paths:** `src/gate1/control.py`, `tests/gate1/unit/test_control.py`.

**Files:**
- Create: listed control/test files.
- Modify: none.
- Test: `tests/gate1/unit/test_control.py`.

**Interfaces:**
- Consumes: typed synthetic spec, filesystem destination, synthetic producer and verifier.
- Produces: `require_synthetic_mode(raw_mode) -> None`; it rejects non-SYNTHETIC before any path or effect. Task 12 composes the runner after this guard.

- [ ] **Step 1: Write tests.** `test_real_mode_rejected_before_input_open_and_output_creation`; `test_unknown_mode_rejected_before_input_open_and_output_creation`; `test_real_mode_rejected_before_provider_or_model_resolution`; `test_provider_sdk_imports_unreachable_from_control`; `test_synthetic_mode_parks_real_prerequisite_not_observed`. Instrument `builtins.open`, `Path.resolve/stat/exists/read_bytes/mkdir`, input reader, output construction/write, provider/model resolver/loading, and socket/request creation; use a `sys.meta_path` import blocker and isolated subprocess closure check for SDK namespaces so any Gate-1-triggered side effect increments a counter; invalid mode must return/raise before every counter and leave a nonexistent destination untouched (use the saved original `exists` only after counters are inspected).

```python
@pytest.mark.parametrize("mode", ["REAL", "FUTURE"] )
def test_non_synthetic_mode_has_no_path_side_effect(mode, sentinels, missing_output, original_exists):
    with pytest.raises(Gate1Error, match="MODE_OUT_OF_SCOPE"):
        require_synthetic_mode(mode)
    assert sentinels.calls == 0
    assert original_exists(missing_output) is False
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/unit/test_control.py -q`. Expected: scaffold imports succeed and REAL mode trips an instrumented path/filesystem side effect or is not rejected. Import/collection failure is not RED.
- [ ] **Step 3: Implement.** Accept the single exact enum `SYNTHETIC`; reject `REAL`, malformed, and future strings before resolving paths, creating directories, loading dependencies, or consulting Gate-0 SHAs. No eligibility validator, provider resolver, model loader, or network client is implemented or imported. Record any real prerequisite as `NOT_OBSERVED`/`PARKED` only. The guard has no SHA, Git object, or eligibility input. Task 12 verifies that arbitrary/fabricated/continuation SHA fields and existing object IDs cannot unlock its closed synthetic request contract.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_control.py tests/gate1/unit/test_verifier.py -q`; expected pass.
- [ ] **Step 5: Commit.** `git add src/gate1/control.py tests/gate1/unit/test_control.py && git commit -m "feat(gate1): fail closed outside synthetic mode"`.

### Task 12: End-to-end deterministic synthetic round trip

**Dependencies:** Tasks 1–11. **Concurrency class:** serial integration. **Writer-owned paths:** `src/gate1/control.py` (sequential extension after Task 11), `tests/gate1/integration/test_synthetic_roundtrip.py`, `tests/gate1/fixtures/README.md`.

**Files:**
- Create: integration test and fixture README.
- Modify: `src/gate1/control.py` by adding the runner composition only after Task 11 commits the mode guard.
- Test: `tests/gate1/integration/test_synthetic_roundtrip.py`.

**Interfaces:**
- Consumes: public control and independent verifier APIs.
- Produces: `run_synthetic(spec: Mapping[str, object], destination: Path) -> VerifiedRun`, composing `require_synthetic_mode`, the local synthetic producer, downstream evaluator, artifact writer, and independent verifier. It also produces a deterministic `tmp_path` round trip only in tests.

- [ ] **Step 1: Write test.** `test_valid_synthetic_run_is_repeatable_and_verifiable` runs the same frozen synthetic spec into two temporary roots, asserts exact artifact-set equality, byte/digest identity for ranking artifacts, recomputed report equality, and no winner/promotion claim. `test_evaluation_revision_does_not_change_sealed_ranking` invokes evaluation twice over one sealed ranking using label bundles v1/v2, asserts ranking bytes/digest/identity equality and changed evaluation output, writes both roots, then independently verifies both without rewriting rankings. Add `test_real_or_unknown_mode_with_any_gate0_sha_is_rejected_before_path_access` with REAL/unknown mode and SHA values for arbitrary 40-hex, fabricated 40-hex, an existing Git object, and continuation base; add `test_no_historical_real_eligibility_symbol_is_imported`. The closed synthetic request has no accepted real-eligibility field, and the mode check occurs before input/path resolution.

```python
def test_valid_synthetic_run_is_repeatable_and_verifiable(tmp_path):
    left = run_synthetic(spec, tmp_path / "left")
    right = run_synthetic(spec, tmp_path / "right")
    assert left.artifact_bytes[ArtifactKind.RANKING] == right.artifact_bytes[ArtifactKind.RANKING]
    assert "winner" not in left.report
```

- [ ] **Step 2: RED.** `PYTHONPATH=src python -m pytest tests/gate1/integration/test_synthetic_roundtrip.py::test_valid_synthetic_run_is_repeatable_and_verifiable -q`. Expected: all imports succeed, but the integration test fails because Task 11 has only the mode guard and the producer/evaluator/artifact/verifier composition is not yet implemented.
- [ ] **Step 3: Implement.** Add `run_synthetic` orchestration in `src/gate1/control.py`, after calling the mode guard before any path access. Connect the pure producer, downstream evaluation, artifact writer, and independent verifier without sharing mutable report objects. Persist only synthetic records under `tmp_path`; mark runtime/provider/model observations `NOT_OBSERVED` and claim class synthetic.
- [ ] **Step 4: GREEN/regression.** Run `PYTHONPATH=src python -m pytest tests/gate1/integration/test_synthetic_roundtrip.py tests/gate1/unit -q`; expected all pass.
- [ ] **Step 5: Commit.** `git add src/gate1/control.py tests/gate1/integration/test_synthetic_roundtrip.py tests/gate1/fixtures/README.md && git commit -m "test(gate1): verify synthetic artifact round trip"`.

### Task 13: Whole-package verification and Root-E handoff

**Dependencies:** Tasks 1–12. **Concurrency class:** serial root integration; read-only verification may be parallel, no code writers. **Writer-owned paths:** none.

**Files:**
- Create: none unless an in-domain test is missing and separately assigned.
- Modify: none.
- Test: all `tests/gate1/**` plus applicable repository validation commands.

**Interfaces:**
- Consumes: complete Gate-1 implementation and verified synthetic fixture.
- Produces: exact commit/path/test handoff and `PRODUCED_CONTRACT_DELTA` for the verifier allowlist plus any additional delta. This is implementation verification, not scientific certification, readiness certification, benchmark, winner, or promotion.

- [ ] **Step 1: Run focused Gate-1 suite.** `PYTHONPATH=src python -m pytest tests/gate1 -q`; expected complete pass with no external runtime/network/media requirement.
- [ ] **Step 2: Run repository workspace verifier and secret audit.** Run exact command `bash scripts/verify-workspace.sh`; its tracked-file high-confidence secret scan is included. Record the expected `src/gate1/**` source-allowlist failure as `PRODUCED_CONTRACT_DELTA`, separately from unrelated checkout baseline failures. No secrets, generated media, ignored caches, or unrelated state enter commits.
- [ ] **Step 3: Freeze the implementation audit baseline and check write/claim boundaries.** At the separate owner authorization that starts implementation, record `IMPLEMENTATION_START_HEAD=<exact owner-approved Root-E plan head>` and `APPROVED_PLAN_BLOB=<plan blob frozen at that approval>`. Then run `git diff --name-only "$IMPLEMENTATION_START_HEAD"..HEAD` plus working tree and require implementation-era changes only within `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, and `config/gate1/**` only when actually authorized/used. Separately verify the planning artifacts remain byte-identical to `APPROVED_SPEC_BLOB=aee89d889cc1d699e07a1d660be88c1cb0de973e` and the owner-frozen `APPROVED_PLAN_BLOB`; do not substitute the product base or this pre-review plan blob for either value. Keep `PRODUCT_BASE=d3b477db97541d7cd2775e7c42381eb4875de519` as lineage/reference only. Check sibling/shared paths remain byte-identical; a needed shared change is returned as `PRODUCED_CONTRACT_DELTA`, not edited. Search Gate-1 schemas/code/fixtures for `REAL` branches, provider/network imports, label refs before ranking, winner/promotion language, and evidence-class drift; tests must prove each forbidden entrypoint is unreachable.
- [ ] **Step 4: Independently verify.** Run exact test command `PYTHONPATH=src python -m pytest tests/gate1/unit/test_verifier.py tests/gate1/integration/test_synthetic_roundtrip.py -q`; expected deterministic synthetic verification passes and rejects invalid artifacts. No optional CLI is assumed.
- [ ] **Step 5: Checkpoint normally.** Fetch the assigned branch, require fast-forward safety, push without force, then fetch and compare local/remote heads. This verification task has no writer paths and creates no commit. Do not merge main or siblings.
- [ ] **Step 6: Handoff.** Report base/head SHAs, changed paths, exact test commands/results, `PRODUCED_CONTRACT_DELTA` records, parked/blocked IDs, and explicit `NO` for real benchmark/winner/promotion.

## Dependency DAG and Parallel Execution

```text
Task 1 ── Task 2 ──┬── Task 3 ──┐
                   ├── Task 5 ──┤
Task 1 ── Task 4 ──┤            ├── Task 7 ── Task 8 ──┐
Task 1 ── Task 6 ───────────────────────────────────────┤
Tasks 1–8 ── Task 9 ── Task 10 ── Task 11 ── Task 12 ── Task 13
```

- After Task 1, Tasks 2, 4, and 6 have disjoint writer paths and are safe concurrent implementation lanes. Task 3 follows Task 2 because it consumes the frozen descriptor material-field catalogue. Task 5 can start after 2; Task 7 after 2, 3, and 5. Task 8 waits for 7. Task 9 is the integration point for all serialized artifacts. Tasks 10–13 are sequential because they consume the complete cross-artifact contract.
- Potential useful read-only lanes after owner execution approval: independent schema/identity falsification; source relation oracle; label-lineage mutation oracle; accounting oracle; validity/outcome oracle; verifier corruption oracle; control-boundary sentinel audit; test-efficacy review. Each writes only its unique lane memo per the then-current lane protocol. No lane may implement product paths owned by another worker.
- The task graph has at most three safe product writers at the early frontier, and only one or two later. It does not expose ten useful non-overlapping implementation writers. Do not create artificial shards to satisfy a concurrency target. Parallelize tests/oracles only where they are independent, preserve one main integrator, and refill an eligible lane as soon as it closes.
- Every future child assignment must include exact run/lane identity, frozen base, model/reasoning required by current repository policy, read scope, exclusive write paths, test commands, handoff format, and termination/disposition procedure. Owner execution approval is required before any task begins.

## Explicit Adversarial Coverage Matrix

The task owning each case carries the executable assertion; this matrix is the cross-check, not a replacement for the TDD steps.

| # | Adversarial input/failure | Owning task |
|---|---|---|
|1|Missing descriptor required field|2|
|2|Synthetic descriptor falsely claims resolved provider/runtime|2|
|3|Two changed material axes|3|
|4|Treatment axis does not vary|3|
|5|Omitted pin hides drift|3|
|6|Opaque IDs/digests hide material drift|3|
|7|Incompatible representation/space|3|
|8|Exact-byte link crosses source split|4|
|9|Declared leakage-group edge crosses split|4|
|10|MATCHED incorrectly treated as identity|4|
|11|New leakage edge after split freeze|4|
|12|Direct gold-label access by ranker|5, 7|
|13|Transitive label access via intermediate artifact|5|
|14|Label digest in ranking/cache identity|5|
|15|Downstream label revision changes ranking identity|5, 12|
|16|Missing planned unit|6|
|17|Duplicate unit disposition|6|
|18|Balanced missing plus duplicate hidden by counts|6|
|19|Denominator shrinks after failure|6, 8|
|20|Omission becomes measured zero|6|
|21|Quarantine becomes ordinary omission|6|
|22|Invalid protocol attempts PASS|8 (pure state), 10 (persisted artifact)|
|23|Invalid protocol attempts winner/conclusion|8 (pure state), 10 (persisted artifact)|
|24|Valid negative result marked invalid|8|
|25|Unknown validity treated as success|8|
|26|Forged ranking artifact|10|
|27|Forged metric/report|10|
|28|Outer digest recomputed over semantic forgery|10|
|29|Missing required artifact|9, 10|
|30|Unexpected artifact/file/directory|9, 10|
|31|Dangling artifact reference|9, 10|
|32|Malformed/noncanonical serialization|1, 9|
|33|Synthetic result claims real model/provider performance|10|
|34|NOT_OBSERVED used as evidence class|1, 10|
|35|REAL mode|11|
|36|Unknown mode|11|
|37|Arbitrary/fabricated Gate-0 SHA eligibility|12|
|38|Provider/network path reachable|11, 12|
|39|Evaluation envelope changes ranking output identity|5, 12|
|40|Shared contract needed but sibling is directly edited|13 (path diff and handoff; no runtime test can prove absence of a sibling edit)|

## PRODUCED_CONTRACT_DELTA Procedure

One current verifier delta is already observable: `scripts/verify-workspace.sh` hard-codes the repository source allowlist to `src/gate0/**`, so the approved Root-E `src/gate1/**` implementation will trigger its “unexpected source file” check. Root E must not edit that shared script. Record this in the handoff as `PRODUCED_CONTRACT_DELTA`: exact path/interface `scripts/verify-workspace.sh` source allowlist; reason the approved Gate-1 source domain is excluded; affected invariant workspace verification of authorized source paths; affected consumers workspace verifier/CI and milestone owners; compatibility risk broadening the allowlist may admit unauthorized source; proposed convergence disposition separate owner-authorized convergence adds a narrowly explicit `src/gate1/**` allowance or a Gate-aware verifier policy. Do not schedule that shared change. For any further delta, do not change the shared or sibling file or pretend the Gate-1 implementation is complete. Record its exact path/interface, evidence-backed reason, affected invariants and consumers, compatibility risk, and proposed convergence disposition in an already authorized ledger if one exists; this plan authorizes no new ledger file. Add a failing Gate-1-local test demonstrating the dependency and keep the behavior fail-closed. If no ledger path is authorized at implementation time, return the delta in the owner handoff without writing outside Gate-1 product domains.

## Rejected Alternatives and Reconsideration Triggers

| Rejected approach | Why rejected | Reconsideration trigger |
|---|---|---|
| Wholesale merge of `controller/gate1/portfolio-v1` | Historical schema, identity, and eligibility assumptions are stale; its real-mode path accepted shape-valid Gate-0 SHA values without semantic evidence validation. | Owner-authorized migration names exact files/commits and independently resolves each current-contract gap. |
| Generic universal capability service | It prematurely normalizes operation-specific meaning and creates a new shared service. | Multiple implemented Gate-1 consumers demonstrate repeated stable structure without semantic loss. |
| Two or more axes represented as one | It defeats treatment attribution and pinned controls. | Separately approved compound preregistration defines the treatment, estimand, controls, and interpretation. |
| Gold labels available during candidate/ranking/arm generation | It contaminates output and ranking identity. | Never for held-out evaluation; any development/tuning process must be separately designed and label-disjoint. |
| MATCHED means source identity/canonicality/exclusion | A relation is not byte equality, custody, or authority to alter source handling. | A named relation may be used only as an explicitly preregistered leakage edge; never as canonicality. |
| Arbitrary/fabricated 40-hex Gate-0 SHA grants real eligibility | Shape, continuation identity, and Git object existence do not prove semantic validity or authorization. | New owner-approved validity-bearing receipt contract plus independent current-contract semantic verifier and separate real-execution authority. |
| Real/provider/model execution in current Root E | Outside LOCAL/SYNTHETIC authority; no real path is implemented. | New explicit authority and separately approved real-mode architecture. |
| Automatic winner or Gate promotion | Synthetic fixtures cannot establish superiority or owner decision. | A future owner-directed evaluation and promotion process defines evidence and sign-off. |
| Rewrite shared contracts for Gate-1 convenience | Violates Root-E write ownership and risks competing canonical truth. | Separate convergence authorization with named owner and compatibility plan. |
| Hard-code historical two arms, embedding operation, cosine/Hit@1, thresholds, or fixture split | Those were historical synthetic choices and do not define current scientific preregistration. | A future individually owner-approved local synthetic test may choose fixtures solely as test data, clearly not as benchmark defaults. |

## Self-Review Checklist

- [x] **Spec coverage:** Task map covers typed projections/envelopes (2), one-axis and pins (3), source identity/split/MATCHED (4), label firewall (5), fixed unit accounting (6), synthetic ranking (7), downstream validity/outcome (8), registry/closure (9), independent recomputation (10), mode closure and SHA weakness (11), evidence/nonclaims (1, 2, 10, 12), shared delta boundary (13), and final acceptance (12–13). Review confirmed Task 8 is pure-only and Task 10 owns persisted forgery.
- [x] **Placeholder scan:** No placeholder text, vague validation steps, or unowned test steps; every behavior task names exact test IDs, command, RED, implementation target, GREEN, regression, and commit.
- [x] **Type/interface consistency:** Frozen names, field and return types, ownership of shared test files, and dependency edges agree across task interfaces; schema cross-references are composed without cross-task writer overlap.
- [x] **Review Focus:** Each of the six risks above has a named test in its owner task; all 40 required adversarial classes map to tasks, including `FAILED + VALID` negative evidence.
- [x] **Scope and authority:** Only plan-authorized spec binding; future code domains match the approved spec; no task creates this turn’s product files or fixtures.
- [x] **History and SHA closure:** Historical real-mode behavior is called out as forbidden; no SHA, object, base, or prior receipt grants eligibility; real mode is rejected before side effects.
- [x] **Execution evidence:** Fixed denominator, typed dispositions, transitive information flow, exact artifact closure, semantic recomputation, synthetic nonclaims, and no winner/promotion are testable.
- [x] **Review fixes:** Task-8/Task-10 dependency leak removed; valid execution-failure negative evidence added; Task 13 uses an owner-frozen `IMPLEMENTATION_START_HEAD` and owner-frozen plan blob rather than the product base or pre-review plan blob as its implementation audit range.

## Owner Review and Future Execution Method

Plan completion does not authorize implementation. Review the plan and approve or request edits before any implementation task starts. For a later owner-approved execution stage, I recommend **Subagent-driven development** because the plan has clear early disjoint writer domains, sensitive cross-artifact interfaces, and a sequential verifier/integration tail where independent task acceptance reduces integration risk. The owner retains the choice after reviewing this plan.
