# RR14-3 — Independent adversarial review: Mach-O numeric/parser closure

**Lane:** `RR14-3`  
**Role:** `MACHO_NUMERIC_PARSER_CLOSURE`  
**Review mode:** independent, adversarial, review-only  
**Review subject:** `0d7e093d3651ed6d8ea1ac241291c5e964792d35`  
**Frozen spec blob:** `71f20ebc9a20992396cd508d1ae555d991096b55`  
**Frozen Revision-14 ruling blob:** `1d7ec387334edd8878aef887d75233bb7456586e`  
**Primary predecessor findings re-tested:** `RR13-4-F01`, `RR13-4-F02`

## 1. Scope and negative-execution record

This lane reviewed only the frozen Revision-14 subject above. It did not implement or remediate anything and did not mutate the specification, ruling, implementation plan, canonical `main`, Gate-0 controller, source code, tests, schemas or runtime policy.

No `otool`, host `file` execution, host scan, Homebrew/pip operation, profile-freeze measurement, build, signing operation, Generation B, live Stage B, provider/model activity, dependency download or protected/archive-media processing occurred.

Repository reads and the single authorized review-memo write were performed through GitHub repository APIs only.

## 2. Base verification

The frozen subject commit resolved exactly as:

`0d7e093d3651ed6d8ea1ac241291c5e964792d35`

At that commit:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolved to blob `71f20ebc9a20992396cd508d1ae555d991096b55`;
- `docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md`
  resolved to blob `1d7ec387334edd8878aef887d75233bb7456586e`.

The predecessor RR13-4 memo was independently re-read from pinned blob
`d805632fe981519819add28072a16275500fd1d5`. It records two material blockers:
`RR13-4-F01` for native arm64 slice/fat structural applicability and `RR13-4-F02` for parser-dependent unsupported/future load-command semantics.

## 3. Verdict

**LANE_VERDICT = BLOCKED.**

Revision 14 materially closes the two predecessor defects it explicitly targeted:

1. container magic/endianness and ARM64 subtype selection are now mechanically enumerated; and
2. load-command classification is now an exact project-owned numeric uint32 table with default reject, including explicit prohibition on stripping `LC_REQ_DYLD`.

Those repairs are real. The numeric table is mechanically single-valued: 54 rows, 54 unique numeric values, 5 `DEPENDENCY_EDGE`, 38 `SUPPORTED_NONEDGE`, and 11 `REJECT_UNSUPPORTED`.

However, two parser-independent structural defects remain:

1. `RR14-3-F01` — FAT structural validity is still not completely single-valued for identical bytes.
2. `RR14-3-F02` — supported load-command structural validity is still not completely single-valued beyond the generic command envelope and seven explicitly string-consuming classes.

Therefore two independent implementations following Revision 14 can still produce different PASS/fail outcomes, and in the `LC_LOAD_DYLIB` construction can differ on whether a dependency edge is accepted from the same immutable bytes.

`SINGLE_VALUED_IMPLEMENTABILITY = NO`.

---

## 4. Target A — container encoding policy

**Result: CLOSED.**

Frozen §12.2.2, lines 1338–1358, makes the first four immutable bytes authoritative and assigns exactly one V1 disposition to the eight listed encodings:

- `cf fa ed fe` — thin 64-bit little-endian — `SUPPORTED`;
- `fe ed fa cf` — thin 64-bit swapped/big-endian — `REJECT_UNSUPPORTED`;
- `ce fa ed fe` — thin 32-bit little-endian — `REJECT_UNSUPPORTED`;
- `fe ed fa ce` — thin 32-bit swapped/big-endian — `REJECT_UNSUPPORTED`;
- `ca fe ba be` — `FAT_MAGIC` fat32 big-endian — `SUPPORTED`;
- `be ba fe ca` — `FAT_CIGAM` — `REJECT_UNSUPPORTED`;
- `ca fe ba bf` — `FAT_MAGIC_64` fat64 big-endian — `SUPPORTED`;
- `bf ba fe ca` — `FAT_CIGAM_64` — `REJECT_UNSUPPORTED`.

