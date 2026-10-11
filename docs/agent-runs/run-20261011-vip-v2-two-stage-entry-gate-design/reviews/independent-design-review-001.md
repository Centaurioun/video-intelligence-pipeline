# Independent design review — VIP V2 two-stage entry gate

**Disposition:** `PASS`
**Review lane:** `independent-design-review-001`
**Exact candidate reviewed:** `3bc5ae79eada6c29cfbe44c26635c297d95110b4`
**Exact candidate base:** `bf605b9b9008c634607cedf2e42d7fb8f54aa9d1`
**Scope:** read-only design review of the frozen candidate; this disposition is not execution approval, amendment adoption, or activation of Gate A.

## Summary

The design is suitable to return to the owner for review. It consistently presents Gate A as inactive and conditional, keeps the full Task 0/Gate B decision separate, preserves the blocked PR #72 outcome, and does not claim authority to resolve the ADR-0002 interpretation. I found no blocking defect in the proposed contract. The ADR interpretation is a required owner decision before any subordinate amendments can be relied upon; this candidate correctly leaves that decision open.

## Review findings

- **Authority hierarchy and ADR-0002:** The design treats ADR-0002 as higher authority and makes its activation language an explicit owner decision. The proposed redlines do not purport to amend the ADR. The owner must expressly determine whether this model-free Task 1 is preparatory work after V1 completion or constitutes beginning the ADR's V2 migration sequence. If the latter, an ADR-level decision/amendment is required first. See design §§2, 4, 9 and redlines §§1, 5, “Atomicity and acceptance.”
- **No override of blocked Task 0:** The candidate preserves Task 0 `NO_GO_BLOCKED`, V2 Bootstrap `BLOCKED`, H3-C05 `UPHOLD_UNAUTHORIZED`, F07 `PASS_CURRENT_RUNTIME_RECEIPT_ONLY`, and tokenizer semantics `NOT_OBSERVED`; it says the PR #72 decision remains `TASK1_MODEL_FREE_ENTRY_BLOCKED`. The new entry decision is distinct and cannot change the full-migration result. See design §§1, 3, 5–6; redlines §§2, 4–5.
- **Gate separation and operations:** Gate A is limited to accepted-plan Task 1 files and operations. Gate B retains Task 0 and applicable runtime, model, media, indexing, benchmark, promotion, and production boundaries. The proposal expressly says Task 1 is software implementation and prohibits source edits/tests until the applicable amendment, reviewed decision, owner authorization, and task-start authorization are in force. See design §§3, 6, 8; redlines §§1, 3, 5.
- **Model/media authorization:** Synthetic identities and model-free profile tests are distinguished from real checkpoint/processor acquisition or load, inference/MPS, archive/video access, provider/cloud/egress, and benchmark activity. Those operations remain outside Gate A and require their existing separate authority. No disguised runtime authorization found.
- **Checklist and protocol preservation:** The JSON enumerates 56 unique predicates (A01–G05) and all 13 protocol steps; the redlines explicitly preserve their meanings and dispositions and retain the blocked historical receipt. The proposed decision assesses A–D and requires explicit E–G applicability/deferred boundaries rather than treating blocked runtime predicates as passed.
- **Fail-closed and freshness:** All ten requested acceptance cases are present. Missing authorization/identity, attempted model or media access, Task 2+, shared-contract changes, stale or superseded evidence, incomplete completion evidence, and Gate B requests while Task 0 is blocked all stop or resolve to blocked. Exact-main/relevant-blob binding, expiry/supersession, scope stop rules, independent review, and separate owner execution authorization are specified.
- **Minimality and sufficiency:** The proposed amendment set is limited to the four named subordinate migration surfaces and the accepted implementation plan. The contract adds a separate decision envelope without modifying the 56 predicates, replacing Task 0 H, or rewriting the 13-step receipt. The JSON schema records candidate/source provenance, allowed paths/operations, decision/reviewer/authorization fields, stale conditions, and outcomes. This is sufficient as a design proposal for owner review; it does not become sufficient authority until atomically adopted and the required owner decisions/authorizations are recorded.

## Checks performed

- Confirmed `HEAD` is the frozen candidate SHA and inspected the candidate's design, conflict map, proposed redlines, report, and decision JSON.
- Compared the proposal against base `AGENTS.md`, `docs/INDEX.md`, ADR-0002, the accepted migration plan, and the relevant migration authority surfaces (`00`, `01`, `11`, `19`, `24`, `26`); checked the candidate's recorded PR #70/#71 adoption and PR #72 decision/review evidence.
- Parsed `gate-decision-contract.json`: valid JSON; 56 distinct predicate IDs, 13 protocol steps, and 10 acceptance cases.
- Ran `git diff --check` against the exact candidate base; no whitespace errors.
- No tests, source/runtime checks, model operations, media operations, or external service actions were run.

## ADR-level authority assessment

An ADR-level owner decision is mandatory to resolve the interpretation; an ADR amendment is mandatory only if the owner determines that Task 1 would begin the sequence fixed by ADR-0002. If the owner expressly records that this narrowly scoped work is subordinate preparation after the verified V1 completion boundary and does not commence that sequence, the proposed subordinate amendments may proceed subject to the remaining review and authorization gates. This review does not make that owner determination.

## Limits

This memo assesses the design candidate and its SHA-bound local evidence. It does not approve the proposal, adopt any redline, authorize an implementation plan or Task 1 code/tests, grant model/media/runtime permission, or establish that Gate A is active. No code or test implementation occurred in this review lane.
