# Gate-0 Revision-8 Review Convergence — Owner-Delegated Architecture Direction

Date: 2026-09-22

## 1. Provenance and scope

During moderator convergence, the owner/user responded:

> "Ne gerekiyorsa onu yapalım. Sorun değil. Yani sen burada yöneteceksin. Çözüm neyse oradan devam edeceğiz."

This record does not claim cryptographic owner attestation. It records the explicit conversational delegation that the moderator may choose the necessary resolution path for the three architecture-decision findings identified in the independently reviewed Revision-8 candidate.

Frozen failed review subject:

- commit: `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- spec blob: `db7436be7e538fb2d1dc401db900109567c45cd7`

Moderator consolidated finding register:

- branch: `review/gate0-rev8-moderator-convergence-v1`
- commit before this record: `bf2bcd577a7471639e70eb386d17bf5ad805fc9d`
- register blob: `117279f3e8a5783a43eb5202190a0df77913d269`

This authority is limited to preparing one corrected successor specification candidate and the minimum durable architecture-ruling update needed to represent the decisions below. It is not implementation authorization and does not authorize modification or execution of the implementation plan.

## 2. Selected architecture decisions

### AD-R8-01 — lawful N5/S8 event-time subject

Select a two-surface model that preserves operational truth and privacy:

1. The verifier-owned, generation-scoped, sealed signed application produced at N4a is the lawful **event-time operational subject** for N5's `codesign -d --entitlements :-` extraction.
2. That sealed signed application is transient and verifier-controlled. It is not caller-selected, producer-selected, or a tracked evidence home.
3. Commit B remains the durable privacy-reduced seal/projection and identity anchor. B does not need to contain the complete signed application.
4. Exact `S8_VERIFIER_EXTRACTION_BYTES` captured by N5 are retained byte-exact into S13 and become the lawful durable subject for later B1 re-measurement.
5. Later repository-only audit must not claim to re-execute `codesign` from B. It verifies retained exact S8 plus the retained B projection and bindings.
6. The optional payload→S8 transform remains non-load-bearing unless separately redesigned and approved.
7. Full signed-app tracked retention remains prohibited.

The successor specification must reconcile P6/N5/Tier-1 wording so “B alone” applies only where durable repository verification actually uses B, not to the event-time operational `codesign` extraction.

### AD-R8-02 — non-personal canonical execution-root model for exact S1

Preserve exact renderer-input evidence without retaining a concrete personal home path:

1. A Generation-B-capable execution must use verifier-controlled canonical absolute execution roots whose serialized values contain no concrete local username or user-home prefix.
2. The renderer must actually consume those canonical absolute paths. Evidence is not redacted after consumption.
3. S1 remains the byte-exact renderer-effective object and may still contain absolute paths, but only paths satisfying the non-personal canonical-root rule.
4. A generation whose renderer-effective S1 contains a concrete personal local-user/home prefix fails closed before tracked evidence is committed.
5. The mechanism may be a verifier-controlled staging/worktree/scratch alias or equivalent canonical path arrangement, but the successor design must state one deterministic contract rather than leaving a choice to runtime producers.
6. This decision does not authorize protected/archive-media execution and does not make scratch a durable evidence home.

The remediation author must choose the minimum deterministic representation/execution rule that works with the existing local-first architecture and does not introduce a producer-selectable alias or privacy bypass.

### AD-R8-03 — P17 design-record digest/reference uses existing P20 Mode A

Remove the mode-less exemption.

1. P20 remains exactly two modes.
2. P19 remains exactly four reference classes.
3. The authority design-record reference continues to resolve through existing `AUTHORITY_DESIGN_RECORD_REFERENCE` arm (d).
4. The P17 design-record byte digest recorded in S10/S11 is treated as ordinary Mode-A retained-object evidence because its exact authority-record preimage is an immutable tracked repository object resolvable through the existing arm-(d) authority tuple.
5. No third P20 mode, no fifth P19 class, and no producer-selected retention exemption is authorized.
6. Tier-1 row 16 and all retention prose/checks must agree with this exactly-one-mode treatment.

If exact existing wording makes item 4 impossible without changing arm-(d)'s declared mechanics, the remediation author may minimally clarify arm (d) so the immutable design-record bytes and their digest are resolved together under the same existing authority reference class. That clarification must not create a new reference class or broaden runtime authority.

## 3. Required non-architecture blocker closure

The same successor candidate must also close:

- CR-01 — N4a→N4b event-provenance continuity must be mechanically gated so N4b cannot pass by recomputing/replaying/injecting matching scalar values instead of serializing the same invocation's N4a measurements.
- CR-02 — stale internal section references.
- CR-03 — S3 schema/consumer closure mismatch, including `target_safety_validation_ref` and the unsupported `argv` consumer claim.
- CR-04 — V-20 must declare its deterministic placeholder token set.

## 4. Authority boundaries

Authorized now:

- one exclusive remediation author;
- one new successor Revision-8 candidate on a new isolated branch;
- edits to the Gate-0 recovery Evidence-DAG specification;
- minimum corresponding update/new durable architecture ruling needed to represent AD-R8-01..03;
- remediation-run documentation and self-verification;
- static/read-only repository inspection.

Not authorized:

- implementation or code changes;
- implementation-plan modification, approval, or execution;
- target-Mac build/sign;
- Generation B execution;
- live Stage B;
- provider/model calls or downloads;
- protected/archive-media execution;
- runtime-policy ALLOW;
- Gate promotion;
- canonical-main integration;
- destructive Git operations.

## 5. Required terminal state

The remediation author must stop after freezing a new candidate commit/blob and self-verifying it for independent targeted re-review.

Required terminal label:

`READY_FOR_INDEPENDENT_REV8_REMEDIATION_REVIEW`

The remediation author must not certify its own candidate.
