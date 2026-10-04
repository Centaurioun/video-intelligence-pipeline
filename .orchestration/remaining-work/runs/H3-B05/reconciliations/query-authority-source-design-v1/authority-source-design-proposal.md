# H3-B05 Query-Local Trustworthy Authority Source Design Proposal

**Proposal Version:** `h3-b05-query-authority-source-design-v1.0.0`  
**Task:** `H3-B05-QUERY-LOCAL-TRUSTWORTHY-AUTHORITY-SOURCE-DESIGN`  
**Date:** 2026-10-04  
**Status:** `AUTHORITY_SOURCE_DESIGN_PROPOSED_AWAITING_OWNER_APPROVAL`  
**Governing Branch:** `codex/h3-b05-query-policy-scope-reconciliation-20261004`  
**Base Commit / Exact HEAD:** `b82649952cc610931077d44c8d5b682fed56cb25`  
**Governing Frozen Core:** `h3-b05-core-v1.0.2` (digest: `230fdba65ab206c2cdcd20e57be4d9e5efa0334e302c6a0af83c33d201f5570d`)  
**Registered Problem:** `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED`  
**Current Real Query-Local State:** Fail-closed (`QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`)  

---

## 1. Executive Summary & Design Objective

In H3-B05 v1.0.2, contract amendment `h3-b05-core-v1.0.2` codified twelve strict provenance, binding, and verification requirements for real `query-local` executions. However, the concrete authority source capable of establishing valid `policy_digest` and `scope_digest` values was deliberately declared unresolved (`H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED`), keeping real query execution strictly fail-closed.

This proposal provides the architectural design for the minimum trustworthy, local-first authority-source mechanism that completely satisfies all 12 contract requirements without introducing unnecessary infrastructure, external network calls, daemons, or cryptographic overhead.

---

## 2. Threat Model: Local Caller vs. Ordinary JSON Files

### 2.1 Threat Surface and Adversarial Capabilities
The runtime operates in a developer-local workstation environment where:
1. **Unprivileged or Untrusted Caller Execution:** A script, pipeline step, or developer invokes `vip-fvs query-local` or calls the coordinator API directly.
2. **Local File Manipulation:** The caller has write permissions over ordinary filesystem paths (e.g. `/tmp/`, `./`, or caller-specified paths).
3. **Digest Forgery:** If authorization relies on caller-supplied JSON envelopes with an unkeyed hash (e.g., `sha256(canonical_json(body))`), any caller can edit `policy_digest` and `scope_digest` (or remove operation constraints), recompute the unkeyed `record_digest`, and present a syntactically self-consistent record.
4. **Replay Across Dimensions:** An attacker may attempt to reuse a valid authorization issued for one context in another context:
   - **Query Replay:** Reusing an authorization approved for query "safe search" to run "proprietary or unapproved query".
   - **Operation Replay:** Reusing an authorization scoped to `index-local`, `prepare-real`, or generic stages (`embed`, `retrieve`) to execute `query-local`.
   - **Index/Generation Replay:** Directing a query authorization to an unapproved index root or a tampered index generation.
   - **Model/Semantic Space Replay:** Running an unauthorized embedding model or checkpoint against an authorization approved for SigLIP.
   - **Candidate Commit Replay:** Taking an authorization approved on an audited branch/commit and running it against an unaudited candidate containing code modifications.
   - **Policy/Scope Tampering:** Modifying runtime parameters (e.g. expanding output limits or changing stream index) while asserting the old digest.

### 2.2 Rejected As Authority By Themselves
The following mechanisms are explicitly rejected as standalone authority because they fail under the local-caller threat model:
- **Caller-provided SHA256:** A caller-supplied hash is an assertion, not proof of authorization.
- **Caller-selected filesystem path:** A path pointing to a mutable local file allows the caller to mutate contents before execution.
- **Git author name/email:** Environment variables (`GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`) are easily spoofed.
- **Mutable branch ref:** Branch pointers change over time and do not guarantee what bytes are executed.
- **Unkeyed `record_digest`:** Self-consistency checking provides integrity against accidental corruption, not authenticity against an intentional caller modification.
- **Historical expired prepare envelope:** The Sept 21 prepare envelope (`docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json`) is expired (`2026-09-21T18:00:00Z`), review-only, scoped strictly to prepare acceptance, and unbound to query-local.
- **Merely having `allowed_stages` include `retrieve`:** A coarse stage set does not bind the target generation, query digest, or candidate commit.

