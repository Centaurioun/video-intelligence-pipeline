# Gate-0 Revision-12 Independent Review — Moderator Convergence and Seed-Authority Options

Date: 2026-09-22

## 1. Frozen subject and independently verified lanes

Revision-12 review subject:

- commit: `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`
- spec blob: `2bb3813fbabbd2022d7cc174b276e608115af0e9`

Independent lanes were verified as one-memo-only deltas from that exact subject:

- RR12-1: `review/gate0-rev12-r1-authority-c2-v1@c3eaf463d63ec093e36fa15c5d5fd26fb13c6935`
  - memo blob `c16499972c402faa21b52734dc7457fc0a4e9688`
  - verdict `PASS`
- RR12-2: `review/gate0-rev12-r2-measurement-origin-v1@213d7ef8032eb6098d651518d8efc894f4d0ab4e`
  - memo blob `ee49e08862b8efdb565079fe8b7a45cea88afa6e`
  - verdict `BLOCKED`
- RR12-3: `review/gate0-rev12-r3-dependency-closure-v1@da147b7d555e3b3b1fb99beabb31a73c696dca54`
  - memo blob `5df4aaf4f73493642f89f140a6584cdc4610d14c`
  - verdict `NEEDS_ARCHITECTURE_DECISION`

No lane mutated the specification, ruling, frozen implementation plan or implementation code.

## 2. Adjudication

### RR12-1 — accepted PASS

Formal supersession, canonical projection, three-phase authority resolution, owner-decision fidelity at authority level, C² no-amendment conclusion, P19/P20 structure, graph/count/predicate/code/Tier-1 mechanics and static references are accepted as closed for this convergence.

### RR12-2-F01 — valid material blocker, no new architecture choice

The expanded production selector surface is closed, but the stronger test-oracle production-unreachability proof remains incomplete because ordinary import/package reachability of the test-only oracle is not mechanically excluded.

Successor repair remains within existing owner-approved isolation authority:

- production distribution/package roots must exclude the test-oracle implementation;
- ordinary production `sys.path` / module search must not expose the test-only oracle namespace;
- test-owned oracle modules must not be importable from the production package/install closure;
- Tier-1 must mechanically inspect this property;
- the test harness may still patch only the exact private production leaf in the test process.

No new architecture decision is required.

### RR12-3-AD-01 — valid architecture-decision finding

Revision 12 defines verifier **resolution** of FFmpeg/FFprobe/Python subjects but not an independent verifier **eligibility authority**.

Because S3/S4 are producer-owned surfaces, a producer could nominate a different locally installed tool subject and provide self-consistent S3/S4 values. Resolution and equality alone do not prove that the subject was authorized.

The selected Option-A architecture therefore requires one additional owner-visible seed-authority rule.

### RR12-3-F01 — valid material specification blocker

The exact Mach-O dependency edge universe is not closed. The successor must explicitly define:

- selected Mach-O architecture/slice semantics;
- exact dependency-bearing load-command classes;
- exact disposition of weak/re-export/upward/lazy dylib commands;
- explicit non-edge treatment of identity/search-path/load-dylinker commands;
- fail-closed behavior for unsupported dependency-bearing command semantics.

This remains within Option A once seed authority is chosen.

### RR12-3-F02 — valid material specification blocker

The identity-only visited set conflicts with multi-seed `@executable_path` semantics.

The successor must carry originating executable context through graph expansion. Equivalent closure:

- expansion state keyed by `(canonical_source_identity, originating_seed_context)`;
- all reachable contexts are evaluated;
- a dependency node is globally emitted once only after context-sensitive edge resolutions agree;
- divergent resolutions across contexts fail closed.

No new top-level architecture choice is required.

### RR12-3-F03 — valid material specification blocker

Path + SHA identity is not enough unless hash, Mach-O parse and materialization consume the same bytes.

A successor may close this without retaining new host evidence by requiring one verifier-held immutable transient byte image per admitted source:

1. resolve canonical source;
2. read its exact bytes once into verifier-owned transient immutable memory/private snapshot;
3. derive SHA from those bytes;
4. parse Mach-O from those same bytes;
5. materialize from those same bytes;
6. discard after lawful materialization;
7. retain no raw source object/path beyond already authorized evidence.

No new DAG node or retained host artifact is required.

### RR12-3-F04 — valid material authority/specification blocker

`permitted local subject domain` is security-significant and currently undefined.

The seed-authority owner decision should close this at the same time as seed eligibility.

### Optional registry

RR12-3 independently supports:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

Historical `mpg123` / `zstd` special-case discovery does not establish individual necessity. Empty registry is therefore a conservative authority decision, not a claim that those libraries are unnecessary.

Keep the production optional registry empty unless later evidence and a new design-authority revision justify an entry.

## 3. Seed-authority alternatives

