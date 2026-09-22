# RR13-4 — Independent adversarial review: Mach-O context / same-byte closure

**Lane:** `RR13-4`  
**Role:** `MACHO_CONTEXT_SAME_BYTE_CLOSURE`  
**Review mode:** independent, adversarial, review-only  
**Review subject:** `7360cfb98c619eb21850405c3da613906a595c0a`  
**Frozen spec blob:** `5c9749a591640bdbb7fe5966b1724621a25f883c`  
**Frozen Revision-13 ruling blob:** `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`  
**Primary predecessor findings re-tested:** `RR12-3-F01`, `RR12-3-F02`, `RR12-3-F03`  
**A2R seed authority:** intentionally not reopened; assigned to RR13-3.

## 1. Scope and negative-execution record

This lane reviewed only the frozen Revision-13 subject named above. It did not implement or remediate
anything and did not mutate the specification, ruling, implementation plan, canonical main, Gate-0
controller, source code, tests, schemas, or runtime policy.

No `otool`, `file`, host dependency scan, Homebrew/pip operation, build, signing operation,
Generation B, live Stage B, provider/model call, dependency download, protected/archive-media operation,
or real-media operation was performed.

The only tracked write owned by this lane is this memo on
`review/gate0-rev13-r4-macho-closure-v1`.

External Apple header material was used only as static format-reference evidence for adversarial reasoning,
not as project authority and not as host/runtime evidence:

- Apple XNU Mach-O `loader.h`:
  <https://github.com/apple/darwin-xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h>
- Apple XNU `machine.h`:
  <https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/machine.h>

## 2. Base / frozen-subject verification

`BASE_VERIFIED = YES`.

The review branch was created from exactly
`7360cfb98c619eb21850405c3da613906a595c0a`.

At that commit:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob `5c9749a591640bdbb7fe5966b1724621a25f883c`;
- `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`
  resolves to blob `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`.

RR12-3 was independently read from its durable review commit rather than inferred from the Revision-13
author's closure claims.

## 3. Verdict

**LANE_VERDICT = BLOCKED.**

Revision 13 closes the principal RR12-3 defects concerning context propagation and same-byte
hash/parse/materialization. It also preserves the already accepted system exclusion, empty optional
registry, de-duplication/family/order and privacy/later-audit rules.

Two deterministic Mach-O parser-boundary defects remain:

1. `RR13-4-F01` — the phrase **unique applicable arm64 slice** does not normatively close CPU-subtype /
   fat-container structural applicability, so the same immutable bytes can be accepted, rejected, or
   classified as ambiguous by independent parsers while each plausibly follows the present prose.
2. `RR13-4-F02` — the five named dependency-bearing command classes are clear for those symbols, including
   their encoded `LC_REQ_DYLD` values, but the fail-closed rule for other/future dependency semantics
   depends on an undefined semantic oracle. Parser/header knowledge can therefore change whether an unknown
   command is ignored or causes failure.

These are specification-level material blockers inside the already selected Option-A dependency-closure
architecture. This lane found no need to reopen A2R seed authority and no separate architecture-choice
finding.

Consequently, two independent implementations given the same frozen seeds and same immutable bytes can
still produce different terminal outcomes (and, in one class, potentially different dependency treatment)
while plausibly claiming conformance. `SINGLE_VALUED_IMPLEMENTABILITY = NO`.

---

## 4. Findings

### RR13-4-F01

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 13 claims that every thin/fat Mach-O deterministically contributes exactly one governed native
arm64 slice or fails closed.

**exact evidence**

Frozen §12.2.2 states:

- supported execution architecture is exactly `arm64`;
- a thin object must contain the governed native arm64 architecture;
- a fat object contributes only the **unique applicable arm64 slice**;
- missing arm64, duplicate/ambiguous applicable arm64, malformed fat metadata, unsupported slice
  semantics, x86_64/Rosetta, and arm64e-only semantics without higher authority fail closed.

That is substantially stronger than Revision 12, but neither `applicable` nor `unsupported slice
semantics` is reduced to a closed CPU-type/subtype predicate or a closed fat-container validity predicate.

The public Apple machine header distinguishes at least `CPU_SUBTYPE_ARM64_ALL`,
`CPU_SUBTYPE_ARM64_V8`, and `CPU_SUBTYPE_ARM64E`, and also defines arm64e pointer-authentication
feature bits. The frozen Revision-13 text names arm64e-only explicitly but does not state how the other
subtypes, subtype feature bits, or an unknown subtype participate in applicability.

