# PR18-3 — Independent Security / Adversarial Implementation-Plan Review

**Lane:** `PR18-3`  
**Role:** `PLAN_SECURITY_M1R_MACHO_N4A_TIER1`  
**Review-only:** YES  
**Review subject:** `483baf4bdb055111b9ff8e6f57b1a24106314a7e`  
**Plan blob:** `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`  
**Approved spec:** `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb` / `21e651503bff6dc2b369ad45923d16a3af8adf1c`  
**Final owner approval:** `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1` / `3f6230e8663e4267eddf7cada1608ea5396708b2`  
**Branch:** `review/gate0-rev18-plan-r3-security-v1`

## Review method and authority verification

The three frozen authorities above were independently resolved from repository objects before review. The plan file at the review subject resolves to the exact declared plan blob; the approved Revision-18 specification resolves to the exact declared specification blob; and the final owner-approval record resolves to the exact declared owner-approval blob. Before this memo write, the review branch compared **identical** to the exact review subject (ahead 0, behind 0, zero changed files).

The final owner approval explicitly carries `RR18-2-N01` as an implementation-plan/test obligation requiring exact byte lengths `{0,1,2,3}`, each returning `NON_NATIVE` with native-parser invocation count exactly zero. The frozen plan does include that exact four-case test.

Review activity was repository-object inspection only. No implementation, remediation, host/runtime measurement, host scan, `otool`, `file`, Homebrew, pip, build/sign, Generation B, live Stage B, provider/model activity, or protected-media operation was executed.

## Verdict

`LANE_VERDICT = BLOCKED`

The plan is strong on stable-census semantics, same-byte/context closure, S9 privacy, P19/P20, build-boundary non-execution, RR18-2-N01, and capability/event honesty. It is nevertheless not sufficiently concrete/safe for implementation because six material plan defects allow an implementation to diverge from the frozen Revision-18 security contract while still following the written task steps.

No finding requires a new architecture decision. Each is a plan-level closure issue inside already approved Revision-18 authority.

---

## Material findings

### PR18-3-F01 — Production M1R wrapper interface makes the governed native parser caller-selectable

- **finding_id:** `PR18-3-F01`
- **class:** `MATERIAL_SECURITY_PLAN_DEFECT / CLASSIFIER_PARSER_AUTHORITY`
- **exact plan task/step:** Task 3 **Interfaces** and Task 3 Step 1. The planned production signature is `m1r_native_candidate_classifier_v1(data: bytes, *, native_parser=parse_native_container)`; the RR18-2-N01 test relies on passing a caller-supplied parser.
- **violated Rev18 requirement:** `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)` is the sole arbitrary-file wrapper and, for a listed `SUPPORTED` magic, must invoke **exactly** `MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`. Parser/library choice may not widen project authority, and producer/config/runtime/programmatic selection may not choose parser policy.
- **adversarial scenario:** A caller supplies a replacement `native_parser` for a listed-supported but malformed Mach-O candidate. The replacement accepts bytes that the project-owned parser would reject. The wrapper can then classify the subject as `NATIVE_MEMBER` even though the frozen grammar says `UNSUPPORTED_MACHO_CANDIDATE`.
- **consequence:** The ordinary-file/native-parser boundary is not authority-closed. M1R membership and downstream dependency/materialization authority can be widened through a production-call interface despite Tasks 1–2 defining a correct closed parser.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. Existing Revision-18 authority already fixes the parser entry; no architecture/owner decision is needed.

### PR18-3-F02 — Task 3 invents a native-manifest “terminal newline law” absent from Revision 18

- **finding_id:** `PR18-3-F02`
- **class:** `MATERIAL_SPEC_CONTRADICTION / M1R_PROFILE_SERIALIZATION`
- **exact plan task/step:** Task 3 Step 7: “deterministic serialization and **terminal newline law copied from the spec**.”
- **violated Rev18 requirement:** Revision 18 defines the exact `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` serialization as the format token plus one NUL octet, unsigned 64-bit member count, then the specified length/path/digest row encoding. It further states that no separator or unspecified metadata is added. There is no terminal-newline rule.
- **adversarial scenario:** An implementer follows the plan literally and appends a newline to the canonical serialization before computing the profile digest.
- **consequence:** The implementation produces a non-Revision-18 profile identity. A lawful future owner-pinned profile can mismatch for purely plan-induced reasons, or a later profile could be pinned to an implementation-specific serialization that is not the frozen authority.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. The approved specification already supplies the complete serialization; no architecture decision is required.

