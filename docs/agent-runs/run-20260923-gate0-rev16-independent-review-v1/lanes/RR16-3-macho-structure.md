# Gate-0 Revision-16 Independent Review — RR16-3 Mach-O/FAT Structural Grammar

**Lane:** `RR16-3`  
**Role:** `FAT_LOAD_COMMAND_STRUCTURAL_GRAMMAR`  
**Review subject:** `948f726f144dc591eb7629ff417a199870b3bcbf`  
**Governed specification blob:** `3f5afcee6fd001d692367cf75c4949efabf6af3a`  
**Successor ruling blob:** `b0a749b03cda474783d820fcfa26261378728fbd`  
**Predecessor review:** RR14-3 `25c3679298f2a5dd8b48d560a70dba85e8c630b7`, memo blob `d414d9407265108ded38220628a6462677c4fd54`  
**Binding moderator direction:** `0e44fa59022fd22c833539211f9dbaf63af8510d`, blob `3aa01a6aa09230962180770b58792feb9028530f`  
**Branch:** `review/gate0-rev16-r3-macho-structure-v1`  
**Review mode:** adversarial, review-only. No implementation, remediation, host scan, `otool`, `/usr/bin/file`, Homebrew/pip, profile-freeze measurement, build/sign, Generation B, live Stage B, provider/model activity, dependency download, or protected-media activity was performed.

## 1. Verdict

**PASS.**

I attempted to falsify Revision 16's claimed closure of `RR14-3-F01` and `RR14-3-F02` against the frozen specification bytes only. I found no remaining material, nonblocking, or architecture-decision finding in the assigned surface.

The Revision-16 policy is single-valued for the reviewed Mach-O/FAT/load-command domain: identical immutable bytes and identical authorized seeds cannot legitimately produce different container validity, selected ARM64 slice, accepted-command set, dependency edges, or final inventory merely because two conforming implementations use different parser libraries or machine integer widths.

The copied factual layouts were also cross-checked against the immutable Apple XNU `loader.h` blob `4d1b930c3dcee476538d4cb022e3cffb2d3a50e2`, XNU `fat.h` blob `e2bcf433d518ee192244d31ce063611ec2f9d3fa`, XNU `machine.h` blob `0169116b28174d5190b37efabbb2c90032099302`, and Apple cctools `fat.h` blob `03fca1644ce36180e71b6faa2575b9405544b5d3`. Those sources were corroborative only; the project-owned Revision-16 grammar remains normative.

## 2. Base / identity verification

The review subject commit exists and resolves to tree `a77ee85abca676fae4c4906bfdb1ffa2abc9b966`.

