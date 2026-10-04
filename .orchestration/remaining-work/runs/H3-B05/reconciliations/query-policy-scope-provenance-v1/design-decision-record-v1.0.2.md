# Design and Decision Record: H3-B05 v1.0.2 Query-Local Policy/Scope Provenance Contract

**Task:** `H3-B05-V1.0.2-QUERY-PROVENANCE-CONTRACT-DESIGN`
**Date:** 2026-10-04
**Status:** CONTRACT_DESIGN_COMPLETE (PARKED / AWAITING_AUTHORITY_SOURCE_SELECTION)
**Base Commit:** `ee9584ab2cd5b14d681e39d3632f6b9791555801` (branch: `codex/h3-b05-query-policy-scope-reconciliation-20261004`)
**Repaired B05 Base:** `8f1518c951571c967125fc525bff163b7cffba70` (`repair/h3-b05-batch008-findings-20261004`)
**Old Frozen Core:** `h3-b05-core-v1.0.1`
**New Frozen Core:** `h3-b05-core-v1.0.2`

---

## 1. Owner Approval and Boundary Scope

By launching this task prompt, the repository owner explicitly approved the bounded decision proposal recorded in:
`.orchestration/remaining-work/runs/H3-B05/reconciliations/query-policy-scope-provenance-v1/owner-decision-proposal.md` (at HEAD `ee9584ab2cd5b14d681e39d3632f6b9791555801`).

