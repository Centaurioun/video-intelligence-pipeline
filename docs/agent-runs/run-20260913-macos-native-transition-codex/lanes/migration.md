# Lane memo: migration

## Preflight tuple

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/migration
branch=agent/run-20260913-macos-native-transition-codex/migration
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/migration.md
```

## Run/lane identity and scope

- Run: `run-20260913-macos-native-transition-codex`; lane: `migration`.
- Model/reasoning: `gpt-5.6-luna`, medium (per spawn contract).
- Mode: `REVIEW_ONLY`; no canonical implementation, installation, model/media
  execution, provider request, or ChatGPT research was performed.
- Question: map a feasible Cycle-5 macOS-native transition while preserving the
  scientific core, the frozen Linux Gate-0 backend, provider neutrality, and
  Gate-0 limits.

## Evidence inspected

- `docs/INDEX.md` for the authority/read order.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` for current host and Gate-0
  prerequisite status. It records macOS/arm64 as the observed planning host,
  and literal Linux `/usr/bin/bwrap` plus `/usr/bin/python3.11` as the frozen
  real-run boundary; host/runtime feasibility is currently blocked/not
  observed.
- `docs/architecture/CANONICAL_CONTRACTS.md` and
  `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` for identity, evidence,
  typed-time, policy, source-preservation, local-only, and prohibited-dependency
  invariants.
- `docs/implementation-spec-v1.1.md` and
  `docs/plans/2026-09-12-gate0-implementation.md` for the current CLI,
  adapter seams, exact sandbox contract, artifact ownership, and T00–T11 test
  matrix.
- `src/gate0/launcher_attestation.py`, `src/gate0/stages/preflight.py`,
  `src/gate0/adapters/{decoder,embedding}.py`, `src/gate0/config.py`,
  `scripts/gate0-run.sh`, `config/gate0/default.json`, and targeted launcher,
  preflight, and config tests.

## Current boundary and migration invariant

The scientific/data contract is already largely platform-neutral: inventory,
identity/provenance, policy/egress decisions, temporal sampling, embedding
seam, ranking, evaluation, lifecycle, repeatability, and the 13 persisted
artifact schemas do not name macOS or Linux. The platform-specific seam is the
launcher/preflight/runtime identity: current code hard-codes Linux bwrap,
`/usr/bin/python3.11`, Linux mount paths, exact argv/mount digests, and a
network sentinel. A macOS path must therefore be an explicit runtime profile
and adapter, not a silent relaxation of the Linux profile.

The key distinction is:

| Profile | Purpose | Gate-0 authority |
| --- | --- | --- |
| Linux sandbox backend | Frozen real Gate-0 execution boundary with literal bwrap/Python/network-deny contract | Authoritative for any future scored/real Gate-0 run, subject to separate authorization and runtime validation |
| macOS-native backend | Developer/test feasibility on the observed macOS host; local-only synthetic/fake seams and possibly media-free smoke after separate approval | Not equivalent to Linux sandbox evidence; cannot turn `NOT_OBSERVED` host/runtime/model facts into `VERIFIED` |

## Affected-file map (feasibility, not an implementation authorization)

### Unchanged scientific core

Keep these canonical owners and their contracts unchanged unless a separate
contract revision is approved: `src/gate0/identity.py`, `inventory.py`,
`temporal.py`, `ranking.py`, `evaluation.py`, `policy.py`, `egress.py`,
`failure.py`, `run_state.py`, `repeat.py`, `contracts/`, `arms/`, and the
non-platform stage modules under `src/gate0/stages/`. Keep all `schemas/gate0/`
artifact schemas, artifact count/ownership, evidence classes, typed time
domains, source immutability, retention/tombstone rules, and provider boundary
unchanged. The existing decoder and embedding classes remain injectable
scientific seams; they should not grow OS detection or provider fallback.

### Platform adapter (proposed narrow seam)

Likely new paths, subject to a future approved implementation plan:

- `src/gate0/platform/__init__.py`: profile selection and capability typing;
- `src/gate0/platform/adapter.py`: a small launch/probe interface returning
  runtime identity, paths, sandbox capabilities, and a typed attestation;
- `src/gate0/platform/linux.py`: adapter around the existing literal launcher
  contract, with no semantic change;
- `src/gate0/platform/macos.py`: native-process developer adapter that is
  explicit about capabilities and non-equivalence to Linux sandbox evidence.

Existing likely integration points are
`src/gate0/launcher_attestation.py`, `src/gate0/stages/preflight.py`,
`src/gate0/config.py`, and `src/gate0/cli.py`. They should consume an adapter
result rather than branch on `sys.platform` throughout the scientific code.
`src/gate0/adapters/runtime.py` is named by the implementation plan but is not
present in this baseline; its future ownership should be resolved against the
platform adapter rather than invented in multiple places.

### macOS runtime

Proposed developer-only paths/configuration (not present in baseline):

- `scripts/gate0-run-macos.sh` or an equivalent explicit macOS entry point;
- a macOS runtime/profile descriptor under `config/gate0/` only if the schema
  revision explicitly permits a profile discriminator;
- `tests/gate0/platform/test_macos_runtime.py` for capability reporting,
  path/identity capture, fail-closed policy, and synthetic child execution.

The macOS path must use a temporary/output-root boundary and explicit local
network-deny observation where available, but must report unsupported Linux
properties (literal bwrap, Linux mount namespace, and equivalent child network
isolation) as `NOT_OBSERVED`/ineligible. It must not rewrite the canonical
Linux sandbox object or manufacture a Linux attestation.

### Preserved Linux backend

Keep `scripts/gate0-run.sh`, the literal Linux launcher in
`src/gate0/launcher_attestation.py`, the Linux sandbox fields in
`config/gate0/default.json`, and their exact tests as the compatibility backend.
If a dispatch wrapper is eventually introduced, it must select Linux only for
the existing contract and make selection visible in runtime provenance; it
must not make the current script silently mean “macOS or Linux.” The frozen
Linux argv/mount digests, `/usr/bin/bwrap`, `/usr/bin/python3.11`, clearenv,
unshared network, and child sentinel remain immutable for that profile.

### Tests and verifiers

Likely test additions/changes are isolated to:

- `tests/gate0/unit/test_launcher_attestation.py` (profile dispatch and
  Linux-regression assertions);
- `tests/gate0/unit/test_config.py` (profile/schema rejection and digest
  separation, only after an approved schema change);
- `tests/gate0/integration/test_preflight_egress.py` (macOS unsupported or
  developer-profile result is explicit and fail-closed for frozen Gate-0);
- a new `tests/gate0/platform/` suite for adapter capability/identity tests;
- `scripts/verify-gate0.py` and `scripts/verify-workspace.sh` only for static
  checks that Linux remains authoritative, macOS evidence is labeled, and no
  forbidden fallback/provider/media behavior appears.

No existing scientific golden fixtures should be rewritten merely because the
host profile changes. A separate macOS profile may add platform-fixture
coverage, but the existing 13-artifact and no-side-effect acceptance fixtures
remain the contract.

### Documentation and authority

Potential documentation updates, after approval, are limited to the current
state/handoff, implementation plan/specification, and a new decision record,
for example `docs/decisions/2026-09-13-macos-runtime-transition.md`. The
decision record must explicitly state that macOS is a development/runtime
profile and Linux remains the frozen Gate-0 execution authority. Update
`docs/INDEX.md` only if a new authority document is accepted. Do not rewrite
the historical `Video_Intelligence_Pipeline_Raporu_v1.0.md` or use it to
settle provider/runtime choices.

## Architecture options

### Option A — profile-based native adapter (recommended for transition)

Keep one scientific pipeline and add a typed platform adapter with two explicit
profiles: `linux_bwrap` (existing authoritative backend) and
`macos_native_dev` (developer-only, capability-limited). The adapter owns
runtime/path probing and returns an attestation that includes profile,
capabilities, binary/runtime identities, and equivalence status. The scientific
stages receive only the existing injectable seams.

