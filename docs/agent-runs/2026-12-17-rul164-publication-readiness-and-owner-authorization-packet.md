# VIP-RUL-164 — Publication Readiness and Owner Authorization Packet

**Disposition:** `SOURCE_AND_SYNTHETIC_REGRESSION_READY; PUBLICATION_HELD`
**Controller state:** `AWAITING_ARCHITECT_RESPONSE`
**Interruption cause:** `NOT_OBSERVED`
**Real Stage 2 execution:** `NOT_AUTHORIZED`

## Exact reviewed and tested candidate

- Qualification branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`
- Frozen implementation source commit/tree: `4897a17fbaa35c93c00fee25e6e9b516d8000d20` / `5c240a3f10ed314c080fe4ef8df397a5d6d79dd4`
- Current exact regression candidate/tree: `c50f591454ec3317aa26b530921d74549950874c` / `90da1c21b0122227bceb0dc73ef409c884b3e882`
- The regression correction changes only `apps/macos/VIPSandboxQualification/Tests/Harness/Stage2ExecutionHarnessTests.swift`. The operational implementation is unchanged from the source-review READY candidate.
- Both commits are signed; local `git verify-commit` succeeded. The exact candidate passed independent static review.
- Source files, reviewer evidence, previous failed-run diagnosis and the additive RUL-161/RUL-164 ledger are listed in [the exact source-review packet](2026-12-17-rul164-source-review-packet.md).

## Review and synthetic regression

- Independent source review for exact `4897a17fbaa35c93c00fee25e6e9b516d8000d20`: `READY`.
- First complete run at that implementation candidate: exit 1, six passed and one stale v1 planner fixture failed. Root cause and correction are recorded in the source-review packet and additive ledger.
- Follow-up independent review for exact `c50f591454ec3317aa26b530921d74549950874c`: `READY`.
- Focused corrected legacy planner selection: exit 0, `SYNTHETIC_TESTS_PASSED=1`, run `rul159-run-68e2fa4b945f42979d8a50c95b6658d1`.
- Full default development/test suite at exact `c50f591454ec3317aa26b530921d74549950874c`: exit 0, 59 passed, 0 failed, run `rul159-run-9148d8d90d164ceca7a21c67f85240ba`.
- Independent full-suite reproduction in a separate exact-HEAD worktree: exit 0, 59 passed, 0 failed, run `rul159-run-8b960a886e2a4c7a875986f63f6f218a`.
- The runner reports passed totals, not a separate collected count. Both runs used the default build without `VIP_STAGE2_OPERATIONAL_BUILD`. Typecheck also passed with and without that compile flag on the implementation candidate; operational typechecking did not execute or behaviorally qualify those handlers.

## Publication readiness

The signed candidate is durably committed locally and remains unpublished. Publication is **HELD** because current RUL-164 instructions prohibit the full workspace verifier, `shasum`, GitHub metadata requests, push and remote readback. The repository guidance requires the workspace verifier and secret audit before pushing, and execution-branch synchronization requires a fresh remote check before non-force publication. No compliant publication route has been authorized in this directive.

- Local `main` and `origin/main` were last observed at `8b726fdb38835b808deddf6a654b22575abb3889`; no canonical-main mutation occurred.
- Qualification remote-tracking ref was last observed at `aea21c80365b2c0576dbe278f8c77058a4d55230`; it was not refreshed during this checkpoint and is not claimed as current remote HEAD.
- No verifier, secret audit, fresh fetch, push, GitHub request or remote readback occurred in this checkpoint.
- No compiled binary, runtime content, private signing data, real-media data or cache is included in Git.

## Required future Owner decisions

The decision required before any publication is separate and explicit authority for a concrete publication path. The Owner must select either:

1. Authorize one exact full workspace verifier run (including its observed integrity `shasum` invocation and GitHub metadata request), the required secret audit, fresh remote fetch/readback, and normal non-force publication to the exact qualification branch; or
2. Direct the Architect to approve a specific alternative verifier/publication procedure that satisfies repository controls without the currently prohibited operations.

Neither option is authorized by this packet. No force push, canonical-main update, integration, product acceptance or Gate promotion is requested or implied.

The packet does not authorize a Stage 2 attempt. Before any future real Stage 2 attempt, the Owner must issue a separate grant bound to the exact reviewed source commit/tree, final launcher and accepted artifact identities, activation-record contract/digest, one attempt ID, exact operation/endpoint/filesystem scope, deadlines, abort rules and any optional-detach decision. Current operational compatibility, actual sandbox denial, MPS behavior, Python/PyTorch compatibility, descendant handling, protected runtime access, and all real Stage 2 results remain `NOT_OBSERVED`. RUL-059 and RUL-060 remain unresolved.

## Requested Architect adjudication

Please acknowledge the exact review and synthetic regression evidence, decide whether the current source candidate is accepted for the next publication-readiness boundary, and issue the next bounded directive. The Orchestrator remains active and awaiting that response; this packet is not a termination request.
