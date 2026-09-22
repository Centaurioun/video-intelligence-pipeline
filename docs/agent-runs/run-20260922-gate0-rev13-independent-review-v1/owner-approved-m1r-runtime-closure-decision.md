# Gate-0 RR13 Convergence — Owner-Approved M1R Runtime-Closure Decision

Date: 2026-09-22

## 1. Decision identity and scope

- `decision_record_id = GATE0-RR13-M1R-RUNTIME-CLOSURE-OWNER-DECISION-2026-09-22`
- `record_class = OWNER_APPROVED_DESIGN_DIRECTION`
- `authority = EXPLICIT_USER_OWNER_APPROVAL_ARCHITECTURE_SPECIFICATION_ONLY`
- `authority_evidence_class = DURABLY_RECORDED_OWNER_DECISION+REPOSITORY_RESOLVABLE`
- `architecture_token = G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`
- `implementation_authorized = false`
- `implementation_plan_modification_authorized = false`
- `profile_freeze_measurement_authorized = false`
- `runtime_policy_approved = false`
- `build_sign_authorized = false`
- `generation_b_authorized = false`
- `live_stage_b_authorized = false`
- `provider_model_activity_authorized = false`
- `dependency_download_authorized = false`
- `protected_media_authorized = false`
- `gate_promotion_authorized = false`

This decision refines, but does not reopen:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`

## 2. Explicit owner approval

The owner explicitly approved:

> `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1` onaylıyorum

This approval is architecture/specification authority only.

It does not authorize implementation, profile-freeze measurement, runtime provisioning,
dependency installation, `otool`, signing, Generation B, live Stage B, provider/model activity,
protected/archive media, Gate promotion, or implementation-plan execution.

## 3. Triggering review state

Revision-13 review subject:

- commit: `7360cfb98c619eb21850405c3da613906a595c0a`
- spec blob: `5c9749a591640bdbb7fe5966b1724621a25f883c`

Moderator convergence:

- commit: `37dbf2761f4ebfd59f129371d3eb5567b3e21cfa`
- path: `docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/moderator-convergence-and-a2r-runtime-closure-options.md`
- blob: `788e4e04a6c918b1fa48a44098254349bdfe950f`

Independent review state:

- RR13-1: PASS
- RR13-2: PASS, with one nonblocking bookkeeping correction
- RR13-3: architecture decisions `RR13-3-AD-01`, `RR13-3-AD-02` plus specification blocker `RR13-3-F01`
- RR13-4: specification blockers `RR13-4-F01`, `RR13-4-F02`
- Revision-13 Tier-1 adversarial matrix actual data-row count: 78
- C² amendment not required

## 4. M1R purpose

A2R already freezes the eligible Python/lock and FFmpeg/ffprobe identities.

M1R closes the remaining mechanical ambiguity about:

1. what exact Python runtime surface is security-significant for dependency-entitlement authority;
2. how that surface is content-identified without expanding Gate-0 into full Python software-supply-chain attestation;
3. what exact coherent installation subject proves the frozen FFmpeg/ffprobe pair belongs to one authorized toolchain installation.

The design target is the **permission-shaping native runtime surface**, not every Python/data/cache file.

## 5. M1R Python root derivation

### 5.1 Authorized base-runtime root

The frozen A2R interpreter remains:

- CPython `3.14.7`
- native `arm64`
- Homebrew formula lineage `python@3.14`
- executable SHA-256
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`

The authorized base-runtime root is derived mechanically from the exact canonical
resolved interpreter subject, not from an arbitrary caller path.

For the current frozen lineage, the interpreter must canonically reside under:

`/opt/homebrew/Cellar/python@3.14/<versioned-keg>/...`

and the canonical `python@3.14/<versioned-keg>` Cellar directory containing that exact
authorized interpreter is the base-runtime root.

The versioned-keg root is a coherence/provenance boundary, not an automatic version selector.
The executable must still satisfy every frozen A2R version/architecture/digest requirement.

A copy of identical interpreter bytes outside the canonical `python@3.14` Cellar formula domain
does not instantiate the authorized base runtime.

