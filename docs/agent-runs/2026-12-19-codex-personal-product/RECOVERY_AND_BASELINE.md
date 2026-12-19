# CP00 Recovery and Baseline Record

**Ruling:** `VIP-RUL-385`\
**Observation date:** 2026-12-19\
**Worktree:** `/Users/yusuf/.codex/worktrees/vip-personal-product-completion-20261219`

## 1. Repository and Git state

- Repository remote: `https://github.com/Centaurioun/video-intelligence-pipeline.git`.
- Canonical main checkout is `/Users/yusuf/Repos/video-intelligence-pipeline`, on `codex/vip07-evidence-first-discovery` at `7c94502fd168e903217728c5e89d5d772d238172`, tree `a1903b8d9583bc5cca3a1395cfdff9da0dbee2bc`.
- That primary checkout had a pre-existing modified `AGENTS.md`; it was not changed, stashed or discarded.
- Its fetch refspec names only the active VIP branch. `git ls-remote` independently observed both `origin/antigravity/vip-teamwork-completion-20261219` and `origin/backup/vip-discovery-local-sample-rc01-20261219` at `f2829156b3250fdd2138636664ad9a2f1377114d`. Those refs were then fetched explicitly and both local remote-tracking refs resolved to commit `f2829156...`, tree `cdf07bf0da9504242c6af73e6abfb31cf20b080c`.
- `origin/main` and local `main` both resolved to `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`, tree `149c5ecf218c331f9f3bc3bc8aad684727208475`.
- New isolated worktree and branch: `/Users/yusuf/.codex/worktrees/vip-personal-product-completion-20261219`, `codex/vip-personal-product-completion-20261219`, created from exactly `f2829156...`. Initial clean tree was `cdf07bf0...`.
- The local Antigravity-managed completion worktree is retained at `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/vip_completion_mission_387`, commit `f2829156...`. It was not modified by CP00.

## 2. Local RC01 preservation and integrity

