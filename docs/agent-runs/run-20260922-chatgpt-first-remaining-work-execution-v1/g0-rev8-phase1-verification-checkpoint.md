# Gate-0 Revision-8 Phase-1 Verification Checkpoint

Date: 2026-09-22

## Verified repository state

- Revision-8 author branch: `chatgpt/gate0-evidence-dag-spec-revision8-v1@405d0240d8d8fb79d8af459d0df37962fbed0d7b`
- Gate-0 controller base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Canonical main observed: `12e3b199591511f46c9e885008ad69237f462fb7`
- Certified Revision-7 subject: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Revision-7 blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

## Phase-1 outputs verified

- successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
- revision delta map:
  `docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/revision8-delta-map.md`

The branch head matches the reported head. Revision-7 spec and the implementation plan remain unedited at this checkpoint.

The successor ruling records the owner-approved `G0-N4A-OPTION-B-D1` delta:
- no new node;
- N4a primitive absorbed into existing S9/identity.json;
- verifier-measured S1/S2 SHA-256 + octet-count commitments;
- S7 remains exact-preimage home;
- S9⟸S1 edge required;
- P3a/P3b/P4 truth conditions preserved;
- Tier-1 rows 2/4 require phase/evidence-source clarification;
- no new P20 mode, P19 class, privacy widening, or failure code.

## Next bounded editing sequence

To minimize timeout and accidental scope widening:

1. Slice 1: spec header + §1 + §2 authority/provenance only.
2. Slice 2: graph/stage/S9 schema/retention mechanical consequences.
3. Slice 3: P3a/P3b/P4 evidence-source wording + Tier-1 rows 2/4/19 + directly dependent verification checks.
4. Cross-slice static consistency review.
5. Freeze only after all slices and verification pass.

No implementation-plan edit is authorized during these slices.
