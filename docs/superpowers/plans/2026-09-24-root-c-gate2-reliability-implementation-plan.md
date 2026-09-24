# Root-C Gate-2 Reliability Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a bounded, deterministic, local/synthetic Gate-2 apparatus that preregisters and accounts for experiments against the Root-C persistent-index and multi-source operational path, observes failures and recovery, derives evidence-based dispositions, and independently verifies compact evidence bundles.

**Architecture:** A small Gate-2 package owns its domain records, preregistration, measurement/accounting, synthetic workload descriptions, Root-C read-only observations, fault/recovery evaluation, decision reduction, artifact writing, and independent verification. Existing Root-C functions remain the subject under test. Synthetic test helpers create only temporary local state and use deterministic fake embeddings/media seams. No generic framework or service is introduced.

**Tech Stack:** Python 3; repository pytest conventions invoked through python3 -m pytest; standard-library JSON, hashing, dataclasses, enums, filesystem and subprocess APIs; NumPy only through the existing Root-C path where needed. Reuse gate0.canonical_json and gate0.identity as read-only digest primitives if their canonical JSON contract is needed. No dependency, lockfile, shared verifier, or Root-C changes are planned.

**Spec:** docs/superpowers/specs/2026-09-24-root-c-gate2-reliability-delta-design.md, exact blob 90fe697995f141f25f783fa8a972c11961df9f8d, owner-approved 2026-09-24. Authority is Root-F task packet blob 6551eda56b66e90b845933ba6fcee95dd165468a and root-expansion authorization blob fa8ce1aa74f86c379aaa23e47b8f62166c50c035, both read from bootstrap commit b386d3de04076c511477397eb286b8e9156a1efe because those machine artifacts are absent from the Root-C base tree. The immutable consumed Root-C product baseline (`PRODUCT_BASE`) is 6ce41c7a9204eadace99b552af2b384a78a2cafb; planning commits do not change that baseline. At a later owner implementation authorization, freeze `IMPLEMENTATION_START_HEAD` as the exact Root-F remote head then, and freeze `APPROVED_PLAN_BLOB` only after the owner approves the final corrected plan. The approved spec blob remains 90fe697995f141f25f783fa8a972c11961df9f8d. The approved spec binds the historical design at controller/gate2/portfolio-v1 @ 2ff37268d032af7287fc1f685e0e76f5b7654d2d, design blob 0fee9ae94c1640e665edd98ac11305838fd099ec; the read-only historical plan is docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md, blob a4a8e3300a20412397b378b79cbdc613a3cce76b at that commit. Current resource-policy-v4 was read from canonical origin/main at d3b477db97541d7cd2775e7c42381eb4875de519, blob f3def71662197d6699714ecba1b7561e6b97263e. Neither historical controller nor main is merged into Root-F.

## Global Constraints

Future code and test changes are limited to `src/gate2/**`, `schemas/gate2/**`, `tests/gate2/**`, and `config/gate2/**` only if a frozen protocol need later justifies it. Root-C (`src/vip_fvs/**`, `experiments/persistent_local_index/**`), Gate-0/1/3, shared canonical contracts, scripts, dependency files, and other docs remain read-only. Any required shared change is recorded as `PRODUCED_CONTRACT_DELTA`; this plan does not schedule it. Use TDD for each behavior: write the named test first; ensure import/runtime validity; before behavior implementation, each new module stub exports exact public names/signatures and returns empty/wrong-shaped result records or `None` sentinels that let positive-control assertions fail; run the complete test file and confirm assertion RED; implement the smallest behavior; rerun GREEN; run the named regression subset; commit only assigned paths. Each suite contains at least one valid-input positive control so an always-failing stub cannot create a false RED/GREEN. Import, collection, missing-tool, or environment failures are not valid RED and must be repaired under v4. Use temporary directories, fake deterministic vectors, and test-only wrappers.

Future Codex execution follows task-packet model `gpt-6-luna` with medium reasoning, frozen for the Goal. Heavy local/FFmpeg/model work remains serial or explicitly leased, maximum one without new accepted measurement.

No implementation task may adopt an ANN/vector service, Redis, Kafka, durable queue/service, distributed leases, multi-writer persistence, retry/backoff service, new cache infrastructure, or persistent model daemon. A preregistered deficit can make a named mechanism `ELIGIBLE_FOR_LATER_EVALUATION` only; implementation/adoption requires a separate owner-authorized architecture decision. No provider/cloud work, model download, protected/archive media, real-workload claim, Gate promotion, or canonical-main mutation. `NOT_OBSERVED` is availability/status, never zero or an evidence class. Eligibility is not adoption authority.

## Review Focus

- Preregistration/code/workload/policy identity drift or post-hoc thresholds must invalidate the run: Task 2 pins this in `test_unknown_fields_duplicate_ids_rootf_rootc_or_runtime_identity_drift_are_rejected`, `test_frozen_preregistration_mutation_and_digest_mismatch_are_rejected`, and `test_posthoc_threshold_wrong_fault_point_and_fixture_digest_change_invalidate_attempt`.
- Missing, duplicate, invalid, omitted, or unavailable rows must never disappear or become zero/clean-negative evidence: Task 3 pins this in `test_complete_attempt_and_metric_population_reconciles`, `test_duplicate_missing_extra_attempt_ids_and_metric_cells_fail`, and `test_not_observed_requires_reason_and_is_neither_zero_nor_evidence_class`.
- Root-C reader/writer observations and fault results must match the specific code path and confirmed test-only injection without a production write: Tasks 5–6 pin this in `test_runtime_observation_surface_has_no_rootc_mutation_callables`, `test_row_byte_disagreement_is_checked_by_writer_reconciliation`, and `test_second_index_inputs_invocation_fails_while_first_holds_lock`.
- A clean negative, reproduced deficit, ambiguous cause, unmapped mechanism, and later-evaluation eligibility must remain distinct and non-adoptive: Task 7 pins exact reducer results in `test_clean_negative_is_reachable_only_for_valid_complete_evidence`, `test_deficit_needs_three_independent_fresh_attempts_same_direction`, and `test_eligibility_never_means_adoption`.
- A forged, relabeled, pruned, path-escaping, or semantically tampered bundle must fail independent recomputation while a valid bundle passes: Tasks 8–9 pin this in `test_bundle_has_exact_seven_paths_and_six_payload_refs`, `test_verifier_accepts_valid_closed_bundle`, `test_manifest_rewrite_cannot_prune_or_add_artifacts`, and `test_verifier_rejects_semantic_tamper_after_all_digests_recomputed`.

## File structure and interface decisions

