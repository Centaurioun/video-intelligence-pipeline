# Root G Final Implementation Plan — Owner/Coordinator Approval

**Date:** 2026-09-25  
**Reviewed Root-G head:** `7296248c432441acba05c0a41dc558603052f768`  
**Approved spec blob:** `899a40a5fbf4d8195e883bf9b686fab596e80d4e`  
**Approved plan blob:** `c02cc0f70975b50dab8fee9e168a3011bc5359d9`

```
STATUS=ROOT_G_IMPLEMENTATION_PLAN_APPROVED
DESIGN_STATUS=APPROVED
SPEC_STATUS=APPROVED
PLAN_STATUS=OWNER_COORDINATOR_APPROVED

IMPLEMENTATION_AUTHORIZED_BY_THIS_ADJUDICATION=false
NEXT_GATE=EXPLICIT_OWNER_IMPLEMENTATION_AUTHORIZATION
```

## 1. Fresh verification

Independently verified immediately before approval:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G `=7296248c432441acba05c0a41dc558603052f768`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- frozen Root D `=332bce40bae94a636d32e02f82b8467d8ae41645`;
- spec blob remains `899a40a5fbf4d8195e883bf9b686fab596e80d4e`;
- plan blob is `c02cc0f70975b50dab8fee9e168a3011bc5359d9`;
- `src/vip_fvs/real_source_service.py` remains `7840268a5cd7775aeb7c64d09cbdd9a1cfe66058`;
- `src/vip_fvs/real_plan.py` remains `02a5798d97b4133f82b69183137fd052f9717bc6`;
- final plan-only correction touched no product/test/spec path;
- Root-G five-test-path admin amendment remains blob `6e214c304d68eb1a6ce22a0907a3bfa62efbaee3`.

A fresh mechanical checklist over the remote final plan produced 14/14 PASS for the frozen items reviewed in the final correction, including raw-lineage ordering, malformed/missing supersedes RED coverage, invalid prior type coverage, Task-0 start-SHA binding, and the two mandatory code-review controls.

## 2. Final plan findings

The final plan is approved.

No further plan correction is required before owner implementation authorization.

Accepted execution contract includes:

1. Task-0 exact implementation-start SHA and approved-blob preflight;
2. D-PROV-1 locator/probe rational timebase binding;
3. frame-presentation-only endpoint authority;
4. packet and top-level `pts_ticks` non-authority for exact endpoints;
5. duplicate frame-presentation multiplicity preservation;
6. authoritative measured-timebase validation before ReviewBundle publication;
7. exact three fixture edits only;
8. exact decision/revision equality;
9. immediate prior revision semantics for N>1;
10. `prior_revision: EditPlanRevision | None`;
11. construction through existing `gate3.plan.new_revision`;
12. exact loaded-lineage readback semantics;
13. raw sealed lineage validation before Gate-3 construction and plan-digest comparison;
14. load -> `.plan` -> next revision;
15. unchanged CLI surface;
16. code review before completion;
17. verification-before-completion;
18. no merge and no Gate promotion.

## 3. Exact implementation write scope

A future explicit owner implementation authorization may grant Root G writes only to these seven paths.

### Product

1. `src/vip_fvs/real_source_service.py`
2. `src/vip_fvs/real_plan.py`

### Tests

3. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
4. `tests/vip_fvs/unit/test_real_plan_revision_binding.py`
5. `tests/vip_fvs/integration/test_real_source_prepare.py`
6. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
7. `tests/vip_fvs/integration/test_real_preview_cli.py`

The three existing fixture files remain purpose-limited exactly as stated in the approved plan/admin amendment.

No other `tests/vip_fvs/**` path is transferred or writable by Root G.

## 4. Non-authority

This adjudication approves the implementation plan but does **not** itself authorize implementation.

Until the owner sends the separate implementation-authorization prompt:

```
ROOT_G_IMPLEMENTATION_AUTHORIZED=false
PRODUCT_WRITE_AUTHORIZED=false
TEST_WRITE_AUTHORIZED=false
```

No implementation may begin merely from this approval record.

## 5. Next action

The owner may now issue one explicit Root-G implementation authorization bound to:

- start SHA `7296248c432441acba05c0a41dc558603052f768`;
- spec blob `899a40a5fbf4d8195e883bf9b686fab596e80d4e`;
- plan blob `c02cc0f70975b50dab8fee9e168a3011bc5359d9`;
- admin head `41b5db6e677787ec88e0355dd70ea8fff10177db`;
- exact seven-path implementation surface above.

That authorization must preserve all existing no-provider/no-protected-media/no-main-merge/no-Gate-promotion constraints.