Similarly, `malformed fat metadata` is not decomposed into the structural properties relevant to this
review's adversaries. In particular, the text does not state whether two individually in-bounds slices
whose declared byte ranges overlap are always malformed, or whether validity is only required for the
selected arm64 slice.

**adversarial construction**

Use identical immutable fat bytes with:

- one `CPU_TYPE_ARM64 / CPU_SUBTYPE_ARM64_ALL` slice;
- one `CPU_TYPE_ARM64 / CPU_SUBTYPE_ARM64_V8` slice; and
- no x86_64 relevance.

Implementation X treats both as applicable arm64 slices and fails the file as duplicate/ambiguous.
Implementation Y applies a platform/subtype preference rule and selects one. The frozen spec supplies no
closed predicate that proves which interpretation of `applicable` is conforming.

A second construction uses one valid arm64 slice and one unrelated slice whose fat-table byte range
overlaps it without making the selected slice itself unreadable. A strict container parser can classify the
fat metadata as malformed and fail; a parser that validates only bounds/structure needed for the selected
slice can parse the same arm64 bytes. Revision 13 does not define the overlap property.

A third construction uses `CPU_TYPE_ARM64` with an unenumerated subtype. One implementation can classify
it as an arm64 slice based on CPU type; another can classify it as unsupported slice semantics and fail.

**consequence**

For the same immutable source bytes, parser/library choice can alter PASS-versus-fail and which arm64 slice
is considered the governed slice. Because the slice determines the load-command edge set, the native-slice
boundary is not yet a parser-independent single-valued function.

Ordinary cases are closed by the present text: x86_64-only fails; arm64e-only fails; an arm64+x86_64
universal with one unambiguous ordinary arm64 slice excludes x86_64; duplicate applicable arm64 slices
fail; a truncated selected slice that cannot be parsed cannot lawfully contribute commands. The finding is
the remaining applicability/structural-validity boundary, not a reopening of those cases.

**repair-authority assessment**

This is a successor-specification closure defect inside the already selected Option-A architecture. It
does not require choosing Option B/C, runtime tracing, host scanning, or reopening A2R. No implementation
may privately choose the missing applicability/validity semantics.

---

### RR13-4-F02

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 13 claims an exact, future-safe, parser-independent Mach-O dependency-edge command universe.

**exact evidence**

Frozen §12.2.2 names exactly five dependency-bearing classes:

- `LC_LOAD_DYLIB`;
- `LC_LOAD_WEAK_DYLIB`;
- `LC_REEXPORT_DYLIB`;
- `LC_LOAD_UPWARD_DYLIB`;
- `LC_LAZY_LOAD_DYLIB`.

It also names three explicit non-edges: `LC_ID_DYLIB`, `LC_RPATH`, and
`LC_LOAD_DYLINKER`.

For those named symbols, the symbolic rule is sufficiently clear to avoid the simple high-bit mistake:
Apple's public header defines `LC_REQ_DYLD = 0x80000000` and encodes several of the named symbols by
OR-ing that bit into the command value. A conforming implementation must match the complete symbolic
constant/value; stripping or ignoring the high bit and then treating the numeric base as a different
command would not implement the named class.

The remaining fail-closed sentence, however, says that a future/unrecognized command class that
**semantically introduces a non-system library dependency** fails closed. The frozen design does not
provide a parser-independent way to determine that semantic property for a command that the implementation
does not recognize.

This is not merely hypothetical format vocabulary. Apple's public `loader.h` also contains historical
commands outside the five-class set, including `LC_LOADFVMLIB`, described there as loading a specified
fixed-VM shared library (the facility is obsolete). The existence of known load-like historical semantics
shows why a rule based only on a parser's current concept of the five modern dylib classes versus
“unknown future dependency-bearing” is not itself a closed classifier.

Apple's same header states a separate general rule for `LC_REQ_DYLD`: an unknown command carrying that
bit is required to be understood by dyld for correct execution, whereas unknown commands without it may be
ignored. Revision 13 does not normatively map that distinction into its fail-closed static parser boundary.

**adversarial construction**

Give two implementations the same selected arm64 slice containing an otherwise well-formed command value
unknown to one parser version but known to another newer parser version.

- Parser A knows the command and knows that it introduces a non-system library dependency, so it applies
  Revision 13's future-command sentence and fails closed.
