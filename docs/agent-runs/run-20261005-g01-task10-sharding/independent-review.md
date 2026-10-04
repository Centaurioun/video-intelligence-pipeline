# Independent Exact-Candidate Review Lane — G-E

**State:** `PLANNED_NOT_EXECUTED`
**Task10 execution:** not performed. No implementation candidate is frozen for this planning task, so no exact-candidate review has been conducted.

## Review contract

The separately authorized Task10 run assigns G-E to an independent reviewer who did not author the implementation candidate. G-E reads, but does not modify, the approved G01 implementation plan and the complete candidate diff from the authorized base to the exact candidate commit/tree recorded in `exact-candidate-binding.json`.

The review receipt must repeat the Task10 `run_id`, authorized base SHA, candidate SHA, and candidate tree SHA. The reviewer verifies those values against the common frozen binding before opening the diff. If any identity differs, the review is invalid and G-E must stop.

The reviewer checks:

1. The candidate stays within the approved Milestones A–F implementation scope and preserves all boundaries recorded by the plan.
2. Handoff and selection logic bind immutable candidate SHA/tree/base, complete per-root history/checkpoints, exactly six explicit selections, and supersession without mutable “latest” substitution.
3. Task8/G02 preflight rechecks target movement and post-selection supersession and refuses before mutation without replacing the selected evidence.
4. `convergence-matrix.v1`, generic terminal receipts, Atlas schemas/data, Frozen Cores, product roots, and nonexistent root evidence are not changed or fabricated.
5. Candidate tests and schemas match the plan's required closed contracts and fail-closed cases.

## Required review output

G-E returns one immutable review receipt containing:

- exact run/base/candidate/tree identities;
- reviewed path inventory and its digest;
- commands or inspection entrypoints used and their outcomes;
- findings, each with severity, path/line, concrete scenario, and required disposition;
- `APPROVE` or `NEEDS_CHANGES` disposition;
- reviewer identity and model/reasoning provenance required by the Task10 authority.

`APPROVE` is necessary for Task10 aggregation but does not authorize integration. `NEEDS_CHANGES` fails the current Task10 generation; after separately authorized repair creates a new candidate, all five lanes rerun on that new exact SHA/tree. A review of a prior SHA/tree cannot be carried forward.

This file defines the future review lane only. It is not a completed review, certification, or approval of an implementation candidate.
