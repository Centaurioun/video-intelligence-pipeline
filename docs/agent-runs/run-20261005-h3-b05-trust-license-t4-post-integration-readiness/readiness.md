# H3-B05 Trust/License T4 Post-Integration Readiness Audit

**Task:** `H3-B05-TRUST-LICENSE-T4-POST-INTEGRATION-READINESS-AUDIT`
**Type:** `READ_ONLY_PREPARATORY`
**Status:** `PLAN_RECONCILIATION_REQUIRED`
**Scope:** readiness/dependency audit only. No T4 code or tests, no candidate identity/hash construction, and no owner decision were made.

## Anchors and conclusion

- T4 matrix branch/head: `preflight/h3-b05-trust-license-t4-test-matrix-durable-20261005` / `97b3eb775df7929c67c5e99038b6cb47d2957a18` (28 cases).
- Exact T2/T3 interface integration: product `2ed1f1446987142a3fec6690f5ecc6a60cee6825`, tree `2deb5431f5408a4b5d8c70377db94d983c59b61e`; verification `18d1aa24f234806995c89122d7c94fbea69cd727`, `VERIFIED_PASS`.
- Governing trust/license plan: `docs/superpowers/plans/2026-10-05-h3-b05-source-trust-license-implementation-plan.md`; its T4 node is `T4_ADMISSION_AGGREGATOR_TDD`, serial, dependent on T1/T2/T3 and sole owner of verifier plus tests.
- Current identity preflight: `h3-b05-candidate-identity.v1` is `NOT_APPROVED`; independent review is `APPROVE_WITH_AMENDMENTS`. The amended draft remains blocked on a complete `processor_binding_digest` contract/evidence boundary. No hash was computed.

**Disposition:** The integrated T2/T3 interfaces are structurally ready for consumption, but T4 is not ready to implement. Equality-only synthetic cases do not authorize shipping a partial verifier whose central cross-record identity binding has an undefined identity contract. The current plan does not describe T4A/T4B or grant a partial implementation boundary. Reconcile the plan after the owner-approved identity contract and processor-binding contract are settled; do not split T4 under the present authority.

## Case classification

`IMPLEMENTABLE_NOW_WITH_SYNTHETIC_EQUALITY_VALUES` means the described test behavior can use one caller-supplied fixed synthetic 64-hex sentinel consistently and assert equality/status/refusal behavior without constructing an identity. It does **not** mean production verifier implementation is authorized now. In mixed cases below, only that equality-only variant is implementable; the construction-dependent assertion remains identity-blocked.

| Class | Matrix case IDs | Qualification |
|---|---|---|
| `IMPLEMENTABLE_NOW_WITH_SYNTHETIC_EQUALITY_VALUES` | TR-01, TR-02, TR-03*, TR-04*, TR-05, TR-06*, TR-07*, TR-08, TR-09; LI-01, LI-02*, LI-03, LI-04, LI-05, LI-06, LI-07, LI-08*; IN-01–IN-04; AG-01–AG-07* | All 28 case behaviors can be represented with synthetic records and supplied equality values. `*` has a separately blocked identity-construction assertion; see next row. These fixtures do not establish current 224 evidence or owner approval. |
| `BLOCKED_ON_IDENTITY_CONTRACT` | Construction-dependent portions of TR-03, TR-04, TR-06, TR-07, LI-02, LI-08, AG-04, AG-06, AG-07 | No canonical construction or approved input projection exists. Equality comparison over supplied values remains testable; deriving/validating the value from model/revision/artifact/semantic/processor inputs is blocked. Identity mismatch outcome semantics are already required; construction is not. |
| `BLOCKED_ON_CURRENT_CANDIDATE_EVIDENCE` | No synthetic matrix case; actual-candidate PASS paths in TR-04, LI-02, LI-05, LI-06, AG-06 | This is an actual-candidate gate, not a ban on synthetic pass fixtures. T2 is `PENDING_CANDIDATE_EVIDENCE`; identity/current-byte/current-digest fields are null or unobserved. T3 owner disposition is `PENDING`; component/path/terms and notice fulfillment remain unresolved. The actual candidate cannot be given a PASS by this audit. |
| `BLOCKED_ON_OWNER_DISPOSITION` | No synthetic matrix case; actual-candidate trust/license PASS paths in TR-04, LI-02, LI-05, LI-06, AG-06 | The approved project policy is not a candidate-specific decision. Actual T2 owner identity/authority/timestamp and candidate-specific trust successor are absent; actual T3 owner decision/reference/authority/identity/timestamp is pending. Synthetic fixtures may test how an explicit disposition is consumed, but may not claim one for the actual candidate. |
| `BLOCKED_ON_PROCESSOR_BINDING_CONTRACT` | No distinct matrix case; prerequisite to candidate identity contract/construction and actual PROCESSOR_BINDING PASS | The amended identity draft requires `processor_binding_digest`, distinct from `processor_digest`, from a closed projection with processor/image processor/tokenizer identities and revisions, settings/invocation, preprocessing code identity, runtime implementation identity, and a settled candidate-affecting runtime/library boundary. That contract/evidence is not approved/observed. IN-01 can test a supplied synthetic processor `FAIL`; it cannot establish the processor contract or a real processor PASS. |

