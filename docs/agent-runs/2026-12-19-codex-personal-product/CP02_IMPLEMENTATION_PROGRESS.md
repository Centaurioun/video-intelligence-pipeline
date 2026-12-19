# CP02 Implementation Progress

**Authority:** `VIP-RUL-393` and continuation/recovery requirements in `VIP-RUL-394`; plan: [CP02 versioned runtime implementation plan](../../superpowers/plans/2026-12-19-vip-cp02-versioned-runtime-implementation.md).

## Current implementation

- CP02-A: allowlisted source-release builder reads committed Git blobs at an exact commit/tree, preserves `application/src` and `application/experiments`, includes the required Gate-0 schema, model runtime identity descriptor, direct/runtime lock files and common launch support, hashes each shipped file, rejects dirty-worktree payload dependence, tests/evidence/media/model/cache directories and credential-pattern matches. Synthetic Git fixture tests pass.
- CP02-B: common resolver pins `current` to one canonical immutable release per process, checks every manifest hash and the complete on-disk inventory, rejects symlinks/path escape, validates exact existing Python environment compatibility, exact EG2 package profile and direct MCP pins, checks FFmpeg/FFprobe, references external model assets without opening/copying them, sanitizes import path overrides and supplies stable user data roots.
- CP02-C: stable shell launcher dispatches Desktop/MCP/info from one versioned release; Desktop bridge construction uses the stable launcher and no inherited worktree `PYTHONPATH`. Existing checkout/Python override is available only with explicit `--development-runtime`. No MCP client config was written.
- CP02-D: generated tests cover stage validation, activation, pointer switch, release retention, rollback, failed-stage preservation, and an already-running resolution retaining the old release.
- CP02-E: generated fixture builder/resolver/launcher acceptance subset passes **17 tests**. The implementation is preserved from an interrupted attempt and reconciled below; this is evidence for the candidate, not retrospective acceptance.

## Initial model-free evidence

Interpreter used for this test set: `/Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313/bin/python` (Python 3.13); pytest 9.2.0. The user-owned runtime candidate interpreter `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` was separately checked read-only against the 65 distribution requirements selected from its existing MCP/EG2 runtime profile: validation returned Python 3.13.18, arm64, with all required distribution metadata present. No packages were installed or downloaded.

Command:

```text
PYTHONPATH=scripts /Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313/bin/python -m pytest -q --import-mode=importlib tests/scripts/test_vip_runtime_build_release.py tests/scripts/test_vip_runtime_resolver.py
17 passed
```

The independent project Swift package command `swift test` did not build or run tests: Swift 6.3.3/Xcode 27.3 rejected `-target-arch-variant` and reported `no such module 'CryptoKit'`. No source-level Swift result is claimed. This appears to be the previously recorded local compiler/SDK mismatch; its root cause remains unverified. No downloads or privileged toolchain changes were attempted.

The separately authored `vip04-mcp.lock` and EG2 lock disagree for `httpcore2`, `httpx2` and `idna`. The already-existing combined environment reports `httpcore2 2.18.1`, `httpx2 2.18.1`, `idna 3.21`, MCP 2.3.0, NumPy 2.5.5 and Torch 2.15.0. The resolver therefore preserves both lockfiles, checks all distributions exist, enforces the qualified EG2 versions and direct MCP `mcp==2.3.0` / `mcp-types==2.3.0`, and does not manufacture a merged transitive lock. A test covers this distinction.

### CP02-F01 — dependency-lock divergence investigation (RUL-394)

The existing combined interpreter was checked without mutation at `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` (Python 3.13.18, arm64). Installed `httpcore2==2.18.1`, `httpx2==2.18.1`, and `idna==3.21` differ from the MCP lock's exact 2.17.0, 2.17.0, and 3.20 pins, while matching the EG2 lock. MCP and mcp-types are both 2.3.0. `uv pip check --python <that interpreter>` checked 65 installed distributions and reported all installed packages compatible. The interpreter does not include the `pip` module, so `python -m pip check` was unavailable; `uv pip check` provided the environment consistency check without installing anything. Repository inventory also showed that the EG2 runtime descriptor names `requirements/vip-eg2-mps-py313-darwin-arm64-v2.in`, but only its exact `.lock` file exists in the commit. The release builder/resolver now require and use the checked-in lock, not the absent `.in`; the descriptor's direct-requirements pointer remains a source-data inconsistency and is retained as an explicit limitation rather than synthesizing requirements.

