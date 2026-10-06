# B05 Identity and Processor-Binding Authority Reconciliation

**Task:** `B-AUX-B05-IDENTITY-RECONCILIATION-DESIGN-20261006-G01`  
**Status:** `DONE — DESIGN PROPOSAL; OWNER DECISION REQUIRED`  
**Authority:** design reconciliation only; no contract adoption, implementation, or candidate admission  
**Candidate 224:** no identity was computed, checked, or admitted

## Decision summary

The approved T1 admission contract requires one equal `candidate_identity_sha256` across the four independent gate results and exact-purpose owner disposition, but the reviewed authorities do not settle its construction. The amended v1 draft is a proposal, not adopted authority. The processor-binding Gen3 certificate demonstrates evidence coverage for the already-approved T1 `PROCESSOR_BINDING` gate; it does not define an approved closed/versioned `processor_binding_digest` formula.

The fresh B-AUX task requirement calls for binding the exact trust-root and license-disposition record digests and exact purpose. This conflicts with the amended draft's explicit exclusions of purpose, trust/license outcomes, and owner decisions. No cited approved T1 or trust/license authority establishes those record digests as candidate-identity inputs. Moreover, the trust-root and license records are candidate-identity- and purpose-bound: hashing their final record bytes into the identity that they themselves carry creates a dependency cycle. Treat this as a material owner/design choice. Keep both alternatives **PROPOSED** until disposition; do not silently amend the draft or T1.

Preferred reconciliation for owner consideration: keep `candidate_identity_sha256` an immutable artifact/semantic/processor identity, with exact purpose and the content digests of the immutable trust-root and license-disposition records bound by a separate versioned admission-evidence/aggregate record. Each record and gate result must independently name and agree on the candidate identity and exact purpose. This keeps outcome and policy-evidence revisions from renaming the artifact while still making the exact evidence bytes auditable. It is a proposal, not authority. If the owner instead requires these values inside candidate identity, define a non-circular predecessor record/projection and its versioned digest rules before any implementation.

## Evidence and authority boundary

The comparison uses these exact sources (commit:path identifies the evidence):

| Source | Finding used here |
|---|---|
| Task packet `87776e4c: .orchestration/area-control/B-AUX/ledger/tasks/B-AUX-B05-IDENTITY-RECONCILIATION-DESIGN-20261006-G01.json` | Requires this reconciliation, including the fresh trust-root/license-record-digest and purpose requirement; limits writes to this memo and its terminal receipt; prohibits candidate-224 identity computation and implementation. |
| Adopted B-AUX coordination `d489ac16: .orchestration/area-control/B-AUX/receipts/area-terminal-disposition-t4r-20261006.json` and `.../ledger/gates/F4R-20261006.json` | F4R is verified for repaired Manifest-v2 T4R candidate `5545fc1c…`, tree `20dbdccd…`, with independent review approval and exact verification pass. T5 remains `LOCKED_PENDING_IDENTITY_AND_SEPARATE_AUTHORIZATION`; dispatch is unauthorized. |
| Approved T1 candidate-admission authority `3f1ef28d: docs/agent-runs/run-20261005-h3-b05-model-benchmark-protocol/candidate-admission.json`; benchmark spec `3f1ef28d: docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md` §§3.1–3.2 | Requires a common candidate hash and exact purpose across the four gates and owner disposition; defines `space_id` over nine semantic fields. Neither source defines the composite candidate hash formula. |
| Approved bounded trust/license decision `e94e1125: docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md`; plan `e94e1125: docs/superpowers/plans/2026-10-05-h3-b05-source-trust-license-implementation-plan.md` | Trust root and license disposition are immutable, candidate-specific, purpose-scoped records. Four gates remain independent. T4 is one serial verifier/TDD node; no T4 split authority. The decision is not a final trust or license disposition for candidate 224. |
| Processor Gen3 certification `e58dc66c: docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen3/receipt.json`; reconciliation `1cd4f3cd: docs/agent-runs/run-20261005-h3-b05-processor-binding-identity-reconciliation/reconciliation.md` | Supports T1 processor gate evidence (`STILL_VERIFIED`). Reconciliation expressly states no approved versioned closed digest payload/formula exists and no `processor_binding_digest` was computed. |
| Candidate identity draft `ec45a8e5: docs/agent-runs/run-20261005-h3-b05-candidate-identity-v1-amended-draft/amended-contract-draft.md`; schema proposal at same commit | Defines a proposed closed payload, semantic cross-check, serialization, and purpose/trust/license exclusions. It is marked draft and requires approval; it cannot override the fresh packet requirement or approved T1. |
| Prior identity gap proposal `3fb7f883: docs/agent-runs/run-20261005-h3-b05-candidate-identity-contract-resolution/architecture-gap-proposal.md` | Finds no approved composite-hash construction. Its purpose-in-hash proposal is expressly non-authoritative and conflicts with the amended draft; neither resolves the fresh trust/license-record-digest requirement. |
| T4 readiness `1a377e03: docs/agent-runs/run-20261005-h3-b05-trust-license-t4-post-integration-readiness/receipt.json` | T4 plan reconciliation is required; T4 split is not permitted; candidate identity is unapproved and processor-binding contract is a blocker. Four gate statuses and exact identity/purpose agreement remain normative. |
| Manifest T5 impact preflight `b7e08d26: docs/agent-runs/run-20261005-h3-b05-manifest-v2-t5-identity-impact-preflight/receipt.json`; reviewed Manifest-v2 plan `734d85b9: docs/superpowers/plans/2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md` | T5 identity fields are conditional on an approved identity contract; preflight recommends a Task-5-only plan amendment after owner approval. It does not authorize T5 work. |

