# Gate-0 Revision-17 Independent Review — Moderator Convergence and Revision-18 Direction

Date: 2026-09-23

## 1. Frozen subject

Revision-17 review subject:

- commit: `dc861c25600335c5b23fc7b09ea4fec51ef34144`
- spec blob: `6be127319148c38aa8ebcbeb07055eff932e96e4`

Revision-17 ruling:

- path: `docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md`
- blob: `2aaa56f0e3fc911321a558c36c00787d0e280a6b`

Frozen implementation plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

## 2. Independently verified review lanes

### RR17-1

- branch/head: `review/gate0-rev17-r1-authority-c2-v1@c4abb77e957de9fcedfb3f075d17a303fd63def9`
- memo blob: `8febd9b8c8aabc5e86f70e6803cd6a7ab677de70`
- aggregate delta from subject: exactly one authorized memo path
- verdict: `PASS`
- material findings: none
- nonblocking findings: none
- architecture-decision findings: none

Accepted closed surfaces include:

- formal successor authority and canonical projection;
- candidate / separately pinned / future-controller separation;
- Option-A/A2R/M1R authority fidelity;
- C² amendment not required;
- graph/predicate/failure-code/reference closure;
- P19 = 4;
- P20 = 2;
- profile-freeze/evidence lifecycle;
- privacy/later-audit honesty;
- frozen-plan integrity;
- Tier-1 adversarial matrix rows = 289;
- numeric command policy = 54;
- accepted commands = 43;
- structural rows = 43;
- accepted↔structure bijection = closed;
- Mach-O header rows = 8.

### RR17-2

- branch/head: `review/gate0-rev17-r2-stable-census-v1@970aed4566f291d3f4a5b4560af0d56f3b91b9b1`
- memo blob: `495050d1ac7f223322ebb0b82758f540f1dedd53`
- aggregate delta from subject: exactly one authorized memo path
- verdict: `BLOCKED`
- material findings:
  - `RR17-2-F01`
  - `RR17-2-F02`
- architecture-decision findings: none

Accepted already-closed surfaces from this lane include:

- ordinary static-cycle detection;
- directory-symlink fail-closed law;
- resolved-file cross-root scope law;
- project-writer quiescence;
- exhaustive census traversal when it terminates;
- namespace-row grammar;
- Census-A/B equality model;
- native-byte stability;
- post-census Census-A immutable-image binding;
- privacy/non-retention;
- producer non-selection;
- current baseline NOT_OBSERVED honesty.

### RR17-3

- branch/head: `review/gate0-rev17-r3-macho-header-v1@0e953d185a5550aa5e7a2787b6d24a1a9dee3fa0`
- memo blob: `b47f7a42fbc3fa5c2785aa01d3463539c8a16f78`
- aggregate delta from subject: exactly one authorized memo path
- verdict: `PASS`
- material findings: none
- nonblocking findings: none
- architecture-decision findings: none

Accepted closed:

- exact 8-row / 32-byte `TABLE-MACHO-HEADER64-V1`;
- magic/endian policy;
- CPU type/subtype;
- raw filetype/flags/reserved policy;
- load-command-region anchor at selected-slice offset 32;
- ncmds/sizeofcmds closure;
- FAT slice-local origin;
- standalone-thin origin;
- truncated-header fail-closed behavior;
- native-object Header64 recognition;
- FAT outer grammar;
- 54/43/43 command closure;
- same-byte/context semantics;
- single-valued header/parser implementability.

No reviewer mutated the frozen candidate, ruling, plan or implementation code.

## 3. Overall adjudication

Revision 17 is NOT ready for final owner design approval because RR17-2 established two material specification defects.

