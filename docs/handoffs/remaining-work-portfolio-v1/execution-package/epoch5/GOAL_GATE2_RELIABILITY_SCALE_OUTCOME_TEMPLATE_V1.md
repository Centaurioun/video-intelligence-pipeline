# Epoch 5 Template — Gate-2 Representative Reliability / Scale Outcome V1

**Activation:** DORMANT_CONDITIONAL / AUTHORIZATION-GATED

## Hard entry predicates

Require:
- accepted workflow/substrate SHA;
- owner-approved representative workload;
- explicit throughput/latency/restart/recovery/change-detection targets;
- frozen fault matrix;
- exact corpus/source authorization;
- resource policy and execution authority.

Absent any item:

`GATE2_OUTCOME_BLOCKED_WORKLOAD_OR_AUTHORITY`

## Mission

Measure whether the simple accepted workflow misses declared reliability/scale targets.

Do NOT preselect queueing, vector services, ANN, cache, leases, backoff, distributed orchestration, or other mechanisms.

## Sequence

1. freeze workload/targets;
2. run simple baseline;
3. execute frozen fault/restart/change scenarios;
4. recompute results;
5. compare against targets;
6. declare each mechanism family INELIGIBLE or ELIGIBLE_FOR_STUDY based on measured deficit.

Mechanism implementation is a later bounded decision unless current explicit authority says otherwise.

## Required lanes

Flat lanes for:
- workload provenance;
- baseline measurement;
- fault/restart cases;
- resource measurement;
- change detection/recovery;
- evidence bundle;
- independent recomputation;
- mechanism-eligibility challenge.

Heavy workload execution max one.

## Six cycles

1. workload/authority;
2. target/fault completeness;
3. measurement repeatability;
4. recovery/change-detection truth;
5. resource/deficit attribution;
6. independent mechanism-eligibility challenge.

## Terminal

`GATE2_RELIABILITY_SCALE_OUTCOME_RECORDED`

Return measured deficits/targets, uncertainty, failures, and eligible mechanism-study questions. No Gate promotion or infrastructure adoption is automatic.