| Future file | Responsibility and boundary |
|---|---|
| src/gate2/__init__.py | Package identity and schema version only. |
| src/gate2/contracts.py | Closed enums and immutable records for evidence class, availability, validity, dispositions, attempt identity, observation identity, artifact references, and synthetic scope. NOT_OBSERVED is availability, not disposition or evidence class. |
| src/gate2/preregistration.py | Strict preregistration validation, canonical sealing/digest verification, frozen-input comparison, and linked amendment identity. Reuse the existing canonical digest primitive; never rewrite a frozen generation. |
| src/gate2/measurement.py | Raw measurement/attempt rows, explicit missing/omitted/failed/invalid accounting, denominator conservation, and summaries derived only from preregistered populations. A single value remains a single value. |
| src/gate2/workload.py | Deterministic descriptions/fakes for bounded source, generation, sampling, query, retry, and reopen dimensions with stable fixture digests. Synthetic media fixtures use existing test seams only; no real media decoding, model runtime, or unbounded default scale. |
| src/gate2/rootc_observe.py | Read-only adapters for Root-C generation/accounting/query/source outcomes using exact baseline APIs. `RootCObservation` carries committed rows/bytes, generation/source states, query result/provenance, thumbnail availability, and relevant file-state digests. Never writes Root-C source or persistence paths. |
| src/gate2/faults.py | Typed fault-point and injection-observation records. Actual monkeypatches, SQLite triggers, and constructed disk corruption live only in tests and operate on temporary index roots. |
| src/gate2/recovery.py | Pure comparison of before/fault/after observations against the preregistered recovery oracle. No general reconstruction promise. |
| src/gate2/decision.py | Pure ordered reducer for preconditions, validity, evidence sufficiency, outcome, causal ambiguity, and later-evaluation eligibility. Does not adopt a mechanism. |
| src/gate2/artifacts.py | Canonical serialization and producer-side compact bundle assembly with explicit references and a closed expected file set. |
| src/gate2/verify.py | Independent parser/verifier rechecks serialized identities, schemas, digests, linkage, accounting, scope, summaries, and disposition without importing producer decision/reducer functions. No CLI or script is justified. |
| schemas/gate2/preregistration.json | Closed, versioned preregistration structure and allowed experiment-local fields. |
| schemas/gate2/workload.json | Closed workload generator/version, seed, scenario, fixture, and bounded-dimension record. |
| schemas/gate2/measurement.json | Closed discriminated attempt-ledger and metric-observation structures with mutually exclusive measured-value vs NOT_OBSERVED forms. |
| schemas/gate2/fault_recovery.json | Closed fault schedule, injection confirmation, before/after observations, and recovery assessment records. |
| schemas/gate2/decision.json | Closed claimed validity, outcome, disposition, eligibility, rule version, and supporting attempt/observation references. |
| schemas/gate2/evidence_bundle.json | Closed manifest for exact artifacts, digests, references, and synthetic/local scope. |
| tests/gate2/unit/test_*.py | Responsibility-level contract and reducer tests. |
| tests/gate2/rootc_fixtures.py | Deterministic helpers create/mutate only tmp_path state, fake probe/sample/thumbnail/embed seams, and expose confirmed test-only injection. |
| tests/gate2/integration/test_*.py | Root-C observation, fault/recovery, multi-source, and complete bundle protocol tests. |
| tests/gate2/adversarial/test_*.py | Frozen-input, artifact, verifier, scope-label, and mechanism-gating mutation cases. |

There is no config/gate2 file: bounded parameters and resource caps belong in each sealed preregistration, not a second mutable configuration authority. There is no Gate-2 CLI: the spec rejects extending the Root-C operational CLI, and callable synthetic/verifier APIs plus pytest entrypoints cover the current use. A later stable process-boundary need requires separate authority and reconsideration.

### Frozen public interfaces

Task 1 freezes the shared records before parallel work. No later task edits contracts.py. Required preregistration fields are `schema_version`, `protocol_version`, unique `preregistration_id` and `generation_id`, `parent_generation_id` or null, clean committed Root-F `execution_commit` plus SHA-256 digest over sorted authorized Gate-2 source/schema paths, exact separate `root_c_commit`, workload generator/version/seed/scenario/fixture digests and declared dimension bounds, exact expected run/attempt IDs and fresh-process requirements, fault point/schedule/injection-confirmation requirements, metric IDs/units/derivations/aggregation/required flags/denominator/exclusions, experiment-local threshold plus question-based rationale, runtime/environment/config identities or per-field reasoned `NOT_OBSERVED`, resource bounds, effective `ALLOW` policy decision refs for each governed artifact type, and literal `synthetic_local` scope. Unknown fields fail. Attempt terminal state is exactly one of `COMPLETED`, `FAILED`, `OMITTED`, or `EXCLUDED`; protocol validity is a separate `VALID`/`INVALID` field. Exclusion is legal only when frozen in preregistration. A run-level pre-attempt sentinel is permitted only when artifact policies allow publication; if a required artifact policy is denied, return PRECONDITION_UNMET in memory and publish no governed bundle or decision.

Each measurement cell is uniquely keyed by `(run_id, attempt_id, metric_id)`. Rows require metric ID, unit, exactly one of value or `availability=NOT_OBSERVED` plus a nonempty reason, derivation/method, source/fixture digest, run/attempt IDs, and evidence class only when the row is an assertion. Assertion rows carry canonical subject, predicate, value type/value, producer/run or reviewer ref, input refs and coverage, uncertainty including explicit unknown, assertion status, and applicable review/retention refs. The evidence class set is exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is never in that set. Reconciliation requires exact set conservation for preregistered attempt IDs and required metric-by-attempt cells; duplicate, missing, and extra keys fail. Summaries expose n, min, max, and arithmetic mean only for n >= 2; n=1 stays a single observation, and no inferential statistic or failure-rate claim is produced.

The disposition enum is closed to exactly: `INVALID_PROTOCOL`, `PRECONDITION_UNMET`, `INSUFFICIENT_EVIDENCE`, `NO_DEFICIT_OBSERVED`, `DEFICIT_REPRODUCED`, `CLASSIFICATION_AMBIGUOUS`, `NO_MECHANISM_MAPPED`, and `ELIGIBLE_FOR_LATER_EVALUATION`. `NOT_OBSERVED` is an availability value/reason pair and never a disposition or evidence class.

Exact callable signatures are:

- seal_preregistration(payload: Mapping[str, object]) -> SealedPreregistration
- verify_preregistration(value: SealedPreregistration) -> ProtocolCheck
- reconcile_attempts(preregistration: SealedPreregistration, attempts: Sequence[AttemptRecord], observations: Sequence[MetricObservation]) -> AccountingSummary
- build_workload(spec: WorkloadSpec) -> SyntheticWorkload
- observe_generation(index_root: Path, live_spec: GenerationSpec) -> RootCObservation
- observe_multisource_result(result: MultiSourceResult) -> MultiSourceObservation
- evaluate_recovery(spec: FaultSpec, event: FaultEvent, before: RootCObservation, after: RootCObservation) -> RecoveryAssessment
- derive_disposition(preregistration: SealedPreregistration, accounting: AccountingSummary, recovery: Sequence[RecoveryAssessment]) -> DecisionResult(validity, disposition, eligible_candidate_id, reasons, supporting_attempt_ids, rule_version)
- write_bundle(bundle: EvidenceBundle, bundle_root: Path) -> BundleManifest
- verify_bundle(bundle_root: Path) -> VerificationReport(valid, protocol_validity, recomputed_disposition, eligible_candidate_id, failures)

