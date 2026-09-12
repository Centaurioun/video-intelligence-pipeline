# Astra reviewer 01 — Minimal gate architecture

Reviewer scope: gate ladder, promotion authority, minimum artifacts, failure
behavior and removal of accidental prerequisites. Architecture proposal for lead
reconciliation; no runtime experiment was performed.

## Evidence basis

- Observed repository HEAD: `803628d4f3ebf4ce89a2b2828c494a211314e019`.
- Governing contract: GitHub issue #3, read through `gh issue view 3`.
- `Video_Intelligence_Pipeline_Raporu_v1.0.md` §§2, 57–60, 72–74: user need is
  finding useful moments; proposed 10-hour trial entangles retrieval, dedupe,
  editing, providers and infrastructure. Proposals are not measured results.
- `docs/audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md` §§5, 8, 13, 16–18: small local
  diagnostic; later scale remains unmeasured; four-file output omits judgments.
- `docs/research/pre-astra/cross-critiques/05-poc-gates.md` §§1–6: incomparable
  estimands, missing authority, baseline ambiguity and provider-shopping risk.
- `docs/research/pre-astra/cross-critiques/06-global-consistency.md`, “Required
  reconciliation packet”: add human judgments and explicit ownership.
- `docs/research/pre-astra/12-adversarial-critic.md`, “Simplest defensible first
  PoC”: baseline and local arm, ≥20 queries, 60–120 minutes, provisional quality
  and latency thresholds. No target hardware/corpus feasibility is observed.

No external repository or current provider claim was required for these choices.
All gate outcomes remain `NOT_OBSERVED`; decision states below concern design.

## Decisions

| ID | Decision/state | Rejected alternative and rationale | Reconsideration and downstream permission |
|---|---|---|---|
| G-01 | `FROZEN_NOW`: first user decision is whether local semantic retrieval finds at least one useful moment among the first ten candidates better than the transparent baseline. | Reject simultaneous exhaustive recall, frame accuracy, editorial utility and operational-scale success. Those test different needs and confound failure attribution. | Reopen only if owner evidence establishes a different primary user task; permits a narrow Gate-0 specification, not execution during Astra. |
| G-02 | `REVERSIBLE`: retain 60–120 minutes as bounded sampling target, not proof of representativeness or a hard requirement to acquire more media. | Reject 400-hour inventory and mandatory 10-hour annotations as entry dependencies; reject a tiny handpicked success reel. | Before evaluation, declare available strata and gaps; if the selected sample cannot support frozen query/gold protocol, mark INVALID and revise sampling before viewing arm results. No convenient retrospective selection. |
| G-03 | `FROZEN_NOW`: separate Gate 0 diagnostic, Gate 1 representation benchmark, Gate 2 reliability, Gate 3 deterministic editing/QC. | Reject synthesis §13 placing editing inside archive reliability. Scale and precise editing have independent evidence requirements. | Gate2 and Gate3 may be separately commissioned after relevant Gate1 evidence; neither automatically unlocks the other or the complete product. |
| G-04 | `FROZEN_NOW`: explicit promotion record references immutable evaluated run/configuration, validity report, quality result, operations result, safety checks and next bounded question; project owner approves scope. | Reject aggregate PASS, provider success, elapsed effort, or model score as authority. Reviewer recommends; owner authorizes. The same person may fill both roles on a personal project, but roles/decisions remain recorded separately. | A new corpus, arm, purpose or scope needs a new approval; safety/privacy clearance is additionally mandatory for changed egress. |
| G-05 | `REJECTED_FOR_NOW`: Gate0 cloud, provider fallback, VDF execution, canonicalization, ASR, fusion, reranking, adaptive segmentation, vector service, queue, Drive materialization, custom viewer, export and QC. | Reject “helpful” infrastructure and adapters that answer no Gate0 question. Existing player plus local result artifact is enough for review. | Named Gate1 quality question or Gate2/3 measured need can reopen only the relevant boundary. No blanket expansion. |
| G-06 | `FROZEN_NOW`: an invalid experiment is not a negative model result; a valid negative local result does not establish semantic retrieval is impossible. | Reject memo12's implication that a failed local method necessarily ends the proposition; one failed arm can reflect representation limits. Also reject unplanned provider shopping. | An attributed failure can justify a separately preregistered Gate1 comparison on a held-out set; invalid labels/identity instead require protocol repair. No automatic fallback. |
| G-07 | `REVERSIBLE`: freeze one technical window profile per experiment, with immutable profile identity; choose one local semantic arm plus metadata lexical baseline. | Reject architecture-wide freezing of window length/model/metric; reject transcript baseline if it requires introducing ASR. | New profile/model is a new experiment, with held-out evaluation and no retroactive winner claim on old test data. |
| G-08 | `FROZEN_NOW`: artifact completeness is a semantic contract, not an arbitrary four-file limit. | Four-file synthesis omits frozen queries, gold, metrics and review provenance needed to reproduce claims. A generic evidence platform is equally unnecessary. | Add only artifacts needed to prove a specified invariant; layouts are reversible projections. |

## Exact gate boundary