### PR18-3-F03 — The 32-hop plan tests do not bind the normative off-by-one and precedence assertions

- **finding_id:** `PR18-3-F03`
- **class:** `MATERIAL_SECURITY_PLAN_UNDERSPECIFICATION / PATH_CANONICALIZATION`
- **exact plan task/step:** Task 3 Steps 3–4.
- **violated Rev18 requirement:** Per invocation, `symlink_hops` starts at 0; immediately before expansion, equality with 32 is checked; only then is the counter incremented; repeated-pathname cycle detection follows. Thus 31 expansions may resolve, exactly 32 expansions may resolve, expansion 33 must not occur and returns exact reason `CANONICALIZATION_FAILURE_HOP_LIMIT`; a repeated pathname encountered before the ceiling must resolve as `SYMLINK_CYCLE`. Host limits never redefine the project ceiling.
- **adversarial scenario:** The plan tells tests to exercise “31 hops, exactly 32 hops, attempted 33rd” but gives no required result assertions or operation ordering. An implementation can use “increment then reject when `>= 32`,” incorrectly failing a lawful 32-expansion chain, or can apply the ceiling before an earlier cycle classification with incompatible reason precedence, while still claiming those named cases were tested.
- **consequence:** Independent implementers can choose incompatible off-by-one/precedence semantics. This directly fails the review mandate that the 32-hop rule be mechanically unambiguous.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. The exact ordering and outcomes are already frozen; no new architecture decision is needed.

### PR18-3-F04 — N4a oracle-isolation testing does not enumerate the mandatory selector/import families

- **finding_id:** `PR18-3-F04`
- **class:** `MATERIAL_SECURITY_PLAN_GAP / N4A_ORACLE_ISOLATION`
- **exact plan task/step:** Task 8 Step 3, with Task 13 Step 4 as the only later generic backstop.
- **violated Rev18 requirement:** Revision 18 requires mechanical negative inspection of all three domains: configuration/data surfaces; the full programmatic production-interface surface (including signatures, constructors, dependency injection, setters/mutators, factories, registries, plugin/provider maps, callbacks/hooks, strategies, public/internal measurer APIs, module-loader/import hooks, mutable helper globals, callable-bearing generic configuration, dynamic dispatch and equivalents); and physical/logical production package/import surfaces. The adversarial matrix also contains separate oracle-isolation falsifiers for factory, mutable global, module-loader/import selector, production source/package placement, `sys.path` resolution, dependency/install manifest inclusion, re-export/alias, and ordinary import.
- **adversarial scenario:** Task 8's scanner covers only `measurer=`, setter, registry, callback and plugin/provider patterns. A production factory parameter, mutable global, module-loader selector, re-export alias, or install-manifest inclusion remains available but is absent from those named scanner tests.
- **consequence:** A test-only measurement oracle can become production-selectable or production-reachable while the plan's explicitly named N4a negative tests still pass, invalidating the fixed-private-leaf security argument.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. Revision 18 already enumerates the mandatory domains and falsifiers; no architecture decision is needed.

### PR18-3-F05 — “Attack-family” translation is not a row-preserving executable projection of the 316-row matrix

- **finding_id:** `PR18-3-F05`
- **class:** `MATERIAL_COVERAGE_GAP / TIER1_ADVERSARIAL_MATRIX`
- **exact plan task/step:** Task 2 Step 6 and Task 13 Steps 4–5.
- **violated Rev18 requirement:** Tier-1 row 18 requires execution of **every falsifier** in `TABLE-TIER1-ADVERSARIAL-MATRIX`. V-14 additionally binds exact numeric-policy fixtures and the accepted-policy ↔ structure-row ↔ structural-fixture-family relation. Each accepted load-command structural family carries its required valid and malformed variants (undersized, formula/trailing, and applicable padding/reserved mutations).
- **adversarial scenario:** Task 13 requires “one deterministic case for every normative attack family” but does not define a canonical mapping from all 316 matrix rows to executable parameter IDs. Task 2's per-accepted-row fixture is only a smallest valid command. An implementer can therefore cover all 43 accepted commands with valid fixtures yet omit a row-specific malformed case such as `LC_ID_DYLIB` string-offset/NUL/padding rejection or `LC_BUILD_VERSION`'s `24 + ntools×8` mismatch. Task 13 Step 5 merely re-counts the **spec document's** 316 rows; it does not prove that 316 normative falsifiers map to implementation tests.
- **consequence:** The Tier-1 suite can report complete categorical/count coverage while leaving a security-relevant normative falsifier unexecuted. This is exactly the loss of coverage that parameterized families must prevent.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. The matrix is already authoritative; no architecture decision is needed.

