# H3-B05 T4 Test Matrix Durability and Recovery

## Binding and scope

- Task: `H3-B05-TRUST-LICENSE-T4-TEST-MATRIX-DURABILITY-RECOVERY` (`DOCUMENTATION_RECOVERY_ONLY`; no verifier or tests implemented).
- Status: `REMOTE_DURABLE_PREFLIGHT`; integration candidate `2ed1f1446987142a3fec6690f5ecc6a60cee6825` remains under separate exact verification; this record does not claim it passed.
- Plan: `e94e1125630836ada8ef219305da47f9e6ba8b27`, Task 4 only.
- T1: `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564`.
- T2: `ba5578bfdec75939efa328a8790aaa2a03d7c6a2`.
- T3: `37c424da5a87426bec463bbc99b6922f70323849`.
- Purpose for every baseline fixture: `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`.
- Gate order below: PROCESSOR_BINDING / MANIFEST_V2 / SOURCE_TRUST / LICENSE_USE. Unless a row says otherwise, start from four valid `PASS` gate-result fixtures, same candidate hash, exact purpose, and a valid approved owner disposition. `NOT_ADMITTED` is the aggregate for every refusal row; only `AGG-06` admits.
- Status vocabulary is T1's `PASS`, `FAIL`, `NOT_OBSERVED`, `UNRESOLVED`. Refusal-code spellings below are a proposed stable T4 plan, not an existing T1 vocabulary.

## Candidate identity binding

The gate-result field carrying the cross-gate candidate identity is `candidate_identity_sha256` (required by T1 for each gate result). The license record additionally carries `candidate.candidate_identity_sha256`; its owner disposition carries `owner_disposition.candidate_identity_sha256`. T2 carries `candidate_identity.identity_sha256` plus `candidate_identity.identity_digest_state`; current digest evidence carries `candidate_identity_sha256`. T4 must compare these supplied values to the candidate/gate identity. The T1/T2/T3 artifacts inspected here do not approve an algorithm for constructing a canonical candidate identity hash. Construction-dependent cases are `BLOCKED_BY_IDENTITY_CONTRACT`; no construction is invented in this preflight. Equality-only cases use a fixed synthetic 64-hex sentinel consistently and need no canonical construction.

## Trust cases

| ID | Fixture input delta from valid baseline | P / M / T / L | Refusal code | Aggregate | Identity field / mode |
|---|---|---|---|---|---|
| TR-01 | `trust_root=null` (absent input) | PASS / PASS / NOT_OBSERVED / PASS | `SOURCE_TRUST_ROOT_ABSENT` | NOT_ADMITTED | gate `candidate_identity_sha256`; equality-only |
| TR-02 | Trust-root object violates T2 v2 schema (e.g. invalid `schema_version`) | PASS / PASS / FAIL / PASS | `SOURCE_TRUST_ROOT_MALFORMED` | NOT_ADMITTED | gate `candidate_identity_sha256`; equality-only |
| TR-03 | T2 valid record with `review_state.status=PENDING_CANDIDATE_EVIDENCE` | PASS / PASS / NOT_OBSERVED / PASS | `SOURCE_TRUST_EVIDENCE_PENDING` | NOT_ADMITTED | T2 `candidate_identity.identity_sha256`; `BLOCKED_BY_IDENTITY_CONTRACT` if fixture requires constructing the hash |
| TR-04 | Complete current-candidate trust evidence, valid current digests, completed review state and narrow authority | PASS / PASS / PASS / PASS | none | ADMITTED | gate `candidate_identity_sha256`; `BLOCKED_BY_IDENTITY_CONTRACT` for hash construction; equality-only after fixed hash supplied |
| TR-05 | Trust evidence refs and digests explicitly `HISTORICAL_EVIDENCE_ONLY` only | PASS / PASS / NOT_OBSERVED / PASS | `SOURCE_TRUST_HISTORICAL_ONLY` | NOT_ADMITTED | T2 digest `time_scope`; equality-only |
| TR-06 | T2 candidate identity hash differs from all gate results | PASS / PASS / FAIL / PASS | `CANDIDATE_IDENTITY_MISMATCH` | NOT_ADMITTED | T2 `candidate_identity.identity_sha256` vs gate `candidate_identity_sha256`; construction-dependent comparison is blocked |
| TR-07 | T2 current artifact/semantic/closed-file digest value differs from candidate's corresponding digest | PASS / PASS / FAIL / PASS | `SOURCE_TRUST_CURRENT_DIGEST_MISMATCH` | NOT_ADMITTED | T2 digest evidence `value` and `candidate_identity_sha256`; construction-dependent binding blocked |
| TR-08 | Record asserts publisher authentication/signature/intent despite T2 non-claims and byte-integrity-only digest interpretation | PASS / PASS / FAIL / PASS | `SOURCE_TRUST_PUBLISHER_AUTHENTICATION_OVERCLAIM` | NOT_ADMITTED | T2 `digest_interpretation` / `non_claims`; equality-only |
| TR-09 | T2 authority includes any broader scope (e.g. deployment or redistribution) | PASS / PASS / FAIL / PASS | `SOURCE_TRUST_AUTHORITY_WIDENED` | NOT_ADMITTED | T2 `authority`; equality-only |