`artifacts.py` exposes `EXPECTED_BUNDLE_PATHS` as the seven exact relative POSIX paths stated below. `verify.py` owns a separately declared internal path/type/schema allowlist and must not import this producer constant.

Canonical artifacts use gate0.canonical_json UTF-8 canonical bytes and SHA-256 from gate0.identity. Bundle-relative paths use normalized POSIX relative paths only; absolute paths, dot segments, symlinks escaping the root, non-regular files, duplicate resolved paths/IDs, and unreferenced load-bearing files fail closed. These helpers may be reused only as pure canonicalization/digest primitives, not as producer decision logic.

When artifact policy permits publication, the exact bundle set has seven files: `preregistration.json`, `workload.json`, `attempts.jsonl`, `observations.jsonl`, `fault_recovery.jsonl`, `decision.json`, and `bundle.json`. `bundle.json` is the manifest and lists the exact six payload paths, types, schema versions, digests, producer identity, policy refs, and input refs; it has no self-digest. If a required artifact publication policy is denied, write no governed bundle and return only the allowed in-memory `PRECONDITION_UNMET`; do not publish a decision artifact. If publication is permitted but the run is blocked before any preregistered attempt begins, `attempts.jsonl` MUST NOT be empty and MUST contain exactly one run-level sentinel row `{record_kind: RUN, status: NOT_STARTED, attempt_id: null, reason: <nonempty>}`. That sentinel is not an `AttemptRecord`, and no preregistered `AttemptRecord` is fabricated. `observations.jsonl` MAY be empty only if no observation record class began and the frozen protocol permits that blocked state. `fault_recovery.jsonl` MAY be empty only if no fault/recovery record class began and the frozen protocol permits that blocked state. Once attempts begin, `attempts.jsonl` contains exactly one terminal `AttemptRecord` (`COMPLETED`, `FAILED`, `OMITTED`, or `EXCLUDED`) for every preregistered attempt ID; no run-level `NOT_STARTED` sentinel may substitute for a missing attempt record, and attempt conservation remains exact. Observation and fault/recovery records obey their own preregistered required/optional accounting. The verifier derives the expected seven-path set and schema dispatch from checked-in version/type rules and the frozen preregistration, never from the untrusted manifest. Six payload schemas are `preregistration.json`, `workload.json`, `measurement.json` (closed discriminated variants for the run-level sentinel, attempts, and observations), `fault_recovery.json`, `decision.json`, and `evidence_bundle.json` under `schemas/gate2/`; every schema is strict-closed. `bundle.json` schema version/types are selected from verifier-internal allowlist, never an artifact-supplied schema path. A verifier report is returned to the caller and is not a member of the input bundle.

## Dependency and parallel execution plan

Task 1 freezes shared Gate-2 types and names. The actual dependency graph permits at most three independent implementation writers at the same time: T2/T3/T4 after T1; T5 after T1/T4; T6 after T1/T3/T5; T7 after T1/T2/T3/T6; T8 after T2/T3/T7; T9 after T2/T3/T5/T6/T7/T8; T10 after T2–T9. Root-C observation and fault/recovery share temporary index fixtures; only T5 owns `tests/gate2/rootc_fixtures.py`, and T6 reuses it read-only. No concurrent writers share a path.

The plan's real peak is three concurrent writer lanes; it does not meet the later 10-child target because the frozen interfaces, shared fixture owner, and verifier dependencies leave no more independent implementation work. The target is conditional, not a quota. Do not split functions, create review-only coding tasks, or duplicate tests to inflate parallelism. Only fake-vector and temporary-file tests can run in parallel; any later FFmpeg/model-heavy execution stays serialized/leased under v4. Root owns scheduling, integration, path/secret checks, final verification, and non-force checkpoint.

## TDD implementation tasks

### Task 1 — Freeze Gate-2 domain vocabulary and typed records

**Dependencies:** none. **Writer paths:** src/gate2/__init__.py, src/gate2/contracts.py, tests/gate2/unit/test_contracts.py only. **Execution:** serial foundation; commit feat(gate2): define reliability domain contracts.

**Files:**

- **Create:** src/gate2/__init__.py, src/gate2/contracts.py, tests/gate2/unit/test_contracts.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_contracts.py.

**Interfaces:**

- **Consumes:** approved spec §§6, 9–12; canonical evidence names from read-only docs/architecture/CANONICAL_CONTRACTS.md.
- **Produces:** immutable records/enums for EvidenceClass, Availability, ProtocolValidity, AttemptRecord, MetricObservation, MetricSummary, ArtifactRef, WorkloadSpec, SyntheticWorkload, FaultSpec, SealedPreregistration, ProtocolCheck, AccountingSummary, GenerationSpec, RootCObservation, MultiSourceObservation, FaultEvent, RecoveryAssessment, DecisionResult, EvidenceBundle, BundleManifest, VerificationReport, and literal `synthetic_local` scope. A MetricSummary carries raw observations and n; min/max/mean are `None` unless n >= 2. Freeze field names referenced in Frozen public interfaces; keep `NOT_OBSERVED` out of evidence-class and disposition enums. The disposition values are exactly `INVALID_PROTOCOL`, `PRECONDITION_UNMET`, `INSUFFICIENT_EVIDENCE`, `NO_DEFICIT_OBSERVED`, `DEFICIT_REPRODUCED`, `CLASSIFICATION_AMBIGUOUS`, `NO_MECHANISM_MAPPED`, and `ELIGIBLE_FOR_LATER_EVALUATION`.

**Steps:**

- [ ] Write test_evidence_class_availability_validity_and_disposition_namespaces_are_distinct and test_synthetic_scope_enum_has_no_archive_or_production_value first; assert exact enum sets and record invariants.
- [ ] Pin the namespace contract with assertions such as:
  ```python
  assert set(EvidenceClass) == {MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE}
  assert NOT_OBSERVED in Availability
  assert NOT_OBSERVED not in EvidenceClass and NOT_OBSERVED not in Disposition
  assert set(Scope) == {SYNTHETIC_LOCAL}
  ```
- [ ] Add package/record stubs only as needed for pytest collection; run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py before behavior implementation. Expected RED is assertion failure for the missing/wrong typed-contract behaviors while every test collects and executes; import/collection failure is disqualified.
- [ ] Implement the smallest frozen records/enums, including the distinction between INSUFFICIENT_EVIDENCE and metric NOT_OBSERVED.
- [ ] Keep constructors strict: immutable records reject unknown enum values and require IDs before they can be linked; do not add a generic base-record framework.
- [ ] Use frozen dataclasses for record identity and closed enums for protocol states:
  ```python
  @dataclass(frozen=True)
  class AttemptRecord:
      run_id: str
      attempt_id: str
      process_id: str
      terminal_state: AttemptTerminalState
      validity: ProtocolValidity
  ```