Any unlisted four-byte encoding is expressly `REJECT_UNSUPPORTED`. A supported thin image must contain the complete 64-bit header and declared load-command region; supported FAT containers must contain the complete declared table/ranges. Thus a recognized magic followed by a truncated required header fails deterministically.

No parser/library architecture-preference rule is permitted to widen this table.

`CONTAINER_ENCODING_POLICY_CLOSED = YES`.

---

## 5. Target B — FAT table structural validity

**Result: NOT CLOSED. Finding `RR14-3-F01`.**

Revision 14 closes several important cases. Frozen §12.2.2 lines 1364–1371 requires full architecture-table fit, checked arithmetic, per-entry fit, checked `offset + size`, in-file ranges, no overlap between any two **non-empty** slice ranges, alignment exponent in `0..63`, offset alignment, and zero FAT64 reserved fields. Lines 1373–1383 then require exactly one supported arm64 slice and prohibit parser preference.

These rules deterministically reject:

- truncated architecture entries;
- declared slice ranges outside the immutable file;
- non-empty slice-to-slice overlap;
- alignment exponent outside `0..63`;
- offset violating `2^align`;
- more than one supported arm64 slice;
- zero supported arm64 slices;
- fat-entry CPU type/subtype disagreement with the selected thin header.

But the structural predicate remains incomplete in four linked ways:

1. no normative rule says a declared slice range must be disjoint from the FAT header and architecture table;
2. no normative rule says every declared slice must have `size > 0`;
3. “unrelated architecture slices are structurally validated” is not reduced to a closed payload-validity rule, while only the selected arm64 slice is expressly required to be a supported thin Mach-O image;
4. “checked unsigned arithmetic” does not specify the arithmetic domain/width whose overflow is normative.

These omissions make the same FAT bytes capable of different conforming outcomes.

### RR14-3-F01

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 14 claims `MACHO_CONTAINER_SLICE_POLICY_V1` is self-contained, closed and sufficient to make FAT acceptance/rejection parser-independent.

**exact evidence**

Frozen §12.2.2 lines 1364–1371 enumerates table/range/alignment rules but prohibits overlap only between two **non-empty declared slice byte ranges**. It does not prohibit a declared slice from overlapping FAT metadata, does not require positive slice size, and does not define a fixed arithmetic width.

Frozen lines 1370–1374 say unrelated slices are “structurally validated” but expressly require inner supported-thin parsing only for the **selected** fat slice. No closed rule says whether an unrelated slice's payload must itself parse as a valid Mach-O object.

The Revision-14 adversarial matrix covers table truncation, arithmetic overflow, slice overflow/out-of-bounds, slice-to-slice overlap and alignment, but contains no explicit row for zero-size unrelated slices, FAT-metadata/slice overlap, or malformed unrelated-slice payload.

**adversarial construction**

Construction A: build a `FAT_MAGIC` container with one fully valid supported arm64 slice after the FAT table and one unrelated non-arm64 entry whose declared in-bounds aligned range lies wholly inside the FAT header/table and does not overlap the arm64 slice. The explicit range, pairwise slice-overlap and alignment rules can all pass. A minimal V1 parser can accept because no metadata-disjointness rule exists; a stricter FAT parser can reject the same bytes as structurally malformed.

Construction B: add an unrelated non-arm64 entry with `size = 0` and an otherwise in-bounds/aligned offset. The policy expressly scopes its overlap rule to **non-empty** ranges and supplies no positive-size requirement. A parser treating empty slices as legal outer metadata can continue; a parser treating every declared architecture as requiring a non-empty object can fail.

Construction C: add an unrelated, in-bounds, non-overlapping, aligned slice whose payload is not a valid Mach-O image. A parser reading “structurally validated” as outer FAT-entry/range validation can accept because only the selected arm64 slice is required to parse as supported thin Mach-O; a full-container parser can reject the unrelated malformed payload.

