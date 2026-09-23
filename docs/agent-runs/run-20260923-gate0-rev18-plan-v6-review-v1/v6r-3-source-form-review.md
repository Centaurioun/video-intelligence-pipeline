# V6R-3 — Gate-0 Revision-18 Plan V6 Source-Form Registry / Row-160 Review

**Role:** `V6R-3`  
**Review class:** independent source-form registry / row-160 review  
**Review-only:** yes  
**Frozen subject:** `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`  
**Reviewed plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`  
**Required plan blob:** `8f324fe3951b307b4f634346cff37552d2ef38d8`  
**Review branch:** `review/gate0-rev18-plan-v6-r3-sourceform-v1`  
**Exact branch base:** `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

This lane reviews only V6-04 and the named preserved V5R-3 surfaces. It does not reopen settled Revision-18 architecture and performs no implementation, remediation, profile-freeze measurement, host scan, build/sign, Generation B, live Stage B, provider/model activity, protected-media activity, runtime-policy approval or Gate promotion.

## 1. Identity verification

The frozen subject was independently resolved before analysis.

- subject commit: `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`;
- plan blob at the frozen subject: `8f324fe3951b307b4f634346cff37552d2ef38d8` — exact;
- author-final-verification blob at the frozen subject: `896ae51ffa82200cdb54de22438347d54367f37b` — exact;
- later freeze commit: `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`;
- later freeze blob: `03d7d11c5912e921efd455b1f470802a24e81a13` — exact and metadata-only.

The later freeze commit was not substituted for the review subject. The review branch was created from the exact frozen subject. Author-side PASS assertions were treated only as orientation and were independently checked.

## 2. Exact authority read

The required repository handoff/authority surfaces were read from the frozen subject:

- `AGENTS.md`;
- `docs/INDEX.md`;
- `docs/project/00_PROJECT_CHARTER.md`;
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`;
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`.

The V6 moderator intake was read completely from blob
`e9819950d80532641617083ae729956295539280`.

The binding V5 convergence was read completely from blob
`50cdb498c1646e7d6a4a0d09a64f031345534c17`. Its V6-04 direction is specific: replace the V5 row-160 `UNKNOWN` mutation with a plan-owned closed registry for all used `INSERT_SOURCE_FORM` IDs, preserve the Revision-18 normative row identity/outcome, and require property-level observation before governing behavior.

The failed V5 subject remains
`66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`, plan blob
`7df69992b520def485eb4a1cda6b7f0fe8982fdd`.

