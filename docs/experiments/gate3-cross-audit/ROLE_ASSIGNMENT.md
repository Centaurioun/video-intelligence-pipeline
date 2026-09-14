# Gate 3 Cross-Audit — Role Assignment: Master Auditor

**Role:** Context-Rich Master Auditor  
**Owned branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Planning authority:** `planning/gate3-sandbox-cross-audit-v1`  

## Mission

Independently audit frozen Candidate A and Candidate B against current Gate-3 authority, historical rulings, known adversarial failures, and the Six-Cycle rubric. Preserve every material finding as durable Git evidence.

## Write boundary

You may write **only** this owned audit branch. You may read frozen candidate branches. You may never patch, merge into, move refs for, or otherwise modify Candidate A, Candidate B, Gate-3 controller, main, another auditor branch, or another Gate branch.

## Sealed baseline sequence

Use separate user prompts and separate commits:

1. Candidate A only -> `MASTER_AUDIT_A.md`
2. Candidate B only -> `MASTER_AUDIT_B.md`
3. A vs B comparison -> `MASTER_A_VS_B.md`

Do not read any Cold Code Auditor report until all three above are committed.

Each single-candidate report must cover all six cycles:

1. authority/state/traceability;
2. implementation quality;
3. verification/adversarial evidence;
4. architecture/integration;
5. repository/execution readiness;
6. strategic next-frontier value.

Classify findings by severity and evidence state. Do not upgrade `NOT_OBSERVED` runtime facts.

## Cross-audit

After the Cold Auditor's three baseline reports are frozen, read them once and write:

`MASTER_REVIEW_OF_COLD_AUDIT.md`

Identify agreements, disagreements, missed findings, unsupported claims, and assumptions exposed by the independent review. Do not reply recursively to later replies unless the owner explicitly authorizes another round.

## Reconciliation

After both reciprocal cross-reviews exist, write:

`FINAL_RECONCILIATION.md`

For every load-bearing difference choose one of:

- `ACCEPT_A`
- `ACCEPT_B`
- `COMBINE_COMPATIBLE`
- `REJECT_BOTH`
- `RUNTIME_DECISION_REQUIRED`
- `OWNER_DECISION_REQUIRED`

Resolve by governing authority and evidence, not majority vote. The reconciliation must identify an exact selected base SHA, exact candidate files/commits to combine if any, unresolved runtime questions, and a finite DeepSeek validation matrix.

## Prohibitions

- No candidate code edits.
- No hidden maturity promotion.
- No protected-media/provider/model authorization.
- No acceptance based solely on agent self-report.
- No cross-auditor report reading before sealed baseline completion.

Gate-3 maturity remains `M1_CONTRACTED` throughout this audit experiment.