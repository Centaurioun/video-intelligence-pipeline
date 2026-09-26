# Root-O RECERT-001 Authority-Boundary Remediation — Codex Launcher

This immutable launcher binds one fresh Codex execution to the owner-authorized, bounded remediation below. It grants no authority beyond the exact paths, base, methods, and explicit exclusions in this document and the pinned task packet.

## Mandatory response identity

The future execution response MUST begin with these fields, using the exact immutable launcher commit in `LAUNCHER_REF` and the exact terminal value reached:

```text
RESPONSE_TO_PROMPT = ROOT_O_RECERT_001_AUTHORITY_BOUNDARY_REMEDIATION_V1_CODEX_LAUNCHER.md
LAUNCHER_REF = <immutable launcher commit>
ROOT_ID = root-o-recert-001-authority-boundary-remediation-v1
GOAL_ID = goal-20260926-root-o-recert-001-authority-boundary-remediation-v1
EXECUTION_BRANCH = execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1
EXECUTOR = CODEX
TERMINAL_STATE = <exact terminal state>
```

## Immutable inputs and identity

- Canonical main observation: `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Exact software candidate/base: `79770e70472b261b94dd53acaf0b13a4ba720a57`.
- Root-O final recertification evidence: `19f96fe41852ef1856e608c86107992ae54111e1`.
- New admin authorization commit (`NEW_ADMIN_SHA`): `fd3b525f36ee30a3f1cd44d1d9a27d205af99107`.
- Design ref/blob: `d3e908c4379a806bc4d40dd4d6747bd7a6e9cbce` / `6ef7854df6f232c5eae04ab8e120b393d6894cb8`.
- V3 plan ref/blob: `fa201f70673bd6c07f40c66c7cf8da8b69f30d4b` / `a35468f3dca5fa73a5fa56d0190ffae2abb47176`.
- Codex execution profile blob: `95c697ac345fe581b932c66106f2548ae8853c27`.
- Authority path/blob: `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-recert-001-authority-boundary-remediation-v1-authorization-20260926-v1.json` / `150a2d00635d245641596a796ece7ed61aee0f07`.
- Task-packet path/blob: `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-recert-001-authority-boundary-remediation-v1/task-packet.json` / `80e975295ddeffa28a7d7a86d537054d750c2501`.
- Manifest blob at authorization commit: `7479be7a948991ccbef1890c0b912ba7a7e8758e`.
- Exact root: `root-o-recert-001-authority-boundary-remediation-v1`.
- Exact goal: `goal-20260926-root-o-recert-001-authority-boundary-remediation-v1`.
- Exact execution branch: `execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1`.
- Preferred execution worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1`.
- Exact execution base: `79770e70472b261b94dd53acaf0b13a4ba720a57`.

At start, independently fetch and verify these refs/blobs and admin artifacts. Require canonical main, software candidate, design, planning head, V3 plan blob, profile blob, and `NEW_ADMIN_SHA` to match. Any mismatch is `BLOCKED_STALE_INPUT`; do not write or create the execution branch. Create the future execution branch/worktree from the exact software base only after verifying authority and clean isolated worktree preconditions. Never merge, rebase, or cherry-pick planning/design history into the software branch.

## Authorized write surface

Write exactly these 17 paths; there are no write globs.

Product (exactly 3):

1. `src/vip_fvs/pilot_authorization.py`
2. `src/vip_fvs/cli.py`
3. `src/vip_fvs/real_source_service.py`

Tests (exactly 8):

1. `tests/vip_fvs/unit/test_pilot_authorization.py`
2. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
3. `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`
4. `tests/vip_fvs/integration/test_real_preview_cli.py`
5. `tests/vip_fvs/integration/test_real_source_prepare.py`
6. `tests/vip_fvs/unit/test_real_source_service.py`
7. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
8. `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`

Evidence (exactly 6):

1. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/CONTEXT.md`
2. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/REPAIR_EVIDENCE.json`
3. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/VERIFICATION_LEDGER.json`
4. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/PROBLEMS.json`
5. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/REVIEW.md`
6. `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-recert-001-authority-boundary-remediation-v1/handoff.json`

Minimum read-only set: `src/vip_fvs/local_semantic.py`, `src/vip_fvs/review_bundle.py`, `src/vip_fvs/real_receipt.py`, `src/gate0/canonical_json.py`, all `scripts/**`, `schemas/**`, `config/**`, canonical main, all prior Root-O/convergence/R1/final-recertification branches, design/planning histories, and all admin authority during execution. Do not expand writable scope without separate explicit owner authorization. If the exact candidate inventory or an observed test proves a necessary path is absent, stop with `BLOCKED_AUTHORITY_SCOPE`.

## Bounded objective and required execution method

Close finding `PROB-ROOT-O-RECERT-001`: the confirmed real-source prepare authorization boundary defect, using only synthetic/generated fixtures and the exact V3 plan/design. Preserve the legacy/base `PilotAuthorization` contract. Implement the plan’s side-effect-free artifact Stage A, source identity Stage B, and runtime/context Stage C semantics; route CLI, service entry, and pre-publication reload through the canonical validator. Preserve existing ReviewBundle and receipt schemas. Do not broaden the purpose beyond `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE` or the exact ordered stages `decode, embed, index, probe, retrieve, refine`.

The future executor must use `using-git-worktrees`, `subagent-driven-development`, `test-driven-development`, `systematic-debugging`, `requesting-code-review`, `receiving-code-review`, and `verification-before-completion`. Use a NEW/FRESH main Codex as coordinator, adjudicator, integrator, candidate ref freezer, and final verifier. Use fresh implementers and fresh reviewers. Honor the dependency order and ownership in the pinned V3 plan/task packet; do not duplicate implementations or concurrently assign overlapping write paths. For every behavior change, first add the exact regression test, observe behavioral RED on the unmodified pinned candidate, make the minimum fix, then observe GREEN. Environment/import/collection errors are not behavioral RED.

### Interpreter and verification partitions

- **Gate-0 sanctioned preflight:** use only an already-existing sanctioned environment. Resolve and record the actual interpreter path; require exactly Python `3.11.9`; verify the applicable `requirements/gate0.lock` conformance; and require `PYTHONPATH` unset for every Gate-0 command. If any condition fails or the environment is unavailable, stop with `BLOCKED_ENVIRONMENT`. Do not substitute Python 3.14, another Python 3.11 version, or a host/runtime literal. Do not install/download anything.
- **Non-Gate partition:** retain the plan’s frozen Python 3.14/importlib environment and exact `PYTHONPATH=src` focused commands. Keep it separate from Gate-0; never combine partitions into a mixed-interpreter whole-tree run. Classify every interpreter and result accurately. Python 3.14/importlib results are non-Gate evidence only.
- Runtime/launcher host literals such as `/usr/bin/python3.11` are a separate host-boundary observation and may remain `NOT_OBSERVED` unless actually verified.
- Run only the plan’s scoped verification matrix and commands; preserve each command, interpreter, output/status, and partition in `VERIFICATION_LEDGER.json`. Do not claim an unobserved axis as PASS.

## Explicit denials

The following remain false and prohibited for this root:

- `CANONICAL_MAIN_INTEGRATION_AUTHORIZED = false`
- `CANONICAL_MAIN_MERGE_AUTHORIZED = false`
- `GATE_PROMOTION_AUTHORIZED = false`
- `PROVIDER_MODEL_ACTIVITY_AUTHORIZED = false`
- `DOWNLOAD_INSTALL_AUTHORIZED = false`
- `PROTECTED_MEDIA_AUTHORIZED = false`
- `REAL_ARCHIVE_EXECUTION_AUTHORIZED = false`
- `PRODUCTION_EXPORT_AUTHORIZED = false`
- `SCRIPT_MUTATION_AUTHORIZED = false`
- `SCHEMA_MUTATION_AUTHORIZED = false`
- `CONFIG_MUTATION_AUTHORIZED = false`
- `ADMIN_MUTATION_DURING_EXECUTION_AUTHORIZED = false`
- `DESTRUCTIVE_GIT_AUTHORIZED = false`
- `FORCE_PUSH_AUTHORIZED = false`

No provider/model/cloud activity, dependency downloads/installs, real/protected/archive media, real archive execution, production render/export, Gate promotion, canonical-main mutation, scripts/schemas/config edits, admin edits, destructive Git, force pushes, or branch/worktree deletion. Preserve all recovery evidence and unrelated workspace state.

## Candidate, evidence, review, and terminal rules

Freeze the exact implementation candidate SHA after product/test work and before any evidence-only commits. Evidence commits must not be misrepresented as part of the frozen candidate. Request a fresh independent review against that frozen candidate and record findings/disposition. Do not perform Root-O re-certification in this executor; it occurs later in a separate NEW/FRESH session using the candidate and evidence. Do not merge to main, delete the execution branch, or delete any worktree as a finishing step.

Success terminal state is exactly:

`REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`

Allowed blockers are `BLOCKED_STALE_INPUT`, `BLOCKED_EXPECTED_RED_MISMATCH`, `BLOCKED_AUTHORITY_SCOPE`, `BLOCKED_ENVIRONMENT`, `BLOCKED_VERIFICATION`, `BLOCKED_REVIEW`, and `BLOCKED_REMOTE_DIVERGENCE`. Preserve evidence and report the exact blocker rather than widening authority.
