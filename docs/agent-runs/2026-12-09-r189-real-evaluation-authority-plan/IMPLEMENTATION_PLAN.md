# Real-Evaluation Authority Extension Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` task by task. Keep all work on a separately authorized implementation branch; R189 grants planning only. Do not use a reviewer swarm or dispatch implementation work under this plan without a later execution ruling.

**Goal:** Add a fail-closed, synthetic-fixture-qualified path for one natural-language Text→VIDEO_WINDOW exploratory evaluation through existing P6 metrics.

**Architecture:** Reuse the current partition, annotation, judgment/pool verifiers, route builder and metric formulas. Add a versioned text-query population that explicitly links a natural-language query to a genuine QUERY-role source asset, and a real-domain run-authority envelope that must validate before calling the route. Carry its commitments through query input, result, scope and aggregation; explicitly refuse real-domain paired analysis in this first scope. Preserve every synthetic v2/v3 digest and behavior.

**Tech Stack:** Existing Python dataclasses, P6 evaluation contracts, `pytest`; no new dependencies.

**Spec:** `docs/agent-runs/2026-12-09-r187-real-evaluation-readiness/READINESS_DESIGN.md` at `4c134c2d5c545739ab82bda5a199f5d3f57f8a2b`.

## Global Constraints

- The synthetic-only `QueryMetricInput` path remains unchanged; the real-domain branch requires independently expected authority roots.
- The natural-language text query is not a video asset. Its manifest separately names a genuine QUERY-role source asset that grounds the query's target and leakage component.
- The first qualified software scope is one existing Text→VIDEO_WINDOW route and `TRACK_E_EXPLORATORY` only. No claim of four real route equivalents or human-gold/confirmatory results.
- Verify partition, annotation/crosswalk and query-specific judgment/pool authority with existing verifiers and separately held expected commitments; a self-derived digest is not an independent root.
- Verify the frozen run/query/corpus/runtime authority before route invocation; on missing or mismatched authority, route-call count must remain zero.
- Reuse `compute_query_metrics`, `OBSERVED` / `NOT_OBSERVED`, current denominator and rank-prefix rules. Failed, unexecuted, empty and insufficiently judged cases remain in the frozen population.
- In the real-domain branch, expose numeric recall only when the frozen eligible gallery is independently enumerated and every gallery item has a non-`UNKNOWN` judgment in the verified pool. Otherwise strict/broad pooled and exhaustive recall remain `NOT_OBSERVED` with no numeric value and an explicit incomplete/unknown-pool reason. Never infer completeness from a top-K response. Preserve existing synthetic formulas and digests.
- Do not infer candidate-pool completeness or route exhaustion from a returned top-K prefix. Preserve source identity and native PTS/timebase constraints in candidate mapping.
- Do not modify public retrieval response contracts, start real media/model/provider work, fetch dependencies, activate a pilot, activate P6-T4/P7, promote a Gate, or integrate to engineering/main.
- Rights/consent, source lineage, reviewer qualifications, operational authorization, exact runtime selection and real run authorization remain external evidence and authority; software checks only their supplied, independently rooted commitments.

## Review Focus

1. **A text query must not masquerade as a query video asset.** Test the explicit `query_id` → `query_source_asset_id` relationship and reject unbound/ambiguous sources.
2. **No unauthorized route call may occur.** Test missing, stale or substituted query/run/partition/runtime roots with a callback counter fixed at zero.
3. **The commitment must survive all P6 layers.** Test query input, query result, comparison scope, aggregate re-verification, and explicit paired-analysis refusal.
4. **Synthetic contracts must remain byte-compatible.** Pin v2/v3 schema IDs and pre-change deterministic synthetic input/result/aggregate commitment fixtures.
5. **Exploratory evidence must not become human gold by implication.** Reject `TRACK_C_HUMAN_GOLD` in this first real-domain scope; no software fixture may claim reviewer qualification or run authorization.

## Evidence-Gap Reconciliation