Within that exact tree:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` = blob `3f5afcee6fd001d692367cf75c4949efabf6af3a`;
- `docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md` = blob `b0a749b03cda474783d820fcfa26261378728fbd`;
- frozen lower-authority implementation plan = blob `827ad4e19f56812562dc93376a36f33204800a8d`.

The review branch was created directly from `948f726f144dc591eb7629ff417a199870b3bcbf`.

## 3. Target A — container encodings

Revision 16 classifies the first four immutable source bytes using a closed project table. The exact outcomes are:

| Input encoding | Outcome |
|---|---|
| `MH_MAGIC_64` / `cf fa ed fe` | `SUPPORTED`, subject to complete selected-slice/header/command grammar and ARM64 rules |
| swapped thin `MH_CIGAM_64` / `fe ed fa cf` | `REJECT_UNSUPPORTED` |
| 32-bit thin `MH_MAGIC` / `ce fa ed fe` | `REJECT_UNSUPPORTED` |
| swapped 32-bit thin `MH_CIGAM` / `fe ed fa ce` | `REJECT_UNSUPPORTED` |
| `FAT_MAGIC` / `ca fe ba be` | `SUPPORTED`, subject to FAT32 outer grammar and exactly one allowed ARM64 slice |
| `FAT_CIGAM` / `be ba fe ca` | `REJECT_UNSUPPORTED` |
| `FAT_MAGIC_64` / `ca fe ba bf` | `SUPPORTED`, subject to FAT64 outer grammar and exactly one allowed ARM64 slice |
| `FAT_CIGAM_64` / `bf ba fe ca` | `REJECT_UNSUPPORTED` |
| any unlisted magic | `REJECT_UNSUPPORTED` |
| fewer than the required bytes / truncated supported header or FAT table | reject/fail P25 because the required four-byte classification/header/table cannot be completed |

No library-default magic recognition widens this table.

## 4. Target B — FAT32/FAT64 outer grammar

The supported FAT grammar is closed and uses fixed-width decode followed by mathematical non-negative-integer validation. Host word size therefore cannot alter validity.

Adversarial outcomes:

| Construction | Result from Revision-16 grammar |
|---|---|
| `nfat_arch = 0` | reject: `nfat_arch >= 1` required |
| huge `nfat_arch` | reject if mathematical `metadata_end = 8 + nfat_arch × entry_size` exceeds file length |
| table multiplication beyond host integer width | still evaluated mathematically; host overflow is non-normative |
| truncated architecture table | reject: `metadata_end <= file_length` required |
| zero-size slice | reject: every `size > 0` |
| slice before `metadata_end` | reject |
| mathematical `offset + size > file_length` | reject |
| pairwise overlap of half-open slice ranges | reject |
| `align > 63` | reject |
| offset not divisible by mathematical `2^align` | reject |
| FAT64 `reserved != 0` | reject |
| gap between otherwise valid slices | allowed; ignored |
| trailing bytes after final slice | allowed; ignored |
| unrelated non-selected slice with opaque malformed bytes | allowed if its outer FAT range/alignment metadata is valid; payload is not parsed and creates no dependency edge |

This closes the three concrete ambiguity classes in `RR14-3-F01`: metadata overlap, zero-length/unbounded arithmetic behavior, and unrelated-slice payload parser dependence.

## 5. Target C — unrelated-slice policy

A valid FAT image containing:

- one selected, valid ARM64 ALL/V8 slice; and
- one unrelated x86-class slice whose declared range/alignment is valid but whose payload is arbitrary opaque bytes

has a single project outcome: the unrelated payload is ignored after outer validation and contributes no dependency edge. A stricter generic Mach-O parser is expressly non-normative and may not turn that otherwise conforming container into a project failure.

## 6. Target D — selected ARM64 slice

The selected-slice policy is closed:

- raw `CPU_TYPE_ARM64 = 0x0100000c` required for the selected native slice;
- raw subtype `ARM64_ALL = 0` allowed;
- raw subtype `ARM64_V8 = 1` allowed;
- raw subtype `ARM64E = 2` rejected;
- any feature-bit variant rejected because raw subtype must be exactly 0 or 1;
- unknown ARM64 subtype rejected;
- zero allowed ARM64 slices rejected;
- more than one allowed ARM64 slice rejected; no preference rule may choose among duplicates;
- selected payload must itself be supported little-endian `MH_MAGIC_64`;
- selected inner raw CPU type/subtype must equal the outer FAT entry exactly.

## 7. Target E — numeric load-command policy

Mechanical derivation from `TABLE-MACHO-LOAD-COMMAND-POLICY`:

- numeric policy rows: **54**;
- unique numeric values: **54**;
- accepted rows (`DEPENDENCY_EDGE` + `SUPPORTED_NONEDGE`): **43**;
- rejected rows: **11**;
- duplicate numeric values: **0**;
- conflicting dispositions for one numeric value: **0**.

The numeric uint32 value is authoritative. Symbolic names are explanatory only.

Every absent numeric value is `REJECT_UNSUPPORTED`. The `LC_REQ_DYLD` bit is not stripped before lookup. Therefore:

- unknown high-bit value: reject;
- unknown low-bit value: reject;
- parser/library-known symbolic command absent from the project table: reject;
- duplicate-value preference is impossible because the table has no duplicates;
- disposition conflict is absent mechanically.

Only the five explicit dependency rows create edges: `LC_LOAD_DYLIB`, `LC_LOAD_WEAK_DYLIB`, `LC_REEXPORT_DYLIB`, `LC_LAZY_LOAD_DYLIB`, and `LC_LOAD_UPWARD_DYLIB`.

## 8. Target F — accepted-policy ↔ structure bijection

I independently derived:

`A = {numeric values whose disposition is DEPENDENCY_EDGE or SUPPORTED_NONEDGE}`

and

`S = {numeric values in TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1}`.

Results:

- `|A| = 43`;
- `|S| = 43`;
- unique values in A = 43;
- unique values in S = 43;
- `A \ S = ∅`;
- `S \ A = ∅`;
- row disposition mismatches = 0.

Therefore `A == S` exactly.

The Tier-1 matrix also contains one known-value numeric fixture for each of the 54 policy values and one structural fixture-family row for each of the 43 accepted values; both mechanically match their source tables with no missing or extra value.

## 9. Target G — global selected-slice command region

Revision 16 requires, globally:

- every command has an 8-byte `u32 cmd / u32 cmdsize` prefix;
- `cmdsize >= 8`;
- `cmdsize % 8 == 0`;
- every command interval remains wholly inside the declared command region;
- command intervals are walked consecutively and do not overlap;
- exactly `ncmds` commands are consumed;
- total consumed bytes equal `sizeofcmds` exactly;
- bytes designated as row-level alignment padding are zero;
- all addition and count×size arithmetic is mathematical after fixed-width decode.

Consequences:

- `cmdsize = 0` fails;
- a command interval whose mathematical end exceeds the region fails even if a host integer would wrap;
- overlapping commands fail;
- early parser termination fails the exact `ncmds`/`sizeofcmds` rule;
- trailing unparsed command bytes fail;
- a parser cannot add or waive structural conditions.

## 10. Target H — all 43 accepted structural rows

All **43** accepted rows were reviewed, not sampled.

The rows partition mechanically into:

- **27 fixed/exact-layout rows**;
- **7 variable/formula or string-table rows** other than `lc_str`: `LC_SEGMENT`, `LC_THREAD`, `LC_UNIXTHREAD`, `LC_IDENT`, `LC_SEGMENT_64`, `LC_LINKER_OPTION`, `LC_BUILD_VERSION`;
- **9 accepted `lc_str` rows**: `LC_LOAD_DYLIB`, `LC_ID_DYLIB`, `LC_LOAD_DYLINKER`, `LC_ID_DYLINKER`, `LC_LOAD_WEAK_DYLIB`, `LC_RPATH`, `LC_REEXPORT_DYLIB`, `LC_LAZY_LOAD_DYLIB`, `LC_LOAD_UPWARD_DYLIB`.

Every row supplies:

1. one exact numeric command and disposition;
2. a fixed structure size/field-width description;
3. an exact fixed `cmdsize`, an exact count formula, or an explicitly bounded in-command variable payload law;
4. mathematical count arithmetic;
5. row-specific reserved/pad requirements where applicable;
6. explicit string rules where applicable;
7. one external-reference token (`A` or `N/A`);
8. explicit no-unmodelled-trailing-byte closure via the row plus the global trailing rule.

No accepted row is left to “whatever the parser accepts.”

### Row-by-row coverage index

**Fixed/exact family (27):**  
`LC_SYMTAB`, `LC_SYMSEG`, `LC_DYSYMTAB`, `LC_ROUTINES`, `LC_TWOLEVEL_HINTS`, `LC_PREBIND_CKSUM`, `LC_ROUTINES_64`, `LC_UUID`, `LC_CODE_SIGNATURE`, `LC_SEGMENT_SPLIT_INFO`, `LC_ENCRYPTION_INFO`, `LC_DYLD_INFO`, `LC_DYLD_INFO_ONLY`, `LC_VERSION_MIN_MACOSX`, `LC_VERSION_MIN_IPHONEOS`, `LC_FUNCTION_STARTS`, `LC_MAIN`, `LC_DATA_IN_CODE`, `LC_SOURCE_VERSION`, `LC_DYLIB_CODE_SIGN_DRS`, `LC_ENCRYPTION_INFO_64`, `LC_LINKER_OPTIMIZATION_HINT`, `LC_VERSION_MIN_TVOS`, `LC_VERSION_MIN_WATCHOS`, `LC_NOTE`, `LC_DYLD_EXPORTS_TRIE`, `LC_DYLD_CHAINED_FIXUPS`.

**Variable/formula family (7):**  
`LC_SEGMENT`, `LC_THREAD`, `LC_UNIXTHREAD`, `LC_IDENT`, `LC_SEGMENT_64`, `LC_LINKER_OPTION`, `LC_BUILD_VERSION`.

**lc_str family (9):**  
`LC_LOAD_DYLIB`, `LC_ID_DYLIB`, `LC_LOAD_DYLINKER`, `LC_ID_DYLINKER`, `LC_LOAD_WEAK_DYLIB`, `LC_RPATH`, `LC_REEXPORT_DYLIB`, `LC_LAZY_LOAD_DYLIB`, `LC_LOAD_UPWARD_DYLIB`.

Total = 27 + 7 + 9 = **43**.

## 11. Target I — every accepted lc_str command

For all nine accepted `lc_str` commands, the project grammar gives an exact offset, requires one lossless UTF-8 string, requires a NUL before `cmdsize`, and requires every byte after the first NUL through `cmdsize` to be zero.

Exact offsets:

- all DYLIB forms: `name.offset = 24`;
- `LC_LOAD_DYLINKER` and `LC_ID_DYLINKER`: `name.offset = 12`;
- `LC_RPATH`: `path.offset = 12`.

Thus invalid offset, missing NUL, invalid UTF-8, a second nonzero hidden string/payload, or nonzero terminal padding fails. The same law explicitly includes `LC_ID_DYLIB` and `LC_ID_DYLINKER`.

The project's `cmdsize >= ...` law plus “all bytes after first NUL are zero” makes any extra accepted tail project-defined zero padding, not parser-owned hidden data.

## 12. Target J — variable-layout commands

The variable rows are closed as follows:

- `LC_SEGMENT`: `cmdsize = 56 + nsects × 68` exactly; SECTION32 extent closed; no trailing bytes.
- `LC_SEGMENT_64`: `cmdsize = 72 + nsects × 80` exactly; SECTION64 extent closed; no trailing bytes.
- `LC_BUILD_VERSION`: `cmdsize = 24 + ntools × 8` exactly; no trailing bytes.
- `LC_THREAD` / `LC_UNIXTHREAD`: exact repeated block walk `8 + Σ(8 + count×4)`; walk ends exactly at `cmdsize`.
- `LC_IDENT`: bounded in-command NUL-terminated byte-string sequence; no unparsed trailing bytes.
- `LC_LINKER_OPTION`: exactly `count` NUL-terminated lossless UTF-8 strings beginning at byte 12; remainder through `cmdsize` must be zero padding.

Count arithmetic extremes remain mathematical. Under-sized structures/formulas fail. Unexplained nonzero trailing bytes fail.

## 13. Target K — external referenced ranges

The structural table's actual normative vocabulary is **`A` and `N/A`**:

- `A`: command-local structural validation only. File offsets/counts pointing elsewhere in the immutable image are deliberately **not** dereferenced or content-validated as part of V1 command structural validity.
- `N/A`: the row has no external file-range reference relevant to this choice.

No structural row emits a `B` token. Therefore there is no undefined active `B` semantics that two conforming implementations could choose differently. The table explicitly assigns one of the two active tokens to every accepted row.

A generic parser's stricter external-range/content checks are non-normative and cannot change project validity.

## 14. Target L — same-byte / context regression

Revision-16 §12.2.2 and the context/same-byte sections are byte-identical to Revision 15 on the reviewed substantive surface.

The preserved rules require:

- one exact source read into a verifier-owned immutable byte image;
- SHA-256 identity, container/slice parsing, load-command extraction and canonical materialization from that same byte image;
- no second host read substitution;
- state key `(canonical_source_identity, originating_governed_executable_context)`;
- `@loader_path` anchored to the current object;
- `@executable_path` anchored to the originating governed executable context;
- `@rpath` expanded only from the current governed object's ordered `LC_RPATH` metadata under that originating context;
- every reachable originating context evaluated;
- lawful cycles handled by fixed-point closure;
- traversal-order independence;
- global de-duplication only after context-sensitive resolutions agree;
- divergent lawful-context resolution fails closed.

No same-byte or context regression was found.

## 15. Target M — M1R native recognition

M1R uses the same `MACHO_CONTAINER_SLICE_POLICY_V1` for candidate regular-file native recognition.

- filename suffix never creates native membership;
- a known V1 Mach-O magic with a listed unsupported disposition fails eligibility rather than being silently admitted;
- pure Python/data/cache files are not native merely because they reside inside an authorized root;
- the immutable bytes used for recognition are the same bytes later used for digest and inspection.

There is no alternate M1R parser policy that can accept a project-unsupported Mach-O container while the dependency-closure parser rejects it.

## 16. Target N — single-valued implementability

For the assigned reviewed surface, **YES**.

Given identical immutable bytes and identical authorized seeds, two conforming implementations must agree on:

- container encoding disposition;
- FAT outer validity;
- selected ARM64 slice;
- ARM64 subtype eligibility;
- numeric command disposition;
- accepted structural command validity;
- dependency-edge extraction;
- context-sensitive closure;
- final globally projected inventory.

A library may internally expose additional Mach-O knowledge, but Revision 16 explicitly prevents that knowledge from widening or tightening project validity where the project grammar has spoken.

## 17. Finding register

No finding raised.

`MATERIAL_FINDINGS = NONE`  
`NONBLOCKING_FINDINGS = NONE`  
`ARCHITECTURE_DECISION_FINDINGS = NONE`

The predecessor findings are closed in the frozen Revision-16 subject:

- `RR14-3-F01 = CLOSED`;
- `RR14-3-F02 = CLOSED`.

## 18. Review boundary

This memo is review evidence only. It does not remediate or mutate the governed specification, ruling, frozen implementation plan, source, tests, schemas, runtime policy, canonical main, or Gate controller. It authorizes no implementation or execution.

The memo commit/blob identities are forward-only properties of the commit that first contains this memo and are returned by the reviewer after repository verification; they are not self-embedded here.
