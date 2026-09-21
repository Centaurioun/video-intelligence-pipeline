# Gate-2 Real-Workload Preregistration Candidate

**Status:** `CANDIDATE / NOT EXECUTABLE / NOT AUTHORIZATION`  
**Purpose:** define the future real-outcome study without choosing or running a real archive workload.

This document is a preregistration template and decision contract. It is **not** itself the machine-readable
sealed preregistration. Every field that depends on future authorization or execution remains
`NOT_OBSERVED`. Before any real run, all required inputs must be concretized, semantically validated and
sealed; placeholder or `NOT_OBSERVED` values are not admissible in the executable artifact.

## 1. Hypothesis identity

| Field | Candidate value |
|---|---|
| `hypothesis_id` | `NOT_OBSERVED` |
| generation | `NOT_OBSERVED` |
| supersedes digest | `NOT_OBSERVED` |
| change reason | `NOT_OBSERVED` |
| preregistration freeze time | `NOT_OBSERVED` |
| freeze digest I10 | `NOT_OBSERVED` |

Supersession must preserve every prior generation and threshold. At most one pre-first-score re-registration
is allowed per hypothesis. Once any scored measurement exists, changing a bound requires a new
`hypothesis_id` with explicit linkage to the prior result.

## 2. I1 — Authorized workload identity

No real workload is selected here.

Required future fields:

- explicit authorization record and authority identity;
- exact population definition;
- exact target-set digest;
- exact source/input revision set;
- source/provenance identifiers sufficient to re-identify bytes without mutating them;
- sampling frame and deterministic sampling method;
- inclusion/exclusion rules;
- selected sample identities;
- unit of work for each metric;
- declared relation between the sample and the population being studied;
- whether any protected/archive media is involved.

Current state for every field: `NOT_OBSERVED`.

### Sampling requirements

The future sample must be chosen **before** scored measurement from the authorized population using a
declared deterministic or otherwise auditable rule. It must not be selected because it is known to fail,
known to be slow, or known to favour a mechanism. Any stratum must be justified by an authorized workload
property. Sample size, strata, file counts, duration ranges and media-property bounds are
`NOT_OBSERVED` until governing authority supplies or approves them.

A separately authorized one-source FVS preview is not reused as the Gate-2 sample merely because it exists.

## 3. I2 — Simplest configuration identity

Future B0 must be the simplest admissible, complete, executable serial baseline:

- one OS process / local CLI;
- one `run_id` and one run directory;
- fixed serial stage order;
- local filesystem state;
- atomic durable boundary artifacts;
- digest-bound attempt records;
- concurrency 1;
- no durable queue, scheduler, broker, cache service, lease system, persistent vector service, Drive
  materializer, proxy lifecycle service, or distributed event infrastructure.

Required exact future bindings:

- baseline receipt SHA: `NOT_OBSERVED`;
- configuration digest: `NOT_OBSERVED`;
- code/candidate SHA: `NOT_OBSERVED`;
- tool/environment digest: `NOT_OBSERVED`;
- runtime/sandbox identity and digest: `NOT_OBSERVED`.

If B0 is incomplete/stubbed, the correct result is `BR-9 PRECONDITION_UNMET`, not a capacity failure.

## 4. I3 — Deterministic fault/capacity protocol

Required before sealing:

- included fault classes and exact injection boundaries: `NOT_OBSERVED`;
- deterministic injection mechanism per class: `NOT_OBSERVED`;
- seed: `NOT_OBSERVED`;
- repetition count N: `NOT_OBSERVED`;
- concurrency: fixed at 1 unless separately authorized by new accepted measurement;
- abort/cleanup rules: `NOT_OBSERVED`;
- expected evidence row for each injected fault: `NOT_OBSERVED`.

No wall-clock `kill after N seconds` substitute is allowed where a deterministic barrier can be used.
Required-but-unharnessed classes invalidate protocol completeness rather than scoring as PASS.

## 5. I4 — Metric definitions and measurement outputs

Each metric must freeze:

`metric_id + population_id + numerator + denominator + calculation_version + unit + collection method`.

Candidate output families:

| Family | Future output |
|---|---|
| Identity | exact workload/config/tool/runtime/policy digests |
| Attempts | completed / failed / partial counts |
| Retry | count + linkage; legality only if reconstructible |
| Duplicate work | duplicate attempts/keys with declared limits |
| Conservation | planned/succeeded/failed/omitted/quarantined + residual |
| Recovery | R1-R6 predicate vector and terminal categorical outcome |
| Wall time | external timing distribution |
| Throughput | declared units per second distribution |
| Peak memory | platform-qualified RSS units |
| CPU | user/system CPU distribution |
| Storage / IO | declared filesystem-size/block metrics with units |
| Artifact volume | bytes/count + digests |
| Rebuild cost | time/CPU/ratio if both modes are executable |
| Orphan/inconsistent artifacts | violation count + first failing path |
| Provenance completeness | required-field fraction + missing-field set |

For numeric repeated metrics, report at least N, min, median and max. A single sample is not a result.

All real values are currently `NOT_OBSERVED`.

## 6. I5 — Experiment-local numeric bounds

Every scored comparison limb must have a numeric bound frozen before execution. No production-derived SLA,
vendor benchmark, intuition-derived target, or Gate-0 retrieval-quality threshold may be repurposed.

Current real bounds: `NOT_OBSERVED`.

Synthetic `SYNTHETIC_PROTOCOL_TEST` bounds from `config/gate2/default.json` are forbidden substitutes.

## 7. I6 — Failure / deficit classification

Exactly one class may survive falsification:

| Class | Establishing pattern |
|---|---|
| C1 Capacity | named resource exceeds frozen bound while correctness holds |
| C2 Latency | defined unit exceeds preregistered deadline across declared repetitions with resource conditions satisfied |
| C3 Durability/data-loss | admitted successful output is absent/unrebuildable after preregistered interruption |
| C4 Concurrency/consistency | multiple executors on one logical unit produce divergent state |
| C5 Recovery-time | bounded work/time/attempts to target recovery state exceeds frozen bound |
| C6 Failure-amplification | one non-invalidating fault causes superlinear failed/omitted/quarantined/retry growth |
| C7 Observability | required fact exists but the contract has no carrier for it |

Two or more surviving classes => `BR-5 CLASSIFICATION_AMBIGUOUS`.

## 8. I7 — Evidence declaration

Every claim receives exactly one canonical evidence class. `NOT_OBSERVED` remains a status marker and
never becomes an evidence class.

Synthetic fixture measurements remain measurements of synthetic fixtures only.

## 9. I8 — Run / attempt identity

Required future fields:

- `run_id`: `NOT_OBSERVED`;
- logical idempotency key inputs: `NOT_OBSERVED`;
- `attempt_id`: `NOT_OBSERVED`;
- `retry_of`: `NOT_OBSERVED`;
- target-set binding: `NOT_OBSERVED`;
- error class when applicable: `NOT_OBSERVED`.

Retry legality may be concluded only if every required input survives persistence.

## 10. I9 — Authority

At dispatch, every governed input must have a currently effective `ALLOW`.

Required future authority fields:

- workload authorization decision: `NOT_OBSERVED`;
- media/protected-data authorization when applicable: `NOT_OBSERVED`;
- exact policy decision ID: `NOT_OBSERVED`;
- validity window/revision: `NOT_OBSERVED`;
- allowed operation set: `NOT_OBSERVED`.

A present-but-ineffective policy identifier does not satisfy P4.

## 11. Upstream freeze / P6

Before execution bind exact immutable identities for every upstream behavior the workload consumes,
including the validity-bearing Gate-0 baseline receipt and any Gate-1 representation/capability decision
actually used.

Current frozen real upstream set: `NOT_OBSERVED`.

## 12. Restart / recovery observation contract

A real recovery claim is allowed only if all R1-R6 are observed:

- R1 one terminal transition per run/attempt/stage;
- R2 successful outputs exist and re-hash, or are exactly rebuildable;
- R3 the fault appears as an output row/reason;
- R4 target conservation is exact;
- R5 replay/order state is identical across independent processes;
- R6 retention/rollback transitions are legal.

If any required R predicate is unavailable, recovery is not proven.

## 13. Stopping conditions and terminal disposition

The run stops without deficit inference when:

- S0 preconditions fail → BR-9;
- policy/identity is invalid → BR-2;
- protocol shape/coverage/binding is invalid → BR-3;
- a crossing does not reproduce → BR-4;
- classification remains ambiguous → BR-5;
- required fact lacks a carrier → BR-7.

A valid no-crossing result → BR-1 `NO_DEFICIT_OBSERVED`.

A valid, reproduced, uniquely classified and mapped deficit → BR-8, which permits only later mechanism
**evaluation**, not adoption.

## 14. Mechanism-selection decision table

| Mechanism | Eligible only after this measured falsification | Otherwise |
|---|---|---|
| Persistence | unrebuildable successful-output loss after declared interruption, with conservation failure | NONE |
| Cache | repeated identical work exceeds frozen share/cost bound; recomputation falsified | NONE |
| Queue | arrival exceeds deterministic service rate with bounded contention/rework failure | NONE |
| Scheduler | starvation or ordering-attributable makespan regression versus serial baseline | NONE |
| Retry/backoff | measured transient recurrence where retry-as-new-attempt succeeds and bounded strategy is falsified | NONE |
| Lease | measured duplicate execution or contention under separately admitted concurrency conditions | NONE |
| Vector persistence | disposable index rebuild share exceeds frozen bound with identities fixed | NONE |
| Drive materialization | measured byte-availability coverage shortfall plus effective authorization | NONE |
| Proxy lifecycle | measured leak/orphan >0 or regeneration share exceeds bound | NONE |

Experiment-specific T2/T7/T8/T9 outcomes must be explicitly bridged into S7/S8 before the run; no post-hoc
mapping is allowed.

### Clean-negative rule

`BR-1` is a first-class scientifically valid result:

`MECHANISM_JUSTIFIED = NONE`

for the exact frozen workload, configuration and protocol.

BR-2 through BR-7 and BR-9 also justify **no mechanism**, but are invalid/inconclusive rather than a
clean-negative demonstration of baseline adequacy.

BR-8 still has `adoption: false`. Adoption requires a separate authorized, preregistered
simple-versus-candidate evaluation.

## 15. Provenance package required before a scored run

The future package must durably bind:

- workload authorization and target-set digest;
- source/input revision identities;
- exact code/config/tool/runtime/sandbox identities;
- policy decision;
- upstream receipt SHAs;
- preregistration generation and freeze digest;
- deterministic fault schedule and seed;
- measurement definitions and bounds;
- every attempt, including aborted attempts;
- raw measurement artifacts and digests;
- disposition artifact and digest;
- any superseded preregistration lineage.

Current real-run package: `NOT_OBSERVED`.

## 16. Candidate readiness verdict

This document is ready for cold review as a **non-executable preregistration candidate**. It selects no
workload, invents no real threshold, makes no reliability claim, and preserves `NONE` as a valid future
result.
