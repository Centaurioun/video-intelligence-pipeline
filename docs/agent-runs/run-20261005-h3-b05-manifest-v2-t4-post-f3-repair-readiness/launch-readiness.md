# H3-B05 Manifest-v2 T4 Post-F3 Repair Readiness

**Task:** `H3-B05-MANIFEST-V2-T4-POST-F3-REPAIR-READINESS`
**Type:** `READ_ONLY_PREPARATORY`
**Disposition:** `CONDITIONAL_READY`
**Approved plan:** `734d85b9bbb7e975af231240488907135fbd2856`
**T4 preflight head:** `f3d94833d49e5ee596ce6cdc39b4f55047ca3e82`

## Decision

The F3 authority API repair changes the transformation-verification call contract but does not add a Task 4-owned path or require a schema/plan amendment. `selection_authority` is already a required Manifest-v2 field. Task 4 owns the verifier module and tests in which the new call plumbing belongs; its CLI is also already in Task 4's four-path ownership.

This is a conditional packet only. The repaired F3 candidate is `BUILD_GREEN / exact verification pending`; do not launch T4 until an exact, remotely durable verification receipt binds the candidate and tree below and reports `VERIFIED_PASS`. The prior exact verification of old F3 is `NEEDS_WORK` and does not satisfy this gate.

## Exact F3 delta

| | Old F3 | Repaired F3 |
|---|---|---|
| Commit | `f3a63d2b3960bd64eaace1a97950d20e1c956e3e` | `547bffd0bb819bf31ad23b592ac7dac985ef0525` |
| Tree | `9bb1fa8a441496d99ae38edc44d8398c78ff24e6` | `c57351ad26ecf23f111ac0924f28b3ea27e75b29` |
| Authority function | `verify_transformation_authority(authority_bytes, expected_authority_sha256)` | `verify_transformation_authority(selection_authority, *, resolve_authority_source=None)` |
| Trust binding | Caller supplied bytes and expected digest; API did not resolve or independently bind the named reference. | Requires the v2 selection binding, resolves its pinned `authority_source_ref` through a caller callback, hashes the resolved bytes, and compares the authority document's ref and expected fields to the selection binding. |

The repair/evidence commit is `47cdc79bbeb37c1e00e909393c123013768d1d7e`. Its receipt records the repaired candidate/tree, the two changed product paths, focused/regression checks, and a passing feature review. It is a repair receipt, not the required exact post-repair verification receipt.

The old F3 exact verification receipt is durable at commit `190852cb16895be7d864ae14a39f23f805b78a42`; it says `NEEDS_WORK` for old F3 and identifies the caller-controlled trust-anchor defect. No exact verification receipt for repaired F3 was found in the fetched refs at this readiness check.

## Authority binding through the T4 lifecycle

For a non-null `source_release_transformation`, T4 must derive the authority binding from the parsed v2 manifest and use the repaired API:

```python
verified_authority = verify_transformation_authority(
    manifest.value["selection_authority"],
    resolve_authority_source=local_trusted_resolver,
)
verified_transform = verify_transformation_manifest(
    verified_source, verified_release, transform_bytes,
    manifest.value["source_release_transformation"]["manifest_sha256"],
    verified_authority,
)
```

The resolver must be local/offline and must return the authority bytes identified by the exact reference; it must not fetch from a provider or network and must not calculate a new trust pin from the bytes it resolves. Retain the resulting sealed `VerifiedTransformationAuthority` and `VerifiedTransform` as the binding for the following stages.

| Lifecycle point | Required use of repaired API/binding |
|---|---|
| Source/release transform verification | Yes. Resolve from `manifest.value["selection_authority"]` using `resolve_authority_source`; pass the returned sealed authority to `verify_transformation_manifest`. For identical projections with a null transformation, no transformation authority resolution is needed. |
| Staging | Yes. Stage from the already verified source using the manifest-bound `VerifiedTransform`/release projection and sealed authority. Do not substitute caller-authored path lists or recreate authority from transformation bytes. If implementation re-runs transform validation, it must pass the same selection binding and resolver again. |
| Post-stage reverification | Yes. Reverify the closed staged set against the manifest release set, then recheck the same transform binding (or compare to the retained sealed `VerifiedTransform` and exact authority digest). No authority weakening or new self-selected trust root. |
| Post-publication reverification | Yes. Reopen and verify the published closed set against the same release projection and retained transform/authority binding. A mismatch is failure after publication, never an accepted/admitted result. |

The final three stages may reuse the single sealed result rather than resolve identical authority bytes repeatedly, provided each stage is demonstrably bound to the original selection-authority reference/digest and the expected transformation/release digests. T4 tests must cover the binding through each stage, including changed/forged binding refusal and a resolver that is absent or fails. The T4 implementation remains within the existing module and test ownership.

## T4 ownership and identity boundary

The approved plan's four exclusive Task 4 paths remain exactly:

1. `experiments/persistent_local_index/protected_model_release.py`
2. `scripts/verify-protected-model-release.py`
3. `experiments/persistent_local_index/tests/test_protected_model_release.py`
4. `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`

No new schema, parser, contract, frozen artifact, runtime loader, or product path is required solely by the F3 repair. The v2 schema already declares `selection_authority`; F3 changes how the verifier obtains/validates the referenced authority, not the manifest shape.

The approved Manifest-v2 plan places candidate-admission evidence and semantic-identity regression work in Task 5. Task 4's end state is synthetic integrity verification and publication only; it cannot claim `ADMITTED` absent selection, license/use, and acquisition authority. `candidate_identity_sha256` approval is not a Task 4 prerequisite in this approved Manifest plan. Do not import Trust/License T4 identity/admission gating into Manifest Task 4. Manifest Task 5 remains the identity/admission boundary.

## Portability open item

`P-T4-PUBLISH-PRIMITIVE-PORTABILITY` remains open for implementation. Confirm a macOS primitive that atomically publishes a directory with **no replace** semantics on the actual supported macOS/filesystem target. Test the race and unsupported-operation refusal. Ordinary rename/replace semantics are insufficient; if the required guarantee cannot be established, fail closed. The earlier T3 POSIX preflight is not proof of the macOS publication primitive.

## Status and gate

- **F3:** `BUILD_GREEN / EXACT_VERIFICATION_PENDING`.
- **T4:** `LOCKED_PENDING_REPAIRED_F3_EXACT_VERIFIED_PASS`.
- **Readiness:** conditional packet prepared; it is not a launch authorization by itself.
- **Required before launch:** exact remote `VERIFIED_PASS` receipt whose candidate SHA is `547bffd0bb819bf31ad23b592ac7dac985ef0525` and tree is `c57351ad26ecf23f111ac0924f28b3ea27e75b29`; then assign a clean T4 implementation lane rebased on that accepted candidate and rebind this packet to the exact verification-receipt commit.

No T4 implementation, tests, model execution, provider/network request, download, protected-media access, or source mutation was performed for this readiness task.
