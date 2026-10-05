# Independent T2/T3 Interface Review

- Goal: `H3-B05-TRUST-LICENSE-T2-T3-VERIFIED-INTERFACE-INTEGRATION`
- Lane: `FRESH-INDEPENDENT-INTERFACE-REVIEW`
- Candidate: `2ed1f1446987142a3fec6690f5ecc6a60cee6825`
- Comparison base (T1): `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564`
- Review scope: exact four-file candidate overlay; no T2/T3 source changes.

## Summary

**Assessment: ACCEPT WITH NON-BLOCKING FOLLOW-UP.** The candidate overlays exactly the two T2 source trust record/schema files and the two T3 license disposition record/schema files. Model identity, immutable revision, and local synthetic purpose are consistently candidate-specific. The records preserve the 224 candidate as unobserved/pending: no candidate identity hash, current digest verification, owner identity/approval, owner disposition, or positive admission is supplied. The T1 aggregate rule remains decisive: admission requires PASS from all four independent gates, a single frozen candidate identity across them, and an applicable exact-purpose owner disposition. Accordingly, the preflight finding `B05-T2-T3-PREFLIGHT-INTERFACE-001` should **not** be a blocker solely because T2's local-admission authority field is false, provided consumers treat T2 as trust evidence and enforce T1's independent gate and aggregate rules. It remains correct to keep the 224 candidate `NOT_ADMITTED`.

## Strengths

- The exact overlay is limited to the four assigned files. T2 and T3 both bind `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, and purpose `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`.
- T2 separates historical digests and trust evidence from current-candidate verification. The record leaves candidate identity, closed file list digest, current byte verification, and owner approval unresolved/unobserved. Its authority boundary keeps local admission, download, protected-media, production, deployment, and redistribution flags false.
- The T2 schema permits `EVIDENCE_COMPLETE` only with an observed candidate identity, current digest evidence, current byte verification, and owner approval; that status describes trust evidence completion and does not itself set the separate authority fields or any T1 gate result.
- T3 carries null candidate hashes with `NOT_OBSERVED` status, and its owner disposition remains `PENDING` with no decision, owner, authority evidence, or decision time. It does not create a positive 224 disposition.
- T3 distinguishes evidence coverage, known restrictions, notice applicability/fulfillment, owner disposition, and authority boundaries. Its notice vocabulary supports `UNFULFILLED`; known applicable prohibitions and unfulfilled applicable notices block; unknown training-data terms alone are nonblocking for this scope while the stated exceptions remain visible.
- Both schemas scope their records to the exact identity/revision/purpose rather than granting global clearance. The license record explicitly prevents broader download, production, deployment, redistribution, protected-media, or global-license authority.

## Findings

### 🟡 B05-INTERFACE-IDENTITY-CROSSRECORD-CHECK — Consumer-side normalization must be explicit

**Locations:** T2 schema `source-trust-root.schema.json` `$defs.currentCandidateDigestEvidence.candidate_identity_sha256` (lines 621–647) and `candidate_identity.identity_sha256` (record lines 35–38); T3 schema `license-disposition.schema.json` `/properties/candidate/properties/candidate_identity_sha256` and `/properties/owner_disposition/properties/candidate_identity_sha256` (schema lines 17–26, 94–112).

The records correctly leave these fields null/unobserved now, and T3 constrains observed-vs-null status. However, the separate JSON Schemas cannot enforce equality between T2's candidate identity hash and each per-digest candidate hash, or between those T2 fields and T3's candidate and owner-disposition hashes. When evidence is later populated, the interface consumer must normalize and compare all of them against the frozen T1 `candidate_identity_sha256`; null means unobserved and cannot be interpreted as a match or pass. This is a validation/integration follow-up, not a current candidate blocker because no identity is asserted and T1 already requires exact cross-gate equality.

## Disposition of preflight finding

`B05-T2-T3-PREFLIGHT-INTERFACE-001`: **NOT A BLOCKER as phrased if it treats `authority.local_synthetic_benchmark_candidate_admission: false` as failure of the SOURCE_TRUST evidence gate by itself.** T1 v2 defines four independent gate results and requires the aggregate and exact-scope owner disposition to pass separately (`candidate-admission.json` `/candidate_gate_contract`). A false authority flag is a boundary, not a positive authorization and not itself a failed trust-evidence assertion. The finding should remain a blocker only if the preflight contract explicitly requires T2 to grant authority as part of SOURCE_TRUST, which would conflate evidence sufficiency with permission and duplicate the aggregate owner-disposition requirement.

This interpretation does not admit the 224 candidate. Current T2 state is `PENDING_CANDIDATE_EVIDENCE`; T3 owner disposition is `PENDING`; candidate identity remains null; and the T1 candidate pool is empty with `current_aggregate_admission: NOT_ADMITTED`.

## Limitations

- Review was limited to the frozen four-file overlay against T1 and the cited current admission/spec contract. No validators or runtime consumer were changed or exercised.
- No new 224 evidence was inspected or generated; current-byte and candidate-identity status remain unobserved.

## Review verdict

**ACCEPT WITH NON-BLOCKING FOLLOW-UP.** No blocking defect found in the four-file interface overlay. Preserve the candidate as not admitted. Track the cross-record candidate-hash equality check as a required consumer-side validation before any future PASS result or aggregate admission.
