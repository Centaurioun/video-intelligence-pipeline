# H3-B05 Manifest v2 T4 Staging/Publish Preflight

**Task:** `H3-B05-MANIFEST-V2-T4-STAGING-PUBLISH-PREFLIGHT`
**Status:** `REMOTE_DURABLE_PREFLIGHT`
**Type:** `READ_ONLY_PREPARATORY`
**Plan authority:** `734d85b9bbb7e975af231240488907135fbd2856` (Task 4 only)
**F2:** `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`; verification `e1840fc983be6097552b9048a972f37c676d9d32`
**T3 attack/POSIX preflight:** `3dc4ecd312f0cbe718eea6c20b8f879ef698990b`
**F3 candidate:** `f3a63d2b3960bd64eaace1a97950d20e1c956e3e`
**F3 remote evidence:** `dbce1076c48c9d60f93c80814bbd0978d9a040ce` (`T3_BUILD_GREEN`; exact `VERIFIED_PASS` not present)

## TASK

This recovered receipt was reconstructed against immutable plan/F2/F3/portability authorities. The prior shared-checkout draft was not treated as authoritative Git state.

Prepare the exact Task 4 execution contract for staging, fresh-generation publication, re-verification, and the bounded offline CLI. This is preparation only. It creates no implementation or tests and does not promote F3.

## STATUS

`REMOTE_DURABLE_PREFLIGHT` for preparatory documentation only. Task 4 is `LOCKED_PENDING_F3_EXACT_VERIFIED_PASS`.

## DEPENDENCY_STATUS

F2 is reported as verified at the exact supplied candidate and verification SHAs. T3 preflight is available as supplied. F3 is only reported at `f3a63d2b3960bd64eaace1a97950d20e1c956e3e`; this turn did not establish an exact durable `VERIFIED_PASS` for that candidate. Do not start T4 behavior edits, stubs, RED tests, or execution until the F3 candidate is remotely durable and its exact verification evidence says `VERIFIED_PASS`. Reconcile T4's base to that accepted F3 candidate before editing.

## WRITE_OWNERSHIP

After the dependency gate opens, one exclusive T4 writer owns exactly these four paths for the duration of T4:

| Path | Operation | Boundary |
|---|---|---|
| `experiments/persistent_local_index/protected_model_release.py` | Modify | T4 staging/publish and CLI-facing helper seam only; preserve T3 verification API and refusal evidence |
| `scripts/verify-protected-model-release.py` | Create | bounded local-file CLI; no model loading, network, downloads, or environment/cache path overrides |
| `experiments/persistent_local_index/tests/test_protected_model_release.py` | Modify | append T4 stage, publication, race, post-publication, and source-preservation RED/GREEN cases; do not rewrite T3 cases |
| `experiments/persistent_local_index/tests/test_protected_model_release_cli.py` | Create | CLI argument/version/order/side-effect tests |

No parallel writer may touch these paths. No schema, parser, frozen v1 artifact, semantic identity implementation, runtime loader, dependency/lockfile, unrelated test, or product path is owned by T4. All fixtures must be tiny synthetic bytes under isolated temporary directories.

## RED_MATRIX

The test oracle is machine-readable refusal evidence: `ReleaseVerificationError.stage` and `.reason` (or CLI JSON `refusal.stage` / `refusal.reason`, with nonzero exit). Each case must fail by the named behavior assertion against the T4 stub/baseline, not by import or collection failure. If an existing T3 refusal already rejects the input earlier, keep that earliest safe stage and state it explicitly; never continue to copy/publish after refusal.

