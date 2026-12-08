# VIP Route-to-P6 Composition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task after a separate implementation release. This plan is not execution authority.

**Goal:** Evaluate actual outcomes from the four approved retrieval routes using the already accepted P6 evidence and metric contracts.

**Architecture:** Prefer existing route and evaluation composition. Add a private adapter/runner only if inspection during released implementation proves that existing composition cannot connect actual route results to verified P6 inputs. Preserve authority commitments and abstentions; never synthesize ranked results and label them as route output.

**Tech Stack:** Existing Python `vip_fvs` route/contract modules, pytest, existing P6 mapping and metric functions. No new dependencies, public APIs, ranker or evaluation framework.

**Spec:** R164 completion decision `docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md` at canonical main `988d89d8ba31d5cc87e393b1a13d04699c51bc81`; engineering contract anchor `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`.

## Global Constraints

- Only four pairs: Text→POINT, Text→VIDEO_WINDOW, Image→POINT and Video→VIDEO_WINDOW.
- Preserve source media, occurrence identity, source-native PTS and rational timebase.
- Do not treat `ArmIdentity` alone as route-execution evidence.
- Keep typed errors, unavailable, ambiguous, exhausted and unsupported-cutoff states; never replace them with fabricated zero-valued metrics.
- Validate independently committed partition, annotation, judgment, pool and metric authorities before scoring.
- No real media, model/provider activity, downloads, P6-T4, P7, Gate promotion or implementation until separately released.

## Review Focus

- Candidate order or duplicate position changes during mapping: assert exact stable order and first-occurrence semantics.
- Source revision/occurrence or stream/timebase mismatch: assert mapping abstains and scoring refuses it.
- Missing route output, unavailable route, ambiguity, exhaustion or unsupported cutoff: assert explicit typed status and no fabricated score.
- Post-preflight authority substitution: assert original caller commitments reject replacement even if replacement objects recommit themselves.
- Route label without route invocation: assert each arm's call trace includes its actual existing route.

## R166 exact interface amendment (planning constraint)

The four arms are the existing pure-dense entrypoints below. This table fixes the call boundary and the result fields a released implementation must project; it does not authorize a new public adapter or change to shared route/evaluation contracts.

| Arm | Existing call and input | Existing ordered result projection | Identity/mapping boundary |
|---|---|---|---|
| Text→POINT | `mcp_tools.build_search_tool(context)`; invoke `search(query, top_k, metadata_filter=None)`, which constructs `DiscoveryRequest` and calls `discovery_service.discover(request, context=...)`. | `DiscoveryResult(status, index_availability, candidates)`; each `DiscoveryCandidate` carries `rank`, `score`, candidate type, generation/space/revision/occurrence refs, stream attribution and occurrence identity states, source sample PTS/timebase, plus evidence/binding states. | The public discovery projection intentionally omits source digest and uses opaque refs. Resolve only through the existing server-owned candidate-reference binding associated with this exact result. If that existing binding cannot supply a complete `PointCandidateIdentity`, stop before mapping/scoring; do not alter the shared projection in this packet. |
| Text→VIDEO_WINDOW | `mcp_tools.build_video_search_tool(index_root, generation_id, revision_id, admission_receipt_sha256, runtime)`; invoke `search_video(query, top_k)`, which calls `video_serving.search_admitted_video(...)` and `video_retrieval.rank_admitted_video_windows(...)`. | Result `operation/status/query/generation_id/revision_id/representation_kind/video_space_id/profile_fingerprint/hits`; ordered hits carry `rank`, `score`, source digest, stream, start/end-exclusive PTS, rational timebase, window fingerprint, and occurrence bindings. | Construct one V3 mapper identity per evidenced occurrence binding, preserving all window and source-occurrence identity. Missing/ambiguous occurrence evidence refuses mapping. |
| Image→POINT | `mcp_tools.build_search_by_image_tool(context)`; invoke `search_by_image(reference_id, top_k)`, which calls `context.engine.query_image_reference(...)` with the trusted registered reference and attested POINT context. | Ordered POINT `hits` retain rank/score and, when verified, generation/space/point key, source digest/revision, occurrence, selected stream, source sample PTS and timebase. The query reference digest/provenance remains query provenance, not candidate identity. | Use only verified candidate-side identity fields from the actual result to construct `PointCandidateIdentity`; never infer candidate identity from the query image. Refusal or incomplete candidate identity is unscored. |
| Video→VIDEO_WINDOW | `mcp_tools.build_search_by_video_reference_tool(context, session_history, session_key, resolver_history)`; invoke `search_by_video(reference_id, top_k)`, which calls `video_serving.search_by_video_reference(context, reference_id, top_k)`. | Result `operation/status/query_modality/query_media_sha256/query_provenance/hits`; ordered hits carry rank/score, video-space/profile identity, window fingerprint, source digest, stream, integer PTS interval/timebase, occurrence bindings and processor receipt. | Bind query media provenance separately from each candidate window. Map each candidate occurrence with its own V3 origin authority; do not substitute the query source's coordinate authority. |

