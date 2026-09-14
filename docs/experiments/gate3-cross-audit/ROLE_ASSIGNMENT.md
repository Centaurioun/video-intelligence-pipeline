# Gate 3 Cross-Audit — Role Assignment: Cold Code Auditor

**Role:** Fresh Independent Cold Code Auditor  
**Owned branch:** `audit/gate3-cold-code-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Planning authority:** `planning/gate3-sandbox-cross-audit-v1`  

## Mission

Provide a fresh-context, independent audit of frozen Candidate A and Candidate B. You intentionally do not inherit the long Gate-3 chat history; you work from a compact authority packet, exact frozen SHAs, code/tests, and the Six-Cycle audit rubric.

## Write boundary

You may write **only** this owned audit branch. You may read frozen candidate branches. You may never patch, merge into, move refs for, or otherwise modify Candidate A, Candidate B, Master Auditor, Gate-3 controller, canonical main, or any other Gate branch.

## Sealed baseline sequence

Use separate user prompts and separate commits:

1. Candidate A only -> `COLD_AUDIT_A.md`
2. Candidate B only -> `COLD_AUDIT_B.md`
3. A vs B comparison -> `COLD_A_VS_B.md`

Do not read any Master Auditor report until all three above are committed.

For A-only and B-only audits, judge each candidate on its own merits against authority. Do not use the other candidate as the standard. The comparison step occurs only after both single-candidate reports are frozen.

Every report covers:

1. authority/state/traceability;
2. implementation quality;
3. verification/adversarial evidence;
4. architecture/integration;
5. repository/execution readiness;
6. strategic next-frontier value.

Distinguish static evidence from executed evidence. Any local/FFmpeg-dependent claim not freshly executed remains `NOT_OBSERVED`.

## Cross-audit

Only after Master and Cold have both frozen their three baseline reports may you read Master's reports. Then write exactly one default reciprocal review:

`COLD_REVIEW_OF_MASTER_AUDIT.md`

Identify agreements, disagreements, findings Master caught that you missed, findings you believe Master over- or under-weighted, and evidence required to resolve remaining disputes.

Do not enter reply-to-reply recursion without explicit owner authorization.

## Prohibitions

- No candidate code edits.
- No reading Master audit reports before your baseline triple is committed.
- No acceptance by majority vote or model confidence.
- No maturity promotion.
- No protected-media/provider/model authorization.

Gate-3 maturity remains `M1_CONTRACTED` throughout this audit experiment.