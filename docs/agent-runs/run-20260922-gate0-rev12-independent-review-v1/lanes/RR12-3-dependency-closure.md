# RR12-3 — Independent adversarial review: verifier-seed / Mach-O dependency closure

**Lane:** RR12-3  
**Role:** VERIFIER_SEED_MACHO_DEPENDENCY_CLOSURE  
**Review mode:** independent, adversarial, review-only  
**Review subject:** `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`  
**Frozen spec blob:** `2bb3813fbabbd2022d7cc174b276e608115af0e9`  
**Frozen Revision-12 ruling blob:** `6d74229390e720945b31408ab80995a86168505a`  
**Owner-decision commit/blob:** `164bec97f720683504bc740c6b4a0abccc85def9` / `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`  
**Predecessor finding reviewed:** `RR11-3-AD-01`, memo blob `cbece883cb897ec2209c280aa63e4bb9308832b5`  
**Selected architecture under review:** `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

## 1. Scope and negative-execution record

This review does **not** reconsider the owner's selection of Option A. It asks only whether Revision 12 faithfully and completely encodes that selection.

No implementation, remediation, spec/ruling/plan edit, `otool` execution, host dependency scan, build, signing operation, Generation B, live Stage B, provider/model call, dependency download, protected/archive-media operation, or real-media operation was performed. The only tracked write made by this lane is this memo on the dedicated review branch.

Repository inspection was read-only except for branch creation and this memo. Historical scripts, commits, ledgers and retained reports were inspected as repository evidence; their commands were not executed.

## 2. Base / authority verification

`BASE_VERIFIED = YES`.

The review branch was created from exactly `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`.

The frozen candidate resolves the required objects byte-exactly:

- spec: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` -> blob `2bb3813fbabbd2022d7cc174b276e608115af0e9`;
- ruling: `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md` -> blob `6d74229390e720945b31408ab80995a86168505a`;
- owner decision at `164bec97f720683504bc740c6b4a0abccc85def9` -> blob `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.

The owner decision states the governing security property as deterministic dependency membership/cardinality/family/order from a **closed set of verifier-governed immutable event-time seed subjects** and a **closed Mach-O dependency-closure algorithm**, with producer dependency lists and open-ended host scans excluded as authority. Revision 12 therefore must close both seed **authorization** and graph semantics, not merely path resolution.

## 3. Verdict

**LANE_VERDICT = NEEDS_ARCHITECTURE_DECISION.**

Revision 12 materially advances RR11-3 and preserves the selected Option-A direction, but it does **not** completely close `RR11-3-AD-01`.

One defect remains at the seed-authority level and requires an explicit design-authority choice inside the already selected Option A: the text defines verifier **resolution** of a caller/producer-configured FFmpeg/FFprobe/Python subject, but does not identify a non-producer authority that makes one otherwise legitimate resolved subject eligible and another ineligible.

Four additional specification-level blockers remain in the Mach-O closure: the load-command/slice edge universe is not closed; multi-seed `@executable_path` context propagation conflicts with identity-only visited-set semantics; event-time source stability is not bound across hash/parse/materialization; and the "permitted local subject domain" is invoked but never defined.

The empty optional registry is independently supportable from retained repository evidence and is **not** a finding. The exact two-domain macOS system exclusion, global de-duplication/family precedence, canonical ordering/S1 projection, expected-policy separation from S2/S8/bundle truth, later-audit honesty, and privacy/non-retention direction are also not falsified by this lane.

---

## 4. Findings

### RR12-3-AD-01

**class:** `NEEDS_ARCHITECTURE_DECISION`

**challenged claim**

Revision 12 claims verifier-owned exact seed authority and producer non-selectability for FFmpeg, FFprobe and Python.

**exact evidence**

1. The owner-approved architecture requires dependency membership to derive from a closed set of **verifier-governed** immutable event-time seed subjects. The owner decision further says configured/operator FFmpeg/FFprobe paths are echoes or candidate locators only.
2. Revision 12's artifact table still defines `S3 RUN_CONFIG` and `S4 SOURCE_IDENTITY` as producer-owned. S4 is described generically as the home for pre-build tool/source blobs and version identity.
3. Revision 12 §12.2.1 makes seed resolution operationally depend on those producer surfaces:
   - resolve the configured FFmpeg/FFprobe locator;
   - derive an exact version-specific executable/installation and `MACHO_SOURCE_ID_V1`;
   - require agreement with the corresponding S4 tool/source blob/version identity and coherence with S3;
   - do the analogous resolution for Python/runtime.
4. §12.2.1 then states that no producer-provided alternative becomes eligible merely because the verifier can resolve it, but no independent **eligibility authority** is defined that could make that sentence executable.
5. No exact FFmpeg/FFprobe/Python authorization constant, design-authority semantic role resolver, immutable allowlisted subject, or equivalent non-producer selector is defined by the Revision-12 spec.
6. The governing C² `execution_source_identity` does not fill that role. It records the Python interpreter actually executed and explicitly labels source identities as **self-attested measurements of file content**; that is provenance/binding evidence, not authorization of which interpreter may govern the generation. It supplies no FFmpeg/FFprobe selection authority.
7. Existing Stage-B code history likewise demonstrates why resolution is not authorization: the controller accepts operator/config `ffmpeg`, `ffprobe`, and `python_executable` paths. That implementation history is not itself a Revision-12 defect, but it provides a concrete producer-selectability adversary that the new design must normatively eliminate rather than merely observe.

The exact S4 seed-identity field schema is also not closed. "tool/source blob and version identity" does not enumerate the mandatory per-seed fields or state which of them is the independently authorized identity versus a producer echo.

**adversarial construction**

Assume two legitimate local version-specific FFmpeg installations, A and B, both readable and Mach-O-valid.

A producer supplies an S3/argv locator for B and writes an internally consistent S4 tool/source blob/version identity for B. The verifier resolves B's symlink/alias, computes B's canonical source identity, finds exactly one version-specific installation, and confirms exact S3/S4 coherence. Every explicit §12.2.1 check can succeed.

Nothing normative in Revision 12 identifies A rather than B as the authorized seed. Therefore the prose sentence "No producer-provided alternative executable becomes eligible merely because the verifier can resolve its path" has no predicate/input from which the verifier can derive that B is unauthorized.

The same construction applies to Python: an alternative locally valid interpreter can be made the interpreter "actually governing the generation" by producer/config selection, after which self-observation proves what ran but not that the choice was authorized.

**consequence**

Two generations under the same nominal architecture can derive different dependency graphs and entitlement inventories solely because a producer selects a different legitimate local seed and makes S3/S4 agree with that selection. This is the exact distinction between verifier **resolution** and verifier **authorization** raised by the review mandate.

Thus:

- `SEED_AUTHORITY_CLOSED = NO`;
- `S3_S4_COHERENCE_CLOSED = NO` as an authority boundary, even though equality checking itself is specified;
- RR11-3's producer-selectability problem survives one level upstream of the resolved identity.

**repair-authority assessment**

This is not safely reducible to an implementation detail. A non-producer authority must be designated for seed eligibility while preserving Option A and avoiding a hidden Option-B fixed manifest or caller selector. Selecting that authority changes who is allowed to choose the executable subject and therefore requires explicit design-authority resolution. It does **not** require reconsidering A versus B versus C.

---

### RR12-3-F01

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 12 claims one closed deterministic Mach-O edge universe and therefore deterministic dependency membership.

**exact evidence**

Revision 12 §12.2.2 says to:

- parse a governed Mach-O object's "load-command dependency metadata";
- "enumerate dependency install-name edges";
- use ordered `LC_RPATH` metadata.

However the frozen specification does **not** enumerate the dependency-bearing Mach-O load-command classes. In particular, the spec contains no normative disposition for `LC_LOAD_DYLIB`, `LC_LOAD_WEAK_DYLIB`, `LC_REEXPORT_DYLIB`, `LC_LOAD_UPWARD_DYLIB`, or `LC_LAZY_LOAD_DYLIB`. It therefore does not say which classes are included, excluded, or treated specially.

The spec also does not state how a universal/fat Mach-O is reduced to the governed dependency metadata: selected execution slice, all compatible slices, union, or another deterministic rule. `MACHO_SOURCE_ID_V1` hashes the **entire exact file**, but hashing the file does not identify which architecture slice supplies load commands.

**adversarial construction**

Implementation X interprets "dependency install-name edges" as only ordinary `LC_LOAD_DYLIB` commands. Implementation Y also traverses weak, re-export and upward dylib commands. Both can plausibly claim compliance with the present prose because no exact class set is named.

Separately, take one fat binary whose arm64 slice loads dependency A and whose x86_64 slice loads dependency B. One implementation walks only the generation's arm64 slice; another unions both slices. Both consume the same exact path and same exact file SHA-256, yet produce different dependency sets.

No traversal sorting rule can repair a disagreement about which edges exist in the first place.

**consequence**

Same seed identity + same file bytes can produce different non-system dependency inventories, cardinalities, family assignments and canonical S1 roles. Therefore `MACHO_EDGE_UNIVERSE_CLOSED = NO` and the claimed deterministic fixed point is not established.

**repair-authority assessment**

This is a material successor-specification closure requirement under already-selected Option A. It does not justify Option B, Option C, runtime tracing, or open-ended host scanning. The exact dependency-command disposition and architecture/slice semantics must be normative before implementation can be conformant; they cannot be left to library/parser defaults.

---

### RR12-3-F02

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 12 claims deterministic `@executable_path` resolution for a transitive node reachable from several governed seed executable contexts.

**exact evidence**

§12.2.2 correctly states that `@executable_path` is anchored to the "exact originating governed seed executable context" and that if the same node is reached from multiple executable contexts, all resolutions must collapse to the same canonical source identity or the edge is ambiguous.

But the same algorithm later states that the fixed-point visited set is keyed only by canonical source identity and "prevents re-expansion."

No normative state-transition rule requires a previously visited node to be re-evaluated when a **new executable context** reaches it, nor is the visited state keyed by `(canonical_source_identity, executable_context)` or an equivalent context-set closure.

**adversarial construction**

Let seeds E1 and E2 both reach the same canonical dylib D. D contains an install name `@executable_path/../lib/L.dylib`.

Under E1 the edge resolves to L1; under E2 it resolves to distinct L2.

A first-reach implementation visits D through E1, expands it once, records L1 and marks D visited. When E2 later reaches D, the identity-only visited rule suppresses re-expansion, so the conflict is never observed.

A context-propagating implementation evaluates D under both originating executable contexts and fails the edge as ambiguous, as the earlier sentence requires.

Both behaviors can be derived from different parts of the current algorithm.

**consequence**

Traversal order can change whether the generation passes and which dependency enters S1. The statement that traversal order cannot change final membership is therefore not established for multi-seed `@executable_path` graphs.

**repair-authority assessment**

This is a material deterministic-graph specification defect inside Option A. It can be closed without runtime tracing, new retained host evidence, or a new top-level architecture selection, but the context-propagation/fixed-point semantics must be normative rather than delegated to implementation choice.

---

### RR12-3-F03

**class:** `MATERIAL_BLOCKER`

**challenged claim**

`MACHO_SOURCE_ID_V1(canonical_absolute_event_time_path, sha256_exact_file_bytes)` provides an immutable event-time source identity sufficient to bind graph derivation and materialization.

**exact evidence**

Revision 12 defines the identity from canonical path + SHA-256 of exact file bytes and calls seed/target identities event-time identities. It then separately performs path resolution, hashing/identity derivation, Mach-O parsing/traversal and later materialization.

The frozen spec does not require those operations to consume the same stable open object, snapshot, file descriptor, or otherwise revalidate that the bytes parsed and materialized are the bytes whose digest formed `MACHO_SOURCE_ID_V1`. No pre/post identity equality or equivalent source-stability predicate is specified for dependency derivation.

The generic statement that the contract authorizes no source mutation prohibits the pipeline from mutating sources; it does not prove that a mutable host file cannot change concurrently or be replaced between verifier steps.

**adversarial construction**

At t1, canonical path P refers to bytes A. The verifier computes `SHA256(A)` and constructs `MACHO_SOURCE_ID_V1(P, SHA256(A))`.

Before Mach-O parsing, P is atomically replaced by bytes B at the same canonical path. At t2 the verifier parses B and obtains B's dependency edges. Before or during materialization it may also copy B.

The retained/canonical inventory is then attributed to an identity whose digest names A while the graph/materialized bytes came from B.

The inverse ordering is equally possible, and the attack applies to both roots and transitive targets.

**consequence**

Two dependency graphs can be attributed to one nominal event-time identity, defeating the "immutable event-time seed subject" property and making later S1 provenance stronger than the underlying observation.

Hard links and same bytes at different canonical paths are not themselves the blocker: the declared identity intentionally includes the path, so those remain distinct deterministic identities. The blocker is temporal byte stability for one identity.

**repair-authority assessment**

This is a material specification requirement, not merely an implementation optimization. It does **not** require retaining complete host objects or creating a new evidence artifact. A future implementation may satisfy a normative same-object/stability invariant by an approved mechanism, but that invariant itself must exist at specification level before deterministic identity can be claimed.

---

### RR12-3-F04

**class:** `MATERIAL_BLOCKER`

**challenged claim**

P25/§12.2 define a closed local admissibility domain so outside-domain dependency targets fail deterministically.

**exact evidence**

§12.2.2 twice refers to "the permitted local subject domain" and P25/Tier-1 require outside-domain failure. The Revision-12 ruling also names "a dependency maps outside the permitted local subject domain" as a fail-closed case.

Neither the frozen Revision-12 spec nor the owner decision defines that domain's membership rule.

This is distinct from §12.2.4's **system exclusion** rule. The system rule is closed and says exactly `/usr/lib`, `/System/Library`, and descendants after canonicalization. It does not define the set of non-system local paths eligible to be dependency subjects.

**adversarial construction**

Given a resolved non-system Mach-O target at `/opt/vendor/lib/libX.dylib`, implementation X treats "permitted local subject domain" as every local regular readable non-system Mach-O path. Implementation Y restricts it to versioned Homebrew/Python installation subjects rooted under a narrower set. Both obey the exact system-domain rule, but X admits the dependency and Y fails the generation as outside-domain.

**consequence**

Identical seed and edge resolution can produce PASS vs ineligible depending on an undefined domain predicate. P25 therefore cannot mechanically establish "outside-domain target fails" until the domain itself is closed.

**repair-authority assessment**

This is a material specification gap within Option A. If an already-governing repository authority contains an exact reusable local-subject domain, Revision 12 may bind to it explicitly. If no such authority exists, defining a new domain is a design-authority act because it controls what host objects can receive read entitlement authority. No implementation may invent it.

---

## 5. Targets with no finding

### 5.1 System-domain exclusion — closed

Revision 12 performs canonical target resolution before §12.2.4 classification and excludes exactly `/usr/lib`, `/System/Library`, and descendants on path-component boundaries.

That yields deterministic behavior for the requested adversaries:

- a non-system spelling/symlink whose canonical target is inside one of the two domains is excluded;
- a system-looking spelling whose canonical target is actually outside those domains is not excluded by spelling alone;
- `/Library/Apple/...` is not silently added to the system set;
- no host prefix, package manager, mount point or producer field can add a third system domain;
- traversal does not recurse through excluded system nodes.

Whether Apple also owns other paths is irrelevant to this review: Revision 12's exact rule is deterministic and compatible with the Revision-12 ruling.

`SYSTEM_EXCLUSION_CLOSED = YES`.

### 5.2 Empty optional/dlopen registry — justified by retained authority/evidence

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []` survives adversarial review.

