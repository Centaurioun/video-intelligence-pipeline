# Gate-0 Revision-14 Independent Review — Moderator Convergence and Revision-15 Direction

Date: 2026-09-22

## 1. Frozen subject and independently verified lane state

Revision-14 review subject:

- commit: `0d7e093d3651ed6d8ea1ac241291c5e964792d35`
- spec blob: `71f20ebc9a20992396cd508d1ae555d991096b55`

All four reviewer branches were independently verified as exactly one memo-only commit ahead of that subject.

### RR14-1

- head: `9b0db9dd4915c995f0d1206fec6c1e001c5ed6af`
- memo blob: `7cbe0072de345e803bf3c62b8a5dc98b7123c2f2`
- verdict: `PASS`

### RR14-2

- head: `27b2e747b4a139fa85629089799346900956e029`
- memo blob: `90221126079a4bd6e9230696ca18e40ad5f0a4e0`
- verdict: `BLOCKED`
- material:
  - `RR14-2-F01`
  - `RR14-2-F02`
  - `RR14-2-F03`
  - `RR14-2-F04`
- architecture-decision findings: none

### RR14-3

- head: `25c3679298f2a5dd8b48d560a70dba85e8c630b7`
- memo blob: `d414d9407265108ded38220628a6462677c4fd54`
- verdict: `BLOCKED`
- material:
  - `RR14-3-F01`
  - `RR14-3-F02`
- architecture-decision findings: none

### RR14-4

- head: `40892cf0969349dfd1c751b4ffe79df433f57b03`
- memo blob: `8c0fc890ea441ff1fb52e2fc88a963142f6db0ad`
- verdict: `PASS`

No reviewer mutated the specification, ruling, frozen implementation plan or implementation code.

## 2. Accepted PASS surfaces

### RR14-1

Accepted closed:

- formal supersession;
- canonical projection;
- candidate/separately-pinned/future-controller authority phases;
- Option-A/A2R/M1R authority fidelity at ruling level;
- C² amendment not required;
- graph/predicate/code mechanics;
- P19 four classes;
- P20 two modes;
- frozen-plan integrity;
- Revision-14 Tier-1 adversarial matrix count = 157.

### RR14-4

Accepted closed:

- current `NOT_OBSERVED` discipline;
- profile-freeze measurement remains separately authorized;
- future measurement yields MEASURED evidence only if actually performed;
- later owner pinning remains mandatory;
- Generation B remains blocked while baseline absent;
- no execution-authority leakage;
- synthetic-vs-event evidence separation;
- privacy/non-retention;
- later-audit honesty;
- profile drift fail-closedness;
- canonical evidence-class discipline.

These surfaces must not be reopened in Revision 15.

## 3. Overall adjudication

All six remaining findings are valid **specification-closure defects within already owner-approved architecture**.

No new owner architecture choice is required.