All four calls are the existing dense routes; do not substitute `build_hybrid_point_search_tool` or terminology/fusion search. Route-call completion is not proof that the result prefix is exhaustive.

### Existing evaluation and authority interfaces

- Construct the existing `QueryMetricInput` with `schema_version=EVIDENCE_METRIC_INPUT_SCHEMA_VERSION`, explicit real claim withheld as unqualified, actual invocation `ArmIdentity`, `RetrievalExecutionStatus`, candidate mapping states, and mandatory `RankPrefixSupport` plus the independently committed `eligible_universe_digest`. Do not use legacy synthetic defaults or claim real-domain qualification: `QueryMetricInput.__post_init__` currently accepts only `EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION`.
- Preserve `RankedCandidate.rank` order and map `MappingOutcome.UNIQUE_MAPPED`, `UNMAPPED`, and `AMBIGUOUS` to `CandidateMappingState.MAPPED`, `UNMAPPED`, and `AMBIGUOUS`. `INVALID_OR_INCOMPATIBLE` refuses construction/scoring; keep it in the route/mapping execution record. Map an invocation exception/refusal to `FAILED`, no attempted invocation to `UNEXECUTED`, successful empty response to `SUCCESS` with zero emitted candidates, and an explicitly bounded prefix to `SUCCESS_TRUNCATED`. Use `SUCCESS_EXHAUSTED` and `exhaustion_verified=True` only with independently verified full eligible-universe coverage and its digest. A short list or `NO_MATCH` response alone never proves exhaustion.
- Map only through `map_candidate_to_movement_instances_v3(candidate, verified_manifest, candidate_origin_authority=..., expected_candidate_origin_authority_commitment=...)`. The authority must bind source ID/digest/revision, occurrence, selected stream, rational timebase, coordinate domain and origin, and its expected commitment must come from the independently anchored evaluation input.
- Use evidence-qualified `MetricAuthorityBinding`: `expected_partition_input_commitment` and `expected_partition_commitment`; independently expected V3 annotation commitment; and ordered `(expected_judgment_manifest_commitment, expected_pool_commitment)` pairs. These roots must be supplied by a precommitted evaluation manifest/authorization outside the objects being checked. Reverify via `_reverify_metric_authority_binding` before `compute_query_metrics`; never self-derive the expected commitment from the presented manifest, pool or judgment objects.
- Existing entrypoints, result projections, V3 mapper and metric/verifier callables are the only shared interfaces in scope. If a route lacks an exact candidate identity/origin needed to form the existing V3 input, stop and request a specific adjudication. Do not modify `eval_metrics.py`, route projections, or shared retrieval adapters under this plan.

---

### Task 1: Establish a discriminating actual-route composition contract

