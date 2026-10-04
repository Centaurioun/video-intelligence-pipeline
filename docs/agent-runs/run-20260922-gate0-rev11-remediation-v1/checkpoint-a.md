# Gate-0 Revision-11 Remediation — Checkpoint A

**Run:** `run-20260922-gate0-rev11-remediation-v1`  
**Role:** `G0_REV11_REMEDIATION_AUTHOR`  
**Branch:** `chatgpt/gate0-rev11-review-remediation-v1`  
**Exact base:** `47f4456ef813c081f26297237a0801358b5da7fe`

## A.1 Factual base verification

The branch was created from the exact failed Revision-10 review subject, not from the later freeze record,
a reviewer branch, or the moderator branch.

Re-resolved objects before authoring:

- failed Revision-10 specification blob:
  `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`;
- root ruling blob:
  `8259d48aac1bac40878a5288fc70e95f353431ac`;
- B+D1 ruling blob:
  `82f035fbe45f4af99a72174b7af7bdb54609789e`;
- Revision-8 convergence ruling blob:
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- failed Revision-10 successor ruling blob:
  `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`;
- frozen recovery implementation-plan blob:
  `827ad4e19f56812562dc93376a36f33204800a8d`;
- current moderator convergence blob:
  `8003799e84682e11945b48dd6c2ad7d350c4d59c`;
- live Gate-0 controller:
  `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`;
- canonical `main` at this checkpoint:
  `12e3b199591511f46c9e885008ad69237f462fb7`.

The live pre-integration controller does not yet contain the Revision-11 ruling; no contrary claim is made.

## A.2 Review evidence consumed completely

All three frozen RR10 lane memos were read in full:

- RR10-1, blob `1ff8e932f5a68270c6256304c4620dce862dd2e4`;
- RR10-2, blob `88f85a9ee96e64b1f610bd3f4e44e20a0422abec`;
- RR10-3, blob `e359352fa5bd45c514d16d523f45e0cb54ffc1b8`.

The current moderator convergence at
`review/gate0-rev8-moderator-convergence-v1@778079793affc04dfefd41f90b2da18fbd0ee41a`
was read in full at required blob
`8003799e84682e11945b48dd6c2ad7d350c4d59c`.

The author independently evaluated the findings rather than copying remedies blindly. The four material
findings are reproducible from the failed candidate:

1. the failed successor ruling lacks formal `supersedes` and `authority` fields;
2. the sentinel test is not mechanically bound to the exact production post-measurement core;
3. production activation surfaces do not mechanically prove the oracle unreachable;
4. dependency-list population/cardinality remains producer-selectable.

No new architecture decision or C² contradiction was found.

## A.3 Existing implementation context observed, not adopted as authority

Static inspection of the existing Stage-B scripts confirms that
`stage-b-discover-host.py` derives tool/Python dependency-root lists from exact host tool/runtime
subjects using `otool`, tree traversal and deterministic sorting, while
`stage-b-render-entitlements.py` appends those lists to the read-only entitlement set.

That behavior is factual implementation context only. Revision-11 will not elevate producer-written raw
discovery into normative truth. The specification remedy instead makes event-time dependency
membership/cardinality/order verifier-derived before S1 freeze under one closed deterministic
discovery/materialization contract.

No script was modified or executed.

## A.4 Authority correction mapped

The new ruling at
`docs/gates/gate0/rulings/2026-09-22-rev10-independent-review-remediation-design-ruling.md`:

- has its own decision-record id;
- formally names the root decision-record id in `supersedes`;
- declares design authority at least equal in class to the root design authority;
- records the existing explicit owner/user architecture/specification delegation reflected in the
  moderator convergence;
- claims no cryptographic owner attestation;
- preserves the full root → B+D1 → Revision-8 → failed Revision-10 ruling → moderator → Revision-11
  chain;
- keeps the failed Revision-10 ruling immutable historical evidence;
- carries no implementation/runtime authorization.

## A.5 Checkpoint disposition

`CHECKPOINT_A_READY_FOR_COMMIT=YES`

This checkpoint is authoring evidence only, not independent certification.
