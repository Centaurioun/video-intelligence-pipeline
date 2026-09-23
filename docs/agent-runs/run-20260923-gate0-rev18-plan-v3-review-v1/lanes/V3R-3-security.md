# Gate-0 Revision-18 Implementation Plan v3 — V3R-3 Independent Security Review

Date: 2026-09-23

LANE=V3R-3

ROLE=PLAN_V3_SECURITY_BUILD_CENSUS_ORACLE_P20_ADVERSARIAL

## 1. Frozen review subject

Reviewed exactly:

- PLAN_REVIEW_SUBJECT_SHA=`753a98f59e9f1e7ca3f3772de1b6b6dee80e410b`
- PLAN_PATH=`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md`
- PLAN_BLOB=`aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`
- APPROVED_REV18_SUBJECT=`b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- REV18_SPEC_BLOB=`21e651503bff6dc2b369ad45923d16a3af8adf1c`
- V2_CONVERGENCE=`7737e5ea00b587edfe6bb8d46f00cf72a182e334`
- V2_CONVERGENCE_BLOB=`f95b61637c80cb6048016ac35285e83417355a05`
- V3_INTAKE=`6c47cf928c6f6939d897bbfd242d5f00a55cfc6e`
- V3_INTAKE_BLOB=`b0c45050e4cbe9f1a0485478ef74fa0cab14559f`

The v2 subject `9062eb3309fd6286088731aa91dbf2fe05f639b8` is the exact merge base of the v3 review subject. The v3 subject is ahead-only from that base. Through the v3 subject, the only added tracked paths are the v3 plan and its author-verification memo. The later candidate-freeze commit is metadata-only and was not substituted for the review subject.

## 2. Review boundary and activity honesty

This lane performed repository/document inspection only.

- no implementation;
- no remediation;
- no profile-freeze measurement;
- no host scan;
- no `otool`, `file`, Homebrew or pip;
- no build/sign;
- no Generation B;
- no live Stage B;
- no provider/model activity;
- no protected-media access;
- no plan/spec/ruling mutation.

The author self-verification was treated as a claim under review, not as closure evidence.

## 3. Verdict

**LANE_VERDICT=BLOCKED**

Revision-18 architecture itself need not be reopened by this lane. The v3 plan preserves the requested already-closed M1R, RR18-2-N01, native-serialization, Mach-O 8/54/43, five-field primitive, and capability/event-honesty surfaces.

However, six material implementation-plan closure defects remain. In each case below, an implementation can conform to the written v3 task/test contract while failing to prove the security property v3 claims to close.

## 4. Target dispositions

| Target | Disposition | Review conclusion |
|---|---|---|
| V3-07 deterministic build environment | CLOSED | Environment is constructed from an empty mapping and has an exact seven-value verifier-owned allowlist; hostile inherited `BASH_ENV`, `ENV`, `PYTHONPATH`, `DYLD_*`, caller `PATH`, historical Stage-B variables and arbitrary caller config are excluded. Task 15 separately requires static binding of the three shell inputs to the build/sign uses. |
| V3-08 exact S1→renderer→S2→signer chain | **NOT CLOSED** | Same-object continuity inside the function is specified, but the public/value-only `FrozenArtifact` supplied as `s1` has no mechanical binding to the exact anchored S1 object. |
| V3-09 verifier-owned opaque handles | **NOT CLOSED** | Current registered guard is required, but the plan does not mechanically close lawful-guard copying/reuse for every exact-type handle or bind the factory’s raw seed values to verifier authority. |
| V3-10 path/symlink origin safety | **NOT CLOSED** | Checkpoint-level symlink/replacement rules are good and do not overclaim race freedom, but all governed paths are rooted in a raw `repository_root: Path` factory argument with no stated canonical verifier-origin binding. |
| V3-16 exact 32-hop precedence | CLOSED | The exact hop-before-cycle order, `chain_fs(n)` law, 31/32/33 cases and the competing 32-hop+repeat case are executable and unambiguous. |
| V3-17 complete stable census | **NOT CLOSED** | All 21 names/results exist, but most rows are not bound to concrete fixture/action/observation contracts. A test can return the named PASS/failure without proving the behavior named by the row. |
| V3-18 mechanical oracle A/B/C | **NOT CLOSED** | The 30 surface IDs are enumerated by category, but the plan does not instantiate the required 30 records with exact production paths, mechanism, forbidden form and expected result. |
| V3-19 P20 nonselection | CLOSED | Production owns an immutable exact two-member `MEASUREMENT_ONLY_DIGEST_KEYS`; no context selector exists; foreign digest, retained-preimage, two-mode, and −4/−6-outside-domain cases are required. |
| V3-20 316 behavior execution | **NOT CLOSED** | The descriptor schema and prose forbid no-op execution, but there is no concrete 316-row builder/action/executor mapping or mechanically bound governing-callable observation. The shown generic test can still be satisfied by an echoing dispatcher. |

## 5. Material findings

### V3R3-F01 — exact anchored S1 provenance is not representable by the declared boundary contract

- **class:** SECURITY / ORIGIN-CONTINUITY
- **exact v3 location:** §5.5 `FrozenArtifact` / `FrozenSnapshotSet`; §5.7 `measure_and_handoff_n4a(s1, anchored_s2, build_context)`; §8.5 lines 1007–1026; Task 8 lines 1824–1854.
- **governing Rev18/convergence requirement:** Rev18 §8.1 and Tier-1 rows 2/4 require the exact verifier-owned immutable renderer/sign inputs and substitution failure; v2 convergence V3-08 requires exact S1→renderer→S2 binding and explicit equal-value substitution rejection.
- **adversarial construction:** Create a second `FrozenArtifact(role="S1", ...)` with field values byte-for-byte equal to the lawful S1 and pass that object as `s1`. The declared API receives no anchored-S1 handle/token/object and `FrozenArtifact` contains no verifier-origin provenance. Role, bytes, digest and octet checks can all pass. Once inside the boundary, the same unauthorized object can be measured and handed by identity to the renderer, satisfying the shown identity assertions.
- **consequence:** The plan can pass its same-object continuity test while failing the required distinction between the exact anchored S1 object and an equal-value caller-created substitution. V3-08 is therefore not mechanically closed.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

### V3R3-F02 — lawful guard copying and raw factory seeds leave exact-type handle provenance underclosed

- **class:** SECURITY / OPAQUE-HANDLE-PROVENANCE
- **exact v3 location:** §5.7 lines 505–567; §8.6 lines 1081–1095; Task 8 lines 1855–1856; Task 10 lines 1984–1994.
- **governing Rev18/convergence requirement:** Rev18 §8.1/Tier-1 row 5 requires forged/replayed/duplicate/stale capability rejection and no production-reachable selector; Tier-1 row 6 requires the N5 subject to be the verifier-owned transient current-generation application. v2 convergence V3-16 requires exact-type forged destination/signing/application handles and stale/wrong-generation/replayed handles to fail before the operational leaf.
- **adversarial construction:** Shallow-copy or manually reconstruct an exact-type destination, signing-identity, build-context or transient-application object while reusing a currently registered lawful `_FactoryGuard`, preserving generation/path fields and doing so before the shared lifecycle has been consumed. The plan’s explicit forgery tests cover an invalid guard and replay copies sharing an already-consumed lifecycle, but do not require a per-handle object-identity/factory-instance check for a fresh copied exact-type handle. In addition, the sole factory accepts raw `verified_signing_identity: str` and `repository_root: Path`; the plan does not specify how those seeds are themselves proven verifier-authoritative before a lawful guard is minted.
- **consequence:** Exact type + current registered guard + matching generation/path can be sufficient under a conforming implementation even though the handle instance or its seed was not the verifier-created subject. V3-09 is not mechanically closed.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

### V3R3-F03 — path origin is relative to a caller-supplied repository root

- **class:** SECURITY / PATH-ORIGIN
- **exact v3 location:** §5.7 line 562 factory signature; §8.5 lines 1052–1071; Task 8 lines 1858–1862.
- **governing Rev18/convergence requirement:** Rev18 Tier-1 rows 2, 4, 5 and 6 require verifier-owned inputs/subjects with no caller-selected mutable-path substitution channel; v2 convergence V3-16 requires caller-chosen paths and scratch/S2/application substitution to fail closed.
- **adversarial construction:** Invoke the module-private factory with an alternate attacker-controlled `repository_root` containing a clean non-symlink `.stage-b-build/<generation>` hierarchy. Every stated containment, exclusive-create, no-follow and post-build re-resolution invariant can hold relative to that alternate root. The Task-8 negative list covers symlinks, path escape and checkpoint replacement, but not substitution of the root of trust itself.
- **consequence:** The path checks can prove internal consistency under a caller-selected origin rather than origin from the governed repository. V3-10 is not closed even though its checkpoint race-honesty language is correct.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

### V3R3-F04 — the 21-row stable-census matrix is named, not mechanically behavior-bound

- **class:** TEST-CLOSURE / STABLE-CENSUS
- **exact v3 location:** §8.3 lines 958–986; Task 3 lines 1525–1590; §7.1 synthetic census helper contract.
- **governing Rev18/convergence requirement:** Rev18 §12.2.2–§12.2.3 stable Census A/B law and Tier-1 row 18; v2 convergence V3-14 requires each of the 21 listed census rules to be mechanically tested independently.
- **adversarial construction:** Implement the 21 exact pytest node names with assertions that merely return the table’s declared PASS, or deliberately raise `DEPENDENCY_INVENTORY_DERIVATION_INVALID` for the failure rows, without instrumenting enumeration, lstat-before-follow, recursion, classifier identity, A/B independent traversal, first-read byte ownership, scope assignment, serialization exclusion or the no-atomic-snapshot claim. Task 3 says the RED file “executes” all names, but supplies no row-specific fixture/mutation/observation contract comparable to the later adversarial descriptor model.
- **consequence:** Node-name and expected-result equality can succeed without proving the behavior represented by rows 1–21. V3-17 remains falsifiable.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

### V3R3-F05 — the A/B/C oracle manifest does not contain the 30 required inspection records

- **class:** STATIC-SECURITY / ORACLE-REACHABILITY
- **exact v3 location:** §8.7 lines 1097–1134; Task 8 line 1863.
- **governing Rev18/convergence requirement:** Rev18 §8.1 requires mechanical negative inspection across all A/B/C surfaces, including the explicit measurer parameter, setter, registry, package/import-resolution and re-export/alias attacks. v2 convergence V3-15 requires exact inspection inputs and executable assertions for every sub-domain.
- **adversarial construction:** Populate 30 `OracleInspectionCase` objects whose `surface_id` values are A01–C07 but whose `production_paths` are empty/incomplete, mechanisms inspect only a convenient file, or `forbidden_form` omits the dangerous syntax. The plan enumerates the 30 labels and defines the record schema, but nowhere instantiates each record’s exact paths, mechanism, forbidden form and expected result. A count/ID test can therefore pass while a production selector, loader hook, package manifest entry, import-resolution path or re-export remains uninspected.
- **consequence:** The claimed complete mechanical oracle can be satisfied by a hand-picked inspection surface and is not sufficient to establish production unreachability. V3-18 is not closed.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

### V3R3-F06 — the 316-row test contract still admits an expectation-echoing dispatcher

- **class:** ADVERSARIAL-EXECUTION / BEHAVIOR-BINDING
- **exact v3 location:** §8.9 lines 1168–1234; Task 13 lines 2204–2230.
- **governing Rev18/convergence requirement:** Rev18 Tier-1 row 18 and `TABLE-TIER1-ADVERSARIAL-MATRIX`; v2 convergence V3-18 requires every normative row to build a concrete fixture, enact a row-specific mutation/action, invoke the governing production behavior and compare a real observed result.
- **adversarial construction:** Generate all 316 descriptors from the frozen spec row text/hashes, give each non-empty builder/action/executor IDs, have descriptor validation reject any unknown changed action ID, and let `execute_descriptor` return an observation echoing the descriptor’s `expected_kind` / `expected_failure_code`. The concrete Task-13 test compares only echoed IDs/outcomes. The prose says each executor “ultimately invokes the governing production callable,” but the descriptor has no governing-callable identity and the plan supplies neither the 316 concrete mappings nor a mechanical sentinel/call-site observation proving that invocation. This implementation can also syntactically “consume” builder/action/outcome descriptors while leaving production behavior untested.
- **consequence:** A generic no-op/expectation-echo implementation can conform to the shown executable tests while not exercising the actual normative behavior. Under the review instruction, this is a blocking V3-20 defect.
- **repair authority:** Revision-18 implementation-plan remediation authority only; no architecture decision is required by this finding.

## 6. Closed target details

### V3-07 — deterministic build environment

The production adapter contract begins from `env = {}` and adds only the seven declared values. The fixed `PATH=/usr/bin:/bin:/usr/sbin:/sbin` is a verifier constant, not caller input. Task 15 requires the shell to remove historical discovery/render/output fallbacks and to bind the verifier-provided S2, destination and signing identity to actual build/sign arguments. No inherited caller environment survives.

### V3-16 — 32-hop precedence

The order is exact: test hop ceiling before expansion, otherwise increment once, then test repeated pathname. `chain_fs(n)` explicitly defines `n` as the number of required symlink target expansions before a regular file. The competing fixture has 32 completed expansions and an already-visited symlink next; it must terminate as `CANONICALIZATION_FAILURE_HOP_LIMIT` with count 32. The 31/32/33 and earlier-cycle cases are separately required.

### V3-19 — P20 nonselection

`RetentionMode` has exactly two members. `RetentionContext` has no measurement-only key selector. Production owns exactly:

- `requirements_blob_sha256`
- `cms_signature_blob_sha256`

as `MEASUREMENT_ONLY_DIGEST_KEYS`. Mode B additionally requires lawful P12 elision and absent retained preimage. Foreign digests fail `EVIDENCE_NOT_RETAINED`; a retained preimage forces Mode A; structural all-zero slots −4/−6 are outside `RecordedEvidenceValue` and outside P20.

## 7. Closed-surface regression review

- **M1R classifier:** PASS. Production signature remains one bytes argument and no parser selector is introduced.
- **RR18-2-N01:** PASS. Exact byte lengths 0/1/2/3 are parameterized and the native parser is monkeypatched forbidden with required call count zero.
- **native serialization:** PASS. Exact no-newline/no-terminal-separator serialization, ordering, duplicate and overflow cases remain specified.
- **direct Mach-O 8/54/43:** PASS. The plan preserves the literal Revision-18 closed tables, Header64 layout, numeric policy and 43 accepted structural rows, with production parser execution.
- **five-field primitive:** PASS. `N4ABoundaryPrimitive` has exactly the five governed fields and Task 8 asserts exact field order.
- **capability/event honesty:** PASS. Synthetic fixtures remain capability fixtures only, `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`, Generation B remains blocked on future profile freeze, and the plan does not claim live N4a/N5/Stage-B evidence.

## 8. Final lane state

MATERIAL_FINDINGS=V3R3-F01,V3R3-F02,V3R3-F03,V3R3-F04,V3R3-F05,V3R3-F06

NONBLOCKING_FINDINGS=NONE

ARCHITECTURE_DECISION_FINDINGS=NONE

The lane is **BLOCKED** on implementation-plan closure only. No finding in this memo independently requires reopening Option-A, A2R, M1R or C².