Independent repository checks found:

1. historical `scripts/stage-b-discover-host.py` explicitly appended the newest host `/opt/homebrew/Cellar/<formula>/*/lib` match for `mpg123` and `zstd`, with a comment that FFmpeg optional codecs *can* dlopen Homebrew libraries outside its direct `otool` closure;
2. commit `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3` introduced both the generic tool-dependency entitlement-root mechanism and the `mpg123`/`zstd` glob special cases before a successful signed synthetic run;
3. the focused test introduced in that commit verifies only that a supplied generic `tool_dependency_roots` entry reaches rendered entitlements; it does not prove either package is required;
4. the retained signed-continuation ledger/report record that tool-dependency roots were added, the signed synthetic run exited 0, FFmpeg/ffprobe 9.0.1 were observed, and FFmpeg dependency reads were allowed; they do not identify `mpg123` or `zstd` as a required load, do not retain a component-removal failure, and do not retain a component-addition success comparison;
5. the complete tracked signed-continuation lane/ledger/report set contains no component-specific `mpg123`, `zstd`, concrete Cellar-path, or `tool_dependency_roots` evidence establishing individual necessity.

Therefore the historical success establishes compatibility with the **aggregate widened root set**, not necessity of either special-case package. Carrying either package forward merely because an old discovery script added it would recreate host-discovery behavior as entitlement authority.

