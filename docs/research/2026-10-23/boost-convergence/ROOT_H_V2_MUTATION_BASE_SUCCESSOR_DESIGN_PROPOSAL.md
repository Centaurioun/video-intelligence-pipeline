# Root-H v2 Mutation-Base Successor — Design Decision Proposal

**Date:** 2026-10-23  
**Status:** ASSISTANT-RECOMMENDED FOR OWNER DESIGN REVIEW; NOT OWNER APPROVED, NOT AN EXECUTION PLAN OR IMPLEMENTATION GRANT.  
**Authority:** frozen Root-H design and the separate Owner-approved v1 mutation-admission direction remain governing until any successor design is explicitly ratified.  
**Related:** draft PR #130 at `a7f7236705835a0477cc03c355ba5f839c23be57`, planning PR #129, bootstrap trust `68d72be4375608952c3a4e0da16ab27a73053b2c`.

## Decision recommendation

Support **both** `CANONICAL_REF_SNAPSHOT` and `ACCEPTED_DEPENDENCY_SNAPSHOT` as distinct types under a prospective **`root-h-mutation-base.v2`** contract. Both must be content-addressed to an immutable commit and its tree, and bound to a task-specific approved observation record in the fixed trusted administrative ledger. Dependency selection remains denied absent an explicit, *mutation-base-specific* acceptance authority.

This is a **design recommendation** based on the reported Boost/Root-H investigation and independently inspected GitHub v1 code/packet. The full original external research report is supplied in the conversation, not included here as an independently reproduced test receipt.

## Why both types

- Main-only minimizes initial policy surface but forces a second architectural migration before an independently authorized dependent implementation branch can start from an already accepted candidate.
- A generic `ANY_COMMIT` base or mere `dependency_authorized` source presence is unsafe and rejected.
- A versioned, typed base-selection union preserves strict canonical-main behavior while making future accepted dependency consumption possible *only when separately and positively admitted*.

**Reconsideration trigger:** if the governing architecture permanently forbids implementing from non-main candidates, the accepted-dependency arm can be postponed and remain denied. Merely opening or reviewing a PR does not prove that the dependency base is accepted.

## Schema namespace and versioning correction

The currently active v1 task packet has **two distinct version fields**:

```json
{
  "schema_version": "execution-root-task-packet.v1",
  "mutation_base_schema": "root-h-mutation-base.v1",
  "mutation_base_schema_path": ".orchestration/portfolios/execution-portfolio-20260924-v1/authority/schemas/root-h-mutation-task-packet.v1.schema.json"
}
```

Do **not** overwrite the outer `schema_version` with `root-h-mutation-base.v2`. The prospective v2 discriminator is `mutation_base_schema: "root-h-mutation-base.v2"` and an exact new immutable v2 schema path under `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/schemas/`. Changing the outer envelope requires a *separate*, explicitly designed version migration.

The v1 schema, hard-pinned date, original trust observations and existing v1 task packet remain byte-identical; dispatch v1 and v2 through explicit, fail-closed version selection. No implicit grandfathering of the 19 pre-v1-mutation legacy current-write root slots.

## Proposed v2 base observation

Each v2 task binds one authorized immutable observation (not a moving ref). Its envelope should carry:

- `observation_id`; exact trust-ledger-relative `observation_record_path` and canonical `observation_record_blob_sha`;
- `observation_type`: `CANONICAL_REF_SNAPSHOT` or `ACCEPTED_DEPENDENCY_SNAPSHOT`;
- `observed_at` as an audit timestamp **not** an authorization source or hard-coded global date;
- full `source_ref` name, observed `commit_sha`, and observed `tree_sha`;
- an explicit qualified observer/administrative issuer identity from the trusted provenance chain;
- root_id, goal_id, branch, exclusive writer/worktree identity, and exact canonical source path list;
- `mutation_base_sha` equal to the observation commit, plus explicit implementation/base bindings.

