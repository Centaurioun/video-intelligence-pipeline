# Gate-0 Revision-13 Independent Review — Moderator Convergence and A2R Runtime-Closure Options

Date: 2026-09-22

## 1. Frozen review subject

Revision-13 review subject:

- commit: `7360cfb98c619eb21850405c3da613906a595c0a`
- spec blob: `5c9749a591640bdbb7fe5966b1724621a25f883c`
- ruling blob: `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`

All four independent review branches were independently verified as exactly one commit ahead / zero behind the frozen subject and changing exactly their authorized memo path.

## 2. Lane adjudication

### RR13-1

- head: `135cc326bcf6c2d120f02888e41c940c6dddfa2b`
- memo blob: `d672952d36971419cd8ac8dd912bd966427fbed2`
- verdict: `PASS`

Accepted for authority, formal supersession, canonical projection, three-phase authority resolution, C², P19/P20 and core graph/predicate/code mechanics.

One mechanical echo in the memo is corrected by independent moderator verification: the Revision-13 Tier-1 adversarial matrix contains **78** data rows, not 73. This does not change the RR13-1 authority/C² verdict.

### RR13-2

- head: `55dcf0b37c95bd3d664e5a894a98b7f93e283028`
- memo blob: `8aa255c3c61279c020d0c188d374fb98ae4b3dde`
- verdict: `PASS`

`RR12-2-F01` is accepted as closed.

Finding `RR13-2-N01` is valid and nonblocking:

- author-final-verification says 73 adversarial rows;
- frozen `TABLE-TIER1-ADVERSARIAL-MATRIX` independently contains 78 data rows.

Historical author memo is not rewritten. Any successor author must derive the correct count freshly.

### RR13-3

- head: `29d89a7cafcf651d737931eb71b87eb9a13b0531`
- memo blob: `1740e438a748874f84c75fb1e05d26de64899cbb`
- verdict: `NEEDS_ARCHITECTURE_DECISION`

Accepted findings:

- `RR13-3-AD-01` — exact Python runtime-closure eligibility is not mechanically defined;
- `RR13-3-AD-02` — exact FFmpeg/ffprobe coherent installation-root identity is not mechanically defined;
- `RR13-3-F01` — S4 A2R echo completeness is not a closed required schema.

`RR13-3-F01` is specification-level and requires no new owner choice after the architecture questions are resolved.

### RR13-4

- head: `5efb58a42c688437a8b2986fa22b403adb25a461`
- memo blob: `d805632fe981519819add28072a16275500fd1d5`
- verdict: `BLOCKED`

Accepted material findings:

- `RR13-4-F01` — native arm64 slice applicability and fat-container structural validity remain under-specified;
- `RR13-4-F02` — “unknown command that semantically introduces a dependency” is not a mechanical classifier.

These are specification-level closure defects inside already-approved Option A / A2R and do not require a new owner architecture choice.

Accepted closed surfaces include context-sensitive `@executable_path`, `@loader_path`, `@rpath`, fixed-point traversal, same-byte identity/parse/materialization, system exclusion, empty optional registry, global de-dup/family/order, privacy and later-audit honesty.

## 3. External format-reference verification

Static Apple XNU header evidence independently supports RR13-4's narrow parser findings:

- `CPU_SUBTYPE_ARM64_ALL = 0`;
- `CPU_SUBTYPE_ARM64_V8 = 1`;
- `CPU_SUBTYPE_ARM64E = 2`;
- ARM64 subtype feature bits exist;
- `LC_REQ_DYLD = 0x80000000` and unknown commands carrying the bit are required to be understood by dyld for correct execution;
- Apple headers also contain historical load-like commands such as `LC_LOADFVMLIB`.

This format evidence is rationale only, not project authority. The successor specification must be self-contained.

## 4. Scope of the remaining owner decision