Construction D: choose a sufficiently large `nfat_arch`/table-size case for which an implementation using a narrower checked unsigned intermediate reports overflow while one using a wider checked unsigned intermediate can represent the arithmetic. Revision 14 says overflow must fail but does not specify the width/domain that defines overflow.

**consequence**

The same immutable FAT bytes can yield PASS versus fail before edge extraction. This prevents `FAT_STRUCTURAL_VALIDITY_CLOSED` and prevents overall single-valued implementability even though the magic and ARM64-subtype policies themselves are now closed.

**repair-authority assessment**

This is a successor-specification closure defect inside the already selected Option-A static dependency architecture. It does not require runtime tracing, host scanning, provider activity or a new top-level architecture choice. An implementation must not privately choose the missing structural semantics.

`FAT_STRUCTURAL_VALIDITY_CLOSED = NO`.

---

## 6. Target C — ARM64 subtype policy

**Result: CLOSED.**

Frozen §12.2.2 lines 1375–1383 requires raw 32-bit `CPU_TYPE_ARM64` subtype to be exactly:

- `CPU_SUBTYPE_ARM64_ALL = 0`; or
- `CPU_SUBTYPE_ARM64_V8 = 1`.

Raw value `2` / ARM64E, all feature-bit variants and unknown values fail. Because comparison is against the raw 32-bit value, signed/unsigned presentation cannot turn another bit pattern into 0 or 1.

Exactly one supported arm64 slice is required. Therefore:

- ALL only — eligible if all remaining structure is valid;
- V8 only — eligible if all remaining structure is valid;
- ALL + V8 — fail, no preference;
- ALL/V8 + ARM64E — ARM64E is not an approved subtype and the input fails rather than serving as a selectable alternative;
- x86_64 only — fail because zero supported arm64 slices exist.

Apple XNU's public `osfmk/mach/machine.h` was used only as an independent corroborative check: it defines ARM64 ALL=0, V8=1 and ARM64E=2 and defines subtype feature-bit masks. Project policy remains the frozen specification.

`ARM64_SUBTYPE_POLICY_CLOSED = YES`.

---

## 7. Target D — numeric load-command table

**Result: CLOSED.**

The frozen `TABLE-MACHO-LOAD-COMMAND-POLICY` contains 54 rows with 54 unique exact uint32 values and no conflicting duplicate value.

Requested values and dispositions are:

| Command | Exact uint32 | V1 disposition |
|---|---:|---|
| `LC_LOAD_DYLIB` | `0x0000000c` | `DEPENDENCY_EDGE` |
| `LC_LOAD_WEAK_DYLIB` | `0x80000018` | `DEPENDENCY_EDGE` |
| `LC_REEXPORT_DYLIB` | `0x8000001f` | `DEPENDENCY_EDGE` |
| `LC_LAZY_LOAD_DYLIB` | `0x00000020` | `DEPENDENCY_EDGE` |
| `LC_LOAD_UPWARD_DYLIB` | `0x80000023` | `DEPENDENCY_EDGE` |
| `LC_ID_DYLIB` | `0x0000000d` | `SUPPORTED_NONEDGE` |
| `LC_RPATH` | `0x8000001c` | `SUPPORTED_NONEDGE` |
| `LC_LOAD_DYLINKER` | `0x0000000e` | `SUPPORTED_NONEDGE` |
| `LC_LOADFVMLIB` | `0x00000006` | `REJECT_UNSUPPORTED` |
| `LC_DYLD_ENVIRONMENT` | `0x00000027` | `REJECT_UNSUPPORTED` |
| `LC_FILESET_ENTRY` | `0x80000035` | `REJECT_UNSUPPORTED` |

These values were independently corroborated against Apple XNU's public `EXTERNAL_HEADERS/mach-o/loader.h`; that header is explanatory only and does not widen project policy.