---

## 3. Evaluation of Authority Families

### Family A: Owner-Authored Query Authorization Record + Controller-Pinned Exact Git Ref
- **Concept:** An explicit, owner-approved authorization record conforming to a versioned schema (`owner-query-authorization.v1`) is committed into the repository. The controller (which operates under owner mandate) pins the exact Git blob SHA, commit SHA, and repository-relative path in the execution launch overlay / task packet. The runtime checks that the record corresponds to this exact immutable Git blob.
- **Revocation/Expiry:** Expiry is evaluated against an ISO-8601 UTC timestamp window. Revocation is evaluated via a controller/repository revocation tombstone list (`revocations.jsonl` or overlay revocation vector) checked at runtime.
- **Assessment:** **STRONGLY RECOMMENDED.** It leverages existing repository architecture (`scripts/remaining_work_authority.py` and `owner-implementation-authorization.v1` precedent), introduces zero external dependencies, maintains 100% offline local-first execution, and cryptographically binds the authorization via Git's content-addressable object store.

### Family B: Versioned Local Authority Registry / Decision Ledger
- **Concept:** An append-only, ordered transition ledger (e.g. `.orchestration/authority/decision-ledger.jsonl`) recording state transitions: authorization issuance, scoping, updates, and explicit revocation events.
- **Assessment:** Highly robust and auditable, but constitutes a **NEW trust-registry design** requiring significant machinery (ledger verifier, compaction/fold engine, state reconciler). Given that B05 needs a minimal trustworthy mechanism, creating a complete registry subsystem is disproportionate to the requirement.

### Family C: Signed/Keyed Authority Record (Asymmetric Cryptography)
- **Concept:** The owner signs authorization records using a private key (Ed25519 or GPG/SSH); the public key is stored in the repository; the runtime validates the cryptographic signature.
- **Assessment (Steelman & Critique):**
  - *Steelman:* Independent of Git plumbing; portable across systems without a `.git` directory.
  - *Critique:* Unnecessary complexity for a local repository; introduces external cryptographic libraries (`cryptography` or `nacl`); introduces key management, secure key storage, passphrases, and key revocation challenges; does not solve replay without the exact same dimension bindings. Violates the directive to start from repository architecture rather than preferred cryptographic tools.

### Family D: Fail-Closed Real Query-Local
- **Concept:** Retain real query-local permanently disabled, returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` indefinitely.
- **Assessment:** Safe and zero effort, but functionally incomplete. It halts product-facing real semantic queries, prevents downstream milestones (H1-C multi-source composition, Gate 1 evaluation) from verifying real query capabilities, and leaves H3-B05 permanently blocked.

---

## 4. Recommended Architecture: The Controller-Pinned Git Identity Pattern

### 4.1 Architectural Overview
The recommended design builds directly upon the existing `scripts/remaining_work_authority.py` and `owner-implementation-authorization.v1` patterns already operational in the repository:

```
+-----------------------------------------------------------------------------------+
| 1. OWNER LEVEL                                                                    |
| Owner reviews query parameters and issues an immutable authorization record:      |
| docs/agent-runs/.../owner-query-authorization.json                                |
| (Contains operation, query text, preimages, policy, scope, index, candidate_sha)  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v (committed to Git)
+-----------------------------------------------------------------------------------+
| 2. CONTROLLER / LAUNCH OVERLAY LEVEL                                              |
| Controller generates/updates task overlay:                                        |
| .orchestration/remaining-work/prompts/H3-B05/overlay-query-authorization.json     |
|   "query_authorization_ref": {                                                    |
|     "path": "docs/agent-runs/.../owner-query-authorization.json",                  |
|     "blob": "<40-hex-git-blob-sha>",                                              |
|     "commit": "<40-hex-git-commit-sha>",                                          |
|     "sha256": "<64-hex-sha256>"                                                   |
|   }                                                                               |
+-----------------------------------------------------------------------------------+
                                         |
                                         v (invokes CLI / coordinator)