The already approved architecture tokens remain:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`

They are not reopened.

The remaining architecture question is narrower:

> What exact mechanical identity makes a future existing Python runtime closure eligible under A2R, and what exact mechanical identity proves FFmpeg/ffprobe are one coherent installation subject?

The answer must preserve:

- producer non-selectability;
- no automatic toolchain drift;
- no dependency installation authorization;
- no host-wide/open-ended scan as authority;
- no new raw-host retained evidence merely for convenience;
- no claim that historical Stage-A measurements are future Generation-B event evidence.

## 5. Architecture alternatives

### Option M1 — permission-shaping native runtime closure digest + canonical FFmpeg keg root — RECOMMENDED

Token:

`G0-A2R-M1-NATIVE-CLOSURE-DIGEST-KEG-ROOT-V1`

#### M1-A — Python closure semantics

Clarify that the A2R “runtime closure” in this Evidence-DAG design is the **permission-shaping native runtime closure**, not a byte-for-byte software-supply-chain attestation over every pure-Python/data/cache file.

The closure contains every canonical regular Mach-O object inside the two exact authorized Python domains:

1. the canonical Homebrew `python@3.14` base-runtime root associated with the frozen CPython 3.14.7 interpreter;
2. the eligible existing run-scoped virtual-environment root associated with the frozen dependency lock.

The verifier uses a deterministic bounded scan of only those two authorized roots. This is not an open-ended host scan.

For each native object, build a transient canonical manifest row from at least:

- scope tag: `BASE_RUNTIME` or `RUN_SCOPED_VENV`;
- canonical root-relative UTF-8 path;
- SHA-256 of exact file bytes.

Canonicalized source targets outside the two authorized Python roots are not members of the Python closure and must instead satisfy another existing domain rule or fail.

Rows are sorted bytewise and serialized under a closed format:

`PYTHON_NATIVE_RUNTIME_CLOSURE_V1`.

The authority baseline is:

- manifest SHA-256;
- member count;
- format/version token.

No raw manifest, absolute host path, personal path or runtime bytes need be durably retained by Gate-0.

#### M1-B — baseline availability

The current repository does **not** contain a measured `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` baseline digest.

Therefore it must remain `NOT_OBSERVED` rather than fabricated.

Revision-14 design may define the mechanism and state:

- Generation B is ineligible while the required A2R native-closure baseline is absent;
- establishing the baseline requires a separate later owner-authorized local profile-freeze measurement;
- that future action does not authorize Generation B, signing, live Stage B, network/provider activity, dependency download or protected-media work;
- a later narrow owner-approved seed-profile record pins the measured digest/count.

At Generation-B eligibility time, the verifier recomputes the exact same native-closure manifest from the eligible existing runtime and requires exact digest/count equality with the pinned profile.

This closes post-profile insertion/removal/mutation of a permission-shaping Mach-O object without expanding A2R into full Python-package supply-chain attestation.

Pure-Python/data-file byte integrity remains outside this dependency-entitlement seed-authority contract. Such files cannot create new static Mach-O graph seeds merely by changing bytes. Any future requirement for full Python software-supply-chain attestation would be a separately justified architecture scope expansion.

#### M1-C — Python graph seeds and Domain P

Every native object in the verified frozen native-closure manifest is an authorized Python-family graph seed.

Domain P membership for dependency-entitlement purposes is therefore not lexical “anything in the venv.” It is:

- the authorized A2R Python roots for fixed-root materialization; and
- the native closure / graph-derived identities admitted under the frozen closure digest.

An injected native object changes the closure digest and makes the generation ineligible.

#### M1-D — FFmpeg / FFprobe coherent installation subject

Define:

`HOMEBREW_FFMPEG_KEG_ROOT_V1`.

After canonical realpath resolution, FFmpeg and FFprobe must structurally resolve as:

- `/opt/homebrew/Cellar/ffmpeg/<keg-id>/bin/ffmpeg`
- `/opt/homebrew/Cellar/ffmpeg/<same-keg-id>/bin/ffprobe`

The canonical root:

`/opt/homebrew/Cellar/ffmpeg/<keg-id>`

is the event-time coherent installation subject/root.

Both executable bytes must additionally satisfy the already-frozen A2R version/architecture/digest requirements.

The root rule is a **coherence identity**, not a new automatic-version authority. Different executable bytes still fail A2R. Copies outside the canonical `ffmpeg` Cellar formula domain fail. The historical exact keg path need not be fabricated or retrospectively inferred.

#### Why M1 is recommended

- directly targets the permission-shaping threat that caused A2R;
- prevents injected native modules from enlarging dependency permissions;
- avoids turning Gate-0 into a full Python software-supply-chain attestation system;
- avoids relying on mutable installed `.dist-info/RECORD` metadata alone;
- does not require the original Stage-A wheelhouse to remain available forever;
- allows a clean future run-scoped runtime at a different absolute path once its native closure is explicitly profile-frozen;
- retains fail-closed honesty today because the closure digest is currently `NOT_OBSERVED`.

### Option M2 — full Python runtime-tree content digest

Freeze a deterministic content manifest covering essentially every file/symlink in the Homebrew Python runtime and run-scoped venv.

**Advantage:** strongest byte-level environment identity.

**Disadvantages:** expands the current entitlement-design problem into full software-supply-chain integrity; generated caches/metadata and legitimate runtime churn need extra normalization/sealing rules; substantially larger review and implementation surface.

Reconsider only if project authority later requires full runtime software integrity rather than permission-set seed authority.

### Option M3 — wheel/RECORD reconstruction

Require local exact hash-pinned wheels, reconstruct expected installation contents, and compare the installed runtime against wheel contents/RECORD data.

**Advantages:** strong package-to-lock provenance.

**Disadvantages:** requires durable or pre-entry availability of exact wheel artifacts; must model installer transformations; does not by itself close the Homebrew base Python runtime; materially increases package-manager-specific machinery.

Reconsider if a future software-supply-chain gate explicitly requires lock-to-install artifact provenance.

## 6. Moderator recommendation

Recommend owner approval of:

`G0-A2R-M1-NATIVE-CLOSURE-DIGEST-KEG-ROOT-V1`.

This is a narrow refinement under A2R, not a reopening of Option A.

## 7. Specification-only corrections after owner decision

The next successor can close the remaining non-owner findings without further architecture choice.

### RR13-3-F01 — closed S4 A2R echo schema

Define one complete required S4 A2R echo vocabulary. Missing, extra, wrong-type or conflicting fields fail. Echoes remain non-authoritative.

The schema must cover all profile identities actually required by the selected M1/A2R design, including the later pinned Python native-closure profile id/digest/count once available and the FFmpeg coherent-keg identity token.

### RR13-4-F01 — deterministic native slice / fat-container policy

Use a self-contained parser contract.

At minimum:

- only explicitly supported fat-container encodings are valid;
- validate the entire fat architecture table before slice selection;
- table and every declared slice range must be in-bounds with integer-overflow rejection;
- declared slice ranges must not overlap;
- alignment claims must be mechanically validated;
- for `CPU_TYPE_ARM64`, support only a closed subtype policy;
- recommended initial subtype set: exact no-feature-bit `CPU_SUBTYPE_ARM64_ALL (0)` and `CPU_SUBTYPE_ARM64_V8 (1)`;
- `CPU_SUBTYPE_ARM64E (2)`, feature-bit variants and every other/unknown subtype fail absent later authority;
- exactly one supported arm64 slice is required;
- zero or more than one supported arm64 slice fails;
- unrelated architecture slices are validated structurally but never contribute dependency edges.

The successor must not use an undefined word such as “applicable” to delegate subtype preference to a parser library.

### RR13-4-F02 — closed numeric load-command policy

Replace:

“unknown/future command that semantically introduces a dependency”

with a parser-independent closed policy.

Define a self-contained:

`MACHO_LOAD_COMMAND_POLICY_V1`

mapping exact numeric command values to one of:

- `DEPENDENCY_EDGE`;
- `SUPPORTED_NONEDGE`;
- `REJECT_UNSUPPORTED`.

The five already selected dylib commands remain dependency edges.

Historical path-loading forms such as `LC_LOADFVMLIB` may be explicitly `REJECT_UNSUPPORTED` rather than silently ignored.

Every command value not present in the closed table is `REJECT_UNSUPPORTED`, regardless of whether the current parser recognizes a semantic name.

Thus parser/header version cannot turn the same bytes into PASS on one implementation and fail on another.

The successor should enumerate the complete V1 numeric table in the specification itself. External Apple headers are explanatory evidence only, not runtime authority.

### RR13-2-N01

Correct future author-side bookkeeping to the independently verified Revision-13 adversarial-matrix count of **78**. Do not rewrite the historical Revision-13 author memo.

## 8. Current disposition

```
REV13_R1                               = PASS
REV13_R2                               = PASS
RR13_2_N01                             = VALID_NONBLOCKING
REV13_R3_AD01                          = VALID_OWNER_DECISION_REQUIRED
REV13_R3_AD02                          = VALID_OWNER_DECISION_REQUIRED
REV13_R3_F01                           = VALID_SPEC_BLOCKER
REV13_R4_F01                           = VALID_SPEC_BLOCKER
REV13_R4_F02                           = VALID_SPEC_BLOCKER
REV13_ADVERSARIAL_ROW_COUNT            = 78
OPTION_A_REOPENED                      = NO
A2R_REOPENED                           = NO
RECOMMENDED_REFINEMENT                 = G0-A2R-M1-NATIVE-CLOSURE-DIGEST-KEG-ROOT-V1
PYTHON_NATIVE_CLOSURE_BASELINE         = NOT_OBSERVED
NEW_ARCHITECTURE_DECISION_REQUIRED     = YES
NEXT_ACTION                            = OWNER_DECISION_ON_A2R_M1
IMPLEMENTATION_AUTHORIZED              = NO
IMPLEMENTATION_PLAN_MODIFICATION       = NO
BUILD_SIGN_AUTHORIZED                  = NO
GENERATION_B_AUTHORIZED                = NO
LIVE_STAGE_B_AUTHORIZED                = NO
RUNTIME_POLICY_APPROVED                = NO
```