| Case | Adversarial setup | Expected refusal stage / reason |
|---|---|---|
| Source mutation between scan and copy | Change bytes after verified scan but before/during copy | `IDENTITY:FILE_IDENTITY_DIFFERS_FROM_SCAN` or `IDENTITY:FILE_CHANGED_DURING_COPY`; no stage success or publication |
| Source identity change | Replace source root/file or change device/inode/link-count/size/mtime/ctime after scan | `IDENTITY:SOURCE_IDENTITY_CHANGED`; if detected by T3 open/hash first, preserve its earlier `IDENTITY:*` reason |
| Staged-byte tamper | Modify a staged file after copy and before stage verification | `STAGE:STAGED_DIGEST_MISMATCH` |
| Hidden staged file | Add dotfile or otherwise undeclared file to stage | `STAGE:PATH_SET_NOT_EXACT` |
| Missing staged evidence | Remove required staged record/evidence or fail to complete enumeration/hash | `STAGE:STAGED_EVIDENCE_INCOMPLETE` |
| Extra staged file | Add any unlisted ordinary file to stage | `STAGE:PATH_SET_NOT_EXACT` |
| Pre-existing generation | Target generation path already exists before publication | `PUBLISH:GENERATION_EXISTS` |
| Generation race | Another actor creates target after fresh-target check and before atomic publish | `PUBLISH:GENERATION_RACE` (map exclusive-create/no-replace failure; never overwrite) |
| Partial publication | Inject failure during publication before atomic commit point | `PUBLISH:PUBLICATION_NOT_COMMITTED`; final generation absent; no success receipt |
| Atomic rename failure | Inject `rename`/no-replace primitive failure | `PUBLISH:ATOMIC_RENAME_FAILED`; final generation absent; stage cleanup only if safely owned and no committed target |
| Published-output reverify failure | Corrupt/replace output immediately after publication or make reopen verification fail | `PUBLISHED_VERIFY:PUBLISHED_OUTPUT_MISMATCH`; do not report success/admission; record that atomic publication occurred but verification failed |
| Network/cache/environment override attempt | Supply network/download/cache/model-path/environment override or remote fallback request | `CLI:UNSUPPORTED_OPTION` for CLI options; `CLI:ENVIRONMENT_OVERRIDE_REFUSED` for recognized override env; prove zero network/model-loader calls |
| CLI missing version | Manifest has no `schema_version` | `VERSION:MISSING_SCHEMA_VERSION`; before opening source/release roots |
| CLI malformed/unknown version | Malformed, duplicate-key, or unknown version literal | `VERSION:INVALID_SCHEMA_VERSION` / `VERSION:DUPLICATE_JSON_KEY`; before opening source/release roots |
| Version refusal before root/path opening | Use path sentinels that fail if stat/open is attempted with missing/unknown version | same exact `VERSION:*` reason; sentinel open/stat count remains zero |
| Verify-only behavior | Invoke `--verify-only` with valid synthetic paths | success integrity result only; no destination creation, stage, rename, source mutation, model load, or network call |
| Synthetic destination opt-in | Publication requested without explicit synthetic/test destination opt-in | `PUBLISH:SYNTHETIC_DESTINATION_OPT_IN_REQUIRED` before destination creation |
| Non-synthetic/default publication refusal | Attempt default or arbitrary non-synthetic publication destination | `PUBLISH:NON_SYNTHETIC_DESTINATION_REFUSED` before writes; default CLI mode is verify-only |
| Source tree immutability | Snapshot source bytes and metadata before every refusal and successful operation | Any delta fails the preservation assertion; expected protocol outcome is unchanged bytes and identity metadata; refusal reason is the triggering stage/reason above |

Additional publication invariant: no failure may leave an accepted/published generation or success-shaped result. If a failure happens after atomic publication, retain explicit `PUBLISHED_VERIFY` failure evidence; do not misrepresent it as pre-publication rollback.

## STAGING_PROTOCOL

1. Require a complete sealed `VerifiedFileSet` from T3 and validate its attestation before staging. A caller-supplied path list or fresh untrusted rescan is not a substitute.
2. Open/retain descriptor-relative source handles with no-follow semantics. Recheck root and each file's device, inode, link count, type, size and stable metadata against the scan identity immediately before and after reading/copying. Require regular files with `st_nlink == 1`; refuse identity drift.
3. Read bytes from the verified opened file descriptors and write only those bytes into a newly created isolated stage under an explicitly opted-in synthetic/test destination. Never reopen source by ambient path for copying after the identity check.
4. Stage must be fresh and exclusively owned. Create entries descriptor-relatively, with no-follow/exclusive flags where available; do not follow symlinks. Do not inherit caller environment paths or caches.
5. Close all stage writers before verification. Re-enumerate stage as a closed set, reject hidden/unlisted/extra/missing paths, links and non-regular files, then hash bytes from newly opened stage descriptors. Compare exact `{path, role, byte_size, sha256}` release projection and completeness against the verified release contract.
6. A stage is publishable only after every enumeration and digest operation completes and all exact-set checks pass. Any error discards the stage as an unpublished private temp artifact or leaves it clearly marked failed; it never creates a final generation.

Required sequence: **verified opened bytes → isolated fresh stage → stage closed-set re-enumeration → stage digest verification → fresh generation target check → atomic publication → reopen/reverify publication**.

## PUBLICATION_PROTOCOL

1. Publication is synthetic-only and requires explicit CLI opt-in; absent opt-in, refuse before destination creation. Default invocation verifies already-present files and does not publish.
2. Resolve and open the destination parent safely; pin its identity. Validate the generation identifier and prove the exact final generation name is absent using descriptor-relative operations.
3. Stage and verify completely before checking/claiming the fresh generation target. Recheck parent and target state at commit time; use an atomic no-replace publication primitive. Never overwrite, merge into, or expose a partial generation.
4. If atomic publication fails, report `PUBLISH:*`, keep the final generation absent, and do not emit success. Do not perform unsafe recursive cleanup of paths not created and identity-pinned by this invocation.
5. Once atomic publication succeeds, reopen the published directory and independently enumerate/hash it as a closed set. Compare all paths, roles, sizes, and digests to the expected release set. Any discrepancy is `PUBLISHED_VERIFY:PUBLISHED_OUTPUT_MISMATCH`; output is not accepted and result is failure.
6. Integrity verification must remain distinct from admission. T4 may report verified synthetic bytes, never `ADMITTED`, because selection, license/use, and acquisition authorities are outside this task.