The frozen pilot protocol (§6) prohibits recall calculations against an incomplete or unknown candidate pool. In the current metric implementation, `compute_query_metrics` derives `gallery_complete` from verified judgments over `gallery_universe`; exhaustive recall is `NOT_OBSERVED` unless that is complete, while pooled recall can still be numeric using the observed positive judgments. That pooled behavior is an existing synthetic contract and must not be changed globally. The smallest real-domain closure is a real-only projection guard: keep the metric result and all other supported measures, but set strict/broad pooled and exhaustive recall to `NOT_OBSERVED` with no value whenever independent complete eligible-gallery coverage and non-`UNKNOWN` judgments are not established. Bind the coverage/completeness evidence into the real result and aggregate commitments. A top-K ranking or self-asserted pool digest is insufficient.

---

## File and Interface Ownership

| File | Planned responsibility |
|---|---|
| `src/vip_fvs/eval_contracts.py` | Immutable `TextQueryRecord` and `TextQueryPopulationManifest`; verify exact query text digest and manifest commitment. No dependency on `eval_partitions.py` (that module already imports this file). |
| `src/vip_fvs/eval_metrics.py` | `RealEvaluationRunManifest`, `RealEvaluationAuthorityBinding`, real-only version identifiers, query-source mapping against existing verified partition/crosswalk, real input/result/scope commitments, aggregate re-verification, real-only incomplete-pool recall suppression, and explicit paired real-domain refusal. Existing synthetic metric formulas remain unchanged. |
| `src/vip_fvs/eval_runner.py` | Pre-invocation real-domain validation for the selected Text→VIDEO_WINDOW builder; post-invocation identity/provenance checks remain mandatory. Synthetic route behavior remains unchanged. |
| `tests/vip_fvs/unit/test_eval_contracts.py` | Text-query manifest schema, exact-text commitment and malformed-manifest refusal. |
| `tests/vip_fvs/unit/test_eval_metrics.py` | Real authority binding, version/commitment continuity, metric and denominator behavior, complete versus incomplete/unknown-pool recall status, aggregate integrity, and paired refusal. |
| `tests/vip_fvs/integration/test_eval_p6_route_composition.py` | Reuse the existing actual Text→VIDEO_WINDOW builder fixture to exercise authorized synthetic preflight, route, mapping, P6 metric and authority-bound result; use call counters for preflight refusals. |

Do not edit `src/vip_fvs/eval_partitions.py`, `src/vip_fvs/eval_contracts.py` source-media admission logic, public MCP response schemas, or the other three route builders. Existing partition/rights tests remain the owner of those contracts.

## Proposed Interfaces

Names below are the implementation contract for this plan; changing a shared contract or the query/source semantics requires stopping for Architect adjudication.

```python
@dataclass(frozen=True)
class TextQueryRecord:
    query_id: str                 # opaque ID in the text-query namespace
    query_text: str               # exact UTF-8 content; never normalized silently
    intent_family_id: str          # paraphrases remain in one frozen family
    query_source_asset_id: str    # genuine QUERY-role video asset; not the text query itself

@dataclass(frozen=True)
class TextQueryPopulationManifest:
    evaluation_id: str
    split_id: str                 # frozen population/split label
    ordered_query_ids: tuple[str, ...]
    records: tuple[TextQueryRecord, ...]
    schema_version: str = "vip.eval.text_query_population.v1"

def verify_text_query_population(
    manifest: TextQueryPopulationManifest,
    *, expected_manifest_commitment: str,
) -> VerifiedTextQueryPopulationManifest | None: ...

@dataclass(frozen=True)
class RealEvaluationRuntimeManifest:
    code_revision: str
    generation_id: str
    revision_id: str
    semantic_space_id: str
    profile_fingerprint: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    processor_identity: str
    processor_digest: str
    tokenizer_identity: str
    tokenizer_digest: str
    runtime_identity: str
    runtime_version: str
    device_policy: str
    configuration_commitment: str

@dataclass(frozen=True)
class RealEvaluationRunManifest:
    evaluation_id: str
    query_population_commitment: str
    partition_commitment: str
    annotation_commitment: str
    eligible_corpus_commitment: str
    metric_policy_digest: str
    arm_identity: ArmIdentity          # must be TEXT → VIDEO_WINDOW
    runtime_manifest: RealEvaluationRuntimeManifest
    track: JudgmentTrack               # must be TRACK_E_EXPLORATORY
    schema_version: str = "vip.eval.real_run_manifest.v1"

def verify_real_evaluation_run_manifest(
    manifest: RealEvaluationRunManifest,
    *, expected_manifest_commitment: str,
) -> VerifiedRealEvaluationRunManifest | None: ...

@dataclass(frozen=True)
class RealEvaluationAuthorityBinding:
    metric_authority: MetricAuthorityBinding
    verified_query_population: VerifiedTextQueryPopulationManifest
    expected_query_population_commitment: str
    verified_run_manifest: VerifiedRealEvaluationRunManifest
    expected_run_manifest_commitment: str
    # These expected roots are supplied independently of the bundle being checked.
```