### PR18-3-F06 — Tier-1 row 21 is asserted as a kind but lacks an executable semantic test contract

- **finding_id:** `PR18-3-F06`
- **class:** `MATERIAL_TIER1_PLAN_GAP / LATER_REVERIFICATION`
- **exact plan task/step:** Task 13 Steps 1–3.
- **violated Rev18 requirement:** Row 21 must later remeasure retained subjects from B, read exact S8 from S13 and exact verifier-produced S1 from parent S7, reconstruct the verifier-derived expected policy, rerun type-strict P7/P8, and preserve the limit that event-time provenance is not historical host dependency re-observation and B is not a `codesign` re-execution subject.
- **adversarial scenario:** The plan tests that row 21 exists and has the “retained re-verification” kind, but specifies no dedicated RED/GREEN assertions for the row's required S9/S13/S7 object relationships or its no-host-reobservation/no-`codesign` claims. A named row-21 callable can therefore be structurally present yet perform only a shallow status check.
- **consequence:** The 21-row gate can appear mechanically complete while later retained-evidence verification is materially weaker than the frozen row-21 contract.
- **repair-authority assessment:** `PLAN_LEVEL_WITHIN_EXISTING_REV18`. Row 21 is already fully specified; no architecture decision is needed.

---

## Nonblocking finding

### PR18-3-N01 — “continuity metadata” is ambiguous against the closed five-field N4a retained primitive

- **finding_id:** `PR18-3-N01`
- **class:** `NONBLOCKING_PLAN_AMBIGUITY / N4A_PRIMITIVE_SCHEMA`
- **exact plan task/step:** Task 8 **Interfaces**.
- **violated Rev18 requirement:** The retained `identity.json.n4a_boundary_primitive` has exactly five fields: fixed `format` plus renderer SHA/octet and signer-entitlement SHA/octet. Same-invocation continuity state is private/transient; no sixth retained witness, sentinel, selector or capability token is authorized.
- **adversarial scenario:** The phrase “`N4ABoundaryPrimitive` containing ... measurements **plus continuity metadata**” can be read as adding extra fields to the primitive rather than keeping invocation continuity solely in unretained private capability state.
- **consequence:** If interpreted as retained primitive content, the implementation would widen the closed schema. The frozen spec and Task 9's closed-`identity.json` requirement are strong enough to make such an implementation non-conforming, so this ambiguity is recorded as nonblocking rather than a separate blocker.
- **repair-authority assessment:** `PLAN_CLARIFICATION_WITHIN_EXISTING_REV18`; no architecture decision is required.

---

## Target-by-target disposition

