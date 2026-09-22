# Gate-0 Revision-8 — Post-Slice-2 Orchestration Analysis

Date: 2026-09-22

## Verified starting point

- Revision-8 author branch: `chatgpt/gate0-evidence-dag-spec-revision8-v1@d0ab50225db71d72774d6e0647c3b003dd362e43`
- Current Revision-8 draft spec blob: `c46d9f8db52282aae166efbe82bfd79a093dd5bb`
- Slice-2 correction head: `b3afb20c7cebd48b2dab9eab7211b614ce11eaf0`
- Gate-0 controller: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`
- Implementation plan unchanged at controller-base blob `827ad4e19f56812562dc93376a36f33204800a8d`
- Revision 8 remains unfrozen, uncertified, and implementation remains unauthorized.

## Brainstorming: task-size/orchestration options

### Option M1 — continue micro-slices
Finish Slice 3, then separate cross-slice lint, then separate freeze. Lowest timeout risk, but high coordination overhead and more opportunities for stale handoff context.

### Option M2 — medium bounded author goal
Combine:
1. Slice-3 semantic edits;
2. directly dependent cross-reference/count repair;
3. full static cross-slice consistency pass;
4. author-side verification;
5. immutable candidate freeze;
then stop at `READY_FOR_INDEPENDENT_REV8_REVIEW`.

This preserves one-writer ownership while reducing handoff overhead. It is larger than prior slices but still bounded to one spec-author goal and does not include independent review or plan modification.

### Option M3 — monolithic completion
Combine remaining spec edit, certification, remediation, plan rewrite, and owner approval preparation in one goal. Rejected: too large, breaks independent-review separation, and increases timeout/stale-base risk.

**Recommended:** M2.

## Parallel-review topology after candidate freeze

Do not run independent reviews against a moving draft. Freeze the author candidate first, then launch fresh read-only ChatGPT lanes from the same immutable SHA/blob.

Recommended independent lanes:

- **R8-R1 Authority / safety / provenance**
  Review successor-ruling chain, non-authorization boundaries, owner-approval provenance, runtime-policy separation, no hidden implementation/build-sign authorization.

- **R8-R2 Evidence-DAG / predicate / Tier-1 semantics**
  Review S9 N4a primitive, P3a/P3b/P4 evidence-source semantics, row 2/4 phase split, row 19 aggregation, later repository-only re-verification, non-self-reference.

- **R8-R3 Mechanical closure / schemas / counts / references**
  Re-derive node/edge/rank/count/table echoes, closed S9 schema, P19/P20 classification, V-check coverage, field-consumer closure, cross-reference integrity.

- **R8-R4 Adversarial privacy / retention / falsification**
  Attempt to falsify producer-selection exclusion, TOCTOU closure, privacy minimization, Mode-A/Mode-B separation, scratch exclusion, complete-app prohibition, S11 non-self-evidence rule.

The four lanes are genuinely independent enough to run in parallel because they are read-only and share one frozen subject. They should not modify the spec. Each writes only its own review memo on an isolated review branch.

## Six-Cycle analysis

### Cycle 1 — Factual
Verified current state: Slice 1 and Slice 2 passed their bounded author checks. Remaining substantive author edit is the predicate/Tier-1/verification surface plus whole-spec consistency/freeze. No implementation-plan or runtime authority exists.

### Cycle 2 — Consistency
The highest coupling is now between:
- P3a/P3b/P4 evidence sourcing;
- Tier-1 rows 2 and 4 phase semantics;
- row 19 aggregation;
- V-10/V-12/V-18/V-19/V-21 and any directly dependent prose.
These should be edited by one writer in one coherent goal, not by parallel editors.

### Cycle 3 — Contract
Owner authorization permits the Revision-7 successor specification revision for B+D1. It does not permit:
- implementation;
- implementation-plan modification before the successor spec is independently reviewed and owner-approved;
- build/sign;
- live Stage-B;
- runtime policy;
- Gate promotion.
Review lanes must remain read-only over the frozen candidate.

### Cycle 4 — Experimental validity
No runtime evidence can be manufactured during spec work. In particular:
- B1-positive N5/row-21 behavior remains future runtime subject / NOT_OBSERVED;
- later repository-only verification may recompute against retained N4a commitments but does not physically re-observe the historical event;
- no static review may be described as Mac/runtime proof.

### Cycle 5 — Provenance / safety
Use:
- one exclusive spec writer branch;
- immutable candidate commit/blob;
- separate review branches;
- exact reviewer subject SHA/blob in every memo;
- no main mutation;
- no protected media/provider/network/runtime action;
- no historical-evidence rewriting;
- no personal signing identity or local-path leakage.

### Cycle 6 — Handoff / convergence
Recommended convergence path:
1. medium bounded author goal (Slice 3 + cross-slice lint + freeze);
2. four parallel independent reviews;
3. coordinator adjudication into one finding register;
4. if blockers: one bounded remediation generation on author branch;
5. targeted re-review only of affected findings;
6. after independent closure: owner approval of exact frozen Revision-8 candidate;
7. only then revise the implementation plan against the approved successor spec;
8. implementation remains separately owner-gated.

## Timeout policy

Longer goals are acceptable if they remain one ownership domain and have durable checkpoints. A task should checkpoint/commit after each internal milestone so a timeout is resumable. Do not combine authoring and independent certification in the same session.

Recommended next author goal size: **medium-long** — approximately Slice 3 + static consistency + candidate freeze, but no independent review.
