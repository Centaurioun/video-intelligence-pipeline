# Workspace Consolidation Audit v2

## EXECUTIVE_DECISION

The single future active project root should be `/Users/yusuf/Repos/video-intelligence-pipeline` on `main`. It is synchronized with `origin/main` at `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` and is the only named checkout carrying the current project handoff and architecture contracts. This is a lifecycle decision, not authorization to delete or merge anything. Preserve all Gate/experiment refs and uncommitted artifacts until bounded integration and recovery checks are complete.

## PRIMARY_ACTIVE_ROOT

`/Users/yusuf/Repos/video-intelligence-pipeline` — `ACTIVE_ROOT`. The root has no tracked modifications and four untracked paths (`.agents/`, two Stage-B evidence-closure directories, and `video-intelligence-pipeline-prompt.md`) that must be triaged rather than implicitly cleaned.

## LOCAL_FOLDER_AND_WORKTREE_TABLE

| Folder | Branch / HEAD | Upstream state | Local state | Decision |
|---|---|---|---|---|
| `/Users/yusuf/Repos/video-intelligence-pipeline` | `main` / `e551bec3` | 0/0 vs `origin/main` | 4 untracked paths, no tracked edits | `ACTIVE_ROOT` |
| `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | `controller/gate0/portfolio-v1` / `3b6541b7` | 0 ahead, 7 behind `origin/controller/gate0/portfolio-v1` | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` (~426 MB reported) | `BLOCKED_DIRTY_OR_UNDURABLE` |
| `/Users/yusuf/Repos/video-intelligence-pipeline-gate1` | `controller/gate1/portfolio-v1` / `fdb39ea3` | 0/0 vs remote | `.agents/` | `ARCHIVE_CANDIDATE_AFTER_INTEGRATION` |
| `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `controller/gate2/portfolio-v1` / `2ff37268` | 0/0 vs remote | `.agents/` | `ARCHIVE_CANDIDATE_AFTER_INTEGRATION` |
| `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` | `planning/gate3-authority-protocol-v1` / `c926195b` | local equals matching remote ref; no configured upstream | `.agents/`, Gate-3 reconciliation run directory | `READ_ONLY_REFERENCE_UNTIL_INTEGRATED` |

All five folders are registered worktrees sharing `/Users/yusuf/Repos/video-intelligence-pipeline/.git`. The live topology inventory counted 158 registered worktrees; no stale gitdir targets or top-level lock files were found. Four intentional locks belong to Gate 0–3. Other retirement-risk state includes 13 tracked edits in the selected Gate-3 `SC4-w2-pretest` lane, untracked Gate-3 lane/review artifacts, and scratch/virtualenv outputs in historical lanes. Detached worktrees require object/ref preservation before removal.

## REMOTE_BRANCH_DURABILITY_TABLE

| Remote ref | Tip | Main-relative finding | Durability / code status |
|---|---|---|---|
| `origin/controller/gate0/portfolio-v1` | `99799505` | 246 unique first-parent commits; not merged | Durable; Gate-0 core is on main, Stage-B/macOS feasibility additions are not |
| `origin/controller/gate1/portfolio-v1` | `fdb39ea3` | 20 unique commits; not merged | Durable; `src/gate1`, schemas, tests, verifier, lock/config absent from main |
| `origin/controller/gate2/portfolio-v1` | `2ff37268` | 32 unique commits; not merged | Durable; `src/gate2`, schemas, tests, verifier, config/lock absent from main |
| `origin/controller/gate3/portfolio-v1` | `af60ab8d` | 63 unique commits; not merged | Durable governance/contracts ref; no substantive `src/gate3` implementation |
| `origin/planning/gate3-authority-protocol-v1` | `c926195b` | 180 unique commits; not merged | Durable planning/authority ref; Gate-3 implementation paths exist relative to main but are not canonical |
| `origin/experiment/gate3-functional-prototype-v1` | `d0218662` | 209 unique first-parent commits; not merged | Durable executable Gate-3 functional chain; source for synthetic edit/render/QC slice |
| `origin/experiment/persistent-local-semantic-index-v1` | `93f5d362` | 181 unique commits; not merged | Durable experimental local index; executable retrieval/index/search absent from main |
| `origin/planning/persistent-local-semantic-index-v1` | `0a847531` | planning-only | Durable design; not an executable source |
| `origin/transition/workspace-consolidation-v2` | `96ec4062` | packet branch, 248 unique commits | Durable report target; contains packet only at the verified design tip |

Additional authority, builder/challenger, audit, and native-macOS planning refs remain durable but are not substitutes for canonical integration. Remote durability does not make local untracked outputs durable.

## UNIQUE_EXECUTABLE_ASSET_MAP

The minimum local/synthetic vertical slice is:

`Gate-0 inventory/source identity` → `persistent local semantic index query` → `Gate-3 measured-PTS temporal refinement` → `explicit human EditorialDecision` → `Gate-3 EditPlanRevision/timeline` → `Gate-3 SyntheticRenderAdapter` → `Gate-3 QC/verifier/receipt`.

- Gate-0 inventory, identity, policy, typed temporal primitives, extraction/ranking, schemas, tests, and verifier are already on main. Stage-B/macOS additions on the Gate-0 controller must be selected separately; they are not required for the minimal slice.
- Gate-1 supplies arm-neutral embedding/ranking/evaluation and rebuildability contracts on `controller/gate1/portfolio-v1`; it is a benchmark/support package, not a required runtime dependency for the first slice.
- Gate-2 supplies reliability/scale implementation and receipts on `controller/gate2/portfolio-v1`; it is likewise optional supporting evidence, not a prerequisite for the first local slice.
- Executable Gate-3 temporal/refinement, editorial authority, plan/placement, synthetic render, QC, verification, receipts, and chain runner are on `origin/experiment/gate3-functional-prototype-v1` (accepted functional code includes `1eddef9e`), not on main or the Gate-3 controller folder.
- Persistent local semantic index code is only on `origin/experiment/persistent-local-semantic-index-v1`: `experiments/persistent_local_index/{cli,indexer,media,embedding,model_space,storage,search}.py` plus tests. Integrate through a source-identity adapter and preserve measured PTS, generation/model-space digests, append-only recovery, exact ordering, and source nonmutation.
- No production real-media render implementation was observed; only a synthetic/local adapter is available. Treat real/protected export as `NOT_OBSERVED`.

## FOLDER_LIFECYCLE_DECISIONS

- Root: `ACTIVE_ROOT`.
- Gate 0: `BLOCKED_DIRTY_OR_UNDURABLE` until its seven-commit remote lag and untracked build/run/receipt material are reconciled and provenance is recorded.
- Gate 1: `ARCHIVE_CANDIDATE_AFTER_INTEGRATION`, after selecting and integrating/preserving its bounded synthetic packet and verifier evidence.
- Gate 2: `ARCHIVE_CANDIDATE_AFTER_INTEGRATION`, after preserving its M2/M3 implementation and explicit non-claims before integration.
- Gate 3: `READ_ONLY_REFERENCE_UNTIL_INTEGRATED`; do not treat the planning/authority folder as the accepted functional source. Select executable code and evidence explicitly from durable refs.

Folder retirement, branch/history preservation, and code integration are separate decisions. No folder, branch, worktree, or untracked artifact is authorized for deletion by this audit.

## WHAT_MUST_BE_INTEGRATED_BEFORE_RETIREMENT

1. Preserve exact branch/ref, base/candidate/closeout SHAs, source revisions/digests, run/attempt identity, executor/model/reasoning, authorization/policy boundaries, evidence classes, non-claims, verifier/test commands, and blockers.
2. Reconcile Gate-0 local HEAD against `origin/controller/gate0/portfolio-v1` and inventory/copy/classify its untracked Stage-B build, run, receipt, and `.agents/` material. Do not use the behind local folder as an integration source without this step.
3. Select and verify the Gate-1 and Gate-2 bounded executable packets, including their schemas, tests, lock/config files, receipts, and negative findings; integrate only what is authorized and independently recoverable.
4. Select Gate-3 executable functional code from the functional-prototype ref, while preserving rejected/blocked authority history from the controller/planning refs; integrate typed source identity, temporal/refinement, human authority, plan, synthetic render, QC, verifier, and receipt seams.
5. Select the persistent local index implementation and adapt its source/generation/PTS identities to the Gate-0/Gate-3 contracts. Preserve source media and do not promote its experimental status implicitly.
6. Capture the additional dirty selected-lane SC4 edits and all other untracked lane artifacts before any historical worktree retirement.

## ONE_ROOT_TRANSITION_SEQUENCE

1. Keep `/Users/yusuf/Repos/video-intelligence-pipeline` as the sole future active root; freeze its four untracked paths for explicit triage.
2. Preserve and classify all dirty/untracked Gate and lane artifacts, beginning with Gate-0 build/run material, Gate-3 reconciliation evidence, and selected SC4 tracked edits.
3. Work from immutable branch/ref packets, not from dirty folders; choose bounded Gate-1/2 and executable Gate-3/index sources and record provenance.
4. Integrate only the minimum local/synthetic vertical slice into the active root in a separately authorized implementation task; run relevant tests/verifiers and secret audit.
5. Re-audit worktree/ref recoverability and confirm remote branches remain preserved. Only then retire/archive old folders, without deleting branches/history unless separately authorized.
6. After consolidation, both Codex and DeepSeek use the same active root and immutable GitHub task packets; no Gate-folder-specific prompt is needed.

## CODEX_DEEPSEEK_SHARED_EXECUTION_MODEL

Both executors should consume the same immutable task packets, repository contracts, branch/ref SHAs, evidence taxonomy, and verifier commands from the single active root. Executor identity, model/reasoning, run/attempt identity, artifact provenance, and policy decisions remain explicit in receipts. Codex children are required by repository policy to be GPT-5.6 Luna / Medium; DeepSeek parent/child policy remains executor-specific and must expose verified effective values. Gate folders become read-only evidence/ref sources, not executor-specific working roots.

## RISKS_AND_NEGATIVE_FINDINGS

- Gate-0 is dirty and locally seven commits behind its remote; local untracked build/run material is not protected by Git.
- Gate-3 planning and functional histories are split; the Gate-3 controller folder is not the functional implementation authority.
- The workspace is physically far from one folder: 158 registered worktrees include dirty lanes, detached states, experiment folders, and scratch/virtualenv outputs. Do not equate one active root with immediate cleanup safety.
- The packet-required `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` was not present at the inspected main SHA, so its requested “routine certification default OFF” wording could not be directly verified from that path. This audit did not trigger a certification wave; next phase should prioritize integrated executable product progress, not documentation volume.
- No cloud/provider call, model download, build/sign/live probe, real-archive execution, protected-media mutation, merge/rebase, reset/clean/stash, or product implementation occurred.
- Remote branch presence is recoverability evidence, not proof that code is accepted, tested on main, or safe to promote.

## NEXT_PROJECT_PLANNING_INPUTS

Plan the next task as a bounded, local-only integration of the minimum vertical slice, with explicit source/ref selection and no Gate-folder-specific prompt. First resolve Gate-0/Gate-3 dirty-state provenance; then define adapters and conflict rules for persistent-index source identity, Gate-0 temporal contracts, and Gate-3 authority/refinement/plan/QC seams. Keep Gate-1/2 as optional benchmark/reliability evidence until the slice demonstrates a justified dependency. Retain all negative findings and `NOT_OBSERVED` claims in the implementation packet.