### 5.2 Eligible run-scoped virtual-environment root

A run-scoped virtual environment root is eligible only when all of the following hold:

1. it is a verifier-controlled run-scoped root for the candidate generation;
2. its interpreter entrypoint resolves to the exact frozen A2R base interpreter subject;
3. it is associated with the exact frozen dependency-lock identity:
   - path `requirements/gate0-macos-stage-a.lock`
   - SHA-256 `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
4. it passes the native-closure baseline rule below once that baseline exists;
5. the absolute run-scoped path itself grants no authority and is not a reusable historical identity.

The historical Stage-A personal/run-scoped venv path remains historical evidence only and is not
the reusable future root.

## 6. Permission-shaping Python native closure

Define:

`PYTHON_NATIVE_RUNTIME_CLOSURE_V1`.

Its scope is exactly the native Mach-O surface capable of shaping dependency-entitlement permissions.

The verifier performs a deterministic bounded scan of only:

1. the exact authorized base-runtime root; and
2. the exact eligible run-scoped virtual-environment root.

This bounded scan is not an open-ended host scan.

### 6.1 Scan boundary rules

- do not follow directory symlinks to expand the scan outside the two authorized roots;
- canonicalize each candidate before membership classification;
- an object canonically outside both roots is not a Python-closure member;
- such an external dependency may only be admitted through another separately authorized domain rule;
- only canonical regular-file native Mach-O objects are closure members;
- native-object recognition is based on the governed Mach-O byte format, not merely filename suffixes such as `.so` or `.dylib`;
- pure-Python files, data files, metadata, caches and other non-Mach-O files are outside this closure contract.

This exclusion is deliberate: M1R is not a full Python software-supply-chain attestation system.

## 7. Canonical closure manifest

For each admitted Python native Mach-O object, construct a transient canonical row:

- scope tag: exactly `BASE_RUNTIME` or `RUN_SCOPED_VENV`;
- canonical UTF-8 root-relative path;
- SHA-256 of the exact immutable bytes used for recognition/inspection.

Rows are sorted by:

1. scope tag bytewise;
2. canonical root-relative UTF-8 path bytewise;
3. SHA-256 lowercase hexadecimal bytewise.

Duplicate canonical rows are forbidden.

The closed serialization format token is:

`PYTHON_NATIVE_RUNTIME_CLOSURE_V1`.

The profile identity is exactly:

- format token;
- member count;
- SHA-256 of the canonical serialized manifest.

The raw manifest, absolute source roots, personal paths and native file bytes are not durable
Gate-0 evidence merely by virtue of this design.

## 8. Baseline state and evidence discipline

The current repository contains no measured authoritative
`PYTHON_NATIVE_RUNTIME_CLOSURE_V1` baseline digest/member count.

Therefore:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

must remain true.

No digest/count may be fabricated, inferred from the lock file, reconstructed from historical Stage-A
prose, or silently upgraded from prior evidence.

Revision-14 may fully specify the mechanism, tests and evidence schema while the baseline remains absent.

Until a later owner-authorized local profile-freeze measurement establishes the real native-closure
manifest digest/count and a later narrow owner-approved seed-profile record pins those measured values:

`GENERATION_B_ELIGIBILITY = BLOCKED`

for the M1R baseline prerequisite.

## 9. Future profile-freeze measurement boundary

Establishing the missing Python native-closure baseline is a future separate operation.

It requires explicit later owner authorization.

That future authorization is NOT implied by this decision and must not be conflated with:

- Generation B authorization;
- signing;
- live Stage B;
- provider/model calls;
- dependency installation/download;
- protected/archive media;
- Gate promotion.

A compliant future profile-freeze measurement would:

1. inspect only the already-authorized local Python roots;
2. construct `PYTHON_NATIVE_RUNTIME_CLOSURE_V1`;
3. report the measured digest/member count as MEASURED evidence;
4. retain only the separately authorized durable evidence projection;
5. require a later narrow owner-approved seed-profile record to make the measured value authoritative for Generation-B eligibility.

## 10. Generation-B eligibility under M1R

Once a later owner-approved baseline exists, event-time eligibility recomputes the exact
`PYTHON_NATIVE_RUNTIME_CLOSURE_V1` profile and requires exact equality of:

- format token;
- member count;
- manifest SHA-256.

Insertion, removal, relocation within the root, replacement or byte mutation of a permission-shaping
native object changes the profile and fails closed.

The frozen dependency-lock identity remains separately required.

The lock proves the authorized package-policy input. The native-closure profile proves the measured
permission-shaping installed native surface. Neither is silently treated as full package-artifact
supply-chain attestation.

## 11. Domain P under M1R

Domain P is no longer lexical “anything under the venv”.

For dependency-entitlement purposes it consists only of:

1. the exact authorized Python base/run-scoped roots as bounded scan containers; and
2. native identities present in the verified frozen M1R native-closure profile plus lawful
   graph-derived dependencies admitted through existing domain rules.

An injected native Mach-O object changes the closure identity and makes the generation ineligible.

A pure-Python/data-file mutation does not by itself create a new static Mach-O dependency seed under
this contract. If future authority requires full Python runtime integrity, that is a separate architecture
scope expansion.

## 12. FFmpeg / FFprobe coherent installation identity

Define:

`HOMEBREW_FFMPEG_KEG_ROOT_V1`.

After canonical realpath resolution, the frozen A2R binaries must structurally resolve as:

- `/opt/homebrew/Cellar/ffmpeg/<keg-id>/bin/ffmpeg`
- `/opt/homebrew/Cellar/ffmpeg/<same-keg-id>/bin/ffprobe`

The canonical root:

`/opt/homebrew/Cellar/ffmpeg/<keg-id>`

is the event-time coherent installation subject/root.

Both executables must additionally satisfy all existing frozen A2R constraints:

### FFmpeg

- version `9.0.1`
- native `arm64`
- SHA-256
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`

