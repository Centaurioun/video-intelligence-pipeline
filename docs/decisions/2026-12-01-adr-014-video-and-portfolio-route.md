# ADR-014: VIDEO qualification and controlled portfolio route

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Decision ID:** VIP-G02-ADR-014  
**Scope:** Accept reported VIDEO mode with limitations; complete two targeted VIDEO tests and schema-v2 retrieval checks; use the specified connector-based publication procedure only after its conditions are met.

## Ruling

- The reported VIDEO implementation is consistent with ADR-002. Persistent-engine, discovery-layer and generated-video CLI evidence is an appropriate qualification combination.
- Complete two focused VIDEO regressions: (1) one source with many high-scoring samples must not suppress other eligible sources in final video-level ranking; (2) tied best samples within one source must select a deterministic representative under canonical ordering. Then complete schema-v2 trust-boundary tests.
- Portfolio integration has the highest coordination priority. The GitHub connector's tree, commit, guarded-ref, comparison, file-retrieval and workflow-inspection capabilities are available. Prefer atomic tree/commit publication followed by a guarded non-force ref update, never force.
- Before any publication, positively establish prior writer/controller inactivity through supported Codex session mechanisms and record the current root as sole writer. Recheck the remote head immediately before publication. A guarded ref update does not replace exclusive ownership.
- Freeze an immutable candidate, reconcile all changed existing files against exact remote blobs, review the actual implementation/test diffs independently, create a tree based on the full verified remote tree (never reconstruct the repository from the partial snapshot), verify the parent/tree/paths/content, then perform the expected-head ref update and exact-head qualification.
- If sole ownership cannot be established, retain the publication hold and submit actual bounded diffs to the Architect while preserving the archive. No canonical-main merge, production promotion, protected archive operation or dependency installation is authorized.
- Once retrieval qualification is complete, prioritize fixture-tested T5 EG2 compatibility admission. Collections and Index Manager may proceed independently. Native MCP transport remains blocked on its existing SDK prerequisite; no new install authorization is inferred.
- Campaign remains active; terminal closure is not approved.

## Evidence

The ruling was returned in the designated authenticated Architect conversation after review of the local report. The Architect independently confirmed PR #331 remains open, draft and unmerged at the reported checkpoint. The 106-file successor archive and local tests remain Codex-reported and were not independently inspected by the Architect.
