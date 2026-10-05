# H3-B05 Public Model Source Trust and License Evidence Design

**Task:** `H3-B05-PUBLIC-MODEL-SOURCE-TRUST-AND-LICENSE-EVIDENCE-DESIGN`
**Design status:** `B05_SOURCE_TRUST_LICENSE_DESIGN_READY`
**Evidence base:** `46261c365a024cfe487cf64df3f0345f142f4710`
**Scope:** admission evidence for an immutable public model used in a local synthetic benchmark only.

## 1. Purpose and boundary

Define what source-trust and license/use evidence should be reviewed before a public immutable-revision model may be admitted to a local synthetic benchmark. This document is an evidence and policy design. It does not admit the SigLIP case study or any other model, authorize acquisition, model loading, execution, benchmarking, production deployment, redistribution, protected release, or changes to the frozen benchmark protocol.

The current status remains `B05_224_BENCHMARK_CANDIDATE_NOT_ADMITTED`, with `SOURCE_TRUST_UNRESOLVED` and `LICENSE_USE_UNRESOLVED`. Existing benchmark rules keep any missing or conflicting trust/license evidence fail-closed (`docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md`, §3.1). This design recommends a more explicit sufficiency test for those evidence fields; it does not retroactively satisfy that test.

This project records evidence and owner disposition. It does not provide legal advice. When license or use terms are ambiguous, the record must show the ambiguity and the owner disposition; the design does not convert that disposition into a legal opinion.

## 2. Existing source-trust rule and identified gap

The frozen rule asks for publisher, canonical source repository, immutable revision, provenance reference/digest, and byte chain-of-custody. It expressly says hashes establish byte integrity rather than publisher identity or authorization. It does not state that a cryptographic publisher signature is required. The admission manifest similarly allows a separately verified authority source bound by a digest, while explicitly saying the digest does not authenticate authority and introduces no signing/key/issuer mechanism (`docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json`, `selection_authority` description).

The present blockers therefore arise from the absence of an adopted evidence standard, not from an explicit signed-release requirement. However, requiring proof of publisher authorship without naming a channel or accepting platform-mediated evidence can function as an unattainable signature gate in practice. That is a design ambiguity. Whether a named platform supports publisher signatures, verified identities, revision semantics, and durable revision-bound metadata remains candidate/platform-specific external evidence; no current platform-wide guarantee is asserted here.

### 2.1 Recommended evidence model

Adopt **B as the ordinary public-platform evidence channel**, strengthened with **D as the owner-recorded trust root** for each admitted candidate. Treat **C as a desirable independent corroboration and an escalation path**, not a universal hard prerequisite. Retain **A as the highest-assurance option when verifiable signatures are available or required by a higher-risk policy**, not as the minimum for a local synthetic benchmark.

For B, the candidate record must bind: canonical platform host and repository identity; the full immutable revision; TLS-fetched revision-bound metadata and tree/manifest; each acquired file's exact relative path, size and SHA-256; the acquisition endpoint/method and timestamp; and a retained receipt linking those values to the bytes actually received. Independent re-hashing later verifies byte continuity against that receipt. An owner trust-root record must name the accepted platform/repository/revision and the intended local synthetic benchmark scope, state the accepted account/platform compromise assumptions, identify evidence references/digests, and include decision owner, date, review/expiry, and revocation state.

The trust root does not make the publisher identity cryptographically proven. It records an explicit, bounded project decision to rely on a named platform channel and its observed metadata for a named revision and purpose. A signature, if available, should be verified and recorded as an additional evidence channel; it must not be inferred from a hash, namespace badge, or model-card badge.

### 2.2 Threat and assurance summary

The complete A–D comparison is in `docs/agent-runs/run-20261005-h3-b05-source-trust-license-design/trust-alternatives.json`. The core properties are:

