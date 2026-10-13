# Independent exact-candidate review 001 — REVISE

**Disposition:** `REVISE — FRESH_EXACT_CANDIDATE_REVIEW_REQUIRED`
**Reviewed commit:** `9ef594cc454d626597b542c63ae4c3f620c583c0`
**Reviewed tree:** `b14b591cfcea1ac5623fe064f830d37b8eeaf07b`
**Run:** `vipv2-native-exception-coordinated-amendment-20261013`

## Finding

The candidate removed a required future-entry conjunct from the per-task wording. Both Task 4 and Task 5, in their plan rows and corresponding ADR-0002 / migration 00 / launch-packet 24 / handoff 25 wording, must explicitly require:

`EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION)`

That conjunct is in addition to each task's existing interface prerequisites. Gate B can satisfy the applicable gate condition but does not replace the separate exact per-task grant. The full eight-document normative set must be checked for cross-file gaps.

## Bounded repair recorded

The repair adds the exact conjunct separately for Task 4 and Task 5 across all eight authorized normative documents, including each Task 4/Task 5 plan row. It retains the dormant proposal status and does not create READY status, source grants, dispatch, or implementation authority. All existing task interface prerequisites and runtime, model, media, provider, Gate, and later-task restrictions remain in place.

This receipt records the first REVISE only. A fresh independent review of the repaired exact commit and tree is required before publication.
