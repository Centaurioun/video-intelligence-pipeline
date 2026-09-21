# Gate-2 Measurement / Failure / Recovery Contract Audit

**Run:** `run-20260922-chatgpt-c-gate2-v1`  
**Audited certified candidate:** `88bff2e1be00bf3717a48c00a3529cabce3d16b5`  
**Current controller:** `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`

## Audit conclusion

The synthetic apparatus preserves the central scientific contract: a clean negative is reachable,
`NOT_OBSERVED` is not upgraded into evidence, every mechanism row has `adoption: false`, and no
mechanism is preselected. The apparatus is suitable evidence for `M3_SYNTHETIC_READY`.

It is **not yet a sufficient admission/verifier surface for a future real workload without further,
separately authorized real-outcome hardening**. The reason is not a measured reliability deficit; it is
that several current checks intentionally validate synthetic carrier shape/presence rather than the full
semantic preconditions required for a real outcome run.

No implementation change is made in this lane because the previous Gate-2 implementation authorization is
executed and exhausted.

## 1. Workload identity

Approved real-outcome identity requires I1-I10 to be frozen before execution, including exact target-set
and revision identity, configuration/tool/runtime identity, protocol seed/repetitions, metric definitions,
numeric bounds, classification rule, evidence declarations, run/attempt identity, authority, and freeze
digest.

Current synthetic code has a digest-sealed `ProtocolInputs` carrier and rejects placeholders and named
mechanism preselection. This transfers well as a carrier concept.

**Real-workload limitation:** `check_preconditions()` currently treats several preconditions as simple
presence/default/boolean checks, and two labels are reversed relative to the approved design:

- approved P1 is the simplest admissible configuration, but code records P1 from non-empty `workload_identity`;
- approved P2 is the exact bounded authorized workload, but code records P2 from non-empty `configuration_identity`;
- P4 checks only presence of `policy_decision_id`, not a currently effective dispatch-time `ALLOW`;
- P6 checks only the boolean `upstream_bindings_frozen`; that boolean is **not included** in
  `ProtocolInputs.canonical_payload()` and therefore is not itself bound by the freeze digest;
- P7 defaults a missing `producer` to `deterministic_tool`, so omission can satisfy the synthetic check;
- P8 defaults missing `concurrency` to 1, so omission can satisfy the synthetic check.

The exact `bindings` mapping is included in the freeze payload, which is useful, but the current P6 check
does not verify that it contains the required real upstream identities or that they have been accepted.
The approved real protocol requires semantic proof of simplest baseline, exact authorized workload,
effective authority, exact upstream SHAs, deterministic producer and explicit resource settings. Therefore
the synthetic checker must not be treated as sufficient proof of real P1/P2/P4/P6/P7/P8.

## 2. Failure classes and fault injection

The certified implementation preserves the approved disjoint fault-state register:

- harnessed synthetic classes: a, e, f, h, i, j, k, m;
- `NOT_YET_HARNESSED`: b and c;
- `UNREACHABLE`: d, g and l.

This is scientifically preferable to silently scoring missing cases as PASS.

For future real execution:

- b/c require a deterministic boundary harness if they are in the frozen protocol;
- d/g/l remain unavailable unless upstream authority/state changes;
- any unavailable required class makes the protocol incomplete rather than negative evidence;
- wall-clock kill timing must not substitute for deterministic barriers.

## 3. Restart / recovery semantics

The approved recovery claim requires all R1-R6:

1. exactly one terminal transition per `(run_id, attempt_id, stage)`;
2. successful outputs exist and re-hash, or are exactly rebuildable from retained eligible inputs/recipe;
3. the fault is itself present as an output event/reason;
4. exact target conservation;
5. fresh read-only replay returns `EQUAL` and the ordering vector is identical across processes;
6. every retention/rollback transition follows the legal closed map.

Replay equality alone is determinism evidence, not recovery evidence.

Real restart/recovery remains `NOT_OBSERVED`.

## 4. Retry semantics

The design correctly distinguishes logical idempotency identity from attempt identity and requires a retry
to be a new attempt. However DEP-2 and DEP-3 remain parked upstream: the Gate-0 ordering path blocks the
intended retry path and persisted records omit fields needed to reconstruct retry legality.

A future real study must not report retry success, retry legality, or retry amplification from records that
cannot carry the required facts.

## 5. Timing, throughput and resource metrics

Transferable measurement rules:

- a result is a distribution over declared repetitions, not one sample;
- record min/median/max, repetition count and seed where applicable;
- throughput must name an explicit work unit and inherit timing limitations;
- wall time is authoritative only from the declared external timing method;
- peak RSS units are platform-specific and must be recorded explicitly;
- CPU, disk/temp growth, IO and artifact volume require exact method/unit identity;
- rebuild/recomputation cost is meaningful only when both compared modes are executable under the same
  declared runtime identity.

