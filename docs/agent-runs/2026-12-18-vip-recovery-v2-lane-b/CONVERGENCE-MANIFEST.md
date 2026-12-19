# VIP-RECOVERY-V2 Wave 01 — Lane B convergence manifest

## Identity and disposition

- Project ID: `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee` (task-assigned identity).
- Repository: `/Users/yusuf/Repos/video-intelligence-pipeline`.
- Isolated worktree: `/Users/yusuf/.codex/worktrees/ec12/video-intelligence-pipeline`.
- Branch: `integration/vip-recovery-v2`.
- Integration base: accepted F23 `78246b60a6dfa66eeadee02918872b866e5f2568`, tree `0ba27c95008c17f5250a130e946b0da582a9825d`; this branch was created at that exact commit, without reconstructing F23.
- Implementation commit: `b627ceedce17673cdb085645e4049ec94fa64a77`, tree `519342a3377ef8fe29cbe3b2abb014ac884bf242`.
- Scope: restore the accepted MCP stdio service and focused generated-only tests on F23. No canonical-main integration, real-media operation, provider call, protected model/runtime change, native app/Bridge launch, or PR merge.
- State: implementation and focused verification complete. The implementation branch checkpoint was published and fetched back at the exact same SHA; this final receipt update is a docs-only descendant. `mcp_tools.py` and E12 parity bytes are unchanged from the F23 anchor.

## Exact source and blob provenance

| Path | Source commit | Blob | Basis |
|---|---|---|---|
| `src/vip_fvs/mcp_server.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `d9b391da74002b227a0c07bc4b61b65ca4cff998` | Accepted E11 candidate tree; the server implementation is restored without changing its source. |
| `tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `d99c9d1afae372e46d5d63b8e4e7ad61d4bc4093` | Accepted E11 test-only explicit synthetic bootstrap. |
| `tests/vip_fvs/integration/test_mcp_server.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `b51df6dcc506857e5093fd848db14362ea9121c7` | Accepted E11 server integration suite. |
| `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `ce8e44e1301df6da00ce7cc871eedbe49a0da9e8` | Accepted E11 stdio startup and injected synthetic-route suite. |
| `tests/vip_fvs/integration/test_personal_local_mcp.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `6a6179681b60f769d3683c599b5392432f7335a3` | Accepted E11 integration coverage. |
| `tests/vip_fvs/unit/test_mcp_tools.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `36c6839bc16e81d1883c662b97f51e3903ea6cb1` | Accepted E11 unit coverage; one strict keyset expectation updated to retain E12 evidence. |
| `tests/vip_fvs/unit/test_personal_local_mcp.py` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `681ce790b4e5c3d228dab022bbf901c451f5d088` | Accepted E11 unit coverage; one exact hit expectation updated to retain E12 availability semantics. |
| `requirements/vip04-mcp.in` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `b6deb104962eb46c2ca2f4f89d8a80ef6e2e694a` | E11 MCP dependency input, pins `mcp==2.3.0`. |
| `requirements/vip04-mcp.lock` | `f4ab9da0f95205dee2c9447a3ed674722d272779` | `7514903d5c59a81da3765fa5d34180e04ce4dcef` | E11 MCP dependency lock; protected EG2 lock/environment untouched. |
| `src/vip_fvs/video_reference_context.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `66a6847d2252df0ddf58d02c3601be3311a108e3` | Exact D22 source dependency; accepted D22 successor `d6cb73d2c1e836b358b3e78ed0c980fc65fa5fc3` contains the same blob. Added under VIP-RUL-282 after closure verification. |
| `tests/vip_fvs/integration/test_video_reference_compatibility.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `8d34405a0eee796216ec396bd8915e61f8c5840e` | Direct test-helper import from the authorized MCP VIDEO_REFERENCE stdio suite. |
| `tests/vip_fvs/integration/test_video_reference_retrieval.py` | `7e3d59fd001966842cc12d5ada2afc0a391c0235` | `e11cf070dde7742b617bc8b81a557d0da12aaf4a` | Direct generated-fixture import from the authorized MCP VIDEO_REFERENCE stdio suite. |