- Parser B exposes only an unknown numeric command. It cannot evaluate the predicate “semantically
  introduces a non-system library dependency” from the frozen specification. If it ignores the unknown
  command because it is not one of the exact five named edge classes, it can continue.

Both behaviors are plausible readings of the current text because the semantic test is exactly the
information absent from the older parser.

A related case is an unknown command carrying `LC_REQ_DYLD`: the header-level high bit provides a
machine-readable “required for execution” signal, but Revision 13 does not say whether that alone is
fail-closed, so implementations cannot derive one result solely from the frozen spec.

**consequence**

The future/unsupported command boundary is dependent on implementation/header knowledge. Therefore the
claim that unknown future dependency-bearing semantics always fail mechanically is not established, and
the edge universe is not fully single-valued across independent conforming implementations.

This finding does **not** dispute the disposition of the five listed dependency commands or the three
listed non-edges. It also does not require runtime tracing. It identifies the remaining unsupported-command
classification boundary.

**repair-authority assessment**

This is a material successor-specification closure requirement within Option A. It does not require a new
top-level architecture choice unless a future authority elects to widen the supported Mach-O semantic
scope. An implementation cannot supply its own semantic-oracle policy.

---

## 5. Predecessor finding re-test

### 5.1 RR12-3-F01 — not fully closed

Revision 13 repaired the principal omission by naming the native arm64 slice rule, all five intended modern
dylib edge classes, the explicit non-edge classes, and a fail-closed unsupported-command sentence.

The remaining defects are narrower but still load-bearing:

- `RR13-4-F01`: `applicable arm64` / fat structural-validity semantics are not fully closed;
- `RR13-4-F02`: unsupported/future command dependency semantics still depend on parser knowledge.

Therefore the predecessor finding is materially reduced but not closed.

### 5.2 RR12-3-F02 — closed

Revision 13 removes the identity-only visited-set ambiguity.

The exact expansion state is
`(canonical_source_identity, originating_governed_executable_context)`. The originating context is the
canonical governed seed executable from which the state is reachable; every reachable state must be
evaluated; a source-only visited set is explicitly insufficient.

The same dependency object reached from FFmpeg and FFprobe is therefore evaluated twice at state level when
the originating contexts differ. If an `@executable_path` edge resolves identically, the target can be
globally de-duplicated only after agreement. If it resolves differently, Generation B fails closed.
First-reach traversal order cannot suppress the second context.

A dependency first reached through another dependency inherits the root governed executable context carried
by the state; the intermediate loader does not become a new executable context.

`EXECUTABLE_PATH_CONTEXT_CLOSED = YES`.

### 5.3 RR12-3-F03 — closed at design level

Revision 13 requires one verifier-owned transient immutable byte image per admitted source and requires
SHA-256 identity, fat/slice parsing, load-command extraction, and materialization to consume that exact
image. A later host read is forbidden as a substitute.

This is sufficient for the RR12-3 temporal mismatch attack:

- mutation after acquisition cannot change hash/parse/materialization;
- truncation/extension or hard-link mutation during acquisition changes only the byte sequence captured by
  the single read; the captured sequence itself becomes the exact image that is hashed, parsed and
  materialized;
- if that captured sequence is malformed, parsing fails rather than switching to another host state;
- source mutation after the image exists is irrelevant to the materialized bytes;
- materialization from the original host path after hashing would violate the explicit same-image rule.

A stable host inode across the entire acquisition is not required for the property Revision 13 claims. The
governed subject is the exact captured byte image coupled to its canonical event-time path, not a claim that
the host file remained unchanged before and after acquisition.

Mode bits, xattrs, resource forks and sparse-file physical layout are not identified by Revision 13 as
dependency-membership inputs. For this static Mach-O dependency identity, no evidence found in the frozen
subject makes those metadata fields security-significant to the dependency graph. Their omission therefore
does not falsify same-byte dependency identity.

`SOURCE_TOCTOU_CLOSED = YES`.  
`SAME_BYTE_MATERIALIZATION_CLOSED = YES`.

---

## 6. Target-by-target adversarial results

### A — thin / fat slice semantics

- ordinary arm64 thin: deterministic under the intended architecture rule;
- x86_64 thin: fails because no governed arm64 slice;
- arm64e-only thin: explicitly fails absent separate higher authority;
- ordinary arm64+x86_64 universal: x86_64 does not contribute edges;
- duplicate applicable arm64 slices: explicitly fail;
- malformed/truncated selected slice: cannot lawfully yield commands and fails;
- overlapping fat ranges and subtype/applicability variants: **not fully closed**, finding
  `RR13-4-F01`.

