# Static verification receipt — Task 4/5 governance candidate

**Status:** `CANDIDATE_STATICALLY_CHECKED — AWAITING_INDEPENDENT_REVIEW_AND_OWNER_ADOPTION`.
**Verification was document/Git-only.** No tests, Python imports, product CLI, model/runtime, device, media, or package operations were run.

## Bound refs observed before author commit

- Governance branch: `docs/vipv2-t45-source-entry-governance-20261013`.
- Candidate parent / branch remote before commit: `bdd63001535e9146a3517f6f6e5c45a2e318b0f0`.
- `origin/main`: `533a5ce5e32fdab926562b2dceed7b929297982c`; ancestor of parent (exit 0).
- Frozen V2 source: `1b55bea06dd580896cab3557ee3eaf47bec959b7`.
- Approved Atlas: `8b015cd7d9f958e57b6876a27c711cde6c20eb5e`.

## Static checks and observed outputs

1. `git diff --check` — exit 0, no output.
2. Changed path inventory from launch parent `bdd63001535e9146a3517f6f6e5c45a2e318b0f0` to candidate — exactly these eight authorized normative modifications and three new author documents (including this receipt): `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`; `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md`; `docs/migrations/siglip2-post-completion/00_README_AND_ENTRYPOINT.md`; `docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md`; `docs/migrations/siglip2-post-completion/19_POST_COMPLETION_REFRESH_PROTOCOL.md`; `docs/migrations/siglip2-post-completion/24_FUTURE_CODEX_LAUNCH_PACKET.md`; `docs/migrations/siglip2-post-completion/25_FUTURE_CHATGPT_ORCHESTRATOR_HANDOFF.md`; `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md`; `docs/agent-runs/run-20261013-vipv2-t45-source-entry-governance/source-to-contract-delta-matrix.md`; `docs/agent-runs/run-20261013-vipv2-t45-source-entry-governance/owner-adoption-and-exact-grants-decision.md`; `docs/agent-runs/run-20261013-vipv2-t45-source-entry-governance/static-verification-receipt.md`. No product source, test, owner grant, launch packet, Task 0 matrix, original receipt, root-state file, or historical review is modified.
3. `jq -r '[.groups[] | .items[]] | length' docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/task0-gate-matrix.json` — 56. Unique IDs — 56. Sorted identities are A01–A10, B01–B05, C01–C11, D01–D07, E01–E10, F01–F08, G01–G05. `migration_task0_decision` — `NO_GO_BLOCKED`. Status histogram: BLOCKED 11; NOT_APPLICABLE 1; PARTIAL 1; PASS 24; PASS_ALLOWLIST 1; PASS_BLOCKED_RECEIPT 1; PASS_CANDIDATE_ONLY 6; PASS_CURRENT_RUNTIME_RECEIPT_ONLY 1; PASS_CURRENT_RUN_ONLY 6; PASS_EXISTS_APPROVAL_PENDING 1; PASS_PLANNING 1; PASS_PLANNING_ONLY 1; PASS_WITH_LIMITS 1.
4. `rg -n '^## Step (1|2|3|4|5|6|7|8|9|10|11|12|13) —' docs/migrations/siglip2-post-completion/19_POST_COMPLETION_REFRESH_PROTOCOL.md` — numbered headings present in order, Steps 1–13. Amendment is appended after the existing content.
5. `rg -n 'NO_GO_BLOCKED|H[=: ]|A01|G05' docs/agent-runs/run-20261011-vip-v2-post-adoption-consolidation/remaining-gates.md ...` — full Task 0 remains `NO_GO_BLOCKED`; existing overlay/gate conditions remain in their source files. No root-state, original receipt, matrix, or historical review path is in the changed path inventory.
6. Frozen-ref path inventory using `git ls-tree -r --name-only origin/codex/vip-v2-synthetic-frontier-integration-20261011 -- <paths>` — Task 4 implementation and focused test exist; Task 5 `embedding.py` and `src/vip_fvs/cli.py` exist; new `tests/vip_fvs/integration/test_native_base_cli_contract.py` does not exist. No content was executed. A targeted CLI text search did not find `--native-base-profile`; the proposal explicitly leaves it future-only.
7. Targeted wording search confirmed the proposed documents preserve V1 no-flag behavior, source authorization before factory construction, distinct V1/V2 Base 768-D semantic-space/generation identities, and source-native PTS/timebase. Existing 19-protocol Steps 1–13 and old T4-SYN/T5-SYN sections were not rewritten; changes are append-only.
8. `gitleaks git --staged --pre-commit --redact --no-banner` — exit 0; `no leaks found` (about 21.34 KB scanned). The repository-wide workspace verifier was not run because its implementation invokes Python compilation/scripts and runs beyond this packet's Git/document-only validation boundary; no tests or Python commands were run.

