# Independent Review: B05 Layered Candidate Identity Proposal (G02)

**Task:** `B-AUX-B05-IDENTITY-LAYERED-DESIGN-REVIEW-20261006-G02`

**Worker mode:** `PEER_THREAD`

**Routing:** requested `gpt-6-luna` / `medium`; observed `NOT_OBSERVED` / `NOT_OBSERVED`

**Verdict:** `REVIEW=NEEDS_CHANGES`

## Scope and provenance

Reviewed the exact memo at candidate commit `df2012358030223c564b47e3f23b357d6d316398`, tree `62e2be2cccaa82bd82da95b61c30f57438ad7233`, and the terminal writer receipt at subject-branch tip `2ac23ec04bf56bbd921d8e490eb246a4d4739874`. The review task packet was read from controller ref `origin/controller/area/B-AUX` at `f2637a6cc83b13b7ea3137207b55f510e6164338`. The worker receipt identifies its own baseline as `89270770d1f73dd4ffc918be340dddea1bd066cc` (tree `f6fc93b1d75abf163e9fb8bbf59340ddfbbfd05f`), which matches the writer's reported baseline.

Candidate commit `df2012…` changes only the design memo. The terminal tip adds the writer receipt in `fed7053943db9988483dcb76e4072d35e65eab01` and updates its push confirmation in `2ac23ec…`; the remote planning branch was observed at `2ac23ec…` after fetch. The reported changed paths and candidate/tree identities agree with Git. No subject files were changed by this review.

## Findings

### [P1] The digest-bearing T3 license record and final-ID owner disposition are not reconciled

The memo's layered approach correctly identifies that a record cannot contain an identity which itself hashes that record's complete bytes. It therefore says the trust/license records bind `subject_identity_sha256`, while gate results and the exact-purpose owner disposition bind final `candidate_identity_sha256`. But the approved T3 interface does not currently make those two records separate: the integrated license-disposition record schema/template places `owner_disposition` inside the digest-bearing license record, and that object includes `candidate_identity_sha256` and `purpose` (see `2ed1f1446987142a3fec6690f5ecc6a60cee6825`, `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition-record.json`, and the corresponding schema). T1 requires the exact-purpose owner disposition to bind the same final identity as the four gate results (`cab6a51e9018330012c77d495ddcc9b0955a9e8f`, candidate-admission contract).

As written, the proposal both says the digest-bearing T3 record must not contain final identity and requires its embedded owner disposition to bind final identity. It does not define an approved record split, detached owner-disposition artifact, successor/linkage rule, or digest/verification order that satisfies both constraints. Merely describing a “license disposition” as predecessor-bound does not resolve the current embedded owner-disposition field. This leaves the central layered chain contradictory against the extant interface and fails the task's explicit final-ID binding requirement.

**Required correction:** explicitly distinguish the digest-bearing T3 evidence/disposition record from the T1 exact-purpose owner disposition if the latter is to bind final identity; state which object is hashed into the final identity, which carries the final identity, how each references the other, and how all four independent gates validate the same exact purpose and final identity without recursion. Alternatively, explain a different non-circular structure and reconcile it with the approved T1/T3 contract. Keep any such change marked proposed pending owner approval.

### [P2] Owner decision packet does not state the G01-to-G02 delta explicitly

The owner boundary lists seven decisions and the memo presents alternatives, but the requested owner packet calls for the differences from G01. The text references G01 and describes the new input requirement, yet does not give a concise explicit delta: G01 preferred a separate evidence aggregate, while G02 proposes to include exact trust-root/license record digests and exact purpose in a final admission-identity layer, with subject identity as predecessor. State that comparison directly so the owner can see which requirement changed and why the architecture now differs.

### [P2] Candidate memo has trailing whitespace on its first two metadata lines

`git diff --check` on the exact memo candidate reports trailing whitespace at Markdown lines 3–4 (the two metadata lines ending with two spaces). This is a small hygiene defect, but it is confirmed and should be reported; this review did not edit the candidate.

## Other review questions

- The memo preserves the four independent gates and states that gate outcomes remain outside the identity payload; it does not promote the certified Gen3 evidence into a processor digest formula.
- It correctly keeps the processor-binding digest formula unapproved, requires explicit multi-weight handling rather than substituting a weight-set digest, preserves F4R within its publication-integrity scope, keeps T5 locked, and describes schema, plan, cross-record, and golden-vector consequences as non-authoritative consequences rather than execution authorization.
- The memo identifies the new identity inputs as an owner/design choice under the evidence reconciliation and keeps candidate 224 uncomputed and unadmitted.
- No tests were run: this is a documentation-only review (`tests: NONE_DOCUMENTATION_ONLY`).

## Disposition

`REVIEW=NEEDS_CHANGES`. Resolve the P1 identity/owner-disposition recursion and make the owner-facing G01 delta explicit before this proposal is suitable for owner disposition. This review grants no contract adoption, implementation, candidate identity computation, admission, or T4/T5 execution authority.