- [ ] Rerun both tests; expected GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 2 — Seal and validate preregistration

**Dependencies:** Task 1. **Writer paths:** preregistration module/schema and unit test only. **Execution:** independent after Task 1; commit feat(gate2): seal reliability preregistrations.

**Files:**

- **Create:** schemas/gate2/preregistration.json, src/gate2/preregistration.py, tests/gate2/unit/test_preregistration.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_preregistration.py.

**Interfaces:**

- **Consumes:** contracts.py; exact Root-F code identity and Root-C revision; workload/fault/metric definitions; required/optional observations; denominators/exclusions; runtime/resource bounds; experiment-local threshold plus question-based rationale; effective ALLOW policy decision for every governed artifact type; synthetic/local scope.
- **Produces:** strict-closed preregistration schema, seal_preregistration(payload), verify_preregistration(sealed), and linked-new-generation amendment identity. Required fields are enumerated in Frozen public interfaces. Root-F identity is the clean committed execution SHA plus digest of sorted Gate-2 implementation/schema paths, distinct from Root-C SHA. Baseline protocol has no active intervention. A candidate comparison is a later preregistration linked to an eligible baseline and must match its workload, runtime/configuration, resource conditions, and fault schedule exactly.

**Steps:**

- [ ] Write test_valid_preregistration_seals_and_round_trips, test_each_required_identity_workload_fault_metric_runtime_policy_field_group_is_required, test_unknown_fields_duplicate_ids_rootf_rootc_or_runtime_identity_drift_are_rejected, test_frozen_preregistration_mutation_and_digest_mismatch_are_rejected, test_posthoc_threshold_wrong_fault_point_and_fixture_digest_change_invalidate_attempt, test_baseline_preregistration_rejects_preselected_intervention, test_missing_artifact_allow_is_precondition_unmet_and_publishes_nothing, test_amendment_links_new_generation_without_rewriting_parent_bytes, and test_candidate_preregistration_requires_exact_paired_baseline_identity.
- [ ] For freeze tests, keep the original canonical bytes and prove both mutation and digest mismatch fail:
  ```python
  sealed = seal_preregistration(valid_payload)
  original = canonical_bytes(sealed.payload)
  assert verify_preregistration(sealed).valid
  assert canonical_bytes(sealed.payload) == original
  assert not verify_preregistration(replace(sealed, digest="0" * 64)).valid
  ```
- [ ] Add importable module stubs if required. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_preregistration.py before behavior implementation; each malformed/missing case must fail by assertion/contract validation while collection/import succeeds.
- [ ] Implement required-field/type/enumeration checks with additionalProperties false, canonical digest sealing, exact identity checks, scope/resource bounds, policy precondition derivation, and immutable amendment linkage. Do not add generic schema framework or copy Gate-0 job/CLI lifecycle.
- [ ] Sealing returns a new generation; amendment validation compares the parent digest and records its ID without mutating parent bytes.
- [ ] Seal canonical payload bytes without rewriting the caller's mapping:
  ```python
  frozen = canonical_bytes(validated_payload)
  sealed = SealedPreregistration(payload=validated_payload, digest=digest_bytes(frozen))
  ```
- [ ] Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_preregistration.py; all nine nodes must be GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py tests/gate2/unit/test_preregistration.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 3 — Preserve attempts, measurements, omissions, and denominators

**Dependencies:** Task 1. **Writer paths:** measurement module/schema and unit test only. **Execution:** independent after Task 1; commit feat(gate2): account for reliability measurements.

**Files:**

- **Create:** schemas/gate2/measurement.json, src/gate2/measurement.py, tests/gate2/unit/test_measurement.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_measurement.py.

**Interfaces:**

- **Consumes:** AttemptRecord, MetricObservation, Availability; preregistered population and per-metric required/optional flags.
- **Produces:** validated raw rows; attempt/metric reconciliation; summaries with derivation and n; explicit expected, attempted, valid, invalid, failed, omitted, excluded, and observed counts. Attempt terminal IDs partition the preregistered population exactly once; validity is separate. The measurement schema uses a closed discriminated union: a `RUN`/`NOT_STARTED` sentinel is a run-level record with null `attempt_id`, while an `ATTEMPT` record is an `AttemptRecord` with a preregistered non-null attempt ID and terminal state; the variants cannot be coerced into or counted as each other. Metric-by-attempt cells have no duplicate/missing/extra keys, and exclusions are preregistered only. Each row has metric, unit, value OR NOT_OBSERVED+reason, derivation, fixture/source digest, run/attempt IDs, and canonical assertion fields when applicable.

**Steps:**

- [ ] Write test_complete_attempt_and_metric_population_reconciles, test_missing_required_metric_never_becomes_clean_negative, test_invalid_attempt_is_retained_but_excluded_from_valid_summary, test_denominator_mismatch_and_unreasoned_omission_fail_closed, test_duplicate_missing_extra_attempt_ids_and_metric_cells_fail, test_only_preregistered_exclusions_are_allowed, test_metric_row_requires_unit_derivation_fixture_and_attempt_identity, test_single_value_is_not_a_distribution, test_not_observed_requires_reason_and_is_neither_zero_nor_evidence_class, test_assertion_row_requires_canonical_identity_coverage_and_uncertainty_fields, and test_run_sentinel_and_attempt_record_are_closed_disjoint_variants.
- [ ] Assert denominator conservation directly:
  ```python
  summary = reconcile_attempts(preregistration, attempts, observations)
  assert set(summary.attempt_ids) == set(preregistration.expected_attempt_ids)
  assert summary.invalid_attempt_ids <= set(summary.attempt_ids)
  metric = summary.metric_summaries["latency"]
  assert metric.n == 1 and len(metric.raw_observations) == 1
  assert metric.minimum is None and metric.maximum is None and metric.mean is None
  ```
- [ ] Add importable stubs if needed; run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_measurement.py before behavior implementation; each malformed case must fail by assertion/contract validation while collection/import succeeds.
- [ ] Implement conservation from the frozen population. Keep observed value and NOT_OBSERVED mutually exclusive; require a reason for unavailable/omitted values; never drop invalid attempts. A distribution requires at least two observations and does not establish a failure-rate claim.
- [ ] Derive valid summaries only from valid attempts; retain invalid/failed/omitted/excluded records in the raw output and reconcile metric cells against the preregistered expected set.
- [ ] Fail closed on any key-set difference before computing a summary:
  ```python
  if observed_attempt_ids != set(preregistration.expected_attempt_ids):
      raise AccountingError("attempt population does not match preregistration")
  ```
- [ ] Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_measurement.py; all eleven nodes must be GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py tests/gate2/unit/test_measurement.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 4 — Define reproducible bounded synthetic workloads

**Dependencies:** Task 1. **Writer paths:** workload module and unit test only. **Execution:** independent after Task 1; commit feat(gate2): define deterministic reliability workloads.

**Files:**