This conclusion does **not** claim that either package is unnecessary. If a package is reachable through the ordinary closed Mach-O graph it needs no optional registration; if future evidence establishes a required dlopen-only dependency, the current empty registry supplies no authority to grant it and the current generation cannot lawfully add it. A non-empty production registry requires the design-authority revision already stated by Revision 12.

The design also does not claim that static Mach-O commands enumerate arbitrary runtime `dlopen()` strings; the closed optional registry is explicitly the separate authority mechanism for that class. Option C/runtime tracing remains rejected.

`OPTIONAL_REGISTRY_EMPTY_JUSTIFIED = YES`.  
`DLOPEN_POLICY_CLOSED = YES`.

### 5.3 Global de-duplication and family assignment — closed as a rule

Once a canonical dependency identity has lawfully entered the graph, §12.2.6 is single-valued:

1. if its exact canonical target is inside the exact governed Python runtime installation/root on a path-component boundary, it is Python-family;
2. otherwise, if reachable from an admitted tool seed, it is tool-family;
3. unresolved conflicting classification fails;
4. neither classification makes the dependency ineligible.

A shared dylib reachable from both Python and FFmpeg is therefore Python-family only when it is actually inside the exact Python runtime root; otherwise tool reachability governs. A Python runtime nested under a broader Homebrew prefix does not defeat the narrower Python-root precedence. One canonical identity reached from several seeds is globally emitted once.