| Gate | Question and allowed inputs | Allowed outputs/non-goals | Required evidence and promotion | Failure/rollback |
|---|---|---|---|---|
| 0 diagnostic | Does one local arm improve early useful-moment discovery? Authorized, fully local frozen source slice; query/gold set; existing metadata; one declared technical window profile. | Source/run/policy manifests, ranked candidates, judgments, metrics and failure/resource ledger. No cloud, ASR, dedupe engine, production UI, editing or scale infrastructure. | Valid frozen denominators; identical corpus/query access; source integrity; no unauthorized egress; full failure accounting; baseline comparison; repeatability. Owner approves one next question after reading separate validity/quality/operations outcomes. | Safety failure stops processing immediately. Invalid labels/identity require corrected new run. Poor quality remains a valid negative; no changed arm inside that run. Retain minimum audit evidence under policy and quarantine invalid projections. |
| 1 representation benchmark | Which representation/configuration earns broader investment? Gate0 evidence plus named uncertainty; preregistered stratified source-disjoint study, approximately 10 hours if feasible. | Comparable task-specific arm results and chosen provisional operating envelope. Add one capability/modality/provider arm per declared question. No mandated provider sweep or full archive. | Independent held-out labels, declared task/metric and sample adequacy, per-arm failure/resource/cost accounting, policy eligibility, stable source/configuration identities. Owner can approve Gate2 scale or Gate3 editing separately. | Invalid study repeats protocol; failed arm is retained as evidence. No winner from unequal or missing modalities without explicit estimand. Cloud unknown outcome reconciled before redispatch. |
| 2 reliability | Can selected bounded retrieval workflow satisfy demonstrated workload and recovery need? Gate1 accepted configuration, measured capacity/latency/volume and explicit operating target. | Fault/restart/change-detection results, capacity envelope, and only the infrastructure justified by deficits. Source media remains immutable. No editing requirement. | Predeclared workload plus fault cases, idempotent recovery, no silent loss, identity reconciliation, safe resource/spend limits. Owner approves a bounded archive run only after evidence. | Stop at envelope exceedance; preserve evidence; revert to prior accepted configuration/projection. No schedule skip from unreviewed duplicates. |
| 3 editing/QC | Can selected candidates produce attributable exact edits and acceptable reviewed outputs? Gate1 eligible candidates or explicitly approved human-selected fixtures; source-native timing, editorial authority and output policy. | Measured refinement, reviewed edit-plan/render mappings and distinct technical/editorial QC. No presumption of archive-scale readiness. | PTS/frame mapping tests including VFR/discontinuity, source revision identity, human editorial decisions, renderer/export round-trip and output QC evidence for the stated deliverable. Owner approves only tested export/product surface. | Semantic timing never qualifies. Reject incomplete mappings; no final export on failed technical QC. Preserve/revise versioned plan/output; source untouched. |

Gate3 can test a small fixture even if archive-scale Gate2 is unnecessary. This
is a deliberate challenge to a rigid serial ladder. Such an isolated test does
not claim automated retrieval-to-edit product approval.

## Minimum Gate0 artifacts

Required logical evidence, suitable for local files without any database:

1. Source manifest: occurrence/revision/content identity, locators, selected
   streams, allowed technical facts, inclusion/exclusion reason and integrity.
2. Run manifest: frozen query/gold/profile references and digests, two arm
   configurations, sampling/runtime provenance, policy authorization and limits.
3. Frozen queries and human judgments: relevance definitions, positive/no-hit
   status, known relation/split groups, reviewer identity and uncertainty.
4. Ranked candidates: arm/query/run/source/window IDs, raw score semantics,
   rank/tie policy, technical interval type and projection provenance.
5. Metrics report: frozen denominator, primary Hit@10 comparison, secondary
   ranking measures and explicit missing/failed-query accounting.
6. Runtime/failure ledger: hardware/software, indexing and query time, memory,
   disk, attempts, errors, interruption and repeat comparison.

These may be bounded files with shared IDs. Human labels must not be embedded
in candidate ranking inputs; metrics are derived, judgments are authoritative.
Policy can be a referenced immutable section of the run manifest for Gate0.
Temporary sampled frames/vector arrays are declared derived artifacts with
retention and source references; “read-only” refers to source media, not an
impossible ban on producing experiment outputs.

## Hard validity versus exploratory utility

Identity, legal/policy eligibility, source immutability, no silent failed-query
omission, stable task denominators and evidence/time typing are hard gates.
Hit@10 is preferred to Recall@10 for the accepted first-use task: one useful
candidate suffices and exhaustive interval annotation would add substantial
work. The benchmark reviewer must fix exact query counts, labeling rule and
provisional thresholds in the lead contract; this memo does not claim runtime
support for 0.80/0.20 or five-second limits. No-hit queries have a separate
denominator and must not force an uncalibrated abstention mechanism into Gate0.

Safe artifact retention is bounded by policy. Rollback never means deleting
source media or silently erasing audit evidence; source-derived artifacts can
expire only with an explicit retained tombstone/digest and authorized cleanup.

## Residual implementation prerequisites

Actual authorized corpus, available local hardware/runtime, prospective labels
and achievable quality/resource thresholds are `NOT_OBSERVED`. These are Gate0
preflight/runtime inputs, not reasons to introduce cloud or infrastructure.
If they cannot be obtained, the run is BLOCKED and preserves completed local
planning; architecture drafting can still proceed with explicit preflight gates.