Known non-transferable or limited surfaces:

- Gate-0 attempt/transition timestamps are not reliable for recovery latency;
- aggregate contention above concurrency 1 is not admitted by current resource authority;
- pre-persistence loss is not observable from persisted records;
- retry legality is not reconstructible from current persisted fields;
- host thermal/frequency effects are not an available unprivileged carrier.

These limitations are not requests to install monitoring infrastructure.

## 6. Queue/cache/index/persistence observations

No real queue, cache, durable scheduler, lease service, persistent vector service, Drive materializer,
proxy-lifecycle service, or new persistence layer is justified.

The mechanism-selection contract is conditional and falsification-first:

- Persistence: only after measured unrebuildable post-interruption loss/conservation failure.
- Cache: only after measured repeated identical work exceeds a preregistered bound and recomputation is
  falsified.
- Queue: only after measured arrival/service mismatch plus bounded contention/rework evidence.
- Scheduler: only after measured starvation or ordering-attributable makespan regression against serial.
- Retry/backoff: only after a measured transient class and bounded retry evidence.
- Lease: only after measured duplicate execution/contention under an authorized concurrency condition.
- Vector persistence: only after measured rebuild-time share violates a preregistered bound with fixed
  representation/index identity.
- Drive materialization: only after measured byte-availability coverage shortfall plus effective authority.
- Proxy lifecycle: only after measured leak/orphan or regeneration-cost evidence.

A missing mechanism is never itself evidence that the mechanism is needed.

## 7. Negative results

The approved terminal branches remain valid:

| Branch | Interpretation for mechanism selection |
|---|---|
| BR-1 `NO_DEFICIT_OBSERVED` | Valid clean negative: `MECHANISM_JUSTIFIED=NONE` for the frozen workload/protocol/configuration. |
| BR-2 | Invalid policy/identity: no deficit inference, no mechanism. |
| BR-3 | Invalid protocol: no deficit inference; correct and re-preregister. |
| BR-4 | Crossing not reproduced: no deficit claim, no mechanism. |
| BR-5 | Ambiguous class: no mechanism selection. |
| BR-6 | Deficit exists but no mapping: no listed mechanism justified. |
| BR-7 | Insufficient observability: observability work only; no mechanism. |
| BR-8 | One smallest mechanism may become eligible for **later evaluation**; adoption remains false and separately authorized. |
| BR-9 | Preconditions unmet: no measurement and no conclusion. |

Only BR-1 is the affirmative clean-negative result. BR-2 through BR-7/BR-9 also justify no mechanism, but
must not be misreported as evidence that the simple baseline passed.

## 8. Static real-protocol gaps / handoff requirements

### G2-R1 — Real precondition semantics

Before a scored real run, P1/P2/P4/P6/P7/P8 require semantic verification, not merely non-empty fields,
defaults or booleans. Current synthetic `check_preconditions()` is not sufficient as the sole real
admission gate. In addition, P1/P2 are reversed relative to the approved design and the P6 boolean is not
itself freeze-digest-bound. These are static contract-integrity findings to carry into cold review; they are
not repaired under exhausted Gate-2 implementation authority.

### G2-R2 — Schema carrier versus semantic validation

Current preregistration/measurement/disposition JSON schemas intentionally allow open nested objects. They
validate envelope shape but not the full I1-I10 semantics. A future real-run verifier must bind the exact
semantic checks independently.

### G2-R3 — Mechanism traceability

The core C1-C7 decision mapping directly maps only scheduler, persistence, lease, retry-backoff and queue.
Cache, vector persistence, Drive materialization and proxy lifecycle are represented through T2/T7/T8/T9
experiment closure. A real preregistration must explicitly state how experiment results enter S7/S8 so
those mechanisms cannot be selected by an implicit or post-hoc bridge.

### G2-R4 — Synthetic bounds are not real bounds

`config/gate2/default.json` is explicitly `synthetic_only: true`; its numeric bounds are labelled
`SYNTHETIC_PROTOCOL_TEST`. They cannot be copied into a real protocol. Real experiment-local bounds remain
`NOT_OBSERVED` until frozen before execution.

### G2-R5 — Historical certification is environment-bound

The 233-test certificate belongs to the certified candidate and its recorded environment. This lane does
not upgrade it to current main, macOS real workload, or archive-scale evidence.

## 9. Audit disposition

- Real reliability deficit: `NOT_OBSERVED`.
- Ordinary workload cost: `NOT_OBSERVED` for a real Gate-2 workload.
- Synthetic-only behavior: certified at M3 on the historical candidate; not generalized.
- New infrastructure justified: `NONE`.
- New Gate-2 code authorized by this audit: `NO`.
- Required next code change: `NOT YET AUTHORIZED`; first freeze dependencies/workload/protocol, then
  decide whether real-admission verifier hardening is required.
