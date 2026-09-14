# Gate-3 Schema Instructions

Scope: `schemas/gate3/**`.

Read repository root `AGENTS.md`, the frozen Gate-3 design, and `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`.

- Canonical shared contracts are read-only unless separately authorized.
- Restore Gate-3 Appendix-A record shapes; do not invent new architecture or silently rename frozen fields.
- Required/optional fields, vocabularies, conditionals, provenance fields and evidence states must match governing authority.
- Schema changes must have positive and negative conformance tests.
- Repaired FR-03/04/06/08/11/14 record shapes must be reflected consistently.
- Do not use schema validation to manufacture evidence or silently upgrade `NOT_OBSERVED`.
- Do not broaden provider/model/production authority.
