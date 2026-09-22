# Gate-0 Revision-17 Independent Adversarial Review — RR17-3 Mach-O Header / Parser Closure

**Lane:** `RR17-3`  
**Role:** `MACHO_HEADER_PARSER_CLOSURE`  
**Review subject:** `dc861c25600335c5b23fc7b09ea4fec51ef34144`  
**Governed specification blob:** `6be127319148c38aa8ebcbeb07055eff932e96e4`  
**Successor ruling blob:** `2aaa56f0e3fc911321a558c36c00787d0e280a6b`  
**Predecessor finding:** `RR16-3-F01` from memo blob `7bb51e7e18cef878413ecf5a020e10c90e9a5038`  
**Binding moderator convergence:** `f5655988c093db258006b98090da95fa55c85fd0`, blob `32f09a56678c6009d789d0d9590f33e5ee70268a`  
**Branch:** `review/gate0-rev17-r3-macho-header-v1`  
**Review mode:** adversarial, review-only.

## 1. Verdict

**PASS.**

I did not falsify Revision 17's closure of `RR16-3-F01`.

The frozen specification now makes the selected `MH_MAGIC_64` header independently implementable from
project-owned rules: eight contiguous 4-byte little-endian fields occupy selected-slice offsets 0..31,
the header extent is exactly 32 bytes, the load-command walker is anchored exactly at selected-slice
offset 32, `ncmds` and `sizeofcmds` come only from the project-owned header table, and
`32 + sizeofcmds` is bounded against the selected-slice length using mathematical non-negative-integer
arithmetic.

I also independently re-derived the preserved command-policy closure rather than trusting the stated
counts: 54 unique numeric-policy values, 43 accepted values, 43 unique structural-validator values, no
duplicates, and exact accepted-set ↔ structural-set equality. The FAT outer grammar, numeric command
policy table, and all 43 accepted-command structural rows are unchanged on the reviewed normative
surfaces from Revision 16.

No `MATERIAL_BLOCKER`, `NONBLOCKING`, or `NEEDS_ARCHITECTURE_DECISION` finding was identified.

## 2. Base and immutable-subject verification

The branch was created directly from the frozen subject
`dc861c25600335c5b23fc7b09ea4fec51ef34144`. Before this memo write, repository comparison showed the
review branch and frozen subject identical: zero commits ahead, zero behind, and zero changed paths.