The verifier must authenticate observation record identity and blob from the **fixed trusted bootstrap commit**, validate issuer/record authorization and type, resolve local Git commit object and verify exact tree, check ancestor relation to candidate HEAD, and refuse conflicting packet/manifest/observation fields. A current network-ref HEAD is neither necessary nor sufficient to prove historical observation integrity.

**Important ref drift semantics:** if the remote ref advances, the already-authorized observation still denotes the original pinned commit/tree. It must **not silently rebind** to the new ref head, nor automatically expire merely due to harmless ref advancement unless an independently approved revocation/freshness policy explicitly says so. A *new task choosing the newer ref target* requires a new observation and prospective packet.

## Type 1 — Canonical ref snapshot

- A trusted observation of canonical `refs/remotes/origin/main`, captured at a specified time with exact commit/tree and issuer/provenance.
- For a simple successor, require `mutation_base_sha == implementation_base_sha == slot.base_sha == observed commit`; `root_base_sha` may legitimately refer to older historical construction, and must not be inferred as mutation base.
- Re-fetch current main before task creation to establish intended starting identity. Later remote movement cannot change this task's pinned bytes.
- Fail on malformed/ambiguous source ref, missing SHA/tree, wrong ancestry, stale/missing local object, unauthorized writer/branch or packet-slot mismatch.

## Type 2 — Accepted dependency snapshot

All requirements of Type 1 apply **plus**:

- Explicit immutable dependency root/goal/candidate SHA and tree.
- A separately authenticated trusted record with a typed **`ACCEPTED_AS_MUTATION_BASE`** assertion for this *exact candidate and consuming scope*, identifying issuer, decision reference, candidate commit/tree, and allowed dependent task or portfolio scope.
- A pinned record path/blob SHA for that acceptance record; an ordinary PR being mergeable, a CI check, formal review approval, `dependency_authorized`, or prior Gate maturity **alone is not** this acceptance.
- The implementation/mutation starting base is the observed accepted candidate commit unless a separate, more complex lineage has been explicitly designed and authorized. No silently composed or synthetic merge base.
- Proven transfer/ownership/no-overlap for exact write paths; do not authorize new source writes merely because dependency source can be read.
- Verify accepted candidate ancestry to the consuming branch HEAD, exact tree, absence of revocation, and dependency integrity.

Do not invent an acceptance record if the existing trust schema does not support that specific assertion. A compatible issuer/record addition requires Owner design approval, exact administrative authority, and independent negative tests.

## Authorization and scope invariants

- `SOURCE-AUTH` provenance/historical classification and separate mandatory changed-source mutation gate stay independent.
- `src/` ignored/untracked edits remain in byte-safe inventory, but enumerating them never auto-authorizes source presence.
- Non-`src/` source/test/schema/script changes retain separate task-packet ownership controls.
- All actual changed source paths must have exact prospective permission; no `src/**` or blanket wildcard grant.
- No old root automatically migrates. Resume only necessary old tasks via new task-specific root/goal/writer/branch/base-observation/current-write grants, plus explicit ownership transfer if paths conflict.
- v1 behavior and tests remain preserved and fail closed; v2 dispatch must be explicit and rejecting on invalid/unknown versions.
- No source-native PTS or Gate evidence requirements are weakened.

## Essential adversarial tests before v2 qualification

