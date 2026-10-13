# Static verification receipt

**State:** `ACCEPT_WITH_LIMITS — NORMATIVE_DUAL_BASE_CLAUSES_ACCEPTED; RECEIPT_COUNT_CORRECTED`
**Candidate base:** `49da45ed22eaa9e033b28a1882f3bf111a4576e0`
**Branch:** `docs/vipv2-post77-native-exception-proposal-20261013`

## Checks

- `git diff --check` — passed with no output.
- Static text audit — passed for all eight authorized normative documents: each proposed native exception remains `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`, contains the frozen Task 4 interface blob and documentary-only `ACCEPT_WITH_LIMITS` limitation, records Task 2/3 `NOT_ESTABLISHED`, distinguishes Task 5 final VERIFY source acceptance, and preserves `NO_GO_BLOCKED`.
- Task 0 predicate matrix — unchanged from base (`git diff --quiet` for `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/task0-gate-matrix.json`).
- Refresh protocol — all 13 numbered step headings remain present and in order.
- Candidate `3ba7f64c9c68e94acb73daab530c96544b394cea` changed the eight authorized normative documents and four receipts relative to the original task base. The receipt-only closure in this follow-up adds a fifth run-directory receipt; no other path changes are authorized.

## Review-driven repair

Independent review 001 returned `REVISE` on commit `9ef594cc454d626597b542c63ae4c3f620c583c0`, tree `b14b591cfcea1ac5623fe064f830d37b8eeaf07b`, because the explicit per-task Gate B-or-adopted-exception conjunct had been dropped. The repair restores `EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION)` separately for Task 4 and Task 5 in all eight documents and in both plan rows. Gate B remains unable to replace the grant. The exact repair is recorded in `independent-review-revise-001.md`; a fresh exact-candidate review remains required.

Independent review 002 returned `ACCEPT — NO_FINDINGS` for commit `920a66e0e1948dff50349afd6077dc9eb277d43c`, tree `4de7971b41dd674a8696e5f1746159e1ad70f89c`, against base `49da45ed22eaa9e033b28a1882f3bf111a4576e0`. The reviewer was the fresh-context Code Reviewer task `/root/native_exception_candidate_review_final`; this was a subagent review and no native Codex thread ID is claimed. This acceptance predates the dual-base-binding edits and is not the review described below.

At that checkpoint, independent review of the then-current candidate was still required; review 003 below records the subsequent disposition for the later normative candidate. No tests, product/runtime commands, environment changes, model/media/provider/device operations, or workspace verifier were run. No scoped secret scan had been run at that earlier checkpoint. No push, PR, or merge was performed.

## Dual-base clarification repair verification

The prior `ACCEPT — NO_FINDINGS` is recorded in `independent-review-accept-001.md` and applies only to commit `920a66e0e1948dff50349afd6077dc9eb277d43c` / tree `4de7971b41dd674a8696e5f1746159e1ad70f89c`. Subsequent review 003 returned `ACCEPT_WITH_LIMITS` for the exact dual-base normative candidate recorded in `independent-review-accept-with-limits-002.md`. Its sole finding concerned this receipt's count of run-directory receipts; the eight normative clauses were accepted. This correction changes only run evidence and leaves the accepted normative content unchanged. The receipt-only finding is closed; no further normative review is pending.

On candidate `3ba7f64c9c68e94acb73daab530c96544b394cea` / tree `535d4a15500a7d783a9e9202024a8a6f86fe9b21`, `git diff --check` passed. Static checks passed across all eight normative documents and the Task 5 plan row for both routes, dual-base bindings, final-source VERIFY, stale-descendant stop/rebind/review, proposal/no-go states, and Task 2/3 `NOT_ESTABLISHED`. The Task 0 matrix remained unchanged and refresh Steps 1–13 remained ordered. Gitleaks 8.30.1 scanned all ten changed candidate paths plus the existing proposal and REVISE receipts; no leaks were found. Independent review 003 returned `ACCEPT_WITH_LIMITS`, accepting the normative dual-base clauses. Its only finding was the receipt inventory count; this follow-up corrects that count and records the disposition. No normative review remains pending, and no tests or workspace verifier were run.

## Receipt-count closure

This follow-up changes only `static-verification-receipt.md` and adds `independent-review-accept-with-limits-002.md`; no normative document changed. `git diff --check` passed, and Gitleaks 8.30.1 found no leaks in either receipt. No tests or workspace verifier were run. The exact reviewed normative candidate and review identities remain recorded above; the sole count finding is closed.
