# ADR-0002 Amendment Assessment

**Disposition:** `PROPOSED_FOR_OWNER_REVIEW — NOT APPROVED — NOT ACTIVE`
**Authority base:** `origin/main@bf605b9b9008c634607cedf2e42d7fb8f54aa9d1`
**Design source:** PR #73 reviewed candidate `3bc5ae79eada6c29cfbe44c26635c297d95110b4`; published PR #73 head `177d97d78fc416ce9e62ea493a3100ec44219459`
**Current blocked entry decision:** PR #72 `TASK1_MODEL_FREE_ENTRY_BLOCKED`, head `55e626a6ec01e3500ca0b3249cbd3c4f849157e9`

## Need for an ADR-level amendment

ADR-0002 commits the post-completion sequence beginning with V1 Base, followed by V2 Base and V2 So400m, then a separately authorized three-way benchmark. Its Activation Trigger says that work in the ADR begins after the current SigLIP1 Base pipeline reaches verified completion. The original PR #73 design identified the ambiguity but left open whether the model-free Task 1 profile contract was outside that migration sequence.

The owner has now clarified that Task 1 is V2-related software implementation. It must not be treated as documentation-only or categorically outside migration because it loads no real model. This requires an explicit ADR amendment. The proposed append-only text therefore identifies Gate A as a narrow, post-V1 preparatory implementation exception within the V2 migration program, and Gate B as the existing full migration/runtime sequence.

## What the amendment proposes

- Gate A may cover only the accepted plan's Task 1, “Closed, validated three-profile semantic-space contract,” after verified V1 completion and preservation.
- A blocked full-migration receipt may coexist with consideration of Gate A only after exact owner acceptance and canonical adoption of the ADR and coordinated subordinate changes, a fresh exact-main scoped Task 1 readiness decision, independent acceptance of that decision, and one separate exact-scope owner execution authorization.
- The authorization must bind the readiness decision and accepted-plan provenance, exact allowed files and operations, execution method, branch/base SHA, and expiry/supersession rules. It is the sole execution-start authority; the proposal adds no duplicate task-start approval.
- Task 0's full-migration result, historical receipt, the 56 predicate meanings, 13 refresh steps, and all runtime/model/media/provider/benchmark/Gate boundaries remain intact.

## Limits and owner decisions outstanding

This proposal does not approve its own text, make the subordinate amendments current authority, activate Gate A, decide the future Task 1 readiness result, or authorize Task 1 execution. Before Gate A can be effective, the owner must accept the exact final ADR and coordinated contract candidate at its frozen SHA/tree and canonically adopt all normative changes. A future owner must separately issue the bound Task 1 execution authorization after independent acceptance of a fresh scoped-readiness decision.

The amendment preserves the strategic model sequence, V1 reproducibility, semantic-space separation, source-native PTS/timebase rules, source immutability, provenance, evidence classes, and all historical ADR decisions. It does not authorize Task 2+, environment changes, model or processor identity/acquisition/load, inference/MPS, media, provider/cloud/egress, benchmark, full-archive indexing, Gate promotion, or production integration.
