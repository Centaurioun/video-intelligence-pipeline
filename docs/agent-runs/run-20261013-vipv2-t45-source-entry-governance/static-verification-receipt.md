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
2. Changed path inventory (`git diff --name-only` plus `git ls-files --others --exclude-standard`) — exactly the eight authorized normative files and these two new author packets: `source-to-contract-delta-matrix.md`, `owner-adoption-and-exact-grants-decision.md`. No source, test, grant, launch packet, receipt, matrix, or root-state file is modified.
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

The second independent review returned `REVISE`: the delta-matrix summary and orchestrator handoff also needed to state explicitly that Gate B never substitutes for the per-task grant. Both have now been tightened in the same way. The two prior receipts remain preserved; the latest candidate requires a third independent review.