Same bytes at two distinct canonical paths are intentionally two distinct `MACHO_SOURCE_ID_V1` values because the path is part of identity; this is deterministic, not traversal-order de-duplication failure.

`GLOBAL_DEDUP_FAMILY_ASSIGNMENT_CLOSED = YES`.

### 5.4 Canonical ordering and S1 projection — closed as an ordering/projection rule

After lawful graph membership/family assignment, Revision 12 fixes:

- UTF-8 bytewise ascending comparison over the canonical source-identity comparison string;
- zero-based unsigned base-10 family indices;
- fixed generation-root materialization roles;
- S1 retention of generation-root canonical role paths only;
- no raw host path, source digest, raw graph output or discovery fingerprint in S1;
- no producer dependency cardinality/order/reordering/duplicate authority.

Discovery order, duplicate edge discovery and producer-proposed 1,000-entry inventories therefore cannot change ordering **once graph membership is validly derived**. Findings F01-F04 concern upstream graph derivation and do not independently falsify the ordering operator.

### 5.5 Expected-policy independence — closed in the narrow required sense

§10.3 reconstructs expected entitlement policy from exact verifier-produced S1 and explicitly excludes S2, S8, bundle truth, post-build observations and producer discovery truth as expected-policy authorities.

Thus `EXPECTED_POLICY_INDEPENDENT = YES` means independence from S2/S8/bundle truth. It does **not** cure the upstream seed/graph-derivation defects in AD-01/F01-F04.

