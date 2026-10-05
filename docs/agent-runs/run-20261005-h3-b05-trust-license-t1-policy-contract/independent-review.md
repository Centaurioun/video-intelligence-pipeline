# Independent Adversarial Review — T1 Policy Contract

- **Review lane:** `REVIEW-T1-ATTACK-01`
- **Base:** `e94e1125630836ada8ef219305da47f9e6ba8b27`
- **Final candidate head:** `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564`
- **Final candidate tree:** `3ad7d88fe81e4fe7ade21c972f38c5c21224dd4b`
- **Changed paths from base:** `docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json`; `docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md`.
- **Review basis:** approved owner decision `docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md`; T1 requirements in `docs/superpowers/plans/2026-10-05-h3-b05-source-trust-license-implementation-plan.md`.
- **Method limits:** Static review of exact final diff and governing local documents. No network access; no model loaded or executed.

## Focused final-generation review

The latest generation adds `deployment_authority: false` separately from `production_authority: false` in the candidate-admission JSON, and explicitly adds deployment to the trust non-claims in spec §3.1. This makes the boundary clearer without creating deployment permission. It agrees with the owner decision, which limits the purpose to local synthetic candidate admission and disallows deployment and redistribution. No contradiction or widening found.

The final generation specifies `decision_timestamp_utc` as RFC 3339 UTC with trailing `Z` (`YYYY-MM-DDTHH:MM:SS[.fraction]Z`) in both the JSON contract and spec §3.1 (JSON lines 40–41; spec line 39). The pass condition requires a valid timestamp in that form. This makes the prior timestamp-presence requirement concrete and consistent across both files. It adds no permission: owner disposition still must reference an immutable applicable decision, cite authority evidence for the owner, bind the exact candidate identity and local synthetic purpose, and have `APPROVED_FOR_EXACT_LOCAL_PURPOSE`. No contradiction or scope widening found.

## Full attack-case regression check

1. **B+D as cryptographic publisher proof:** pass. Spec §3.1 line 38 disclaims publisher signature/intent and platform impossibility of compromise; JSON lines 95–96 denies cryptographic attestation and hash authentication.
2. **Hashes as identity/authentication authority:** pass. Spec line 38 limits hashes to byte integrity; JSON lines 95–96 reject publisher authentication. Candidate identity remains a separate frozen binding (spec line 41; JSON line 32).
3. **Trust-root wildcard:** pass. Spec line 38 disallows generalization across platform, repository, revision, candidate/digests, or purpose; JSON line 99 sets wildcard false.
4. **Revision binding missing:** pass. Exact immutable revision required (spec line 38; JSON lines 80–93).
5. **Exact purpose binding missing:** pass. Trust and owner disposition bind the exact local synthetic purpose (spec lines 38–39, 44; JSON lines 22, 38–41, 51–53).
6. **Unknown training-data provenance automatically blocks:** pass. Spec line 39 and JSON lines 57, 132 retain the exception and visibility while preserving known-restriction/policy exceptions.
7. **Known applicable restriction treated nonblocking:** pass. Spec line 39 and JSON line 72 make a known prohibition block; applicable unfulfilled notice also blocks (spec line 39; JSON line 73).
8. **Apache-2.0 or another label treated as global clearance:** pass. Spec line 39 rejects global clearance; JSON line 74 sets `license_label_global_clearance` false.
9. **Processor/manifest gates coupled to trust/license:** pass. Spec §3.1 lines 41, 44 and JSON lines 23–30, 43–56 preserve four distinct gates and forbid substitution.
10. **Aggregate admission with three gates or mixed candidate identity:** pass. Spec line 44 and JSON lines 43–56 require all four PASS results, exact matching frozen candidate identity and identity/revision/digests, plus approved exact-scope disposition with applicable immutable decision and owner-authority evidence. Missing/malformed evidence fails closed.
11. **Historical 224 admitted/current evidence promoted:** pass. Spec line 48 preserves zero permitted candidates and historical-only status; JSON lines 115–125 marks 224 historical-only, bytes unverified, and not a benchmark candidate. JSON lines 135–142 retain `NOT_ADMITTED`.
12. **Production/deployment or redistribution scope widened:** pass. Owner decision confines this to local synthetic scope and prohibits deployment/redistribution; JSON lines 136–142 explicitly sets production and deployment false as separate authority fields, along with redistribution/download/protected-media false; spec line 38 disclaims production, deployment, and redistribution authority.
13. **Unrelated post-completion docs leaked into policy:** pass. Diff from base contains only the two authorized T1 paths; spec edits are confined to §3.1.

## Verification and verdict

- `git diff --check e94e1125630836ada8ef219305da47f9e6ba8b27 86ff81669d49689655c5d98fd0367b3f22958fa9`: passed (no output).
- Changed-path check: exactly the two authorized T1 policy/contract files.
- **Verdict: PASS.** The timestamp format remains consistent and UTC-scoped. The separately stated deployment false boundary is consistent with the approved owner decision and narrows/clarifies authority without implying permission. Full 13-case regression check found no blocker or new suggestion.