The `TextQueryPopulationManifest` commitment projection includes exact text digests rather than plaintext, opaque query IDs, intent-family IDs, source-asset IDs, split, order and schema. It verifies that each text record's UTF-8 digest matches the exact invocation string. The source asset remains an actual video record, independently rights/lineage checked and mapped by the existing V3 crosswalk. The initial contract requires the set of referenced source asset IDs to exactly cover the partition's primary QUERY-role assets; repeated source IDs may support multiple frozen paraphrases, but no source asset may be interpreted as a text query ID.

The run manifest freezes the exact evaluation/query/partition/annotation/corpus/metric-policy roots and the chosen arm. Its runtime record includes code revision, admitted generation/revision, semantic space/profile, model/revision/weights digest, processor and tokenizer identities/digests, runtime identity/version, device policy and configuration commitment. Before route invocation, the preflight compares every identity exposed by the trusted builder/runtime against this record; if the existing trusted context cannot expose one of the required identities, the implementation stops before invocation. Expected query/run roots must be supplied independently. A valid hash proves content consistency only; it does not establish rights, reviewer qualifications or permission to execute.

Version the real-only P6 input, comparison scope, query result and aggregate report separately (proposed `vip.eval.metric_input.real.v1`, `vip.eval.comparison_scope.real.v1`, `vip.eval.query_metrics_result.real.v1`, `vip.eval.aggregate_metrics_report.real.v1`). Keep current synthetic v2/v3 identifiers and their canonical projections unchanged. Add an explicit real-evidence input-contract variant; do not label external authorization as established merely because the enum/domain says `REAL_EVALUATION_AUTHORIZED`.

## Task 1: Freeze Natural-Language Query Population

**Files:**
- Modify: `src/vip_fvs/eval_contracts.py`
- Test: `tests/vip_fvs/unit/test_eval_contracts.py`

**Interfaces:** Produces the two query-population dataclasses and `verify_text_query_population` above. No partition imports; partition relationship is checked by `RealEvaluationAuthorityBinding` in Task 2.

- [ ] **Step 1: Add failing `TextQueryPopulationManifest` cases.** Test exact UTF-8 text digest, deterministic ordered manifest commitment, opaque `query_id` distinct from the explicitly named source asset, paraphrase `intent_family_id`, and `query_source_asset_id`. Test rejection of duplicate/empty IDs, missing or duplicate records, text digest mismatch, empty family/source ID, and order substitution.
- [ ] **Step 2: Run the focused selector against the frozen base.** Run `PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k text_query_population`. Expected RED: the new manifest/verifier API is absent; do not count import/environment failures as behavioral RED.
- [ ] **Step 3: Implement the immutable records and verifier in `eval_contracts.py`.** Hash exact UTF-8 text in the commitment projection; keep plaintext out of projections and diagnostic errors. `verify_text_query_population` returns a token-backed verified manifest only when the independently held commitment matches.
- [ ] **Step 4: Rerun the same selector.** Expected: all new text-query contract cases pass; existing contract cases remain unaffected.
- [ ] **Step 5: Commit only these source/test paths.**