The already owner-approved architecture remains:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`.

The following are refinements within that architecture.

### Option A2 — verifier-owned canonical local toolchain policy — RECOMMENDED

Token:

`G0-SEED-AUTHORITY-A2-CANONICAL-LOCAL-TOOLCHAIN-V1`

#### Python

- seed is the exact native interpreter executing the governed Gate-0 verifier process;
- exact versioned runtime root is derived from that interpreter;
- S3 configured Python and S4 Python identity are echoes/coherence checks only;
- if they do not resolve to the verifier interpreter/runtime subject, generation is ineligible;
- no producer-selectable alternate Python seed.

#### FFmpeg / FFprobe

- verifier chooses the semantic local toolchain; S3 does not choose it;
- supported toolchain is the canonical Apple-Silicon Homebrew `ffmpeg` formula installation;
- canonical semantic locators are the verifier-owned policy locators:
  `/opt/homebrew/opt/ffmpeg/bin/ffmpeg` and
  `/opt/homebrew/opt/ffmpeg/bin/ffprobe`;
- verifier resolves both aliases to exact versioned event-time objects;
- both must resolve within the same exact versioned `ffmpeg` keg;
- S3/S4 may only echo/match the resolved identities;
- configured alternates, arbitrary local ffmpeg builds and different formula/keg subjects are ineligible;
- a Homebrew upgrade may change the exact versioned subject without a new architecture decision because the semantic toolchain authority remains the same; the generation captures the new exact event-time subject.

#### Native architecture

- Gate-0 Stage-B remains native Apple-Silicon macOS;
- Rosetta/x86_64 execution is ineligible;
- for a universal/fat Mach-O, the dependency graph is derived only from the unique native arm64 execution slice applicable to the governed native process;
- absence or ambiguity of the applicable native slice fails closed.

#### Permitted non-system local subject domain

After canonicalization, a non-system dependency is admissible only if it is:

1. under the exact governed Python runtime root; or
2. under the canonical Apple-Silicon Homebrew versioned package domain `/opt/homebrew/Cellar` on a path-component boundary and is reached through a lawful closed Mach-O edge from an admitted seed/dependency.

No host scan is implied by permitting the Cellar domain. Reachability still comes only from closed graph edges.

Anything else is outside-domain and makes the generation ineligible unless a later owner design revision expands the domain.

**Advantages:** producer non-selectability; local-upgrade tolerance; no exact-hash owner ceremony for every Homebrew revision; compatible with current native Apple-Silicon/Homebrew evidence.

**Cost:** intentionally excludes alternate local ffmpeg/python installations until architecture is revised.

### Option A3 — exact seed hash allowlist

Pin exact FFmpeg, FFprobe and Python executable/runtime digests in design authority.

Strongest authorization but every legitimate tool upgrade requires a new owner design revision.

Rejected as default because it is unnecessarily brittle.

### Option A4 — runtime/controller-selected toolchain authority

Let a future runtime-policy/controller artifact choose the seed executable set.

Rejected as default because it would turn a later runtime/configuration surface into the selector for the very permission universe the design is trying to make producer-nonselectable. It also weakens the design/runtime authority separation.

## 4. Option-A algorithm corrections after seed choice

Whichever seed-authority option is selected, the next successor must also encode:

### Edge universe

For the native selected Mach-O slice, treat these dylib-reference commands as dependency edges:

- `LC_LOAD_DYLIB`
- `LC_LOAD_WEAK_DYLIB`
- `LC_REEXPORT_DYLIB`
- `LC_LOAD_UPWARD_DYLIB`
- `LC_LAZY_LOAD_DYLIB`

`LC_ID_DYLIB` is object identity, not an outgoing dependency edge.
`LC_RPATH` supplies search metadata, not an edge.
`LC_LOAD_DYLINKER` identifies the system dynamic loader and is not a dependency entitlement role.

Any future/unrecognized load-command class that semantically introduces a non-system library dependency must fail closed until design authority assigns it a disposition.

### Context-sensitive fixed point

Expansion state carries both canonical source identity and originating governed executable context. All contexts must be evaluated. Divergent `@executable_path` resolutions fail closed; global output de-duplicates only after context agreement.

### Same-byte identity / parse / materialization

Each admitted source is read once into a verifier-owned transient immutable byte image. SHA, Mach-O parsing and canonical materialization all consume that exact byte image. No raw host-source artifact is retained.

## 5. Current disposition

```
REV12_R1                              = PASS
REV12_R2_F01                          = VALID_MATERIAL_BLOCKER
REV12_R3_AD01                         = VALID_OWNER_DECISION_REQUIRED
REV12_R3_F01                          = VALID_MATERIAL_BLOCKER
REV12_R3_F02                          = VALID_MATERIAL_BLOCKER
REV12_R3_F03                          = VALID_MATERIAL_BLOCKER
REV12_R3_F04                          = VALID_AND_BUNDLED_WITH_SEED_AUTHORITY
OPTIONAL_REGISTRY_EMPTY               = ACCEPTED
C2_AMENDMENT_REQUIRED                 = NO
TOP_LEVEL_OPTION_A_REOPENED           = NO
RECOMMENDED_SEED_AUTHORITY            = G0-SEED-AUTHORITY-A2-CANONICAL-LOCAL-TOOLCHAIN-V1
NEXT_ACTION                            = OWNER_DECISION_ON_SEED_AUTHORITY
IMPLEMENTATION_AUTHORIZED              = NO
IMPLEMENTATION_PLAN_MODIFICATION        = NO
BUILD_SIGN_AUTHORIZED                  = NO
GENERATION_B_AUTHORIZED                = NO
LIVE_STAGE_B_AUTHORIZED                = NO
RUNTIME_POLICY_APPROVED                = NO
```