### 5.6 Later audit and privacy — closed

Revision 12 correctly limits later audit to retained evidence:

- retained exact S1 can be re-read;
- retained exact S8 can be re-read;
- expected policy can be reconstructed from retained S1;
- the event-time P25 result/provenance can be checked as a historical result;
- later audit may **not** claim historical host-graph re-observation or use current host/`otool` state as historical proof.

Raw dependency graph bytes, raw host paths, raw `otool` output, Homebrew enumeration, discovery fingerprints and personal paths are not newly retained. Source-path/hash values used for canonical source identity are derivation-only. No new protected-media copy, dependency download, network egress, complete signed-app retention or host-object retention is authorized by the design.

`PRIVACY_MODEL_CLOSED = YES`.

### 5.7 Historical B1 — not a live gate

Revision 12 preserves the historical B1 digest only as historical evidence and explicitly removes it as a future Generation-B pass condition.

`HISTORICAL_B1_LIVE_GATE = NO`.

---

## 6. Owner-decision fidelity

Revision 12 does **not** drift into Option B, Option C, an open-ended host scan, or an explicitly producer-authored dependency list. Its direction remains recognizably Option A.

However fidelity is not merely token-level architecture naming. The owner's A decision required a **closed set of verifier-governed seed subjects** and a **closed deterministic Mach-O dependency algorithm**. AD-01 and F01-F04 leave those two closure properties materially incomplete.