## Task 2: Add Fail-Closed Real-Domain Metric Authority

**Files:**
- Modify: `src/vip_fvs/eval_metrics.py`
- Test: `tests/vip_fvs/unit/test_eval_metrics.py`

**Interfaces:** `RealEvaluationAuthorityBinding` wraps the already verified `MetricAuthorityBinding`; `QueryMetricInput` adds an optional real-domain binding. The real domain is valid only for evidence-qualified input, the real-only schema versions, Text→VIDEO_WINDOW, and `TRACK_E_EXPLORATORY`.

- [ ] **Step 1: Add a deterministic valid synthetic real-authority fixture and discriminating tests.** Reuse `_authority_metric_inputs()` and its existing partition/annotation/judgment roots. Bind one `TextQueryRecord` per actual primary QUERY-role asset (allow multiple text records per source asset), keeping text `query_id` distinct from asset ID. Add cases for valid real Track E input; missing/wrong query root; wrong run root; text/source binding mismatch; query source absent from the primary partition; source crosswalk not uniquely mapped; rights/quarantine or annotation-root mismatch; unsupported route; Track C rejection; and an incomplete or `UNKNOWN` gallery pool. Assert the latter case can preserve valid precision/rank-prefix observations but cannot expose numeric real pooled or exhaustive recall. Add a test that the authorized real input succeeds while the current pre-change guard fails at `QueryMetricInput` construction.
- [ ] **Step 2: Run `PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'real_domain_authority or real_query_source_binding or real_track_c_refusal'`.** Expected behavioral RED on the exact frozen source: `QueryMetricInput` refuses `REAL_EVALUATION_AUTHORIZED`. Preserve output and make no source edit until that result is observed in a later implementation authorization.
- [ ] **Step 3: Implement versioned `RealEvaluationRunManifest` and `RealEvaluationAuthorityBinding`.** Reverify all existing T1/T2/T5 content with `_reverify_metric_authority_binding`; verify the query population and run commitments against independent expected roots; require Text→VIDEO_WINDOW + Track E; check every query record's source asset is a real primary query asset with exactly one V3 movement crosswalk; match the manifest's query IDs to complete query-specific judgment/pool authorities. Bind query IDs to the ordered text-query population, not by equating them to source asset IDs. Do not derive expected roots from the object under test.
- [ ] **Step 4: Add the real-only `QueryMetricInput` branch.** Preserve all v2/v3 defaults and projections byte-for-byte. For real schema, require the authority binding and populate derived query, partition, annotation, gallery, pool, policy, component/leakage and run commitments from verified content. The input commitment binds exact query-content digest, intent family, source asset relation, route/runtime root, corpus root, candidate pool, judgment authority, policy, submitted ranking, status and rank-prefix evidence. Do not make a completeness assertion from the returned ranking or caller-provided pool digest alone.
- [ ] **Step 5: Rerun the same focused selector.** Expected: valid synthetic Track E real-domain authority passes using existing metric formulas; each absent, substituted, unauthorized or mismatched authority fails closed; existing synthetic cases remain unchanged.
- [ ] **Step 6: Commit only `eval_metrics.py` and its owning unit test file.**

## Task 3: Carry Authority Through Results, Aggregation, and Paired Refusal

**Files:**
- Modify: `src/vip_fvs/eval_metrics.py`
- Test: `tests/vip_fvs/unit/test_eval_metrics.py`

**Interfaces:** Real-domain query results use the real-only result/scope schemas; `aggregate_query_metrics` accepts only a complete, ordered single-route Track E real population with the same verified authority roots. `compute_paired_comparison` explicitly refuses real-domain results in R189 scope.

