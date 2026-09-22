# Gate-1 Evidence Templates

These templates are intentionally unexecuted. `NOT_OBSERVED` is preserved wherever a real measurement/result does not exist.

## Real comparison preregistration

```yaml
comparison_id: NOT_OBSERVED
execution_mode: REAL
question: NOT_OBSERVED
estimand: NOT_OBSERVED
changed_axis: NOT_OBSERVED
pinned_controls: NOT_OBSERVED
authority:
  gate0_terminal_result_receipt_sha: NOT_OBSERVED
  gate0_acceptance_ref: NOT_OBSERVED
  owner_approval_ref: NOT_OBSERVED
arms:
  arm_a:
    role: CONTROL_OR_BASELINE
    exact_identity: NOT_OBSERVED
    operation: NOT_OBSERVED
    representation_space: NOT_OBSERVED
    config_digest: NOT_OBSERVED
    policy_decision_ref: NOT_OBSERVED
  arm_b:
    role: CHANGED_AXIS_CANDIDATE
    exact_identity: NOT_OBSERVED
    operation: NOT_OBSERVED
    representation_space: NOT_OBSERVED
    config_digest: NOT_OBSERVED
    policy_decision_ref: NOT_OBSERVED
data:
  corpus_authority: NOT_OBSERVED
  development_partition_digest: NOT_OBSERVED
  evaluation_partition_digest: NOT_OBSERVED
  query_set_digest: NOT_OBSERVED
  judgment_protocol_digest: NOT_OBSERVED
  reviewer_1: NOT_OBSERVED
  reviewer_2: NOT_OBSERVED
  adjudication_version: NOT_OBSERVED
metric:
  primary_metric_id: NOT_OBSERVED
  estimand_formula: NOT_OBSERVED
  denominator_rule: NOT_OBSERVED
  decision_rule: NOT_OBSERVED
  tie_rule: NOT_OBSERVED
  uncertainty_method: NOT_OBSERVED
  minimum_coverage_rule: NOT_OBSERVED
  secondary_diagnostics: NOT_OBSERVED
execution:
  retry_rule: NOT_OBSERVED
  stop_rule: NOT_OBSERVED
  resource_budget: NOT_OBSERVED
  retention_rebuildability_rule: NOT_OBSERVED
status: NOT_RUN
```

## Real result envelope

```yaml
comparison_id: NOT_OBSERVED
run_id: NOT_OBSERVED
attempt_id: NOT_OBSERVED
environment: NOT_OBSERVED
gate0_terminal_result_receipt_sha: NOT_OBSERVED
validity: NOT_OBSERVED
benchmark_status: NOT_RUN
primary_metric_id: NOT_OBSERVED
arm_values:
  arm_a: NOT_OBSERVED
  arm_b: NOT_OBSERVED
primary_effect: NOT_OBSERVED
uncertainty: NOT_OBSERVED
coverage:
  preregistered_units: NOT_OBSERVED
  arm_a_selected: NOT_OBSERVED
  arm_a_failed_or_omitted: NOT_OBSERVED
  arm_b_selected: NOT_OBSERVED
  arm_b_failed_or_omitted: NOT_OBSERVED
failure_class: NOT_OBSERVED
resource_observations: NOT_OBSERVED
conclusion: NO_REAL_BENCHMARK_EXECUTED
winner: NOT_OBSERVED
gate_promotion: false
```

## Negative/failure record

```yaml
record_id: NOT_OBSERVED
comparison_id: NOT_OBSERVED
run_id: NOT_OBSERVED
attempt_id: NOT_OBSERVED
event_class: NOT_OBSERVED
# INVALID_PROTOCOL | AUTHORIZATION_FAILURE | QUALITY |
# RESOURCE_OPERABILITY | PARTIAL_COVERAGE |
# TECHNICAL_EXECUTION_FAILURE | INSUFFICIENT_EVIDENCE
affected_refs: NOT_OBSERVED
reason: NOT_OBSERVED
retry_permitted_by_frozen_rule: NOT_OBSERVED
config_changed_after_failure: false
retained_artifact_refs: NOT_OBSERVED
state: NOT_OBSERVED
evidence_class: null
# When populated, evidence_class must be one of:
# MEASURED | MATCHED | VISUALLY_OBSERVED | AUDIO_OBSERVED | EDITORIAL_INFERENCE
```

## Assertion-level evidence record

```yaml
assertion_id: NOT_OBSERVED
assertion: NOT_OBSERVED
state: NOT_OBSERVED
evidence_class: null
# When populated, evidence_class must be one of:
# MEASURED | MATCHED | VISUALLY_OBSERVED | AUDIO_OBSERVED | EDITORIAL_INFERENCE
environment: NOT_OBSERVED
source_ref: NOT_OBSERVED
exact_identity_or_digest: NOT_OBSERVED
limitations: NOT_OBSERVED
```

`NOT_OBSERVED` remains an availability/state marker, not an evidence class. An unobserved assertion/failure record therefore carries `state: NOT_OBSERVED` and an unset/null evidence class; no sixth evidence class is introduced.

## Candidate comparison matrix

| Field | Arm A | Arm B | Contract |
| --- | --- | --- | --- |
| role | control/baseline | changed-axis candidate | descriptive only |
| exact identity | NOT_OBSERVED | NOT_OBSERVED | must freeze |
| operation | NOT_OBSERVED | NOT_OBSERVED | ordinarily same first |
| changed axis | n/a | NOT_OBSERVED | exactly one material axis |
| input/corpus/query | NOT_OBSERVED | NOT_OBSERVED | pinned |
| sampling/window | NOT_OBSERVED | NOT_OBSERVED | pinned unless treatment |
| representation space | NOT_OBSERVED | NOT_OBSERVED | canonical compatibility |
| metric/normalization | NOT_OBSERVED | NOT_OBSERVED | pinned |
| runtime/backend | NOT_OBSERVED | NOT_OBSERVED | no substitution |
| retry/budget | NOT_OBSERVED | NOT_OBSERVED | symmetric unless treatment |
| policy eligibility | NOT_OBSERVED | NOT_OBSERVED | effective ALLOW |
| failures/omissions | NOT_OBSERVED | NOT_OBSERVED | retained |
| score/effect | NOT_OBSERVED | NOT_OBSERVED | no fabricated values |
| conclusion | NOT_OBSERVED | NOT_OBSERVED | valid execution only |

## Evidence chain

```text
accepted Gate-0 terminal validity-bearing result/receipt SHA
  -> owner-approved Gate-1 preregistration
  -> frozen arm/corpus/query/judgment/metric/policy identities
  -> arm execution without label access
  -> immutable outputs + failure/coverage records
  -> judgments/evaluation stage
  -> deterministic report/verifier
  -> comparison-specific conclusion
  -> human decision on broader study
```

No step automatically authorizes Gate promotion, provider/model changes, production use, or archive expansion.
