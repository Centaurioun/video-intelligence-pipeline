# R279 M5 Controlled Assembly Receipt

**Disposition:** `M5_CONTROLLED_ASSEMBLY=SIGNED_VERIFIED_REMOTE_DURABLE`.

## Accepted candidates and integration

- Pre-assembly execution checkpoint: `da5a6346ad7f495452064f918950c72b8361b2fe`, tree `8b3b6337f7154f444e5b46dba9de7db32402ff5f`.
- Signed additive acceptance record: `48c3d10cbef56123a792ff2f5910ff3d2ac0006f`.
- M5-P2 accepted candidate: `4e55be7edf46fc4c52ca446163d13170dd6b3af1`, tree `4ebd4fa64d30f581853c00f495a2c0c253c06a1e`.
- Signed P2 non-fast-forward merge: `c043c5083f51fe94ad068467118207702fa22ae6`, tree `881491dfb14276b8032216977b49a7a41fe3db73`.
- M5-P3 accepted candidate: `675fa0ea814ba668acc96e107a30fe3e4d81d1ed`, tree `1bf4df2ee49f23a260e6bf4501ec25d9b893c154`.
- Signed P3 non-fast-forward merge: `a2a9e0654c4d702c919c65f64f26280b38baf5eb`, tree `a648ee19d3205e20d825e6cc5a7eb1f490f7e412`.
- Execution branch: `codex/vip07-r279-product-completion-20261213`.
- Canonical `main` remains observational and unchanged.

Both adapter candidates and all three new signed commits verify as good Git signatures. P2 was integrated first, followed by P3. Each merge has the corresponding accepted candidate as second parent. Relative to the pre-assembly execution checkpoint, the product delta is exactly the four accepted P2 paths and six accepted P3 paths; the acceptance and assembly receipts are additive execution records. There are no M4 corrective changes, shell route changes, or `VIPDesktopApp.swift` changes.

## Accepted path preservation

The controller compared Git blob IDs for all 26 accepted M1–M5 paths against their exact accepted candidate source: 16 M1–M4 paths against M4 candidate `72c45845ee05832172012cf66033deb8a6c50dd8`, four P2 paths against `4e55be7edf46fc4c52ca446163d13170dd6b3af1`, and six P3 paths against `675fa0ea814ba668acc96e107a30fe3e4d81d1ed`. Result: **26/26 accepted blobs preserved**. The exact M1–M4 path/blob inventory remains in `R279_M4_CONTROLLED_ASSEMBLY_RECEIPT.md`.

## Assembled-tree verification

The approved registered Python test interpreter was CPython 3.13.18 at `VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python`; the existing registered EG2 runtime's `site-packages` was added read-only to `PYTHONPATH` because the test profile has pytest but not Torch and the EG2 runtime has Torch but not pytest. `vip_fvs`, the shared session/search modules, and all project imports resolved from this exact assembled worktree. No environment was created or mutated.

Focused assembled-tree results:

- M3 shared-library search/session/loader regression selection: **37 passed**.
- P2 MCP unit and protocol integration selections: **13 passed + 3 passed**.
- P3 bridge unit and integration selections: **10 passed + 2 passed**.
- Architect-directed bounded Swift decoder probe using the accepted `PersonalLocalSearchHit`, `PersonalLocalSearchResponse`, and recursive `PersonalLocalJSONValue` definitions: **PASS** for nested processor/policy objects, a mixed nested array, and source PTS values `9007199254740993` / `9007199254740997` above `2^53`. Xcode Swift 6.4.2, macOS arm64; the probe and fixture were temporary under `/tmp`.
- Existing candidate-level P3 Swift suite remains Controller-reported at **9 passed** and was not rerun; the accepted source blob is unchanged. The bounded probe adds coverage for the specific nested/large-integer boundary cases identified by the Architect.
- M3 shared-core implementation commitments recomputed to accepted values: library `d80585884db94a1a9d64b8152c6f3126c17a3051d450f14235513d25d707866a`; query `61e38b4b301ff7e98b8c255e1aac41ed7567821816740908714a9c0fd1ad272d`.
- `git diff --check` passed. All acceptance and merge signatures verified.
- Feature-worktree workspace verifier passed with reference-pack source/map integrity `SKIPPED / NOT_OBSERVED`, one check skipped. Development source authorization is `DISABLED_BY_OWNER`.
- Gitleaks scanned four commits since the accepted execution checkpoint; **no leaks found**. The verifier's tracked-file high-confidence secret scan also passed.

An initial shared-core test attempt used the lightweight test environment without its registered Torch dependency, producing three environment-only import failures. No product test failed. After resolving the registered EG2 site-packages read-only and confirming Python/module origins, the exact shared-core selection passed 37/37.

## Preserved boundaries and next task

This assembly does not authorize actual model access/loading/inference, real-media execution, app launch, native playback operation, Gate promotion, or canonical-main mutation. Original playback identity continuity remains `NOT_ESTABLISHED`; product completion is not established. `M4_CLI_PROJECTION_CORRECTION` is a separate authorized follow-on from this remotely durable checkpoint, limited to projecting and testing `expected_ordinal` and `window_fingerprint` in `src/vip_fvs/cli_personal_local_library.py` and `tests/vip_fvs/integration/test_personal_local_library_search.py`. It must not change loader, authorization, or shared-core behavior. Native shell routing remains ownership-handoff pending.

Authoritative Architect conversation: <https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b1e4920-edf8-83eb-bc4c-3f56bb7d3b17>
