# VERIFY feature review and bounded repair

- Review lane: `VERIFY-FEATURE-REVIEW-01`; model `gpt-6-luna`, reasoning `medium`.
- Review base/candidate: `85f5eff982abffba30eddca79697eaaab8c13142` → `2cdab25db229dbdfd43779665da7129ce665534a`.
- Review was read-only and bound to that exact pre-repair candidate.
- Finding: evaluation derived its query-macro denominator only from emitted rankings. A query absent from both arms disappeared from the denominator, which could inflate the metric and reverse a threshold decision. Assessment: `NOT READY`; severity `Important`.
- Repair followed receiving-code-review and TDD. First added `test_query_absent_from_both_arm_rankings_remains_in_macro_denominator`, declaring q3 in the frozen query universe. RED against the review candidate failed with q1/q2-only scores `{arm-a: 0.5, arm-b: 1.0}` rather than expected q1/q2/q3 scores `{arm-a: 1/3, arm-b: 2/3}`.
- The evaluation API now requires explicit `query_ids` from the frozen comparison set, validates uniqueness and that observed ranking/judgment IDs stay within that set, includes absent queries as misses, and reports them as per-arm `OMITTED` coverage counts.
- GREEN: focused D03 ranking/evaluation plus Gate-1 contract/schema tests — 52 passed. `git diff --check` passed.
- Shared types/schemas unchanged. No authority, contract, provider, cloud, model, media, or canonical-main changes.
