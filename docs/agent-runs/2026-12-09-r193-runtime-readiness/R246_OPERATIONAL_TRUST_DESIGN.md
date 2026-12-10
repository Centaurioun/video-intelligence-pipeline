# R246 — Narrow Operational Trust Design

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R246-OWNER-AUTHORIZED-SOURCE-PREPARATION-AND-TRUST-DESIGN`
**Disposition:** `DESIGN_PROPOSAL_READY_FOR_ARCHITECT_REVIEW / IMPLEMENTATION_NOT_AUTHORIZED / TRUST_ACTIVATION_HELD`

## 1. Scope and current evidence

The Owner selected R245 Option B: one independently governed, pinned local trust configuration. This document designs only that boundary and the minimum future implementation dependencies. It does not reopen R240, generate or enroll keys, activate trust, issue a release, modify source code, or authorize Stage 2.

R240/R234 already define closed signed BUILD/release contracts, operational proof objects, status revalidation and one-shot reservation semantics. Their test trust remains permanently nonqualifying. In the current `pilot_authority.py`, `_trust_is_test_only()` classifies every caller-supplied `PilotTrustSnapshot` as test-only. `verify_actual_pilot_operational_authority()` also refuses because authenticated post-run output evidence is absent. These are separate boundaries: trusted pre-run issuance cannot prove output that does not yet exist.

The repository contains an ECDSA P-256/SHA-256 verification adapter and a separately deployed macOS helper identity boundary. The helper's actual deployment, issuer enrollment, independent provenance, operational status service and secure key custody are `NOT_OBSERVED`; repository support is not evidence that any of them is available or active.

## 2. Design goals and non-goals

### Goals

- Trust one independently governed operational issuer for one narrowly scoped VIP07 pilot configuration.
- Load the anchor only from one fixed, protected local configuration; reject caller-provided anchors, paths, environment overrides and trust registries.
- Keep source-rights authority separate from operational run authority.
- Bind issuer identity, signature algorithm, key fingerprint, validity, status sequence and scope to closed signed proofs.
- Fail closed on absent, substituted, stale, expired, revoked, rolled-back or inconsistent trust/status state.
- Keep test fixtures and all proofs they produce nonqualifying for operational admission.
- Authenticate post-run output evidence separately from the pre-run release and from assertions made by the execution process.

### Non-goals

No general PKI, CA hierarchy, issuer registry, online provider, cloud service, broad trust-management product, production admission, multi-run token, trust activation or actual model execution is proposed.

## 3. Approaches considered

| Approach | Assessment |
|---|---|
| Reuse an existing independently governed signer | Rejected for this configuration because no qualifying signer/provenance/status integration has been evidenced. Reconsider only if one is independently demonstrated without expanding scope. |
| One narrowly pinned local trust configuration | **Recommended.** It matches the Owner's choice and R240's closed proof boundary. One configuration names one issuer, one scope, one role policy and fixed local verifier inputs. Independent approval and issuer custody remain prerequisites; a local file alone is not a trust root. |
| General-purpose PKI/registry or caller-owned snapshot | Rejected. It adds broad lifecycle machinery and does not solve source rights. Caller-supplied `PilotTrustSnapshot` remains test-only and may not be relabeled. |

The recommendation is a single configuration containing one authority identity and explicit proof roles, rather than a general trust database. The existing ECDSA P-256/SHA-256 contract should be reused if its approved verifier implementation and deployment identity are verified; do not introduce a second signature format. This is a future implementation recommendation, not proof that the native helper is currently installed or qualified.

## 4. Authority roles and evidence

| Role | Permitted claim | Evidence boundary |
|---|---|---|
| Project Owner / rights authority | Permission to process the exact named sources for named local actions | Owner attestation and any source-specific rights records remain distinct. R246 records the Owner's attestation; no third-party rights instrument was inspected or independently verified. |
| Independent operational issuer | Approval of one exact Stage 2 BUILD release and its scope, validity, ceilings and attempt | Issuer identity, authority, public-key provenance, fingerprint, custody and revocation authority must be approved out of band before activation. |
| Trusted pre-run verifier | Accept or refuse the issuer proof against the pinned local configuration and current status | Fixed verifier entrypoint; no caller-selected trust store, path, anchor or status callback. The same validation runs at R234's required boundaries. |
| Supervised execution process | Execute only within verified release and one-shot reservation; record attributable observations | Process claims are evidence inputs, not independent proof of their own integrity or output. No host attestation is currently established. |
| Post-run evidence verifier | Recompute and authenticate output commitments against release/workload and observed artifacts | Verify artifacts independently, then issue a separate post-run proof; a pre-run release cannot attest future output. |

Rights approval does not grant operational execution. Operational issuance does not establish source rights. A key fingerprint proves key identity only after its provenance and approver are independently established; signature validity alone proves neither source rights nor issuer authority.

## 5. Minimal local trust configuration

The proposed configuration is one versioned, closed, read-only local object outside the repository checkout. Its eventual location is fixed by the supervised application and is not caller-selectable. It contains only:

- schema/version and a single pilot configuration identifier;
- one issuer ID, exact `ECDSA_P256_SHA256` algorithm, public key and the repository's existing domain-separated SHA-256 fingerprint;
- the independent provenance/approval reference and trust effective/expiry times;
- permitted proof roles and the exact project/task scope;
- signed-status schema, issuer sequence and freshness policy;
- revocation and replacement semantics; and
- an independently verified configuration digest.

Before any installation or activation, an independent approver must verify the issuer identity, fingerprint and custody out of band, and approve that exact configuration digest. The approval must be durably evidenced without placing private rights records or credentials in Git or a conversation. The issuer retains all private signing material. Codex neither generates, receives nor stores private keys.

The production verifier obtains the configuration through one fixed trusted entrypoint. It rejects alternate paths, command-line values, environment overrides, symlinks, writable or owner-mismatched configuration, unexpected fields, unsupported algorithms, duplicate identities, test issuer classifications, and configuration digests that differ from the independently approved commitment. A configuration file or repository signature without the out-of-band provenance record is insufficient.

This one-configuration design does not claim resistance to a malicious host administrator who can replace both the application and its local state. The trusted host/deployment boundary must be stated and verified before activation; if it cannot be established, remain fail-closed.

## 6. Issuer status, validity and rollback behavior

Every signed operational status snapshot is bound to the exact issuer fingerprint, trust-configuration digest, release/attempt identity and status epoch. It carries a monotonically increasing issuer sequence, signed `issued_at` and `expires_at`, and explicit revocation state. Recommended defaults for later review are: status age at each validation must not exceed five minutes; a status must not be future-dated by more than sixty seconds; and a signed status validity window must not exceed fifteen minutes. These are proposed technical limits, not an issued authorization.

The verifier performs the existing R234 revalidation at scope entry, loader-delegated validation and immediately before one-shot reservation consumption. At each boundary it requires the exact issuer/fingerprint/configuration, fresh signed status, current time within release and status validity, unrevoked state, unchanged binding/scope digests and a status sequence no lower than the persisted high-water mark. Reservation consumption is atomic and is never refunded. Missing or unavailable status, expired/future status, sequence rollback, malformed or inconsistent claims, changed config, revocation, or status-provenance mismatch refuses before the affected operation.

The high-water mark and consumed reservation must be held in the protected durable state used by the supervised process; a missing/reset state is not initialized from an older snapshot. The existing one-shot execution record is useful replay evidence but is not by itself protection against a privileged user restoring the entire local filesystem. If a protected monotonic state facility cannot be verified on the selected host, the implementation must report that limit and remain inactive. Offline signed snapshots bound stale knowledge only through their expiry; they cannot prove a revocation that occurred after issuance. Any future activation must either accept that explicit bounded residual under a named threat model or require a fresh independently authenticated status challenge. No network/provider transfer is authorized by this design.

## 7. Operational and test proof classification

Operational classification is derived from the verifier's configured issuer/provenance and exact proof type, never from a caller-supplied `test_only` field or Boolean. The caller-supplied R240 trust snapshot path stays test-only forever. Test-only proofs can exercise fake constructors and synthetic artifacts only; they cannot mint an operational wrapper, satisfy an actual-pilot release, or enter actual admission.

An operational pre-run proof must bind the exact Stage 1 source/workload manifest, rights authorization references, source/application commit and tree, approved operational source digests, model/runtime/processor identity, fixed command/configuration, BUILD, one attempt/reservation/evidence namespace, six positive resource ceilings, validity and current issuer status. `max_model_loads` remains exactly one. The other five ceilings are set only after Stage 1 measurement and a separately reviewed workload. No R223 synthetic or R227 provisional ceiling becomes operational by reuse.

## 8. Post-run output evidence boundary

The current refusal in `verify_actual_pilot_operational_authority()` is correct until genuine post-run proof exists. The minimum future path is:

1. Before execution, validate owner rights, the exact source/workload, issuer configuration/status, one-run release and six ceilings.
2. During execution, persist the consumed reservation, process/runtime identity, command/configuration identity, source-window order, resource observations, terminal status and attributable failure evidence. Preserve partial evidence; never infer successful output from process exit alone.
3. After execution, a separate verifier reopens and rehashes the produced index and evidence; recomputes R240's distinct output-identity projection (`observed_index_representation_sha256`, `observed_inventory_coverage_sha256`, and domain-separated `execution_output_evidence_sha256`); checks source/workload/release/reservation/attempt identity and expected window/vector/receipt commitments; and rejects missing, extra, altered or contradictory output.
4. Only after that review may the independent evidence authority sign a distinct, domain-separated post-run output attestation binding the release digest, consumed reservation, exact output digest, verification result and status time. The actual-pilot reader then verifies both the pre-run release and post-run attestation. It does not promote the result to ordinary or production admission.

A process-authored digest or pre-run signature alone is not a post-run attestation. If the verifier cannot independently inspect and reconcile the produced evidence, actual-pilot admission remains unavailable. Stage 2 execution and any output-admission implementation remain separately held pending subsequent technical and Owner authorization.

## 9. Minimum future implementation and verification

Only after the Architect approves this design and issues an implementation grant:

- add the fixed-path, closed operational configuration loader and independent provenance/configuration-digest check;
- connect the exact verified native signature verifier without caller-selected trust, and replace the unconditional test-only classifier only for the exact operational proof type;
- add signed status/revocation epoch parsing, freshness, anti-rollback state and fail-closed availability behavior;
- preserve R234 loader signature, one-shot reservation ordering and existing R240 scope/output digest domains;
- add a distinct post-run output proof, independent artifact reconciler and actual-pilot reader requirement; and
- add adversarial tests for caller-anchor substitution, forged/unknown issuer, fingerprint/config changes, test/operational confusion, invalid signature/domain, stale/future/revoked/unavailable/rolled-back status, reservation replay, source/workload/ceiling mismatch, altered/missing/extra output, and proof/release substitution.

Verification must show refusal before model construction and before reservation consumption where required, no operational classification from test trust, no actual admission without a verified post-run proof, and no behavior change to ordinary/synthetic routes. Passing software tests would not prove issuer provenance, host integrity, source rights, physical resource enforcement or real retrieval quality.

## 10. Six-cycle refinement ledger

| Cycle | Challenge | Refinement and disposition |
|---|---|---|
| 1 — Current evidence and frozen boundary | Could the R240 composition or repository signature itself establish operational trust? | No. R240 is accepted model-free composition; every supplied snapshot is test-only and output authority refuses without post-run proof. Keep both gaps distinct and do not reopen R240. |
| 2 — Authority separation | Could the Owner's source rights attestation also authorize an operational run, or could the issuer infer rights from a valid signature? | No. Keep source-rights authority, independent operational issuer, verifier, execution process and post-run evidence verifier as separate roles and claims. |
| 3 — Configuration alternatives | Should the project build general PKI, accept an arbitrary trust argument, or pin one local configuration? | Reject PKI/registry and caller-owned trust. Select one closed local configuration with one issuer identity and fixed verifier input; require independent out-of-band provenance and approval before activation. |
| 4 — Status and outage adversarial pass | Does a valid signature prove current status, and can a local file prevent all rollback? | No. Require signed short-lived status, increasing issuer sequence, persisted high-water state, repeated checks and fail-closed outage behavior. Explicitly retain the privileged-local-rollback and offline-revocation limitations; do not claim full host anti-rollback. |
| 5 — Proof lifecycle and output | Can the pre-run release or execution process authenticate the output that will exist later? | No. Preserve separate pre-run authorization, during-run attributable evidence and post-run independent digest reconciliation plus a distinct signed output attestation. |
| 6 — Minimum-change and authority review | What may be built now, and what would convert the proposal into operational trust? | Nothing beyond this design is authorized. Future code requires Architect implementation scope; key generation/config activation and the actual Stage 2 run remain separately authorized operations. No actual trust root, source rights instrument, host anti-rollback primitive or operational issuer is currently established. |

## 11. Open technical prerequisites and decision boundary

Engineering work after a future implementation grant includes fixed-path verifier wiring, production proof classification, signed status parsing and rollback-state behavior, and post-run evidence reconciliation/attestation. It must reuse the R234/R240 contracts and cannot repair absent real-world authority by creating test infrastructure.

Before activation, evidence is still required for: the independent issuer and its exact delegated authority; provenance and approval of the issuer fingerprint/configuration digest; issuer private-key custody and revocation responsibility; freshness/status source and the selected offline revocation risk or fresh-challenge alternative; the trusted host/deployment boundary and anti-rollback state; exact permitted sources and the future one-source Stage 2 selection; a frozen query/source crosswalk and workload; and separately approved Stage 2 release/ceilings.

Current state remains `NOT_OBSERVED` for issuer provenance/custody/status service, trust anchor approval, protected monotonic state, third-party source-rights records, source-specific semantic relevance, human judgments, Stage 2 authority and actual-pilot output. No key, trust configuration, status snapshot, release or output attestation was created or activated.
