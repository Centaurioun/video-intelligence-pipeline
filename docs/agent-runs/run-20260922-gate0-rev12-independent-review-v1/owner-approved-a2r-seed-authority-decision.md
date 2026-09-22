# Gate-0 RR12 Convergence — Owner-Approved A2R Seed-Authority Decision

Date: 2026-09-22

## 1. Decision identity and scope

- `decision_record_id = GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22`
- `record_class = OWNER_APPROVED_DESIGN_DIRECTION`
- `authority = EXPLICIT_USER_OWNER_APPROVAL_ARCHITECTURE_SPECIFICATION_ONLY`
- `authority_evidence_class = DURABLY_RECORDED_OWNER_DECISION+REPOSITORY_RESOLVABLE`
- `architecture_token = G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- `implementation_authorized = false`
- `implementation_plan_modification_authorized = false`
- `runtime_policy_approved = false`
- `build_sign_authorized = false`
- `generation_b_authorized = false`
- `live_stage_b_authorized = false`
- `provider_model_activity_authorized = false`
- `dependency_download_authorized = false`
- `protected_media_authorized = false`
- `gate_promotion_authorized = false`

This decision refines, but does not reopen, the already owner-approved:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`.

## 2. Explicit owner approval

The owner explicitly approved:

> A2R — `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1` onaylıyorum.

This approval is design/specification authority only.

It does not authorize implementation, runtime provisioning, dependency installation,
`otool`, signing, Generation B, live Stage B, provider/model activity, protected/archive media,
Gate promotion, or modification/execution of the frozen implementation plan.

## 3. Triggering review state

Revision-12 review subject:

- commit: `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`
- spec blob: `2bb3813fbabbd2022d7cc174b276e608115af0e9`

Moderator convergence:

- commit: `c0b85aff06d0b5f64e292eb7e5cfdab1968fcf18`
- path: `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/moderator-convergence-and-seed-authority-options.md`
- blob: `96456c4c8ab708e80cd5a7b784c2a422d109a2ca`

Independent review state:

- RR12-1: PASS
- RR12-2: one material production-oracle import/package reachability blocker
- RR12-3: seed-eligibility authority architecture decision plus four material specification blockers
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []` independently accepted as conservative and justified
- C² amendment not required

## 4. Evidence basis for the frozen native profile

### 4.1 Owner-authorized Python runtime lineage

The owner-authorized narrow Python runtime amendment is:

- path: `docs/superpowers/specs/2026-09-13-native-macos-stage-a-python314-runtime-amendment.md`
- blob: `5e60d34573df4def3b1603c9c3bcbee5737a34d8`

It authorizes, for the native Stage-A lineage:

`CPython 3.14.7 / native arm64 / existing Homebrew python@3.14 lineage`

and explicitly states that the requested path alone is not identity authority.

### 4.2 Frozen Python/runtime evidence

Runtime receipt:

- path: `docs/gate0/macos-stage-a-py314-runtime-receipt.md`
- blob: `74a837a2aa70b1d563681157c327800057a83893`

Authoritative frozen profile facts used by A2R:

- CPython version: `3.14.7`
- architecture: `arm64`
- Homebrew formula lineage: `python@3.14`
- resolved interpreter SHA-256:
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`
- exact dependency-lock path:
  `requirements/gate0-macos-stage-a.lock`
- exact dependency-lock SHA-256:
  `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`

The historical personal/run-scoped venv path is evidence of that past run only and is NOT a reusable authority path.

### 4.3 Frozen FFmpeg / FFprobe evidence

Stage-A feasibility receipt:

- path: `docs/gate0/macos-stage-a-py314-feasibility-receipt.md`
- blob: `8718c4a1739f4f15cef6fe815f997a267c08d11c`
- disposition: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

Frozen native tool facts used by A2R:

- FFmpeg version: `9.0.1`
- FFmpeg architecture: `arm64`
- FFmpeg executable SHA-256:
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`
- FFprobe version: `9.0.1`
- FFprobe architecture: `arm64`
- FFprobe executable SHA-256:
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`

The Stage-A continuation ledger records terminal:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

with ledger blob:

`09e4853ca2d96e6bd3fe35535c377697fbd37257`.

## 5. A2R authority rule

The verifier must NOT choose a seed merely because:

- the producer/caller named it in S3/S4;
- it exists locally;
- it is executable;
- it resolves successfully;
- it is the interpreter running an arbitrary verifier invocation;
- it is the current target of a mutable Homebrew alias.

A seed is eligible only if it matches the frozen native runtime/toolchain profile defined by this
decision and its pinned evidence.

S3/S4 are coherence/echo surfaces only. They do not grant seed authority.

## 6. Python seed authority

For Generation-B design eligibility, the Python seed must satisfy all of:

1. native `arm64`;
2. exact CPython `3.14.7`;
3. Homebrew `python@3.14` lineage;
4. exact resolved executable SHA-256
   `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
5. exact dependency-lock identity
   `requirements/gate0-macos-stage-a.lock` with SHA-256
   `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
6. exact event-time runtime closure must be attributable to that frozen interpreter/lock profile.

A future run-scoped runtime root may have a different absolute path from the historical Stage-A venv.
That path is not authority. It is eligible only if independently shown to instantiate the frozen A2R
profile.

No alternate Python version, formula lineage, executable digest, dependency lock, Rosetta/x86_64
interpreter, or producer-selected interpreter is eligible under A2R.

A future change to this profile requires a narrow owner-approved seed-profile revision. It does not
automatically reopen the top-level Option-A dependency architecture.

## 7. FFmpeg / FFprobe seed authority

The tool seeds are authorized only when they match the frozen successful native profile:

### FFmpeg

- version `9.0.1`
- native `arm64`
- SHA-256
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`

### FFprobe

- version `9.0.1`
- native `arm64`
- SHA-256
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`

Configured/operator paths are locators only.

The verifier resolves the locator, reads the exact event-time bytes under its governed identity/TOCTOU
contract, and requires the resulting subject to match the frozen profile.

FFmpeg and FFprobe must also belong to one coherent native toolchain installation. A self-consistent
producer S3/S4 pair for different local binaries does not satisfy A2R.

Homebrew upgrade/relink/version drift does not silently update authority. If the exact binary identity
changes, Generation B is ineligible until a narrow owner-approved seed-profile revision is recorded.

## 8. Native architecture / Mach-O slice rule

The supported execution architecture is exactly native Apple-Silicon `arm64`.

For a universal/fat Mach-O object:

- inspect only the unique `arm64` slice applicable to the governed native execution;
- do not union dependency edges from unrelated slices;
- missing `arm64`, duplicate/ambiguous applicable slice, malformed fat metadata, or unsupported
  architecture semantics fail closed.

Rosetta/x86_64 is ineligible.

## 9. Permitted local non-system subject domain

The phrase `permitted local subject domain` is closed as follows.

After canonical event-time path resolution, a non-system dependency is admissible only when:

1. it lies within the exact eligible run-scoped Python/runtime closure instantiated from the frozen A2R
   Python profile; OR
2. it lies under the canonical Apple-Silicon Homebrew versioned package domain
   `/opt/homebrew/Cellar` on a path-component boundary AND is reached only through a lawful dependency
   edge from an already admitted frozen seed/dependency.

This domain is an admission boundary, not host-scan authority.

The verifier may not enumerate arbitrary Cellar contents to create permission roles.

A path outside these domains fails closed unless a later owner-approved design revision expands the
domain.

macOS system-domain handling remains separately governed by the closed system-exclusion rule.

## 10. Exact Mach-O dependency-edge universe

For the selected native `arm64` slice, the following load-command classes are dependency-bearing
edges:

- `LC_LOAD_DYLIB`
- `LC_LOAD_WEAK_DYLIB`
- `LC_REEXPORT_DYLIB`
- `LC_LOAD_UPWARD_DYLIB`
- `LC_LAZY_LOAD_DYLIB`

The following are not outgoing entitlement-dependency edges:

- `LC_ID_DYLIB` — object identity;
- `LC_RPATH` — search metadata;
- `LC_LOAD_DYLINKER` — system dynamic-loader identity, not a dependency entitlement role.

Any unrecognized/future load-command class that semantically introduces a non-system library dependency
fails closed until design authority assigns it a disposition.

## 11. Context-sensitive deterministic closure

Graph expansion state is keyed by:

`(canonical_source_identity, originating_governed_executable_context)`.

The verifier must evaluate all reachable originating contexts.

For `@executable_path`, `@loader_path` and `@rpath`, resolution uses the exact originating context
and selected object's governed search metadata.