**Semantic guard:** `T2 authority.local_synthetic_benchmark_candidate_admission=false` means the trust-root record itself cannot grant aggregate admission. T4 computes `SOURCE_TRUST` independently from the trust-root record. Do not turn this authority bit alone into a `SOURCE_TRUST` failure. Aggregate admission still requires all four independent gates plus exact-scope owner disposition under T1.

## License cases

| ID | Fixture input delta from valid baseline | P / M / T / L | Refusal code | Aggregate | Identity field / mode |
|---|---|---|---|---|---|
| LI-01 | T3 `owner_disposition.status=PENDING` | PASS / PASS / PASS / NOT_OBSERVED | `LICENSE_OWNER_DISPOSITION_PENDING` | NOT_ADMITTED | T3 `owner_disposition.candidate_identity_sha256`; equality-only |
| LI-02 | Owner disposition `APPROVED_FOR_EXACT_LOCAL_PURPOSE`, valid authority/timestamp, exact T1 purpose, same identity | PASS / PASS / PASS / PASS | none | ADMITTED | T3 `owner_disposition.candidate_identity_sha256`; `BLOCKED_BY_IDENTITY_CONTRACT` only if constructing hash; equality-only when supplied |
| LI-03 | At least one restriction with `status=OBSERVED`, `applicability=APPLICABLE`, `prohibits_purpose=YES` | PASS / PASS / PASS / FAIL | `LICENSE_KNOWN_PROHIBITION` | NOT_ADMITTED | T3 `candidate.candidate_identity_sha256`; equality-only |
| LI-04 | Notice `applicability=APPLICABLE`, `requirement_status=OBSERVED`, `fulfillment_status=UNFULFILLED` | PASS / PASS / PASS / FAIL | `LICENSE_REQUIRED_NOTICE_UNFULFILLED` | NOT_ADMITTED | T3 `candidate.candidate_identity_sha256`; equality-only |
| LI-05 | Same applicable notice, `fulfillment_status=FULFILLED`; all other license evidence/disposition valid | PASS / PASS / PASS / PASS | none | ADMITTED | T3 `candidate.candidate_identity_sha256`; equality-only |
| LI-06 | Training-data provenance/terms `NOT_OBSERVED`/`UNRESOLVED` alone; no known applicable prohibition, no explicit missing-evidence requirement; approved disposition | PASS / PASS / PASS / PASS | none | ADMITTED | T3 `candidate.candidate_identity_sha256`; equality-only |
| LI-07 | Only license identifier is `Apache-2.0`; no sufficient component coverage or exact-purpose disposition | PASS / PASS / PASS / NOT_OBSERVED | `LICENSE_LABEL_NOT_CLEARANCE` | NOT_ADMITTED | T3 `components.*.license_identifiers`; equality-only |
| LI-08 | T3 `candidate.candidate_identity_sha256` differs from gate-result identity | PASS / PASS / PASS / FAIL | `CANDIDATE_IDENTITY_MISMATCH` | NOT_ADMITTED | T3 `candidate.candidate_identity_sha256` vs gate `candidate_identity_sha256`; construction-dependent comparison blocked |

