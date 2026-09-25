# Gate-0 Falsification Matrix

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** P — Gate-0 Diagnostic Evaluation Architecture  
**Stage:** 05 — adversarial falsification and interface-independence audit  
**Protocol under test:** `gate0-diagnostic-preregistration-v1.1.0`  
**Primary analysis:** `gate0-primary-analysis-v1.0.0`  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Activity boundary:** design/falsification only; no scored execution, provider/model activity, model download, protected-media activity, or real human observation

## 1. Purpose

This matrix attempts to make the Gate-0 diagnostic protocol fail before any scored execution exists.

A successful attack is not repaired by hiding the failure. The expected behavior is fail-closed: preserve denominator/provenance, invalidate confirmatory interpretation where required, or stop as insufficient/not executed rather than manufacturing favorable evidence.

Disposition vocabulary for residuals:

- `ROOT_P_CLOSED`
- `CROSS_GATE_CONVERGENCE_REQUIRED`
- `DEFERRED_INTERFACE_BINDING`
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`

## 2. Structured falsification matrix

| ID | Threat | Adversarial attack | Affected estimand / claim | Expected fail-closed behavior | Detection artifact | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| P05-F01 | Query leakage | After evaluation-source allocation, copy distinctive held-out baseline metadata terms, semantic descriptions, returned timestamps, or model-generated wording into evaluation queries so one arm receives an easier lexical/semantic target. | Primary `Delta_10`; arm fairness; family diagnostics. | Query wording must have independent editor-intent provenance; held-out arm outputs cannot author/rewrite queries. Gold review may validate positive/absent status and invoke only the frozen reserve rule. A material breach makes confirmatory interpretation invalid rather than “fixing” wording in place. | Versioned query bank, query-origin provenance, reserve-order record, final query digest, freeze chronology. | `ROOT_P_CLOSED` |
| P05-F02 | Label leakage | Feed gold labels, reviewer comments, post-ranking adjudications, or candidate usefulness back into arm selection, ranking, or tuning. | Primary and all secondary retrieval estimates. | Semantic treatment is frozen from permitted development/non-held-out evidence before gold labels can influence ranking; baseline and semantic arms forbid labels as inputs. A leakage breach is `INVALID_PROTOCOL`, not a tunable nuisance. | Arm-configuration provenance, label-version chronology, reviewer provenance, leakage audit. | `ROOT_P_CLOSED` |
| P05-F03 | Denominator shrinkage | Delete hard/no-result queries, failed arm executions, sparse-metadata cases, or unfavorable query families and recompute on survivors. | Primary `Delta_10 = (1/24) sum(H_S-H_M)`; threshold counts. | Primary denominator remains exactly 24 frozen positive query IDs. Valid no-results and post-start arm failures remain with zero hit contribution and explicit failure accounting. Post-freeze scientific invalidity invokes validity/version handling, never convenient denominator repair. | Frozen query manifest/digest, terminal outcome table for all 24 pairs, failure/exclusion ledger. | `ROOT_P_CLOSED` |
| P05-F04 | No-result laundering | Treat a correctly executed empty ranking as missing and omit it, or retry until a candidate appears and report only the successful attempt. | Hit@10, MRR@10, coverage/failure summaries. | A valid empty/no-signal result is an observed retrieval outcome with primary hit value 0 and remains in denominator. Attempt/run identity must preserve the terminal state; later executable retry policy may not change this scientific rule. | Query-arm terminal-state record, attempt lineage, coverage/failure artifact. | `ROOT_P_CLOSED` |
| P05-F05 | Metadata-baseline unfairness | Artificially starve the baseline to basename-only metadata, remove legitimate pre-existing fields, or map source-level lexical hits to an arbitrary/handicapped review region while the semantic arm receives tuned temporal candidates. | Primary arm contrast and any claim that semantic retrieval improves over the declared metadata floor. | Eligible pre-existing metadata inventory is prospectively frozen; sparse metadata remains visible. Stage 05 additionally freezes an arm-fair candidate-opportunity contract: top-K review opportunities and review-exposure budget are prospective, and a baseline source hit without a temporal locus uses only a deterministic content-neutral conversion rule. | Baseline field inventory, candidate-opportunity contract, top-K construction record, common review-presentation specification. | `ROOT_P_CLOSED` |
| P05-F06 | Outcome-selected metric | Inspect `Delta_10`, then promote Hit@5, MRR@10, one family, or another favorable secondary as the “real” primary result. | Confirmatory interpretation and diagnostic-threshold claim. | Exactly one primary estimand remains preregistered. Secondaries are descriptive and cannot rescue a missed primary criterion. Any outcome-visible primary-method change requires a new explicitly labeled analysis/protocol version and cannot be represented as the original preregistration. | Protocol/analysis version IDs, metric registry, analysis manifest, report reconciliation. | `ROOT_P_CLOSED` |
| P05-F07 | Exclusion after outcome visibility | After rankings or labels are visible, exclude a difficult query/source for “quality,” “metadata sparsity,” “technical limitation,” or corrected positive/absent status. | Primary denominator, arm contrast, family thresholds. | Pre-freeze exclusions require prospective rule, reason, evidence, owner/process, and decision time. Post-start arm technical failures score under failure rules; post-freeze scientific-input invalidity triggers `INVALID_PROTOCOL`/version handling rather than drop-and-recompute. | Exclusion ledger with timestamps, freeze chronology, source/query version history. | `ROOT_P_CLOSED` |
| P05-F08 | Duplicate/correlated evaluation units | Put several paraphrases/translations of one intent into separate scored slots, resample candidate windows as independent observations, or let repeated manifestations of one event inflate apparent information. | Effective sample size, bootstrap uncertainty, family summaries. | Stage 05 closes duplicate-intent occupancy: at most one scored query per query-intent cluster. Candidate rows/windows/rank slots remain subordinate and are never primary bootstrap units. Distinct non-paraphrase queries can still share sessions/events, leaving a residual dependence question for common-method convergence without changing Gate-0's frozen query-level primary unit. | Query-intent cluster manifest, candidate overlap/dedup record, query-level bootstrap inputs, shared-event/session dependence diagnostic if later adopted. | `CROSS_GATE_CONVERGENCE_REQUIRED` for residual cross-query dependence; Root-P duplicate-intent defect closed |
| P05-F09 | Semantic timestamp overclaim | Treat a semantic/model timestamp or candidate-window boundary as a measured source frame/PTS cut and use it as exact editorial evidence. | Temporal validity and downstream editing claims, not merely retrieval score. | Semantic/model coordinates remain candidate evidence only. Exact edit boundaries require later deterministic source-native PTS/timebase/frame evidence and a human editorial decision. Any substitution is an evidence/protocol violation, never a successful Gate-0 result. | Candidate provenance showing coordinate domain; later source-native refinement evidence where separately authorized. | `ROOT_P_CLOSED` |
| P05-F10 | Synthetic-to-real evidence upgrade | Run synthetic/generated rehearsal or use synthetic labels, then describe those outputs as real held-out archive performance, real human observation, protected-media evidence, or Gate-0 success. | Every empirical claim; evidence class/provenance; Gate state. | Evidence class never erases population/provenance. Synthetic measurements remain measurements of synthetic behavior; synthetic labels are not real `VISUALLY_OBSERVED` evidence. Real/scored Gate-0 claims remain `NOT_OBSERVED` until separately authorized execution with exact source/run/label provenance. | Evidence/provenance manifest, activity boundary, source/run/label identities, stage receipt. | `ROOT_P_CLOSED` |
| P05-F11 | Premature Chapter-1 interface binding | Freeze a current `src/` path, Python import/function/class, CLI command/flag, schema/runner/adapter name, active branch SHA, or current I/J/K/L/M implementation detail as part of the scientific requirement. | Reusability of frozen 2A science after Chapter-1 interface churn. | Such software identities are not scientific requirements. Exact software realization remains `DEFERRED_INTERFACE_BINDING`; if final software cannot expose a load-bearing frozen observation, 2B must record `SOFTWARE_OBSERVABILITY_GAP` rather than weaken the protocol. | Stage-05 text scan of frozen-core sections; later 2B interface inventory. | `DEFERRED_INTERFACE_BINDING` |
| P05-F12 | Provider/model precommitment | Name a provider, checkpoint, representation, or runtime now and silently make it part of Gate-0 success criteria. | Treatment definition, provider neutrality, future capability claims. | The rule “exactly one bounded local semantic treatment configuration, selected only from permitted development/non-held-out evidence and frozen before held-out ranking” is scientific core; the actual model/provider/checkpoint remains unselected at Stage 05. No provider/model activity is authorized. | Execution-instance treatment manifest when later authorized; Stage-05 contract state now. | `ROOT_P_CLOSED` for premature commitment; exact future software realization remains `DEFERRED_INTERFACE_BINDING` |
| P05-F13 | Outcome-driven widening | A weak/null Gate-0 result triggers a stronger comparator, metadata+semantic fusion, broader representation tournament, provider study, or Gate promotion inside the same protocol. | Interpretation scope and causal meaning of Gate-0 evidence. | Gate 0 cannot widen after seeing outcomes. Broader study requires a new separately authorized protocol and valid prior evidence; Gate promotion is never automatic. | Protocol version history, owner authorization, later Gate-1/portfolio decision record. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 3. Root-P repairs caused by falsification

Stage 05 changed the protocol only where a concrete attack exposed a Root-P-owned defect.

### 3.1 One scored query per query-intent cluster

The previous split rule prevented one near-duplicate/paraphrase cluster from crossing development/evaluation, but did not explicitly prevent two variants from occupying two scored evaluation slots.

The repaired rule permits at most one final scored query per query-intent cluster. Translation-equivalent/paraphrase variants and reserve variants from the same intent cluster cannot coexist in the scored 32-query set.

**Decision state:** `FROZEN_SCIENTIFIC_CORE`.

### 3.2 Query-origin provenance

Query wording now has an explicit provenance rule: held-out semantic outputs and held-out baseline metadata cannot be mined after evaluation-source allocation to manufacture favorable wording. Gold review may validate the preregistered intent and use the frozen reserve order, but may not rewrite from observed media details.

**Decision state:** `FROZEN_SCIENTIFIC_CORE`.

### 3.3 Candidate-opportunity fairness

A rank slot is now explicitly a prospectively defined review opportunity. Both arms must use the same frozen rank-depth and arm-neutral review-evidence budget. A metadata source hit without an inherent temporal locus must be converted to a reviewable candidate by a deterministic content-neutral rule frozen before held-out scoring.

Exact code/API/UI realization is intentionally not frozen.

**Scientific rule:** `FROZEN_SCIENTIFIC_CORE`.  
**Software realization:** `DEFERRED_INTERFACE_BINDING`.

### 3.4 Semantic treatment identity versus software binding

The previous decision table grouped exact model/checkpoint/representation/windowing/pooling values together with runtime implementation under `DEFERRED_INTERFACE_BINDING`.

Stage 05 separates them:

- the **prospective selection/freeze rule** for exactly one semantic treatment configuration is `FROZEN_SCIENTIFIC_CORE`;
- the actual treatment value is `NOT_SELECTED_OR_OBSERVED_BY_STAGE_05`;
- exact Python/CLI/schema/runner/adapter realization remains `DEFERRED_INTERFACE_BINDING`.

No provider/model is named.

### 3.5 Synthetic evidence provenance

The Gate-0 contract now explicitly states that synthetic/generated evidence cannot be relabeled as real held-out archive evidence. A `MEASURED` property of a synthetic fixture remains about that synthetic fixture.

**Decision state:** `FROZEN_SCIENTIFIC_CORE`.

## 4. Interface-independence scan

The Stage-05 scan searched the accumulated protocol/contract for:

- `src/`;
- Python import/function/class/module names;
- CLI commands/flags;
- repository schema/runner/adapter identifiers;
- active Chapter-1 branch/implementation SHAs;
- current I/J/K/L/M details;
- concrete provider/model/checkpoint commitments.

Result:

- no `src/` path or final code/CLI/runner/adapter symbol is part of a frozen scientific requirement;
- the Root-P document paths and frozen authority/blob references are provenance, not Chapter-1 interface bindings;
- generic “model/provider/checkpoint” mentions are prohibitions, neutrality rules, or future unselected treatment values;
- exact software realization remains deferred to 2B.

`CHAPTER1_INTERFACE_DEPENDENCY=NONE_FOR_FROZEN_CORE`.

## 5. Residuals

### ROOT_P_CLOSED

The repaired protocol closes query-origin leakage, duplicate-intent occupancy, label leakage, denominator shrinkage, no-result laundering, baseline candidate-opportunity unfairness, metric shopping, post-outcome exclusion, candidate-level pseudo-replication, semantic timestamp overclaim, synthetic-to-real claim upgrade, and premature provider/model commitment.

### CROSS_GATE_CONVERGENCE_REQUIRED

Distinct query intents can still share a recording session, source, or underlying event and therefore may not be statistically independent in every scientific sense.

Gate 0's frozen primary unit remains the paired **query** and its primary uncertainty remains the family-stratified paired query bootstrap. Root T / 2A convergence may decide whether a common dependence diagnostic or sensitivity is required, but it may not silently replace those Gate-0 choices. A true conflict must be explicit.

### DEFERRED_INTERFACE_BINDING

Exact software/API realization, metric/bootstrap implementation, RNG library behavior, candidate-opportunity implementation, review UI/serialization, and immutable Chapter-1/O interface binding remain 2B work.

### CONDITIONAL_ON_PRIOR_GATE_EVIDENCE

Broader Gate-1 representation/provider/capability work, stronger comparator/fusion work, Gate promotion, and production claims require valid prior evidence and separate later authority.

## 6. Adversarial conclusions

1. A bad actor cannot make the semantic arm look better solely by hiding failed/no-result units without violating explicit denominator/terminal-state rules.
2. The repaired protocol remains scientifically expressible if every final Chapter-1 API, schema, CLI, runner, and module name changes.
3. Every claim about real held-out retrieval, protected media, real human observation, provider/model execution, or scored outcome remains future and not observed by Stage 05.
4. No Stage-05 finding requires provider/model activity, model download, protected-media access, scored execution, product-code mutation, Gate promotion, or work outside Root P.