Existing local handover: `/Users/yusuf/VIP-Workspace/handover/VIP-DISCOVERY-LOCAL-SAMPLE-RC01` (26 files, 4.2 MB). Existing private campaign evidence: `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork` (26,131 files, approximately 2.3 GB). Existing environment: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` (approximately 974 MB). Original source library: `/Users/yusuf/Movies/ballet-samples` (8 files, approximately 324 MB).

A non-destructive local checkpoint was created at:

`/Users/yusuf/VIP-Workspace/preservation/rc01-handover-checkpoint-20261219`

It includes the 26-file app/config handover and the 1.3 MB `owner-rc01-runtime` state, including the admitted index generation and previews. The checkpoint is 5.5 MB across 52 files. A complete path-set and SHA-256 comparison matched all 52 source files against the copy. Its manifest was then checked with `shasum -a 256 -c`: 52 OK, 0 failed. The manifest is `/Users/yusuf/VIP-Workspace/preservation/rc01-handover-checkpoint-20261219.sha256`, SHA-256 `b10ec7fd83bd3a5978f6a4e3df8cedc50252d1935d9721f88f58dc073cec974f`. The app executable matched source/copy (`533d8eca8d1aa41187265a0d88a87705a3e68b5ccf507d408afbb551bc4987ac`); the retrieval config matched source/copy (`1bccb43016adc914733dc995d292c86fc70299d4fb6dce1b527237da2de36ba7`); and `vectors.f32` matched source/copy (`bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4`). The existing evidence archive, environment/model caches and source-media library were not duplicated or moved.

All eight current source files listed in the owner C11 manifest were read and their SHA-256 values matched the manifest; no source writes were performed. The manifest digest is `ed714207115c10ed865e6f2b7b0e5cb4ad5ad14cdde1424ab381be1c94c47510`. The admitted index is at `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/owner-rc01-runtime/index-root/video_generations/7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19/33333333-4444-4555-8666-777777777777/`; the generation manifest digest is `b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae`, and vector hash is `bf5300f3...` as above. The handover runtime's root-level `collections.sqlite3` is currently absent; the separately reported D24 evidence database remains in the private evidence archive. CP00 did not claim that saved D24 collections are in the Owner handover.

## 3. Engineering environment and methodology availability

- Real-EG2/MCP interpreter exists at `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python`: CPython 3.13.18, arm64, `torch 2.15.0`, `numpy 2.5.5`.
- Its E21 environment manifest exists at `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/e21-env/vip-eg2-v2-mcp-py313.manifest.json`, SHA-256 `fce1fe2ed235c02d30222df02bda0f954e6b309a1ffd44d092d6fa87d2cf6ff0`.
- Python path and packages were inspected only; no package install, model call, index build or product test was performed.
- The available skill catalog does not expose a separately installed Superpowers plugin. The home-level `~/.agents/skills` links for `brainstorming`, `dispatching-parallel-agents`, `writing-plans`, `test-driven-development`, `systematic-debugging`, `verification-before-completion` and `requesting-code-review` resolve to existing `SKILL.md` files under the user-level CherryStudio skills directory; their workflow descriptions were inspected. No skill was applied for this documentation-only package. Six-cycle refinement records are indexed under `docs/audits/` and `docs/superpowers/`.
- Native Codex `create_thread` is exposed, but the current tool schema selects a project and a branch/worktree starting state, not an exact existing worktree path. The required project + isolated worktree + branch + exact base binding therefore was not verifiable for a new child root. No worker was silently substituted; the four bounded investigations were performed read-only by the controller.
- Current campaign worktree starts with a clean source tree at the ruling's exact base. No shared environment mutation was performed.

## 4. Read-only investigations

### I1 — Authority simplification

Active enforcement is spread across `src/vip_fvs/local_policy_authority.py`, `pilot_authority.py`, `actual_pilot_search_transport.py`, `query_analysis_authorization.py` and `local_v2_session.py`. The qualified RC01 open-query path uses explicit `LOCAL_POLICY`, a policy expiry, max-query/max-model-load budgets, a canonical durable ledger and one resident model load per session. `HARDWARE_SE` is an explicit alternative branch, not an automatic fallback. The eight-video RC01 handover policy is finite (64 query slots and two session/model-load starts). Resource sampling, offline checks, per-operation input validation, emergency stop and MPS ownership are reliability controls, not lifetime quotas. `native/source-authority/` retains a separate Secure Enclave/key-pin/interactive enrollment tool path; CP00 found it in historical/optional source-authority infrastructure, not in the handover launcher. No enforcement was changed.

### I2 — Runtime independence

The local `launch-vip-desktop.command` explicitly sets `PYTHONPATH` to `.gemini/antigravity/.../vip_completion_mission_387/{src,experiments}` and `--project-root` to that same worktree. The handover executable, user-level environment, handover config and evidence index are outside it. The runbook's copy-ready MCP config has the same Antigravity-rooted `PYTHONPATH`. Thus the existing delivery is not independent of the Antigravity worktree even though the Python environment and model are elsewhere. The runbook describes FFmpeg at `/opt/homebrew/bin/ffmpeg` and `ffprobe`; Desktop bridge is launched as a Python subprocess. The current design stores admitted index/policy, collection database and preview cache under the index root. No replacement runtime was built in CP00.

### I3 — Eight baseline Python failures

The exact eight node IDs are recorded in `F23_ACCEPTANCE_RECEIPT.md`: seven under `tests/vip_fvs/unit/test_personal_local_search.py` (`test_search_constructor_gate_is_distinct_from_build_construction_gate`, `test_query_execution_gate_checks_constructor_boundaries_and_limits`, `test_query_execution_gate_refuses_post_constructor_limit_before_query`, `test_query_execution_gate_refuses_after_query_before_success`, `test_query_resource_report_marks_unavailable_metrics_not_observed`, `test_query_deadline_is_checked_before_constructor`, `test_controlled_loader_rejects_incompatible_query_gate_combinations_and_has_valid_control`) and one under `tests/vip_fvs/unit/test_semantic_index.py` (`test_protocol_and_adapter_delegate_without_loading_models`). The tests assert query-constructor and resource-gate boundaries or the semantic-index adapter delegation contract. F23 documents them as inherited from `d8cf5ab9` and reports no additional failures on its candidate. CP00 did not run tests, so current test failure output, per-test root causes and baseline/current chronological RED are `NOT_OBSERVED`; no test or implementation was modified.

### I4 — Concurrency and library-management orientation

Desktop owns a long-lived `vip_fvs.bridge` child; standalone MCP owns a server process. RC01 actual-pilot retrieval holds `GlobalMPSConcurrencyLock` at `~/Library/Application Support/Centaurioun/VIP/actual-pilot-mps.lock` for the resident model lifetime, so its own runbook requires Desktop and MCP to be serialized. Existing components include persistent semantic-index APIs, multi-source indexing, personal-local library snapshot/session/CLI flows, library catalog/preview/playback views, and independent MCP read/search. The current Desktop Library surface reads and searches existing catalog content; targeted source inspection found no native folder picker or Desktop-driven general-purpose indexing workflow. Neither model sharing nor a new library-management design is selected by CP00.

## 5. Proposed CP01 design frontier (no implementation authorization)

1. **Separate personal runtime from evidence/authority flows.** Candidate: introduce a clearly named normal personal-use authorization path with no cumulative query, session, model-load or pilot-expiry quota; retain all historical `LOCAL_POLICY`, `HARDWARE_SE`, source-authority, build/admission and frozen-study contracts unchanged. Keep live query input validation, resource ceilings, cancellation, emergency stop, offline mode and durable provenance.
2. **Make session lifetime operational, not cumulative.** Candidate: permit repeated starts and model reloads over the product lifetime while retaining one controlled model owner per active runtime, bounded concurrent requests, process cleanup and crash recovery.
3. **Establish a CP01 acceptance seam first.** Inventory runtime entry points and configuration consumers; add focused tests that distinguish personal-product behavior from frozen pilot authority, show repeated queries/session restarts are allowed, and prove operational limits still fail closed. Preserve fixed-query and hardware-backed historical behavior. Do not change lock architecture (CP04) or paths (CP02) in CP01.

**Risks/compatibility:** selection of a normal personal path must not silently rewrite or bypass admitted pilot evidence; startup arguments and UI must not present historical budget state as a personal-use limit; removing lifetime budgets must not allow uncontrolled concurrent model memory. Proposed acceptance is repeated local query/session use without cumulative exhaustion, bounded active resource use, unchanged source/index identities, historical authority tests preserved and no mandatory Secure Enclave/signing/sudo in that personal path. These are proposals pending RUL-385's CP01 decision.

## 6. CP00 disposition and recovery

No product code, tests, manifests, model or source-media content were changed. No tests were run. Bootstrap records live under `docs/agent-runs/2026-12-19-codex-personal-product/`. The initial campaign commit/tree `e9af58b4b4248d35b44f4e6a2b4af354e06d7896` / `4d59c64ab470f859acb8afea076d0d37ef7aa9e1` was pushed to `origin/codex/vip-personal-product-completion-20261219` and independently fetched at the same commit/tree. The workspace verifier passed with one unrelated source/map integrity check skipped as `NOT_OBSERVED`; high-confidence secret scan found no tracked-file matches. To resume after interruption, inspect this file and `LEDGER.md`, verify `git -C /Users/yusuf/.codex/worktrees/vip-personal-product-completion-20261219 status --short --branch`, verify branch/base/remote HEAD, and continue only from the next actual ruling in the designated Architect conversation.

## VIP-RUL-411 execution state — PAUSED

This execution state supersedes earlier “continue” instructions until the Owner explicitly resumes the campaign. No operation was in progress at the pause boundary. Preserve all worktrees and do not commit, push, merge, sign, install, activate, or modify canonical main.

| Worktree | HEAD/base | Exact candidate tree | State |
|---|---|---|---|
| `/Users/yusuf/.codex/worktrees/vip-rul410-cp04-integrated-20261219` | `96da43e38dce3115d05b1d59770e77d10e69269c` | `3f1a95399ab3dafb97b327dc3f0666b56239c439` | CP04 integrated qualification baseline; checkpoint `/Users/yusuf/.codex/vip-rul410-preservation-20261219-23`; independent receipt-only follow-up PASS. |
| `/Users/yusuf/.codex/worktrees/vip-rul410-cp05-integrated-20261219` | `96da43e38dce3115d05b1d59770e77d10e69269c` | `2fcde1905c8b69df2131da168cbedaa730d6d522` | CP05 coherent integration baseline; checkpoint `/Users/yusuf/.codex/vip-rul410-preservation-20261219-26`; independent receipt-only review PASS. |
| `/Users/yusuf/.codex/worktrees/vip-rul410-cp05-e-20261219` | detached at `96da43e38dce3115d05b1d59770e77d10e69269c` | staged tree `2fcde1905c8b69df2131da168cbedaa730d6d522`; pre-ledger working-tree tree `69c4c93e9baa61cbd4637041154f634e831b1c78` | CP05-E partial generated-only implementation; staged baseline plus unstaged tracked edits and two untracked E files. No independent E review. |

The pause overlay at `/Users/yusuf/.codex/vip-rul411-pause-20261219` contains the exact unstaged diff, copies of untracked E source/test files, status snapshot, and SHA-256 inventory. Base it on checkpoint `-26` to reconstruct the pre-ledger working tree. Campaign ledger and this execution-state record are the only files added by the pause update; the primary checkout’s pre-existing `AGENTS.md` modification remains untouched.

Last results before pause: CP05 integrated baseline suite 149 passed; CP05-E combined focused suite 155 passed in 13.77s before the final declared-unit accessor/test change; targeted job/indexing tests 13 passed after that change. These generated tests used the existing Python 3.13 project environment with `PYTHONPATH=src:experiments` and `TMPDIR=/tmp`. No source-media decoding or real model operation occurred. Resume work only after explicit Owner resumption, then establish the final post-ledger working-tree identity before further edits.

## VIP-RUL-412–414 | Single-agent resumption

Owner lifted 411. Verified pause overlay and baseline, reconstructed ab819bbcdd7538a272cbec0d102a74c6e856d2bf. Same detached CP05-E worktree and staged baseline. PA 413/414 allow generated work only. CP05-E dedicated CP04 client and seal completion, F generated single-revision publication and reopening. Focused model/library plus client routes and local search transport passed 165 tests in 14.58s. Self-review found changed evidence during inventory scan, reproduced and added final artifact verification. No independent acceptance. CP05-R01 cross-restart execution reconciliation and CP04-R06 remain open. Uncertain jobs block replacement and publication. Partial coverage tested with unsupported format only. Search, broader failure coverage, G packaging/bridge, H and I remain pending. Signing and remote publication held.

Recover from /Users/yusuf/.codex/vip-rul412-checkpoint-20261219-03. Check SHA256SUMS and STATE.json. In a separate empty checkout at recorded base apply baseline.diff with git apply --index then overlay.diff with git apply without staging. Compare full tree using a temporary index. Preserve all earlier worktrees and checkpoints.

RUL416 generated CP05-I checkpoint /Users/yusuf/.codex/vip-rul412-checkpoint-20261219-06 supersedes -03 for recovery using the same procedure. See LEDGER.md. No operational activation. CP06 planning only.

## VIP-RUL-417–419

See CP06_TRANSITION.md for the single transition packet and D01–D12. Checkpoint /Users/yusuf/.codex/vip-rul412-checkpoint-20261219-12 preserves the checkpoint 11 tested implementation plus evidence. Use the -03 recovery procedure with the new directory. RUL419 conditionally authorizes single-agent CP07 audit and bounded remediation after D and preservation. CP08 held. Never infer permission for signing, publication or operational activity.
