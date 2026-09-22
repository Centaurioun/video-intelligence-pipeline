# Gate-0 Revision-16 Independent Review — Moderator Convergence and Revision-17 Direction

Date: 2026-09-23

## 1. Frozen subject

Revision-16 review subject:

- commit: `948f726f144dc591eb7629ff417a199870b3bcbf`
- spec blob: `3f5afcee6fd001d692367cf75c4949efabf6af3a`

Revision-16 ruling:

- path: `docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md`
- blob: `b0a749b03cda474783d820fcfa26261378728fbd`

Frozen plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

## 2. Independently verified review lanes

### RR16-1

- branch/head: `review/gate0-rev16-r1-authority-c2-v1@ee13c979deb9f7a2a5d7e1ec8e4eda252886b980`
- memo blob: `60dc69c84a9964bf84ee91f065c3695f0bd99c0f`
- changed tracked path: only the authorized RR16-1 memo
- verdict: `PASS`
- material findings: none
- nonblocking findings: none
- architecture-decision findings: none

Accepted closed surfaces include formal authority/projection, three-phase authority separation,
Option-A/A2R/M1R fidelity at ruling level, C² no-amendment, graph/predicate/code mechanics,
P19/P20, evidence/profile-freeze lifecycle, frozen-plan integrity, and the corrected Revision-16
mechanical counts:

- Tier-1 adversarial rows = 249
- numeric load-command policy rows = 54
- accepted numeric commands = 43
- structural-validator rows = 43
- accepted↔structure set bijection closed

### RR16-2

- branch/head: `review/gate0-rev16-r2-m1r-runtime-v1@5d91dabf820402e14f4a8a1a5c83a77816af0f45`
- memo blob: `a446bf497d75887ed36c36e1adf28e8c1901a377`
- changed tracked path: only the authorized RR16-2 memo
- verdict: `BLOCKED`
- material findings:
  - `RR16-2-F01`
  - `RR16-2-F02`
- architecture-decision findings: none

### RR16-3

- branch/head: `review/gate0-rev16-r3-macho-structure-v1@eebb158d463bf4e529e622177080c2da5d290c26`
- final branch is two commits ahead / zero behind the frozen subject, but the aggregate tracked delta is
  still only the authorized RR16-3 memo path
- memo blob: `7bb51e7e18cef878413ecf5a020e10c90e9a5038`
- verdict: `BLOCKED`
- material finding:
  - `RR16-3-F01`
- architecture-decision findings: none

No review lane mutated the candidate spec, ruling, frozen plan, implementation code or authority records.

## 3. Moderator adjudication

All three new findings are accepted as real **specification-closure defects within existing approved
Option-A/A2R/M1R architecture**.

No new owner architecture choice is required.

C² amendment is not required.

Correct next action:

`ONE_EXCLUSIVE_REV17_REMEDIATION_AUTHOR`.

## 4. RR16-2-F01 — total symlink canonicalization

Revision 16 closes resolvable directory/file symlinks and dangling links but omits a normative terminal
state when canonical-target resolution itself fails, including a symlink cycle.

Revision 17 must define one total project-owned:

`PATH_CANONICALIZATION_V1`.

The resolver works only inside the already authorized bounded traversal.

For each encountered symlink:

1. obtain the symlink's own lstat-classified pathname without following it;
2. resolve symlink hops while maintaining a transient set of symlink pathname identities already visited
   by this resolution;
3. if a symlink pathname repeats, classify the result as `SYMLINK_CYCLE`;
4. a missing target/component is `DANGLING`;
5. permission/I/O failure, invalid path component, non-lossless path encoding, or any other inability to
   produce one canonical target is `CANONICALIZATION_FAILURE`;
6. only a uniquely resolved canonical regular-file or directory target is `RESOLVED`;
7. every result other than `RESOLVED` fails P25 and terminates the candidate closure attempt.

Directory symlink remains fail-closed and never traversed even when its canonical target is otherwise valid.

File-symlink scope law remains unchanged after successful resolution.

Do not rely on host-library-specific retry/ELOOP behavior as normative semantics.

Tier-1 must include:

- direct self-cycle;
- two-link cycle;
- longer cycle;
- permission/I/O canonicalization failure;
- dangling target;
- valid file target;
- valid directory target.

## 5. RR16-2-F02 — stable exhaustive population capture

Revision 16 defines exhaustive traversal but not a mechanical population-stability protocol.

Revision 17 must define:

`PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1`.