- **Create:** schemas/gate2/workload.json, src/gate2/workload.py, tests/gate2/unit/test_workload.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_workload.py.

**Interfaces:**

- **Consumes:** sealed workload dimensions/bounds, fixed seed, synthetic source and query identities.
- **Produces:** stable workload descriptors and deterministic fake-vector/query data with content digests. Declared dimensions cover source count/fixture bytes/digest/revision/order; sampling interval and resulting sample/row counts; generation identity, vector dimension/dtype, committed rows/bytes, active/inactive proportions; unchanged re-index, failed/partial/changed-source/retry scenarios; query count/top-K/ties/result provenance; fresh/reopened process, fault point/repetitions, controlled warm/cache state; and elapsed/resource observations only with named method, environment, and raw repetitions. Synthetic media fixture metadata may use existing test seams without decoding; no provider, model runtime, protected/archive media, or production path is accepted.

**Steps:**

- [ ] Write test_same_seed_and_parameters_produce_identical_workload_digest, test_declared_rootc_dimensions_round_trip_with_fixture_and_identity_digests, test_workload_rejects_parameters_outside_preregistration_bounds, test_warm_state_requires_a_controlled_preregistered_boundary, and test_workload_contains_only_synthetic_local_sources.
- [ ] Pin deterministic generation:
  ```python
  first = build_workload(spec)
  second = build_workload(spec)
  assert first.digest == second.digest
  assert first.sources == second.sources
  ```
- [ ] Add importable stubs if needed; run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_workload.py before behavior implementation. Expected RED is assertion failure for determinism, bounds, and synthetic-scope contracts.
- [ ] Implement only deterministic small fixtures and declared dimensions. Do not encode historical 10k–320k values as mandatory thresholds or defaults. Later larger local runs require preregistered resource bounds and a serial/explicit lease.
- [ ] Derive every fixture identity from the fixed seed and serialized spec; reject undeclared dimensions before allocating fixture data.
- [ ] Compute fixture identity from canonical spec plus generated deterministic bytes:
  ```python
  payload = canonical_bytes({"spec": dataclasses.asdict(spec), "vectors": vectors, "queries": queries})
  digest = digest_bytes(payload)
  ```
- [ ] Run all five nodes; expected GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py tests/gate2/unit/test_workload.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 5 — Observe Root-C state through read-only adapters

**Dependencies:** Tasks 1 and 4. **Writer paths:** observer, fixture helper, integration test, and write-boundary adversarial test only. **Execution:** one owner for shared fixture code; commit feat(gate2): observe Root-C reliability state.

**Files:**

- **Create:** src/gate2/rootc_observe.py, tests/gate2/rootc_fixtures.py, tests/gate2/integration/test_rootc_observe.py, tests/gate2/adversarial/test_write_boundary.py.
- **Modify:** none.
- **Test:** tests/gate2/integration/test_rootc_observe.py, tests/gate2/adversarial/test_write_boundary.py.

**Interfaces:**

- **Consumes:** workload descriptors; Root-C read-only query/state APIs at the bound baseline, including persistent_local_index.search.open_generation_for_query, query_generation, storage.read_committed_counts; and the mutating vip_fvs.coordinator.run_multi_source only as the operational subject when its index and receipt paths are inside tmp_path.
- **Produces:** typed read-only observations of committed rows/bytes, generation/source states, outcomes, query results/provenance, thumbnail availability, and file-state digests. The observer API never writes; coordinator runs are separate subject operations confined to temporary index/receipt paths. Fixture helper patches only probe_stream, sample_one_pass, thumbnail publication, or fake-embedding seams.

**Steps:**

- [ ] Write test_read_only_observer_does_not_change_temporary_index_state, test_exact_search_repeats_with_identical_order_and_provenance, test_multisource_failure_retains_later_source_and_retry_accounting, test_source_binding_rejects_duplicate_or_stale_identity_before_indexing, and test_runtime_observation_surface_has_no_rootc_mutation_callables. Assert that the observer imports/callables expose no Root-C writer and that the final changed-path allowlist rejects any Root-C/shared path.
- [ ] For the read-only probe, snapshot only the temporary subject state before/after:
  ```python
  before = digest_tree(index_root)
  observed = observe_generation(index_root, generation_spec)
  assert observed.committed_rows is not None
  assert digest_tree(index_root) == before
  ```
- [ ] Add importable adapter/helper surfaces; run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_rootc_observe.py tests/gate2/adversarial/test_write_boundary.py before behavior implementation. Expected RED is observation or boundary assertion failure; import/collection/fixture bootstrap failures are disqualified and repaired before counting RED.
- [ ] Implement read-only observations only. Do not call writer reconciliation from the query observer or modify Root-C. Do not classify index_one_source post-commit thumbnail exceptions as index rollback. Confine writable fixtures to temporary roots; final changed-path validation enforces Root-C write prevention.
- [ ] Keep `run_multi_source` as the mutating subject under test with index and optional receipt paths inside `tmp_path`; only the separate observer adapter is read-only.
- [ ] Restrict observer operations to the reader surface:
  ```python
  with sqlite3.connect(index_root / "index.sqlite3") as conn:
      counts = read_committed_counts(conn)
  result = query_generation(index_root, live_spec, [query_text], fake_embed, top_k=3)
  return RootCObservation(counts=counts, query_result=result, scope=SYNTHETIC_LOCAL)
  ```
- [ ] Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_rootc_observe.py tests/gate2/adversarial/test_write_boundary.py; all five nodes must be GREEN. Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_rootc_observe.py tests/gate2/adversarial/test_write_boundary.py tests/vip_fvs/integration/test_multisource_operational_path.py; expected pass without changing existing Root-C tests.
- [ ] Commit only the four assigned files.

### Task 6 — Model test-only fault injection and recovery observations

**Dependencies:** Tasks 1, 3, and 5. **Writer paths:** fault/recovery schema, faults.py, recovery.py, and test_fault_recovery.py only; reuse rootc_fixtures.py without modifying it. **Execution:** serial within shared Root-C fixture lane; commit feat(gate2): evaluate synthetic fault recovery.

**Files:**

- **Create:** schemas/gate2/fault_recovery.json, src/gate2/faults.py, src/gate2/recovery.py, tests/gate2/integration/test_fault_recovery.py.
- **Modify:** none.
- **Test:** tests/gate2/integration/test_fault_recovery.py.

**Interfaces:**

- **Consumes:** declared fault point/schedule and expected injection confirmation; before/after Root-C observation records.
- **Produces:** strict fault/recovery schema; typed fault records distinguishing injected, constructed-state, harness-failed, and NOT_OBSERVED; pure recovery comparisons against the preregistered oracle. Actual fault operations are test-only wrappers or constructed temporary DB/file states, never Root-C hooks.

**Steps:**

