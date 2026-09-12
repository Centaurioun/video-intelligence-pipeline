# Luna Review: Cycle 1 Architecture Fidelity

**Review date:** 2026-09-12  
**Artifact reviewed:** `docs/implementation-spec-v1.1.md`  
**Contracts reviewed:** `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`, `docs/architecture/ASTRA_DECISION_REGISTER.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`  
**Scope:** Cycle 1 requirement/architecture fidelity and leakage into later gates. This is a documentation review only; no specification, production code, media, or runtime state was changed.

## Summary

**PASS, with bounded clarification gaps.** The draft preserves the approved Gate-0 question and the principal architecture boundaries: one local sampled-visual semantic arm, one transparent metadata floor, source-disjoint evaluation, blinded human judgments, deterministic 2 FPS sampling, exact local cosine scoring, immutable/rebuildable artifact intent, and fail-closed local-only execution. It does not materially pull cloud providers, ASR, VDF, fusion, vector services, UI, editing/rendering, or archive-scale infrastructure into Cycle 1.

No production-implementation blocker was found in the scope language. Before approval, the specification should make the canonical evidence, typed-interval, and policy envelopes explicit in its artifact schemas, and reconcile the prerequisite status vocabulary described below.

## PASS findings

### 1. Gate question and boundaries are faithful

Sections 1 and 8 of the draft (lines 9–27 and 138–155) match the Gate-0 contract's retrieval-diagnostic question and two-arm design. The draft correctly describes a sampled visual retrieval experiment rather than native-video reasoning, temporal-motion understanding, frame accuracy, editorial productivity, or a production search system.

The non-goal list is consistent with the approved prohibited dependencies: cloud/provider dispatch, ASR/transcripts, VDF, canonicalization, fusion/reranking, vector services, Drive, queues/schedulers, UI, editing/rendering, AI QC, GPU rental, and full-archive indexing are excluded (lines 23–27). This is consistent with decisions D02, D03, D18, D21, D22, and D25.

### 2. Evaluation design and validity controls are faithful

The draft carries forward the required 24 positive queries (six per family), eight plausible-absent queries, eight development queries, source-disjoint development/evaluation data, at least three sessions and six revisions, two independent reviewers, adjudication, and blinded union-of-top-ten review (lines 84–93 and 109–122). This satisfies the D26/D27 benchmark boundary; labels are not ranker input and the primary metric remains query-macro grade-2 `Hit@10`.

The metadata baseline is correctly described as a transparent floor, not a validated manual-workflow or productivity baseline (lines 140–143). This preserves the Cycle 4 refinement and prevents a paired lift from being reported as human-time savings.

### 3. Temporal and VFR invariants are faithful

The four-second, non-overlapping, half-open windows and exact `start + {0.0, 0.5, 1.0, ...}` 2 FPS target schedule are stated explicitly (lines 124–136). The draft retains selected PTS, stream index, time base, duplicate suppression, and missing/ambiguous mapping as coverage failure. It expressly prohibits `seconds × FPS` frame derivation. This is aligned with D10/D11 and the post-Astra correction of the former 2 FPS arithmetic error.

### 4. Reversibility and local-only operation are preserved

The model winner remains development-selected rather than frozen by the architecture; the draft freezes the resulting space/configuration before scoring and prevents cloud fallback (lines 145–155). Run identity, attempts, immutable thresholds, repeatability, failure ledger, rollback/quarantine, tombstones, and source preservation are all present (lines 44–72 and 157–189). This is faithful to D04, D15–D17, D28, and D29.

### 5. Later-gate leakage is controlled

The draft does not authorize a Gate-1 benchmark, provider shopping, cloud dispatch, archive scaling, automatic canonicalization, editing, UI work, or production deployment. Its final language limits a pass to a separately reviewed Gate-1 proposal (lines 23–27 and 224–228). No Gate-3 cut/export/QC contract is smuggled into Cycle 1; the explicit prohibition on cuts is retained at lines 134–136.

## Concrete gaps to resolve before approval

### 🟡 Gap 1 — Artifact schemas do not make assertion-level evidence mandatory

