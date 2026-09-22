# Gate-0 Revision-11 Review Convergence — Owner-Approved Architecture Decision

Date: 2026-09-22

## 1. Decision identity

- `decision_record_id = GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22`
- `record_class = OWNER_APPROVED_DESIGN_DIRECTION`
- `authority = EXPLICIT_USER_OWNER_APPROVAL_ARCHITECTURE_SPECIFICATION_ONLY`
- `authority_evidence_class = DURABLY_RECORDED_OWNER_DECISION+REPOSITORY_RESOLVABLE`
- `implementation_authorized = false`
- `runtime_policy_approved = false`
- `build_sign_authorized = false`
- `generation_b_authorized = false`
- `live_stage_b_authorized = false`
- `provider_model_activity_authorized = false`
- `protected_media_authorized = false`
- `gate_promotion_authorized = false`

## 2. Triggering review state

Frozen Revision-11 review subject:

- commit: `11f210a59175bc351aab766ba1a78a8035bdb72b`
- spec blob: `5808c520de1dbdd7a8823381abe1ce98b1cb7752`

Independent review disposition:

- RR11-1: PASS, nonblocking `RR11-1-NB01`, `RR11-1-NB02`
- RR11-2: BLOCKED on `RR11-2-F01`
- RR11-3: `NEEDS_ARCHITECTURE_DECISION` on `RR11-3-AD-01`

RR11-3 established that Revision 11 closed direct producer-authored dependency-list population, but did not normatively close the upstream dependency-discovery universe: exact seed subjects, loader-graph traversal, optional/dlopen handling, family assignment and fail-closed semantics remained under-specified.

## 3. Explicit owner approval

The owner explicitly approved:

> “A — Verifier-owned seed + deterministic Mach-O closure onaylıyorum”

This approval selects the architecture below for the Revision-11 successor remediation.

It does not approve implementation, runtime execution, signing, Generation B, live Stage B, provider/model activity, protected/archive media, Gate promotion, or the stale implementation plan.

## 4. Selected architecture — Option A

Architecture token:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

### 4.1 Governing security property

Dependency-entitlement membership, cardinality, family assignment and order must be a deterministic verifier result from a closed set of verifier-governed immutable event-time seed subjects and a closed Mach-O dependency-closure algorithm.

Neither producer/caller-provided dependency lists nor an open-ended host scan may define the entitlement permission set.

### 4.2 Verifier-owned seed subjects

The successor specification must define the exact seed-subject authority for both families.

#### Tool family

The tool family is seeded only by the verifier-resolved exact event-time identities of the local FFmpeg and FFprobe executables/installations eligible for this generation.

The verifier must resolve any configured/operator path to an immutable/version-specific event-time subject before dependency derivation. A mutable alias such as a Homebrew `opt` symlink is not itself the governed identity.

FFmpeg/FFprobe subject selection must be bound to the already-governed run configuration / source-identity / target-safety contract as appropriate, but those producer/operator surfaces are echoes or candidate locators only; the verifier-derived resolved identities are the dependency-closure subjects.

If FFmpeg and FFprobe resolve inconsistently with the generation's governed configuration/identity contract, the generation is ineligible.

#### Python/runtime family

The Python family is seeded by the verifier-resolved exact Python executable actually governing the generation and its exact versioned runtime installation/root.

The mutable configured path is not the final subject identity. The verifier must resolve it to the event-time immutable/version-specific subject before traversal.

The subject must be coherent with the existing execution-source/run-configuration identity contract.

### 4.3 Deterministic Mach-O closure

For each family, dependency derivation uses one normative deterministic graph algorithm.

At minimum the successor must close:

1. the exact root seed nodes;
2. Mach-O dependency edges read from the governed binary objects;
3. deterministic resolution of:
   - absolute dylib paths;
   - `@loader_path`;
   - `@executable_path`;
   - `@rpath` using the governed object's recorded LC_RPATH/search semantics;
4. recursive transitive traversal until fixed point;
5. canonical event-time resolution of every non-system target before admission;
6. deterministic duplicate elimination by canonical source identity;
7. deterministic family assignment;
8. deterministic ordering before zero-based canonical role assignment;
9. fail-closed behavior for unresolved, ambiguous, cyclic-with-unresolved-target, or otherwise non-deterministic edges.

Cycles are not themselves failures when all nodes/edges resolve deterministically; traversal is visited-set/fixed-point based.

### 4.4 System-library exclusion

Mach-O targets supplied by the macOS system domain are excluded from entitlement dependency roles.

The successor must define a closed system-domain rule, covering at minimum the governed macOS system-library locations such as `/usr/lib` and `/System/Library`, without turning arbitrary host paths into an exclusion mechanism.

System-domain exclusion is a dependency-role rule only; it is not evidence that the libraries were absent or unobserved.

### 4.5 Optional / dlopen dependencies

Open-ended host scanning is prohibited.

Optional or dlopen-only dependencies are included only through a **closed verifier-owned optional-seed registry** defined by design authority for the supported local tool/runtime stack.

The registry must identify dependency subjects by semantic package/component role, not by “latest directory found on host”.

Current repository evidence shows historical special handling for Homebrew `mpg123` and `zstd`; that existing script behavior is factual context only and is not itself normative authority.

For the first successor design, the optional-seed registry may include only the specifically justified supported components required by repository evidence. Each optional seed must be resolved by the verifier to an exact versioned event-time subject before traversal/materialization.

No glob such as “highest version under Cellar” may itself define authority.

If a required optional component is absent, ambiguous or cannot be lawfully resolved/materialized, Generation B is ineligible.

Adding a new optional/dlopen seed family later requires a design-authority revision; it is not a producer/runtime configuration choice.