Advantages: smallest semantic surface, preserves Linux behavior and tests,
supports native macOS development, and makes non-equivalence auditable.
Risks: requires careful schema/version treatment for runtime identity and
preflight; macOS process/network isolation cannot be assumed equivalent to
Linux bwrap. Feasibility is high for synthetic/local tests, unestablished for
real media/model execution.

### Option B — macOS host controller with Linux guest backend

Use macOS only as a host/controller and run the unchanged Linux backend inside
an explicitly provisioned local Linux VM/guest (or equivalent local Linux
environment). The host adapter transfers/mounts only declared inputs/outputs;
the guest independently performs the literal bwrap/Python preflight.

Advantages: highest contract fidelity and least change to Gate-0 scientific
and security semantics; macOS can be the operator host. Risks: VM/guest
provisioning, path mapping, resource measurements, and network-boundary
attestation are additional prerequisites; this is not a native macOS runtime.
No guest feasibility is currently observed.

### Option C — native macOS sandbox backend as a second authoritative runtime

Implement a macOS-native isolation backend and promote it to equivalence with
Linux after a dedicated parity experiment covering filesystem, process,
network, runtime, decoder, model, provenance, and repeatability behavior.

Advantages: eventual first-class macOS operation. Risks: largest security and
contract burden; likely requires new authority, profile schemas, verifier
semantics, and parity evidence. It cannot be treated as a simple port, and is
outside current Gate-0 authorization. Feasibility is `NOT_OBSERVED`.

## Recommendation and bounded sequence

Recommend Option A as the code architecture, paired with Option B whenever a
real/frozen Gate-0 run is contemplated. This cleanly separates “native macOS
developer ergonomics” from “Linux contract authority”: one platform adapter,
unchanged scientific core, preserved Linux backend, and explicit evidence of
non-equivalence. Option C should remain a later architecture decision, not a
Cycle-5 implementation target.

Bounded feasibility sequence:

1. Approve a profile/attestation design and exact schema ownership; no code or
   install yet.
2. Add synthetic adapter tests that prove core outputs and artifact contracts
   are unchanged across profiles; macOS status is explicit, not promoted.
3. Separately authorize macOS runtime setup and a media-free/local smoke, with
   no provider/cloud/model download and no protected archive.
4. For real Gate-0, separately authorize/provision the Linux guest/backend and
   run the existing preflight; only that evidence can satisfy the frozen Linux
   boundary.
5. Reconcile docs/verifiers and preserve all unsupported/unknown facts as
   `NOT_OBSERVED`; never use a successful native test to claim Linux sandbox,
   model, media, or performance validation.

## Blockers / NOT_OBSERVED

- No macOS adapter/runtime exists in this baseline.
- macOS sandbox/network isolation equivalence to bwrap is not observed.
- No eligible Linux host/runtime or exact dependency closure is observed.
- No real media, model execution, performance, or provider behavior is
  authorized/observed by this lane.
- Any profile/schema change requires a separate approved implementation plan;
  this memo does not authorize it.

## Checks

- `git status --short --branch` and `git rev-parse HEAD`: clean lane branch at
  the expected base before memo work.
- `git diff --check`: to be run before commit.
- No tests were changed or executed; this was a read-only architecture
  feasibility review.

## Candidate paths changed

Only this lane memo, as authorized:
`docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/migration.md`.

## Final verdict

`PASS_WITH_BOUNDED_RECOMMENDATION`: adopt a profile-based platform adapter for
macOS-native development while preserving the literal Linux bwrap backend as
the only current Gate-0 execution authority; pair it with a local Linux guest
for any future real run. Native macOS equivalence remains unproven and outside
current authorization.

## Handoff commit evidence

- Candidate head before this evidence update: `354cb66d10693c7bf2a4658da9bf5549968edd3b`.
- Memo commit: recorded by the final commit after this update.
