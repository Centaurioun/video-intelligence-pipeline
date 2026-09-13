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
| network | PLANNED | pending | `5920844bcb1a32c774c8d12ae9cc439821c1e80a` | pending | pending |
| lifecycle | PLANNED | pending | `5920844bcb1a32c774c8d12ae9cc439821c1e80a` | pending | pending |
| receipt | PLANNED | pending | `5920844bcb1a32c774c8d12ae9cc439821c1e80a` | pending | pending |

## Terminal disposition

Pending bounded implementation, integration, fresh signed repeatability execution, review, and three-certifier closure.