+-----------------------------------------------------------------------------------+
| 3. RUNTIME PRE-EXECUTION VALIDATION (vip_fvs.query_authorization)                 |
| Step 1: Resolve record from Git or verify file byte-hash matches pinned blob      |
| Step 2: Check current candidate commit matches authorized candidate_sha           |
| Step 3: Check validity window (valid_after <= now <= valid_before)                |
| Step 4: Check revocation tombstone in repository/overlay                          |
| Step 5: Assert operation == 'QUERY_LOCAL'                                         |
| Step 6: Verify sha256(canonical_bytes(args.query)) == query_digest                |
| Step 7: Verify target index root and generation_id match                           |
| Step 8: Compute policy_digest and scope_digest from embedded preimages             |
| Step 9: Verify model_identity, revision, and weights match CLI args               |
| Step 10: Instantiate runtime; assert runtime.semantic_space matches authorized id |
| Step 11: Execute engine query                                                     |
+-----------------------------------------------------------------------------------+
```

---

## 5. Explicit Answers to the 15 Required Questions

### Q1: What establishes owner authority?
Owner authority is established by an **owner-approved authorization record** committed to the Git repository under an audited path (e.g. `docs/agent-runs/run-<date>-query-local/owner-query-authorization.json`). The record contains the owner's explicit statement of authorization, reference to the governing task/issue, and the exact cryptographic bindings of the query context.

### Q2: Who selects the authority record?
The **orchestration controller** (acting under owner authorization) selects the record by pinning its exact location, Git commit, Git blob SHA, and SHA-256 digest in the task packet or launch overlay (`query_authorization_ref`). The query caller does not select the authority source; the caller only references the authorized context.

### Q3: Why can the query caller not substitute it?
The runtime verifies that the record's content exactly matches the Git blob specified by the trusted selector. If a caller provides an edited file or redirects the path, the SHA-256 byte digest and Git blob identity will mismatch, causing immediate fail-closed termination (`QUERY_AUTHORIZATION_SOURCE_TAMPERED`).

### Q4: What exact immutable identity is trusted?
The combination of:
1. The **40-character hexadecimal Git blob SHA** of the authorization record;
2. The **40-character hexadecimal Git commit SHA** where the record was verified/committed;
3. The **64-character hexadecimal SHA-256 digest** of the raw record bytes;
4. The **40-character hexadecimal Candidate Commit SHA** of the code being executed.

### Q5: How is current revocation checked?
Revocation is enforced through a **dual-tier mechanism**:
1. **Field Check:** The record contains `"revoked": false`.
2. **Authoritative Revocation Tombstone:** The verifier inspects a repository-level revocation index (`.orchestration/remaining-work/authority/revocations.jsonl` or controller overlay `revoked_authorizations: [...]`). If the `authorization_id` or record digest appears in the tombstone list, the authorization is rejected immediately with `PILOT_AUTHORIZATION_REVOKED`.

### Q6: How is expiry checked?
The record defines ISO-8601 UTC timestamps: `valid_after` and `valid_before`. The verifier parses both using strict UTC offsets. If `now_utc < valid_after` or `now_utc > valid_before`, it fails closed with `QUERY_AUTHORIZATION_EXPIRED`. Authorizations are given bounded validity windows (e.g., maximum 7 days) to prevent perpetual validity.

### Q7: How is QUERY_LOCAL bound?
The record explicitly declares `"operation": "QUERY_LOCAL"`. The query authorization verifier asserts `record["operation"] == "QUERY_LOCAL"`. Any other operation (e.g., `prepare-real`, `index-local`, or generic stage arrays) fails closed with `QUERY_AUTHORIZATION_OPERATION_MISMATCH`.

### Q8: How is query digest bound?
The query text supplied to the CLI (`--query "<text>"`) is encoded to canonical UTF-8 bytes and hashed: `query_digest = hashlib.sha256(canonical_bytes(query)).hexdigest()`. The verifier asserts `query_digest == record["query_digest"]`. An authorization issued for one query text cannot authorize any other query text.

### Q9: How is index/generation bound?
The record specifies `target_index: {"index_root": "...", "index_id": "...", "generation_id": "..."}`. The verifier checks that `Path(args.index_root).resolve()` matches `index_root` and that the generation spec returned by `engine.build_generation_spec(...)` matches `generation_id`.

### Q10: How are model/space and policy/scope bound?
- **Model & Space:** The record specifies `semantic_space: {"space_id": "...", "model_identity": "...", "model_revision": "...", "weights_sha256": "..."}`. The verifier validates CLI arguments against these values before runtime instantiation. After instantiation, `persistent_local_index.model_space.semantic_space_id(runtime.semantic_space)` is verified to match `space_id`.
- **Policy & Scope:** The record embeds the full canonical `policy_preimage` and `scope_preimage` objects. The verifier computes:
  - `policy_digest = hashlib.sha256(canonical_bytes(policy_preimage)).hexdigest()`
  - `scope_digest = hashlib.sha256(canonical_bytes(scope_preimage)).hexdigest()`
  It confirms they match the declared digests and that the policy preimage explicitly allows `QUERY_LOCAL` with `local_only: true`.

### Q11: How is candidate/run/output context bound?
The record specifies:
- `candidate_sha`: The exact Git commit of the codebase permitted to run this query. The verifier inspects `git rev-parse HEAD` and confirms equality.
- `run_output_boundary`: Restricts `max_hits` and output destinations (e.g. `allowed_output_targets: ["stdout", "json_file"]`), preventing unrestricted exfiltration.

### Q12: What happens offline / restart?
The entire authority mechanism is **100% offline and developer-local**. It queries only the local Git object database (`.git/objects`) and local files. It requires no network requests, remote servers, or daemons. System restarts do not invalidate authorization, provided the current timestamp is within the `valid_after`–`valid_before` window.

### Q13: What happens if the authority record is absent?
If the record file does not exist, cannot be resolved in Git, or is omitted from the CLI/overlay, `vip-fvs query-local` immediately fails closed with `REAL_MEDIA_AUTHORIZATION_REQUIRED` before model loading or runtime instantiation.

### Q14: What exact contract/Frozen-Core changes would be required?
1. Issue a successor Frozen Core `h3-b05-core-v1.0.3` (or v1.1.0).
2. Update the contract deliverable from "fail closed returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`" to "implement `QueryAuthorizationAdapter` enforcing the controller-pinned Git authority source".
3. Update `atlas.json` node `H3-B05` from `PARKED` to `READY` with `overlay_ref` pointing to the approved overlay.
4. Mark problem `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED` as `RESOLVED`.

