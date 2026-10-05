# H3-A06 Feature Review

- Goal / lane: `H3-A06` / `VERIFY-FEATURE-REVIEW`
- Requested model / reasoning: `gpt-6-luna` / `medium`
- Review base: `805dfc07c5813a44d2ae211622f59edc3bf3f704`
- Frozen candidate head: `1d53b3ece46c93bb02dac64298087b55febd30cb`
- Reviewed range: `805dfc07c5813a44d2ae211622f59edc3bf3f704..1d53b3ece46c93bb02dac64298087b55febd30cb`

## Summary

The candidate stays within the test/support-first scope: it changes no product source, adds the named adversarial cases for reconstructed handoffs, cross-context mixing, and compatibility-slot poisoning, and adds the exact downstream inventory declarations and assertions. The new Task 9 tests preserve a successful original seal after refusals and compare poisoned-slot output with independently assembled expected identity bytes. Task 10's pinned values agree with the successor-plan blob recorded by the frozen core. No product interface or consumed-contract delta is visible in this range.

**Assessment: Ready to merge — With fixes.** Resolve the two Important issues below before accepting the H3 completion claim. No Critical issues found.

## Important issues

1. **The required cross-invocation falsifier is not established.**
   `.orchestration/remaining-work/runs/H3-A06/lanes/task9.json` records `other_n4a_invocation` as `UNREACHABLE_BY_VALID_FIXTURE`, and explains why `_direct_n4a_handoff` cannot produce two independently valid public-invocation lineages. This is a sound reason not to fabricate a fixture, but the frozen core and successor plan list `other_n4a_invocation` among Task 9 acceptance falsifiers. The candidate therefore does not prove this acceptance item. Keep it as an explicit open Problem / incomplete acceptance item, or obtain a contract-level disposition that removes or replaces the falsifier; do not report Task 9 fully complete on the current evidence.

2. **Task 9 child handoff is not bound to its exact source commit.**
   `.orchestration/remaining-work/runs/H3-A06/lanes/task9.json` records `BASE_SHA` and branch but contains no `HEAD_SHA` or commit-bound candidate generation. Its `CANDIDATE_GENERATION` value is the label `A06-TASK9-TEST-ONLY`, not a Git object ID. The final combined candidate is bound by the parent request, but the child handoff itself cannot be independently checked against its claimed changed paths and test evidence. Add the exact Task 9 commit SHA (and, if this handoff is intended to represent the combined candidate, make that identity explicit) before treating the handoff as a durable completion receipt.

## Critical issues

None found.

## Minor issues

None found.

## Strengths

- Exact review range is based on the assigned SHA and candidate head; the candidate head is the current review-lane HEAD.
- The diff adds only two tests/support files plus their handoffs. There are no `src/` changes or product-contract deltas.
- The reconstructed-equal and cross-context refusal tests explicitly preserve and then successfully seal the valid original handoff.
- The slot-poisoning test verifies the committed identity bytes against both a separately constructed synthetic source vector and the registered measured primitive.
- Task 10 pins the transient-app subject, P19/P20 and digest-only keys, the eight unique S9 path/field pairs, and empty Task 15 behavior/authority deltas. These declarations agree with the frozen successor-plan blob `5770a349b2b052e201d9c49b78092cb41bb38d39`.

## Recommendations

- Preserve the cross-invocation limitation as an explicit tracked Problem and route a contract decision or a genuinely valid fixture design before claiming full Task 9 acceptance.
- Add the exact Task 9 child commit SHA to its handoff and verify it against `BASE_SHA` and `CHANGED_PATHS`.
- After those receipt/acceptance updates, the parent can decide whether this candidate generation satisfies the H3 gate without changing product scope.

## Declined to judge

- Runtime behavior of downstream Tasks 10–16 beyond the named interface/inventory facts: this candidate adds static compatibility assertions and does not change or execute those product paths.
- A valid two-public-invocation cross-context fixture: the handoff documents why the available private fixture helper cannot establish the required independent lineage, and inventing one would be misleading.

## Verification performed

- Read the full base-to-head diff and confirmed the changed path list.
- Read frozen H3-A06 core and atlas contract, both child handoffs, and the successor plan/spec by the exact Git blob fingerprints in the frozen core. The two successor plan/spec files are absent as worktree paths, but their recorded blob objects are available and were inspected directly.
- Did not run tests; source and handoff inspection sufficed for these findings.