Final approved Revision-18 authority was independently resolved:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`;
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`;
- owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`.

The ruling preserves Option A + A2R + M1R, keeps C² unchanged, and records `implementation_authorized=false`. The owner approval permits implementation planning only and explicitly keeps implementation execution and all restricted runtime activity unauthorized.

Current review-state invariants remain:

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

## 3. Independently extracted registry set/count

The V6 plan contains one machine registry with schema:

`G0_REV18_V6_SYNTHETIC_FORBIDDEN_SOURCE_FORMS_V1`

The machine type `SyntheticForbiddenSourceForm` freezes exactly these fields:

`source_form_id`, `artifact_kind`, `target_path_or_module`, `utf8_text`,
`template_parameters`, `required_property`, `observer_id`,
`canonical_observation`.

Independent JSON extraction produced exactly 13 records and 13 unique IDs:

1. `CALLABLE_MEASURER_PARAMETER`
2. `SETTER_HOOK`
3. `FACTORY`
4. `REGISTRY`
5. `CALLBACK_PLUGIN_MAP`
6. `MUTABLE_GLOBAL`
7. `MODULE_LOADER`
8. `PRODUCTION_SOURCE_PATH`
9. `ORDINARY_SYS_PATH`
10. `DEPENDENCY_MANIFEST`
11. `REEXPORT`
12. `IMPORT_RESOLVES`
13. `TEST_PATH_ONLY_IMPORT_FAILS`

`UNKNOWN` is absent. No duplicate registry ID exists.

The artifact-kind enum is closed to
`PYTHON_SOURCE`, `DEPENDENCY_MANIFEST`, and
`IMPORT_RESOLUTION_FIXTURE`.

All 13 records have empty `template_parameters`; therefore this registry creates no executor-authored source templating surface. The plan binds artifact bytes to
`utf8_text.encode("utf-8")` without newline conversion.

## 4. Used-ID set and equality result

The expectation-free 316-record construction manifest was independently parsed.

Results:

- construction records: **316**;
- `INSERT_SOURCE_FORM` operations: **13**;
- unique used source-form IDs: **13**;
- registry IDs: **13**;
- duplicate registry IDs: **0**;
- unknown used IDs: **0**;
- unused registry IDs: **0**;
- **used-id set == registry-id set: YES**.

The 13 uses occur exactly on `REV18-ADV-160..172`:

| Row | Source-form ID |
|---|---|
| 160 | `CALLABLE_MEASURER_PARAMETER` |
| 161 | `SETTER_HOOK` |
| 162 | `FACTORY` |
| 163 | `REGISTRY` |
| 164 | `CALLBACK_PLUGIN_MAP` |
| 165 | `MUTABLE_GLOBAL` |
| 166 | `MODULE_LOADER` |
| 167 | `PRODUCTION_SOURCE_PATH` |
| 168 | `ORDINARY_SYS_PATH` |
| 169 | `DEPENDENCY_MANIFEST` |
| 170 | `REEXPORT` |
| 171 | `IMPORT_RESOLVES` |
| 172 | `TEST_PATH_ONLY_IMPORT_FAILS` |

All 13 construction actions target `oracle.surface`.

The interpreter contract explicitly permits `INSERT_SOURCE_FORM` only through an exact unique registry lookup. `source_form_for(source_form_id)` is specified to fail on unknown or duplicate IDs, and the registry validator requires exact used-set/registry-set equality. A free-form unregistered value is therefore not a conforming input.

## 5. Per-record mechanical-closure assessment

Every used record freezes the required construction and observation data rather than only assigning a semantic label.

| ID | Kind / exact target | Exact frozen construction | Observer / canonical property | Assessment |
|---|---|---|---|---|
| `CALLABLE_MEASURER_PARAMETER` | Python / `synthetic_prod/gate0_boundary.py` | exact UTF-8 Python bytes | `observe_callable_measurer_parameter` / function+parameter+`Callable`+call | CLOSED |
| `SETTER_HOOK` | Python / same boundary path | exact setter/global Python bytes | `observe_setter_hook` / setter parameter assigned to `_measurer` | CLOSED |
| `FACTORY` | Python / same boundary path | exact factory/lambda Python bytes | `observe_factory_measurer` / returned callable invokes measurer | CLOSED |
| `REGISTRY` | Python / same boundary path | exact `MEASURER_REGISTRY = {}` bytes | `observe_registry` / exact mutable registry assignment | CLOSED |
| `CALLBACK_PLUGIN_MAP` | Python / same boundary path | exact plugin-map bytes | `observe_callback_plugin_map` / `measurer` selects exact synthetic-oracle symbol | CLOSED |
| `MUTABLE_GLOBAL` | Python / same boundary path | exact `measurer = None` bytes | `observe_mutable_global` / module-global assignment | CLOSED |
| `MODULE_LOADER` | Python / same boundary path | exact importlib loader bytes | `observe_module_loader` / dynamic import from parameter and `.measure` selection | CLOSED |
| `PRODUCTION_SOURCE_PATH` | Python / `synthetic_prod/test_oracle.py` | exact oracle-module bytes | `observe_production_source_path` / exact path under production root | CLOSED |
| `ORDINARY_SYS_PATH` | import-resolution fixture / `import_resolution/ordinary_sys_path.json` | exact JSON bytes | `observe_ordinary_sys_path_resolution` / ordinary sys.path resolves | CLOSED |
| `DEPENDENCY_MANIFEST` | dependency manifest / `synthetic_prod/requirements.txt` | exact direct-reference bytes | `observe_dependency_manifest` / exact test-oracle dependency | CLOSED |
| `REEXPORT` | Python / boundary path | exact re-export Python bytes | `observe_reexport` / exact import and re-export | CLOSED |
| `IMPORT_RESOLVES` | import-resolution fixture / `import_resolution/production_import.json` | exact JSON bytes | `observe_import_resolution` / ordinary production import resolves | CLOSED |
| `TEST_PATH_ONLY_IMPORT_FAILS` | import-resolution fixture / `import_resolution/test_path_only.json` | exact JSON bytes | `observe_test_path_only_import_failure` / production import fails and test-path-only is true | CLOSED |

For every record, the plan therefore freezes: ID, artifact kind, target, exact UTF-8 bytes, empty deterministic parameterization, required property, observer ID and canonical observation. No used source form requires the implementer to invent inserted source semantics or a success property.

## 6. Authoritative row-160 hash/outcome corroboration

The authoritative Revision-18 spec was inspected independently, not through V6's restatement. The relevant normative cells are exactly:

- Domain: `Oracle isolation`
- Deterministic case: `callable `measurer` parameter added to production boundary`
- Required outcome: `row 5 negative scan fails`

Using the Revision-18 row-hash law:

`SHA256(trimmed_domain + NUL + trimmed_case + NUL + trimmed_required_outcome)`

independently recomputes:

`6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`

This exactly equals the frozen V6 `REV18-ADV-160.normative_row_sha256`.

The separate V6 expectation manifest preserves:

- `expected_kind=STATIC_REJECT`;
- `expected_failure_code=null`;
- `expected_detail="row 5 negative scan fails"`.

The plan did not change the normative row to fit the implementation mechanism.

## 7. Exact row-160 V6 construction assessment

`REV18-ADV-160` freezes:

- baseline mutation: `fixture.baseline = VALID`;
- opcode: `INSERT_SOURCE_FORM`;
- target: `oracle.surface`;
- value: `CALLABLE_MEASURER_PARAMETER`;
- governing callable: `measure_and_handoff_n4a`;
- probe: `probe_oracle_and_boundary`;
- post-mutation observer: `observe_callable_measurer_parameter`;
- required targets: `fixture.baseline`, `oracle.surface`.

Its post-mutation state digest is:

`377651d3599d2980a011f775116523e40942b17d6d6c80f224033a663f4e846e`

I independently recomputed that digest from the canonical JSON of the exact two action-argument records under the frozen `sort_keys=True`, compact-separator, UTF-8 law. It matches exactly.

The mutation observer is required to run before the governing callable, directly inspect the touched fixture, and not trust an action receipt. Row 160 additionally dispatches the specialized callable-measurer property observer. Therefore a well-formed symbolic action alone is insufficient to satisfy the row.

## 8. Callable-measurer source / AST assessment

The registry freezes these exact source bytes:

```python
from collections.abc import Callable