| Alternative | Security guarantee | Main limitation | Replay/substitution | Platform and account assumptions | Offline reproducibility / availability |
|---|---|---|---|---|---|
| A. Signed publisher release | A valid signature binds a key to signed release bytes/metadata, subject to key-to-publisher binding and verifier correctness. | Does not prove legal rights, benign contents, current authority, or that the signing key was not compromised. | Low when signature covers the exact revision and closed file manifest; higher if signatures cover mutable tags or incomplete manifests. | Still trusts key discovery/binding; platform may be compromised separately. Publisher signing-key compromise defeats attribution. | Strong after signature, key, signed manifest, verifier and bytes are retained; practical availability varies and is not established universally here. |
| B. Official platform identity + immutable revision + TLS metadata + byte hashes + receipt | Records which platform endpoint returned revision-bound metadata and exact bytes at acquisition, and later detects byte changes. | TLS authenticates a connection to the platform endpoint, not publisher intent; hashes prove equality, not who authored or authorized bytes. | Low for accidental/malicious post-acquisition substitution if closed file list and hashes are checked; initial endpoint, revision, and response can still be malicious or compromised. | Trusts platform identity/TLS/metadata and relevant platform controls; publisher account compromise can introduce attacker content under the expected namespace. | High if receipt, metadata, hashes, bytes, and verification procedure are retained; historically feasible in the 224 record, but not a universal current-ecosystem claim. |
| C. Independent publisher-controlled corroboration + immutable platform revision + hashes | Adds a second publisher-controlled channel that corroborates identity/revision or release digest. | Corroboration may be stale, incomplete, independently compromised, or not bind exact bytes; still not a legal-use grant. | Lower if the corroborating channel binds the same exact revision and digest; does not protect against compromise of both channels or an incorrect publisher source. | Trusts platform plus the independent publisher channel; publisher-account compromise on one surface may be caught only if the second is genuinely independent. | Good if corroboration and bytes are retained; feasibility is publisher-specific and no universal requirement/availability is inferred. |
| D. Explicit owner trust root | Makes the project's trust choice, scope, risk acceptance, and revocation authority auditable and bounded. | Not cryptographic authentication; does not make false evidence true or clear legal rights. | Depends on the evidence it pins; revision and digest binding limit later substitution. Reusing the record outside scope is invalid. | Owner knowingly accepts named platform/account assumptions; compromise evidence must trigger revocation/review. | Very high when decision, receipt, source metadata and bytes are retained; availability depends on owner decision. |

No alternative proves all of publisher identity, byte integrity, authorization, benignness, and legal permission. B + D is the recommended minimum for the stated low-risk, local-only benchmark purpose, conditional on owner approval and complete evidence. Add C where a truly independent publisher-controlled source exists. Do not lower the gate to hash-only or namespace-only evidence.

## 3. License and use evidence by scope

The evidence register separates six layers because their coverage can differ: model artifact license; repository/model-card metadata; upstream implementation/code; tokenizer assets; training-data provenance/terms; runtime dependencies. The machine-readable matrix is `docs/agent-runs/run-20261005-h3-b05-source-trust-license-design/license-scope-matrix.json`.

### 3.1 Local synthetic benchmark execution only

Before execution, record the exact artifact/revision and any license text or use terms applicable to those bytes; capture repository/model-card declarations as metadata with source and revision/date, not as conclusive clearance. Record whether the license/terms appear to permit local execution and retain the applicable text/digests. Identify tokenizer assets and whether their governing terms are the model repository terms or separate. Inventory exact runtime components and their applicable licenses for use of the selected software.

Upstream implementation/code licensing is required only for code actually copied, installed, or executed as part of the path; a separately licensed implementation is not automatically inherited by the model weights. Training-data provenance/terms must be recorded to the extent existing authoritative material states them and labeled `NOT_OBSERVED` when absent. Full training-data rights/provenance are not an automatic blocker for local benchmark execution under this design. They become a blocker only if an applicable term or known restriction forbids the proposed use, or if governing policy/owner explicitly requires that evidence. An explicit owner disposition may record residual uncertainty, subject to known restrictions and existing policy.

Local use still requires attention to any terms that explicitly constrain research, evaluation, non-commercial/commercial use, geographic use, or model outputs. The matrix asks for evidence and scope-specific disposition; it does not decide legal interpretation.

### 3.2 Production deployment