An exact environment inventory is persisted at [CP02_ENVIRONMENT_FINGERPRINT.json](CP02_ENVIRONMENT_FINGERPRINT.json): 65 normalized package/version records, interpreter identity, lock identity and the inventory SHA-256 `5e9ef4385f3ce41e42f7825500bc43e7a3eafad64fbac75a58377d2ffe9aa9c9`.

Model-free imports of `mcp`, `mcp.types`, `vip_fvs.mcp_server`, `vip_fvs.eg2_model_loader`, `vip_fvs.local_semantic`, and `persistent_local_index` succeeded with source roots `src:experiments`; application module origins resolved to this campaign checkout. A real model-free MCP stdio client initialized protocol `2025-11-25` and discovered five tools (`candidate_detail`, `search`, `search_hybrid`, `search_intelligence`, `similarity`) using the combined interpreter and generated temporary manifest/index. No model was loaded. The committed EG2 runtime descriptor's lock SHA-256 matched both the exact EG2 lock bytes and runtime ID suffix (`f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`); descriptor Python and architecture match Python 3.13.18/arm64. Its authorization explicitly has model load/inference disabled.

Disposition: the declared MCP/EG2 lock transitive pins diverge, but no installed-environment incompatibility or model-free MCP failure was demonstrated. Reuse of the existing combined environment (Option A) is the preferred candidate for this release. This does not establish that the MCP lock can reproduce the combined environment, and the resolver's declared-lock representation remains a portability/reproducibility limitation. No dependency pins or environment contents were changed; no registry or package download was used.

## Interrupted-work reconciliation under RUL-394

Recovery inventory is durable in the ledger and the original patch/archive hashes are recorded there. The preserved implementation is a coherent candidate and remains subject to review:

| Area | Reconciliation | Evidence/status |
|---|---|---|
| Builder and manifest | Compliant with exact committed Git blob source, tree binding, allowlisted roots and hashed inventory; tests cover credential-like fixture rejection and exclude generated/test/media families. An initial exact commit build exposed a required-but-absent EG2 `.in` file; it was corrected to use the existing lock. Installed MCP startup then exposed missing `gate1`–`gate3` source roots; all are now included. | Regression subset passes; rebuild final corrected commit and rerun installed MCP startup. |
| Resolver | Compliant with one immutable release resolution, inventory/hash/path checks, interpreter and dependency probes, model paths by reference, media-tool diagnostics, stable data roots and import-path sanitization. The installed startup probe now imports the lazy source-adapter closure. It also preserves the lexical Python executable path so a venv's symlink does not bypass its installed packages. | Synthetic tests pass; rebuild/activate corrected release and repeat actual runtime probe. |
| Desktop/MCP | Stable launcher and normal Desktop runtime selection follow the approved shared resolver; explicit development mode preserves checkout override; MCP client config was not written. | Actual staged release launch and native Desktop boundary remain incomplete/unverified. |
| Activation/rollback | Candidate stages and validates before pointer switch; retains prior releases and avoids automatic deletion. | Fixture tests pass; actual isolated temporary-root activation/rollback remains required. |
| CP04 | Preliminary report is source-based analysis only; no model owner/service/socket was implemented. | Read-only scope compliant; RUL-393/394 require more design on crash and resource ownership. |
| Dependency declaration | Existing combined runtime works model-free despite exact MCP transitive pins differing. | Environment is internally consistent and MCP starts; reproducible lock equivalence remains unverified. |
| User assets and historical runtime | No RC01 activation, source media, model, admitted index, library or client configuration was intentionally modified. | Exact preservation checks still required; native Desktop and existing RC01 invocation compatibility are not established. |

The worktree inventory at reconciliation is: modified `VIPDesktopApp.swift`, `BridgeEnvelopeTests.swift`, and `LEDGER.md`; untracked CP02 plan/progress, CP04 preliminary analysis, `scripts/vip_runtime/`, and two runtime test files. Generated `.build/` is present but excluded from source changes and is preserved. The model-free environment investigation above did not mutate it or any runtime environment.

Independent source-review results are in [CP02_INDEPENDENT_REVIEW.md](CP02_INDEPENDENT_REVIEW.md). The native reviewer found no confirmed must-fix defect in the reviewed runtime/launcher/Desktop slice. The initial activation concern was withdrawn after examining atomic pointer replacement; pointer-replacement fault injection itself remains untested.

## CP02-T01–T25 preliminary disposition