The receipts and draft proposals are evidence of status and prior recommendations; they do not independently grant project authority. The B-AUX F4R is a Manifest-v2 publication-integrity result. It does not establish candidate identity, processor-binding formula, trust, license, or candidate admission.

## Reconciliation of the named problems

### 1. Composite candidate identity construction

**Settled:** T1 requires exact hash equality across four independent gate results and the exact-purpose owner disposition. The semantic `space_id` recipe and Manifest-v2 component digest projections exist as separate contracts.

**Unsettled:** No approved source specifies the composite identity domain/version, exact closed field set, canonical byte encoding, null/missing/duplicate rules, or digest algorithm. The amended candidate-identity v1 payload and NUL-prefixed SHA-256 recipe are still a proposal. Its explicit exclusions cannot satisfy the new task requirement without a versioned amendment or a separately defined evidence-binding record.

**Disposition:** Preserve the draft as a proposed artifact identity only. Do not compute a hash. Owner/design approval must choose whether purpose and trust/license record digests belong in identity or in a separate immutable admission-evidence binding, then issue compatible versioned amendments to T1 and dependent interfaces.

### 2. Processor/runtime omission and `processor_binding_digest`

`processor_digest` is the existing processor-asset projection; `image_preprocessing_digest` covers the existing preprocessing config projection. The proposed separate processor binding covers behavior-affecting processor/tokenizer identity, invocation/defaults, preprocessing implementation, and relevant runtime/library identity not established by those two digests.

Gen3's evidence may close T1's named processor gate, and the reconciliation says not to retroactively reopen that gate solely because a future candidate-identity field is absent. However, Gen3 is evidence, not contract authority. The evidence does not establish an approved closed/versioned `processor_binding_digest` payload or formula. The old draft's `EXTERNAL_REQUIRED_DEPENDENCY` remains accurately unresolved.

**Disposition:** Require an owner-approved versioned processor-binding contract before any identity uses this field. Resolve component closure, exact field types and absence rules, canonical serialization/domain separation, implementation digest coverage, runtime/library version policy, evidence provenance, and validation. Do not infer the formula from Gen3 or reuse `processor_digest` as a substitute.

### 3. Multi-weight semantic projection

The amended v1 proposal requires non-null `raw_weights_content_sha256` because existing `space_id` semantics use one `weights_sha256`. Manifest-v2 can describe other-than-one runtime weight with a null raw-weight projection and a weight-set digest, but that does not define a multi-weight semantic-space identity.

**Disposition:** For the proposed v1 boundary, fail closed if the semantic raw-weight digest is null; do not substitute `weight_set_manifest_digest`. Supporting multi-weight candidates requires an explicit versioned semantic-space and candidate-identity contract change, with new cross-checks and vectors. Keep the multi-weight problem open pending that choice.

### 4. Cross-record identity, purpose, and evidence-digest checks

