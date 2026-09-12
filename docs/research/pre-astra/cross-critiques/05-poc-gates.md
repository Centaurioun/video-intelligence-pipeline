# Cross-critique 05 — PoC boundary, benchmark gates, and provider timing

**Date:** 2026-09-12
**Status:** **NOT APPROVED — DECISIONS REQUIRED**
**Scope:** cross-critique of the minimum PoC, benchmark estimands/gates,
provider-selection timing, failure/rollback behavior, and scope control. This is
an architecture-audit input, not an implementation specification.

## Evidence convention

This note uses the following labels so that a proposed gate is not mistaken for
a measured result:

- **OBSERVED** — directly stated in a reviewed repository document or preserved
  source note.
- **INFERENCE** — a consequence of the observed documents; not a measurement.
- **UNVERIFIED** — requires a future inventory, annotation, capability probe,
  provider run, or fault-injection run.
- **RECOMMENDATION** — a decision question or provisional disposition for the
  architecture owner; not authorization to build or call a provider.

The project evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, and
`EDITORIAL_INFERENCE`) remain data/provenance labels. They are not replaced by
the review labels above.

## Executive disposition

**OBSERVED:** The current notes do not define one minimum PoC. They describe at
least three different experiments and a separate production-readiness gate:

1. The adversarial note proposes a **60–120 minute, local-only, 20-query
   diagnostic retrieval PoC** with one local method and a transparent baseline
   ([OBSERVED proposal](../12-adversarial-critic.md#L402-L430)).
2. The benchmark note proposes an approximately **10-hour, held-out benchmark**
   with at least 50 queries, a balanced 64-query target, and separate retrieval,
   temporal, provenance, editorial, cost, and repeatability estimands
   ([OBSERVED proposal](../09-benchmarking.md#L232-L253), [OBSERVED gate set](../09-benchmarking.md#L510-L535)).
3. The provider note requires the same representative slice across eligible
   provider paths and at least 20 labeled cases per changed provider/adapter
   before promotion ([OBSERVED proposal](../05-provider-layer.md#L520-L543)).
4. The orchestration note lists kill/resume, idempotency, uncertain-task
   reconciliation, partial-chunk recovery, and source-integrity checks before
   build approval ([OBSERVED proposal](../08-orchestration.md#L479-L504)).

**INFERENCE:** Treating these as one “PoC” would make the retrieval claim
depend on annotation scale, provider comparison, cloud policy, long-running
state, and fault injection all at once. A failure would then be
non-diagnostic: it would not tell us whether retrieval, labels, segmentation,
provider capability, or orchestration caused it.

**RECOMMENDATION:** The architecture owner should explicitly choose whether
the first gate is the small diagnostic retrieval PoC, the broad benchmark, or a
different bounded experiment. Until that choice and its estimand are frozen,
there is no defensible provider-selection or implementation gate.

## 1. Contradiction register

| Issue | What the documents say | Why this matters | Decision question |
|---|---|---|---|
| **Minimum corpus/query set** | The adversarial note proposes 60–120 minutes and at least 20 query units ([12](../12-adversarial-critic.md#L402-L424)); the benchmark note proposes at least 50 queries, with 64 as a balanced target across eight families ([09](../09-benchmarking.md#L232-L253)); the preserved report says 10 hours and at least 50 queries ([report](../../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L2089-L2112)). | **INFERENCE:** “Minimum PoC” has no stable denominator. A 20-query diagnostic and a 64-query provider benchmark answer different questions and cannot share a pass/fail label. | Is the first claim only “one local method beats a transparent baseline on a small local slice,” or is it already “the provider-neutral archive benchmark passes”? What evidence justifies the larger slice before the smaller claim is tested? |
| **Gate breadth** | The benchmark has G0–G9, including editorial utility, cost, and repeatability ([09](../09-benchmarking.md#L510-L535)); the adversarial PoC gates identity, retrieval, leakage, local operability, evidence safety, and repeatability, while explicitly deferring editing/rendering ([12](../12-adversarial-critic.md#L432-L465)). | **INFERENCE:** Editorial, temporal, provenance, and operational gates have different labels, reviewers, and failure costs. Bundling them makes a retrieval failure hard to diagnose and may turn exploratory human ratings into a hard gate. | Which gates are *hard validity gates* for the first retrieval experiment, which are *secondary measurements*, and which are deferred until a larger benchmark? |
| **Provider selection timing** | The provider note says provider choice must follow capability, privacy, cost, quality, and failure gates and asks for at least 20 labeled cases per changed provider/adapter ([05](../05-provider-layer.md#L520-L543)); the adversarial note says compare at most one local and one optional cloud candidate after a frozen corpus/query set, not three providers over a moving dataset ([12](../12-adversarial-critic.md#L136-L157)). | **INFERENCE:** “Keep all providers as benchmark arms” and “compare at most one optional cloud candidate after local evidence” are different resource and privacy policies. The 20-case-per-provider rule also conflicts with a 20-query total diagnostic PoC. | Does a local baseline pass unlock one optional provider comparison, or must every eligible provider be run on the broad benchmark? What counts as a changed provider/adapter, and is 20 labeled cases sufficient per modality and failure class? |
| **Benchmark validity versus provider failure** | The benchmark says invalid annotations, timestamps, or source identity mean “benchmark invalid / repeat design,” not a provider winner ([09](../09-benchmarking.md#L510-L516)); the adversarial note says not to add another provider until a failed run is attributable to provider quality rather than corpus, labels, segmentation, or identity ([12](../12-adversarial-critic.md#L456-L465)). | **INFERENCE:** A provider timeout, malformed output, or poor retrieval cannot automatically trigger a fallback comparison. Otherwise the experiment becomes a search over explanations until one provider appears to pass. | What evidence must be recorded before a failure is classified as provider-attributable, benchmark-invalid, or PoC-stopping? Who is authorized to reopen labels, segmentation, or the provider arm? |
| **Orchestration boundary** | The orchestration note proposes durable event history, leases, retry budgets, uncertain-task reconciliation, and chunk-level resume, and lists them as gates before implementation-spec approval ([08](../08-orchestration.md#L148-L172), [08](../08-orchestration.md#L479-L504)). The adversarial note says durable queue state is premature until a measured workload proves it is needed ([12](../12-adversarial-critic.md#L329-L343)). | **INFERENCE:** A long-running archive control contract is being treated both as a prerequisite to the PoC and as a later response to demonstrated workload. Requiring it for the first diagnostic run would make infrastructure the hypothesis under test. | Is the orchestration gate for the small retrieval PoC, for a later 400-hour archive experiment, or only for production build approval? What observed workload or fault evidence triggers promotion to durable orchestration? |
| **Semantic timing versus frame accuracy** | The benchmark treats semantic windows and deterministic frame/PTS refinement as separate, and rejects frame-accurate labels from semantic overlap alone ([09](../09-benchmarking.md#L305-L335)); the provider note requires a deterministic local refinement stage after either native-video or sampled-frame analysis ([05](../05-provider-layer.md#L248-L314)). | **OBSERVED:** This is consistent in principle, but the report's PoC acceptance list still places semantic ±2 seconds and frame/PTS correctness under one success label ([report](../../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L2152-L2173)). | Will the first PoC report timing only as semantic-window evidence, with frame/PTS refinement excluded from pass/fail? If not, what independent source-frame procedure and eligible-case denominator are being approved? |
| **Rollback and source preservation** | The adversarial note limits rollback to derived, explicitly scoped artifacts after retaining their manifest and forbids source deletion/rewrite ([12](../12-adversarial-critic.md#L456-L465)); orchestration requires `PARTIAL`, `UNCERTAIN`, `BLOCKED`, and `FAILED_PERMANENT` to remain visible and prohibits source mutation ([08](../08-orchestration.md#L201-L221), [08](../08-orchestration.md#L402-L419)). | **INFERENCE:** “Rollback” is underspecified if it means either delete derived outputs or reconcile an external provider task. Deleting a derived artifact before retaining its provenance would erase failure evidence; retrying an uncertain task can duplicate cost or media processing. | What is the terminal state for a failed run, an uncertain external request, a bad annotation set, and a superseded configuration? Which derived artifacts are retained for audit, and who can reclaim them? |

## 2. Minimum PoC boundary: what must be decided

### 2.1 The narrow diagnostic claim

The adversarial note's proposed question is the only clearly isolated first
claim: on a small, consented, local archive slice, does one reproducible
semantic retrieval method beat a transparent filename/metadata/transcript
baseline while preserving source identity ([12](../12-adversarial-critic.md#L390-L400))?

**RECOMMENDATION — decision question:** Should this be adopted as the first and
only hard claim? If yes, the following boundaries should be explicit in the
approval record:

- one local retrieval method, one fixed-window policy, and one visible baseline;
- a source manifest with immutable hash/revision identity;
- a held-out query set with leakage controls and human labels;
- ranked, reviewable candidate output with evidence/provenance fields; and
- no cloud upload, full-archive indexing, automatic canonicalization, editing,
  rendering, QC loop, UI reuse, or durable provider orchestration.

These are not implementation instructions; they are the scope choices that the
architecture owner must either accept or reject. The exclusions are consistent
with the adversarial “WHAT NOT TO BUILD YET” list ([12](../12-adversarial-critic.md#L502-L523)).

### 2.2 The broad benchmark is a second decision, not a larger name for the first

The 10-hour benchmark is valuable only if the small experiment establishes that
retrieval is a meaningful bottleneck and that labels can be created reliably.
Its design adds multiple query families, canonical-group partitions, temporal
overlap, provenance relations, blinded editorial review, operational cost, and
repeatability ([09](../09-benchmarking.md#L63-L130), [09](../09-benchmarking.md#L190-L230), [09](../09-benchmarking.md#L395-L508)).

**INFERENCE:** Calling this full design the minimum PoC would create a scope
ratchet: every unresolved retrieval question would be answered by adding a
provider, modality, reviewer, or durable artifact rather than by isolating the
first claim.

**RECOMMENDATION — decision questions:**

1. Is the 10-hour/50–64-query design approved as a *post-diagnostic provider
   benchmark*, rather than as the first retrieval proof?
2. Which additional question justifies each new arm: temporal localization,
   provenance mapping, editorial utility, or resource envelope?
3. If a stratum or query family is absent from the actual archive, will the
   benchmark record `NOT_OBSERVED` and remove that gate, rather than substitute
   convenient footage? The benchmark note requires this explicitly
   ([09](../09-benchmarking.md#L65-L90)).

### 2.3 Orchestration is a later readiness gate

The orchestration note's durable contract is appropriate to a resumable archive
workflow, but its own evidence boundary says no task execution, provider call,
download, or media mutation was performed ([08](../08-orchestration.md#L11-L36)).
The adversarial note separately says to add durable queue state only after a
measured workload proves a long-running queue is needed ([12](../12-adversarial-critic.md#L329-L343)).

**RECOMMENDATION — decision question:** Is the 08-orchestration verification
list a gate for *future build approval* rather than a prerequisite for the
minimal retrieval experiment? If it is a prerequisite, the owner must explain
why kill/resume, external-task reconciliation, Drive materialization, and
chunk-level recovery are necessary to answer the first retrieval claim.

## 3. Estimand and gate critique

### 3.1 Select one primary retrieval estimand

The benchmark design correctly says that retrieval, localization, provenance,
editorial utility, and operational cost are separate estimands and that one
composite score must not hide them ([09](../09-benchmarking.md#L32-L53)). It later
requires the analysis plan to choose either query-macro canonical `Hit@10` or
`Recall@10` as the primary estimand ([09](../09-benchmarking.md#L537-L559)).

The adversarial PoC instead proposes `Recall@10 ≥ 0.80` and at least `0.20`
above baseline ([12](../12-adversarial-critic.md#L432-L447)). Those are not
interchangeable when a query has multiple gold intervals, canonical sources, or
no-hit status.

**RECOMMENDATION — decision questions:**

- Is the first user journey “at least one useful answer early” (`Hit@10`) or
  “recover the pre-annotated gold units” (`Recall@10`)?
- Are gold units intervals, canonical sources, or both, and how is one-to-one
  matching frozen before outputs are viewed ([09](../09-benchmarking.md#L257-L280))?
- Are no-hit queries excluded from positive-query recall and reported in a
  separate false-positive/abstention estimand, as the benchmark note proposes
  ([09](../09-benchmarking.md#L337-L346))?
- Is an absolute threshold plus baseline improvement justified with only 20
  query units, or is that run descriptive until a larger frozen set exists?
  **UNVERIFIED:** no power or precision calculation has been observed.

### 3.2 Freeze the baseline and leakage rule

The narrow PoC requires a visible filename/path metadata and, where available,
transcript baseline ([12](../12-adversarial-critic.md#L402-L424)). The broader
benchmark requires canonical-group/session partitions so exact and near
duplicates cannot leak across calibration and test ([09](../09-benchmarking.md#L92-L112)).

**INFERENCE:** A retrieval score is uninterpretable until the baseline's input
fields, index visibility, transcript availability, and duplicate treatment are
fixed. A semantic method can appear to win by exploiting source identity or
duplicate presence rather than the requested event.

**RECOMMENDATION — decision questions:**

1. Does the baseline receive the same corpus, query text, transcript coverage,
   and candidate limit as the semantic method?
2. Are exact, near, partial, and different-take relations annotated before
   provider output inspection, with canonical groups disjoint across split
   roles ([09](../09-benchmarking.md#L212-L230))?
3. What is the tie policy for identical scores and nondeterministic ranking, and
   does repeatability mean identical order or only stable source identity?

### 3.3 Keep secondary gates conditional and interpretable

The benchmark's G3–G8 are useful measurements, but several thresholds are
explicitly provisional or unverified: semantic boundary error, partial-source
mapping, editorial usefulness, operational budget, and repeatability
([09](../09-benchmarking.md#L518-L529)). The editorial arm also requires blinded
review, at least three editors where feasible, and a pre-declared non-inferiority
or minimum usable-rate rule ([09](../09-benchmarking.md#L401-L412), [09](../09-benchmarking.md#L453-L466)).

**RECOMMENDATION — decision questions:**

- Is editorial utility exploratory in the first PoC and hard-gated only after
  the reviewer panel, anchors, and reliability are feasible?
- Is temporal localization evaluated as semantic tIoU/boundary error only, with
  fast-motion, VFR, and ambiguous-boundary strata reported separately?
- Does a provider fail for missing timestamps, or is it eligible for a
  semantic-only retrieval arm that cannot pass the temporal gate? The benchmark
  says missing timestamps do not pass the temporal view by default
  ([09](../09-benchmarking.md#L266-L280)).
- Is the local warm-query p95 ≤5 seconds a true decision requirement, or merely
  an initial operational observation tied to a named target machine
  ([12](../12-adversarial-critic.md#L445-L447))? **UNVERIFIED:** no hardware or
  throughput baseline is recorded.

### 3.4 Separate validity gates from quality gates

**RECOMMENDATION:** The approval record should distinguish at least:

| Gate type | Question | If unanswered or failed |
|---|---|---|
| **Validity** | Are source identity, split, labels, evidence classes, and timestamps valid for the estimand? | Benchmark invalid; repeat design or adjudication. Not a provider loss. |
| **Safety/integrity** | Were originals preserved, cloud policy respected, and semantic precision not upgraded to frame precision? | Immediate stop for that run; retain evidence and investigate. |
| **Quality** | Does the frozen retrieval method beat the pre-declared baseline on the chosen primary estimand? | PoC fails or remains descriptive; do not add providers as rescue. |
| **Operations** | Does the named target machine/run meet the declared latency, failure, and cost envelope? | Record the resource result separately; do not relabel it as retrieval quality. |
| **Expansion** | Is there evidence that a second provider, modality, or durable queue answers a remaining decision question? | Keep the next component deferred. |

This separation follows the benchmark's warning that invalid ground truth must
not produce a provider winner ([09](../09-benchmarking.md#L510-L516)) and the
provider contract's requirement that fallbacks preserve their actual input mode
and evidence label ([05](../05-provider-layer.md#L499-L518)).

## 4. Provider selection timing and failure semantics

### 4.1 Provider names must remain hypotheses

The provider note marks model names, pricing, quotas, native modality behavior,
quality, retention, and performance as unverified; only the preserved prototype's
`gemini-2.5-flash` literal was observed ([05](../05-provider-layer.md#L13-L32)).
The benchmark note likewise says no provider is accepted, rejected, or made a
production dependency by its design ([09](../09-benchmarking.md#L581-L601)).

**RECOMMENDATION — decision question:** Does the architecture owner authorize
provider comparison only as a reversible benchmark arm after a local diagnostic
pass, or authorize all eligible arms on the broad frozen benchmark? Either
choice must not be described as a provider selection until capability, privacy,
cost, quality, and failure gates have been observed.

### 4.2 Keep runs comparable without forcing false equivalence

The benchmark requires the same source slice/query set and disclosure of extra
modalities, denser sampling, and candidate refinement as separate configurations
([09](../09-benchmarking.md#L114-L130)). The provider contract separately requires
the input mode, manifest or explicit provider-opaque marker, sampling/coverage,
precision, and deterministic-refinement pointer ([05](../05-provider-layer.md#L302-L314)).

**INFERENCE:** “Same corpus” is not enough if one provider receives native video,
another receives 0.5 FPS frames, and a third receives transcript plus dense
refinement. The comparison estimand must name whether it is comparing providers
at equal resource/input budgets or comparing best achievable configurations.

**RECOMMENDATION — decision questions:**

- Is the primary comparison equal-input/equal-budget, best-configured quality,
  or both as separate arms?
- Does each provider get credit only for evidence it actually received and can
  manifest, rather than for provider-opaque content coverage?
- Is any native-video to sampled-frame fallback a new configuration with a lower
  coverage label, as required by the provider note, rather than a silent retry?

### 4.3 Failure must not become provider shopping

The provider policy requires bounded retries, circuit breaking, explicit
`PARTIAL`/`FAILED` outcomes, and no silent change in claim after fallback
([05](../05-provider-layer.md#L499-L518)). The orchestration note classifies
uncertain external requests separately and requires reconciliation before a new
submission ([08](../08-orchestration.md#L247-L259), [08](../08-orchestration.md#L288-L312)).

**RECOMMENDATION — decision questions:**

1. What is the maximum retry/cost budget per provider/configuration before the
   arm is stopped?
2. When a request may have succeeded, is the result `UNCERTAIN` pending
   reconciliation, or can the experiment submit a replacement? The documents
   support the former; any exception needs explicit approval.
3. If a provider fails, which artifacts are retained: request manifest, raw
   response reference, normalized failure, usage/cost, and retry history?
4. What evidence distinguishes provider quality failure from invalid labels,
   sampling miss, schema normalization failure, or downstream timing failure?

## 5. Scope-creep controls

The adversarial note explicitly defers full-archive indexing, production vector
storage, three-provider orchestration, Drive synchronization, automatic
canonicalization/deletion, editorial fusion/reranking, edit/export/render/QC,
prototype UI reuse, agent orchestration, GPU rental, and external enrichment
until after a bounded retrieval PoC and architecture-gate revisit
([12](../12-adversarial-critic.md#L502-L523)).

The following questions should be answered before any scope expansion:

| Proposed expansion | Decision question | Evidence required before reconsideration |
|---|---|---|
| 10-hour / 50–64-query benchmark | Did the local diagnostic PoC pass identity, leakage, repeatability, and primary retrieval gates, and is the larger benchmark needed for a named uncertainty? | Frozen corpus/query manifests, labels, baseline results, failure log. |
| Second provider or modality | Is the local result limited by provider quality rather than corpus, labels, sampling, or hardware? | Same frozen corpus/query set; capability/privacy/cost probe; per-arm failure ledger. |
| Cloud enrichment | Is the data-processing, retention, consent, region/tenant, and spend policy approved? | Named provider/data class/retention and hard budget; no key/raw-media leakage. The provider note says absence of this record is denial ([05](../05-provider-layer.md#L437-L450)). |
| Durable orchestration / Drive materialization | Has a measured workload or fault test shown that a single explicit run cannot meet the needed recovery/scale requirement? | Restart/failure evidence and source-preservation ledger; not a design assertion. |
| Editorial, edit, render, or QC loop | Is a trusted candidate and separate deterministic timing contract already established? | Retrieval and source-frame evidence; human approval boundary; render/QC estimand. |

**INFERENCE:** A passing retrieval score alone cannot authorize these expansions.
The adversarial note says a pass permits only one next bounded experiment and
does not approve full-archive indexing, cloud enrichment, canonicalization,
editing, or production deployment ([12](../12-adversarial-critic.md#L467-L472)).

## 6. Decisions required before approval

The architecture owner should answer these questions in the decision log. An
unanswered question is **NOT_APPROVED**, not implicit permission to proceed.

1. **First claim:** Is the first experiment local, read-only retrieval against a
   consented slice, with source identity as a hard invariant?
2. **Boundary:** Is the minimum corpus 60–120 minutes/20 query units, the
   10-hour/50–64-query benchmark, or another explicitly justified slice?
3. **Primary estimand:** Is the hard quality gate canonical `Hit@10` or
   `Recall@10`, with one-to-one matching and no-hit handling frozen beforehand?
4. **Baseline:** What exact filename/metadata/transcript inputs and availability
   rules define the transparent baseline?
5. **Leakage:** How are canonical groups, exact/near/partial derivatives, and
   different takes split and scored without source-identity leakage?
6. **Gate tiers:** Which of identity/safety, retrieval, temporal, provenance,
   editorial, operations, and repeatability are hard gates versus descriptive
   secondary outputs?
7. **Provider timing:** Does a local pass unlock one optional provider arm, or
   does the architecture require all eligible providers on the broad frozen set?
8. **Comparability:** Are provider arms equal-input/equal-budget, best-configured,
   or both as separately labeled estimands?
9. **Failure:** What evidence classifies a run as invalid, provider-failed,
   benchmark-failed, or scope-stopping, and who may authorize a rerun?
10. **Rollback:** Which derived artifacts and failure ledgers are retained, which
    are reclaimable, and how is an uncertain external task reconciled?
11. **Orchestration trigger:** Is durable state a later build-approval gate, and
    what observed workload/fault evidence promotes it into scope?
12. **Expansion:** What single next experiment is permitted after a pass, and
    what result would stop the programme rather than justify another layer?

## Evidence register

| Source | Exact citation | Role in this cross-critique |
|---|---|---|
| `docs/research/pre-astra/09-benchmarking.md` | [§2–§3](../09-benchmarking.md#L63-L230), [§5–§9](../09-benchmarking.md#L255-L535), [§10–§11](../09-benchmarking.md#L537-L601) | Broad benchmark estimands, split/leakage rules, provisional gates, repeatability, and provider-neutral disposition. |
| `docs/research/pre-astra/12-adversarial-critic.md` | [§2–§3](../12-adversarial-critic.md#L94-L179), [simplest PoC](../12-adversarial-critic.md#L390-L472), [WHAT NOT TO BUILD YET](../12-adversarial-critic.md#L502-L541) | Smallest defensible PoC, provider timing, failure/rollback, and scope boundary. |
| `docs/research/pre-astra/05-provider-layer.md` | [request/response boundary](../05-provider-layer.md#L34-L246), [runtime policy](../05-provider-layer.md#L476-L518), [evaluation gates](../05-provider-layer.md#L520-L575) | Provider-neutral comparability, evidence downgrade, fallback semantics, and selection gates. |
| `docs/research/pre-astra/08-orchestration.md` | [durable contract](../08-orchestration.md#L141-L221), [retry/partial progress](../08-orchestration.md#L223-L371), [build-approval gates](../08-orchestration.md#L479-L524) | Distinguishes future durable archive controls from the minimum retrieval experiment. |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` | [§57–§60](../../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L2089-L2173), [§72](../../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L2487-L2578) | Preserved report proposal that introduced the 10-hour benchmark, provisional thresholds, and multi-phase scope; not measured evidence. |

## Verification state

- **OBSERVED:** This file is a cross-critique of existing design proposals.
- **UNVERIFIED:** No media inventory, annotation session, provider call,
  capability probe, benchmark run, fault-injection run, or cost measurement was
  performed for this critique.
- **RECOMMENDATION:** Do not approve an implementation specification or provider
  choice until the decision questions above are answered and the selected gate
  tier is frozen.