The governing design remains:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`

The correct next action is one exclusive Revision-15 remediation author.

## 4. RR14-2-F01 — mechanical generation binding for RUN_SCOPED_VENV

The phrase “verifier controls it as this generation's bounded run-scoped runtime root” is not sufficient.

Revision 15 must define a non-producer-selectable generation-bound locator.

Use:

`GENERATION_NAMESPACE_V1 = /private/tmp/vip-gate0/<generation_identity>`

where `generation_identity` remains the existing verifier-derived P2 identity.

Define:

`RUN_SCOPED_VENV_ROOT_V1 = /private/tmp/vip-gate0/<generation_identity>/runtime/python-venv`

The verifier, not S3/S4/runtime policy/producer, derives this exact locator.

The generation namespace must be exclusively verifier-reserved for the one generation before the runtime root can be accepted. Pre-existing alias/symlink substitution, reuse by another generation, or inability to establish exclusive generation ownership fails closed.

This path is a **mechanical generation binding**, not sufficient seed authority. The root must still satisfy all A2R/M1R interpreter, lock and owner-pinned native-closure requirements.

Revision 15 authorizes no creation/provisioning/install operation. If the required runtime cannot lawfully be made available under this separately governed future runtime/provisioning authority, Generation B remains ineligible.

No producer-provided venv locator is authoritative.

## 5. RR14-2-F02 — exhaustive bounded traversal

Revision 15 must replace “for each encountered candidate” with one complete bounded enumeration algorithm.

For each authorized root:

1. start at the canonical root itself;
2. enumerate **every directory entry recursively** under every real directory;
3. enumeration order is irrelevant to identity but must be finite and complete;
4. use `lstat`-equivalent entry classification before following any symlink;
5. real directories recurse;
6. directory symlinks are never traversed and must fail eligibility, preventing hidden import/runtime subtrees outside the closed scan;
7. regular files are examined from immutable bytes under the project Mach-O container policy;
8. file symlinks follow the cross-root rule in §6 below;
9. dangling symlinks and unsupported filesystem object types fail closed;
10. no allowlisted package-directory subset, suffix filter, known-runtime-directory list or host-discovery shortcut may replace exhaustive enumeration.

The completed row set is then canonically sorted by the existing binary serialization law.

Tier-1 must include deeply nested native objects, hidden/dot directories, nonstandard filenames and a deliberate incomplete-known-directory traversal attack.

## 6. RR14-2-F03 — unique cross-root symlink and scope assignment

The two authorized Python roots must be canonically disjoint and non-nested. Equality, overlap or ancestor/descendant containment between the canonical base-runtime root and canonical run-scoped-venv root fails.

A symlink entry itself never creates a manifest row.

### Directory symlink

Any directory symlink encountered during bounded enumeration fails eligibility and is never traversed.

### File symlink

A file symlink is resolved canonically without widening the root set.

- dangling target: fail;
- target outside both authorized Python roots: fail;
- target inside exactly one authorized Python root: classify the **canonical target** under that target-owning root;
- the row uses the target-owning scope tag and canonical target root-relative path;
- discovery through the symlink alias creates no second alias row;
- repeated discovery of the same canonical target under aliases is de-duplicated before serialization;
- target matching both roots is impossible under the required disjointness rule; if observed, fail.

This explicitly permits the run-scoped venv interpreter entrypoint to resolve to the frozen base interpreter without assigning that target a false venv-scope manifest row.

Distinct hardlink paths remain distinct pathname subjects under the existing path+digest row model unless they canonicalize to the same pathname. No inode-based identity is introduced.

No Unicode normalization or case folding is applied by the manifest model: the canonical root-relative path's exact lossless UTF-8 byte sequence is the identity string. Non-lossless UTF-8 paths fail.

## 7. RR14-2-F04 — truly closed S4 schema

Revision 15 must strengthen `TABLE-S4-A2R-M1R-ECHO-SCHEMA`.

For each active baseline state:

- the allowed key set is exactly the schema-defined key set for that state;
- **every undeclared key fails**, regardless of whether someone considers it “security-relevant”;
- duplicate JSON/object member names fail before schema validation;
- aliases/synonyms for defined keys fail;
- missing required key fails;
- wrong type fails;
- conflicting value fails;
- conditional baseline digest/count fields are absent in `NOT_OBSERVED` and required only in the exact future owner-pinned measured state.

S4 remains non-authoritative.

## 8. RR14-3-F01 — complete FAT structural law

Revision 15 must close the outer FAT grammar without relying on parser-library preference.

For supported FAT32/FAT64 big-endian containers:

1. decode all on-disk integer fields at their declared unsigned widths;
2. perform all validation arithmetic in mathematical non-negative integers, so implementation machine-word width cannot alter overflow behavior;
3. require `nfat_arch >= 1`;
4. define exact entry size by supported container format;
5. compute:
   `metadata_end = header_size + nfat_arch * entry_size`;
6. require the complete architecture table within the immutable byte image;
7. require every declared slice `size > 0`;
8. require every declared slice `offset >= metadata_end`;
9. require every `offset + size <= file_length`;
10. require pairwise disjoint half-open slice ranges;
11. require the existing declared-alignment rule;
12. require FAT64 reserved field zero;
13. allow gaps between slices and trailing bytes after the last slice; they are ignored and never parsed as slices;
14. unrelated/non-selected architecture slice payloads are **opaque** after outer FAT range/alignment validation; they are not required to parse as supported thin Mach-O and they contribute no dependency edges;
15. the exactly one selected allowed arm64 slice must itself parse as the exact supported thin Mach-O format and its inner CPU type/subtype must agree with the outer FAT entry.

Thus no slice can overlap the FAT metadata, zero-length slice semantics disappear, unrelated slice payload validity is no longer parser-dependent, and “overflow” does not depend on host integer width.

Tier-1 must explicitly cover metadata overlap, zero-size slice, malformed opaque unrelated payload, gaps/trailing bytes and very large arithmetic values.

## 9. RR14-3-F02 — project-owned command structural grammar

The numeric command-disposition table is accepted and must remain project-owned with default unknown reject.

Revision 15 must add:

`TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1`

Every numeric command whose disposition is `DEPENDENCY_EDGE` or `SUPPORTED_NONEDGE` in
`MACHO_LOAD_COMMAND_POLICY_V1` MUST have exactly one structural-validator row.

No accepted numeric command may rely on “whatever the parser/library accepts”.

Each structural row must declare, as applicable:

- exact numeric command;
- exact project disposition;
- fixed structure size;
- exact command-size law:
  - exact fixed size, OR
  - exact formula for variable-length arrays/records, OR
  - minimum fixed structure plus explicitly defined bounded variable string/payload;
- all count×element-size arithmetic in mathematical integers;
- all embedded offset/range bounds relative to the command or immutable image as appropriate;
- required reserved/pad-zero constraints;
- exact string-offset law and NUL-termination rule for every accepted `lc_str` command, including `LC_ID_DYLIB`;
- required zero padding up to 64-bit command alignment;
- explicit treatment of trailing bytes.

For the selected 64-bit V1 Mach-O slice:

- every command `cmdsize` is a multiple of 8;
- padded bytes are zero;
- the walk consumes exactly `ncmds` and exactly `sizeofcmds`;
- command intervals do not overlap and stay inside the load-command region.

Variable command examples must be fully closed, including at minimum:

- `LC_SEGMENT_64`: exact fixed header + exact `nsects * sizeof(section_64)` formula;
- `LC_BUILD_VERSION`: exact fixed header + exact `ntools * sizeof(build_tool_version)` formula;
- dylib commands including `LC_ID_DYLIB`: exact dylib fixed structure + closed string/padding law;
- dylinker/rpath string commands: exact structure + closed string/padding law.

For accepted `SUPPORTED_NONEDGE` commands whose referenced external table/file contents are irrelevant to dependency-edge derivation, Revision 15 must explicitly state whether V1 validates only the command's own structure/ranges or additionally validates referenced external data. That choice must be written into the project-owned structural row; library-specific stricter behavior is not normative.

A command value may remain accepted only if the project specification gives it a complete structural-validator row. Otherwise its V1 disposition must be `REJECT_UNSUPPORTED`.

The Revision-15 author is NOT authorized to change any current accepted command to reject merely to reduce work unless repository evidence shows the current acceptance is incompatible with the frozen A2R toolchain; preserve current dispositions by default.

### Factual format source

For factual Mach-O layout details, the author may read the public Apple XNU headers, but the project spec must copy the exact normative sizes/formulas and must not defer authority to an external mutable source.

Current repository-resolvable public-source blobs used by moderator review:

- `apple-oss-distributions/xnu:EXTERNAL_HEADERS/mach-o/loader.h`
  blob `4d1b930c3dcee476538d4cb022e3cffb2d3a50e2`
- `apple-oss-distributions/xnu:EXTERNAL_HEADERS/mach-o/fat.h`
  blob `e2bcf433d518ee192244d31ce063611ec2f9d3fa`
- `apple-oss-distributions/xnu:osfmk/mach/machine.h`
  blob `0169116b28174d5190b37efabbb2c90032099302`

These are factual references only. Revision-15's project-owned tables are normative.

## 10. Preserved closed surfaces

Revision 15 must not regress:

- RR14-1 PASS;
- RR14-4 PASS;
- M1R current baseline `NOT_OBSERVED`;
- Generation-B blocked state;
- separate future measurement authorization;
- later owner pinning;
- privacy/non-retention;
- context-sensitive `@loader_path` / `@executable_path` / `@rpath`;
- fixed-point closure;
- same-byte identity/parse/materialization;
- native object recognition under the one project container policy;
- system exclusion;
- empty optional registry;
- global de-dup/family/order;
- P3a/P3b/P4;
- C² no-amendment state;
- P19/P20;
- historical B1 non-live;
- `OD_1_B_ONLY`.

## 11. Current disposition

```
REV14_R1                            = PASS
REV14_R2                            = BLOCKED
REV14_R3                            = BLOCKED
REV14_R4                            = PASS

RR14_2_F01                          = VALID_SPEC_CLOSURE
RR14_2_F02                          = VALID_SPEC_CLOSURE
RR14_2_F03                          = VALID_SPEC_CLOSURE
RR14_2_F04                          = VALID_OWNER_FIDELITY_SPEC_CLOSURE
RR14_3_F01                          = VALID_SPEC_CLOSURE
RR14_3_F02                          = VALID_SPEC_CLOSURE

NEW_ARCHITECTURE_DECISION_REQUIRED = NO
C2_AMENDMENT_REQUIRED               = NO
NEXT_ACTION                         = ONE_EXCLUSIVE_REV15_REMEDIATION_AUTHOR

PYTHON_NATIVE_CLOSURE_BASELINE      = NOT_OBSERVED
GENERATION_B_ELIGIBILITY            = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED           = NO
IMPLEMENTATION_PLAN_MODIFICATION    = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED = NO
BUILD_SIGN_AUTHORIZED               = NO
GENERATION_B_AUTHORIZED             = NO
LIVE_STAGE_B_AUTHORIZED             = NO
RUNTIME_POLICY_APPROVED             = NO
```
