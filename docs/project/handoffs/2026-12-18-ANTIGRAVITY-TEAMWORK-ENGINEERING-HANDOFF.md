# Antigravity Teamwork Engineering Handoff

**Prepared:** 2026-12-18

**Purpose:** Continue the existing VIP-FIN-26 recovery frontier from verified custody. This is an engineering handoff, not a release of operational or product execution.

## Start here

Bind Teamwork to the existing local project and preserve the current worktrees. Before scheduling work, verify the refs and worktree identities below read-only, inspect the latest Architect ruling, and put the shared-environment preflight and candidate-local import roots in every test-capable task packet. Do not reconstruct completed work or rerun accepted checks. Teamwork product execution remains unreleased until the Principal Architect explicitly opens the next frontier.

## Canonical and engineering refs

| Ref | Identity and disposition |
|---|---|
| `origin/main` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` (observed synchronized) |
| `origin/integration/vip-recovery-v2` | `33562cca690630fab84825ff5c48b71c64486b3` (recovery baseline; do not advance without a new ruling) |
| `origin/codex/vip-recovery-v2-composition-test-helper` | `79455d74cb4406b74c268c886caa09851762d2ca`, tree `43d57b6a50bb511650bc0986d7acd096e3d08b6f`; accepted and published composition successor |
| `origin/codex/vip-recovery-v2-b-integration-candidate` | `62d816997615fac6e8c342885d9d583f2b5397ab`, tree `fe2dd16f412d215e4622a38dbc581b401767b53f`; preservation publication only, not final integration acceptance |
| `origin/codex/vip-recovery-v2-environment-policy` | `56b61f67efeb783d2a9f82bfe294eb3ec3b39ff6`; published policy and inventory baseline |
| F register | `origin/codex/vip-recovery-v2-f-rul320-20261218` at `b8d3e25032acb366eead225442eb5fc6e9e53dc2` |
| F delivery | `origin/codex/vip-recovery-v2-f-delivery-20261218` at `21dbb57b97ffdf50716bc815ed401174507e07d4` |
| Shared search | `origin/codex/vip-recovery-v2-shared-search` at `cb78562995d774d45fd8c966caf86863b28c1d66` |
| Media / preview custody | `origin/codex/vip-recovery-v2-media` at `d688e7b879e34166c53a877cf0b8e56aee415cb5`; `origin/codex/vip-recovery-v2-preview` at `a8090f9c18fb927fca615b91b40c6857f24502de` |

The composition successor has direct parent C4 `89abd2215714511826a29d41fbf11c7a7b8a52fd`, tree `3a476ffadcaa16fccee23993ce4612da936dbd0c`. Its ancestry includes A4 runtime candidate `67019e22e39d4ded056c85ece86af459c836bee2` (tree `4ac226e5be6b6e85678f3f291027c3ec1cbba334`) and A3 index candidate `bc0fa4835b0434d0b20ea9f8dd3729c11a705eec` (tree `a687a94efd597984bbde7611b7737a470343f96e`), as well as the separately published A2/shared-search commit above. One successor branch provides durable reachability; do not create redundant ancestor publication branches.

Composition acceptance is bounded to the accepted successor: exact-node result **1 passed in 0.91s**, independent certification S01–S15 PASS, historical helper provenance/equivalence PASS, signature PASS as reported. The original aggregate remains **86 passed / 1 skipped / 1 failed**; a fresh full-suite aggregate is **NOT_OBSERVED**. The retry and successor evidence are separate. This does not establish B12 qualification, real-media retrieval, or native application readiness.

The B candidate is separate from composition lineage. Its worktree is `/Users/yusuf/.codex/worktrees/ec12/video-intelligence-pipeline`, branch `integration/vip-recovery-v2`, commit `62d816997615fac6e8c342885d9d583f2b5397ab`, parent `3086cbacd5b69fc5a02c4d977fd075d1c844503c`, clean at publication. Its dedicated preservation ref is published; do not advance `origin/integration/vip-recovery-v2`. The focused Bridge integration record is 4 passed after the final fixture correction; no fresh suite or final integration acceptance is claimed.

## Local candidate custody

All paths below are on the Owner's host. A remote ref does not imply a Teamwork worker can access the local worktree or private files. Verify custody read-only before use; do not recreate candidates from GitHub.

| Candidate | Worktree / branch | Identity | Status |
|---|---|---|---|
| Composition successor | `/Users/yusuf/.codex/worktrees/7fdf/video-intelligence-pipeline`; `codex/vip-recovery-v2-composition-test-helper` | `79455d74cb4406b74c268c886caa09851762d2ca`; tree `43d57b6a50bb511650bc0986d7acd096e3d08b6f`; parent `89abd2215714511826a29d41fbf11c7a7b8a52fd` | Accepted, signed, clean, published |
| A3 index lifecycle | `/Users/yusuf/.codex/worktrees/vip-a3/video-intelligence-pipeline`; `codex/vip-recovery-v2-index-runtime-lifecycle` | `bc0fa4835b0434d0b20ea9f8dd3729c11a705eec`; tree `a687a94efd597984bbde7611b7737a470343f96e` | Accepted through composition ancestry; preserve worktree |
| A4 runtime lifecycle | `/Users/yusuf/.codex/worktrees/fcd0/video-intelligence-pipeline`; `codex/vip-recovery-v2-runtime-lifecycle` | `67019e22e39d4ded056c85ece86af459c836bee2`; tree `4ac226e5be6b6e85678f3f291027c3ec1cbba334` | Accepted through composition ancestry; preserve worktree |
| A2/shared search | `/Users/yusuf/.codex/worktrees/205b/video-intelligence-pipeline`; `codex/vip-recovery-v2-shared-search` | `cb78562995d774d45fd8c966caf86863b28c1d66`; tree `be19bf9b85b6f5f64d6677ae50ed5cb6c8336973` | Published; accepted ancestor |
| B integration | `/Users/yusuf/.codex/worktrees/ec12/video-intelligence-pipeline`; `integration/vip-recovery-v2` | `62d816997615fac6e8c342885d9d583f2b5397ab`; tree `fe2dd16f412d215e4622a38dbc581b401767b53f` | Dedicated preservation ref published; final integration acceptance not granted |
| Desktop | `/Users/yusuf/.codex/worktrees/6ba7/video-intelligence-pipeline`; `codex/vip-recovery-v2-desktop` | local `796810d59ff4305b4e9c61ecafe4628882f9c9eb`; tree `6a0958b6f6cd1895b3f997abde078e5dcd9d975d`; parent `273cff1fbd1127894140ee4e07908226fd54d950`; 2 local commits ahead of `dc126b35932966359ba99f2eff99a19cc11f621b` | Clean local candidate; acceptance and publication not established. Preserve; no publish, merge, or edit under RUL-362 |
| Environment/policy | `/Users/yusuf/.codex/worktrees/vip-rul354-env-doc/video-intelligence-pipeline`; `codex/vip-recovery-v2-environment-policy` | baseline `56b61f67efeb783d2a9f82bfe294eb3ec3b39ff6` | Published policy and inventory; handoff documentation follows this lineage |

The primary checkout is `/Users/yusuf/Repos/video-intelligence-pipeline`, currently on `codex/vip07-evidence-first-discovery` with an unrelated pre-existing local modification to `AGENTS.md`. Preserve it. Canonical main is only an observation point; no main mutation is authorized.

## Environment and worker packet requirements

Use the permanent shared engineering interpreter read-only:

`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` — CPython 3.13.18 arm64; pytest 8.3.3. The existing environment inventory is [`ENVIRONMENT_AND_DEPENDENCIES.md`](../ENVIRONMENT_AND_DEPENDENCIES.md) and machine-readable receipt is [`ENVIRONMENT_READINESS.json`](../ENVIRONMENT_READINESS.json), on the environment-policy branch. The environment and its dependencies are accepted; no reinstall, upgrade, new virtual environment, or repeated successful preflight is warranted without concrete contrary evidence. Ordinary workers may not modify it; dependency changes require serialized `ENV_ADMIN` ownership and explicit authority.

Every test-capable packet must name the absolute interpreter, exact candidate worktree and pinned commit/tree, candidate-local import roots, and the task's exclusive writable paths. Require an interpreter/dependency/import-origin/temp-file preflight in the actual execution context before implementation or tests. Prohibit autonomous environment creation, package installation, model downloads, and writes to the shared environment. Preserve test cache and temporary outputs outside candidates where practical.

The accepted composition test used these candidate-specific settings:

```sh
cd /Users/yusuf/.codex/worktrees/7fdf/video-intelligence-pipeline
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/experiments:$PWD" \
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
-m pytest -q -p no:cacheprovider --import-mode=importlib \
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_fixed_runtime_harness_uses_one_nonqualifying_fake_constructor
```

Resolve import roots per candidate and test command; do not copy this `PYTHONPATH` indiscriminately. This exact node passed once on the accepted successor lineage. Do not rerun it or the full suite absent a changed candidate or Architect instruction.

External engineering tools recorded in the inventory: `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`, 9.0.2 arm64; Swift 6.3.3; Xcode 27.3; macOS SDK 27.3 at `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`. Generated one-frame H.264 encode/probe passed. This is tool availability, not native-app readiness; do not launch/build the application without a release.

## Existing model and private recovery assets

Preserve, do not download or operate:

- Protected PyTorch model assets: `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors/` (recorded `model.safetensors` size 1,488,915,288 bytes; model revision `f9972ac22e696a105c482202646979e33e4b5a1e`).
- Protected runtime root: `/Users/yusuf/VIP-Workspace/runtime/`; designated B12 interpreter is recorded in the environment inventory. Static inventory only; no model import, construction, MPS initialization or inference was performed.
- Existing ONNX asset set: `/Users/yusuf/embeddinggemma-2-onnx/` (197 MiB); not qualified for the VIP route and not a replacement for the selected PyTorch/MPS path.
- Private A1/B12 custody directory: `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul278-successor/`. Current read-only verification matched A1 manifest SHA-256 `9f44b5a09dc5f03eea7b3baa77b6ecc47a57d9984fd042d012a4a260a4ec38ff` (4,992 bytes, mode 0644), A1 receipt SHA-256 `c3ad2ae3be42dcdb35f83c84f9a1d07d5bdea685e70b111c56b4570008c2dfef` (3,907 bytes, mode 0644), and inert B12 packet SHA-256 `8e73f35a1ed030257b1a5f3033f74a90c75afb0119272a779a2338f627954967` (13,215 bytes, mode 0600). Packet status field is `INERT_DECISION_READY_FOR_ARCHITECT_ADJUDICATION`. No private file contents are included here.

The current Codex context could read those exact files. The path's ancestor directories were observed as owner `yusuf:staff`, mode 0755; the packet itself is 0600. Access from the intended Antigravity execution context remains **NOT_OBSERVED**. Verify only through existing authorized same-host access. Do not copy private files to Git, expose their contents, change permissions, or activate the packet. If Teamwork cannot access them under existing permissions, report that limitation; do not weaken the boundary.

Static assets do not establish protected runtime, MPS, B12, or model qualification.

## Coordination, methodology, and boundaries

Use the repository's Superpowers trigger-based workflows when their trigger applies: systematic debugging for unexpected failures, brainstorming and Six-Cycle Iterative Refinement for material decisions, writing-plans for approved corrections, TDD for authorized behavior changes, review workflows for authorized corrections, and verification-before-completion for claims. Do not invoke unrelated workflows or repeat accepted reviews.

Run a dependency-safe rolling frontier. Every worker has a unique task/run identity, exact base, isolated worktree, explicit file ownership, and candidate-local environment packet. Do not overlap writers. Reconcile each result against exact commit/tree and evidence before unlocking dependents; close completed leases. Do not create work merely to fill capacity. The composition and B candidates are distinct; do not merge them by inference.

Existing holds remain in force: no B12 qualification or activation; no protected runtime execution, MPS initialization, model loading/inference, real-media processing, A22 indexing, B23 real search, D23/D24 native app operation, E21 independent client qualification, provider call, model/media download, unauthorized network egress, gate promotion, disk cleanup, canonical-main mutation, or recovery integration-branch update. Teamwork product execution is **NOT_YET_RELEASED**. Obtain the Architect's next explicit task frontier and any operational release before acting.

## Immediate Teamwork bootstrap and next frontier

1. Bind to the existing local workspace; verify canonical refs, dedicated published refs, local worktrees, clean/dirty state, exact identities, and local access without changing them.
2. Confirm that the intended Teamwork execution context can use the shared interpreter and candidate paths; apply the mandatory worker preflight above. Confirm private artifact access only through existing permissions; do not copy or relax permissions.
3. Preserve desktop custody as unresolved; do not publish or modify its two-commit local delta until separately adjudicated.
4. Report the custody matrix, including the desktop acceptance gap and unobserved Teamwork access to private files, to the Principal Architect. Await the explicit next product frontier.
5. B12, A22, B23, D23/D24 and E21 are potential later evidence frontiers, not current grants. Do not start them under this handoff.

**Readiness boundary:** engineering environment and bounded composition candidate accepted; composition and B preservation refs published; private custody identities verified in the Codex context; desktop candidate preserved with acceptance unresolved; Teamwork-context access to local/private paths not yet observed; operational readiness remains unqualified and held.