E12-C2 source candidate `3213050daeef45defc88079d99455b74bfd07e8e` and acceptance successor `0d7f19c0bb899ee4a38ee8d11277b425bf3208e7` remain represented by F23. The F23 serializer blob is `src/vip_fvs/mcp_tools.py` = `3ee0732f0dae7c9bf9bca04d7636a017fd19e15c`; its accepted E12 source blob was `515ab9d27359fba21753850eda852285d334f560`. The present `tests/vip_fvs/integration/test_mcp_shared_parity.py` blob remains exactly `897efb895db5bccac0a5c586452a2a4ed37df9f9`. No earlier parity-test bytes were restored.

The earlier source commit `9439b27c3253c67a8affb0c7a2517206e29f53bd` was only a lineage locator. The server and E11 test blobs above come from the exact accepted E11 tree; the later D22 context/helper blobs are included only for the direct startup/test dependencies described below.

## Dependency and contract checks

1. **Source provenance:** `video_reference_context.py` is blob `66a6847d2252df0ddf58d02c3601be3311a108e3` at D22 source `7e3d59fd001966842cc12d5ada2afc0a391c0235`; accepted D22 receipt successor `d6cb73d2c1e836b358b3e78ed0c980fc65fa5fc3` contains the same blob.
2. **Direct dependency:** restored `mcp_server.py` reaches `cli._load_cli_video_reference_context()` when the separately committed synthetic registry config and commitment are supplied. That loader imports `video_reference_context`. The restored stdio test and explicit test bootstrap also import its loader/types. Without the module, the positive configured startup case exits with `MCP_SERVER_STARTUP_FAILED`.
3. **F23 compatibility:** the module's import closure resolves to F23-present paths: `eg2_runtime.py`, `video_serving.py`, `local_semantic.py`, `query_modality.py`, `reference_admission.py`, `retrieval_adapter.py`, `visual_rag_contracts.py`, and `experiments/persistent_local_index/video_persistence.py`. The focused combined suite passed with this exact module blob. No additional source subsystem was required.
4. **Operational boundary:** its exercised path uses generated synthetic fixtures and the pre-existing checked synthetic runtime. No model weights, protected environment, source media, external provider, or network runtime was accessed or changed.

The two D22 test files are direct test-only imports of the authorized `test_mcp_video_reference_stdio.py` fixture/setup helpers. They are not added as product runtime paths or independently selected test suites.

The B22 canonical result contract remains unchanged. Architect RUL-285 resolves the boundary: B22 remains VIDEO_WINDOW-only with its exact existing envelope/keyset, ranking, and zero-score nearest-candidate behavior; E12 availability remains in its existing separate operations/response schemas. This restoration preserves E12's Personal Local MCP availability fields without adding them to the canonical B22 hit DTO. No shared transport, Bridge, B22 schema, scorer, rank threshold, or source-availability inference was added. Lane C's shared transport implementation remains gated on publication of this verified B convergence successor; it must implement the corrected RUL-285 API without editing B-owned MCP consumers/tests.

## Verification record

Environment reused read-only: Python `3.13.18`; MCP `2.3.0` from `/Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv`; pytest `8.3.3`. No package was installed and no shared/protected environment was modified.

