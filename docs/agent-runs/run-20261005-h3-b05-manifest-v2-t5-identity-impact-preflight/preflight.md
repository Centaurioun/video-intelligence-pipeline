# H3-B05 Manifest v2 Task 5 Identity Impact Preflight

**Task:** `H3-B05-MANIFEST-V2-T5-IDENTITY-IMPACT-PREFLIGHT-DURABILITY`
**Type:** `DOCUMENTATION_RECOVERY_ONLY`
**Status:** `REMOTE_DURABLE_PREFLIGHT`
**Authorized plan:** `734d85b9bbb7e975af231240488907135fbd2856`
**Identity review:** `APPROVE_WITH_AMENDMENTS` (recommendation only)
**Amended identity draft:** `NOT_APPROVED`
**Processor-binding contract:** not yet approved.

## Scope and result

This record corrects the prior preflight's overbroad interpretation of `NO HASH COMPUTATION`. Ordinary Git object hashing, file SHA-256 integrity checks, workspace-verifier hashing, and secret-scan hashing are allowed. The prohibited operation is constructing or accepting a real `candidate_identity_sha256` under an unapproved candidate-identity contract. No such candidate identity value was constructed or accepted in this task.

This is documentation recovery only. No product or test files, Manifest-v2 plan, T4 implementation, T5 implementation, or candidate identity contract were changed.

## CURRENT_TASK5_FIELD_MAP

The classifications below describe current Task 5 evidence responsibilities. Candidate-identity additions remain conditional on the required approvals.

| Task 5 field or evidence | Classification | Handling |
|---|---|---|
| Manifest `schema_version` | `UNCHANGED` | Preserve the Manifest-v2 schema version in Task 5 evidence. A candidate identity schema version is a separate field. |
| `raw_weights_content_sha256` | `UNCHANGED` | Preserve and independently cross-check against the validated manifest and existing semantic-space projection. A null raw digest remains inadmissible for the reviewed one-file identity direction; multi-weight semantic identity requires separate authority. |
| `weight_set_manifest_digest` | `UNCHANGED` | Preserve as its own scoped digest; do not substitute it for the raw weight digest or `space_id`. |
| `processor_digest` | `UNCHANGED` | Preserve and validate as the processor-asset digest. It does not establish complete processor/runtime invocation binding. |
| `image_preprocessing_digest` | `UNCHANGED` | Preserve and validate as the preprocessing-configuration digest. It does not establish implementation or invocation identity. |
| Source digest (`source_file_set_digest`) | `UNCHANGED` | Preserve as the source file-set digest. |
| Release digest (`release_file_set_digest`) | `UNCHANGED` | Preserve as the release file-set digest. |
| Role digest (`role_assignment_digest`) | `UNCHANGED` | Preserve as the role-assignment digest. |
| Admission `status` | `UNCHANGED` | Preserve the result/status as evidence outside candidate identity. Integrity alone does not establish admission. |
| `full_release_manifest_digest` | `CROSS_CHECK_ONLY` | Retain and verify under Manifest v2; do not treat it as candidate identity. |
| `space_id` | `CROSS_CHECK_ONLY` | Retain, recompute from the governed semantic fields, and compare exactly. Do not relabel it as candidate identity. |
| Transformation-manifest digest (`source_release_transformation_manifest_sha256`) | `CROSS_CHECK_ONLY` | Retain and validate under Manifest-v2 rules, including the null-if-identical predicate; exclude it from candidate identity. |
| Verifier/tool identity | `CROSS_CHECK_ONLY` | Retain as verification provenance, separate from model candidate identity. |
| Selection, license, and acquisition evidence | `CROSS_CHECK_ONLY` | Retain and evaluate independently for the exact purpose; do not hash authority/outcome evidence into candidate identity. |
| `candidate_identity_schema_version` | `CONDITIONAL_NEW_T5_FIELD` | Add only after owner approval of an exact, versioned identity contract and the required Task 5 plan amendment. Do not populate now. |
| `candidate_identity_sha256` | `CONDITIONAL_NEW_T5_FIELD` | Add and accept only after those approvals and all required inputs/evidence exist. No value was constructed or accepted here. |

`processor_binding_digest` is a **conditional additional prerequisite**, not a currently approved Task 5 field. If the amended identity direction is approved, its treatment and source evidence must be specified in the Task 5-only plan amendment and the separately approved processor-binding contract. It must remain distinct from `processor_digest`.

## IDENTITY_FIELD_SEPARATION

The review recommendation treats candidate identity as a versioned binding of immutable artifact, semantic, and complete processor/runtime inputs. That recommendation is not an adopted contract. The exact closed payload and serialization remain unapproved, so this preflight neither defines nor computes them.

Keep these records separate:

