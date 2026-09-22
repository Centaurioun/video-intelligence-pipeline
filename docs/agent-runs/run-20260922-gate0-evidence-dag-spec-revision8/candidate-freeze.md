# Revision-8 Candidate Freeze

**Run:** `run-20260922-gate0-evidence-dag-spec-revision8`  
**Record class:** forward-only candidate-freeze record  
**Freeze status:** `CANDIDATE_FROZEN_FOR_INDEPENDENT_REVIEW`

## Frozen review subject

- candidate commit SHA: `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- candidate specification path:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- candidate specification blob: `db7436be7e538fb2d1dc401db900109567c45cd7`
- final spec-correction commit: `04716665ceadd75c802d0833027c60aeb5fd74f0`
- author-verification memo at the candidate commit:
  `docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/author-final-verification.md`
- branch: `chatgpt/gate0-evidence-dag-spec-revision8-v1`

**Exact independent-review subject:** repository commit
`e70b46aa3607d8719f06eecb0828f53b066ace0d`, with the canonical specification at the path above resolving
to blob `db7436be7e538fb2d1dc401db900109567c45cd7`.

The specification is not to be edited on that frozen subject. Any later remediation requires a new
successor commit/blob and a new review subject; it must not rewrite this freeze record.

## Predecessor

- certified Revision-7 commit:
  `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- certified Revision-7 specification blob:
  `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

## Successor design authority

- path:
  `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
- decision-record id:
  `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22`
- ruling blob at the frozen review subject:
  `82f035fbe45f4af99a72174b7af7bdb54609789e`
- approved architecture amendment:
  `G0-N4A-OPTION-B-D1`
- preserved predecessor authority:
  `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`

## Owner approval provenance

Explicit owner architecture approval is repository-recorded at:

`docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md`

under:

`planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`.

This is repository-recorded explicit approval. **No cryptographic owner attestation is claimed.**

## Certification and authorization state

**Independent Revision-8 certification has NOT yet occurred.** This freeze only creates one immutable
candidate for fresh independent review.

It does not authorize:

- implementation;
- implementation-plan modification or execution;
- build/sign;
- Generation B;
- live Stage B;
- provider/model calls;
- runtime policy;
- protected/archive-media execution;
- Gate promotion;
- canonical-main integration.

Author-side verification status at the frozen subject is
`READY_FOR_INDEPENDENT_REV8_REVIEW`; that is a handoff state, **not** certification.