| Target | Disposition | Review basis |
|---|---|---|
| A — A2R/M1R seed authority | **NOT CLOSED** | Exact frozen identities/root/baseline separation are planned, but F02 makes the canonical M1R profile serialization non-authoritative as written. |
| B — path canonicalization | **NOT CLOSED** | F03: named boundary cases lack normative expected assertions/precedence. |
| C — stable Census A/B | **CLOSED** | Project-writer/verifier quiescence, complete A/B namespaces, exact equality, symlink-row stability, native transition/digest failures, allowed non-native content change, Census-A immutable native bytes, no atomic-snapshot/raw-retention overclaim are all explicit. |
| D — wrapper/parser layering | **NOT CLOSED** | F01: production wrapper exposes a caller-selectable native parser. |
| E — RR18-2-N01 | **CLOSED** | Exact `0,1,2,3` byte family; `NON_NATIVE`; parser call count 0. |
| F — closed Mach-O 8/54/43 policy | **NOT CLOSED** | Tasks 1–2 define the closed tables/parser, but F01 permits bypass through the production M1R wrapper and F05 does not preserve every required structural falsifier. |
| G — context / same-byte closure | **CLOSED** | Exact state tuple, Census-A immutable byte provenance, and no-second-read materialization test are explicit. |
| H — N4a oracle isolation | **NOT CLOSED** | F04; N01 additionally records primitive-schema ambiguity. |
| I — build boundary | **CLOSED** | Static-only integration; Python boundary owns S1→sole renderer→S2 measurement, shell receives frozen S2 and sealed destination; no build/codesign execution. |
| J — S9 projection/privacy | **CLOSED** | Requirements/CMS elision, two permitted measurement digests, retained CodeDirectory, −4/−6 all-zero state, textual privacy scope, and B self-identity prohibition are explicit. |
| K — P19/P20 | **CLOSED** | Exactly four reference classes, deterministic arm (d), exactly two modes, closed Mode-B set, no producer selector, −4/−6 outside evidence-value domain. |
| L — Tier-1 phase separation | **NOT CLOSED** | Rows 2/4 capability/event separation is correct, but F06 leaves row 21 semantic re-verification unbound to explicit executable assertions. |
| M — adversarial matrix translation | **NOT CLOSED** | F05. |
| N — capability/event honesty | **CLOSED** | Pre-entry capability is explicitly separated from generation/later event evidence; Task 16 prohibits synthetic results from being persisted as real baseline/N4a/build/Generation-B/live-Stage-B evidence. |

## Security-positive observations that survived falsification

- `RR18-2-N01` is carried exactly as owner-approved.
- Stable Census A/B semantics are materially concrete and preserve the intended non-native-content exception without claiming atomic snapshot semantics.
- Same-byte/context-sensitive dependency closure explicitly keys the fixed point by source identity plus originating executable context and preserves Census-A native images.
- P19/P20 preserves four classes, four resolution arms, two retention modes, and the exact two-member Mode-B digest set.
- S9 privacy correctly retains CodeDirectory as the identity preimage while eliding Requirements/CMS bytes and treating −4/−6 as unbound structural state.
- Task 15 remains static and does not authorize or execute build/sign.
- Synthetic capability results are not upgraded into historical/runtime event evidence.

## Terminal handoff

`LANE=PR18-3`  
`ROLE=PLAN_SECURITY_M1R_MACHO_N4A_TIER1`  
`PLAN_REVIEW_SUBJECT_SHA=483baf4bdb055111b9ff8e6f57b1a24106314a7e`  
`PLAN_BLOB=18ba38319aa67ed0995cb2cc3f8d04937f188dcc`  
`BRANCH=review/gate0-rev18-plan-r3-security-v1`  
`BASE_VERIFIED=YES`  
`LANE_VERDICT=BLOCKED`  
`MATERIAL_FINDINGS=PR18-3-F01,PR18-3-F02,PR18-3-F03,PR18-3-F04,PR18-3-F05,PR18-3-F06`  
`NONBLOCKING_FINDINGS=PR18-3-N01`  
`ARCHITECTURE_DECISION_FINDINGS=NONE`  
`A2R_M1R_PLAN_CLOSED=NO`  
`PATH_CANONICALIZATION_PLAN_CLOSED=NO`  
`STABLE_CENSUS_PLAN_CLOSED=YES`  
`CLASSIFIER_PARSER_LAYERING_CLOSED=NO`  
`RR18_2_N01_TEST_CLOSED=YES`  
`MACHO_8_54_43_PLAN_CLOSED=NO`  
`CONTEXT_SAME_BYTE_PLAN_CLOSED=YES`  
`N4A_ORACLE_ISOLATION_PLAN_CLOSED=NO`  
`BUILD_BOUNDARY_PLAN_CLOSED=YES`  
`S9_PRIVACY_PLAN_CLOSED=YES`  
`P19_P20_PLAN_CLOSED=YES`  
`TIER1_PHASE_SEPARATION_CLOSED=NO`  
`ADVERSARIAL_COVERAGE_CLOSED=NO`  
`CAPABILITY_EVENT_HONESTY_CLOSED=YES`  
`MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-plan-review-v1/lanes/PR18-3-security.md`  
`PLAN_MUTATED=NO`  
`IMPLEMENTATION_CODE_MUTATED=NO`  
`RUNTIME_ACTIVITY_EXECUTED=NO`