`NATIVE_SLICE_CLOSED = NO`.

### B — exact load-command edge universe

The five named symbolic dependency classes and three named non-edges are unambiguous as named classes.
Their `LC_REQ_DYLD`-encoded constants remain those symbols; a numeric parser may not erase the high bit
and claim it matched a different symbolic command.

The future/unsupported-command classifier is not mechanical because “semantically introduces a
non-system library dependency” requires semantic knowledge the unrecognized-command case lacks. Finding
`RR13-4-F02`.

`MACHO_EDGE_UNIVERSE_CLOSED = NO`.

### C — `@loader_path`

The current object's canonical source identity carries the canonical absolute event-time path. The frozen
rule anchors `@loader_path` to that current object's canonical loader context, not to the producer's
symlink spelling or the originating seed's directory.

Consequences:

- a symlinked loader is canonicalized before identity and loader-context use;
- the same object reached from several seeds has the same loader context;
- a nested dylib uses its own canonical loader context;
- `..` components are resolved through canonical target resolution;
- a result that leaves Domain P/H and is not system-classified fails domain admission.

No edge union from another architecture or another loader spelling is authorized.

`LOADER_PATH_CLOSED = YES`.

### D — `@executable_path`

The originating governed executable context is carried from the root seed through every transitive state.
All lawful contexts are evaluated before global identity de-duplication.

For a shared dylib reachable from FFmpeg and FFprobe:

- identical canonical resolutions agree and may de-duplicate globally;
- different canonical resolutions fail closed;
- traversal order cannot choose one and suppress the other.

`EXECUTABLE_PATH_CONTEXT_CLOSED = YES`.

### E — `@rpath`

The static rule is single-valued even though it is deliberately a bounded static rule rather than runtime
tracing:

- use only the current governed object's ordered `LC_RPATH` metadata under the carried originating
  executable context;
- tokens inside RPATH use the same loader/executable rules;
- environment, CWD, `DYLD_*`, arbitrary prefixes and host-wide search do not extend resolution;
- zero existing canonical targets is unresolved;
- multiple syntactic candidates collapsing to one identity count as one;
- more than one distinct existing canonical target is ambiguous and fails.

Therefore this specification does not leave “first match versus all candidates” to implementation choice:
the all-candidate uniqueness rule controls. One missing plus one existing candidate resolves to the one
existing identity; two existing distinct identities fail. Duplicate candidates resolving to the same
identity collapse.

`RPATH_SEMANTICS_CLOSED = YES`.

### F — fixed point / cycles

Given a closed slice/edge parser, the state-transition algorithm itself is deterministic:

- A→B→A terminates because already-evaluated state pairs do not create new state;
- a self-edge likewise adds no new state after its state has been evaluated;
- diamonds may discover one identity through multiple paths but global emission occurs once after context
  agreement;
- duplicate install-name references cannot duplicate the final canonical identity;
- a source reached under multiple executable contexts creates the corresponding multiple state pairs;
- traversal permutation changes discovery order, not the final state set or canonical ordering.

This local result does not cure findings F01/F02 upstream of the state transition.

`FIXED_POINT_DETERMINISTIC = YES`.

### G — same-byte TOCTOU closure

Closed for the dependency-identity property as specified. The exact single captured image is the common
input to digest, selected-slice parse, load-command parse and materialization. No later host read is
permitted.

A concurrent mutation during the read may influence which bytes are captured, but cannot produce the
RR12-3 mismatch in which identity names bytes A while graph/materialization use bytes B; all governed
operations use the captured sequence itself.

No raw host byte retention is required after lawful materialization.

`SOURCE_TOCTOU_CLOSED = YES`.

### H — materialization

Copying from the original host path after hashing, reconstructing from that path later, or accepting a
source replacement before copy would contradict the explicit same-transient-image materialization rule.

`SAME_BYTE_MATERIALIZATION_CLOSED = YES`.

### I — system exclusion

Classification occurs after canonical target resolution and is exactly:

- `/usr/lib` and descendants on a path-component boundary;
- `/System/Library` and descendants on a path-component boundary.

A spelling outside those domains whose symlink resolves inside is excluded as system. A system-looking
spelling whose canonical target resolves outside is not excluded by spelling. No third domain, host scan or
package-manager enumeration is authorized.

`SYSTEM_EXCLUSION_CLOSED = YES`.