### Scope of Approval:
- Authorize a **CONTRACT-ONLY** versioned H3-B05 amendment (`h3-b05-core-v1.0.2`) defining the required query-local policy/scope provenance interface and authority-source selection/binding rules.
- Real `query-local` MUST remain strictly fail-closed, returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`.

### Explicitly Prohibited by Owner Decision:
- Product implementation or source changes in `src/`;
- Runtime query enablement for real mode;
- Inventing a new trust registry, key, secret, signature protocol, or authenticated issuer;
- Inventing a new owner-approval record format;
- Provider, cloud, or external model inference/transport;
- Protected or archive-media execution;
- Canonical `main` integration or merge;
- Marking B05 as `READY` or `VERIFIED` while the authority source remains unresolved.

---

## 2. Problem Analysis: The Query-Local Provenance Void

In H3-B05 v1.0.1 and prior implementations:
1. **Unkeyed Caller-Asserted Envelope:** The caller provides a JSON envelope containing `policy_digest` and `scope_digest`. If the caller alters either field, they can simply recompute the unkeyed `record_digest` (a SHA-256 of the concatenated text fields). Self-consistency is not authority: anyone with write access to input JSON can forge any policy or scope digest.
2. **Expired and Inapplicable Prepare Authorization:** Historical prepare authorizations (such as `docs/agent-runs/run-20260921-real-source-fvs-acceptance/authorization-digest-preimages.md` and related envelopes) are:
   - Expired (validity window terminated in 2026-09);
   - Review-only and scoped strictly to `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`;
   - Unbound to the query-local operation, target index generation, or query text digest.
3. **Replay and Substitution Vulnerabilities:** Without strict cryptographic or immutable repository bindings, an envelope could be substituted across queries, across operations (e.g. using index authorization to execute queries), across index roots/generations, across embedding models/semantic spaces, across candidate commits, or across policy/scope thresholds.

---

## 3. Specification of the 12 Minimum Contract Requirements

The successor Frozen Core `h3-b05-core-v1.0.2` establishes the following non-negotiable contract requirements for any future implementation:

| # | Requirement | Specification Details | Failure Response |
|---|---|---|---|
| 1 | **Immutable exact authority-source identity** | The authority source must resolve to an exact, immutable repository identity (e.g., git source blob/revision, immutable commit SHA, or content-addressed artifact). Arbitrary caller-supplied paths, mutable file links, or text references are refused. | `QUERY_AUTHORIZATION_SOURCE_UNRESOLVED` |
| 2 | **Proven policy and scope digests** | Both `policy_digest` and `scope_digest` must be derived or cryptographically/immutably proven from that resolved authority source. Merely presenting 64-hex strings or recomputing an unkeyed record hash is refused. | `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` |
| 3 | **Binding to QUERY_LOCAL** | The effective authorization must bind explicitly to the operation `QUERY_LOCAL`. Reusing authorizations scoped to `prepare`, `index`, `retrieve`, or generic pipeline stages is refused. | `QUERY_AUTHORIZATION_OPERATION_MISMATCH` |
| 4 | **Query digest binding** | The authorized decision must bind the SHA-256 digest of the exact query content (text or future modality input). An authorization issued for one query cannot authorize another. | `QUERY_AUTHORIZATION_QUERY_DIGEST_MISMATCH` |
| 5 | **Exact index/generation identity** | The authorization must bind the exact target index root identity and generation identifier (or content-addressed source membership hash). | `QUERY_AUTHORIZATION_INDEX_MISMATCH` |
| 6 | **Semantic-space and model identity** | The authorization must bind the exact semantic space name, dimensionality, and embedding model identity (family, checkpoint/revision). | `QUERY_AUTHORIZATION_SEMANTIC_SPACE_MISMATCH` |
| 7 | **Authorized run/output boundary** | The authorization must bind explicit run boundaries and output destination constraints where applicable, preventing unconfined writes. | `QUERY_AUTHORIZATION_BOUNDARY_VIOLATION` |
| 8 | **Source revision membership** | Where the index contract exposes source revision membership, the query authorization must bind and verify this membership. | `QUERY_AUTHORIZATION_SOURCE_MEMBERSHIP_MISMATCH` |
| 9 | **Current validity, expiry, revocation, local-only** | The authorization must be evaluated at use time: `valid_after <= current_time <= valid_before`; `local_only == true`; revocation status checked against known revocation records. | `QUERY_AUTHORIZATION_EXPIRED` / `PILOT_AUTHORIZATION_REVOKED` / `QUERY_AUTHORIZATION_NOT_LOCAL` |
| 10 | **Pre-runtime authority verification** | All authority and argument checks must execute before runtime/model instantiation and before any engine query dispatch. | Immediate fail-closed exit; runtime count == 0 |
| 11 | **Runtime-derived semantic-space comparison** | After runtime/engine instantiation, the runtime's derived semantic-space and model identity must be compared against the authorized value before the engine query is executed. | `QUERY_AUTHORIZATION_RUNTIME_SPACE_MISMATCH` |
| 12 | **Replay & substitution refusal** | The interface must systematically refuse replay across: (a) query content, (b) operation class, (c) index root/generation, (d) model/space, (e) candidate Git commit, (f) policy/scope alterations. | Refusal across all 6 dimensions |

---

## 4. Required Interface and Data Contract (Target Design)

When an authority source is approved and implemented in a future milestone, the query authorization data structure must conform to:

```json
{
  "$schema": "vip-fvs-query-local-authorization.v1",
  "authority_source": {
    "source_type": "IMMUTABLE_REPOSITORY_RECORD",
    "source_blob": "<40_hex_git_blob_or_commit>",
    "candidate_sha": "<40_hex_candidate_commit>"
  },
  "authorization": {
    "operation": "QUERY_LOCAL",
    "query_digest": "<64_hex_sha256_of_query_text>",
    "target_index": {
      "index_id": "<index_identity_string>",
      "generation_id": "<generation_identity_or_hash>"
    },
    "semantic_space": {
      "space_id": "<semantic_space_id>",
      "model_family": "<model_family_id>",
      "model_revision": "<model_revision_id>"
    },
    "policy_digest": "<64_hex_proven_policy_digest>",
    "scope_digest": "<64_hex_proven_scope_digest>",
    "run_output_boundary": {
      "max_hits": 100,
      "allowed_output_targets": ["stdout", "json_file"]
    },
    "source_revision_membership": "<optional_64_hex_hash>",
    "valid_after": "2026-10-01T00:00:00Z",
    "valid_before": "2026-10-31T23:59:59Z",
    "local_only": true,
    "revocation_check": "CHECKED_CURRENT"
  }
}
```

### Current Runtime Error Preservation
Until such an authority source is selected and authorized:
- Real query-local calls will continue returning:
  `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`
- Revoked index authorizations will continue returning:
  `PILOT_AUTHORIZATION_REVOKED`
- Malformed engine outputs will continue failing closed:
  `ENGINE_RESULT_MALFORMED`

---

## 5. Deliberately Unresolved Authority Source

No repository authority currently exists that defines:
- Which specific artifact or cryptographic mechanism constitutes a trusted authority source;
- The storage location or distribution model of query authorizations;
- The issuer identity or verification ceremony.

Therefore, this milestone **deliberately leaves authority-source selection unresolved**.
- Registered blocking problem: `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED`
  Location: `.orchestration/remaining-work/runs/H3-B05/problems/H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED.json`
- Node state in `.orchestration/remaining-work/atlas/atlas.json`: `PARKED`
- State in `.orchestration/remaining-work/prompts/index.json`: `PARKED`
- `overlay_ref` in `atlas.json`: `null` (no overlay claiming query-local is ready).

---

## 6. Alternatives Considered and Rejected

| Alternative | Decision | Justification |
|---|---|---|
| **Invent a local public/private keypair protocol** | REJECTED | Explicitly forbidden by owner approval scope; no key management infrastructure exists in repository architecture. |
| **Trust caller-supplied envelope if JSON schema is valid** | REJECTED | Insecure; allows trivial forging of policy and scope digests via unkeyed SHA-256 recomputation. |
| **Reuse historical prepare envelope** | REJECTED | Expired, review-only, wrong operation scope (`REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`), unbound to current query. |
| **Mark B05 as READY/VERIFIED** | REJECTED | Deceptive; real query-local remains fail-closed and cannot execute without an authorized authority source. |
| **Amend product source in `src/` to stub authority** | REJECTED | Violates contract-only boundary; product code must remain unchanged until an approved contract and implementation plan exist. |

---

## 7. Next Owner Decision Required

Before any implementation planning (`superpowers:writing-plans`) or implementation execution can occur:
1. The owner must choose or design a permissible, trustworthy authority source for query-local authorizations (e.g. an owner-signed commit ledger, content-addressed decision bundle, or explicit policy-scope approval manifest).
2. The owner must authorize a separate implementation milestone to implement the query-local authorization adapter, CLI parser, and adversarial verification suite matching this v1.0.2 contract.
