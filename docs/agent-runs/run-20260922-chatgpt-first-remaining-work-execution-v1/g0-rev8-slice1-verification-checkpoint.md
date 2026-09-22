# Gate-0 Revision-8 Slice-1 Verification Checkpoint

Date: 2026-09-22

## Verified state

- Revision-8 branch: `chatgpt/gate0-evidence-dag-spec-revision8-v1@ab865f292e41d88da7f779c36e0e90a7b5eb2516`
- Slice-1 spec correction commit: `557f36d48189b36b9bbd55afcbf89f58580e4c79`
- Current Revision-8 draft spec blob: `1b486ec36bb443a4ecbdd505179d6526bd14c752`
- Gate-0 controller base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`

The branch is exactly at the reported head. Since Phase 1, exactly two commits were added: one spec correction and one Slice-1 verification memo. Slice-1 reports and repository diff confirm header/§1/§2 changes only; §3 onward remained byte-identical for that slice. The implementation plan remained unchanged.

## Next bounded edit

Slice 2 is limited to graph/stage/S9-schema/retention mechanical consequences of owner-approved B+D1:
- TABLE-NODES S1/S9 wording;
- edge echo 28→29;
- N4/N4a/N4b boundary measurement/serialization law;
- add S9⟸S1 / RECORDS_IDENTITY without changing node/rank topology;
- S9/identity.json closed n4a_boundary_primitive schema;
- identity.json computed-size claim must be recomputed or removed/qualified, never fabricated;
- S9 identity/re-verifiability wording;
- §9.2 sign-boundary retrospective evidence wording;
- §9.5 Mode-A classification for the two N4a commitments.

Predicates, Tier-1 tables, verification-check table, failure-code table, implementation plan, and freeze remain out of scope for Slice 2.