Frozen lines 1394–1398 make exact uint32 value authoritative, prohibit stripping `LC_REQ_DYLD`, and default every absent numeric value to `REJECT_UNSUPPORTED`. Thus:

- high-bit stripping — prohibited;
- low-bit-only comparison — prohibited;
- unknown high-bit command — reject;
- unknown low-bit command — reject;
- newer symbolic name absent from V1 table — reject;
- conflicting duplicate numeric classification — not present in the frozen table.

This closes predecessor `RR13-4-F02` as a **numeric classification** finding.

`LOAD_COMMAND_NUMERIC_POLICY_CLOSED = YES`.

---

## 8. Target E — command structural validity

**Result: NOT CLOSED. Finding `RR14-3-F02`.**

Frozen §12.2.2 lines 1385–1392 imposes a generic envelope:

- complete load-command region fits;
- every command has at least an 8-byte header;
- `cmdsize` is non-zero, multiple of 8 and contained in the declared region;
- the walk consumes exactly `ncmds` and `sizeofcmds`;
- seven named string-consuming command classes have an in-command string offset and a NUL terminator before `cmdsize`.

That is materially stronger than Revision 13, but it does not normatively define command-specific minimum sizes or payload validity for the 43 accepted command values (5 edges + 38 supported nonedges). The specification contains no command-specific structure table, no minimum fixed size per accepted command, no rule for required fixed fields of accepted nonedges, and no general rule that padding bytes or command-specific trailing arrays/ranges must be structurally valid.

### RR14-3-F02

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 14 claims the static Mach-O command parser boundary is sufficiently closed that identical selected-slice bytes cannot be accepted by one conforming implementation and rejected by another.

**exact evidence**

Frozen lines 1385–1392 define only the generic 8-byte/`cmdsize`/region/exact-consumption envelope and string-offset/NUL checks for:

- `LC_LOAD_DYLIB`;
- `LC_LOAD_WEAK_DYLIB`;
- `LC_REEXPORT_DYLIB`;
- `LC_LOAD_UPWARD_DYLIB`;
- `LC_LAZY_LOAD_DYLIB`;
- `LC_RPATH`;
- `LC_LOAD_DYLINKER`.

The numeric table then marks 43 values as accepted (`DEPENDENCY_EDGE` or `SUPPORTED_NONEDGE`) without a closed command-specific structural grammar.

In particular, `LC_ID_DYLIB` is accepted as a nonedge but is not in the seven-command string-validation list. Other accepted commands such as `LC_SEGMENT_64`, `LC_SYMTAB`, `LC_UUID`, `LC_DYSYMTAB`, `LC_MAIN`, `LC_BUILD_VERSION` and others have no frozen per-class minimum/payload constraints.

Apple XNU's public `loader.h` was used only as corroborating format evidence: it states that each load command has a command-specific structure and that `cmdsize` covers that structure plus trailing data; it defines concrete structures such as `dylib_command`, `segment_command_64` and `symtab_command`. Revision 14 does not import those structures as a closed project-owned validity table.

**adversarial construction**

Construction A: a selected thin arm64 image declares one `LC_LOAD_DYLIB` command with `cmdsize = 16`, a path-string offset stored at bytes 8–11 pointing inside the 16-byte command, and a terminating NUL before byte 16. The generic Revision-14 envelope can pass and a minimal project parser can extract the dependency name and create an edge. A stricter Mach-O parser requiring the complete command-specific fixed payload can reject the same bytes before edge extraction.

Construction B: a selected thin arm64 image contains `LC_SEGMENT_64` with `cmdsize = 8`. The frozen generic envelope is satisfied and the command is `SUPPORTED_NONEDGE`; a parser treating nonedge payload as irrelevant can continue. A parser requiring the command-specific fixed structure rejects.