### J — optional / dlopen

The production registry is exactly:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

Historical `mpg123`/`zstd` handling grants no seed. No runtime/config insertion, “latest Cellar” glob,
loader trace or host discovery can add one. Static Mach-O closure does not claim to discover arbitrary
`dlopen()` strings. A required unmodelled optional/dlopen-only component makes the generation ineligible
until a separate owner-approved design revision exists.

This preserves RR12-3's evidence-based empty-registry conclusion without converting lack of retained
necessity evidence into a claim that those components can never be required.

`OPTIONAL_REGISTRY_EMPTY_JUSTIFIED = YES`.

### K — global de-dup / family / order

One canonical source identity is emitted at most once globally.

Family rule is deterministic:

1. exact verified Domain-P membership → Python family;
2. otherwise lawful frozen-tool/approved-tool reachability → tool family;
3. otherwise fail.

If both reachability classes exist, Python precedence applies only for actual Domain-P membership.
Unresolvable family classification fails; traversal order does not choose.

Each family is ordered by UTF-8 bytewise ascending canonical-source-identity comparison string and receives
zero-based unsigned base-10 indices.

Same bytes at two different canonical paths are intentionally different subjects because
`MACHO_SOURCE_ID_V1` includes canonical path plus byte digest. That is consistent with the frozen identity
model and is not a de-duplication race.

`GLOBAL_DEDUP_FAMILY_ORDER_CLOSED = YES`.

### L — privacy / later audit

The frozen contract does not durably retain host source paths, transient dylib bytes, raw graph bytes,
raw `otool` output, personal paths, Cellar enumeration, or the complete signed application. S1 contains
canonical generation-root role paths, not host source locations.

Later audit may re-evaluate retained exact S1/S8 and already-authorized provenance/result objects. It may
not claim historical host-graph rediscovery or use current host state as historical observation.

`PRIVACY_MODEL_CLOSED = YES`.

### M — single-valued implementability

**NO.**

The context-sensitive graph state, resolution operators, same-byte pipeline, domain admission,
de-duplication, family assignment and ordering are single-valued after their input edge set exists.

But `RR13-4-F01` and `RR13-4-F02` leave the parser-to-edge boundary non-single-valued for the same
immutable source bytes. Therefore the whole dependency inventory function is not yet single-valued.

---

## 7. Finding register

| finding_id | class | challenged surface | terminal effect |
|---|---|---|---|
| `RR13-4-F01` | `MATERIAL_BLOCKER` | native arm64 slice applicability / fat structural validity | same bytes can produce parser-dependent PASS/fail or selected-slice classification |
| `RR13-4-F02` | `MATERIAL_BLOCKER` | unsupported/future Mach-O load-command semantics | fail-closed behavior depends on parser/header semantic knowledge |

`NONBLOCKING_FINDINGS = NONE`.  
`ARCHITECTURE_DECISION_FINDINGS = NONE`.

## 8. Terminal state represented by this memo

This memo deliberately does not contain its own Git commit/blob identity; those are forward-only
properties of the commit that first contains it and are returned by the reviewer after commit
verification.

```text
LANE=RR13-4
ROLE=MACHO_CONTEXT_SAME_BYTE_CLOSURE
REVIEW_SUBJECT_SHA=7360cfb98c619eb21850405c3da613906a595c0a
REVIEW_SUBJECT_BLOB=5c9749a591640bdbb7fe5966b1724621a25f883c
BRANCH=review/gate0-rev13-r4-macho-closure-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=RR13-4-F01,RR13-4-F02
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
NATIVE_SLICE_CLOSED=NO
MACHO_EDGE_UNIVERSE_CLOSED=NO
LOADER_PATH_CLOSED=YES
EXECUTABLE_PATH_CONTEXT_CLOSED=YES
RPATH_SEMANTICS_CLOSED=YES
FIXED_POINT_DETERMINISTIC=YES
SOURCE_TOCTOU_CLOSED=YES
SAME_BYTE_MATERIALIZATION_CLOSED=YES
SYSTEM_EXCLUSION_CLOSED=YES
OPTIONAL_REGISTRY_EMPTY_JUSTIFIED=YES
GLOBAL_DEDUP_FAMILY_ORDER_CLOSED=YES
PRIVACY_MODEL_CLOSED=YES
SINGLE_VALUED_IMPLEMENTABILITY=NO
RUNTIME_EVIDENCE_CLAIMED=NO
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
OTOOL_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