## Claim limits

These checks establish only candidate document consistency and path/status invariants. They do not establish implementation behavior, Task 0 readiness, Gate B, tokenizer/preprocessing/mask/pooling/device behavior, or model/media readiness. Task 4/5 remain `NOT_READY` unless and until the exact candidate is independently accepted and separately adopted/granted as specified.

## Review-driven clarification

The first independent contract review returned `REVISE` because the initial wording in entrypoint 00 and activation 01 could be read to waive task-specific grants when Gate B is accepted. Both sections have been corrected: each task-specific grant is mandatory under either route, while Gate B acceptance and the adopted source-only exception are alternatives for the entry condition. The original review receipt is preserved separately; a fresh review is required for the revised candidate SHA/tree.

The second independent review returned `REVISE`: the delta-matrix summary and orchestrator handoff also needed to state explicitly that Gate B never substitutes for the per-task grant. Both were tightened in the same way and the third review accepted the previous candidate. PR #76 then identified two additional issues: Task 5 needed accepted Task 2/3 interface fingerprints or exact accepted snapshot evidence, and the changed-path inventory needed to name all three new author documents including this receipt. The first follow-up review confirmed the receipt correction but returned `REVISE` because the Task 2/3 condition was not yet consistent across the native Task 5 plan row, delta matrix, and owner decision. Those records and other native Task 5 handoffs now repeat the accepted-fingerprint condition; a fresh independent review of this exact candidate remains required.

## PR #76 P2 corrections and rerun checks

- Task 5's proposed launch now requires its own separate grant, the accepted Task 4 interface fingerprint, and accepted Task 2 and Task 3 interface fingerprints bound to the exact base. Only an exact already-accepted immutable source snapshot whose accepted receipt/contract names and binds both Task 2/3 fingerprints may establish them. Snapshot identity alone does not establish acceptance. Existing Gate B-or-adopted-exception conditions remain in force.
- The base-to-candidate inventory now names all eleven paths: eight normative modifications plus all three new author documents, including this receipt.
- Rerun commands: `git diff --check bdd63001535e9146a3517f6f6e5c45a2e318b0f0`; `git diff --name-status bdd63001535e9146a3517f6f6e5c45a2e318b0f0`; `jq` count/unique-ID/disposition checks on `task0-gate-matrix.json`; numbered Step 1–13 heading search in protocol 19; targeted requirement/path searches in the Task 5 launch text; `gitleaks git --log-opts='bdd63001535e9146a3517f6f6e5c45a2e318b0f0..HEAD' --redact --no-banner` after commit.
- No test, Python, product, model/runtime, or media commands are part of these checks.

## PR #76 third P2 correction

- The third P2 identified that both native Task 4/Task 5 entry rows in the migration plan omitted canonical adoption from the exception alternative. The rows now use the explicit formula `EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION)`, then identify the applicable Task 4 or Task 5 exception. Each row also explicitly states that Gate B does not replace the separate per-task grant.
- Consistency was checked against ADR-0002 and migration documents 00/01/19/24/25/26. These already require exact independent review, owner acceptance, canonical adoption, and the separate task grant under the exception route; Gate B is an alternative only to exception adoption. Task 5's accepted Task 2/3 fingerprints (or exact accepted snapshot binding both) and accepted Task 4 interface prerequisite remain intact.
- This correction changes only the migration implementation plan and this receipt relative to the prior candidate. The complete launch-parent-to-candidate inventory remains the eleven paths listed above; no other author, historical, product, test, matrix, Gate, or root-state file is changed.
- This receipt records procedure and intended checks only. The next candidate's actual command outputs, immutable SHA/tree, secret audit, and independent review must be recorded after those steps complete; prior ACCEPT does not apply to changed content.