Both findings are valid specification-closure defects inside already approved:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`

No new owner architecture choice is required.

C² amendment is not required.

Correct next action:

`ONE_EXCLUSIVE_REV18_REMEDIATION_AUTHOR`.

## 4. RR17-2-F01 — total resolver requires a project-owned finite progress bound

Revision 17 defines a finite result vocabulary and cycle detection for repeated symlink pathname identities, but a changing external/root observation history can continuously present new symlink pathname identities. The project currently owns no finite progress bound for one resolver invocation.

Revision 18 must add a project-owned hard hop budget:

`PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32`.

This is a project normative constant. Apple/Darwin's public `MAXSYMLINKS = 32` may be cited only as factual/rationale corroboration; the project constant itself is normative and must not be dynamically inherited from the host.

### Exact semantics

For one `PATH_CANONICALIZATION_V1` invocation:

1. initialize:
   - `symlink_hops = 0`;
   - transient visited symlink-pathname set = empty;
2. before expanding one observed symlink target:
   - if `symlink_hops == 32`, terminate immediately with
     `CANONICALIZATION_FAILURE_HOP_LIMIT`;
3. otherwise:
   - increment `symlink_hops` by exactly one;
   - evaluate the symlink pathname against the existing visited-identity rule;
   - repeated pathname still returns `SYMLINK_CYCLE`;
   - otherwise continue the existing deterministic component/target resolution;
4. every terminal host observation error remains mapped into the existing fail-closed result partition;
5. `CANONICALIZATION_FAILURE_HOP_LIMIT` is a failure subtype of the existing
   `CANONICALIZATION_FAILURE` result family for P25/failure-code purposes and does NOT require a new DAG node or new global evidence class.

Thus no resolver invocation can expand more than 32 symlinks, even under continuously mutating external/root observations.

No host `realpath`/ELOOP/MAXSYMLINKS behavior supplies authority. A host may be stricter operationally, but a conforming implementation must enforce the project-owned 32-hop ceiling itself.

### Required falsifiers

- 31-hop acyclic regular-file resolution: allowed to continue to ordinary final classification;
- exactly 32 expanded symlinks followed by a regular target: allowed if no other rule fails;
- attempt to expand symlink number 33: exact
  `CANONICALIZATION_FAILURE_HOP_LIMIT`, fail P25;
- external mutation that continuously produces fresh symlink pathname identities: still terminates no later than the project hop ceiling;
- repeated pathname before hop limit: `SYMLINK_CYCLE`, not hop-limit classification;
- host/library with a different symlink limit cannot change project result.

This closes termination without expanding M1R architecture.

## 5. RR17-2-F02 — separate ordinary-file recognition from native-container parsing

Revision 17 currently says both:

- for M1R ordinary-file census recognition, no container-table magic match ⇒ `NON_NATIVE`;
- in the native-container parser, every unlisted encoding ⇒ `REJECT_UNSUPPORTED`.

Those rules operate at different layers but Revision 17 phrases them as one common entry rule, producing a normative contradiction.

Revision 18 must split the entry contract into two explicit project-owned functions.

### 5.1 M1R ordinary-file recognition wrapper

Define:

`M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)`.

It is invoked for an ordinary regular file / resolved regular-file target encountered by the bounded Python-root census.

If byte length < 4:

- result = `NON_NATIVE`.

If first four bytes match NO row of `TABLE-MACHO-CONTAINER-SLICE-POLICY`:

- result = `NON_NATIVE`.

If first four bytes match a table row whose disposition is `REJECT_UNSUPPORTED`:

- result = `UNSUPPORTED_MACHO_CANDIDATE`;
- fail P25.

If first four bytes match a `SUPPORTED` row:

- invoke the complete project-owned container/FAT/Header64/command grammar;
- valid supported object ⇒ `NATIVE_MEMBER`;
- any failure of that supported grammar ⇒ `UNSUPPORTED_MACHO_CANDIDATE`;
- fail P25.

This wrapper is the ONLY native/non-native classifier used by Census A and Census B.

Therefore ordinary Python/data/metadata bytes with no known Mach-O magic remain outside M1R, exactly as required by the owner-approved permission-shaping scope.

### 5.2 Native-container parser entry contract

Define:

`MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`.

This parser is invoked only after:

- the M1R wrapper identified a listed `SUPPORTED` magic;
OR
- an already-governed native subject is being parsed as native under the static dependency algorithm.

At this parser entry:

- listed `SUPPORTED` magic proceeds under the project grammar;
- listed `REJECT_UNSUPPORTED` magic fails;
- unlisted first-four-byte encoding fails `REJECT_UNSUPPORTED`.

Thus the statement:

“unlisted encoding ⇒ `REJECT_UNSUPPORTED`”

remains correct for the **native parser**, but is no longer the ordinary-file classifier.

### 5.3 No silent future-format authority

The M1R wrapper's `NON_NATIVE` treatment of unlisted first-four bytes does NOT authorize a new native format.

If project authority later needs to recognize a new Mach-O magic, the closed container table must be revised through normal design authority before that format can become a native member.

No runtime/parser library may auto-promote an unlisted encoding.

### Required falsifiers

For M1R wrapper:

- empty file ⇒ NON_NATIVE;
- 1–3 byte file ⇒ NON_NATIVE;
- ASCII `from` prefix ⇒ NON_NATIVE;
- ZIP `50 4b 03 04` ⇒ NON_NATIVE;
- listed `MH_CIGAM_64` reject magic ⇒ UNSUPPORTED_MACHO_CANDIDATE/fail;
- listed supported `MH_MAGIC_64` truncated header ⇒ UNSUPPORTED_MACHO_CANDIDATE/fail;
- fully valid supported object ⇒ NATIVE_MEMBER.

For direct native parser:

- unlisted magic ⇒ REJECT_UNSUPPORTED;
- listed rejected magic ⇒ REJECT_UNSUPPORTED;
- listed supported valid object ⇒ parse;
- parser library recognizing a future/unlisted native magic cannot override the project table.

## 6. Stable-census consequence

Census A and Census B must call exactly the same
`M1R_NATIVE_CANDIDATE_CLASSIFIER_V1`.

Classification equality remains:

- NON_NATIVE ↔ NON_NATIVE may pass despite ordinary content changes;
- NON_NATIVE ↔ NATIVE_MEMBER fails;
- NATIVE_MEMBER ↔ NON_NATIVE fails;
- either census producing UNSUPPORTED_MACHO_CANDIDATE fails;
- Census-A native immutable bytes and Census-B native digest equality remain unchanged.

No new manifest field is required.

## 7. Domain-P consequence

Domain-P native membership derives only from:

1. successful stable census;
2. M1R classifier result `NATIVE_MEMBER`;
3. existing canonical manifest membership;
4. future owner-pinned baseline equality.

Ordinary `NON_NATIVE` files never become native seeds merely because they reside inside an authorized root.

## 8. Preserved closed surfaces

Revision 18 must not regress:

- RR17-1 PASS;
- RR17-3 PASS;
- 289 adversarial-row closure unless legitimate new falsifier rows increase the fresh Revision-18 total;
- 54 policy rows;
- 43 accepted commands;
- 43 structure rows;
- accepted↔structure bijection;
- 8-row Header64 table;
- all Header64/FAT/load-command grammar;
- generation-bound venv;
- root disjointness;
- directory/file symlink scope after successful canonicalization;
- stable-census namespace equality/native-byte stability;
- project-writer quiescence;
- post-census Census-A immutable-byte authority;
- S4 exact key sets;
- Domain H;
- FFmpeg coherent keg;
- system exclusion;
- optional registry empty;
- C² no-amendment;
- P19/P20;
- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- separate future profile-freeze authorization;
- later owner pinning;
- Generation-B blocked state;
- privacy/later-audit honesty;
- historical B1 non-live;
- `OD_1_B_ONLY`.

## 9. Current disposition

```
REV17_R1                               = PASS
REV17_R2                               = BLOCKED
REV17_R3                               = PASS

RR17_2_F01                             = VALID_SPEC_CLOSURE
RR17_2_F02                             = VALID_SPEC_CLOSURE

NEW_ARCHITECTURE_DECISION_REQUIRED     = NO
C2_AMENDMENT_REQUIRED                  = NO
NEXT_ACTION                            = ONE_EXCLUSIVE_REV18_REMEDIATION_AUTHOR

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