## Gate independence cases

| ID | Fixture input delta from valid baseline | P / M / T / L | Refusal code | Aggregate | Identity field / mode |
|---|---|---|---|---|---|
| IN-01 | Processor result is `FAIL`; trust and license fixtures remain valid | FAIL / PASS / PASS / PASS | `PROCESSOR_BINDING_GATE_FAILED` | NOT_ADMITTED | each result's `candidate_identity_sha256`; equality-only |
| IN-02 | Manifest result is `FAIL`; trust and license fixtures remain valid | PASS / FAIL / PASS / PASS | `MANIFEST_V2_GATE_FAILED` | NOT_ADMITTED | each result's `candidate_identity_sha256`; equality-only |
| IN-03 | Trust result is `FAIL`; processor, manifest, license remain valid | PASS / PASS / FAIL / PASS | trust-specific code from TR-02–TR-09 | NOT_ADMITTED | each result's `candidate_identity_sha256`; equality-only |
| IN-04 | License result is `FAIL`; processor, manifest, trust remain valid | PASS / PASS / PASS / FAIL | license-specific code from LI-03/04/08 | NOT_ADMITTED | each result's `candidate_identity_sha256`; equality-only |

Each independence assertion checks the complete returned per-gate vector: the modified gate retains its supplied failure while the other three retain their independently verified statuses. No gate may set, infer, upgrade, or substitute for another.

## Aggregation cases

| ID | Fixture input delta from valid baseline | P / M / T / L | Refusal code | Aggregate | Identity field / mode |
|---|---|---|---|---|---|
| AG-01 | One gate result omitted (test each of the four gate IDs, parameterized) | unchanged present gates; missing gate `NOT_OBSERVED` | `AGGREGATE_GATE_MISSING` | NOT_ADMITTED | present gate `candidate_identity_sha256`; equality-only |
| AG-02 | Duplicate gate result for one `gate_id` | duplicate gate `FAIL`; other gates unchanged | `AGGREGATE_GATE_DUPLICATE` | NOT_ADMITTED | duplicate entries' `candidate_identity_sha256`; equality-only |
| AG-03 | Gate result contains status outside T1 vocabulary | malformed gate `UNRESOLVED`; other gates unchanged | `AGGREGATE_GATE_STATUS_MALFORMED` | NOT_ADMITTED | malformed result's `candidate_identity_sha256`; equality-only |
| AG-04 | One otherwise valid gate result carries a different candidate hash | mismatching gate `FAIL`; others unchanged | `CANDIDATE_IDENTITY_MISMATCH` | NOT_ADMITTED | all four gate `candidate_identity_sha256`; comparison only is blocked if the hashes must be generated canonically |
| AG-05 | One gate and/or owner disposition uses a different purpose | affected gate `FAIL` (or unchanged if gate has no purpose field); license `FAIL` when disposition differs | `AGGREGATE_PURPOSE_MISMATCH` | NOT_ADMITTED | gate `candidate_identity_sha256`; T3 owner disposition hash; equality-only |
| AG-06 | Four valid `PASS` gate results and valid owner disposition, same exact identity, purpose, revision and artifact/semantic digest set | PASS / PASS / PASS / PASS | none | ADMITTED | four gate `candidate_identity_sha256` plus T3 owner disposition `candidate_identity_sha256`; canonical construction blocked, equality-only with fixed supplied hash |
| AG-07 | Owner disposition is individually approved but its candidate hash differs from the four matching gate hashes | PASS / PASS / PASS / FAIL | `OWNER_DISPOSITION_IDENTITY_MISMATCH` | NOT_ADMITTED | T3 `owner_disposition.candidate_identity_sha256` vs four gate fields; construction-dependent comparison blocked |

## Identity architecture disposition

Current identity architecture status: `ARCHITECTURE_GAP_REQUIRES_APPROVAL`. No identity-construction algorithm is authorized here, and this documentation task does not request or imply approval. Do not compute a candidate hash.