- Candidate identity fields, if later approved, describe candidate inputs. The proposed direction excludes purpose, `space_id`, the full Manifest-v2 digest, the transformation-manifest digest, verifier identity, authority/provenance, publication/network metadata, evidence references/timestamps, and gate/status outcomes.
- Exact purpose remains a mandatory adjacent cross-record equality check on gate results and owner disposition; trust, license/use, selection, and acquisition are evaluated independently.
- Manifest-v2 and its scoped digests remain validated in their own evidence. `space_id` is recomputed and compared, never reused as the candidate hash.
- Candidate-identity schema version and digest are distinct from the Manifest-v2 schema version and every existing digest. No field is relabeled or overloaded.

These are the independent review's recommendations for future approval, not current authority to construct or accept a candidate identity.

## PROCESSOR_BINDING_DEPENDENCY

The independent review identifies `processor_binding_digest` as required by its proposed amendment because asset/configuration digests alone do not bind processor, image-processor, and tokenizer implementation/revision, exact invocation arguments, preprocessing implementation/code identity, candidate-affecting settings, and runtime/library identity. The owner-approved contract must explicitly decide whether runtime/library versions belong in this binding or in another separately mandatory frozen-runtime binding.

Before any future candidate identity can be finalized or admitted, a separately approved, closed, versioned processor-binding contract must define the exact projection, field types/null rules, canonical serialization, digest domain/version, evidence source, and runtime-version boundary. Complete candidate-specific evidence must then satisfy that contract. A non-null digest-shaped string alone is insufficient. This preflight does not compute or specify the digest.

## T4_BLOCKED_BY_IDENTITY_CONTRACT

**No.** The approved Manifest-v2 plan assigns Task 4 to integrity verification, staging, re-verification, fresh-generation publication, and the bounded offline CLI. T4 does not construct or accept candidate identity or aggregate admission. Candidate identity is a Task 5/admission concern, so the unapproved identity contract does not itself block T4.

T4 still has its independent readiness dependency: the preceding T3/F3 candidate must be exact, remotely durable, and independently `VERIFIED_PASS` before T4 implementation/execution. The prior T4 preflight reported `REPORTED_NOT_VERIFIED`; this identity preflight does not change or upgrade that evidence. T4 must check the exact current F3 state and its other execution predicates separately.

## T5_PLAN_IMPACT

The current pinned Task 5 plan requires a versioned admission evidence object but does not include `candidate_identity_schema_version`, `candidate_identity_sha256`, or the conditional processor-binding prerequisite, nor define their exact binding boundary. `APPROVE_WITH_AMENDMENTS` is a review recommendation, and the amended draft remains `NOT_APPROVED`.

Any future adoption therefore requires a **Task-5-only implementation-plan amendment**, unless fresh authority evidence proves that an already-approved exact contract supersedes this finding. The amendment must bind the approved identity contract and processor-binding dependency, define the two conditional T5 fields and tests, and preserve existing independent Manifest-v2, purpose, selection, license, acquisition, and status checks. It need not reopen Tasks 1–4 or the full Manifest-v2 design. No plan amendment is made here.

## RECOMMENDED_PLAN_ACTION

Keep the current Manifest-v2 plan unchanged and keep candidate identity `NOT_APPROVED`. Do not start identity-dependent Task 5 implementation or emit either conditional identity field. First obtain owner approval of an exact versioned candidate-identity contract and a separate complete processor-binding contract. Then amend only Task 5 and its dependent execution packet, unless newly verified authority already supplies those approvals. Preserve T4's independent path, subject to its exact F3 `VERIFIED_PASS` gate.

## PROBLEMS

- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED` — no exact approved versioned candidate-identity contract.
- `P-H3-B05-CANDIDATE-IDENTITY-PROCESSOR-RUNTIME-OMISSION` — proposed identity direction requires complete processor/runtime binding, whose contract and evidence are not yet approved/complete.
- `P-H3-B05-CANDIDATE-IDENTITY-MULTIWEIGHT-SEMANTIC-PROJECTION` — null raw-weight digest cannot support the existing semantic identity; multi-weight admission needs separate approved projection.
- `P-T4-DEPENDENCY-F3-UNVERIFIED` — separate T4 readiness dependency; prior T4 evidence says `REPORTED_NOT_VERIFIED`.

## PUSH_STATUS

The prior `NOT_PUSHED` decision was caused solely by treating the earlier no-hash wording as prohibiting ordinary integrity/verifier hashing. The clarified boundary permits the requested Git, file-integrity, workspace-verifier, and secret-scan hashes. This recovery contains only the two authorized documentation artifacts; verifier and secret-scan outcomes are recorded in `receipt.json`. No force push is permitted or used.

## NEXT_ACTION

Keep candidate identity and `processor_binding_digest` unapproved/unproduced pending owner-approved versioned contracts. T4 may proceed independently only after exact repaired F3 is remotely durable and independently `VERIFIED_PASS`, with its own execution lane and predicates satisfied. If identity approval is later granted, amend only Task 5 and its dependent packet before T5 identity work.