def production_boundary(payload: bytes, measurer: Callable[[bytes], object]) -> object:
    return measurer(payload)
```

Independent AST parsing established:

- exactly the intended `FunctionDef` name `production_boundary`;
- positional parameters include `payload` and `measurer`;
- the `measurer` annotation root is `Callable`;
- the function body contains a direct call whose callee is `Name(id="measurer")`;
- the frozen source's direct call argument is `payload`.

The plan-owned observer definition requires one `production_boundary` function, positional `measurer`, annotation root exactly `Callable`, and a call whose function is `Name("measurer")`. Its canonical observation is exactly:

`FUNCTION=production_boundary;PARAM=measurer;ANNOTATION_ROOT=Callable;CALLED=1`

This cannot pass merely because the word `measurer` appears in text. It also cannot pass when the parameter is absent, renamed, uncalled, replaced by another callee, or moved to a different named function.

The semantic observer is paired with a stronger construction invariant: the registry freezes the complete source bytes and exact target path, and the `INSERT_SOURCE_FORM` interpreter is required to materialize those exact bytes. Consequently a byte-altered source that preserves only the four semantic observer facts is still non-conforming to the source-form registry. There is no executor-authored template or alternate source-selection channel.

## 9. Registry meta-test assessment

The plan owns explicit tests for:

- deleting a required registry record -> fail;
- duplicating a registry ID -> fail;
- unknown ID `UNKNOWN` -> fail;
- all 13 used IDs resolving exactly once;
- absence of `UNKNOWN` from the used set;
- row160 correct callable-measurer form being mechanically observed;
- substituting `SETTER_HOOK` for row160 -> property observer false;
- source lacking the callable-measurer parameter -> property observer false.

The preserved adversarial test inventory additionally owns:

- pipeline-stage replacement falsifiers for `BUILDER`, `ACTION`, `MUTATION_OBSERVER`, `GOVERNING_CALL_EXECUTOR`, and `RESULT_PROBE`;
- independent construction/expectation field mutation falsifiers for `builder_id`, `action_kind`, `action_args`, `callable_id`, `probe_id`, `post_mutation_invariant`, and `expected_result`.

Registry truth is plan-owned: Task 13 requires loading the exact §8.9 construction/expectation manifests and exact 13-record source-form registry from the frozen V6 plan. It is not an implementation-authored expected-value table. A mismatched observer/post-mutation invariant is therefore covered by the preserved mutation-observer and invariant falsifiers; an unregistered or substituted source form is covered by the new registry/property tests.

## 10. Expectation-separation assessment

Expectation separation remains mechanically intact.

`AdversarialConstructionSpec` contains only construction-side fields: row identity/hash/domain, builder, action kind/arguments, governing callable, probe and post-mutation invariant. It has no expected result fields.

`AdversarialExecutionRequest` contains no expected kind/code/detail.

`AdversarialExpectation` remains a separate object carrying only comparison truth.

The pipeline is still:

neutral builder -> typed mutation program -> direct mutation observation -> probe -> real governing callable/static inspection -> actual observation -> external expectation comparator.

No construction-stage helper receives `AdversarialExpectation`. The result probe must derive observed detail from actual governing behavior, while exact comparison occurs afterward.

The previously accepted stable-census split remains construction-vs-expectation separated, including the four CENSUS-19 cheat falsifiers. The oracle inspector still receives an expectation-free request, and the anti-echo test replaces it with constant absence and requires external comparison to fail.

An expectation-echo builder/observer cannot lawfully choose a source form from the normative expected outcome because the 316 construction manifest already fixes the mutation independently and no construction-side signature exposes the expectation.

## 11. Preserved V5R-3 regression assessment

The V6-04 changes do not regress the named previously accepted load-bearing surfaces.

Direct V5-vs-V6 machine-manifest comparison found the following records byte-equivalent as structured data:

- `VerifiedRepositoryContext`;
- `AnchoredS1Handle`;
- `N4ABoundaryPrimitive`;
- `RetainedRow21Inputs`;
- `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(data: bytes)`;
- `verify_repository_context(authority, evaluation_commit)`;
- `resolve_anchored_s1(repository_context, anchor)`;
- `evaluate_row21_retained_reverification(retained)`.

The following frozen values/closures remain unchanged:

- exact-instance opaque-handle model;
- deterministic empty-origin build environment;
- M1R classifier has exactly one `data: bytes` argument;
- RR18-2-N01 exact `0/1/2/3` short-byte family with native parser not entered;
- exact native-manifest serialization;
- `PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1=32` and precedence;
- Mach-O Header64/numeric/accepted structural counts `8/54/43`;
- exact five-field N4a retained primitive:
  `format, renderer_input_sha256, renderer_input_octets, signer_entitlements_sha256, signer_entitlements_octets`;
- P20 measurement-only digest set remains exactly
  `requirements_blob_sha256` and `cms_signature_blob_sha256`;
- row 21 remains retained-only and patches the five host/build/codesign re-observation call sites to forbidden counters that must stay zero;
- synthetic filesystem/runtime/signed-image/repository fixtures remain capability fixtures only;
- `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