The 28 matrix cases are partitioned by whether the asserted behavior needs canonical identity construction. `EQUALITY_ONLY_AVAILABLE_NOW` permits only comparison of caller-supplied fixed synthetic identity strings (for example, the same sentinel across fields or two deliberately distinct sentinels). It does not permit generating an identity from candidate content. Cases listed as identity-blocked may have a separately runnable equality-only subcheck, but their construction-dependent assertion remains blocked and must not be represented as covered.

### EQUALITY_ONLY_AVAILABLE_NOW (19 cases)

`TR-01`, `TR-02`, `TR-05`, `TR-08`, `TR-09`; `LI-01`, `LI-03`, `LI-04`, `LI-05`, `LI-06`, `LI-07`; `IN-01`, `IN-02`, `IN-03`, `IN-04`; `AG-01`, `AG-02`, `AG-03`, `AG-05`.

These cases use supplied values or do not require identity construction. `AG-05` checks exact purpose equality and can use the fixed supplied identity.

### BLOCKED_BY_IDENTITY_CONSTRUCTION_CONTRACT (9 cases)

`TR-03`, `TR-04`, `TR-06`, `TR-07`, `LI-02`, `LI-08`, `AG-04`, `AG-06`, `AG-07`.

For these case IDs, only the construction-dependent assertion is blocked. Supplying fixed synthetic identity values can exercise equality/comparison plumbing in isolation, but does not satisfy or replace the blocked construction coverage. Keep each blocked case visible in the test plan and mark it blocked until an approved identity construction contract is provided.

## Identity-construction blocked cases

`BLOCKED_BY_IDENTITY_CONTRACT`: any fixture requiring T4 to compute candidate identity SHA-256 bytes from the model identity, revision, file set, artifact digests, processor/preprocessing digests, or semantic fields. This includes the construction component of TR-03, TR-04, TR-06, TR-07, LI-02 when the input hash must be made, LI-08, and AG-04/AG-06/AG-07. Tests can cover equality-only semantics by supplying the same deterministic 64-hex fixture value to every relevant field; that does not resolve or imply a production canonical construction.

The identity architecture review status is `ARCHITECTURE_GAP_REQUIRES_APPROVAL`. Prompt 5 was not present in the inspected repository prompt materials/search results, and none of the pinned T1/T2/T3 interfaces provides an approved canonical construction. Keep these cases blocked until the contract is supplied and approved. Do not substitute a locally invented serialization or hash recipe.

## Proposed refusal-code plan

Stable codes to assert in T4 (subject to implementation mapping; no such enum is defined by T1):

- `SOURCE_TRUST_ROOT_ABSENT`, `SOURCE_TRUST_ROOT_MALFORMED`, `SOURCE_TRUST_EVIDENCE_PENDING`, `SOURCE_TRUST_HISTORICAL_ONLY`, `SOURCE_TRUST_CURRENT_DIGEST_MISMATCH`, `SOURCE_TRUST_PUBLISHER_AUTHENTICATION_OVERCLAIM`, `SOURCE_TRUST_AUTHORITY_WIDENED`.
- `LICENSE_OWNER_DISPOSITION_PENDING`, `LICENSE_KNOWN_PROHIBITION`, `LICENSE_REQUIRED_NOTICE_UNFULFILLED`, `LICENSE_LABEL_NOT_CLEARANCE`.
- `PROCESSOR_BINDING_GATE_FAILED`, `MANIFEST_V2_GATE_FAILED`.
- `AGGREGATE_GATE_MISSING`, `AGGREGATE_GATE_DUPLICATE`, `AGGREGATE_GATE_STATUS_MALFORMED`, `CANDIDATE_IDENTITY_MISMATCH`, `AGGREGATE_PURPOSE_MISMATCH`, `OWNER_DISPOSITION_IDENTITY_MISMATCH`.

Avoid a second generic aggregate refusal code when a more specific per-gate refusal is available; preserve all applicable stable codes in the returned `refusal_codes` collection. No refusal code by itself changes unrelated gate statuses.
