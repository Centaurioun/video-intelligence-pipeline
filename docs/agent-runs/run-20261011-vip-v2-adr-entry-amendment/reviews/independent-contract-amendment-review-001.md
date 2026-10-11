# Independent Review — ADR-0002 Two-Stage Entry Amendment

**Run/lane:** `run-20261011-vip-v2-adr-entry-amendment` / `independent-authority-review-001`
**Disposition:** `CHANGES_REQUIRED`
**Frozen candidate:** commit `a0a1a470275225a522a02a1fb5e0eedae5b82136`, tree `95b67c815a5e7eb1c78ab82adcef707e351dce30`
**Exact base:** `bf605b9b9008c634607cedf2e42d7fb8f54aa9d1`
**Review checkout:** `review/vip-v2-adr-two-stage-entry-20261011-001`
**Review type:** documentary authority/design review; not authorization or adoption.

## Scope and evidence

Verified the review checkout HEAD and tree against the frozen candidate before review. Read repository `AGENTS.md`, `docs/INDEX.md`, ADR-0002, the accepted implementation plan and the requested migration package surfaces (`00`, `01`, `11`, `19`, `24`, `25`, `26`). Also inspected the current Task 0 overlay and remaining-gates record, the Task 0 gate matrix, the blocked refresh receipt at commit `229d08f564fb8c21a7a119fc900eaac82cb64cd0`, and the PR #72 readiness decision/review at commit `55e626a6ec01e3500ca0b3249cbd3c4f849157e9`. PR #73 design/review artifacts were treated as historical context only, not proof of this candidate.

No tests or model, runtime, media, provider, or egress operations were run. Static checks confirmed both candidate JSON artifacts parse and `git diff --check` passes. An independent extraction comparison found all 56 A01–G05 predicate lines byte-identical to base and all 13 numbered protocol steps byte-identical to base. Candidate HEAD/tree remained unchanged during review; the only working-tree addition is this memo.

## Findings

### F1 — Gate A does not explicitly retain the A–D PASS entry condition

**Severity:** Blocking contract ambiguity.

Unchanged `25_FUTURE_CHATGPT_ORCHESTRATOR_HANDOFF.md` § First Session Procedure, item 9, says “all required A–D predicates must be PASS before implementation entry.” Checklist H likewise requires all required A–D items to be `PASS`. The candidate Gate A wording in ADR-0002 Amendment 1(C), `01_AUTHORITY_SCOPE_AND_ACTIVATION.md`, protocol 19’s appended exception, launch packet 24, checklist 26’s Gate A section, and the plan requires a fresh A–D evidence assessment/disposition but does not explicitly require every Task 1-required A–D predicate to be freshly evidenced and satisfied under its unchanged meaning. “Disposition” can include a blocked result; the fail-closed clauses do not resolve how an otherwise accepted Gate A decision relates to handoff 25’s express PASS condition.

The existing overlay’s A–D statuses are scoped evidence for a candidate Task 1 assessment, not a substitute for future fresh exact-main evidence and do not promote statuses. `PASS` in handoff 25/checklist H is the literal checklist status; qualified historical overlay labels such as `PASS_WITH_LIMITS` or `PASS_PLANNING_ONLY` must not be silently rewritten as `PASS`. A future Task 1 decision must reassess each required A–D predicate under its unchanged meaning, record permitted `NOT_APPLICABLE` only where the predicate allows it (e.g. A03), and block if any required predicate is `FAIL`, `BLOCKED`, unresolved, or only partially/conditionally evidenced. PR #72’s reviewed decision explicitly identified the governing hard-gate conflict and concluded that scoped assessment/independent review did not override entry requirements.

This can be made unambiguous within the candidate’s already changed normative surfaces; handoff 25 need not change if the amendment explicitly repeats its threshold and states that scoped overlay qualifications do not count as literal `PASS`. Handoff 25 then remains compatible and independently imposes the same A–D entry requirement, while H / `GO_FOR_AUTHORIZED_MIGRATION_SCOPE` remains the separate full-migration outcome. Until that correction is included, a future Gate A decision could claim approval with an A–D predicate blocked or qualified but not satisfied and leave the handoff rule unresolved.

**Required correction:** state consistently across ADR, 01, 19, 24, 26, and the plan that every Task 1-required A–D predicate must be freshly evidenced and satisfied under its unchanged meaning; preserve the checklist’s literal `PASS` requirement and allowed `NOT_APPLICABLE` semantics; do not promote or rewrite any qualified overlay status. Any required `FAIL`/`BLOCKED`, unresolved qualification, or incomplete evidence blocks Gate A. Do not modify predicate definitions, the 13 refresh steps, or H / `GO_FOR_AUTHORIZED_MIGRATION_SCOPE`.

## Other acceptance checks

1. **PR #72 ambiguity / Task 1 classification:** The proposed ADR amendment correctly calls Task 1 software implementation associated with the V2 migration program and expressly says model-free/synthetic scope does not make it documentation-only or categorically outside migration.
2. **Subordinate authority and entry rules:** The changed package surfaces generally distinguish Gate A from Gate B, and the unchanged V1→V2 runtime runbook remains scoped to Gate B. Handoff 25 remains a compatible, stricter A–D entry rule that must be made explicit in the amendment as described in F1.
3. **Task 1 boundaries:** The plan and candidate precondition JSON bind Gate A to Task 1’s accepted paths and operations: frozen profile validation, deterministic `SemanticSpace` mapping, synthetic identity fixtures, model-free tests, V1 identity preservation, independent feature review, and bounded verification. They exclude Task 2+, dependency/environment changes, real model/processor identity or acquisition/load, inference/MPS, media, provider/cloud/egress, benchmarks, full-archive indexing, promotion, and production integration. Gate B retains the ordinary full-migration and later-stage gates.
4. **Predicate and protocol preservation:** All 56 predicate lines and all 13 protocol steps compare byte-identically with base. Checklist H and `GO_FOR_AUTHORIZED_MIGRATION_SCOPE` remain separate; the proposed Gate A outcome is appended separately.
5. **Historical evidence:** The candidate changes no historical receipt or PR #72 artifact. The referenced Task 0 receipt remains a complete `BLOCKED` outcome (`migration_code_work_authorized: false`, readiness `NO_GO_BLOCKED`); Task 0 remains `NO_GO_BLOCKED`, V2 Bootstrap `BLOCKED`, H3-C05 `UPHOLD_UNAUTHORIZED`, F07 `PASS_CURRENT_RUNTIME_RECEIPT_ONLY`, and tokenizer semantics `NOT_OBSERVED`. The plan remains planning-only. PR #73 design and review provenance remains historical and is not promoted as current authority.
6. **Activation and authorization binding:** The proposal keeps exact owner acceptance of the final ADR plus coordinated changes, canonical adoption, fresh exact-main scoped readiness, independent acceptance of that exact decision, and one separate owner execution authorization binding plan/decision, exact files/operations, method, branch/base, and expiry/supersession. I found no redundant second execution-start authorization layer. The activation chain remains proposed/inactive and does not itself authorize work.

## Blocker and disposition

F1 is a normative consistency gap in the future Gate A entry contract. The frozen candidate is therefore `CHANGES_REQUIRED`; Gate A remains inactive. This review is not owner acceptance, canonical adoption, a readiness decision, or Task 1 execution authorization.