### FFprobe

- version `9.0.1`
- native `arm64`
- SHA-256
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`

The common keg root is a coherence identity, not an automatic version authority.

Therefore:

- exact-byte copies outside the canonical `ffmpeg` Cellar formula domain fail;
- FFmpeg/ffprobe from different keg roots fail;
- mutable `/opt/homebrew/opt/ffmpeg` aliases are locators only;
- Homebrew upgrade/relink drift does not automatically update authority;
- different executable bytes still fail A2R.

The historical exact keg-id need not be fabricated or retrospectively inferred.

## 13. RR13-3-F01 successor requirement

Revision-14 must define one closed required S4 A2R/M1R echo schema.

Missing, extra, wrong-type or conflicting required echo fields fail.

Echoes remain non-authoritative.

The schema must cover every profile identity actually required by A2R/M1R, including:

- frozen Python version/architecture/formula/executable identity;
- frozen lock identity;
- Python native-closure format/digest/member count state;
- FFmpeg version/architecture/executable identity;
- FFprobe version/architecture/executable identity;
- coherent FFmpeg keg-root identity token/derived root;
- native architecture;
- optional-seed registry identity.

While the Python native-closure baseline is NOT_OBSERVED, the closed schema must represent that
availability state explicitly rather than inventing a digest/count.

## 14. RR13-4 parser corrections — no new owner choice

These remain specification corrections inside already-approved Option A/A2R/M1R.

### 14.1 Native slice and fat-container policy

Revision-14 must replace vague “applicable arm64 slice” wording with a closed parser contract.

At minimum:

- only explicitly enumerated Mach-O container encodings are supported;
- unrecognized container magic/endianness is `REJECT_UNSUPPORTED`;
- validate the full fat architecture table before selecting a slice;
- reject integer overflow;
- require every declared slice range in-bounds;
- reject overlapping declared slice ranges;
- validate declared alignment mechanically;
- unrelated architecture slices are structurally validated but contribute no dependency edges;
- for `CPU_TYPE_ARM64`, initial accepted subtypes are exactly:
  - `CPU_SUBTYPE_ARM64_ALL = 0`
  - `CPU_SUBTYPE_ARM64_V8 = 1`
- accepted subtype values must carry no unapproved feature bits;
- `CPU_SUBTYPE_ARM64E = 2`, feature-bit variants and every other/unknown subtype are rejected absent later design authority;
- exactly one supported arm64 slice is required.

### 14.2 Closed numeric load-command policy

Define:

`MACHO_LOAD_COMMAND_POLICY_V1`

as a complete self-contained table of exact numeric command values handled by the V1 parser contract.

Each enumerated command maps to exactly one of:

- `DEPENDENCY_EDGE`
- `SUPPORTED_NONEDGE`
- `REJECT_UNSUPPORTED`

The already-approved dylib-reference commands remain dependency edges.

Known identity/search/dylinker commands receive explicit non-edge or reject dispositions as appropriate.

Historical unsupported load-like forms may be explicitly `REJECT_UNSUPPORTED`.

Every command numeric value not in the V1 table is automatically:

`REJECT_UNSUPPORTED`

without asking whether the parser/library considers it semantically dependency-bearing.

External Apple headers may support rationale, but the project specification itself owns the normative numeric table.

## 15. RR13-2-N01

Revision-13 historical author verification remains unchanged.

The actual Revision-13 adversarial matrix contains:

`78`

data rows.

Revision-14 must derive its own finished matrix count mechanically and must not inherit 73.

## 16. Rejected alternatives / reconsideration triggers

### Full runtime-tree digest

Rejected for current Gate-0 scope.

Reconsider only if project authority later requires full Python runtime software-integrity attestation,
not merely permission-shaping dependency authority.

### Wheel/RECORD reconstruction

Rejected for current Gate-0 scope.

Reconsider if a later supply-chain gate explicitly requires lock-to-installed-artifact provenance and
exact wheel availability/installer transformations are intentionally governed.

### Mutable/current runtime acceptance

Rejected. An existing runtime does not become eligible merely because it uses the right version labels,
is locally present, or is selected by producer/runtime configuration.

### Runtime loader trace

Still rejected as dependency authority.

## 17. Successor requirements

The next successor must:

- preserve `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
- preserve `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
- encode `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`;
- close `RR13-3-AD-01`;
- close `RR13-3-AD-02`;
- close `RR13-3-F01`;
- close `RR13-4-F01`;
- close `RR13-4-F02`;
- preserve RR13-1 and RR13-2 PASS surfaces;
- preserve `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`;
- preserve historical B1 as non-live future evidence;
- preserve `OD_1_B_ONLY`;
- keep C² unchanged unless a new independently demonstrated contradiction requires owner escalation;
- add no new DAG node merely for runtime closure;
- add no raw host-runtime retained artifact;
- keep the frozen implementation plan byte-unchanged;
- leave `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- keep Generation-B eligibility blocked on that missing future baseline;
- claim no runtime evidence from design/test obligations.