1. v1 packet accepted/refused under exactly its v1 policy; old packet without mutation schema never treated as v2.
2. v2 canonical observation valid with immutable commit/tree; stale ref movement does not silently retarget it.
3. Future-dated v2 observation is not rejected *solely* for differing calendar date, but counterfeit or unauthenticated observation is rejected.
4. Dependency reference without independently authenticated `ACCEPTED_AS_MUTATION_BASE` record is denied, including reviewed/CI-green/draft/open PR.
5. Acceptance record mismatched issuer/blob/candidate/tree/consumer scope or revoked/invalid status is denied.
6. Packet/slot exact path mismatch, wildcard, noncanonical path, additional source mutation, wrong branch/goal/writer, missing witness, transfer denial are denied.
7. Invalid Git object, tree inconsistency, non-ancestor implementation base, or conflicting base fields are denied.
8. Ignored/untracked paths are inventoried but cannot bypass historical presence check; hostile filename and Git command errors fail closed.
9. PR #130 Root-H `dependency_authorized` and dynamic-ordinal test behavior are retained when v2 verifier is composed; PR #128 Gate2 schema/runtime findings remain independently blocked.
10. Tests are tied to exact candidate/base/trust SHAs and do not confuse full workspace verifier exit 1 with scoped pass.

## Execution dependencies — only after explicit Owner design approval

1. **Superpowers writing-plans:** map exact candidate verifier baseline and ownership (PR #130 / #128 overlap), separate schema/admin and code-test writers, and define TDD tasks and negative tests.
2. **Serialized Portfolio Admin:** issue explicit prospective authority for new v2 schema location, authenticated observations/acceptance record types and exact verifier/test paths. No stale trust overwrite.
3. **Isolated authorized implementation:** construct new versioned schema and v2 code path preserving v1 behavior; establish behavioral RED, minimal GREEN, full Root-H regression and adversarial review.
4. **Single-task canary:** enable one genuinely needed new v2 task (prefer canonical snapshot first). Test accepted-dependency arm only when there is an actual eligible accepted candidate; artificial synthetic fixtures test rejection/acceptance logic but do not constitute real owner acceptance.
5. **Candidate-bound delivery:** exact SHAs, tests/exit codes, security review, GitHub readback, non-main PR for subsequent Owner integration decision. No automatic main merge/Gate promotion.

## Six-cycle design refinement summary

- **Accuracy:** confirmed existing packet discriminator schema and PR heads; remote state can change, re-fetch before action.
- **Completeness:** both selection types, legacy migration, issuer/record/revocation, provenance and hostile-negative tests covered.
- **Architecture:** source presence, current mutation permission, and dependency-base acceptance stay distinct.
- **Economics:** only actually resumed legacy tasks migrate, no simultaneous 19-root churn or duplicate repair of PR #128.
- **Reliability:** all version/issuer/SHA/tree/path/ancestry mismatches fail closed, no fabricated acceptance receipts.
- **Handoff:** an explicitly Owner-approvable design and minimal downstream planning sequence.

**PENDING OWNER RATIFICATION. No implementation, trust change, canonical merge, or product completion claim.**

## Normalization note (2026-10-24)

Historical note appended during documentation normalization. The document text above — including its original `NOT OWNER APPROVED` status line and closing `PENDING OWNER RATIFICATION` sentence — is preserved as the document's 2026-10-23 pre-ratification state.

- **Supersession (R2 F7):** The design proposed here was subsequently ratified by the Owner: `OWNER_ROOT_H_V2_DESIGN_APPROVAL.md` records `OWNER_APPROVED_DESIGN / READY_FOR_IMPLEMENTATION_PLANNING` (2026-10-23), approving this proposal at commit `c81a4e20b7bb72c7c4651337760446d9eaafc358`, blob `d77c263301edff43acd13f3336eab02a65103154`. The original status and closing lines reflect the pre-ratification state and must be read together with this dated note. That ratification is design approval only; it is not a current-write grant, dependency acceptance, or merge approval.
- **Lineage (R2 F4):** The related PR #130 (`a7f7236`) is a sibling candidate, not the v2 implementation base. The v2 code candidate is PR #131 (`9715d57fc898ef5ad35c17d2f14e99904c5b8be4`), which branches from `17edacbe`, not from PR #130; v2 does not extend PR #130 by Git ancestry.
- **Trust identity (R2 F3):** The `68d72be` bootstrap identity cited above is a point-in-time target; the administrative trust branch later advanced to `ae048af` and `621385b4`. Re-verify before use.