This is still a bounded M1R scan, not a host-wide filesystem snapshot and not full Python supply-chain
attestation.

### 5.1 Project-writer quiescence

For the closure-capture interval:

- no producer/build adapter/runtime-config actor may possess or invoke a project write capability to
  either authorized Python scan root;
- the verifier itself does not mutate either root during capture;
- project code that cannot prove this write-quiescent state fails eligibility.

This is an execution invariant for a future authorized implementation, not authorization to modify
permissions or filesystem state in this design turn.

External-host/root mutation is not claimed impossible; the census protocol below detects any mutation
visible to its two complete observations.

### 5.2 Census A

Perform one complete exhaustive traversal of both authorized roots under the already frozen lstat-first,
symlink, unsupported-object and path laws.

Build a transient **namespace census** containing every encountered pathname entry, not only native
members. Each namespace row contains exactly:

- scope tag;
- exact canonical root-relative UTF-8 pathname bytes;
- entry kind:
  - DIRECTORY
  - REGULAR_FILE
  - SYMLINK;
- for SYMLINK, exact raw link-target byte sequence plus the total
  `PATH_CANONICALIZATION_V1` result and, when RESOLVED, the exact canonical target identity.

No socket/FIFO/device/unsupported object may survive Census A; encountering one already fails.

For every REGULAR_FILE and every successfully resolved regular-file symlink target, inspect immutable
bytes under the one common Mach-O recognition law:

- if native member: retain the verifier-owned immutable first-read byte image and SHA-256;
- if ordinary non-native: record only `NON_NATIVE` classification for population-stability purposes;
- known unsupported Mach-O candidate: fail immediately.

The M1R manifest rows are derived from these Census-A native immutable byte images.

### 5.3 Census B

After all Census-A immutable native-member images have been captured, but BEFORE closure acceptance,
perform a second complete traversal of both roots using exactly the same enumeration, canonicalization and
classification laws.

Census B must independently reproduce the complete namespace census.

Require exact equality of the Census-A and Census-B namespace row sets.

Thus insertion, removal, rename, entry-kind change, symlink retargeting or root-scope relocation visible
between the two complete observations fails.

For every pathname that was a native member in Census A:

- Census B must classify the same canonical subject as native;
- re-read only for stability comparison;
- its SHA-256 must equal the Census-A immutable byte-image SHA-256.

For every Census-A ordinary REGULAR_FILE classified `NON_NATIVE`:

- Census B must again classify it `NON_NATIVE`;
- its ordinary non-native content need not be byte-identical.

Therefore pure-Python/data content mutation remains outside M1R unless it changes native classification,
while population and native-byte changes fail.

For every resolved symlink row, Census B must reproduce the same raw link-target bytes and same canonical
target identity.

Any Census-B canonicalization failure, unsupported object, unsupported Mach-O candidate or mismatch fails.

### 5.4 Successful logical capture

A successful M1R capture is the protocol-defined stable census result:

`Census_A_namespace == Census_B_namespace`

plus exact native-member classification/digest equality.

The design does NOT claim an impossible atomic historical filesystem snapshot.

Parsing, dependency closure and materialization continue to use only the retained Census-A immutable
native byte images. No later host-path read may alter those derived results.

A host mutation after the successful Census-B validation cannot alter the already captured dependency
inventory/materialized bytes. Any later runtime use of mutable roots is outside this specific manifest
derivation and remains subject to the separately governed execution plan.

Tier-1 must include:

- insertion into an already-enumerated directory between censuses;
- removal;
- rename;
- regular↔symlink type change;
- symlink retarget;
- native-byte mutation;
- non-native→native transition;
- native→non-native transition;
- pure-Python/non-native content mutation with unchanged namespace/native classification;
- Census A/B identical control.

This closes the owner-required deterministic bounded profile without expanding M1R to full file-content
integrity.

## 6. Domain-P consequence

Domain-P membership at one eligibility capture is derived only after
`PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1` succeeds.

The profile manifest remains the existing canonical native-member manifest; the namespace census itself is
transient validation material and is NOT a new retained evidence artifact or DAG node.

Do not retain raw census rows, absolute roots or symlink targets merely because the stability protocol uses
them.

## 7. RR16-3-F01 — exact project-owned mach_header_64 grammar

Revision 16 owns FAT grammar and accepted command structural grammar but omits the upstream selected-thin
header layout.

Revision 17 must add project-owned:

`TABLE-MACHO-HEADER64-V1`.

For the only supported thin format:

- container magic: `MH_MAGIC_64`;
- byte order: little-endian;
- selected-slice header length: exactly **32 bytes**;
- all offsets below are relative to the first byte of the selected thin slice.

Exact fields:

| Byte offset | Width | Field | V1 interpretation |
|---:|---:|---|---|
| 0 | 4 | magic | raw little-endian u32, must equal `0xfeedfacf` |
| 4 | 4 | cputype | raw little-endian u32, must equal `0x0100000c` |
| 8 | 4 | cpusubtype | raw little-endian u32, must be exactly 0 or 1 under existing subtype law |
| 12 | 4 | filetype | raw little-endian u32; decoded but no additional V1 semantic rejection |
| 16 | 4 | ncmds | raw little-endian u32 |
| 20 | 4 | sizeofcmds | raw little-endian u32 |
| 24 | 4 | flags | raw little-endian u32; decoded but no additional V1 semantic rejection |
| 28 | 4 | reserved | raw little-endian u32; decoded but no additional V1 semantic rejection |

This explicit non-rejection for `filetype`, `flags` and `reserved` is project-owned V1 behavior;
a generic parser's stricter validation of those fields is non-normative for P25.

Define:

- `MACHO_HEADER64_SIZE_V1 = 32`;
- `LOAD_COMMAND_REGION_START_V1 = 32`;
- `LOAD_COMMAND_REGION_END_V1 = 32 + sizeofcmds`, calculated in mathematical non-negative integers;
- require `LOAD_COMMAND_REGION_END_V1 <= selected_slice_length`;
- the global accepted-command walk begins exactly at byte offset 32 of the selected thin slice;
- it consumes exactly `ncmds` commands and exactly `sizeofcmds` bytes under the already accepted global
  command-region law.

For FAT input, selected-slice-local offset 0 is the header origin.

For standalone thin input, file offset 0 is the header origin.

No external parser/header definition may supply an alternative field offset, header length or command
region anchor.

M1R native-object recognition uses this exact same supported-header grammar. A file with supported magic
but truncated/invalid header fails eligibility rather than becoming an ordinary non-native file.

### Factual provenance

The moderator corroborated the field sequence against the public Apple XNU
`EXTERNAL_HEADERS/mach-o/loader.h` source. External sources remain factual references only; Revision 17
must copy all normative values above into the project-owned specification.

## 8. Preserved closed surfaces

Revision 17 must not regress:

- RR16-1 PASS;
- corrected 249 adversarial-row closure;
- 54 numeric-policy rows;
- 43 accepted commands;
- 43 structural-validator rows;
- accepted↔structure bijection;
- RR14 FAT outer grammar closure;
- all 43 accepted command structural rows;
- lc_str grammar;
- variable-layout grammar;
- external-reference policy;
- context-sensitive `@loader_path` / `@executable_path` / `@rpath`;
- fixed-point traversal;
- one-byte-image identity/parse/materialization;
- exact S4 key sets;
- generation-bound venv namespace;
- root disjointness;
- hardlink/path identity;
- FFmpeg coherent keg;
- system exclusion;
- optional registry empty;
- P19/P20;
- C² no-amendment;
- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- future profile-freeze separate authorization;
- later owner pinning;
- Generation-B blocked state;
- privacy/later-audit honesty;
- historical B1 non-live;
- `OD_1_B_ONLY`.

## 9. Current disposition

```
REV16_R1                               = PASS
REV16_R2                               = BLOCKED
REV16_R3                               = BLOCKED

RR16_2_F01                             = VALID_SPEC_CLOSURE
RR16_2_F02                             = VALID_SPEC_CLOSURE
RR16_3_F01                             = VALID_SPEC_CLOSURE

NEW_ARCHITECTURE_DECISION_REQUIRED     = NO
C2_AMENDMENT_REQUIRED                  = NO
NEXT_ACTION                            = ONE_EXCLUSIVE_REV17_REMEDIATION_AUTHOR

PYTHON_NATIVE_CLOSURE_BASELINE         = NOT_OBSERVED
GENERATION_B_ELIGIBILITY               = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED              = NO
IMPLEMENTATION_PLAN_MODIFICATION       = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED  = NO
VENV_PROVISIONING_AUTHORIZED           = NO
BUILD_SIGN_AUTHORIZED                  = NO
GENERATION_B_AUTHORIZED                = NO
LIVE_STAGE_B_AUTHORIZED                = NO
RUNTIME_POLICY_APPROVED                = NO
```