Construction C: an `LC_ID_DYLIB` command satisfies the generic envelope but has no valid embedded dylib-name payload. Revision 14 classifies it as `SUPPORTED_NONEDGE` and does not include it in the string-validation list. One implementation can ignore the unused payload; another can reject malformed command structure.

The public Mach-O format also requires zero padding for aligned load commands, but Revision 14 contains no padding rule. A library enforcing that invariant and a minimal parser ignoring padding can therefore differ on otherwise identical bytes.

**consequence**

The numeric command classifier is closed, but command **well-formedness** is not. Identical immutable selected-slice bytes can produce PASS/fail divergence, and Construction A can alter whether a dependency edge enters the inventory at all. Therefore the parser-to-edge boundary remains non-single-valued.

**repair-authority assessment**

This is a successor-specification closure defect within the already selected static Option-A architecture. It does not require live runtime observation or a new architecture choice. Implementations may not privately inherit their command-validity policy from whichever Mach-O library/version they happen to use.

`LOAD_COMMAND_STRUCTURE_CLOSED = NO`.

---

## 9. Target F — path-resolution regression

**Result: CLOSED; no regression observed.**

Frozen §12.2.3 preserves the exact expansion state:

`(canonical_source_identity, originating_governed_executable_context)`.

It separately defines:

- absolute install names;
- `@loader_path` anchored to the current object's canonical loader context;
- `@executable_path` anchored to the carried originating governed executable context;
- `@rpath` expanded only against the current governed object's ordered `LC_RPATH` metadata under that originating context.

Environment variables, CWD, `DYLD_*`, arbitrary prefixes and host-wide search do not widen resolution. Zero canonical targets is unresolved; more than one distinct canonical target is ambiguous; syntactic aliases collapsing to one canonical identity are one target.

Every reachable state is evaluated. Global de-duplication by source identity occurs only after context-sensitive resolutions agree. Divergent lawful-context resolution fails closed. Resolved cycles terminate at fixed point, and normalized edge records plus final family ordering prevent traversal-order selection.

`LOADER_PATH_CLOSED = YES`.  
`EXECUTABLE_PATH_CONTEXT_CLOSED = YES`.  
`RPATH_SEMANTICS_CLOSED = YES`.  
`FIXED_POINT_DETERMINISTIC = YES`.

---

## 10. Target G — same-byte rule

**Result: CLOSED.**

Frozen §12.2.1/§12.2 lines 1324–1334 requires every governed seed/admitted non-system dependency to be canonicalized and read exactly once into a verifier-owned transient immutable byte image. SHA-256 identity, container/slice recognition, load-command extraction and canonical materialization all use that same byte image.

Frozen §12.2.7 further requires materialization from that same transient immutable image. A later host read cannot substitute different bytes.

`SAME_BYTE_CLOSED = YES`.

---

## 11. Target H — M1R native object recognition

**Result: CLOSED.**

Frozen §12.2.1 lines 1254–1263 defines M1R closure membership only for canonical regular files inside the two bounded roots whose native status is established from immutable bytes under the same
`MACHO_CONTAINER_SLICE_POLICY_V1`. Filename suffix is explicitly insufficient.

Thus M1R does not create a second broader native-recognition surface. A file unsupported by the project-owned container policy cannot become an M1R native closure member through suffix or alternate parser preference.

The later same-byte rule also binds M1R member digest and subsequent inspection to the same immutable bytes.

`NATIVE_OBJECT_RECOGNITION_CLOSED = YES`.

---

## 12. Target I — optional/system/family/order

**Result: CLOSED; no regression observed.**

The production optional registry remains exactly:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

Historical `mpg123` and `zstd` names grant no authority; runtime/config insertion, host globbing, loader tracing and “latest Cellar” discovery cannot create a production seed.

System classification remains exactly canonical targets under:

- `/usr/lib`;
- `/System/Library`;

on path-component boundaries, with no third system domain.

