# Shared Contract Epoch Registry Design

**Status:** DRAFT / planning-only. This document defines a coordination concept for future multi-controller execution; no live registry is activated yet.

## 1. Problem

Multi-controller branches can be textually disjoint while semantically coupled through shared project contracts. Examples include identity semantics, typed timing, policy/authorization, evidence/status vocabularies, and common artifact references. Git path conflict detection alone cannot prove a stale controller is safe to integrate.

## 2. Design goal

Create one small machine-readable registry plus human-readable rationale that lets controllers declare exactly which shared contract epochs they consume. A candidate built against an older epoch is automatically considered stale for affected tasks even if its changed files do not overlap the contract file.

## 3. Proposed files after activation

```text
docs/architecture/shared-contract-epochs.json
docs/architecture/SHARED_CONTRACT_EPOCHS.md
```

The JSON is machine-readable authority for orchestration checks. Markdown explains rationale/history and links to decisions/specs.

Do not create these on canonical main until the design is approved and reconciled after Issue #12.

## 4. Registry shape

Illustrative schema:

```json
{
  "registry_version": 1,
  "canonical_sha": "<sha at registry publication>",
  "contracts": {
    "identity-provenance": {
      "epoch": 3,
      "digest": "<sha256>",
      "owner": "SHARED",
      "authority_paths": [
        "docs/architecture/CANONICAL_CONTRACTS.md"
      ],
      "implementation_paths": [
        "src/..."
      ],
      "consumers": ["G0", "G1", "G2", "G3"]
    }
  }
}
```

The `digest` is computed from canonical ordered content identifiers for the authority/implementation paths named by that contract, using a verifier-defined rule. Do not hand-maintain arbitrary digests without a reproducible script.

## 5. Initial contract families to consider

Exact paths/owners are finalized after Issue #12, but likely families are:

1. `identity-provenance`
2. `evidence-status`
3. `typed-time-domains`
4. `policy-authorization`
5. `source-preservation`
6. `artifact-reference-envelope`
7. `gate-promotion-semantics`

Not every shared library file needs its own contract. Registry entries exist only where semantic change can invalidate another controller's work.

## 6. Task binding

Every controller task receipt records:

```text
shared_contracts_consumed:
  identity-provenance: 3
  typed-time-domains: 2
  policy-authorization: 5
```

Before accepting a milestone, Portfolio Integrator compares these epochs with current registry values.

Outcomes:

- all equal → continue normal candidate verification;
- one changed but task does not semantically depend on it according to its declared dependency set → task declaration is inconsistent; stop and fix declaration rather than waive manually;
- consumed epoch differs → `STALE_REVALIDATION_REQUIRED`;
- contract unknown/unregistered → blocker until ownership is resolved.

## 7. Contract change workflow

A controller cannot increment an epoch unilaterally.

Proposed process:

```text
controller discovers need for shared change
        ↓
create shared-contract change task
        ↓
brainstorm/design if interface semantics change
        ↓
owner implements/tests/reviews change
        ↓
Portfolio Integrator verifies impact set
        ↓
registry epoch increments + digest updates
        ↓
affected active tasks/milestones marked stale
        ↓
controllers revalidate or respawn only affected work
```

The old epoch remains in Git history and decision notes; no history rewriting.

## 8. Shared-contract owner

Default owner role: `SHARED`, coordinated by Portfolio Integrator or a dedicated short-lived shared-contract controller.

Gate controllers consume shared contracts read-only unless explicitly assigned the shared-contract task.

This prevents Gate 1 and Gate 3 from independently inventing competing representations of the same timing/evidence concept.

## 9. Stale-base check combines paths + epochs

Candidate integration uses both mechanisms:

### Path intersection

Compare canonical changes since candidate `base_sha` with candidate `dependency_paths` and `write_paths`.

### Epoch comparison

Compare every `shared_contracts_consumed` value with current registry.

Candidate can avoid revalidation only when **both** checks are clean.

## 10. Verification script idea

After design approval, prefer a small deterministic verifier rather than manual inspection. Potential future command:

```text
python scripts/verify-controller-milestone.py \
  --receipt <receipt> \
  --registry docs/architecture/shared-contract-epochs.json \
  --current-sha <sha>
```

It would report:

```text
PATH_INTERSECTION=PASS|STALE
CONTRACT_EPOCHS=PASS|STALE|UNKNOWN
WRITE_OWNERSHIP=PASS|CONFLICT
AUTHORIZATION=PASS|BLOCKED
RESULT=ACCEPTABLE_FOR_REVIEW|STALE_REVALIDATION_REQUIRED|BLOCKED
```

Do not implement this script before the design is approved; it is listed to make the registry mechanically enforceable rather than prose-only.

## 11. YAGNI limit

Do not turn this registry into a generic dependency service, distributed lock manager, event bus, or schema registry platform. It is a small project coordination artifact whose only job is to prevent semantic stale integration across concurrent controllers.

## 12. Open items for post-Issue-12 reconciliation

- exact shared contract list;
- exact authority and implementation paths after current Gate-0 work;
- whether `gate-promotion-semantics` should be one cross-gate contract or gate-specific authority;
- digest canonicalization algorithm;
- exact receipt schema and verifier path;
- whether portfolio integration creates registry updates on `main` directly or through a dedicated shared controller milestone.