| ID | Status | Current evidence / remaining work |
|---|---|---|
| T01 | PASS | Builder used exact source commit `30d235cf0c6d060e20d7ce218c45066078c949e3` and tree `e0eb491c0c4b4d8e6583994b9a0c9164a35a570b`; emitted matching manifest identity. |
| T02 | PASS | The builder emitted a 259-file hash inventory; activation validated every entry and resolver revalidated the published tree. |
| T03 | PASS (model-free startup closure) | Activation's installed import probe imports bridge, MCP server, source adapter, worker, Gate-0, Gate-3 and persistent index from release roots. Initial omission of Gate 1–3 was found by actual MCP startup and corrected. |
| T04 | PASS (model-free entrypoint + Swift suite) | Actual installed Desktop launcher invoked `vip_fvs.bridge --help`; native `xcrun swift test` passed 349 tests with 7 skipped after explicit development-mode test fixtures were corrected. |
| T05 | PASS (model-free installed integration) | Actual installed stable MCP launcher initialized stdio protocol `2025-11-25` and listed five tools: `search`, `search_intelligence`, `similarity`, `candidate_detail`, `search_hybrid`. |
| T06 | PASS | Installed release import origin for `vip_fvs` is under release `application/src/vip_fvs`. |
| T07 | PASS | Installed release import origin for `gate0.canonical_json` is under release `application/src/gate0`. |
| T08 | PASS | Installed release import origin for `persistent_local_index` is under release `application/experiments/persistent_local_index`. |
| T09 | PASS (installed launch) | Desktop and MCP were invoked with synthetic Antigravity source paths in inherited `PYTHONPATH`; resolver replaced them with release source roots. |
| T10 | PASS (installed launch) | Desktop and MCP were invoked with synthetic Codex worktree paths in inherited `PYTHONPATH`; resolver replaced them with release source roots. |
| T11 | PASS (environment compatibility) | `uv pip check` reports 65 installed distributions compatible; exact MCP-vs-EG2 lock drift is documented. Installed resolver checked 65 profile distributions and used the existing venv Python 3.13.18 arm64. |
| T12 | PARTIAL | Release contains no model files and resolver supports path-only references; this temporary smoke config declared zero model roots, so configured Owner model identity/path was not exercised. |
| T13 | PASS (fixture) | Missing module produces interpreter-specific recovery guidance. |
| T14 | PASS | Installed resolver found `/opt/homebrew/Cellar/ffmpeg/9.0.2/bin/ffmpeg` and matching `ffprobe`; missing-tool actionable error is covered by fixture tests. |
| T15 | PASS (fixture) | Tamper, missing, unlisted-file and symlink corruption are rejected. |
| T16 | PASS (fixture) | Failed candidate validation keeps old `current`; the production resolver also rejected an altered release inventory. |
| T17 | PASS (temporary isolated activation) | The fully staged release was published to a temporary workspace and selected by `current`; no Owner runtime was activated. |
| T18 | PASS (fixture) | Previously resolved process keeps old immutable release identity/path. |
| T19 | PASS (temporary isolated activation) | A successor release was actually activated in the temporary workspace, selected by the resolver, and rolled back to prior release `30d235cf0c6d-e0eb491c0c4b`; both release directories remained present. |
| T20 | NOT_OBSERVED | The isolated release workspace is separate from libraries/indexes; no owner library/index before/after digest set was captured. |
| T21 | PASS (preservation comparison) | The 52-file CP00 RC01 handover preservation manifest verifies; live handover and checkpoint compare equal excluding separately preserved `runtime/` state. No RC01/runtime/index writes occurred. |
| T22 | PASS | No sudo, privileged install, package download or system mutation occurred; release staging/activation used temporary user-owned directories. |
| T23 | PASS (model-free runtime) | Normal Desktop bridge launch uses stable current release; no implicit checkout fallback; synthetic worktree import paths are removed. Swift UI test remains unexecuted. |
| T24 | PASS (installed import probe) | `personal_local_model_worker` origin is under installed release `application/src/vip_fvs`; no model worker/model load was invoked. |
| T25 | PASS (Swift regression suite) | Explicit `--development-runtime` tests preserve the legacy checkout/Python launch path; historical pilot runtime operation itself was not run. |

### Installed-runtime and preservation evidence (RUL-394 continuation)

Final corrected source-release candidate: commit `30d235cf0c6d060e20d7ce218c45066078c949e3`, tree `e0eb491c0c4b4d8e6583994b9a0c9164a35a570b`. Builder output was staged and activated only at `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/vip-cp02-release-check-4/workspace`; resulting release `30d235cf0c6d-e0eb491c0c4b` contains 259 inventoried files. Resolver validated the release, 65 installed distributions, Python 3.13.18 arm64, and FFmpeg/FFprobe. The active pointer selected the release in that isolated workspace only.