The approved gate rule remains four independent statuses: `PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, and `LICENSE_USE`. No gate may imply another. All four results, trust-root, license disposition, exact-purpose owner disposition, and aggregate must refer to the same frozen candidate identity and exact purpose.

The fresh task additionally requires exact trust-root and license-disposition record digests. Their byte-level digest scope, record version/canonicalization, consumption point, and placement relative to candidate identity are not settled by the approved sources. Because trust and license records carry candidate identity and purpose, using final record digests as inputs to that same identity is circular. A record may safely carry an identity digest and purpose; an aggregate/evidence-binding record may then bind that finalized record's exact digest, provided an approved contract makes the ordering explicit.

**Disposition:** Require each verifier to cross-check identity and exact purpose independently. Propose that the aggregate evidence record consume exact trust-root and license record digests, while those records bind back to identity/purpose; keep that placement PROPOSED. Do not weaken the new digest-binding requirement by treating a path or record ID as a substitute for content digest.

### 5. T4/T5 plan dependency reconciliation

There are two distinct T4/T5 usages in the source set:

- **Manifest-v2 B-AUX T4R/F4R:** repaired T4R publication implementation is independently reviewed and exactly verified. This closes only its defined Manifest-v2 publication-integrity scope. B-AUX T5 remains locked until identity is settled and separate authorization is issued.
- **Trust/license admission T4/T5:** the approved trust/license plan defines a single serial T4 verifier/TDD owner; no T4A/T4B split is authorized. The readiness audit says its dependencies need plan reconciliation once processor binding and candidate identity are approved. The prior Manifest-v2 T5 preflight recommends a Task-5-only plan amendment after identity approval; that is not execution authorization.

The four independent gates must remain independent and retain their own states. Identity construction and approved record binding are upstream contract dependencies for any actual admission aggregate. Synthetic verifier cases may exercise equality rules only within separately authorized scope; they do not authorize candidate-224 hashing or admission. Do not mutate either plan from this task.

## Rejected alternatives and reconsideration triggers

| Alternative | Disposition | Reconsider if |
|---|---|---|
| Treat `space_id` as candidate identity | Rejected: it covers only the semantic projection, not the closed release/processor/evidence binding. | An approved contract explicitly redefines the identity boundary and all consumers together. |
| Treat `full_release_manifest_digest` as candidate identity | Rejected: it is a manifest digest, not the missing versioned composite identity or trust/license-purpose binding. | T1 is amended to designate it as identity with explicit domain, purpose, and consumer semantics. |
| Put final trust-root/license record digests into identity while those records embed that identity | Rejected as circular. | Owner chooses a non-circular predecessor/projection with exact versioned rules. |
| Hash gate results or mutable trust/license outcomes into artifact identity | Rejected: results/dispositions depend on identity and can change without artifact bytes changing. | A versioned architecture intentionally defines a new admission-bundle identity distinct from artifact identity. |
| Substitute weight-set digest for semantic `weights_sha256` | Rejected: it does not supply the missing multi-weight semantic projection. | Semantic-space contract gains an approved multi-weight definition. |
| Infer processor binding from Gen3 or alias `processor_digest` | Rejected: certification evidence is not closed contract authority, and the projections cover different things. | An approved contract proves the existing projection has exactly the needed closure. |
| Split trust/license T4 or dispatch Manifest-v2 T5 under this design packet | Rejected: no such plan/task authorization is present. | Owner approves the relevant versioned plan amendment and a new bounded task packet. |

Reopen this reconciliation if an approved composite identity or processor-binding contract is found; owner chooses purpose/digest placement; trust/license record schemas change their back-reference rules; Manifest-v2 or semantic-space projection changes; multiple runtime weights need support; or current T1/T4/T5 plans receive explicit amendments.

## Owner decision boundary

Implementation planning remains blocked until the owner/design authority decides:

1. Whether exact purpose is a candidate-identity input or a separate required cross-record/admission-binding field.
2. Whether exact trust-root and license-disposition content digests belong in a distinct immutable aggregate/evidence binding (recommended here) or in identity through an explicitly non-circular record projection; specify canonical bytes, digest algorithm/domain, schema version, and dependency order.
3. Whether to approve the amended candidate-identity v1 payload or provide a different exact closed payload, including whether `space_id`, full-manifest digest, transformation digest, and purpose are identity members or cross-check-only.
4. Whether multi-weight identity is intentionally unsupported in v1, and the versioned semantic rule required for any future support.
5. The exact closed/versioned processor-binding payload, implementation/runtime closure, absence/null rules, and digest formula.
6. The corresponding T1/schema changes and single-node trust/license T4 dependency reconciliation; the conditional Task-5-only plan impact; and fresh separate authorization before any implementation or T5 dispatch.

Until those decisions and amendments are approved, the four gates remain independent, T4/T5 execution remains unauthorized where identity-dependent, and candidate 224 remains uncomputed and not admitted.