The matrix has 28 named cases (9 trust, 8 license, 4 independence, 7 aggregation). The identity-blocked entries are **sub-portions**, not a claim that their equality-only variants cannot be written. None of the 28 requires real 224 evidence when built as a synthetic unit fixture. Conversely, none can turn the actual candidate's pending evidence into a PASS.

## T4 atomicity and plan reconciliation

The approved plan has one T4 node: write refusal tests first, then the narrow verifier; T4 owns both verifier and test file; it integrates all four independent gates and validates candidate identity consistency. It has no T4A/T4B nodes, no separate public interface for a schema-only gate evaluator, and no permission to release an intermediate implementation. T2/T3 interface freeze is satisfied by the exact verified integration above, but this does not satisfy the newly surfaced identity prerequisite.

Therefore `T4_SPLIT_PERMITTED=false`. A synthetic-only helper could be built in the abstract, but publishing it as production code would still define an incomplete verifier interface and invite a partial gate result before the identity binding contract exists. Plan authority does not permit that split. Reconcile the plan to explicitly bind the approved identity contract, processor binding, and their sequencing before reopening the single T4 node. Do not silently amend the plan in this audit.

The independent Manifest-v2 identity-impact preflight treats its unrelated byte-integrity/publication Task 4 as identity-independent; that conclusion does not apply to this Trust/License admission aggregator T4, whose own plan explicitly validates cross-record candidate identity and aggregates admission.

## Refusal-code disposition

No proposed name is adopted here. T1 defines gate statuses and all-pass aggregation, but does not define a refusal-code enum or `refusal_codes` return shape.

- **Implementation-local spelling choices:** all proposed literal strings may be replaced with ordinary local identifiers if the implementation exposes such diagnostics: `SOURCE_TRUST_ROOT_ABSENT`, `SOURCE_TRUST_ROOT_MALFORMED`, `SOURCE_TRUST_EVIDENCE_PENDING`, `SOURCE_TRUST_HISTORICAL_ONLY`, `SOURCE_TRUST_CURRENT_DIGEST_MISMATCH`, `SOURCE_TRUST_PUBLISHER_AUTHENTICATION_OVERCLAIM`, `SOURCE_TRUST_AUTHORITY_WIDENED`, `LICENSE_OWNER_DISPOSITION_PENDING`, `LICENSE_KNOWN_PROHIBITION`, `LICENSE_REQUIRED_NOTICE_UNFULFILLED`, `LICENSE_LABEL_NOT_CLEARANCE`, `PROCESSOR_BINDING_GATE_FAILED`, `MANIFEST_V2_GATE_FAILED`, `AGGREGATE_GATE_MISSING`, `AGGREGATE_GATE_DUPLICATE`, `AGGREGATE_GATE_STATUS_MALFORMED`, `CANDIDATE_IDENTITY_MISMATCH`, `AGGREGATE_PURPOSE_MISMATCH`, and `OWNER_DISPOSITION_IDENTITY_MISMATCH`.
- **Normative semantics that names cannot change:** missing/malformed/pending/historical trust evidence cannot pass; historical digests do not satisfy current evidence; current digest/candidate mismatch fails closed; no publisher-attestation overclaim; no broader authority; known applicable prohibition and observed applicable unfulfilled notice block; an Apache label alone is not clearance; unknown training terms alone do not block this exact local purpose absent a known prohibition or explicit policy requirement; each of the four gates remains independent; identity and purpose bindings must match; and admission requires all four gates plus exact-purpose candidate-specific disposition.
- **Plan/contract amendment required before treating the matrix's diagnostic protocol as binding:** stable public code vocabulary, one-vs-many code cardinality/ordering, retaining every applicable code in a `refusal_codes` collection, and exact one-to-one mapping of malformed subconditions to diagnostics. These are not defined by the plan/T1. In particular, the matrix sentence requiring a `refusal_codes` collection is additional interface behavior, not a local spelling choice.

## Dependency DAG and owner/evidence gates

