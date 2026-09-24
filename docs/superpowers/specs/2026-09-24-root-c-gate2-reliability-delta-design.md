# Root-C Gate-2 Reliability Delta Design

**Status:** `OWNER_APPROVED_DESIGN`; written specification submitted for owner review

**Design approval date:** 2026-09-24

**Portfolio / root / goal:** `execution-portfolio-20260924-v1` / `root-gate2-reliability` / `goal-20260924-gate2-reliability`

**Gate:** Gate 2 — reliability and scale evidence only

**Implementation authorization:** Not granted by this specification. Implementation planning is a later approval stage.

## 1. Objective

Define a bounded, deterministic, local/synthetic apparatus that measures and falsifies reliability and scale properties of the current Root-C persistent-index and multi-source retrieval path. The apparatus records what was preregistered, what was attempted, whether the protocol was valid, what outcomes were observed, and whether any result makes a named mechanism eligible for a later evaluation.

A legitimate result may be `NO_DEFICIT_OBSERVED` within the tested synthetic envelope; a valid preregistered run may instead produce another admissible disposition, including `DEFICIT_REPRODUCED`, without changing the frozen decision rule. Synthetic evidence does not establish archive reliability, production capacity, or a production service-level objective.

## 2. Exact baseline and authority lineage

Root-C is consumed read-only at `6ce41c7a9204eadace99b552af2b384a78a2cafb`, the terminal head of `execution/execution-portfolio-20260924-v1/multisource-operational-path`. Root-F preserves that exact base and does not rebase, merge siblings, or mutate canonical `main`.

The Root-F task packet is bound by the portfolio bootstrap artifact at `b386d3de`:

- `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/task-packet.json`, blob `6551eda56b66e90b845933ba6fcee95dd165468a`;
- `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-expansion-authorization-20260924-v1.json`, blob `fa8ce1aa74f86c379aaa23e47b8f62166c50c035`.

These identify the scope and dependency; they do not replace the exact Root-C source baseline.

Current resource authority was read from canonical `origin/main` at commit `d3b477db97541d7cd2775e7c42381eb4875de519`. `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` is blob `f3def71662197d6699714ecba1b7561e6b97263e`. It sets heavy local execution and FFmpeg/model execution to serial or explicitly leased, with a maximum of one concurrent operation without new accepted measurement; it prohibits canonical-main integration absent an explicit owner decision. The policy is referenced by exact ref and blob; no main content is merged into Root-F.

## 3. Relationship to historical Gate-2 design

The historical reference is branch `controller/gate2/portfolio-v1` at `2ff37268d032af7287fc1f685e0e76f5b7654d2d`. Its owner-approved design is `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`, blob `0fee9ae94c1640e665edd98ac11305838fd099ec`; the historical implementation plan is `docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md` at that same commit.

Root-F inherits the design semantics in §§1, 4–10, and 13: preregister before observing outcomes; separate validity from outcome; retain explicit measurement derivations and `NOT_OBSERVED`; use reproducible synthetic workloads and falsifiable fault/recovery predicates; require a valid, repeated, preregistered deficit before a mechanism can be considered; preserve a clean negative; and record rejected alternatives and reconsideration triggers.

Root-F does not inherit the historical Gate-0 staged CLI/job model, its Gate-0 surface digests, its `M2`/`M3` certification state, old fault coverage, old resource-policy binding, or any implementation-plan file scope. The historical coordinator records its implementation authorization as exhausted at `M3_SYNTHETIC_READY`, its deficit as `NOT_OBSERVED`, and mechanisms as `NONE`. Those are historical facts, not current Root-C measurements or authority. Historical code is read-only evidence; this work reimplements only what the current Root-F packet permits.

## 4. Root-C capabilities and observable boundary

The measured subject is the exact Root-C code at the baseline above. Current contracts and implementation expose these observation points:

- `SourceBinding` carries a logical revision, byte digest, inventory identity, policy-decision reference, custody state, and source path. Multi-source binding validation sorts deterministically and rejects duplicate revisions, locations, or content digests and stale/mismatched policy or byte identity (`src/vip_fvs/source_adapter.py`).
- `run_multi_source` processes the validated bindings in stable order, accounts for source dispositions (`INDEXED`, `SKIPPED_UNCHANGED`, `REUSED_DUPLICATE`, `FAILED`), then searches the persisted generation when available. It reports per-source failures without hiding partial completion and may write an invocation receipt when a run directory is supplied (`src/vip_fvs/coordinator.py`).
- The persistent index uses one advisory writer lock. SQLite is authoritative for committed row count and vector bytes; vector appends are fsynced before one SQLite transaction advances rows/provenance/counts; the manifest row count is a post-commit mirror. Writer reconciliation truncates uncommitted vector tails. The query opener reads a row-count-sized prefix and checks byte alignment, that the manifest is not ahead of SQLite, and that the vector file is not shorter than the committed byte count; row/byte equality is checked by writer reconciliation, not by the query opener (`experiments/persistent_local_index/storage.py`, `search.py`).
- Indexing is source-digest based and records source outcomes. A completed unchanged source may be skipped; failed or stale in-progress source work may be retried. Thumbnail publication occurs after the committed index state, so a missing thumbnail is a separately observable availability defect, not grounds to erase committed rows (`experiments/persistent_local_index/indexer.py`).
- Search is read-only and exact; result ordering and source-native PTS/timebase provenance are deterministic. Multi-source semantic timestamps are `CANDIDATE_ONLY`, not frame-accurate cuts (`experiments/persistent_local_index/search.py`, `src/vip_fvs/coordinator.py`).

The apparatus may observe source accounting, committed rows and bytes, generation identity, visible/searchable rows, deterministic query outputs, read-only query behavior, injected fault outcomes, restart/resume results, and elapsed time or resource measures when available. Writer reconciliation checks row/byte agreement, alignment, manifest-not-ahead, and physical file length before repairing an excess vector tail or lower manifest mirror. The query opener checks byte alignment, manifest-not-ahead, and physical vector length before reading a row-count-sized committed prefix; it does not check row-count/vector-byte agreement. The apparatus may test deterministic state after process reopen and the existing writer resume path; it does not assume a general index reconstruction operation. It must distinguish code-stated invariants, tests of those invariants, measured synthetic outcomes, and unavailable observations. It must not infer an unobserved property from the architecture description.

## 5. Inherited architecture semantics and Root-C delta

The apparatus consists of a bounded measurement/preregistration contract, a deterministic synthetic workload and fault/recovery harness, an evidence-to-mechanism procedure, and a fail-closed verifier. All Root-F artifacts remain Gate-2-local.

The Root-C delta is the unit of observation: source binding and source disposition; generation and committed-index state; writer exclusion; read-only exact search; and state after interruption/reopen/resume. Gate-2 tests use temporary local directories, deterministic fake embeddings, synthetic fixtures, and test-only wrappers/failpoints. They do not alter Root-C production code to add telemetry or fault hooks.

The apparatus may characterize a single-writer contract and reject a concurrent writer where the current lock does so. It does not test or claim multi-writer persistence, distributed coordination, archive ingestion reliability, or semantic quality. Existing lower-level content-digest reuse is not permission to bypass the multi-source binding validator’s ambiguity rejection.

## 6. Preregistration and measurement model

Every synthetic measurement run is bound to an immutable, digest-verified preregistration created before execution. It identifies:

- protocol/schema version and unique preregistration/run/attempt identities;
- exact Root-F code/base identity and consumed Root-C contract revision;
- workload generator/version, seed, scenario parameters, fixture identities/digests, and expected accounting;
- fault class, exact injection point/schedule, restart boundary, and planned repetitions;
- metrics, units, derivations, aggregation rules, denominators, exclusions, and validity predicates;
- named comparison, if any, and the experiment-local threshold that was fixed before outcomes, justified by the stated experiment question, reversible, and explicitly not a production target or SLA;
- runtime/environment/configuration identities, with unavailable values explicitly `NOT_OBSERVED`;
- the exact effective `ALLOW` policy decision for each governed Gate-2 artifact type, and the explicitly synthetic/local evidence scope. If no effective decision permits a governed artifact type, the run is `PRECONDITION_UNMET` and cannot publish governed evidence or support a decision.