Final focused command (seven explicitly selected files; no skips):

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts:$PWD/tests/vip_fvs/unit:$PWD/tests/vip_fvs/integration" /Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_mcp_video_reference_stdio.py tests/vip_fvs/integration/test_personal_local_mcp.py tests/vip_fvs/unit/test_mcp_tools.py tests/vip_fvs/unit/test_personal_local_mcp.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py
```

Result: `47 passed in 13.04s`; no skipped tests. The MCP `pytest.importorskip("mcp")` guards were removed from the four restored MCP suites so absent SDK dependencies fail collection rather than silently skipping coverage. The E12 parity file and desktop test file remain unchanged.

Earlier failures retained for diagnosis:

- Initial probe command ended with `sed: ... tests/vip_fvs/integration/test_video_reference_retrieval.py: No such file or directory` (exit 2); this was a missing F23 file, not a shell-quoting or environment error.
- First focused run before E12 assertion updates: `3 failed, 44 passed`; failures were the missing D22 test helper import and strict expected keysets omitting E12 fields.
- Next run with helpers but before `video_reference_context.py`: `1 failed, 46 passed`; configured stdio startup exited with `MCP_SERVER_STARTUP_FAILED` because that dependency was absent.
- After restoring the exact accepted dependency closure and aligning strict tests to E12, the final 47-test command passed.

`git diff --cached --check` passed. `scripts/verify-workspace.sh --feature-worktree --expected-head 78246b60a6dfa66eeadee02918872b866e5f2568` passed with one explicit `SKIPPED / NOT_OBSERVED` check because external reference sources are unavailable. Its high-confidence tracked-file secret scan passed; development source-authorization enforcement was reported `DISABLED_BY_OWNER`; GitHub repository privacy was verified `PRIVATE`. Review: one independent static code review found no definite MCP correctness/security issue; it initially returned `NEEDS SCOPE RECONCILIATION` for the context/test-helper paths. VIP-RUL-282's four conditions were then verified for the context module, and the two helper modules were proven direct, test-only imports with exact accepted D22 blobs. Reviewer did not run tests; the 47-pass result is local execution evidence, not reviewer-reproduced qualification.

Final-tip verifier invocation with abbreviated expected HEAD `3a9de747` failed its input validation (`expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA`). Rerunning with exact HEAD `3a9de747cfa89ec6b8524b2ddca5fb072cdf2746` passed with the same single explicit reference-source skip.

## Exclusions and publication state

## Lane E signed-PTS composition checkpoint

- Integrated exact published Lane E commit `d688e7b879e34166c53a877cf0b8e56aee415cb5` (parent F23 `78246b60a6dfa66eeadee02918872b866e5f2568`, tree `1727c6a5b6d6364b8bd04bc29d4573d08c5fa207`) by a non-fast-forward merge into the exclusive integration branch. The merge base was F23; `git merge-tree` showed no conflicts. Exact Lane E commit ancestry is preserved.
- Lane E paths are `experiments/persistent_local_index/video_persistence.py`, `src/vip_fvs/eg2_runtime.py`, `src/vip_fvs/personal_local_video.py`, and three new signed-PTS test files. They have no overlap with B's authorized source/test paths; the three source files combine cleanly with the F23-based B changes. B's restored `src/vip_fvs/video_reference_context.py` remains unchanged.
- Compatibility checked: `video_reference_context.py` consumes persisted admitted VIDEO_WINDOW records; Lane E preserves the existing window identity and timebase fields while widening valid source/frame PTS to signed i64. Nonnegative generations retain storage schema v1; signed-coordinate generations use v2. Player seek seconds remain a separate optional nonnegative mapping; source PTS are not clamped or converted to playback coordinates. No sealed snapshots or user indexes were migrated. Negative-PTS AVPlayer behavior remains NOT_OBSERVED.
- Exact Lane E independent review disposition (Lane E thread `01a28827-5808-76e3-afd6-c8ca43f7c489`): no correctness or custody blocker; one nonblocking note that v2 DDL derives from v1 using deterministic string replacements, exercised by signed persistence round-trip tests. Lane E recorded 37 generated-only new tests passing and 122 passing/1 deselected in its focused regression set after an unrelated missing-`torch` failure; this integration did not repeat that full standalone suite.
- Focused composition command on the merged tree used the existing Python 3.13.18 / pytest 8.3.3 environment and selected the three signed-PTS suites plus `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`: `39 passed in 2.17s`. This checks signed persistence/runtime/playback projection together with the restored MCP VIDEO_REFERENCE startup path. Synthetic fixtures only; no media/runtime/model/provider/native app operation.
- At this checkpoint, Lane C shared transport was not yet present. It was integrated later under the follow-up direction; see the subsequent shared transport section below.

## Lane C shared transport and MCP consumer checkpoint

- Integrated exact published Lane C helper commit `cb78562995d774d45fd8c966caf86863b28c1d66` (tree `be19bf9b85b6f5f64d6677ae50ed5cb6c8336973`, parent B checkpoint `7af1f88dcf688f250ce100e6c12ad84c1e34287c`) by a non-fast-forward merge. The current integration base before merge was Lane E composition tip `092b805aad000fbdf74051d72d4ab363eadfa48d`; merge-tree reported no conflicts. Lane C changed only `personal_local_search_transport.py` and its unique new unit/integration test files.
- B-owned adapter changes are limited to `src/vip_fvs/mcp_server.py` and `src/vip_fvs/mcp_tools.py`: MCP now uses C's library startup argument registrar and reopen-only opener; the E12 aggregate library MCP operation delegates authorized lease execution and binding validation to `execute_personal_local_library_search`, retaining its current E12 response mapping and `source_availability=UNKNOWN` / `source_availability_evidence=NOT_OBSERVED` fields. Its distinct `search_personal_local` VIDEO_WINDOW projection remains unchanged. `tests/vip_fvs/integration/test_mcp_shared_parity.py` remains byte-for-byte unchanged.
- Lane C's `serialize_personal_local_library_search_b22` remains a distinct serializer and is not called by the E12 MCP tool. B22's accepted consumer contract defines semantics but not an exact hit keyset; Lane C retains existing library hit metadata fields pending that contract evidence. No new B22 envelope or keyset is introduced by the MCP E12 adapter.
- Combined focused command selected MCP server, MCP VIDEO_REFERENCE stdio, Personal Local MCP unit/integration, MCP tool unit, MCP shared parity, desktop shared retrieval, and Lane C's unique transport unit/integration suites: `53 passed in 9.67s`. Synthetic/generated fixtures only. This is composition evidence, not real runtime, model, media, or native app qualification.
- Lane C's exact review disposition: independent focused review found no blockers; its focused transport and library search suites passed 15 tests, workspace verifier passed with external reference sources skipped as `NOT_OBSERVED`, and Gitleaks reported no leaks. Its published helper API includes shared startup args/opener, typed `execute_personal_local_library_search`, and separate `serialize_personal_local_library_search_b22` / Bridge composition helper.
- Lane E preview custody commit `a8090f9c18fb927fca615b91b40c6857f24502de` (parent `d688e7b879e34166c53a877cf0b8e56aee415cb5`) was subsequently integrated by a non-fast-forward merge under the Architect follow-up. Its exclusive changes are `src/vip_fvs/preview_cache.py` and `tests/vip_fvs/unit/test_preview_cache.py`; `merge-tree` showed no conflicts. E reported 34 generated-only tests passing and an independent review with no blocker. Its exact-tip verifier passed with one external reference-source check skipped as `NOT_OBSERVED`; Gitleaks was clean.
- Combined MCP, Lane C transport, and Lane E preview focused suites on the final composition: `76 passed in 9.45s`. No full Lane C or Lane E standalone suite was repeated. Fixtures were synthetic/generated; no real media, model/runtime, provider, or native app operation occurred.
- B22/E12 boundary remains: the E12 aggregate MCP operation delegates shared execution validation and keeps its existing E12 response fields, including source availability. It does not call C's separate B22 serializer. The B22 hit-keyset precision remains an open contract detail as recorded by C; the separate `search_personal_local` projection remains unchanged.

Follow-up publication checkpoint: `integration/vip-recovery-v2` at `243e8b2467ec948e7edf1d443ff6448875bd6e95`, tree `b10bdea4e132735091d8b83a9214eab8327fad97`; after push and explicit exact-ref fetch, local and `origin/integration/vip-recovery-v2` matched (`0/0` ahead/behind) and the worktree was clean. The exact-tip workspace verifier passed with one external reference-source integrity check skipped as `SKIPPED / NOT_OBSERVED`; it reported development source-authorization enforcement `DISABLED_BY_OWNER`. Gitleaks scanned the F23-to-tip history (10 commits, about 218 KB) and found no leaks. At the same check, local `main` and `origin/main` both remained `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`. This manifest update is a docs-only descendant and will be published after exact-tip verification.

No PRs #383–386 merged. No force-push, canonical-main integration, real-media access, model/provider request, production runtime, or native app/Bridge launch occurred. The verifier's GitHub privacy metadata query and Git origin fetch/push were performed under this publication authorization; no model/provider or media egress occurred. Canonical `main` is not changed by this lane.