The draft says each JSON object has common envelope fields and that the sample manifest has “mapping/evidence refs” (lines 72–75 and 94–95), but it never requires the canonical assertion envelope: `assertion_id`, predicate/value, `evidence_class`, modality, producer, producer run/reviewer, input coverage, uncertainty, assertion status, supersession, review refs, and replay/retention availability. The Canonical Contracts require one assertion per claim and explicitly approve five classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`), while `NOT_OBSERVED` is a state rather than a class.

**Why it matters:** without an explicit assertion binding, “evidence refs” can collapse measured probe facts, visually observed labels, similarity scores, and editorial judgments into an untyped record. That would weaken D07/D08 and make later projections unable to filter claims safely.

**Suggested clarification:** add an assertion/evidence envelope to the normative schema section and map each artifact's claim-bearing rows to an evidence class. State that `NOT_OBSERVED` is availability/status only, not an evidence class.

### 🟡 Gap 2 — Gold events and technical windows are not fully typed interval records

`gold_events.jsonl` is described as a semantic `[start,end)` event and `window_sample_manifest.jsonl` as having window bounds/targets/PTS (lines 89–95), but the draft does not require the canonical typed-interval fields: `interval_id`, source revision, stream, `time_domain`, origin description, endpoint semantics, time base/rate, mapping artifact, precision, evidence refs, producer attempt, and refinement eligibility.

**Why it matters:** bare bounds can later be mistaken for source-frame or edit coordinates. The architecture specifically requires semantic seconds, technical windows, source PTS/frame, proxy, timeline, and rendered domains to remain distinct and prohibits semantic evidence from authorizing a cut.

**Suggested clarification:** require typed interval envelopes for semantic gold events and technical windows, including explicit `time_domain` and `refinement_eligibility: false` for Gate-0 semantic/technical records. Keep the existing “no Gate-0 artifact authorizes a cut” rule.

### 🟡 Gap 3 — Policy schema omits several canonical authorization fields

The draft's policy record lists authority, purpose, scope, allowed artifacts, local boundary, retention, expiry, decision, and digest (lines 81–83). The canonical policy envelope additionally requires exact source revision/occurrence subjects, sensitivity/consent state, processing boundary/provider family/model, approval reference, deletion rule, egress manifest digest, and request/spend/byte limits. It also distinguishes discovery authorization from the subsequent revision-scoped policy decision.

**Why it matters:** “local-only” is not by itself sufficient authorization for derived frames, vectors, labels, logs, or caches. The canonical contract says those artifacts remain policy-governed and that unknown/expired/revoked policy denies access/dispatch.

**Suggested clarification:** add the missing fields or explicitly state which are inapplicable under the local-only profile, and model discovery authorization separately from post-read revision authorization.

### 🟡 Gap 4 — `BLOCKED_PREREQUISITE` is not reconciled with the benchmark status namespace

The acceptance section says a missing prerequisite is `BLOCKED_PREREQUISITE`, not a negative result (lines 215–222), while `gate_decision.md` is constrained to exactly `PASS|FAIL|INVALID_PROTOCOL|NOT_RUN` (lines 104–107). The canonical benchmark namespace lists `PLANNED|VALID|INVALID_PROTOCOL|PASS|FAIL|NOT_RUN` and does not define `BLOCKED_PREREQUISITE`.

**Why it matters:** an implementation could emit a status that is either rejected by schema validation or incorrectly coerce a blocked run into `FAIL`/`NOT_RUN`.

**Suggested clarification:** either add `BLOCKED_PREREQUISITE` as an explicitly separate prerequisite/status namespace and define its projection into `gate_decision`, or use the canonical `PLANNED`/`NOT_RUN` representation while retaining a required prerequisite failure reason. Do not silently treat it as quality failure.

## NOT_OBSERVED boundaries

This document review does not establish any runtime fact. The following remain `NOT_OBSERVED` and are correctly treated as prerequisites/unknowns rather than implied by the draft:

- authorized corpus availability, retention authority, actual session/revision coverage, and source identity/probe results;
- availability, license compatibility, local loadability, deterministic smoke behavior, memory use, and performance of any offline embedding model;
- target-machine decode/index/query timings, RSS, storage growth, thermal behavior, and repeatability;
- human reviewer availability, label agreement, adjudication outcomes, or held-out query validity;
- VFR/time-base behavior on actual media and actual coverage of missing/ambiguous mappings;
- quality metrics, Gate-0 validity, `PASS|FAIL`, or any Gate-1 promotion decision;
- provider account/access, cloud quality/cost/retention, VDF accuracy, and editing/export round trips.

The architecture package and post-Astra refinement explicitly state that these are execution blockers or runtime unknowns, not evidence that the experiment has run.

## Review disposition

**Architecture fidelity:** PASS with the four bounded clarification gaps above.  
**Later-gate leakage:** PASS; no material leakage found.  
**Runtime/implementation approval:** NOT_OBSERVED and not granted by this memo.  
**Required next action:** revise the specification's normative schemas/status mapping, then perform a final contract check before any implementation-planning or coding task.