Each raw attempt is retained, including failed, omitted, invalid, and interrupted attempts. Summaries derive from those attempts and name the calculation. A single observation is not represented as a distribution. For any later `DEFICIT_REPRODUCED` disposition, the plan and preregistration must bind at least three independent attempts of the same workload/configuration/fault schedule, including fresh process invocations; the same preregistered decision-boundary direction must occur in every valid attempt. This minimum demonstrates repeatability only and is not a failure-rate estimate or statistical guarantee. Any deviation creates a linked new preregistration generation or invalidates the affected comparison; it does not rewrite the frozen record.

Measurement rows state metric, unit, value or unavailable status, derivation, source/fixture identity, run and attempt identity, and evidence class where applicable. When expressed as an assertion, retain the canonical envelope identity: subject, predicate/value/type, producer, producer run or reviewer reference, input artifact references and coverage, uncertainty (including explicit unknown), assertion status, and applicable review/retention references. The validity result for the protocol is a separate field from each metric’s outcome. Summaries may only include attempts that satisfy the preregistered validity and denominator rules; invalid attempts remain visible and explain why they were excluded.

## 7. Allowed synthetic/local workload dimensions

Preregistrations may vary only bounded, declared dimensions relevant to Root-C, including:

- number of synthetic source bindings, source byte/fixture size, source digest/revision identity, and deterministic input order;
- sampling interval and resulting sample/row counts when using a synthetic media fixture and existing test seams;
- generation identity, fixed vector dimension/dtype, committed row and byte counts, and active/inactive row proportions;
- unchanged re-index, source failure, partial multi-source completion, retry, and changed-source scenarios;
- exact-search query count, top-K, tie cases, and result/provenance identity;
- declared process state (fresh or reopened), fault point, repetition count, and cache/warm state where actually controlled;
- elapsed time and resource observations only with named method, environment, and raw repetitions.

Workload scale and local resource limits are frozen in each preregistration, not inferred afterward. The historical 10k–320k synthetic search progression may inform a future bounded recipe, but it is not a current Root-C result, an archive-scale threshold, or proof that a larger index is supported. Fake embeddings measure only the plumbing/storage/search properties they exercise. Media decoding or FFmpeg tests remain subject to the referenced resource policy and an applicable lease.

## 8. Fault, restart, and recovery model

The deterministic harness may inject or construct isolated local failures at Root-C boundaries that are observable without changing production code. Candidate fault families include:

1. interruption during pre-`IN_PROGRESS` staging/sampling/embedding, and separately after the source is marked `IN_PROGRESS`;
2. partial vector append or interruption after vector fsync but before SQLite commit;
3. SQLite transaction abort/failure, without claiming untested hard-kill atomicity; a failed commit may leave a vector tail for later writer reconciliation;
4. a test-only wrapper around the manifest-mirror writer that fails after SQLite commit; this characterizes the post-commit boundary and is not represented as an observed process crash;
5. manifest mirror ahead of SQLite, short vector file, misaligned committed bytes, and row/byte disagreement, each tested as a separate corruption condition;
6. thumbnail publication failure after source commit; preserve `COMPLETE` rows and record the missing-thumbnail availability. Unchanged-source skip does not imply automatic thumbnail regeneration;
7. source read/probe/embed failure with later-source continuation and retry;
8. a second indexing invocation contending for the invocation-level writer lock (not a claim that `index_one_source` independently locks).

