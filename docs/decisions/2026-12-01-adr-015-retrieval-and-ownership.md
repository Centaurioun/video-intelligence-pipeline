# ADR-015: Retrieval qualification and controller release

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Decision ID:** VIP-G02-ADR-015  
**Scope:** Accept reported T2c-R01/R02 and negative schema-v2 attestation cases; continue T5 EG2 representation admission. Keep publication on hold until the prior controller and delegated writers explicitly release integration authority.

## Ruling

- T2c-R01 sample saturation and T2c-R02 deterministic tied representative are accepted as bounded local qualification, together with duplicate occurrence preservation.
- Missing and incorrect pinned schema-v2 attestation refusals are accepted as reported. Valid attestation acceptance, generation/context-change refusal and consolidated independent review remain pending.
- Existing schema-v2 trust-boundary tests should be completed during consolidated qualification. Primary functional effort advances to T5 EG2 admission; independent READY work may continue.
- `notLoaded`, idle status, an unchanged branch, archival or interruption do not establish controller release. Inspect the exact prior root, delegated writers, Goal status and handoff; a read-only closeout request may seek explicit release but must not resume implementation. Preserve unresolved writer assignments.
- The supported Codex APIs do not expose one status field proving that every controller in a delegated hierarchy released project-specific write authority. If the bounded closeout does not establish release, retain `BLOCKED_BY_VERIFIED_OWNERSHIP_PREREQUISITE` and seek narrow Owner-level intervention. Do not clear Goals, terminate processes, archive threads or invent an administrative bypass.
- Candidate-to-remote reconciliation and independent review remain READY without publication authority. Preserve the candidate and do not mutate the controlled branch unless every ADR-014 precondition is met.

## Evidence

The ruling was returned in the designated authenticated Architect conversation. The Architect independently confirmed PR #331 remains open, draft and unmerged at `137fb38de6527ddfda81a7fef52f3676560322a2`. The 107-entry source-only candidate and local tests were not independently inspected or reproduced by the Architect.
## Follow-up — VIP-G02-ADR-017: recovery remediation closeout

**Disposition:** `ACCEPTED_WITH_LIMITATIONS_CONTINUE`  
**Recovery remediation:** `CLOSED_LOCALLY`  
**Campaign:** active; primary frontier returns to T5 EG2 admission.

The recovery journal now marks an indexing operation complete only when the result has one of the canonical successful dispositions (`INDEXED`, `SKIPPED_UNCHANGED`, or `REUSED_DUPLICATE`) and no associated error. `FAILED`, `REFUSED`, unknown, absent, future, or successful-with-error outcomes fail closed. Dependent removals remain deferred unless a replacement completed successfully. Error details from structured results are not persisted.

The focused regression suite reports 14 passed; two authorization-preflight cases were deselected because the available environment lacks `jsonschema`. Python compilation passed. The representation-admission unit suite separately reported six passed, and the synthetic smoke workflow selection now includes that suite. These are local synthetic results; independent reproduction and hosted CI qualification remain pending. No dependency was installed and no remote mutation occurred.

ADR-017 directs no further standalone recovery work absent a new concrete defect. Remaining preflight and interruption tests stay in the consolidated qualification backlog. This ruling does not qualify the existing private EG2 index or authorize publication.

## Follow-up — VIP-G02-ADR-018: synchronous lifecycle safety

**Disposition:** `ACCEPTED_WITH_LIMITATIONS_CONTINUE`  
**Local recovery boundary:** `CLOSED_WITH_PENDING_INTEGRATION_QUALIFICATION`

The Architect confirmed a second fail-open path in `multi_source_lifecycle.py`: unknown, absent, or successful-with-error indexing callback results could be treated as completed replacements before old-location removal. The snapshot source matched pinned baseline blob `96ed5a2f109f24572a24f96701a57054e70a41de` before the correction. The path now requires one of the three canonical success dispositions and no result error; otherwise linked removals are deferred with sanitized outcomes.

The exact pinned baseline integration test file was restored at blob `bf6561688e56a67129a887d96451b4a23b605cd9` without overwriting or reconstructing its existing tests. A separate three-case regression covers absent, unknown, and successful-with-error results. The new regression passed 3 tests; the canonical lifecycle suite plus the added regression passed 13 tests with 2 preflight cases deselected locally because `jsonschema` is unavailable. The recovery journal suite passed 14 with its same 2 preflight cases deselected; representation admission passed 6; compilation passed. Hosted workflow selection retains both preflight cases and includes the new lifecycle test.

The Architect closes the bounded local recovery workstream while retaining canonical lifecycle qualification, dependency-blocked preflight tests, T5-R01 interruption-after-side-effect coverage, consolidated independent review, and exact-head hosted CI in the qualification backlog. No claim of archive-scale reliability, EG2 index qualification, or publication readiness is made.


