# H3-B05 Query Policy/Scope Provenance Reconciliation

**Proposal version:** `h3-b05-query-policy-scope-provenance-reconciliation-v1.0.0`
**Disposition:** `VERSIONED_CONTRACT_CHANGE_REQUIRED`
**Task:** `H3-B05-QUERY-POLICY-SCOPE-PROVENANCE-CONTRACT-RECONCILIATION`
**Evidence base:** repaired B05 branch `repair/h3-b05-batch008-findings-20261004`, exact HEAD `8f1518c951571c967125fc525bff163b7cffba70`
**Original B05 candidate:** `b9e81b72142754d253ea845201eab243fbea46a7`
**Canonical main observed at task start:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89` (`main` and `origin/main` equal after fetch)

## Decision

No existing repository authority is sufficient to let real `query-local` accept caller-supplied `policy_digest` and `scope_digest`. The repository contains an immutable Git object with both values, but that object is an expired, review-only prepare-acceptance envelope and is not bound to query-local. Therefore select **B: `VERSIONED_CONTRACT_CHANGE_REQUIRED`**.

Keep real `query-local` fail-closed with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` before runtime construction and engine query until a separately approved, versioned contract names a trustworthy authority source and exact query-local validation semantics. The repaired revoked-authorization and malformed-engine-result behavior remains required and out of scope for change.

## Authority evidence read

- H3-B05 Frozen Core v1.0.1: `.orchestration/remaining-work/prompts/H3-B05/v1.0.1/core.md` and `core.json`; the launch-pack copy is `.orchestration/remaining-work/launch-packs/batch-005/prompts/03-H3-B05.md`. It requires `query-local` to read an existing generation without accepting/opening a source path, but defines no query-local owner-authority artifact or trust binding.
- CLI/query path: `src/vip_fvs/cli.py`, especially `_load_query_authorization` and `_local_command_runtime`.
- Coordinator path: `src/vip_fvs/coordinator.py::query_local_index`.
- Prepare authorization: `src/vip_fvs/pilot_authorization.py::load_pilot_authorization` and `require_prepare_authorization`.
- General policy authority: `docs/architecture/CANONICAL_CONTRACTS.md` (Policy and egress decision) and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`.
- Prepare evidence package: `docs/agent-runs/run-20260921-real-source-fvs-acceptance/OWNER_AUTHORIZATION_REQUEST.md`, `owner-authorization-envelope.json`, `authorization-digest-preimages.md`, and `ledger.md`.
- B05 repair evidence: `.orchestration/remaining-work/runs/H3-B05/batch008/problems/NEEDS_CONTRACT_RECONCILIATION_QUERY_POLICY_SCOPE.json`, `lanes/query-provenance-audit.json`, and `repair-receipt.json`.
- Read-only parallel authority, call-path, and contract analyses were performed against the exact evidence base; no child wrote files.

## Existing artifact assessment

`docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json` is blob `6ebcf8109199db5e03f5d805fbc2441cd2d5d1dc`, present at the evidence base. Its last-touch commit is `4c4d224aa756c48cb46d5ac7e06f713f6b56a044` (author metadata `Centaurioun`, 2026-09-22). The record contains both `policy_digest` and `scope_digest`, but:

- its purpose is `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`, not query-local;
- it expired at `2026-09-21T18:00:00Z`;
- `OWNER_AUTHORIZATION_REQUEST.md` and `authorization-digest-preimages.md` explicitly label the package review-only / not consumed by the product;
- its policy preimage names the prepare-acceptance purpose and terminal state `AWAITING_EDITORIAL_DECISION`;
- its scope preimage binds a historical source, query, model, roots, stream and runtime context, not a current query-local generation decision;
- Git blob/commit immutability establishes which bytes were committed. This package supplies no authenticated issuer or runtime rule that pins the query-local caller to that blob or establishes current authorization.

The artifact is therefore evidence that a historical prepare envelope existed, not a current query-local authorization seam.

## Call-path and attack analysis

At the evidence base, `_load_query_authorization` in `src/vip_fvs/cli.py` recomputes `record_digest` as ordinary SHA-256 over caller-provided JSON with that field removed. The caller can change accepted values, including `policy_digest` and `scope_digest`, then recompute the digest. The loader validates the two values as 64 lowercase hexadecimal characters; that checks representation, not provenance or preimages. It then unconditionally fails closed with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`.

`require_prepare_authorization` in `src/vip_fvs/pilot_authorization.py` validates a different prepare operation scope and checks policy/scope digest presence, but it does not establish those digest values from an owner-authored immutable query-local source. Its stage check requires the prepare stage set, which includes decode, index, probe and refine in addition to query retrieval. Reusing it would silently widen/transfer prepare authority to query-local.

`query_local_index` reads an existing generation without a source path, as the Frozen Core requires. The prepare artifact does not bind the current query-local operation to an immutable index generation decision. If caller-controlled digest syntax and the unkeyed record hash were treated as approval, envelope replay/substitution could cross query, index root/generation, model/semantic space, operation, policy/scope, or candidate branch. Candidate identity is not currently an authorization binding. Candidate pinning of the historical envelope itself is also absent from the query-local call path.

The existing contract does require effective policy decisions at use time for governed artifacts/projections, but it does not define a query-local artifact, trusted selection rule, or query-local policy/scope preimages. Local-only operation does not waive the policy boundary.

## Minimum contract/interface delta proposed for owner decision

