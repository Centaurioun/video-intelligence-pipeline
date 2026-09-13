# Stage-B App Sandbox evidence-closure ledger

**Run:** `run-20260913-macos-stage-b-evidence-closure`
**Continuation branch:** `implementation/macos-stage-b-evidence-closure-20260913`
**Base:** `5920844bcb1a32c774c8d12ae9cc439821c1e80a`
**Substantive predecessor:** `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

## Start synchronization

- canonical `main` synchronized with `origin/main` at `354d42033014e0dbebbf68b06630a53b811131e8` before substantive work;
- pre-existing untracked state preserved in the calling checkout: `.agents/`, `docs/agent-runs/run-20260913-macos-stage-b-signing-continuation/lanes/scope_review.md`, and `video-intelligence-pipeline-prompt.md`;
- implementation worktree is isolated at `/private/tmp/vip-stage-b-evidence-closure-20260913`.

## Predecessor and authority linkage

- signed continuation: `5920844bcb1a32c774c8d12ae9cc439821c1e80a`;
- reviewed substantive predecessor: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`;
- Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`;
- Stage-A certification: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`;
- signing diagnostic: `68c0683ac127ec5bf87cf2c1e1bb73612f803855`;
- reviewed execution plan: `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`;
- plan blob: `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`.

## Preservation refs (fresh preflight)

- `archive/linux-bwrap-pre-macos-pivot-20260913 = e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913 = 755f5b2776921d02332fce55b2c1562dce982969`;
- `implementation/macos-stage-a-20260913 = 5cf695b47ba03f96984ac955950d57c012b9cef6`;
- `implementation/macos-stage-b-app-sandbox-feasibility-20260913 = a8e012a67cbe8484d955bdf4bfd921233453f2df`;
- `diagnostic/stage-b-signing-identity-root-cause-20260913 = 68c0683ac127ec5bf87cf2c1e1bb73612f803855`;
- `certification/macos-stage-a-py314-post-remediation-20260913 = 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.

## Exclusive writer map

- `network`: Python worker/probe paths and their unit tests;
- `lifecycle`: Swift lifecycle/launcher/attestation paths and their tests;
- `receipt`: contract/receipt/schema/verifier paths and their tests;
- `orchestration`: signed controller/wrapper/integration tests, dispatched only after interface integration;
- controller-only evidence: this ledger, run receipts, audit, review and certification memos.

## Child policy

Every child must use verified effective `gpt-5.6-luna` with reasoning `medium`, an isolated lane branch/worktree, the exact base SHA above, and only its declared exclusive write set. The main agent is the sole integrator.

## Lane state

| lane | state | branch | base | head | disposition |
|---|---|---|---|---|---|
| network | INTEGRATED | `agent/run-20260913-macos-stage-b-evidence-closure/network` | `d29c98d9715dcd0682a8fbbfcdbe10f487c70946` | `c6db6d38530d61b3323ec9b40509032a07524f9c` | accepted; bounded remediation included in `a0f2d0c49e5a6f42cb93206184b5fee695de6622` |
| lifecycle | INTEGRATED | `agent/run-20260913-macos-stage-b-evidence-closure/lifecycle` | `d29c98d9715dcd0682a8fbbfcdbe10f487c70946` | `8abf030af39e1007f0c75b6c214f789675cb64fc` | accepted |
| receipt | INTEGRATED | `agent/run-20260913-macos-stage-b-evidence-closure/receipt` | `d29c98d9715dcd0682a8fbbfcdbe10f487c70946` | `08f3ac9967f74f5fa727dc9671ef4a172d421d5f` | accepted; assembler signature and keyed network contract reconciled in `a0f2d0c49e5a6f42cb93206184b5fee695de6622` |
| orchestration | INTEGRATED | `agent/run-20260913-macos-stage-b-evidence-closure/orchestration` | `a0f2d0c49e5a6f42cb93206184b5fee695de6622` | `802b8ca3de5893e4e1fc204dd96863fa5bcadb63` | accepted |

## Bounded rulings and real execution

- Ruling: preserve the explicit venv context in `RunnerConfig` and the
  controller without broadening entitlements; the signed child otherwise
  resolved the Homebrew interpreter and hid the measured dependency closure.
- Fresh signed app executable digest:
  `b6d280671a9152f83ad98ffe585261f5ea474bbfe97b736a51abe64ef43a414d`.
- Real run root:
  `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats5`.
- Four network probes were `APP_SANDBOX`/`DENIED`/0 bytes; provider-shaped was
  `NOT_OBSERVED`/`NOT_OBSERVED`/0 bytes with `errno=8`.
- The fail-closed verifier therefore returned `NEEDS_WORK`; repeatability PASS
  and a certified candidate were not issued.

## Review wave

- authority memo commit `e0231212ed7c6d7249f1dc2ab78d2f5e78c21ab1`: NEEDS_WORK;
- security memo commit `f987e2162ff33e7faf3f675fe1560542bf19ad25`: NEEDS_WORK;
- runtime memo commit `409f15a4df411ec2f59181a2f7de8d504b755ebb`: NEEDS_WORK;
- receipt memo commit `7dc77c65ca0611509de8e5fb324f233c95332059`: NEEDS_WORK.

## Terminal disposition

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

`CERTIFIED_CANDIDATE_SHA = NOT_ISSUED`
`CLOSEOUT_HEAD_SHA = 74b88a5063faf2d4f07bc6e35fa947ae5bc0dbb5`
`REMOTE_BRANCH_SHA = 74b88a5063faf2d4f07bc6e35fa947ae5bc0dbb5`
`REMOTE_DURABILITY = PASS`

## Terminal disposition

Pending bounded implementation, integration, fresh signed repeatability execution, review, and three-certifier closure.
