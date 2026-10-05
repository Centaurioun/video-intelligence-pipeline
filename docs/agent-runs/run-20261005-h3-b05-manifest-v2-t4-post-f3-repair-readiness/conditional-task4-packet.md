# Conditional Task 4 Packet — Manifest-v2 Staging and Publication

**Packet state:** `CONDITIONAL_READY_NOT_LAUNCHABLE_UNTIL_F3_VERIFIED_PASS`
**Task:** `H3-B05-MANIFEST-V2-T4`
**Approved plan:** `734d85b9bbb7e975af231240488907135fbd2856`
**Durable T4 preflight:** branch `preflight/h3-b05-manifest-v2-t4-staging-publish-durable-20261005`, head `f3d94833d49e5ee596ce6cdc39b4f55047ca3e82`
**Repaired F3 candidate/tree:** `547bffd0bb819bf31ad23b592ac7dac985ef0525` / `c57351ad26ecf23f111ac0924f28b3ea27e75b29`
**Exact repaired-F3 verification receipt:** `PENDING — bind its exact commit/path here only after fetched remote evidence reports VERIFIED_PASS for the exact candidate SHA/tree above.`

## Launch gate (mandatory)

Start only if all are true:

1. A fetched remote verification receipt reports exactly `VERIFIED_PASS` for candidate `547bffd0bb819bf31ad23b592ac7dac985ef0525`, tree `c57351ad26ecf23f111ac0924f28b3ea27e75b29`.
2. The receipt commit/path is inserted above and in the machine receipt before dispatch; do not accept old-F3 receipt `190852cb16895be7d864ae14a39f23f805b78a42` (`NEEDS_WORK`).
3. T4 starts in a clean isolated execution lane whose exact base is the accepted repaired-F3 candidate (or its authorized documentation-only durability descendant with product tree proven identical); no edits begin from this preflight branch.
4. No plan/schema/contract path is found necessary. If implementation requires one outside the four paths below, stop with `PLAN_RECONCILIATION_REQUIRED`.

## Exact ownership (serial, exclusive)

- `experiments/persistent_local_index/protected_model_release.py` — Task 4 staging/publication and CLI-facing verifier seam only; preserve T3 authority/refusal behavior.
- `scripts/verify-protected-model-release.py` — bounded local-file CLI only.
- `experiments/persistent_local_index/tests/test_protected_model_release.py` — append T4 RED/GREEN cases; do not rewrite T3 authority tests.
- `experiments/persistent_local_index/tests/test_protected_model_release_cli.py` — CLI arguments, version/refusal order, offline behavior, and side-effect tests.

No schema, parser, frozen v1 artifact, semantic identity implementation, runtime loader, lockfile, unrelated tests/product path, Atlas/controller, or canonical `main` is owned.

## Repaired F3 API contract

Old API (do not use):

```python
verify_transformation_authority(authority_bytes, expected_authority_sha256)
```

Repaired API:

```python
verify_transformation_authority(
    selection_authority: Mapping[str, object],
    *,
    resolve_authority_source,
) -> VerifiedTransformationAuthority
```

`selection_authority` comes from the parsed Manifest-v2 `selection_authority` object. The resolver is a local/offline callback that returns bytes for the exact referenced authority source. It may not fetch network/provider data or derive the expected digest from returned bytes. Then call `verify_transformation_manifest(source, release, transform_bytes, expected_transform_sha256, verified_authority)`.

For transformed releases, bind this same sealed authority/verified-transform chain at initial source/release verification, staging, post-stage re-verification, and post-publication re-verification. A stage may reuse the sealed object instead of resolving again only if the digest/reference/projection equality is explicitly rechecked. For identical source/release projections with null transformation, skip transformation-authority resolution. If the CLI cannot resolve a transformed authority source using an existing local trust channel under its already-approved arguments, fail closed and escalate for plan reconciliation; do not add a new CLI path or schema on the worker's initiative.

## Required RED matrix

Retain the entire approved T4 preflight matrix in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-t4-preflight/receipt.md`. In addition, add focused cases for:

| Case | Expected behavior |
|---|---|
| T3 repaired resolver absent/fails/returns wrong digest or wrong reference | Deterministic `AUTHORITY:*` refusal before staging/publication; no success-shaped result |
| Manifest selection binding changed between initial verification and stage | Refuse; no stage/publish |
| Authority/transform binding drift before post-stage verification | Refuse; generation absent |
| Authority/transform/release binding drift before published-output verification | `PUBLISHED_VERIFY:*` failure; never report accepted/admitted |
| Identical projection and null transform | Verify and stage under existing rules without requiring transformation resolver |
| Resolver sentinel | Assert it receives only the exact pinned local reference; assert zero network/provider/model-loader calls |

Every refusal must preserve source bytes and identity metadata. The repaired F3 exact verification gate is separate from these future T4 tests.

## Staging and publication invariants

1. Start only from a complete sealed T3 `VerifiedFileSet` and, for transformed content, the sealed `VerifiedTransformationAuthority` plus `VerifiedTransform` bound to Manifest-v2 selection authority.
2. Copy only bytes read from verified opened descriptors to a fresh exclusively owned synthetic/test stage; compare source identity before and after read/copy.
3. Close writers; enumerate/hash the stage as a closed set with no-follow descriptor-relative operations. Refuse missing, hidden, extra, linked, non-regular, changed, or incomplete data.
4. Verify exact stage projection against the manifest's release set and the T3 authority-bound transform result before publication.
5. Check the exact generation target is absent at the commit boundary. Publish atomically with no-replace semantics; never overwrite or expose a partial generation.
6. Reopen and independently enumerate/hash the published output. Report post-commit verification failure explicitly if any mismatch occurs; do not claim rollback or success.
7. Integrity success is not admission. Result remains non-admitted absent independent selection, license/use, and acquisition decisions.

## macOS atomic no-replace portability gate

Before accepting a publication implementation, establish on the actual macOS target and supported filesystem:

- the selected primitive atomically publishes a directory and guarantees no replacement when the target exists;
- a concurrent target-creation race leaves the competing target untouched and returns a deterministic refusal;
- unsupported or unavailable primitive behavior fails closed with no weaker rename fallback;
- failure before commit leaves the final generation absent; post-commit verification failure is recorded as committed-but-unaccepted.

The existing POSIX T3 preflight does not establish this property. Record OS/filesystem, primitive, exact probe/test, and result in T4 evidence. Until then `P-T4-PUBLISH-PRIMITIVE-PORTABILITY` stays open.

## CLI and operational limits

- Only explicit local manifest/source/release paths; verify-only is default.
- Version dispatch precedes any source/release root stat/open/traversal.
- Publication requires explicit synthetic/test destination opt-in and refuses non-synthetic/default destinations before writes.
- No network/provider calls, downloads, model load/inference, cache lookup, environment/path override, or protected/archive-media access.
- No source mutation; snapshot bytes and identity metadata before and after success/refusal tests.
- Unknown options fail closed. No new path argument is permitted absent approved plan reconciliation.
- Candidate/admission identity check `candidate_identity_sha256` is not a T4 prerequisite under the approved Manifest plan. Keep identity/admission work at Manifest Task 5; do not import Trust/License T4 gating.

## Terminal handoff

Return exact base/head/tree, changed paths, tests and outputs, macOS primitive evidence, Problems, and source-preservation result. Keep Task 4 on its assigned execution branch; no canonical-main integration or force push. Before any authorized execution-branch push, fetch again, run the required workspace verifier and secret audit, stage only the four owned paths and authorized run evidence, and use a fast-forward-safe non-force push.