The actual installed Desktop shell entrypoint was run as `/bin/sh <release>/launchers/vip-runtime.sh desktop --help`; this reached the packaged `vip_fvs.bridge` parser with attacker-like inherited Antigravity/Codex `PYTHONPATH` values. Installed MCP was launched by `/bin/sh <release>/launchers/vip-runtime.sh mcp ...`; a generated, non-media manifest/index plus the deterministic fake embedder completed stdio initialization at protocol `2025-11-25` and tool discovery for five tools. Exact origins were separately observed under the installed release for `vip_fvs`, `gate0.canonical_json`, `gate3.authority`, `persistent_local_index`, and `vip_fvs.personal_local_model_worker`. No actual EG2/model load occurred.

`xcrun swift test` on the candidate completed **349 tests, 7 skipped, 0 failures**. Its first execution exposed eight stale expectations in concurrency tests using fake Python/checkouts; those fixtures now explicitly select development-runtime mode, preserving the intended isolation test contract. The successful rerun still emitted existing Swift concurrency warnings and macOS Contacts/CoreData XPC warnings; neither produced test failures.

The local preservation manifest `/Users/yusuf/VIP-Workspace/preservation/rc01-handover-checkpoint-20261219.sha256` verifies all 52 preserved handover/state files when run from its recorded parent directory. `diff -qr --exclude=runtime` found no difference between the current RC01 handover and the checkpoint's shared app/config paths; the separately preserved owner runtime state exists only in the checkpoint. This is a current handover-to-checkpoint comparison, not a before/after digest of every external library/index root. T20 remains `NOT_OBSERVED`.

Temporary isolated activation/rollback used a successor release built from commit `b94fc0edcef2b6058a00dc29995327165899fee3` / tree `ed3460292c1c5917b6f33b2618b6984850ea0224`, release ID `b94fc0edcef2-ed3460292c1c`. The resolver selected it, then explicit rollback restored the prior release ID and left both release directories intact. This is generated-user-data runtime lifecycle evidence, not Owner installation.

Initial real-release attempts found and corrected (a) an incorrect requirement for an EG2 `.in` file absent from the Git tree, (b) missing Gate-1/2/3 source roots that caused MCP adapter imports to fail, and (c) resolving a virtualenv Python symlink to its base interpreter, which lost NumPy. A later direct manifest-generation probe wrote bytecode into an already published temporary release; resolver integrity validation rejected that modified tree. The final run used a fresh temporary release with bytecode writes disabled. Temporary failed workspaces are retained for evidence; none is the Owner's runtime.

## Historical execution checklist (superseded by the closure disposition below)

Build the allowlisted release from the final committed tree in a unique temporary user-owned root; run the actual Desktop/MCP launcher paths and complete module-origin probes against it; validate lock/profile identities with the configured existing venv; test failed activation/rollback and path behavior end-to-end; capture T01–T25 evidence and source/index/RC01 integrity checks; run verifier/secret audit and independent code review. This was the forward-looking checklist before those activities were completed, not current status.

## Authoritative CP02 closure — VIP-RUL-395

**Status: CP02_ENGINEERING_ACCEPTED_WITH_RETAINED_VERIFICATION_LIMITS.** RUL-395 independently inspected the evidence documents and accepted CP02 for engineering scheduling. The binding matrix disposition is PASS within recorded scope for T01–T11, T13–T19, T21–T25; T12 remains PARTIAL; T20 remains NOT_OBSERVED. CP02-F01 selects the existing combined environment as the qualified local runtime candidate, while lock reproducibility divergence remains documented and no environment reconstruction or package change is authorized.

Transferred requirements: CP02-R01 actual model-reference resolution/identity verification to CP06 (actual model execution remains CP08); CP02-R02 external library/index before/after digest to CP06/CP08, with no fabricated before-state receipt; CP02-R03 native installed GUI/retrieval workflow verification to CP06; CP02-R04 exact final CP06 candidate build identity and independent verification; CP02-R05 pointer-replacement failure injection to CP06 or CP07. No installed native GUI session or GUI retrieval workflow was observed. The tested source release (`30d235cf`), independent review candidate (`b94fc0ed`) and final evidence checkpoint (`692ad916`) are distinct trees and must not be described as one identical tested tree.

The CP02-A–E mechanism and reported verification are complete within those bounds. Owner-facing activation remains unauthorized. The earlier “Remaining gates” checklist above is historical and is not an open CP02 task list. CP02 is closed for engineering scheduling; future transferred requirements remain active in their destination packages.