Authorize a versioned H3-B05 contract amendment (proposed next Frozen Core: `h3-b05-core-v1.0.2`) to specify requirements for a query-local authorization interface. This proposal does **not** choose or create a trust mechanism. Before any implementation can be authorized, the amended contract must name an already-authorized trustworthy authority source, or the owner must separately authorize and review a design that establishes such a source. No caller-provided checksum, path, claimed issuer, Git author string, or digest syntax alone may count as that source.

The future contract must require all of the following:

1. Resolve the authority source to exact immutable identity (source revision/blob and candidate binding); reject an arbitrary caller-supplied replacement.
2. Prove both policy and scope values from the resolved authority source, rather than merely accepting 64-hex strings or recomputing an unkeyed envelope digest.
3. Bind the effective decision to the exact operation `QUERY_LOCAL` and its query digest, target index identity and generation (or equivalent immutable source membership), semantic-space/model identity, and any authorized run/output boundary. Bind source revision where the index contract exposes it.
4. Evaluate decision identity/status, local-only restriction, expiry and revocation at use time. Reject missing, ambiguous, stale, mismatched, expired, revoked, replayed or substituted authority.
5. Complete authority and argument checks before runtime/model construction and before the engine query. After runtime construction, compare the runtime-derived semantic-space identity to the authorized value before querying.
6. Preserve read-only query behavior and source-path absence. Preserve current fail-closed behavior until every requirement is satisfied.
7. Add adversarial checks showing that changing each accepted envelope field and recomputing `record_digest` cannot authorize a query; test replay across query, operation, source/generation, index, model/space, candidate and policy/scope. Retain the existing revoked-authorization and malformed engine-result regressions.

The concrete authority source, its trust anchor, storage location, issuer semantics (if any), and lifecycle are deliberately unresolved because no existing repository authority establishes them. This proposal does not authorize inventing or implementing a secret, key, signature protocol, authenticated issuer, trust registry, or owner-approval record.

## Alternatives considered

| Alternative | Disposition | Reason |
| --- | --- | --- |
| Reuse the committed prepare envelope | Reject | Expired, review-only, unconsumed and scoped to `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`; it does not prove current query-local permission. |
| Accept matching JSON fields plus a recomputed `record_digest` | Reject | Caller can recompute every unkeyed accepted field; this is self-consistency, not authorization. |
| Treat prepare `allowed_stages` containing `retrieve` as query-local approval | Reject | Stage inclusion is not an exact operation decision and does not bind the queried generation or candidate. It transfers a different operation's authority. |
| Remove the fail-closed error and trust digest syntax / `local_only` / expiry | Reject | Does not establish provenance and permits replay/substitution. |
| Introduce a key, signature, issuer, registry, or new approval-record format in this reconciliation | Reject for this task | No such authority is present in the reviewed repository contract, and this task explicitly forbids inventing one. A later separately authorized design may revisit only within its authority. |
| Retain fail-closed query-local indefinitely | Safe fallback | Preserves the current boundary if the owner declines the contract change or no permissible authority source can be established. |

## Reconsideration triggers

Reopen this disposition only if one of these occurs:

- an existing owner-authorized immutable artifact is produced whose validity is current and whose content proves both digests and exact query-local scope, and whose trusted selection/candidate binding already exists under repository authority; or
- the owner approves a separate versioned contract/design task that explicitly establishes a permissible trust source and its lifecycle.

A renewed prepare envelope alone, a repository path alone, a new unkeyed digest, or a caller assertion is not a trigger.

## Exact owner decision requested

Approve or decline this bounded proposal:

> **Approve a contract-only v1.0.2 amendment for H3-B05 to define the required query-local policy/scope provenance interface and its authority-source selection/binding rules, with real `query-local` remaining fail-closed. This approval would authorize only a separate contract/design task and review of its resulting versioned artifact; it would not authorize implementation, runtime execution, a trust registry, key/signature/issuer invention, provider activity, or any change to the repaired revoked-authorization and malformed-result behavior.**

If declined, retain `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` and close this reconciliation as safely unresolved. If approved, the next task must first deliver the versioned contract/interface and owner-selected permissible trust source; a separate implementation task must follow only after that artifact is reviewed and authorized.

## Write domains

**This reconciliation task:** this unique proposal record only. Product source, B05 Frozen Core, Atlas/registry/current candidate state, and canonical main are unchanged.

**Proposed follow-up contract/design task, if approved:** a new versioned B05 Frozen Core pair under `.orchestration/remaining-work/prompts/H3-B05/v1.0.2/` plus its prompt-index/launch-pack reconciliation and a task-specific design/decision record. No product source write is included in that follow-up contract-only task.

**Later implementation task, only after separately reviewed contract authority:** narrowly assigned query-authorization adapter/schema and verifier/tests, expected to touch the query CLI/auth boundary and focused query authorization fixtures/tests. Exact paths must be frozen by that later task; no implementation path is authorized by this proposal.

## Problems and handoff

- Open Problem: `.orchestration/remaining-work/runs/H3-B05/batch008/problems/NEEDS_CONTRACT_RECONCILIATION_QUERY_POLICY_SCOPE.json` remains open pending owner decision and a separately authorized contract/design task.
- B05 repairs that must remain intact: revoked authorization rejection before runtime; malformed engine-result fail-closed handling.
- Durable handoff: this record plus the unchanged batch008 repair receipt/problem above.
- No product or protected/archive execution was performed. No provider, cloud, model, or external service was used.