- [ ] Write test_second_index_inputs_invocation_fails_while_first_holds_lock, test_vector_tail_and_lower_manifest_repair_on_writer_resume, test_partial_vector_append_failure_leaves_tail_then_writer_resume_repairs_it, test_row_byte_disagreement_is_checked_by_writer_reconciliation, test_query_path_rejects_manifest_ahead_short_vector_and_unaligned_bytes, test_manifest_mirror_failure_after_sqlite_commit_preserves_committed_rows, test_sqlite_abort_tail_is_repaired_on_resume_without_hard_kill_claim, test_partial_vector_tail_fixture_is_not_reported_as_observed_crash, test_termination_during_pre_in_progress_sampling_records_only_observed_residue, test_termination_after_in_progress_retries_without_duplicate_rows, test_thumbnail_failure_preserves_complete_rows_and_reports_missing_thumbnail, test_failed_source_does_not_hide_later_source_and_retry_reopens, test_reader_tolerates_lower_manifest_without_mutation, and test_fault_records_require_confirmed_injection_and_closed_schema.
- [ ] In the partial-append test wrapper, write and fsync a prefix to the temporary vector file, raise before Root-C begins the SQLite transaction, then assert the tail existed and the next writer resume truncated to the committed byte count:
  ```python
  handle.write(payload[:len(payload) // 2])
  handle.flush()
  os.fsync(handle.fileno())
  raise OSError("TEST_PARTIAL_VECTOR_APPEND")
  ```
- [ ] Every fault assertion proves the harness actually injected the declared condition:
  ```python
  event = inject_declared_fault(tmp_path, fault_spec)
  assert event.injection_confirmed is True
  assessment = evaluate_recovery(fault_spec, event, before, after)
  assert assessment.observed_fault_point == fault_spec.point
  ```
- [ ] Add module stubs and temporary-fixture-only wrappers. Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_fault_recovery.py before behavior implementation; each injected-state/oracle assertion must fail and every injection must be confirmed. A missing test hook, import, or collection failure is not RED.
- [ ] Implement typed scenarios and recovery predicates. Exercise manifest-ahead, short vector, byte alignment, and row/byte disagreement only on paths that perform each check (open_generation_for_query vs reconcile_vector_tail). Prove contention with two index_inputs invocations on one temporary root: pause the first in fake sampling after it owns the lock, invoke the second in a child process, and assert CONCURRENT_WRITER. Use test-only child-process barriers for interruption before IN_PROGRESS and immediately after it; record staging residue/state and resume observations only, with no general crash or power-loss claim. Monkeypatch the test process's `Path.open("ab")` writer for the target temporary vector file to write a confirmed prefix then raise, assert the uncommitted tail is present, and assert the next writer invocation truncates it to SQLite committed bytes. Inject SQLite abort with a temporary DB trigger; label separately constructed tails as simulated states. Inject manifest/thumbnail failures with test-only wrappers. If an exact interruption boundary cannot be confirmed, record NOT_OBSERVED and add no Root-C hook.
- [ ] Assert recovery only against Root-C's observed oracle: committed SQLite rows/bytes and lifecycle state, not presumed rollback, general crash durability, or automatic thumbnail repair.
- [ ] Return availability when the harness cannot prove its injection point:
  ```python
  if not event.injection_confirmed:
      return RecoveryAssessment(availability=NOT_OBSERVED, reason=event.reason)
  ```
- [ ] Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_fault_recovery.py; all fourteen nodes must be GREEN with successful injection confirmation. Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_fault_recovery.py tests/gate2/integration/test_rootc_observe.py; expected pass.
- [ ] Commit only the four assigned files.

### Task 7 — Derive validity, outcomes, and mechanism eligibility

**Dependencies:** Tasks 1–3 and 6. **Writer paths:** decision module, schema, and unit test only. **Execution:** after recovery predicates are frozen; commit feat(gate2): derive evidence-gated dispositions.

**Files:**

- **Create:** schemas/gate2/decision.json, src/gate2/decision.py, tests/gate2/unit/test_decision.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_decision.py.

**Interfaces:**

- **Consumes:** sealed preregistration, raw attempts/observations, validated accounting summaries, fault/recovery predicates, and a named candidate map considered only after deficit classification.
- **Produces:** strict decision schema and `DecisionResult(validity, disposition, eligible_candidate_id, reasons, supporting_attempt_ids, rule_version)` in fail-closed precedence: PRECONDITION_UNMET; INVALID_PROTOCOL; INSUFFICIENT_EVIDENCE/NOT_OBSERVED; valid outcomes; then repeatable deficit, causal uniqueness/falsification, mapping; finally ELIGIBLE_FOR_LATER_EVALUATION. Never adoption authority.

**Steps:**

- [ ] Write tests asserting exact output statuses and precedence: test_clean_negative_is_reachable_only_for_valid_complete_evidence; test_required_not_observed_and_invalid_attempt_cannot_be_negative; test_precondition_precedes_invalid_protocol_and_invalid_precedes_insufficient_evidence; test_deficit_needs_three_independent_fresh_attempts_same_direction; test_mixed_direction_or_nonindependent_attempts_cannot_reproduce_deficit; test_ambiguous_cause_and_unmapped_mechanism_are_not_eligible; test_candidate_pair_requires_exact_preregistration_and_preserves_all_invariants; test_eligibility_never_means_adoption; and test_free_text_and_preselected_mechanism_cannot_override_reducer.
- [ ] Assert the reducer output instead of parsing narrative text:
  ```python
  result = derive_disposition(preregistration, accounting, recoveries)
  assert result.disposition == expected_disposition
  assert result.eligible_candidate_id is None or result.disposition == ELIGIBLE_FOR_LATER_EVALUATION
  ```
- [ ] Add an importable reducer stub as needed and run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_decision.py before behavior implementation. Expected RED is disposition/precedence assertion failure; import/collection failure is disqualified.
- [ ] Implement pure precedence and eligibility derivation. Three independent valid attempts with fresh process identities and the same preregistered boundary direction support repeatability only; do not compute a failure-rate claim. A candidate requires a separate sealed paired preregistration after eligibility. Free text never supplies validity, evidence, cause, mechanism, or disposition.
- [ ] Candidate pairing must compare frozen workload/config/runtime/resource/fault identities and independently assert source immutability, provenance, deterministic accounting, policy, and recovery invariants.
- [ ] Keep the reducer a pure ordered decision:
  ```python
  if not preregistration.policy_allowed: return precondition_unmet()
  if not accounting.protocol_valid: return invalid_protocol()
  if not accounting.required_observations_complete: return insufficient_evidence()
  return derive_valid_outcome(accounting, recovery)
  ```
- [ ] Run all nine nodes; expected GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py tests/gate2/unit/test_preregistration.py tests/gate2/unit/test_measurement.py tests/gate2/unit/test_decision.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 8 — Serialize compact artifacts with closed linkage

**Dependencies:** Tasks 1–7. **Writer paths:** artifact module/schema and unit test only. **Execution:** after record, workload, recovery, and disposition shapes freeze; commit feat(gate2): serialize closed evidence bundles.

**Files:**

- **Create:** schemas/gate2/evidence_bundle.json, src/gate2/artifacts.py, tests/gate2/unit/test_artifacts.py.
- **Modify:** none.
- **Test:** tests/gate2/unit/test_artifacts.py.

