# Epoch 4 Template — F: Resolution Design V1

**Activation:** DORMANT_CONDITIONAL  
**Mode:** DESIGN ONLY

## Entry

Require a completed Epoch-4 E convergence-analysis artifact set with exact immutable candidate heads.

## Mission

Design the smallest coherent reconciliation for material conflicts found by E.

Do NOT write product code.
Do NOT merge candidates.
Do NOT silently choose the newest branch.

For each conflict, determine whether to:
- take candidate A semantics;
- take candidate B semantics;
- preserve both behind explicit interfaces;
- build a fresh reconciled semantic;
- retire a superseded behavior;
- defer a nonblocking issue with a trigger.

Record rejected alternatives and why.

## Design requirements

Specify:
- authoritative behavior;
- exact contracts;
- affected paths;
- tests that would prove reconciliation;
- migration/compatibility impact;
- Problem dispositions;
- integration order;
- authority needed for H;
- rollback/recovery boundary.

If the reconciliation changes architecture/interfaces, follow Superpowers brainstorming and write a reviewable design/spec.

## Six cycles

1. evidence fidelity to E;
2. resolution coverage;
3. interface/type consistency;
4. safety/authority/evidence semantics;
5. minimality/convergence effort;
6. adversarial alternative review.

## Terminal

`F_RESOLUTION_DESIGN_READY_FOR_OWNER_REVIEW`

Stop for owner approval before H.