At that exact subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` resolves to
  `6be127319148c38aa8ebcbeb07055eff932e96e4`;
- `docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md` resolves to
  `2aaa56f0e3fc911321a558c36c00787d0e280a6b`;
- the ruling binds `TABLE-MACHO-HEADER64-V1`, `macho_header64_size_v1 = 32`, and
  `load_command_region_start_v1 = 32`;
- implementation, runtime-policy approval, profile-freeze measurement, host scan, `otool`,
  `/usr/bin/file`, Homebrew/pip activity, dependency install/download, build/sign, Generation B,
  live Stage B, provider/model activity, protected media, Gate promotion, canonical-main mutation, and
  Gate-0-controller mutation remain unauthorized.

The moderator's accepted repair direction requires exactly the eight-field 32-byte header grammar now
present in Revision 17. This review treats that project-owned grammar as normative. Public Apple XNU
headers were used only as factual corroboration of the ordinary Mach-O field sequence/constants; they
supply no project runtime or parser authority.

## 3. Target A — `TABLE-MACHO-HEADER64-V1`

Fresh mechanical parsing of the frozen specification produced exactly **8** data rows:

| Offset | Width | Field | Revision-17 requirement |
|---:|---:|---|---|
| 0 | 4 | `magic` | little-endian raw u32 = `0xfeedfacf` |
| 4 | 4 | `cputype` | little-endian raw u32 = `0x0100000c` |
| 8 | 4 | `cpusubtype` | little-endian raw u32 exactly `0` or `1` |
| 12 | 4 | `filetype` | little-endian raw u32; no independent V1 rejection |
| 16 | 4 | `ncmds` | little-endian raw u32 |
| 20 | 4 | `sizeofcmds` | little-endian raw u32 |
| 24 | 4 | `flags` | little-endian raw u32; no independent V1 rejection |
| 28 | 4 | `reserved` | little-endian raw u32; no independent V1 rejection |

The eight half-open field intervals are
`[0,4), [4,8), [8,12), [12,16), [16,20), [20,24), [24,28), [28,32)`.
They are contiguous, non-overlapping, gap-free, and cover exactly `[0,32)`.

Adversarial result: no omitted field, overlap, gap, width ambiguity, offset ambiguity, byte-order
ambiguity, or alternative header length remains.

**Target A: CLOSED.**

## 4. Target B — magic and byte order

The closed container table gives one supported standalone thin encoding:

- bytes `cf fa ed fe` / raw little-endian `0xfeedfacf` / `MH_MAGIC_64`: supported, subject to the
  complete Header64/CPU/command grammar.

The same table gives explicit rejection for:

- `MH_CIGAM_64` / `fe ed fa cf`;
- `MH_MAGIC` / `ce fa ed fe`;
- `MH_CIGAM` / `fe ed fa ce`;
- every other unlisted container encoding when presented to the native-container parser.

A full four-byte `MH_MAGIC_64` prefix does not by itself establish validity: if the selected image is
shorter than 32 bytes, or a later required header/command condition fails, P25 fails. The file cannot be
downgraded to ordinary `NON_NATIVE`.

For M1R census classification, the specification deliberately distinguishes ordinary files whose
first-four-byte value matches no container-table row: those are `NON_NATIVE`; a *listed*
`REJECT_UNSUPPORTED` magic is `UNSUPPORTED_MACHO_CANDIDATE`; a listed `SUPPORTED` magic must pass
the same full container/header grammar or becomes `UNSUPPORTED_MACHO_CANDIDATE`. That recognition
wrapper does not create an alternate Mach-O grammar.

A short byte string that cannot present a complete listed four-byte supported magic cannot be accepted as
the supported standalone selected-thin format. Once the exact four supported bytes are present, all
remaining truncation is explicitly fail-closed.

**Target B: CLOSED.**

## 5. Target C — CPU type / subtype

Revision 17 compares decoded **raw u32** values, not host signed typedef interpretations:

- `cputype == 0x0100000c` exactly;
- `cpusubtype ∈ {0, 1}` exactly.

Therefore:

- subtype `2` / ARM64E: reject;
- feature-bit variants: reject because the raw value is no longer exactly 0 or 1;
- unknown subtype: reject;
- x86_64 or any non-`0x0100000c` cputype: reject;
- signed/unsigned parser conventions cannot change the result.

For FAT input, the selected inner raw CPU type/subtype must also equal the selected outer FAT entry
exactly.

**Target C: CLOSED.**

## 6. Target D — `filetype`, `flags`, `reserved`

All three are raw little-endian u32 metadata in project V1. The specification explicitly says they do not
independently cause P25 rejection.

Thus arbitrary values in these three fields are accepted **at the Header64 validation layer** when every
other applicable project condition is valid. A later failure caused by the command-region or an accepted
command's own structural grammar remains a downstream grammar failure, not a Header64 field rejection.

A generic parser may not tighten this result by imposing its own semantic validity conditions.

**Target D: CLOSED.**

## 7. Target E — load-command-region anchor

Revision 17 defines exactly:

`MACHO_HEADER64_SIZE_V1 = 32`

`LOAD_COMMAND_REGION_START_V1 = 32`

`LOAD_COMMAND_REGION_END_V1 = 32 + sizeofcmds`

with all post-decode arithmetic in mathematical non-negative integers and with the required bound:

`LOAD_COMMAND_REGION_END_V1 <= selected_slice_length`.

Adversarial outcomes:

- `sizeofcmds = 0` gives region `[32,32)`;
- a huge u32 `sizeofcmds` is still added mathematically;
- if mathematical `32 + sizeofcmds` exceeds the selected slice, reject;
- bytes shaped like a command at offset 31 do not move the walker;
- bytes shaped like a command at offset 33 do not move the walker;
- only selected-slice offset 32 is normative.

**Target E: CLOSED.**

## 8. Target F — `ncmds` / `sizeofcmds`

The Header64 table supplies both values. The preserved global command law then requires both:

1. exactly `ncmds` commands are consumed; and
2. exact consumed command bytes equal `sizeofcmds`.

Consequences are single-valued:

| Construction | Project result |
|---|---|
| `ncmds=0, sizeofcmds=0` | valid empty command region when all other header/container rules pass |
| `ncmds=0, sizeofcmds>0` | reject: zero commands consume zero bytes, not the declared positive byte total |
| `ncmds>0, sizeofcmds=0` | reject: positive command count cannot be consumed from an empty region |
| one valid command but `ncmds=2` | reject: exact command count not met |
| valid command(s) leave trailing bytes inside declared `sizeofcmds` | reject: consumed byte total is not exact |
| command extends past `sizeofcmds` | reject: command interval leaves the declared region |

The global `cmdsize >= 8`, `cmdsize % 8 == 0`, in-region, consecutive-walk and row-specific structural
laws remain additionally applicable.

**Target F: CLOSED.**

## 9. Target G — FAT selected-slice origin

For FAT32/FAT64 input, outer FAT offsets identify a bounded immutable slice. Revision 17 then resets the
Header64 coordinate system to that slice:

- selected-slice-local byte 0 = Header64 origin;
- selected-slice-local byte 32 = load-command-region origin.

A selected ARM64 slice at nonzero outer-file offset is therefore parsed identically to an equivalent thin
byte window. Outer-file byte 0 or outer-file byte 32 cannot substitute for selected-slice-local 0/32.

**Target G: CLOSED.**

## 10. Target H — standalone thin origin

For a standalone supported thin input:

- file byte 0 = Header64 origin;
- file byte 32 = command-region origin.

No FAT-relative offset is introduced. After selecting the immutable byte window, standalone thin and FAT
selected-slice inputs feed the same Header64/command grammar.

**Target H: CLOSED.**

## 11. Target I — truncated / invalid header

Adversarial outcomes:

- 31-byte image beginning with exact supported `MH_MAGIC_64`: reject/fail P25;
- exactly 32 bytes with correct magic/CPU/subtype and `ncmds=0, sizeofcmds=0`: Header64 plus empty
  command-region grammar can pass;
- supported magic with later header fields missing: reject;
- selected FAT slice shorter than 32 after selecting an otherwise eligible ARM64 entry: reject;
- supported magic with invalid required CPU/subtype or invalid command-region bound: reject.

A supported-magic image with incomplete/invalid V1 header is never ordinary `NON_NATIVE`.

**Target I: CLOSED.**

## 12. Target J — M1R native recognition

M1R uses the common project-owned sequence:

`TABLE-MACHO-CONTAINER-SLICE-POLICY`
→ FAT selected-slice policy when applicable
→ `TABLE-MACHO-HEADER64-V1`
→ common load-command policy/structural grammar.

The M1R classification wrapper is also explicit:

- no listed magic: `NON_NATIVE`;
- listed rejected magic: `UNSUPPORTED_MACHO_CANDIDATE` and fail P25;
- listed supported magic + malformed container/header: `UNSUPPORTED_MACHO_CANDIDATE` and fail P25;
- only a fully valid project-owned supported native object can become `NATIVE_MEMBER`.

A dependency parser or generic Mach-O library therefore cannot create a second validity grammar or admit
an encoding the project rejects.

**Target J: CLOSED.**

## 13. Target K — preserved FAT grammar

I compared the Revision-16 and Revision-17 normative FAT outer-grammar surface. The complete FAT outer
grammar is byte-identical across the two frozen spec blobs on the reviewed section.

The preserved requirements remain:

- `nfat_arch >= 1`;
- `metadata_end = 8 + nfat_arch × entry_size`, with complete table inside file;
- every slice `size > 0`;
- every slice `offset >= metadata_end`;
- mathematical `offset + size <= file_length`;
- pairwise-disjoint half-open slice ranges;
- `align ∈ 0..63` and `offset mod 2^align == 0`;
- FAT64 `reserved == 0`;
- gaps and trailing bytes allowed/ignored;
- unrelated non-selected payload opaque after outer metadata/range/alignment validation;
- exactly one allowed ARM64 0/1 slice;
- selected inner raw CPU type/subtype exactly agrees with outer entry.

No Revision-17 regression was observed.

**Target K: CLOSED.**

## 14. Target L — numeric command policy

Fresh derivation from the frozen `TABLE-MACHO-LOAD-COMMAND-POLICY`:

- numeric policy rows: **54**;
- unique numeric values: **54**;
- accepted rows (`DEPENDENCY_EDGE` or `SUPPORTED_NONEDGE`): **43**;
- rejected rows: **11**;
- duplicate numeric values: **0**.

Unknown numeric command values remain `REJECT_UNSUPPORTED`. The `LC_REQ_DYLD` bit is not stripped
before lookup.

The numeric policy table is byte-identical to Revision 16 on the reviewed table surface.

**Target L: CLOSED.**

## 15. Target M — accepted ↔ structure bijection

I independently constructed:

`A = { numeric values classified DEPENDENCY_EDGE or SUPPORTED_NONEDGE }`

`S = { numeric values present in TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1 }`.

Fresh result:

- `|A| = 43`;
- `|S| = 43`;
- unique values in A = 43;
- unique values in S = 43;
- `A \ S = ∅`;
- `S \ A = ∅`;
- duplicate structure values = 0.

Therefore `A == S` exactly.

**Target M: CLOSED.**

## 16. Target N — existing accepted-command structural grammar

The complete 43-row `TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1` is byte-identical between the Revision-16
and Revision-17 frozen spec blobs on the reviewed table surface.

Spot checks confirm preservation of:

- global `u32 cmd / u32 cmdsize` prefix, minimum 8, 8-byte multiple, wholly-in-region,
  consecutive-walk, exact `ncmds`, exact `sizeofcmds`;
- `LC_SEGMENT_64`: fixed 72-byte base and exact
  `cmdsize = 72 + nsects × 80`;
- `LC_BUILD_VERSION`: fixed 24-byte base and exact
  `cmdsize = 24 + ntools × 8`;
- accepted `lc_str` commands: exact in-command offset, lossless UTF-8, required NUL, zero terminal
  padding;
- row-level zero-padding/reserved requirements;
- external-reference policy remains the closed `A` / `N/A` vocabulary.

The new Header64 grammar anchors these existing rules; it does not weaken them.

**Target N: CLOSED.**

## 17. Target O — same-byte rule

For M1R Python Domain-P subjects, the authoritative source image for SHA-256 identity,
container/slice parsing, load-command extraction and canonical materialization is the retained Census-A
immutable native byte image that survived Census-B stability validation. The Census-B comparison read
cannot replace it.

For frozen FFmpeg/FFprobe and later admitted non-system dependencies not represented by a Census-A image,
the existing rule still requires one verifier-owned immutable first read at admission. Every operation on
one source subject uses its governing immutable byte image.

For a FAT object, the selected slice is a byte window of that same immutable source image. Magic, Header64
fields, command-region bounds, command parsing and dependency extraction therefore cannot be sourced from
an alternate host read.

**Target O: CLOSED.**

## 18. Target P — parser-independent single-valued implementability

Given identical governing immutable bytes and the same project-defined invocation context
(standalone thin, FAT-selected slice, or M1R census classification), Revision 17 now fixes:

- container disposition;
- selected-slice origin;
- Header64 size, field offsets, widths and byte order;
- required CPU type/subtype;
- raw-field non-rejection policy;
- command-region start/end;
- exact `ncmds` / `sizeofcmds` consumption law;
- numeric command disposition;
- per-accepted-command structure;
- M1R native/non-native/unsupported-candidate classification;
- dependency extraction from the same immutable byte image.

A stricter or looser generic parser is explicitly non-normative. I found no remaining project-owned choice
that permits two conforming implementations to produce different header validity, command-region
coordinates, native classification or dependency inventory from the same governed bytes/context.

**Target P: SINGLE-VALUED — YES.**

## 19. Mechanical preservation summary

Fresh deterministic review results:

| Quantity / invariant | Result |
|---|---:|
| Header64 table rows | 8 |
| Header64 coverage | exact contiguous 0..31 bytes |
| Numeric load-command policy rows | 54 |
| Unique numeric policy values | 54 |
| Accepted numeric commands | 43 |
| Rejected numeric commands | 11 |
| Load-command structural rows | 43 |
| Unique structural numeric values | 43 |
| Policy duplicates | 0 |
| Structure duplicates | 0 |
| `A \ S` | empty |
| `S \ A` | empty |
| FAT outer grammar vs Revision 16 | byte-identical on reviewed normative section |
| Container encoding table vs Revision 16 | byte-identical |
| Numeric load-command policy table vs Revision 16 | byte-identical |
| 43-row structural table vs Revision 16 | byte-identical |

## 20. Finding register

**No findings.**

No adversarial construction produced a specification-supported divergence requiring any of:

- `MATERIAL_BLOCKER`;
- `NONBLOCKING`;
- `NEEDS_ARCHITECTURE_DECISION`.

Accordingly there is no repair-authority question to adjudicate in this lane.

## 21. Review-only negative execution ledger

```
RUNTIME_EVIDENCE_CLAIMED                 = NO
IMPLEMENTATION_AUTHORIZED                 = NO
IMPLEMENTATION_EXECUTED                   = NO
REMEDIATION_EXECUTED                      = NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED       = NO
HOST_SCAN_EXECUTED                        = NO
OTOOL_EXECUTED                            = NO
FILE_TOOL_EXECUTED                        = NO
HOMEBREW_EXECUTED                         = NO
PIP_EXECUTED                              = NO
DEPENDENCY_DOWNLOAD_EXECUTED              = NO
BUILD_SIGN_EXECUTED                       = NO
GENERATION_B_EXECUTED                     = NO
LIVE_STAGE_B_EXECUTED                     = NO
PROVIDER_MODEL_ACTIVITY                   = NO
PROTECTED_MEDIA_TOUCHED                   = NO
SPEC_MUTATED                              = NO
RULING_MUTATED                            = NO
PLAN_MUTATED                              = NO
```

## 22. Lane disposition

`LANE_VERDICT = PASS`

`RR16-3-F01 = CLOSED_BY_REVISION_17_ON_REVIEWED_SURFACE`

This is an independent design/specification review verdict only. It does not authorize implementation,
profile-freeze measurement, runtime policy, Generation B, live Stage B, provider/model activity, protected
media access, or Gate promotion.