`PROCESSOR_BINDING` and `MANIFEST_V2` evidence are independent inputs; neither is inferred from Trust/License. The sequence below distinguishes architecture prerequisites from candidate-specific evidence and final aggregation.

1. **Processor-binding contract:** settle the complete closed binding projection and what candidate-affecting runtime/library identity it includes. Establish candidate-specific processor/image-processor/tokenizer revision, settings and invocation, preprocessing implementation identity, and required runtime implementation/version evidence. Keep its `processor_binding_digest` distinct from `processor_digest`. No processor PASS is established here.
2. **Candidate identity contract approval:** owner approves one exact versioned identity input projection/serialization, including the resolved processor binding and applicable raw-weight/multiweight rule. `APPROVE_WITH_AMENDMENTS` is review advice, not approval. Do not construct a digest before this gate.
3. **Candidate evidence collection/verification:** establish actual current Manifest-v2 closed-file/manifest evidence and its candidate binding; establish complete processor binding and its separate gate result. Verify current bytes only under separately authorized bounded candidate work. Historical retained receipts/digests remain historical and cannot be relabeled current.
4. **Candidate identity computation:** only after steps 1–3 and the approved contract's inputs exist may the authorized task compute the candidate identity. Bind the exact approved version and value consistently into every required gate/T2/T3 identity slot; do not normalize mismatches.
5. **Trust successor and owner disposition:** create an immutable T2 successor (do not mutate predecessor) bound to approved identity and current digests, with observed owner identity/authority, decision reference/time, exact purpose, current-byte verification, and actual candidate-specific trust decision. Trust policy approval alone is insufficient.
6. **License successor and candidate-specific owner disposition:** create an immutable T3 successor with exact identity/purpose and owner identity/authority/reference/UTC time; establish applicable component/path/terms coverage, restrictions, required notices/fulfillment, dependency/runtime assets, and explicit unknowns; record the owner's actual decision. A license name or pending record is not PASS.
7. **Plan reconciliation and single T4:** amend/reconcile T4's normative dependencies and accepted outputs to include the approved identity contract, complete processor-binding contract, and any approved refusal interface. Once that architecture dependency is met and T1/T2/T3 interfaces are frozen, the single T4 TDD/verifier node may be implemented with synthetic fixtures; actual 224 owner dispositions are not prerequisites for writing synthetic tests. Preserve separate statuses for processor, Manifest-v2, source trust, and license/use.
8. **Actual candidate successors and four-gate PASS:** independently, the actual candidate must have complete current evidence, the approved identity and its authorized computation, immutable T2/T3 successors with candidate-specific owner decisions, and independently verified processor and Manifest-v2 results. Only when all four gate results are PASS, all identity/purpose bindings agree, and required exact-purpose candidate-specific owner disposition is valid may the aggregate report admission. Any missing, pending, null, historical-only, mismatched, prohibited, or unresolved required input prevents PASS. This audit produces none of those gate results or decisions.

## Open Problems

- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` — identity contract not owner-approved.
- `P-H3-B05-CANDIDATE-IDENTITY-PROCESSOR-RUNTIME-OMISSION` — amended identity depends on processor/runtime binding whose complete boundary is unsettled.
- `P-H3-B05-CANDIDATE-IDENTITY-MULTIWEIGHT-SEMANTIC-PROJECTION` — raw-weight/multiweight rule must be resolved by the approved identity contract.
- `B05-INTERFACE-IDENTITY-CROSSRECORD-CHECK` — T4 must compare every supplied candidate identity field; verified interface schemas do not perform consumer-level equality enforcement.
- `P-H3-B05-224-TRUST-LICENSE-CURRENT-EVIDENCE-PENDING` — no actual current T2/T3 evidence or candidate-specific owner disposition; no trust/license PASS.
- `H3-B05-T4-REFUSAL-CODE-NAMES` — matrix suggestions are unapproved; exact names may be local, proposed externally observable collection semantics need contract authority.
- `H3-B05-T4-PLAN-DEPENDENCY-RECONCILIATION` — current plan's T4 dependency list does not include the identity/processor-binding blockers later identified by the verified integration and identity impact review; resolve before T4 implementation.

## Next action

Obtain/settle the processor-binding contract and owner-approved candidate-identity contract first, then reconcile the trust/license plan's single T4 dependency/output contract. That can reopen synthetic T4 implementation after T1/T2/T3 are frozen. Separately, actual candidate four-gate PASS remains unavailable until current Manifest-v2/processor evidence and candidate-specific immutable T2/T3 owner decisions exist. No implementation, identity construction, or owner decision is authorized by this readiness audit.
