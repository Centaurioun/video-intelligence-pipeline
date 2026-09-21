# Gate-1 Benchmark Readiness Audit

## Disposition

`SYNTHETIC_PROTOCOL_READY / REAL_BENCHMARK_PARKED`

This audit prepares a neutral real-benchmark surface without selecting a first real question, arm, representation, model, provider, metric, or winner.

## Required benchmark inputs

| Input | Readiness | Requirement |
| --- | --- | --- |
| Exact Gate-0 terminal result/receipt SHA | **BLOCKED / NOT_OBSERVED** | accepted, terminal, validity-bearing; not merely any 40-hex SHA |
| First real comparison question | **PENDING** | freeze before execution |
| Primary estimand | **PENDING** | directly answers the question |
| Exactly one changed axis | **PENDING** | machine-visible |
| Pinned material controls | **PENDING** | identical except declared treatment |
| Exact two arm identities/configurations | **PENDING** | no runtime substitution/fallback |
| Corpus authority | **PENDING / NOT_ASSIGNED** | explicit authority |
| Development/evaluation split identity | **PENDING** | source-disjoint under preregistered rule |
| Query set/version digest | **PENDING** | frozen before scored execution |
| Judgment protocol/version | **PENDING** | labels unavailable to ranking |
| Two label reviewers | **PENDING / NOT_ASSIGNED** | required before real execution |
| Operation-specific contracts | **PARTIALLY READY** | embedding synthetic contract exists; others remain unimplemented/unused |
| Primary metric + decision rule | **PENDING** | no synthetic default inheritance |
| Secondary diagnostics | **PENDING** | explicitly non-gating unless preregistered otherwise |
| Invalid-protocol conditions | **READY AS DESIGN SURFACE** | instantiate per comparison |
| Failure/coverage/tie/retry/resource rules | **READY AS DESIGN SURFACE** | concrete values unfrozen |
| Policy eligibility | **PENDING FOR REAL ARMS** | exact effective decisions required |
| Artifact/retention/rebuildability inventory | **READY AS DESIGN SURFACE** | actual identities pending |
| Owner approval reference | **PENDING FOR REAL RUN** | exact scope required |

## Candidate taxonomy — roles, not preferences

| Candidate axis | Appropriate comparison form | Controls ordinarily pinned |
| --- | --- | --- |
| Representation/model | same operation, two exact representation configurations | corpus, queries, input mode, sampling/window, metric/normalization, evaluation rule, resource policy unless resource is treatment |
| Window/sampling profile | same representation/operation, two window profiles | model/space, corpus, queries, metric, evaluation rule |
| Modality | separately preregistered task with coherent common estimand | source/query/judgment semantics and all non-modality axes |
| Fusion/reranking | base retrieval versus one exact fusion/rerank treatment | candidate pool/input ranking, corpus, labels, primary metric |
| Provider capability | same scientifically comparable operation/capability | inputs, query set, task, evaluation; requested/resolved backend explicit |
| Exact scoring vs ANN | same eligible representation space | representation, metric, queries, corpus; indexing method only changed axis |
| Transparent baseline | exact baseline versus exact candidate | task inputs, labels, evaluation, budgets unless budget is treatment |

No candidate enters a real comparison merely because it is technically available.

## Modality and operation distinctions

Gate 1 must not collapse heterogeneous capabilities into one universal score surface.

- **Embedding/retrieval:** ranked-candidate metrics may be meaningful when relevance judgments and compatible spaces are defined.
- **Observation:** requires assertion-level task semantics and evidence-aware labels; embedding membership must not be implied.
- **Transcription:** requires ASR-specific truth/label definitions; transcript quality is not visual-retrieval quality.
- **Rerank:** consumes a frozen candidate set/input ranking; improvement must be attributable to reranking rather than changed retrieval inputs.
- **Cross-operation:** allowed only under a separately preregistered coherent common estimand.

The certified synthetic harness implements the embedding operation only. Other operation classes are not silently promoted to implementation-ready.

## Comparison fairness contract

A fair comparison must:
1. change exactly one declared material axis;
2. freeze exact arm/config identities before execution;
3. pin all other material controls;
4. use identical authorized corpus/query/judgment versions where the estimand requires it;
5. maintain source-disjoint development/evaluation partitions under the frozen grouping rule;
6. keep labels/judgments unavailable to arm/ranking code;
7. use equal retry/resource/budget treatment unless that quantity is the declared axis;
8. prohibit hidden local-to-cloud fallback, model substitution, backend drift, or post-hoc preprocessing changes;
9. retain failures, omissions, abstentions, and missing candidates in preregistered accounting;
10. never drop an arm because it failed or looked worse;
11. freeze metric, threshold, K, tie rule, and stop rule before observing outputs;
12. enforce canonical `space_id`/`representation_id` compatibility rather than dimension/name heuristics.

## Negative-result preservation

- **INVALID_PROTOCOL:** no outcome/winner claim.
- **AUTHORIZATION FAILURE:** denied before dispatch; not a quality result.
- **VALID QUALITY FAILURE:** retained negative scientific evidence.
- **VALID RESOURCE/OPERABILITY FAILURE:** retained when the frozen protocol supports that classification.
- **PARTIAL COVERAGE / OMISSION:** explicit, never row-dropped.
- **TECHNICAL EXECUTION FAILURE:** retained; retry only under frozen rule.
- **INSUFFICIENT EVIDENCE:** valid run but coverage/uncertainty does not support the decision.

## Validity and leakage threats

Reject or preregister away:
- selecting queries after seeing outputs;
- labels reaching ranking/candidate production;
- tuning thresholds/K/windows/models on evaluation data;
- source or near-duplicate leakage across splits;
- differential preprocessing/sampling/candidate pools hidden outside the changed axis;
- incompatible spaces scored as one;
- backend/model revision drift;
- asymmetric retries/timeouts/budgets;
- dropping failures/omissions from denominators;
- post-hoc switching among retrieval metrics;
- repeated comparison hunting with selective reporting;
- hidden weighted quality+latency+cost scores;
- recycling FVS/local-pilot cases as evaluation evidence without a valid split/preregistration;
- accepting a syntactically valid Gate-0 SHA without proving it is the accepted terminal validity-bearing receipt/result.

## FVS reuse boundary

The FVS milestone is useful as **workflow/evidence-plumbing precedent**, not Gate-1 scored evidence. Source identity, PTS/timebase handling, authorization boundaries, digest binding, verifier/QC structure, and failure preservation can inform future packaging.

Its semantic retrieval observations must not become a Gate-1 arm score, baseline comparison, model/provider winner, archive-quality estimate, or Gate-0 terminal receipt.

## Winner-selection semantics

Gate 1 has no global "best model/provider" winner. Only after a valid preregistered real comparison may a report say, outside the `benchmark_status` namespace, that one exact arm/configuration **merits broader study under that comparison**.

A valid result may instead conclude no meaningful advantage, valid negative evidence, or insufficient evidence.

The synthetic fixture `Hit@1` values are harness evidence only; they are not a real metric default.