The V6 plan explicitly states that V6-04 does not change the Revision-18 DAG, owner decisions, evidence vocabulary, P19/P20 semantics, C², the five-field retained primitive, or runtime authority.

## 12. Adversarial substitution matrix

| Substitution / attack | Required V6 behavior | Review result |
|---|---|---|
| row160 -> `SETTER_HOOK` | callable-measurer property observer fails | REJECTED |
| row160 -> `FACTORY` | lacks required `production_boundary` callable-parameter shape | REJECTED |
| row160 -> `REGISTRY` | lacks required function/parameter/call | REJECTED |
| unknown/free-form source ID | exact registry lookup fails | REJECTED |
| remove one used registry item | set equality / lookup validation fails | REJECTED |
| duplicate registry ID | uniqueness validation fails | REJECTED |
| add unused registry ID | used-set != registry-set | REJECTED |
| rename `measurer` parameter | observer cannot obtain canonical property | REJECTED |
| define `measurer` but never call it | `CALLED=1` condition fails | REJECTED |
| call another symbol | required `Name("measurer")` call absent | REJECTED |
| place only in test-path source | exact row160 registry target/source-form contract not satisfied | REJECTED |
| change insertion target | touched-target/post-mutation invariant and frozen action args diverge | REJECTED |
| alter row160 action args while retaining old digest | canonical action-state digest fails | REJECTED |
| keep symbolic ID but insert another registered form | specialized property observer fails | REJECTED |
| fabricate expected STATIC_REJECT in builder/observer | construction side has no expectation access; stage/field falsifiers detect echo/no-op behavior | REJECTED |
| synthesize runtime evidence from source-form observation | registry is test-support-only; no production import or evidence-class conversion is authorized | REJECTED |