## Follow-up — VIP-G02-ADR-019: representation admission lifecycle

**Disposition:** `ACCEPTED_WITH_LIMITATIONS_CONTINUE`  
**Implementation planning:** `AUTHORIZED`  
**Scope:** Synthetic pre-index admission, isolated candidates, workspace activation, rollback, and shared retrieval integration.

- Keep `decide_representation_admission()` as the evidence compatibility component; add a separate coordinator that runs before indexing and returns reuse, build, adaptation qualification, insufficient evidence, or refusal.
- Bind requests to canonical semantic space, supported sampling policy, source revision/digest, selected stream, native timing, manifest/inventory evidence, and authorization. Missing legacy provenance stays `INSUFFICIENT_EVIDENCE`; do not reconstruct defaults or attach current provenance to historical vectors.
- Preserve canonical generation storage, schema-v2 attestation and write permits. Incompatible semantic spaces require separate physical index roots. Compatibility, build completion and activation remain distinct.
- Add a minimal standard-library SQLite catalog at trusted workspace level, with a logical slot, monotonic activation epoch, active and previous candidate, semantic/generation/build identity, manifest and attestation digests, committed row/byte geometry, and trusted internal root identity. Candidate identity must distinguish builds sharing a deterministic generation specification.
- Activation and rollback revalidate the candidate through the canonical trust path under supported generation locks, then use one SQLite compare-and-swap transaction. Stale epochs refuse. Rollback freshly verifies the prior candidate and increments the epoch. A caller-supplied digest is insufficient without verified attestation and an internal trust verifier authenticating reviewer authority; the existing review-attestation writer records reviewer identity but does not authenticate it.
- Bind catalog candidates to their activation slot, exact source-manifest digest, and persisted source/sample/native-timing identity in addition to generation evidence. Catalog-selected retrieval revalidates these bindings. Activation epoch participates in discovery-reference scope so switching away and back invalidates old references. Explicit-spec legacy retrieval remains available.
- Interrupted or incomplete builds remain inactive. Do not auto-delete, repair, replace, or roll back generations at startup. SQLite pointer atomicity does not imply a transaction across generation databases or filesystem artifacts.
- Synthetic tests only. No real EG2 inference, private index access, model acquisition, production activation, destructive migration, or remote publication is authorized.

**Evidence:** The ruling was returned in the designated authenticated Architect conversation on 2026-12-01. The candidate implementation and tests remain unpublished and require independent review and exact-head hosted qualification.

## Follow-up — VIP-G02-ADR-020: pinned local attestation trust

**Disposition:** `ACCEPTED_WITH_LIMITATIONS_CONTINUE`  
**Selected:** owner-managed local trust configuration loaded at trusted process startup  
**Scope:** Synthetic-only catalog admission, activation verification, and optional catalog-selected retrieval.

- Use a strict, bounded, versioned owner-managed JSON file with `schema_version: 1`, `scope: SYNTHETIC_ONLY`, `workspace_id`, and an `approved_attestations` list binding exact attestation SHA-256, expected reviewer label, generation ID, and semantic-space ID. The example values in the Architect ruling are placeholders, not approvals.
- The trusted startup option may select the config file. CLI, GUI bridge and independent MCP server may inherit the same immutable process trust context. Search requests, MCP arguments and JSONL operations cannot supply or modify it.
- Missing config means no catalog-selected operation. Invalid config fails closed. Reject duplicate/conflicting entries, wildcards, directory autodiscovery and automatic approval of newly written attestations. A changed trust policy requires a trusted restart and invalidates old transient references.
- Keep four distinct facts: artifact integrity, exact-digest policy approval, reviewer-label consistency, and reviewer authenticity. Authenticity remains `NOT_ESTABLISHED`; use `TRUSTED_BY_PINNED_LOCAL_POLICY`, not `AUTHENTICATED_REVIEWER`.
- Preserve explicit-spec workflows. Catalog-selected discovery must reach the shared persistent-index search path. Ordinary read-only MCP tools must not mutate trust lists, approve attestations, activate, or roll back. Activation/rollback remain separate administrative operations.
- Synthetic fixtures may deliberately approve synthetic attestations; they are not a production trust bootstrap. No private attestation approval, production activation, protected-index access, or new dependency is authorized.

**Required qualification:** positive approved digest; unapproved digest refusal; changed artifact refusal; reviewer/generation/space/workspace mismatch refusal; request trust override refusal; missing/malformed config disables catalog selection; trust restart invalidates references; activation and rollback revalidate trust; catalog-selected retrieval reaches persistent search.
