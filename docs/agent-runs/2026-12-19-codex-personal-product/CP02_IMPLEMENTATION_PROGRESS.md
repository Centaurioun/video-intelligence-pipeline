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

## CP02-T01–T25 preliminary disposition

| ID | Status | Current evidence / remaining work |
|---|---|---|
| T01 | PASS (synthetic) | Builder accepts exact commit/tree and rejects mismatch; build exact final implementation commit still required. |
| T02 | PASS (synthetic) | Deterministic file hashes; resolver rejects changed content. |
| T03 | PARTIAL | Allowlisted first-party packages, locks/config/schema included; actual staged release import closure run still required. |
| T04 | PARTIAL | Swift builder emits managed launcher configuration; native test blocked by local toolchain mismatch. |
| T05 | PARTIAL | Fixture launcher passes; combined environment MCP stdio init/tool discovery passes from checkout, but staged installed-release launch remains required. |
| T06 | PASS (fixture) | Installed probe verifies `vip_fvs` origin; actual release pass pending. |
| T07 | PASS (fixture) | Installed probe verifies Gate-0 origin; actual release pass pending. |
| T08 | PASS (fixture) | Installed probe verifies persistent index origin; actual release pass pending. |
| T09 | PASS (fixture) | Antigravity worktree paths are excluded from child `PYTHONPATH`. |
| T10 | PASS (fixture) | Codex worktree paths are excluded from child `PYTHONPATH`. |
| T11 | PASS (environment compatibility) | `uv pip check` reports 65 installed distributions compatible; exact lock drift is documented and installed-release startup remains pending. |
| T12 | PASS (fixture/static) | Model references are path-only; test verifies no model file copied into release. Actual model/index roots were not modified. |
| T13 | PASS (fixture) | Missing module produces interpreter-specific recovery guidance. |
| T14 | PASS (fixture) | Missing FFmpeg/FFprobe produces actionable error. |
| T15 | PASS (fixture) | Tamper, missing, unlisted-file and symlink corruption are rejected. |
| T16 | PASS (fixture) | Failed candidate validation keeps old `current`. |
| T17 | PASS (fixture) | New selected release resolved after successful activation. |
| T18 | PASS (fixture) | Previously resolved process keeps old immutable release identity/path. |
| T19 | PASS (fixture) | Rollback returns `current` to retained prior release. |
| T20 | PARTIAL | No source/library/index writes occurred during this work; a before/after exact identity comparison remains due. |
| T21 | PARTIAL | RC01 handover was not activated or modified; exact before/after identity comparison remains due. |
| T22 | PASS (scope observation) | No sudo, privileged install, package download or system mutation occurred. |
| T23 | PASS (source/test) | Normal Desktop builder path does not use stored checkout; worktree paths scrubbed; actual Swift suite blocked. |
| T24 | PARTIAL | Fixture origin probe includes `personal_local_model_worker`; actual committed release proof pending. |
| T25 | PARTIAL | Explicit `--development-runtime` preserves old Python/checkout bridge path in source and has a Swift test; native test blocked. |

## Remaining gates

Build the allowlisted release from the final committed tree in a unique temporary user-owned root; run the actual Desktop/MCP launcher paths and complete module-origin probes against it; validate lock/profile identities with the configured existing venv; test failed activation/rollback and path behavior end-to-end; capture T01–T25 evidence and source/index/RC01 integrity checks; run verifier/secret audit and independent code review. Actual owner-facing activation remains unauthorized. F02-R01/02/03/04/05 remain transferred to CP04/CP08/CP07 as specified in the RUL-393/394 rulings.