- [ ] **Step 1: Add failing commitment-continuity tests.** Starting from one valid authority-bound input, test that changing query content, intent family, source asset relation, run root, corpus root, query/pool root, metric policy or route identity invalidates the query input/result commitment and `verify_query_metrics_result`. Test `ComparisonScope.shared_projection()` and `query_case_projection()` include population and per-query roots. A real fixture with incomplete gallery judgments or any `UNKNOWN` must yield `NOT_OBSERVED` with `value=None` for strict/broad pooled and exhaustive recall; complete independently frozen and judged gallery fixtures may expose numeric recall.
- [ ] **Step 2: Add failing aggregation tests.** Require every ordered frozen query ID exactly once, retain failed/unexecuted/empty/insufficient-judgment results, and reject missing, duplicate, reordered, substituted, authority-stripped, or cross-manifest result sets. Verify report commitment binds result commitments and full shared/query scopes.
- [ ] **Step 3: Add a paired-scope rejection test.** `compute_paired_comparison` must refuse `REAL_EVALUATION_AUTHORIZED` before calculating statistics. Synthetic v2/v3 paired behavior remains byte-compatible; R189 does not qualify real paired comparisons.
- [ ] **Step 4: Run focused tests before implementation and record behavioral RED.**

```bash
PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'real_query_result_commitment or real_population_aggregate or real_paired_comparison_refused'
```

Expected: new real-schema tests fail because result/scope/aggregate integrity does not yet carry the new query/run authority and paired code has no real-domain refusal.

- [ ] **Step 5: Implement conditional real-only projections and schema branches.** Update `QueryMetricsResult`, its projection/verifier, `ComparisonScope`, `_result_projection`, aggregate re-verification and `_aggregate_projection`. During aggregate verification call the real authority verifier for every result, require complete ordered manifest coverage and one stable arm; preserve all cases and P6 `NOT_OBSERVED` accounting. In real-only result construction, gate every pooled and exhaustive recall value on independently verified complete eligible-gallery coverage and no `UNKNOWN` judgment across that gallery; otherwise retain `NOT_OBSERVED` and report the pool/judgment cause in explanatory fields. Do not treat the returned prefix as an exhaustive pool. Add an early real-domain refusal in paired-comparison validation. Do not alter existing synthetic projection payloads or metric formulas.
- [ ] **Step 6: Rerun the same selector plus existing focused commitment/aggregate/paired selectors.** Expected: new real-domain cases pass or refuse as specified; existing synthetic tests pass with unchanged schema IDs and pinned commitments.
- [ ] **Step 7: Commit only `eval_metrics.py` and its owning unit tests.**

## Task 4: Require Pre-Invocation Authority for Text→VIDEO_WINDOW

**Files:**
- Modify: `src/vip_fvs/eval_runner.py`
- Test: `tests/vip_fvs/integration/test_eval_p6_route_composition.py`

**Interfaces:** Add a private `_preflight_real_text_video_invocation(...) -> None` called by `compose_route_execution` before `route_callable(**route_arguments)`. It consumes the verified real authority, exact query record and trusted callable/context; it refuses on any mismatch. Post-invocation `_route_query_provenance` and `_route_execution_identity` checks remain required.