Therefore:

`OWNER_DECISION_FIDELITY = NO`.

This is an incompleteness verdict, not a claim that Revision 12 selected a different architecture.

---

## 7. Target matrix

| Target | Result | Reason |
|---|---|---|
| A — seed subject authority | **NOT CLOSED** | resolution is defined; independent eligibility authorization is not |
| S3/S4 seed coherence | **NOT CLOSED as authority** | equality/coherence exists, but S3/S4 are producer-owned and exact mandatory S4 seed fields/authorizer are not closed |
| B — canonical source identity | **PARTIAL** | path+hash representation deterministic; event-time byte stability across operations is not |
| C — Mach-O edge algorithm | **NOT CLOSED** | exact dependency command classes/slice semantics absent; multi-context fixed point under-specified |
| D — system domain | **CLOSED** | exact canonical two-domain component-boundary rule |
| E — optional registry | **CLOSED / EMPTY JUSTIFIED** | no retained component-specific necessity evidence for mpg123/zstd |
| F — dlopen completeness policy | **CLOSED as authority policy** | no claim static closure captures arbitrary dlopen; unsupported optional grant requires design revision |
| G — family/global de-dup | **CLOSED** | exact precedence + fail-closed ambiguity |
| H — ordering/S1 | **CLOSED after lawful membership** | bytewise source-ID order, zero-based roles, privacy-minimal paths |
| I — source TOCTOU | **NOT CLOSED** | hash/parse/materialization not bound to one stable object |
| J — P25/P7 closure | **NOT CLOSED overall** | P25 depends on unresolved seed/graph/domain semantics; expected-policy separation itself is closed |
| K — later audit/privacy | **CLOSED** | no historical host rediscovery claim; raw source discovery unretained |
| L — owner-decision fidelity | **NOT CLOSED** | Option-A direction preserved but essential closure properties remain incomplete |

## 8. Finding register

| finding_id | class | terminal effect |
|---|---|---|
| `RR12-3-AD-01` | `NEEDS_ARCHITECTURE_DECISION` | seed authorization remains selectable unless a non-producer eligibility authority is designated |
| `RR12-3-F01` | `MATERIAL_BLOCKER` | exact Mach-O load-command and fat/universal slice edge universe is not normative |
| `RR12-3-F02` | `MATERIAL_BLOCKER` | multi-seed `@executable_path` context can be lost by identity-only visited semantics |
| `RR12-3-F03` | `MATERIAL_BLOCKER` | event-time path+hash identity is not bound to parse/materialization bytes |
| `RR12-3-F04` | `MATERIAL_BLOCKER` | "permitted local subject domain" is referenced but undefined |

`NONBLOCKING_FINDINGS = NONE`.

## 9. Terminal state represented by this memo

```text
LANE=RR12-3
ROLE=VERIFIER_SEED_MACHO_DEPENDENCY_CLOSURE
REVIEW_SUBJECT_SHA=c393595f07f07a3f56e2723cda1bce5c4c1a5b5d
REVIEW_SUBJECT_BLOB=2bb3813fbabbd2022d7cc174b276e608115af0e9
BASE_VERIFIED=YES
LANE_VERDICT=NEEDS_ARCHITECTURE_DECISION
MATERIAL_FINDINGS=RR12-3-F01,RR12-3-F02,RR12-3-F03,RR12-3-F04
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=RR12-3-AD-01
SEED_AUTHORITY_CLOSED=NO
S3_S4_COHERENCE_CLOSED=NO
MACHO_EDGE_UNIVERSE_CLOSED=NO
MACHO_FIXED_POINT_DETERMINISTIC=NO
SYSTEM_EXCLUSION_CLOSED=YES
OPTIONAL_REGISTRY_EMPTY_JUSTIFIED=YES
DLOPEN_POLICY_CLOSED=YES
GLOBAL_DEDUP_FAMILY_ASSIGNMENT_CLOSED=YES
SOURCE_TOCTOU_CLOSED=NO
EXPECTED_POLICY_INDEPENDENT=YES
OWNER_DECISION_FIDELITY=NO
PRIVACY_MODEL_CLOSED=YES
HISTORICAL_B1_LIVE_GATE=NO
RUNTIME_EVIDENCE_CLAIMED=NO
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
OTOOL_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