**Files:**
- Create: `tests/vip_fvs/integration/test_eval_p6_route_composition.py`
- Reference: `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`
- Reference: `src/vip_fvs/eval_metrics.py`
- Reference: `src/vip_fvs/eval_contracts.py`
- Reference: existing route builders in `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/video_serving.py` and existing POINT retrieval modules

**Interfaces:**
- Consumes the exact four callable/input/result contracts in the R166 amendment above; `MetricAuthorityBinding`, evidence-qualified `QueryMetricInput`, V3 origin authority/mapping, and `compute_query_metrics`.
- Produces a test fixture that invokes each named entrypoint, records its actual call and result projection, and refuses before metric input if the route cannot supply a complete V3 candidate identity or independent authority root.

- [ ] Add one positive composed case per approved modality/representation pair; assert route invocation, complete arm identity, query provenance, ordered candidate identity, source occurrence, digest, stream and native timing fields.
- [ ] Add fail-closed cases for route error/unavailable, empty/exhausted response, duplicate or ambiguous mapping, mismatched authority, and insufficient result prefix for requested metric cutoff.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py`; expect positive cases to fail at the missing composition seam while existing `test_eval_p6_contract_integration.py` remains the synthetic contract baseline.

### Task 2: Add only the minimum internal composition seam

**Files:**
- Create only if Task 1 proves existing composition cannot connect the named contracts: `src/vip_fvs/eval_runner.py`
- Test: `tests/vip_fvs/integration/test_eval_p6_route_composition.py`

**Interfaces:**
- Input: frozen evaluation authority bundle with externally rooted expected commitments, one named existing route callable per arm, typed query and policy.
- Output: existing evidence-qualified `QueryMetricInput`/metric result contracts and a per-arm execution record; no public service/API. Any candidate identity gap or accepted shared-contract change stops for separate adjudication.

- [ ] Before scoring, validate independently anchored partition/annotation/judgment/pool commitments and freeze query population, candidate pool, policy, bootstrap authority and input commitments.
- [ ] Call the existing route and translate its actual result in its existing rank order; preserve unknown/unmapped candidates and typed retrieval status rather than fabricating movement IDs or scores.
- [ ] Bind arm identity and query provenance from the actual invocation; reject requested modality/target mismatch.
- [ ] Map POINT and VIDEO_WINDOW candidates only through the existing V3 mapper with an independent coordinate-origin authority commitment; preserve source/revision/occurrence/stream/PTS/timebase and mapping outcomes.
- [ ] Verify caller-held original commitments before invoking existing metric functions; preserve cutoff-unavailable and failure states.
- [ ] Run the new focused test and existing owning suites: `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py tests/vip_fvs/unit/test_eval_metrics.py`.

### Task 3: Record bounded synthetic composition evidence

**Files:**
- Create: `docs/agent-runs/<authorized-run-id>/RECEIPT.md`
- Test source files from Tasks 1–2 only

**Interfaces:**
- Consumes exact run SHA, command outputs, test exit codes and tool/environment identity.
- Produces a synthetic-only receipt with each route arm, tested refusal states and explicit limitations.

- [ ] Run only the focused commands above plus the exact workspace verifier authorized for the isolated feature worktree; do not repeat the 923-test campaign.
- [ ] Record actual command, counts, environment, clean/dirty state, source-authority `DISABLED_BY_OWNER`, and any skipped reference-pack check honestly.
- [ ] Stop before real evaluation, P6 route-dependent qualification, P6-T4, P7 or Gate action; request a separate adjudication.

**Dependencies:** separate code-execution release; accepted four routes and P6 Tasks 1–8. This plan does not grant that release.

**Acceptance:** all four actual routes feed existing P6 contracts; no synthetic route attribution; authorities independently verified; rank/order/provenance/native timing preserved; failures and unsupported cutoffs remain explicit; focused checks pass.

**Stop condition:** route contracts, authority roots or candidate identity cannot be established without a new product feature or broader authority.