Each attempt records the injected point and confirms whether injection occurred. Recovery observations include authoritative committed row/byte counts, source row ranges and states, searchable rows, manifest mirror, vector length, visible source accounting, thumbnail availability, staging state when observed, and the subsequent retry/reopen result. The preregistered oracle distinguishes (a) repairable excess vector tail and lower manifest mirror on writer resume; (b) read-only query tolerance of a lower mirror; (c) fail-closed mirror-ahead, short-file, alignment, and row/byte checks on the code path that implements each; and (d) post-commit thumbnail unavailability without index rollback or presumed regeneration. A test-harness failure is protocol invalidity, not evidence of Root-C failure. File-system fault simulations and process termination tests establish only the tested local cases; they do not establish power-loss durability or field failure rates.

## 9. Validity and outcome rules

Protocol validity requires matching frozen code, workload, policy, runtime, generation, and artifact identities; complete attempt and denominator accounting; successful declared fault injection; and all required raw observations. A preregistered optional observation may be omitted with a reason while preserving accounting; omission of a required observation makes that attempt invalid or leaves the comparison insufficient, and can never satisfy an evidence requirement. Identity drift, post-hoc thresholds, wrong fault point, fixture corruption, missing digest, mismatched comparison arms, or harness malfunction makes the affected run/comparison `INVALID_PROTOCOL`.

For valid protocols, each metric has an outcome such as measured value, observed failure, or `NOT_OBSERVED`. Outcome labels do not establish protocol validity. A valid test may observe a clean negative or invariant-preserving recovery. A missing required metric is not a clean negative or deficit. Partial source failure may be a valid per-source outcome when planned accounting is complete; it does not automatically invalidate the entire invocation.

## 10. Evidence classes and `NOT_OBSERVED`