### Q15: What exact implementation paths would later be required?
Once approved, the implementation milestone will touch exclusively:
1. `src/vip_fvs/query_authorization.py`: New module implementing record loading, Git blob verification, pre-runtime validation, and runtime space comparison.
2. `src/vip_fvs/cli.py`: Update `_load_query_authorization` to call `require_query_authorization`.
3. `tests/vip_fvs/unit/test_query_authorization.py`: Unit tests validating all 12 contract requirements.
4. `tests/vip_fvs/adversarial/test_query_authority_adversarial.py`: Adversarial tests proving rejection of tampered fields, forged digests, expired tokens, revoked tokens, and replay across all 6 dimensions.
5. `tests/vip_fvs/integration/test_product_index_query.py`: Verification that real-mode query-local succeeds when provided a valid, controller-pinned authorization record.

---

## 6. Schema Specification: `owner-query-authorization.v1`

```json
{
  "$schema": "owner-query-authorization.v1",
  "record_id": "OQA-20261004-QUERY-LOCAL-001",
  "effective_date": "2026-10-04",
  "status": "AUTHORIZED_FOR_QUERY_LOCAL",
  "owner_ruling": {
    "source": "Owner directive in controller session 2026-10-04",
    "purpose": "LOCAL_INDEX_QUERY_VERIFICATION"
  },
  "authority_source": {
    "source_type": "IMMUTABLE_REPOSITORY_RECORD",
    "source_path": "docs/agent-runs/run-20261004-query-local-authority/owner-query-authorization.json",
    "verified_at_commit": "b82649952cc610931077d44c8d5b682fed56cb25",
    "candidate_sha": "b82649952cc610931077d44c8d5b682fed56cb25"
  },
  "authorization": {
    "operation": "QUERY_LOCAL",
    "query": "needle",
    "query_digest": "432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d",
    "target_index": {
      "index_root": "/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/index",
      "generation_id": "generation-0123456789"
    },
    "semantic_space": {
      "space_id": "3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a",
      "model_identity": "google/siglip-base-patch16-224",
      "model_revision": "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
      "weights_sha256": "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"
    },
    "policy_preimage": {
      "allowed_operations": ["QUERY_LOCAL"],
      "local_only": true,
      "model_download_allowed": false,
      "provider_network_allowed": false,
      "revoked": false
    },
    "scope_preimage": {
      "index_root": "/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/index",
      "model_identity": "google/siglip-base-patch16-224",
      "query_digest": "432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d",
      "semantic_space_id": "3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a"
    },
    "policy_digest": "<sha256_of_canonical_bytes(policy_preimage)>",
    "scope_digest": "<sha256_of_canonical_bytes(scope_preimage)>",
    "run_output_boundary": {
      "max_top_k": 50,
      "allowed_output_targets": ["stdout", "json_file"]
    },
    "valid_after": "2026-10-04T00:00:00Z",
    "valid_before": "2026-10-11T23:59:59Z",
    "local_only": true,
    "revoked": false
  }
}
```