**Interfaces:**

- **Consumes:** sealed preregistration, raw attempts, observations, producer disposition, and typed refs/digests.
- **Produces:** deterministic UTF-8 canonical artifacts and a manifest whose required artifact list is closed, exact, digest-bound, reference-complete, and synthetic_local.

**Steps:**

- [ ] Write test_bundle_bytes_are_deterministic_for_same_records, test_bundle_has_exact_seven_paths_and_six_payload_refs, test_bundle_rejects_missing_unexpected_duplicate_and_dangling_artifacts, test_bundle_rejects_digest_mismatch_and_path_escape, test_producer_bundle_labels_scope_synthetic_local, test_blocked_pre_attempt_bundle_has_exactly_one_run_sentinel, test_attempts_file_is_never_ambiguously_empty_when_bundle_is_published, test_pre_attempt_sentinel_is_not_counted_as_attempt_record, and test_observation_and_fault_files_may_be_empty_only_under_frozen_blocked_rule.
- [ ] Pin the exact generated names and payload count:
  ```python
  manifest = write_bundle(bundle, bundle_root)
  assert set(p.name for p in bundle_root.iterdir()) == EXPECTED_BUNDLE_FILES
  assert len(manifest.artifacts) == 6
  ```
- [ ] Add an importable artifacts.py surface; run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_artifacts.py before behavior implementation. Expected RED is deterministic serialization or closed-set assertion failure; import/collection failure is disqualified.
- [ ] Implement canonical serialization, exact allowed names, unique IDs, resolvable refs, contained relative paths, and content digests. Producer output is not considered valid solely because the producer wrote it.
- [ ] Emit UTF-8 canonical bytes and SHA-256 for each payload; manifest paths are normalized POSIX relative paths and cannot select their own schemas.
- [ ] Write only the fixed payload names, then the detached manifest:
  ```python
  for artifact in bundle.payloads:
      write_canonical(bundle_root / artifact.path, artifact.value)
  write_canonical(bundle_root / "bundle.json", manifest_without_self_digest)
  ```
- [ ] Run all nine nodes; expected GREEN. Run PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_artifacts.py tests/gate2/unit/test_measurement.py tests/gate2/unit/test_decision.py; expected pass.
- [ ] Commit only the three assigned files.

### Task 9 — Independently recompute evidence bundles

**Dependencies:** Tasks 2–8. **Writer paths:** verifier module and verifier tests only. **Execution:** after producer artifact shape and workload/Root-C/fault observations freeze; commit feat(gate2): independently verify evidence bundles.

**Files:**

- **Create:** src/gate2/verify.py, tests/gate2/integration/test_bundle_verifier.py.
- **Modify:** none.
- **Test:** tests/gate2/integration/test_bundle_verifier.py.

**Interfaces:**

- **Consumes:** serialized bundle directory and exact schemas, not producer in-memory status objects.
- **Produces:** fail-closed verification report and verifier-derived protocol validity, accounting, scope, outcome/disposition, and eligibility. May reuse canonical byte/digest primitives, but must not import/call decision.py or producer validity/summary/bundle-building functions.

**Steps:**

- [ ] Write test_verifier_accepts_valid_closed_bundle, test_verifier_rejects_forged_validity_with_raw_attempts, test_verifier_rejects_forged_decision_and_disposition, test_verifier_rejects_digest_reference_and_closure_tampering, test_manifest_rewrite_cannot_prune_or_add_artifacts, test_verifier_rejects_schema_downgrade_or_untrusted_schema_path, test_verifier_rejects_symlink_escape_nonregular_and_unreferenced_files, test_verifier_rejects_semantic_tamper_after_all_digests_recomputed, test_verifier_rejects_synthetic_to_archive_or_production_relabel, test_verifier_recomputes_eligibility_without_adoption, test_verifier_does_not_call_producer_reducer_or_bundle_builder, and test_started_run_cannot_use_run_sentinel_to_cover_missing_attempt. The expected artifact set and schema dispatch come from trusted checked-in version/type allowlists plus preregistration, never from manifest claims.
- [ ] Test the public verifier solely against serialized bundles:
  ```python
  report = verify_bundle(bundle_root)
  assert report.valid is False
  assert report.recomputed_disposition == recomputed_disposition
  ```
- [ ] Add importable verifier stub and run PYTHONPATH=src python3 -m pytest -q tests/gate2/integration/test_bundle_verifier.py before behavior implementation. Expected RED is verifier-result assertion failure for malformed/forged bundles; import/collection failure is disqualified.
- [ ] Independently parse/recompute canonical digests, schema closure, exact seven-path artifact set, refs, frozen IDs, attempt/metric conservation, validity, required observations, synthetic scope, and decision precedence. Reject unknown properties, duplicates, missing/unexpected artifacts, dangling refs, changed bytes, forged summaries, untrusted schema paths, symlink/path escape, unreferenced load-bearing files, and any claimed status differing from recomputation.
- [ ] Duplicate only stable canonical byte/hash primitives if needed; implement a separate verifier-side parser and reducer and prove by import/call sentinel that producer decision/accounting functions are never invoked.
- [ ] Resolve every member under the bundle root before opening it:
  ```python
  resolved = candidate.resolve(strict=True)
  if root.resolve() not in resolved.parents or not resolved.is_file():
      return invalid("artifact path escapes root or is not regular")
  ```
- [ ] Run all twelve verifier tests; the valid-bundle positive control is GREEN and each attack is GREEN by fail-closed rejection. Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_bundle_verifier.py tests/gate2/unit/test_artifacts.py tests/gate2/unit/test_decision.py; expected pass.
- [ ] Commit only the two assigned files.

### Task 10 — Exercise a complete preregistered synthetic protocol

**Dependencies:** Tasks 2–9. **Writer paths:** end-to-end test file only unless integration falsifies a named owner module; then create a bounded repair task with that module's owner/path before editing. **Execution:** serial integration; commit test(gate2): cover complete synthetic evidence protocol.

**Files:**

- **Create:** tests/gate2/integration/test_protocol_end_to_end.py.
- **Modify:** none planned; repair any module contract through a separately assigned owner task.
- **Test:** tests/gate2/integration/test_protocol_end_to_end.py.

**Interfaces:**

- **Consumes:** preregistration, deterministic workload, Root-C observer, fault/recovery evaluator, measurement/accounting, decision reducer, producer artifact builder, independent verifier.
- **Produces:** reproducible valid clean-negative synthetic bundle; repeated deficit/eligibility only when all frozen predicates hold; distinct invalid/missing-evidence cases; exact process/attempt/artifact lineage.

**Steps:**