### 4.6 Family assignment and duplicate identity

Every admitted dependency has one canonical source identity.

If the same canonical dependency is reachable from multiple seeds or families, the successor must define one deterministic ownership precedence so that one physical dependency does not create producer- or traversal-order-dependent duplicate entitlement roles.

Preferred precedence for the successor design:

1. Python/runtime family for dependencies that are within the exact governed Python runtime installation subject;
2. tool family for all other admitted non-system dependencies reachable from FFmpeg/FFprobe/approved optional tool seeds.

Any dependency whose family cannot be determined uniquely under the rule fails closed.

### 4.7 Ordering and canonical projection

After closure and de-duplication:

- each family is ordered by a deterministic canonical source-identity key;
- zero-based indexed canonical roles are assigned from that order;
- S1 contains only the canonical generation-root role paths, not host source paths;
- exact membership/cardinality/order are verifier-derived;
- producer/caller proposals cannot add/remove/reorder/duplicate members.

Raw discovery source paths, raw graph output, discovery bytes, or discovery fingerprints are not newly retained.

### 4.8 Later audit

Later repository audit may verify:

- exact retained S1 canonical membership/order;
- exact retained S8 policy closure;
- retained event-time verifier result records where already authorized.

It must not claim to reconstruct or re-observe the historical host dependency graph from a later host state.

The deterministic algorithm is a design contract for event-time verifier behavior; raw host discovery remains intentionally unretained.

### 4.9 No new execution authority

This design decision does not authorize running `otool`, scanning a real host, downloading dependencies, resolving protected-media paths, or performing Generation B.

Those are future implementation/runtime actions requiring their own authority.

## 5. RR11-2 companion remediation direction

`RR11-2-F01` does not require a new architecture choice.

The Revision-11 successor must extend the production-unreachability closure so that **programmatic selection surfaces** are part of the mechanically enumerated production attack surface.

Production code may expose no governed way to select or replace the measurement primitive through:

- callable/function parameters;
- dependency-injection parameters;
- public/internal production setters;
- factories;
- registries;
- plugin/provider maps;
- callback hooks;
- production module-loader/import hooks;
- production-accessible mutable globals holding measurer implementations;
- generic production configuration objects carrying callable/helper identity;
- any equivalent production-reachable selector.

The test oracle remains test-surface-only and may instrument the exact private leaf measurement primitive only within the test process.

The mechanical Tier-1 negative inspection must include these programmatic API/interface surfaces in addition to the already-named CLI/env/schema/runtime-policy/producer/build-adapter/feature-config surfaces.

This does not attempt to make arbitrary malicious source editing impossible; it closes governed production interfaces.

## 6. RR11-1 nonblocking corrections

A successor should also close:

### RR11-1-NB01

The canonical machine-readable successor-record projection must include the bounded `supersession_scope` field so it is not lossy relative to the normative formal record.

### RR11-1-NB02

Candidate-time verification language must say that separately pinned immutable moderator objects are resolved at their explicitly pinned repository commits, not falsely described as present “on candidate lineage” when the branches diverge.

Neither item changes architecture.

## 7. Rejected alternatives

### Option B — frozen dependency manifest / fixed slot budget

Rejected for the current successor because it is unnecessarily brittle: routine local FFmpeg/Python/Homebrew version changes would force repeated design-authority revisions even when the dependency graph remains lawfully deterministic.

Reconsider only if deterministic graph derivation proves operationally unstable or impossible to certify.

### Option C — runtime loader trace as authority

Rejected because observed runtime loading is branch/input dependent and can under-observe optional paths. It also pushes the design toward execution-dependent authority and weakens the current pre-live separation.

Reconsider only if static deterministic Mach-O closure is demonstrated to be materially insufficient for a required dependency class and a separately approved evidence model is designed.

### Open-ended host/tree scan

Explicitly rejected as dependency permission-set authority.

Existing `stage-b-discover-host.py` recursive tree scans and Homebrew glob additions remain implementation history/context, not the new normative dependency-closure law.

## 8. Successor constraints

The next successor specification/ruling must:

- encode `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
- close `RR11-3-AD-01`;
- close `RR11-2-F01`;
- close `RR11-1-NB01` and `RR11-1-NB02`;
- preserve Revision-11 areas already independently closed;
- preserve P3a/P3b/P4 truth;
- preserve P19 = four classes and P20 = two modes unless an independently demonstrated conflict requires escalation;
- preserve historical B1 as non-live future evidence;
- keep `OD_1_B_ONLY`;
- keep the frozen implementation plan byte-unchanged;
- add no new DAG node merely to encode dependency discovery;
- add no raw-host-discovery retained artifact merely to encode the algorithm;
- claim no runtime evidence from design tests.

## 9. Current disposition

```
RR11_1_VERDICT                    = PASS
RR11_1_NB01                       = FIX_IN_SUCCESSOR
RR11_1_NB02                       = FIX_IN_SUCCESSOR
RR11_2_F01                        = MATERIAL_BLOCKER_FIX_IN_SUCCESSOR
RR11_3_AD01                       = OWNER_DECIDED
DEPENDENCY_ARCHITECTURE           = G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
NEW_ARCHITECTURE_DECISION_REQUIRED= NO
NEXT_ACTION                       = ONE_EXCLUSIVE_REV12_REMEDIATION_AUTHOR
IMPLEMENTATION_AUTHORIZED         = NO
IMPLEMENTATION_PLAN_MODIFICATION  = NO
BUILD_SIGN_AUTHORIZED             = NO
GENERATION_B_AUTHORIZED           = NO
LIVE_STAGE_B_AUTHORIZED           = NO
RUNTIME_POLICY_APPROVED           = NO
```