---

## 7. Comparison Matrix: Requirements Satisfaction

| # | Contract Requirement | How Design Satisfies It |
|---|---|---|
| 1 | Immutable exact authority-source identity | Pinned by controller overlay via `{path, blob, commit, sha256}`; verified against Git object database. |
| 2 | Proven policy and scope digests | Derived via SHA-256 over `canonical_bytes` of embedded preimages; validated by runtime before model load. |
| 3 | Operation binding | Strictly asserts `record["operation"] == "QUERY_LOCAL"`; rejects all other stages/operations. |
| 4 | Query digest binding | Evaluates `sha256(canonical_bytes(query)) == record["query_digest"]`. |
| 5 | Exact index and generation identity | Verifies both `index_root` path equivalence and engine-reported `generation_id`. |
| 6 | Semantic-space and model identity | Matches `model_identity`, `model_revision`, `weights_sha256` pre-runtime and `space_id` post-runtime. |
| 7 | Authorized run/output boundary | Enforces `max_top_k` and output destinations within defined bounds. |
| 8 | Source revision membership | Bound via generation metadata check where exposed by the semantic index seam. |
| 9 | Current validity, expiry, revocation, local-only | Evaluates UTC ISO timestamp range, `local_only == true`, and repository revocation tombstone. |
| 10 | Pre-runtime authority verification | Complete authority check executes before `_real_runtime` or engine construction. |
| 11 | Runtime-derived semantic-space comparison | After runtime initialization, compares `semantic_space_id(runtime)` against authorized ID. |
| 12 | Replay and substitution refusal | Adversarial suite validates rejection across query, operation, generation, space, candidate, and policy. |

---

## 8. Exact Owner Decision Requested

Approve or revise the following decision:

> **"Approve the Controller-Pinned Git Identity Authority Source Design (Family A) as the approved authority architecture for H3-B05 query-local provenance. Authorize a contract-only Frozen Core amendment (h3-b05-core-v1.0.3) adopting this architecture and unblocking implementation planning. No product source edits or runtime query enablement are authorized until a separate implementation plan is reviewed and authorized."**
