# RR18-2 — Independent Adversarial Review: Resolver / Classifier / Stable Census

**Lane:** `RR18-2`  
**Role:** `RESOLVER_CLASSIFIER_STABLE_CENSUS`  
**Review subject:** `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`  
**Spec blob:** `21e651503bff6dc2b369ad45923d16a3af8adf1c`  
**Ruling blob:** `97c8c7e0ebddad715bf1002a44d71720965735d9`  
**Branch:** `review/gate0-rev18-r2-resolver-classifier-v1`  
**Review class:** fresh independent adversarial review, review-only

No implementation, remediation, profile-freeze measurement, venv provisioning, host runtime scan,
`otool`, `file`, Homebrew, pip, dependency install/download, build/sign, Generation B, live Stage B,
provider/model activity, protected-media operation, runtime-policy approval or Gate promotion was performed.

## 1. Frozen-base and authority verification

The review branch was created from exactly
`b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`.

Independent repository resolution at that subject verified:

- governed specification path
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- Revision-18 successor ruling path
  `docs/gates/gate0/rulings/2026-09-23-rr17-final-specification-closure-design-ruling.md`
  resolves to blob `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- M1R owner record
  `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`
  resolves to blob `ccd39d7f31241514e50156a8a68a4d7765d079d2`;
- predecessor RR17-2 review head
  `970aed4566f291d3f4a5b4560af0d56f3b91b9b1`
  resolves its lane memo to blob `495050d1ac7f223322ebb0b82758f540f1dedd53`;
- binding moderator convergence
  `159d36666bdd42b3bc02d299bf295b3840e67055`
  resolves to blob `deac5f778d8e0b7afa26aec8e3093056378cf046`.

The moderator classified both predecessor findings as specification-closure defects inside the already
selected M1R architecture, with no new owner architecture decision required. Revision 18's ruling preserves
that scope, binds the exact M1R owner tuple, records
`new_architecture_decision_required = false`, and keeps implementation, profile-freeze measurement,
runtime policy, Generation B and live Stage B authorization false.

## 2. Predecessor findings under test

RR17-2 reported two material blockers:

- `RR17-2-F01`: the prior result partition did not prove project-owned terminating path resolution under a
  continuously mutating external/root symlink graph;
- `RR17-2-F02`: ordinary unlisted-prefix files could be read both as `NON_NATIVE` and as
  `REJECT_UNSUPPORTED` because the arbitrary-file classifier and native-container parser were not
  normatively separated.

The binding moderator required a project-owned 32-hop bound and an explicit two-layer classifier/parser
contract. This review attempts to falsify Revision 18's claimed closure of exactly those two defects.

## 3. Resolver review

### 3.1 Exact hop semantics

Revision 18 normatively defines:

`PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32`.

For each invocation:

- `symlink_hops = 0`;
- `visited_symlink_pathnames = {}`;
- immediately before expanding an observed symlink target, if `symlink_hops == 32`, terminate with exact
  reason `CANONICALIZATION_FAILURE_HOP_LIMIT`;
- otherwise increment the counter by one;
- then apply the repeated-pathname rule;
- an already-visited pathname terminates as `SYMLINK_CYCLE`;
- otherwise the pathname is added and deterministic target/component resolution continues.

Therefore exactly 32 target expansions are permitted; expansion 33 is forbidden.

Adversarial edge results are single-valued:

| Observation | Required Revision-18 result |
|---|---|
| 0 symlink expansions | no hop-limit result is introduced |
| 1 expansion then regular file | ordinary successful resolution path if all other rules pass |
| 31 expansions then regular file | may continue with `symlink_hops = 31` |
| exactly 32 expansions then regular file | may continue; no 33rd expansion is required |
| next observed object is a symlink when counter already equals 32 | `CANONICALIZATION_FAILURE_HOP_LIMIT` before target expansion |
| repeated pathname at hop 2 | `SYMLINK_CYCLE` |
| repeated pathname at hop 31 | `SYMLINK_CYCLE` |
| counter already 32 and next observed symlink pathname is also already visited | `CANONICALIZATION_FAILURE_HOP_LIMIT`; ceiling precedence is checked before repeated-path evaluation |
| continuously fresh, never-repeated symlink identities | termination at project ceiling; no dependence on host retry/ELOOP/MAXSYMLINKS |

No two conforming implementations may choose cycle versus hop-limit differently for the same governed
observation sequence. The exact precedence is encoded, including the ceiling case in which the next symlink
would also be a repeated pathname.

### 3.2 Host/library-limit independence

Revision 18 expressly refuses to delegate termination/cycle semantics to `realpath`, `ELOOP`,
`MAXSYMLINKS`, retry defaults or library-specific policy.

- A host operational limit below 32 may cause an earlier operational observation failure, but that maps
  fail-closed through the existing canonicalization-failure family and does not redefine the project
  constant.
- A host limit of 32 does not become authority merely because it numerically coincides with the project
  constant.
- A host limit above 32 cannot authorize expansion 33.

Thus the project contract remains normative even where a host primitive cannot realize all 32 expansions.

### 3.3 Failure-family preservation

`CANONICALIZATION_FAILURE_HOP_LIMIT` is explicitly only a subtype/reason of the existing
`CANONICALIZATION_FAILURE` family. The specification states that it creates no new DAG node, evidence
class, retained artifact, predicate or global failure-code family. P25 remains the existing failure route.

**Resolver conclusion:** `RR17-2-F01` is closed by the frozen Revision-18 subject.

## 4. M1R arbitrary-file classifier review

Revision 18 defines the ordinary bounded-root file wrapper exactly as
`M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)`.

The rule is scoped to arbitrary regular-file bytes encountered by Census A and Census B:

1. length < 4 ⇒ exactly `NON_NATIVE`; do not invoke native parser;
2. first four bytes absent from `TABLE-MACHO-CONTAINER-SLICE-POLICY` ⇒ exactly `NON_NATIVE`; do not
   invoke native parser;
3. listed disposition `REJECT_UNSUPPORTED` ⇒ exactly
   `UNSUPPORTED_MACHO_CANDIDATE`; fail P25;
4. listed disposition `SUPPORTED` ⇒ invoke exactly `MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`;
   complete valid grammar ⇒ `NATIVE_MEMBER`; any supported-container/FAT/Header64/load-command grammar
   failure ⇒ `UNSUPPORTED_MACHO_CANDIDATE`; fail P25.

Consequences are deterministic for the requested adversarial classes:

- empty / 1 / 2 / 3 bytes: `NON_NATIVE`;
- ASCII `from`, JSON/data, ZIP `50 4b 03 04`, random unlisted prefixes: `NON_NATIVE`;
- listed rejected magic: `UNSUPPORTED_MACHO_CANDIDATE`;
- supported but truncated/malformed candidate: `UNSUPPORTED_MACHO_CANDIDATE`, never `NON_NATIVE`;
- supported valid object: `NATIVE_MEMBER`.

No supported candidate may downgrade to ordinary non-native content after parser failure.

## 5. Native-parser entry review

Revision 18 separately defines
`MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`.

It is invoked only when:

- the M1R wrapper already matched a listed `SUPPORTED` magic; or
- the static dependency algorithm deliberately parses an already-governed native subject as native.

At that direct native-parser entry:

- fewer than four bytes ⇒ exact `REJECT_UNSUPPORTED`;
- unlisted first-four-byte encoding ⇒ exact `REJECT_UNSUPPORTED`;
- listed `REJECT_UNSUPPORTED` row ⇒ exact `REJECT_UNSUPPORTED`;
- listed `SUPPORTED` row ⇒ complete existing project grammar;
- malformed supported grammar ⇒ fail closed.

Revision 18 then explicitly states that the sentence
“unlisted encoding ⇒ `REJECT_UNSUPPORTED`” is normative only at native-parser entry, not at the ordinary
M1R wrapper.

Therefore identical arbitrary bytes with an unlisted prefix have different but non-contradictory outcomes
when deliberately presented in different governed invocation contexts:

- arbitrary bounded-root wrapper ⇒ `NON_NATIVE`;
- direct governed native-parser entry ⇒ `REJECT_UNSUPPORTED`.

A full-spec scan found no second unqualified normative sentence that collapses these contexts. Other
unlisted/rejected statements are explicitly tied to
`MACHO_NATIVE_CONTAINER_PARSE_V1` entry, native-parser/container-slice fixtures, or a summary that names
the native parser as the scope.

### Future-format non-authority

The frozen spec explicitly prohibits parser-library knowledge, OS updates, Homebrew updates, runtime policy
or producer configuration from promoting an unlisted encoding to `NATIVE_MEMBER`. A newly recognized
native magic requires a design-authority revision of the closed container table.

**Classifier/parser conclusion:** `RR17-2-F02` is closed by the frozen Revision-18 subject.

## 6. Census A/B identity and transitions

Census A invokes exactly `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1` for every ordinary regular file and every
successfully resolved regular-file symlink target.

Census B performs the same exhaustive traversal and invokes exactly the same wrapper for the same subject
classes. No second classifier or parser-library substitute is authorized.

The stable-census transition law is single-valued:

| Census A → Census B | Result |
|---|---|
| `NON_NATIVE → NON_NATIVE`, ordinary bytes changed | may pass if namespace/classification obligations otherwise hold |
| `NON_NATIVE → NATIVE_MEMBER` | fail P25 |
| `NATIVE_MEMBER → NON_NATIVE` | fail P25 |
| `NATIVE_MEMBER → NATIVE_MEMBER`, same digest | satisfies native classification/digest stability if all other obligations pass |
| `NATIVE_MEMBER → NATIVE_MEMBER`, changed digest | fail P25 |
| either census returns `UNSUPPORTED_MACHO_CANDIDATE` | fail P25 immediately |

The specification expressly says that a pure-Python/data mutation that remains `NON_NATIVE` is outside
M1R and may pass. It equally states that this is not full file-integrity or full Python
software-supply-chain attestation.

## 7. Stable-census preservation

Revision 18 preserves all reviewed load-bearing stable-census properties:

- project-writer and verifier write quiescence from before Census A until Census B comparisons complete;
- exhaustive traversal of the two authorized Python roots;
- lstat-first object classification;
- namespace rows covering every encountered pathname entry;
- exact Census-A/B namespace-set equality;
- raw symlink-target bytes, resolver result and canonical-target identity as symlink-row stability data;
- native classification stability plus Census-B digest comparison;
- Census-A first native read as the immutable governing native byte image;
- no post-Census-B host read may replace Census-A governing bytes;
- Census rows, symlink target bytes, absolute roots, traversal state and ordinary non-native content remain
  transient only;
- no atomic historical filesystem-snapshot claim is made.

Revision 18 does not weaken these surfaces.

## 8. Domain-P consequences

Future Domain-P native membership remains conjunctive and requires all four:

1. `PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1 = PASS`;
2. M1R wrapper result exactly `NATIVE_MEMBER`;
3. presence in the canonical native manifest;
4. exact equality of that manifest/profile to the future separately owner-pinned baseline.

Lexical containment in an authorized root does not make a `NON_NATIVE` file a native seed.

## 9. Baseline and authority honesty

Current state remains exactly:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

and:

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

The specification forbids inventing a digest/member count from the lock, historical prose, an old venv path
or synthetic Tier-1 fixtures. A future measurement still requires separate owner authorization and later
owner pinning.

The Revision-18 ruling retains architecture/specification-only authority and all relevant execution
authorizations as false. Neither the 32-hop rule nor classifier/parser layering creates a new permission
domain, seed authority, runtime selector, baseline authority, DAG node or retained evidence class. The
moderator had already classified both repairs as mechanical closure under existing M1R authority.

`OWNER_DECISION_FIDELITY = YES`.

## 10. Required adversarial fixture audit

The frozen Tier-1 matrix contains explicit deterministic rows for:

### Resolver / hop-limit

- 31-hop acyclic resolution;
- exactly 32 successful expansions;
- attempted expansion 33;
- continuously fresh external-mutated symlink identities;
- repeated pathname before the ceiling;
- host lower operational limit;
- host higher operational limit.

### M1R wrapper

Present:

- empty;
- 1 byte;
- 3 bytes;
- ASCII `from`;
- JSON/data;
- ZIP;
- listed rejected magic;
- supported truncated magic;
- supported valid native object.

Not present as its own explicit row:

- **2-byte arbitrary file**.

### Native parser

Present:

- unlisted magic;
- listed rejected magic;
- listed supported valid;
- listed supported malformed;
- external parser recognizing a future magic.

### Census transitions

Present:

- `NON_NATIVE→NON_NATIVE`;
- `NON_NATIVE→NATIVE_MEMBER`;
- `NATIVE_MEMBER→NON_NATIVE`;
- native digest mutation;
- unsupported candidate.

## 11. Finding

### RR18-2-N01 — explicit 2-byte Tier-1 wrapper fixture is absent

- **finding_id:** `RR18-2-N01`
- **class:** `NONBLOCKING`
- **challenged claim:** Revision 18 contains explicit deterministic Tier-1 coverage for the complete
  fewer-than-four-byte wrapper family requested by the moderator/reviewer.
- **exact evidence:** the normative wrapper rule covers every length <4, and the Tier-1 matrix has separate
  rows for empty, one arbitrary byte and three arbitrary bytes, but no separate two-byte wrapper row.
- **adversarial construction:** supply an arbitrary two-byte regular file to the Tier-1 wrapper test suite.
  The specification's normative result is unambiguous (`NON_NATIVE`, native parser not invoked), but the
  frozen matrix does not contain a dedicated row demonstrating this exact length.
- **consequence:** this does **not** make the classifier multi-valued and does not reopen
  `RR17-2-F02`; the branch condition is the single rule `length < 4`. It is nevertheless a literal
  gap against the requested explicit falsifier coverage.
- **repair-authority assessment:** no new owner architecture decision is implicated; this is within existing
  specification/test-matrix authority. This review does not remediate it.

No material or architecture-decision finding was identified.

## 12. Central single-valuedness answers

### Resolver

**YES.** Given the same governed observation sequence, two conforming implementations terminate at the same
step with the same project classification. Ceiling precedence over any would-be 33rd symlink expansion is
explicit; cycle evaluation occurs only inside the permitted progression.

### Classifier

**YES.** Given the same bytes and same invocation context, the outcome is unique among:

- `NON_NATIVE`;
- `UNSUPPORTED_MACHO_CANDIDATE`;
- `NATIVE_MEMBER`;
- direct-native-parser `REJECT_UNSUPPORTED`.

### Census

**YES.** Given identical Census-A/B observations, both implementations use the same wrapper, transition law,
namespace equality obligations and native digest law, producing the same native-manifest membership.

## 13. Verdict

`RR17-2-F01 = CLOSED`.

`RR17-2-F02 = CLOSED`.

The frozen Revision-18 subject passes this lane's material closure review. One nonblocking explicit-fixture
coverage omission is recorded as `RR18-2-N01`.

`LANE_VERDICT = PASS`.

## 14. Negative execution / mutation ledger

```text
SPEC_MUTATED                              = NO
RULING_MUTATED                            = NO
PLAN_MUTATED                              = NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED       = NO
VENV_PROVISIONING_EXECUTED                = NO
HOST_RUNTIME_SCAN_EXECUTED                = NO
OTOOL_EXECUTED                            = NO
FILE_TOOL_EXECUTED                        = NO
HOMEBREW_QUERY_EXECUTED                   = NO
PIP_EXECUTED                              = NO
DEPENDENCY_INSTALL_EXECUTED               = NO
DEPENDENCY_DOWNLOAD_EXECUTED              = NO
BUILD_SIGN_EXECUTED                       = NO
IMPLEMENTATION_AUTHORIZED                 = NO
GENERATION_B_EXECUTED                     = NO
LIVE_STAGE_B_EXECUTED                     = NO
PROVIDER_MODEL_ACTIVITY                   = NO
PROTECTED_MEDIA_TOUCHED                   = NO
RUNTIME_POLICY_APPROVED                   = NO
GATE_PROMOTION_EXECUTED                   = NO
```

## 15. Terminal fields

```text
LANE=RR18-2
ROLE=RESOLVER_CLASSIFIER_STABLE_CENSUS
REVIEW_SUBJECT_SHA=b4619eb4a9ea37d63ed3f1e459a690648a4c52cb
REVIEW_SUBJECT_BLOB=21e651503bff6dc2b369ad45923d16a3af8adf1c
BRANCH=review/gate0-rev18-r2-resolver-classifier-v1
BASE_VERIFIED=YES
LANE_VERDICT=PASS
MATERIAL_FINDINGS=NONE
NONBLOCKING_FINDINGS=RR18-2-N01
ARCHITECTURE_DECISION_FINDINGS=NONE
HOP_LIMIT_CONSTANT=32
HOP_LIMIT_OFF_BY_ONE_CLOSED=YES
CYCLE_HOP_PRECEDENCE_CLOSED=YES
CONTINUOUS_MUTATION_TERMINATION_CLOSED=YES
HOST_LIMIT_INDEPENDENCE_CLOSED=YES
M1R_NATIVE_CANDIDATE_CLASSIFIER_CLOSED=YES
MACHO_NATIVE_CONTAINER_PARSE_ENTRY_CLOSED=YES
CLASSIFIER_PARSER_LAYERING_CLOSED=YES
FUTURE_FORMAT_NONAUTHORITY_CLOSED=YES
CENSUS_AB_CLASSIFIER_IDENTITY_CLOSED=YES
CENSUS_TRANSITION_SEMANTICS_CLOSED=YES
STABLE_CENSUS_PRESERVED=YES
DOMAIN_P_CLOSED=YES
BASELINE_NOT_OBSERVED_HONEST=YES
OWNER_DECISION_FIDELITY=YES
RESOLVER_SINGLE_VALUED=YES
CLASSIFIER_SINGLE_VALUED=YES
CENSUS_SINGLE_VALUED=YES
MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-independent-review-v1/lanes/RR18-2-resolver-classifier.md
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
VENV_PROVISIONING_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