Requires a fresh disposition for the actual deployment scope, audience, geography, access pattern, and commercial status. Review artifact and repository terms, tokenizer and implementation/code licenses, runtime dependency license obligations, and any disclosed use/output restrictions. Revisit training-data provenance/terms and known rights or acceptable-use restrictions because the use is broader and persistent. Preserve notices, attribution, source-offer, or other applicable obligations. Local-benchmark disposition does not carry forward as production clearance.

### 3.3 Redistribution and commercial distribution

Requires a separate review of every redistributed component: model weights, tokenizer/config assets, copied implementation code, packaged dependencies, and any included corpus/assets. Determine whether redistribution, sublicensing, commercial use, attribution/notice, source disclosure, or downstream restrictions apply to each. Training-data provenance is not itself a substitute for an artifact license, but known data terms, rights disputes, or model terms that restrict redistribution/use must be surfaced. A permissive code license does not clear weights; a model-card identifier does not prove that every repository file is covered.

Neither production deployment nor redistribution may inherit the local benchmark trust root or license disposition. They require new owner-scoped decisions and any legally required review outside this evidence-design task.

## 4. 224 case study (evidence only)

The case study record is `docs/agent-runs/run-20261005-h3-b05-source-trust-license-design/224-case-study.json`. Existing evidence identifies `google/siglip-base-patch16-224` at revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; the retained historical local model-card digest is `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3`; the separately retained Big Vision license text digest is `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`.

The historic acquisition receipt records official Hugging Face REST model metadata (`sha`) and revision-bound tree/file endpoints, per-file local hashes, and a receipt linking those values. Its record supports that the acquisition channel was used in 2026-09; it does not prove publisher cryptographic signing, current bytes, platform-wide guarantees, or current B05 authority. The model card reports Apache-2.0, and retained Google Big Vision Apache-2.0 text is present as a separate evidence item. Existing dossier status remains `LICENSE_AUDIT_CONDITIONAL`; runtime dependency licenses, training-data terms, and acceptable-use terms are unresolved. These historical artifacts are evidence inputs only, not a new admission decision. This task performs no new acquisition, re-hash of model bytes, loading, or execution.

## 5. Bounded trust root and revocation

An owner trust-root record should contain: exact platform host; canonical namespace/repository; exact immutable revision; closed source metadata/manifest digest; acquisition receipt digest; file-manifest digest; intended purpose `LOCAL_SYNTHETIC_BENCHMARK`; allowed action `LOCAL_EXECUTION_ONLY`; explicit excluded scopes; owner decision identity/time; platform and publisher-account assumptions; evidence links; validity/review date; and current status.

Revocation or hold triggers include credible platform compromise, publisher-account/key compromise or ownership transfer, revision/metadata/byte mismatch, an invalid or withdrawn signature, source takedown/ownership dispute, a material license/use notice, malware/security findings, or evidence that the receipt is incomplete or misbound. A trigger moves the affected trust root to `REVOKED` or `REVIEW_REQUIRED`; new admissions/execution stop, derived candidate records are marked impacted, and already retained bytes/receipts are preserved for audit. Revocation is scoped to the named trust root; it does not silently delete or rewrite artifacts and does not assert a conclusion about other revisions.

The owner must approve this trust model before policy/core changes. The record is design guidance until incorporated through a separately authorized policy change.

## 6. Required external evidence

No external lookup is needed to compare the four abstract alternatives or to document existing 224 evidence. External claims about current platform signature support, revision immutability/retention semantics, account verification, or publisher corroboration are deliberately not asserted. `docs/agent-runs/run-20261005-h3-b05-source-trust-license-design/required-external-evidence.json` lists evidence needed only when a future candidate/platform relies on those properties. Gather it at the candidate's separately authorized review; do not perform provider/model-network calls under this task.

## 7. Owner decision and next action

**Owner decision required:** approve, reject, or amend the recommended B + D minimum for local synthetic benchmark admission; decide whether C is a required criterion for a named platform/repository/revision; and approve the proposed license-scope classes. This design supplies no admission override and does not authorize changes to current policy/core.

**Next action:** owner design approval before policy/core changes. Until such approval and a separately authorized candidate-specific admission review, preserve `B05_224_BENCHMARK_CANDIDATE_NOT_ADMITTED`, `SOURCE_TRUST_UNRESOLVED`, and `LICENSE_USE_UNRESOLVED`.
