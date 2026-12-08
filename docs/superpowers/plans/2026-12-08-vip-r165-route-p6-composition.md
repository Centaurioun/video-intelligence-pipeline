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

---

### Task 1: Establish a discriminating actual-route composition contract

**Files:**
- Create: `tests/vip_fvs/integration/test_eval_p6_route_composition.py`
- Reference: `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`
- Reference: `src/vip_fvs/eval_metrics.py`
- Reference: `src/vip_fvs/eval_contracts.py`
- Reference: existing route builders in `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/video_serving.py` and existing POINT retrieval modules

**Interfaces:**
- Consumes existing `ArmIdentity`, `QueryMetricInput`, `RankedCandidate`, `RetrievalExecutionStatus`, candidate-to-movement mapping, verified authority bindings, and the four current route result contracts.
- Produces an integration test fixture whose route results are obtained from each actual route entrypoint and whose metric inputs are derived only from those results.

- [ ] Add one positive composed case per approved modality/representation pair; assert route invocation, complete arm identity, query provenance, ordered candidate identity, source occurrence, digest, stream and native timing fields.
- [ ] Add fail-closed cases for route error/unavailable, empty/exhausted response, duplicate or ambiguous mapping, mismatched authority, and insufficient result prefix for requested metric cutoff.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py`; expect positive cases to fail at the missing composition seam while existing `test_eval_p6_contract_integration.py` remains the synthetic contract baseline.

### Task 2: Add only the minimum internal composition seam

**Files:**
- Create only if Task 1 proves it is required: `src/vip_fvs/eval_runner.py`
- Modify only if required by the actual contract: `src/vip_fvs/eval_metrics.py` or existing route adapter owner file
- Test: `tests/vip_fvs/integration/test_eval_p6_route_composition.py`

**Interfaces:**
- Input: frozen evaluation authority bundle, one existing route callable per arm, typed query and policy.
- Output: existing evidence-qualified `QueryMetricInput`/metric result contracts and a per-arm execution record; no public service/API.

- [ ] Before scoring, validate independently anchored partition/annotation/judgment/pool commitments and freeze query population, candidate pool, policy, bootstrap authority and input commitments.
- [ ] Call the existing route and translate its actual result in its existing rank order; preserve unknown/unmapped candidates and typed retrieval status rather than fabricating movement IDs or scores.
- [ ] Bind arm identity and query provenance from the actual invocation; reject requested modality/target mismatch.
- [ ] Map POINT and VIDEO_WINDOW candidates through the existing movement-instance mapper; preserve source/revision/occurrence/stream/PTS/timebase and mapping outcomes.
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