One canonical source identity is emitted at most once globally. Exact owner-pinned M1R native-profile membership has Python-family precedence; otherwise lawful Domain-H tool reachability assigns tool family; otherwise fail. Traversal order never chooses family.

After closure, each family is ordered by UTF-8 bytewise ascending canonical source-identity comparison string and assigned zero-based indices. Producer/runtime cannot add, remove, reorder, duplicate, choose cardinality or choose family.

Privacy remains the prior minimization model: raw discovery bytes/host source paths/raw parser output/raw graph bytes are not tracked evidence, and later audit cannot claim historical host-graph re-observation.

`OPTIONAL_SYSTEM_FAMILY_ORDER_CLOSED = YES`.

---

## 13. Target J — single-valued implementability

**NO.**

Revision 14 successfully makes container encoding, ARM64 subtype selection, numeric load-command classification, context propagation, path resolution, fixed-point traversal, same-byte identity/materialization, M1R recognition, system exclusion, optional seeds, global de-duplication/family/order and privacy single-valued within their stated rules.

But `RR14-3-F01` leaves FAT structural validity parser-dependent for cases not covered by the explicit outer rules, and `RR14-3-F02` leaves accepted command well-formedness parser-dependent beyond the generic envelope.

Therefore identical immutable bytes plus identical authorized seeds can still yield different accept/reject results, and can yield different dependency inventories when a minimally accepted dependency-bearing command is rejected by a stricter command-structure parser.

`SINGLE_VALUED_IMPLEMENTABILITY = NO`.

---

## 14. Finding register

| finding_id | class | challenged claim | consequence | repair-authority assessment |
|---|---|---|---|---|
| `RR14-3-F01` | `MATERIAL_BLOCKER` | FAT structural validity is fully closed and parser-independent | same FAT bytes can produce PASS/fail under metadata-overlap, zero-size/unrelated-slice payload or arithmetic-width interpretations | successor-spec closure within selected Option-A; no architecture-choice finding |
| `RR14-3-F02` | `MATERIAL_BLOCKER` | accepted load-command structure is fully closed and parser-independent | same selected-slice bytes can produce PASS/fail, and a malformed-minimal dependency command can change whether an edge enters the inventory | successor-spec closure within selected Option-A; no architecture-choice finding |

`NONBLOCKING_FINDINGS = NONE`.  
`ARCHITECTURE_DECISION_FINDINGS = NONE`.

---

## 15. Terminal state represented by this memo

The memo intentionally does not contain its own Git commit/blob identity because those values are forward-only properties of the commit that first contains it. The reviewer returns them after repository verification.

```text
LANE=RR14-3
ROLE=MACHO_NUMERIC_PARSER_CLOSURE
REVIEW_SUBJECT_SHA=0d7e093d3651ed6d8ea1ac241291c5e964792d35
REVIEW_SUBJECT_BLOB=71f20ebc9a20992396cd508d1ae555d991096b55
BRANCH=review/gate0-rev14-r3-macho-policy-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=RR14-3-F01,RR14-3-F02
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
CONTAINER_ENCODING_POLICY_CLOSED=YES
FAT_STRUCTURAL_VALIDITY_CLOSED=NO
ARM64_SUBTYPE_POLICY_CLOSED=YES
LOAD_COMMAND_NUMERIC_POLICY_CLOSED=YES
LOAD_COMMAND_STRUCTURE_CLOSED=NO
LOADER_PATH_CLOSED=YES
EXECUTABLE_PATH_CONTEXT_CLOSED=YES
RPATH_SEMANTICS_CLOSED=YES
FIXED_POINT_DETERMINISTIC=YES
SAME_BYTE_CLOSED=YES
NATIVE_OBJECT_RECOGNITION_CLOSED=YES
OPTIONAL_SYSTEM_FAMILY_ORDER_CLOSED=YES
SINGLE_VALUED_IMPLEMENTABILITY=NO
RUNTIME_EVIDENCE_CLAIMED=NO
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
OTOOL_EXECUTED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