Assertions retain the canonical classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE` according to `docs/architecture/CANONICAL_CONTRACTS.md`. A deterministic benchmark value with named bytes/fixture, method, and derivation is `MEASURED`. A comparison relation is `MATCHED` only when its inputs and method are named. Architecture expectations and interpretation remain `EDITORIAL_INFERENCE` and cannot substitute for an observation.

`NOT_OBSERVED` is a value-availability/status condition, never an evidence class, zero, success, failure, or deficit. Every unavailable measurement names why it was unavailable. Synthetic/local evidence remains labeled synthetic/local and cannot be upgraded to real, protected/archive, or production evidence through a summary or verifier.

## 11. Evidence-to-mechanism decision procedure

The decision procedure has distinct dispositions:

- `INVALID_PROTOCOL`: evidence is not admissible under its frozen preregistration;
- `PRECONDITION_UNMET`: required artifact policy permission or another required precondition is absent;
- `INSUFFICIENT_EVIDENCE` / `NOT_OBSERVED`: required observations or repetitions are absent;
- `NO_DEFICIT_OBSERVED`: valid outcomes meet the preregistered experiment-local requirement within the tested envelope;
- `DEFICIT_REPRODUCED`: valid repeated results cross a preregistered requirement, with causal attribution to a measured Root-C bottleneck or fault class;
- `CLASSIFICATION_AMBIGUOUS` / `NO_MECHANISM_MAPPED`: no unique falsification-surviving cause or candidate mapping is established;
- `ELIGIBLE_FOR_LATER_EVALUATION`: a specific smallest candidate mechanism is supported for a separately authorized comparison.

Eligibility requires at least three independent valid attempts, the same preregistered boundary crossing in every attempt, preserved denominator and failure accounting, and a unique causal classification that survives the preregistered falsification checks. An ambiguous classification or one with no uniquely mapped mechanism is non-eligible. The simplest admissible Root-C path, with no candidate mechanism enabled, is the baseline; a bound must be justified by the stated experiment question and cannot be chosen to manufacture a deficit or represent a production target. A candidate comparison requires a separate preregistration, paired against the same workload, configuration, resource conditions, and fault schedule; it is only a later evaluation. That comparison must show the candidate closes the named deficit while preserving source immutability, provenance, deterministic accounting, policy, and recovery invariants. The verifier recomputes dispositions from digest-bound evidence; it does not trust free-text conclusions. Uncertain, unmatched, invalid, ambiguous, or synthetic-only extrapolated claims defer. No industry norm or absent feature counts as evidence.

Even `ELIGIBLE_FOR_LATER_EVALUATION` is not adoption authority. A mechanism may be implemented or promoted only after a later owner-authorized scope explicitly permits that action.

## 12. Root-C and Root-F path boundaries

Root-C is strictly read-only:

- `src/vip_fvs/**`
- `experiments/persistent_local_index/**`

Root-F’s exclusive product write domain remains:

- `src/gate2/**`
- `schemas/gate2/**`
- `tests/gate2/**`
- `config/gate2/**` only when justified by a frozen protocol need.

This specification is the sole additive documentation path authorized for this turn: `docs/superpowers/specs/2026-09-24-root-c-gate2-reliability-delta-design.md`. No other documentation, shared contract, verifier outside the listed Gate-2 paths, dependency/lock file, or sibling root path is included.

If implementation reveals a required Root-C or other shared-surface change, Root-F stops short of that edit and records `PRODUCED_CONTRACT_DELTA` with exact path/interface, evidence, reason, consumers, and compatibility risk for convergence. No silent write-scope expansion is allowed.

## 13. Deferred mechanisms and prohibited scope

No initial or implied adoption is made of ANN/vector service, Redis, Kafka, durable queue/service, distributed leases, multi-writer persistence, retry/backoff service, new cache infrastructure, or persistent model daemon. Each remains deferred unless valid evidence makes a specific candidate eligible for later evaluation and separate authority is granted.

This design prohibits real-workload claims, protected/archive media, provider/cloud execution, model downloads, production SLAs, archive-scale reliability claims, production export, Gate promotion, canonical-main mutation, sibling merges, and Root-C mutation. It does not authorize more than bounded synthetic/local evidence collection.

## 14. Acceptance criteria for the later implementation stage

The implementation derived from a separately reviewed plan is acceptable only if:

1. preregistrations and evidence artifacts have strict, digest-verifiable schemas and stable identities;
2. raw attempts, omissions, failures, validity, outcome, derivation, and denominators remain independently auditable;
3. synthetic workloads are deterministic and confined to declared local bounds;
4. fault/recovery cases assert Root-C’s observed committed-state, reader, writer, source-accounting, and search invariants without altering Root-C;
5. a verifier independently checks artifact linkage, protocol validity, accounting, synthetic scope, and decision derivation, including adversarially altered inputs;
6. clean negative, invalid protocol, missing evidence, reproduced deficit, and later-evaluation eligibility remain distinguishable;
7. no mechanism is adopted by this evidence apparatus and no real/archive/production/Gate-promotion claim is produced;
8. any required cross-surface change is reported as `PRODUCED_CONTRACT_DELTA`, not made in Root-C or outside Root-F’s write domain.

## 15. Rejected alternatives and reconsideration triggers

**Rejected for this design:** wholesale historical branch merge (stale Gate-0 assumptions and exhausted historical authorization); extending the Root-C operational CLI (not needed for deterministic test/verifier entrypoints); adding test hooks or telemetry to Root-C (the synthetic harness can wrap existing seams); treating architecture prose, the historical 320k result, or one run as current measured deficit; using synthetic success as production readiness; adopting a mechanism because it is common practice.

Reconsider this design only if a verified Root-C contract change makes its observation model false, a concrete authorized workload introduces a necessary identity or dimension that this synthetic contract cannot represent, or valid preregistered results expose a deficit that cannot be characterized through the current local path. Such reconsideration creates a new design/authority decision; it does not silently widen this spec.

## 16. Implementation-plan constraints

The next stage is owner review of this written specification. Only after approval may an implementation plan be written and reviewed. Any plan must preserve the exact Root-F base, use TDD for behavior changes, assign exclusive Gate-2 paths, bind resource use to the verified v4 policy, and respect its serial/lease limit. It may add only Gate-2-local contracts, harnesses, evidence, and verifier behavior within the authorized write domain. It may not edit Root-C, merge historical Gate-2, adopt infrastructure, run real/protected/archive workloads, call providers, download models, promote a Gate, or mutate canonical `main`.