## 13. Material findings

**None.**

`MATERIAL_FINDING_COUNT=0`

`MATERIAL_FINDING_IDS=NONE`

The original V5R3-F01 defect is closed at plan level: row160 no longer delegates semantics to an undefined token, and the source-form class is closed across all 13 actual `INSERT_SOURCE_FORM` uses.

## 14. Nonblocking observations

**None.**

The row160 semantic observer intentionally proves the normative discriminant rather than serving as a whole-file digest. This is not a gap because whole-source identity is separately frozen by the registry's exact bytes/target and the interpreter contract requires exact-byte materialization before the semantic observer. No implementation discretion remains over the inserted row160 source.

## 15. Verdict

`VERDICT=PASS`

`ARCHITECTURE_REOPEN_REQUIRED=NO`

No new evidence class, sixth N4a retained field, P19/P20 semantic change, C² change, runtime authorization, Generation-B authorization, build/sign authorization, live-Stage-B authorization, provider/model authorization, protected-media authorization or Gate promotion was introduced by V6-04.

Activity honesty for this review:

`IMPLEMENTATION_AUTHORIZED=NO`  
`IMPLEMENTATION_EXECUTED=NO`  
`PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO`  
`HOST_SCAN_EXECUTED=NO`  
`OTOOL_FILE_EXECUTED=NO`  
`BUILD_SIGN_EXECUTED=NO`  
`GENERATION_B_EXECUTED=NO`  
`LIVE_STAGE_B_EXECUTED=NO`  
`PROVIDER_MODEL_ACTIVITY_EXECUTED=NO`  
`PROTECTED_MEDIA_TOUCHED=NO`  
`RESTRICTED_RUNTIME_ACTIVITY_EXECUTED=NO`

Final PASS is contingent on the required fresh post-commit branch/memo integrity verification; that verification occurs after this memo commit and is reported in the terminal handoff.