- [ ] Write test_end_to_end_valid_clean_negative_bundle_is_reproducible, test_three_fresh_process_attempts_can_only_reach_later_evaluation_eligibility, test_invalid_or_incomplete_end_to_end_attempt_never_becomes_clean_negative, and test_every_attempt_and_failure_remains_in_bundle.
- [ ] Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_protocol_end_to_end.py::test_end_to_end_valid_clean_negative_bundle_is_reproducible. This is an integration acceptance test authored after its dependencies exist; expected result is PASS. If it fails, classify the mismatch and return it to the exact owning task rather than claiming a pre-implementation RED. No behavior is implemented in this test-only task.
- [ ] Define a test-local `run_protocol(preregistration, bundle_root)` helper in this file that composes only frozen public APIs; it is not a production function or CLI. Use subprocess.run([sys.executable, "-c", ...]) for declared fresh-process attempts with temporary synthetic state. Three attempts support repeatability/eligibility only, never failure-rate, adoption, production, or archive claims.
- [ ] Assert exact output bundle determinism and lineage:
  ```python
  first = run_protocol(preregistration, tmp_path / "a")
  second = run_protocol(preregistration, tmp_path / "b")
  assert first.bundle_digest == second.bundle_digest
  assert set(first.attempt_ids) == set(preregistration.expected_attempt_ids)
  ```
- [ ] Run all four nodes; expected GREEN. Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2; expected pass.
- [ ] Commit only the new end-to-end test file.

### Task 11 — Final Gate-2 acceptance and durability checks

**Dependencies:** Tasks 1–10. **PRODUCT_WRITER_PATHS=NONE. SCHEDULER_STATE_WRITER_PATH:** `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/state.json` (exact task-packet-authorized scheduler metadata path only). This does not widen Gate-2 product ownership or authorize other `.orchestration/**` paths. **Execution:** serial root-owned integration/verification; no code changes unless returned to the exact module owner through an authorized repair task.

**Files:**

- **Create:** none.
- **Modify:** .orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/state.json (authorized compact Goal scheduler state only).
- **Test:** full tests/gate2 suite and existing read-only Root-C contract regression entrypoints.

**Interfaces:**

- **Consumes:** integrated Gate-2 implementation and test bundles; exact approved spec and v4 policy bindings.
- **Produces:** verified local implementation state for a later owner-directed status decision. No receipt outside the approved write domain and no Gate promotion.

**Steps:**

- [ ] Run PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2 tests/vip_fvs/integration/test_multisource_operational_path.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_search.py; expect Gate-2 and selected baseline regression tests to pass. Do not add FFmpeg/model work.
- [ ] Confirm generated artifacts are synthetic/local and temporary; verify no disposition exceeds ELIGIBLE_FOR_LATER_EVALUATION and no mechanism adoption exists.
- [ ] At the later owner implementation authorization, freeze `IMPLEMENTATION_START_HEAD` to the exact Root-F remote head at authorization. Audit all implementation-era write scope with `git diff --name-only "$IMPLEMENTATION_START_HEAD"..HEAD`; permitted product paths are `src/gate2/**`, `schemas/gate2/**`, `tests/gate2/**`, and `config/gate2/**` only if actually justified and authorized. The exact scheduler state path listed above may change at handoff as metadata, not as a Gate-2 product path. Separately retain immutable lineage values `PRODUCT_BASE=6ce41c7a9204eadace99b552af2b384a78a2cafb`, `APPROVED_SPEC_BLOB=90fe697995f141f25f783fa8a972c11961df9f8d`, and `APPROVED_PLAN_BLOB` frozen only after owner approval of the final corrected plan; never substitute the pre-review plan blob. A Root-C-base-to-HEAD lineage audit may include the authorized spec, plan, exact Goal scheduler-state metadata, and later Gate-2 implementation paths, but must prove `src/vip_fvs/**`, `experiments/persistent_local_index/**`, and shared canonical contracts remain unchanged. Classify any necessary shared change as `PRODUCED_CONTRACT_DELTA` and stop that edit.
- [ ] Run `bash scripts/verify-workspace.sh` on the execution worktree without switching branches; record its branch-precondition and Gate-0-only `src/` allowlist result as applicability evidence, not a pass if Gate-2 paths are rejected. Run the script's high-confidence secret audit against candidate files/index and an independent staged-tree secret scan. Run `git diff --check`, exact spec/policy blob checks, status/path attribution, then fetch and confirm a non-force fast-forward push is safe if a later owner-authorized implementation run reaches that gate.
- [ ] At implementation handoff, update only the exact scheduler state path above with the latest accepted substantive implementation/code frontier BEFORE the scheduler-state update, completed frontiers, open Problem IDs, and honest terminal/interim status. For current planning-stage durability, commit the corrected plan first, then update `current_head_sha` once to that corrected plan commit and bind `planning_artifact.path`, corrected plan blob SHA, and corrected plan commit SHA; preserve `pending_owner_action=REVIEW_IMPLEMENTATION_PLAN_AND_SELECT_EXECUTION_METHOD`. Commit the scheduler-state update once and do not create a further head-reconciliation commit. `current_head_sha` denotes the latest accepted substantive Root frontier represented by the state record, not the SHA of the commit containing that state record. Report the substantive frontier SHA separately from final remote HEAD.

## Dependency DAG summary

T1 unlocks T2 preregistration, T3 measurement/accounting, and T4 workload (peak: three writers). T5 waits for T1/T4 and owns the shared fixture file; T6 waits for T1/T3/T5 and reuses that fixture read-only. T7 waits for T1/T2/T3/T6; T8 waits for T1–7; T9 waits for T2–8; T10 waits for T2–9. T11 is serial root-owned verification and synchronization. No artificial shards are added to meet the later 10–16 target.

## Coverage trace

Freeze mutation/digest mismatch, missing preregistration fields, identity drift, post-hoc threshold, wrong fault point, fixture tamper, linked amendment and exact paired candidate identity (T2); required missing metric, retained invalid attempt, denominator/set mismatch, single-sample distribution, and NOT_OBSERVED confusion (T3); clean negative, precondition/invalid/insufficient precedence, reproduced deficit, ambiguous cause, no mechanism map, candidate invariant preservation, eligibility without adoption, and preselection/free-text override (T7); production/archive relabeling, forged validity/result, exact-seven-file closure, manifest pruning/addition, schema confusion, symlink/path escape, nonregular/unreferenced file, digest mismatch and semantic tamper after digest recomputation (T8–T9); Root-C write-boundary and source-binding duplicate/stale identity (T5/T11); writer contention, partial/excess vector tail, pre-commit SQLite abort, post-commit manifest failure, manifest ahead, short file, misalignment, row/byte disagreement on writer reconciliation, pre/post-IN_PROGRESS termination, thumbnail failure after commit, source failure continuation, retry/reopen, and deterministic exact-search/provenance (T5–T6/T10). Actual hard-kill partial append, power-loss behavior, field failure rate, and general reconstruction without a test seam remain NOT_OBSERVED; no Root-C hook is added.

## Future execution recommendation

After owner review, Subagent-driven development is recommended because post-contract-freeze modules have exclusive writer paths and several can proceed independently. The owner chooses between that method and Native execution; this plan does not choose on the owner's behalf.