- [ ] **Step 1: Extend the existing actual Text→VIDEO_WINDOW fixture with call-counter RED cases.** For missing run authority, wrong query text/digest, wrong query ID, source asset mismatch, substituted `ArmIdentity`, wrong generation/revision/profile/runtime commitment and unauthorized Track C, assert refusal and `route_call_count == 0`.
- [ ] **Step 2: Run `PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py -k real_text_video_preflight`.** Expected RED: the existing composition invokes before identity/provenance checks and has no real preflight.
- [ ] **Step 3: Implement the preflight using the existing `build_video_search_tool` closure.** Before invocation, derive generation/revision/admission receipt, runtime profile fingerprint and semantic space from the trusted bound inputs; compare to the frozen run manifest and route arm. Compare exact `route_arguments['query']` to the frozen text record. Read profile-bound model/revision/weights, processor and tokenizer digests/identities, runtime and device policy from the trusted runtime profile/loader context; if any required identity cannot be derived before invocation, stop this implementation path and return `BLOCKED_REAL_EVALUATION_AUTHORITY_CONTRACT`; do not invoke the route and do not broaden source contracts speculatively.
- [ ] **Step 4: Reuse the existing route-result identity/provenance and V3 candidate mapping checks after invocation.** The actual result must still match the frozen arm/runtime and exact text; only then construct `QueryMetricInput` and call `compute_query_metrics`. Nonempty rankings remain truncated unless an existing independent exhaustion authority is supplied.
- [ ] **Step 5: Rerun the RED selector and the existing actual Text→VIDEO_WINDOW composition selector.** Expected: call counter remains zero for every invalid preflight case; one authorized synthetic fixture reaches route→candidate projection→V3 mapping→real-schema P6 metrics, while real media/model activation remains disabled.
- [ ] **Step 6: Commit only the runner and its owning integration test.**

## Task 5: Focused End-to-End Synthetic Qualification and Handoff

**Files:**
- Modify only the already-owned source/test paths from Tasks 1–4.

- [ ] **Step 1: Run the owning focused suites.**

```bash
PYTHONPATH=src:experiments python -m pytest -q tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/unit/test_eval_metrics.py tests/vip_fvs/integration/test_eval_p6_route_composition.py
```

Expected: all pass. This is the complete focused ownership set; do not repeat the 923-execution integrated campaign.

- [ ] **Step 2: Verify syntax, compatibility, ownership and candidate.** Run `python -m py_compile` on the three changed source files and two changed test files; run `git diff --check`; assert the modified path set is exactly `src/vip_fvs/eval_contracts.py`, `src/vip_fvs/eval_metrics.py`, `src/vip_fvs/eval_runner.py`, `tests/vip_fvs/unit/test_eval_contracts.py`, `tests/vip_fvs/unit/test_eval_metrics.py`, `tests/vip_fvs/integration/test_eval_p6_route_composition.py`. Run required workspace and secret checks on the exact candidate. No tests beyond the focused ownership set unless a concrete uncovered contract dependency is adjudicated.
- [ ] **Step 3: Record evidence limits.** State that tests use synthetic fixtures only. Do not claim rights, consent, human-reviewer qualification, real route quality, model/runtime qualification, or operational authorization from synthetic tokens/roots.
- [ ] **Step 4: Submit the immutable candidate for the authorized review/adjudication frontier.** Keep engineering/main and all real-run/Gate boundaries unchanged.

## Executable Acceptance and Stop Conditions

Implementation is accepted only when a synthetic fixture can pass the complete authority chain and every authority mismatch fails before route invocation; its commitment survives query input → query result → comparison scope → complete aggregate; incomplete or unknown candidate-pool coverage never yields numeric real pooled/exhaustive recall; real paired analysis is explicitly refused; current synthetic schema IDs, projections, digest fixtures and denominator behavior remain unchanged; and the exact focused ownership suite passes.

Stop with `BLOCKED_REAL_EVALUATION_AUTHORITY_CONTRACT` if natural-language query-to-source-video semantics cannot be established without pretending text is a video asset; if a primary QUERY-role source cannot map uniquely through V3; if exact query/runtime/corpus roots cannot be independently frozen; if pre-invocation route identity cannot be derived from the existing trusted builder; if the aggregate/paired contract requires a material broader redesign; or if any existing shared/public response contract must change. Do not use R189 to implement a workaround.

Software verification cannot create rights, consent, reviewer qualifications, adjudication, resource ceilings, disclosure/retention approval, or run authorization. The frozen pilot protocol must still be satisfied separately. This plan does not authorize real media, models/providers, dependencies, a pilot run, P6-T4, P7, Gate promotion, canonical-main product integration or production.
