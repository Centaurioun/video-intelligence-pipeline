# Epoch 4 Template — I: Isolated Integration V1

**Activation:** DORMANT_CONDITIONAL  
**Mode:** CONTROLLED INTEGRATION WRITER — NEVER CANONICAL MAIN

## Entry

Require:
- immutable selected candidate heads;
- accepted H remediation candidate if H was required;
- explicit integration order;
- isolated integration branch name;
- current integration authority.

No canonical-main authority is implied.

## Mission

Assemble the selected frozen candidates/remediation into one isolated integration candidate, preserving history where appropriate and applying only approved conflict resolutions.

## Rules

- fetch all candidate refs before integration;
- verify no candidate moved;
- integrate in dependency order;
- no force push;
- no automatic conflict choice;
- conflicts outside approved F/H resolution cause a new Problem and stop that integration node;
- never edit canonical main;
- do not delete source branches/worktrees.

Run combined regression/verification appropriate to all integrated capabilities.

## Six cycles

1. immutable candidate identity;
2. ancestry/order;
3. conflict/resolution traceability;
4. combined contracts/safety;
5. combined regression/resource;
6. integration-candidate freeze + independent review.

## Terminal

Success:

`I_INTEGRATION_CANDIDATE_READY_FOR_OWNER_DECISION`

Return integration branch/head, constituent SHAs, combined verification, Problems, and explicit statement that canonical-main integration remains an owner decision.
