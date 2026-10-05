# B-AUX Manifest-v2 T4 Publication Protocol Reconciliation Design

**Date:** 2026-10-06  
**Status:** APPROVED; IMPLEMENTATION-PLANNING AUTHORIZED  
**Task:** `B-AUX-MANIFEST-V2-T4-PUBLICATION-PROTOCOL-RECONCILIATION`

## 1. Purpose

Reconcile the Manifest-v2 Task 4 publication contract after three bounded repair generations independently converged on the same blocker:

- atomic no-replace publication is available on the tested macOS/APFS target;
- the approved T4 contract also requires re-verifying the already-published output;
- if that post-publication verification fails, the same contract requires the destination to be left unpublished;
- no verified portable primitive was established that can conditionally withdraw exactly the published inode/directory after publication without risking a replacement occupant.

This is an architecture/plan reconciliation only.

It does **not** implement or modify product code, push/adopt the failed candidate, run models, access protected/archive media, call providers, promote a Gate, or mutate canonical Atlas/controller authority.

## 2. Governing and diagnostic evidence

The reconciliation preserves the original approved design and plan except where this document explicitly supersedes T4 publication transaction semantics.

Governing references:

- approved Manifest-v2 design commit: `2cd4e7393c15b216ce155a7418c955963423d2f3`
- approved implementation plan: `planning/h3-b05-manifest-v2-implementation-plan-20261005@734d85b9bbb7e975af231240488907135fbd2856`
- exact verified T3 dependency candidate: `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- exact T3 verification head: `a2830c0bf21207038c996b20cf314b21e1bdcf68`

Diagnostic B-AUX evidence:

- area terminal ref: `controller/area/B-AUX@ffef45cd083628e911e686af3d236bde16b3b537`
- final unaccepted T4 candidate: `c3c35bdf197524032963f12d18f13e58b5b92173`
- final exact-verification receipt: `.orchestration/area-control/B-AUX/receipts/manifest-t4-final-exact-verification-20261006.json`
- final independent peer-review receipt: `.orchestration/area-control/B-AUX/receipts/manifest-t4-final-peer-review-20261006.json`

The final candidate and all repair-generation candidates are diagnostic evidence only. They are not accepted dependencies or implementation bases.

## 3. Root cause

The failure is not another local implementation defect.

The original T4 transaction contract combines four requirements:

1. fully stage and verify exact bytes;
2. atomically publish a fresh generation with no replacement;
3. re-open/reverify after publication;
4. if the post-publication verification fails, leave the destination unpublished.

Requirements 2–4 imply a rollback primitive that can remove **exactly the object published by this transaction** after it becomes visible, while preserving any replacement occupant introduced by a namespace race.

Three repair generations did not establish such a primitive on the supported macOS/APFS target. The final reviewer and verifier independently classified this as a blocking contract/design problem, not a minor code gap.

Therefore a fourth repair generation under the same transaction contract is prohibited.

## 4. Selected approach

### 4.1 Commit point moves to the atomic no-replace publication operation

The release transaction becomes:

```text
source verification
→ private staging
→ complete private staged-set verification
→ finalize all deterministic release/manifest digests
→ close the implementation write phase for the staged generation
→ atomic no-replace rename within the same release-root/filesystem namespace into the fresh final generation name
→ transaction COMMITTED
```

The atomic no-replace rename is the **final acceptance operation of the T4 publication transaction**.

No content-verification step that can make the transaction fail remains after that commit point.

### 4.2 Mandatory verification happens before visibility

Before publication, the implementation must prove against the private staged generation. The private staging directory must be created inside the same release-root/filesystem namespace required for the final atomic rename:

- exact closed file set;
- exact path/role/size/digest bindings;
- source-to-stage byte equality where required;
- source identity stability across copy;
- no hidden/extra paths;
- no symlink/hardlink/special-file violations;
- exact release-set digest;
- exact full release manifest digest;
- all T4-owned publication preconditions;
- fresh target generation name;
- supported atomic no-replace primitive on the target filesystem.

Any failure before the rename leaves the final generation name absent.

### 4.3 Publication itself performs no fallible content transformation

The final publication operation moves the already-verified directory entry into the final fresh generation name.

It must not:

- rewrite contents;
- regenerate manifests;
- copy files;
- recalculate release semantics;
- mutate source;
- replace an existing generation.

The implementation must preserve the already-verified object identity across the rename operation using the strongest descriptor/inode evidence available on the supported platform.

"Close the implementation write phase" is a logical transaction boundary: after private verification succeeds, this implementation performs no more content writes to the staged generation. This spec does not require a new chmod/immutable-bit protocol.

## 5. Post-commit diagnostics

The original mandatory "re-open/reverify published output and roll it back on failure" contract is superseded.

A post-commit diagnostic may still be run for observability or later admission evidence. It never gates or rolls back the already-committed publication transaction. Such a diagnostic may:

- confirm the final namespace entry resolves to the object that was published;
- re-read bytes for observability or integrity monitoring;
- detect later external mutation.

But such a diagnostic is **not part of the atomic publication transaction** and cannot retroactively turn the rename into an unpublished transaction.

If a post-commit diagnostic fails:

- do not attempt unsafe automatic withdrawal;
- do not claim integrity success or admission;
- emit a deterministic diagnostic-failure receipt with exact evidence;
- mark the generation ineligible for downstream admission/consumption by this workflow;
- leave the namespace unchanged unless a separately authorized recovery protocol exists.

Namespace visibility alone is never admission authority.

## 6. Publication success and failure semantics

### 6.1 Pre-commit failure

Any failure before atomic rename:

- final destination must remain absent;
- staging may be retained/quarantined only according to bounded cleanup policy;
- terminal status is a refusal/failure;
- no publication success receipt is emitted.

### 6.2 Atomic publication race

If the final generation already exists or another writer wins the no-replace race:

- publication refuses;
- the existing destination is untouched;
- the private staged candidate is not relabeled as published;
- terminal evidence records the race/refusal.

### 6.3 Commit success

If the atomic no-replace rename succeeds:

- the publication transaction is committed;
- the final path refers to the previously verified staged generation;
- the implementation does not promise rollback after this point;
- integrity/admission remains separately gated by receipts and later authority.

### 6.4 Post-commit diagnostic failure

If optional/required observational diagnostics after commit detect mismatch or mutation:

- status must distinguish `PUBLISHED_DIAGNOSTIC_FAILURE` from pre-commit refusal;
- candidate admission remains false;
- no unsafe withdrawal occurs;
- a later recovery/removal action requires separate authority.

## 7. Reader and admission semantics

This reconciliation relies on an existing project invariant: **existence of a generation path is not admission**.

T4 publication only creates a synthetic integrity candidate.

No runtime/model loader, candidate admission, owner selection, license/use approval, acquisition approval, benchmark, provider execution, protected/archive execution, or Gate promotion is authorized.

T5 and later consumers must require exact verified receipt/evidence. They must not infer acceptance from final-path existence.

## 8. T4 test-matrix amendment

The original `PUBLICATION_RACE_OR_PARTIAL_COMMIT` oracle is amended.

### Old green oracle

> Fresh generation and atomic publish only after exact stage verification; failure leaves destination unpublished.

### New green oracle

> Every **pre-commit** failure leaves the final destination absent. Publication occurs only after complete private staged verification and uses atomic no-replace rename as the commit point. If rename succeeds, publication is committed and is not automatically rolled back. Any later diagnostic failure is reported distinctly and leaves the generation ineligible for admission without unsafe namespace mutation.

Required T4 tests must pin at least:

1. stage verification fails → final name absent;
2. hidden/extra/tampered stage → final name absent;
3. pre-existing final generation → refuse, occupant unchanged;
4. two-writer no-replace race → exactly one winner, loser does not alter winner;
5. successful private verification + atomic publish → final path maps to verified staged object;
6. no content writes occur after commit;
7. synthetic post-commit byte mutation/namespace change → deterministic `PUBLISHED_DIAGNOSTIC_FAILURE`, no withdrawal attempt, no admission success;
8. source bytes/identity remain unchanged;
9. unsupported filesystem/primitive → fail before publication.

The existing platform-portability evidence remains relevant: guarantees are claimed only for directly verified platform/filesystem/primitive combinations.

## 9. CLI output amendment

The independent review's non-architectural P2 finding is included in the reconciled T4 completion contract.

For deterministic machine-readable successful verification/publication output, the bounded CLI must report at least:

- operation status;
- `full_release_manifest_digest`;
- `source_file_set_digest`;
- `release_file_set_digest`;
- published path when publication occurs;
- refusal/diagnostic stage and reason when not cleanly successful.

Verify-only mode remains no-write.

No new network, model-loader, cache override, provider, or environment-substitution behavior is introduced.

## 10. Implementation base and failed-candidate handling

Any future T4 implementation under the reconciled plan starts from the exact verified T3 dependency:

`547bffd0bb819bf31ad23b592ac7dac985ef0525`

It does **not** start from:

- `44133305...`;
- `5e39e91b...`;
- `11d392b7...`;
- `c3c35bdf...`.

Those repair candidates remain read-only diagnostic references.

A future implementer may study their diffs/tests, but must independently implement the reconciled T4 contract from the accepted F3 base using TDD and the exact T4 write domain.

## 11. Write domain

The reconciled T4 write domain remains exactly:

- `experiments/persistent_local_index/protected_model_release.py`
- `scripts/verify-protected-model-release.py`
- `experiments/persistent_local_index/tests/test_protected_model_release.py`
- `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`

No schema, parser, SemanticSpace, runtime loader, Atlas/controller, admission, or unrelated product path is added.

If implementation proves this four-path boundary insufficient, stop with `PLAN_RECONCILIATION_REQUIRED`; do not widen it opportunistically.

## 12. Alternatives considered

### A. Exact-inode conditional withdrawal after publish

Rejected for v1 reconciliation.

No verified supported primitive was established after three repair generations. Continuing to seek a fourth local workaround would violate bounded remediation and preserve the architectural contradiction.

### B. Two-phase visible publication with ACTIVE/VERIFIED marker

Not selected.

It could avoid treating path existence as acceptance, but introduces a new reader/state-machine contract, marker lifecycle, crash semantics, and additional shared surfaces. T4 currently has no runtime consumer requiring that complexity.

Reconsider only if a future runtime integration requires namespace-visible pre-admission generations.

### C. Verify privately, atomic rename as final commit

Selected.

It fits the confirmed primitive, preserves no-replace race safety, keeps the four-path T4 write domain, avoids unsafe rollback, and maintains integrity/admission separation.

## 13. T5 and downstream effect

T5 remains locked until a new T4 candidate:

- starts from exact verified F3;
- implements this reconciled transaction contract;
- passes focused T4 tests;
- passes independent review;
- passes exact-candidate verification;
- produces the required digest-bearing machine-readable evidence.

This reconciliation does not settle processor-binding, candidate identity, trust/license, B-Minimal+, model acquisition, or admission authority.

## 14. Six-Cycle Iterative Refinement

### Cycle 1 — Preserve the actual invariant

The real safety goal is not "rollback at any cost"; it is "never expose an incompletely staged generation as a successful accepted release." The design makes all fallible content verification happen before visibility.

### Cycle 2 — Align contract with confirmed primitive

Use the verified atomic no-replace rename as the commit point instead of requiring an unsupported post-commit rollback primitive.

### Cycle 3 — Separate transaction from monitoring

Publication success semantics end at the atomic rename. Post-commit integrity checks are diagnostics and admission gates, not transaction rollback steps.

### Cycle 4 — Preserve fail-closed behavior

Every failure before the commit point leaves the final name absent. Unsupported primitives/filesystems fail before publication.

### Cycle 5 — Prevent historical candidate laundering

All failed repair candidates remain diagnostic-only. New implementation restarts from exact verified F3.

### Cycle 6 — Minimize scope

No new marker protocol, no new shared state, no schema change, no runtime reader integration, and no write-domain expansion.

## 15. Success criteria for this reconciliation

The reconciliation is ready for implementation planning only when:

1. the owner approves this written spec;
2. the amended T4 transaction semantics are explicit and internally non-contradictory;
3. old versus new `PUBLICATION_RACE_OR_PARTIAL_COMMIT` oracle is preserved in history and explicitly superseded, not silently rewritten;
4. the implementation base remains exact verified F3;
5. failed T4 candidates remain unaccepted diagnostic evidence;
6. the four-path write domain remains unchanged;
7. CLI digest output requirements are included;
8. T5 remains hard-locked behind a newly verified F4 candidate;
9. no product, provider, protected media, model, Gate, Atlas/controller, or canonical-main action is authorized by this spec.