Global output de-duplication occurs only after all context-sensitive resolutions agree on the admitted
canonical target.

If the same source identity resolves a dependency differently across lawful originating contexts,
the generation fails closed rather than choosing traversal order.

Cycles with fully deterministic targets are handled through visited-state/fixed-point closure.

## 12. Same-byte identity / parse / materialization closure

For every admitted non-system source object, one verifier-owned transient immutable byte image is the
single source for:

1. SHA-256 identity;
2. Mach-O/fat-slice parsing;
3. load-command extraction;
4. lawful canonical materialization under the generation root.

The verifier must not hash one host-file state, parse another, and copy a third.

The transient byte image is discarded after lawful materialization.

This rule does not authorize retaining raw host dependency bytes, paths, `otool` output, host scans or
a new evidence node/artifact.

## 13. Optional / dlopen registry

Preserve:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`

Historical `mpg123` and `zstd` special-case discovery does not establish individual necessity.

The empty registry is a conservative authority boundary, not a claim that no runtime may ever need an
optional/dlopen dependency.

If a future authorized Generation-B eligibility analysis establishes that a dlopen-only component is
required, the current generation is ineligible until a later owner-approved design revision admits the
specific semantic optional seed.

No runtime trace is authorized by this decision.

## 14. RR12-2 companion closure

The next successor must also close RR12-2-F01.

In addition to selector/API scans, mechanical production-unreachability must prove that the test-oracle
implementation:

- is absent from production package/install roots;
- is absent from ordinary production `sys.path` / module-search closure;
- is not installed as a production dependency/module;
- cannot be imported by ordinary production import resolution;
- is present only in the test-owned surface used by the test process.

The test harness may still instrument only the exact private production leaf measurement primitive.

This is a specification/test obligation only; it does not authorize packaging or implementation work.

## 15. Rejected / reconsideration rules

### Original A2 — canonical semantic toolchain with automatic version drift

Rejected after Six-Cycle review because allowing the current Homebrew target or verifier interpreter to
become authority would permit seed identity drift without an owner-visible seed-profile decision.

### A3 — permanent exact-hash architecture

Not selected as a separate top-level architecture. A2R uses exact current profile identities but treats
future profile updates as narrow owner-approved seed-profile revisions rather than reopening Option A.

### A4 — runtime/controller-selected seed authority

Rejected because it would move permission-universe authority back toward runtime/configuration selection.

### Runtime tracing

Still rejected as dependency authority.

## 16. Successor requirements

The next successor must:

- encode `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
- preserve `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
- close RR12-3-AD-01;
- close RR12-3-F01/F02/F03/F04;
- close RR12-2-F01;
- preserve RR12-1 PASS;
- preserve `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`;
- preserve P3a/P3b/P4 truth;
- preserve P19 four classes / P20 two modes unless a new independently demonstrated conflict requires
  owner escalation;
- preserve OD_1_B_ONLY;
- preserve historical B1 as non-live future evidence;
- add no new DAG node merely for dependency discovery;
- add no retained raw host-discovery artifact;
- keep the frozen implementation plan byte-unchanged;
- claim no runtime evidence from design/test obligations.

## 17. Current disposition

```
REV12_R1                              = PASS
REV12_R2_F01                          = FIX_WITHIN_EXISTING_AUTHORITY
REV12_R3_AD01                         = OWNER_DECIDED
REV12_R3_F01                          = FIX_WITHIN_SELECTED_A2R
REV12_R3_F02                          = FIX_WITHIN_SELECTED_A2R
REV12_R3_F03                          = FIX_WITHIN_SELECTED_A2R
REV12_R3_F04                          = CLOSED_BY_A2R_AUTHORITY_RULE
OPTIONAL_REGISTRY_EMPTY               = PRESERVE
DEPENDENCY_ARCHITECTURE               = G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
SEED_AUTHORITY                        = G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1
NEW_ARCHITECTURE_DECISION_REQUIRED    = NO
NEXT_ACTION                           = ONE_EXCLUSIVE_REV13_REMEDIATION_AUTHOR
IMPLEMENTATION_AUTHORIZED             = NO
IMPLEMENTATION_PLAN_MODIFICATION      = NO
BUILD_SIGN_AUTHORIZED                 = NO
GENERATION_B_AUTHORIZED               = NO
LIVE_STAGE_B_AUTHORIZED               = NO
RUNTIME_POLICY_APPROVED               = NO
```