## 18. Current disposition

```
REV13_R1                              = PASS
REV13_R2                              = PASS
RR13_2_N01                            = VALID_NONBLOCKING
RR13_R3_AD01                          = OWNER_DECIDED_BY_M1R
RR13_R3_AD02                          = OWNER_DECIDED_BY_M1R
RR13_R3_F01                           = FIX_IN_REV14
RR13_R4_F01                           = FIX_IN_REV14
RR13_R4_F02                           = FIX_IN_REV14
DEPENDENCY_ARCHITECTURE               = G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
SEED_AUTHORITY                        = G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1
RUNTIME_CLOSURE_REFINEMENT            = G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1
PYTHON_NATIVE_CLOSURE_BASELINE         = NOT_OBSERVED
GENERATION_B_ELIGIBILITY               = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
NEW_ARCHITECTURE_DECISION_REQUIRED    = NO
NEXT_ACTION                           = ONE_EXCLUSIVE_REV14_REMEDIATION_AUTHOR
IMPLEMENTATION_AUTHORIZED             = NO
IMPLEMENTATION_PLAN_MODIFICATION      = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED = NO
BUILD_SIGN_AUTHORIZED                 = NO
GENERATION_B_AUTHORIZED               = NO
LIVE_STAGE_B_AUTHORIZED               = NO
RUNTIME_POLICY_APPROVED               = NO
```