## CLI_CONTRACT

- Accept only explicit local `--manifest`, `--source`, and `--release` paths; expose `--verify-only` and an explicit synthetic/test destination opt-in for publication. No implicit defaults that read protected locations or write destinations.
- Parse JSON/version dispatch before any source/release root `stat`, `open`, traversal, or model-related call. Exact allowed versions are those dispatched by the frozen manifest parser with v2 explicitly enabled for this tool. Missing/malformed/duplicate/unknown values fail closed with deterministic stage/reason JSON and nonzero exit.
- Verify-only performs validation and reports digests/refusal only. It creates no directory/file and invokes no stage/publish helper.
- Publication arguments without explicit synthetic opt-in refuse. Non-synthetic/default destinations refuse. No `--download`, network, provider, cache, model-path, or environment override switches are accepted; unknown options fail closed.
- Never import the model runtime, transformers, or model loader; never load weights or infer. Do not make network requests. Tests must install sentinels and assert zero calls.
- Output deterministic JSON with status, manifest/source/release digests when available, and refusal `{stage, reason}`. Success status means integrity verified only and is never an admission claim.

## PORTABILITY_BINDINGS

- Use descriptor-relative traversal (`dir_fd`/equivalent) for each component and leaf, `O_NOFOLLOW` on directory and file opens, and no-follow metadata checks. If the required primitive is missing or not supported on the host/filesystem, fail closed with `PLATFORM:REQUIRED_NOFOLLOW_OPERATION_UNAVAILABLE`; do not silently fall back to path-based opens.
- Pin and report the Unicode Character Database version used by the accepted NFC plus full-default-casefold collision key. Require exact match to the manifest/contract pin; unavailable or mismatched UCD is `UNICODE:UCD_VERSION_UNAVAILABLE_OR_MISMATCH`.
- Bind identity with device and inode plus type, size, timestamps and link count at scan/open/read/reopen boundaries. Require one link (`st_nlink == 1`) for all source, stage, and published regular files; reject hardlink aliases. If device/inode or link-count semantics cannot be observed, fail closed (`IDENTITY:FILE_IDENTITY_UNAVAILABLE`).
- The `3dc4ecd…` T3 POSIX preflight is a read-only dependency, not evidence that every required operation is supported on a particular runtime or mounted filesystem. T4 tests must exercise supported macOS paths and explicit unsupported-operation behavior.
- Keep directory descriptors anchored while traversing; verify parent directory identities to prevent detached-directory or root-replacement attacks. Do not treat atomic rename semantics as no-replace semantics; use a primitive that guarantees no overwrite or refuse if unavailable.

## WORKSPACE_VERIFIER

`bash scripts/verify-workspace.sh` exited 1 on this isolated documentation branch. The high-confidence tracked-file secret scan passed with no matches. Existing workspace checks failed for: local branch is not `main`; reference-pack source/map integrity; and prototype `.env.local` absent or not ignored. These are recorded as workspace baseline limitations and are unrelated to the two documentation paths.

## PROBLEMS

1. `P-T4-DEPENDENCY-F3-UNVERIFIED` — F3 candidate/evidence report `T3_BUILD_GREEN`, not exact `VERIFIED_PASS`. Blocks all T4 implementation and test execution until exact candidate is remotely durable and independently verified PASS.
2. `P-T4-PUBLISH-PRIMITIVE-PORTABILITY` — atomic no-replace directory publication must be confirmed on the actual macOS target at implementation time; unsupported guarantees require fail-closed behavior, not a weaker fallback. The preflight does not establish this guarantee.

## DURABLE_HANDOFF

`docs/agent-runs/run-20261005-h3-b05-manifest-v2-t4-preflight/receipt.md`

## PUSH_STATUS

`NON_FORCE_PUSHED`. The first durable receipt commit `821efbce7eb4e86e7b281185c924da89c420013f` was pushed to `origin/preflight/h3-b05-manifest-v2-t4-staging-publish-durable-20261005`; a final status checkpoint is included in the current branch head. This receipt is on the isolated branch `preflight/h3-b05-manifest-v2-t4-staging-publish-durable-20261005`, based on synchronized `origin/main` `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`. No product/test files were changed. Push outcome is recorded only after final fetch and non-force push.

## NEXT_ACTION

First establish remote durability and exact `VERIFIED_PASS` for F3 candidate `f3a63d2b3960bd64eaace1a97950d20e1c956e3e` (the supplied evidence commit `dbce1076c48c9d60f93c80814bbd0978d9a040ce` is build/review evidence only). Then assign a clean, exact-base T4 execution lane at that accepted F3 candidate, carry this packet forward, implement the RED matrix, and execute only Task 4. Do not change F3's status based on this preflight.
