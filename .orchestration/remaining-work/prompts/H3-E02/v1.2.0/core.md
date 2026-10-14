# H3-E02 Frozen Core h3-e02-core-v1.2.0 — human authority evidence successor

**Status: DESIGN/REVIEW PROPOSAL ONLY. NOT ACCEPTED, NOT LAUNCHABLE, AND NOT IMPLEMENTATION AUTHORIZATION.** This core requires fresh independent architecture/security review of these exact bytes, subsequent owner review, and a separate controller admission before any authority-related source implementation. It does not select or authorize a production identity provider, production authentication, credentials, keys, activation, Atlas adoption, operational READY, Gate promotion, media access, or export.

## Immutable history and source lineage

This is a new version. Preserve E02 v1.0.1, v1.1.0, and v1.1.1 and all their source candidates, decisions, review records, and exact bytes unchanged. Reviews and test results for those versions do not transfer to this core. Do not infer that historical `principal_kind=human` or `principal_ref` values satisfy this contract.

The known H3-E02 authority-evidence finding is documented in the successor design `docs/superpowers/specs/2026-10-14-h3-e02-human-authority-evidence-successor-design.md`. The current E01 hard dependency, source-native PTS/timebase rules, ReviewBundle v2 behavior, append-only decision lineage, and prohibited scope from v1.1.1 remain applicable unless an exact reviewed v1.2.0 clause below explicitly extends them. Current dependency heads, ancestry/materialization, open Problems, and launch admission must be freshly reconciled; matching blobs or a review receipt alone do not establish readiness.

## Goal

Define a verifiable, context-bound human editorial authority-evidence boundary for append-only E02 decisions, while preserving existing bundle and lineage integrity. This task is design and contract review only.

## Normative authority-evidence contract

1. A human decision requires an opaque authority-evidence envelope verified independently by a verifier resolved from a trusted boundary. `principal_kind=human`, `principal_ref`, a caller-provided boolean, and a caller-authored successful verification result are never authority evidence.
2. The verifier interface receives the envelope and a canonical, immutable decision context. The context binds the authenticated subject and provenance; exact editorial action (`ACCEPT`, `REJECT`, or `MODIFY`); editorial scope; ReviewBundle ID and digest; source revision and digest; refinement ID and evidence digest; exact target plan revision (or explicit no-plan value only where valid); unique action nonce; and verifier policy/trust-domain version.
3. Verification requires authentic trusted provenance, subject identity, allowed editorial scope, exact context match, validity interval, replay protection, and the selected provider policy's revocation/freshness checks. Missing, malformed, unverifiable, expired, revoked, stale, replayed, improperly scoped, or mismatched evidence refuses before publication.
4. A successful verification produces an internal capability bound to every context field. Callers cannot construct or serialize a success value for acceptance by the decision writer; the writer obtains verification through the trusted verifier boundary itself.
5. Verifier injection is for deterministic tests only. Fixture/mock verifiers and fixture evidence carry a test-only trust domain and are rejected in production mode. A production decision request cannot supply its own verifier or verifier result. The trusted construction/configuration mechanism for production remains unspecified and unimplemented pending separate owner approval of a real authority provider.
6. The capability authorizes only the one scoped editorial action. It grants no owner grant, operational lease, controller admission, READY status, protected-media access, source mutation, production/export/publication/distribution permission, Gate promotion, provider access, or model authority.
7. Persist the evidence-envelope digest, verifier identity/version and trust domain, verified subject/provenance, canonical bound context, relevant validity/revocation observation metadata, and decision identity. Never persist credentials or secrets. Refusal or publication conflict writes no decision and does not modify existing records.
8. Preserve append-only records, exact-digest idempotency, no-clobber publication, race-safe single-lineage semantics, malformed-artifact fail-closed behavior, and rejection of forks, cycles, dangling supersession, cross-bundle/source/refinement links, and in-place overwrite. A later verification cannot retroactively authorize an earlier decision.
9. Preserve E01 HARD_BUILD_DEPENDENCY and exact request/refinement/source-native timebase identity. Preserve immutable ReviewBundle v1 readability and ReviewBundle v2 creation. Do not infer frame authority from nominal FPS or seconds conversion.
10. Preserve E03 v1.0.1 and its historical pins unchanged. E03 compatibility must be reconciled against a separately accepted E02 candidate; this contract does not establish E03 readiness.

## ReviewBundle and decision behavior retained

- `ReviewBundle` remains immutable `AWAITING_EDITORIAL_DECISION` evidence. It contains no decision.
- Historical v1 bundles remain readable through explicit version dispatch without rewriting or republishing their bytes as v2.
- `ACCEPT`, `REJECT`, and `MODIFY` remain distinct. `REJECT` is terminal and planless for the reviewed refinement. `MODIFY` is planless and requires a new/refined review artifact before a later `ACCEPT`. Only a context-verified `ACCEPT` can feed E03 plan assembly.
- Every decision binds the exact target plan revision. A later revision requires a new context-bound decision or explicitly permitted inherited lineage; silent retargeting is forbidden.
- Model/tool principals cannot produce editorial decisions. No automatic editorial `ACCEPT` or `PASS` is permitted.

## Compatibility and threat limits

Legacy decisions without v1.2.0 evidence remain historical records and must not be treated as newly verified authority. The independent review must define or flag unresolved read/compatibility behavior without rewriting history.

The contract addresses forged caller assertions, cross-context replay, expiry/revocation under the selected verifier policy, scope confusion, and test/production trust-domain confusion. It does not certify resistance to trusted-provider/verifier compromise, stolen valid credentials before revocation, host compromise, or whole-state rollback. Provider-specific trust bootstrap, credential lifecycle, revocation source, and residual threat analysis require separate owner review and approval.

## Required review and verification

Independent architecture/security review must bind both exact `core.md` and `core.json` identities and assess:

- whether the verifier boundary can reject caller-controlled success and keep test doubles out of production;
- identity/provenance, scope, canonical context binding, nonce/replay, expiry, and revocation/freshness completeness;
- append-only publication, race/fork/lineage interaction, refusal atomicity, and secret minimization;
- legacy compatibility, E01/E03 dependency boundaries, and separation from operational/export grants;
- rejected alternatives, provider-specific owner decisions, and unresolved limitations.

This documentary review runs no tests. Any source implementation requires owner review of the exact independently reviewed contract and a separate explicit controller admission and implementation authorization. A production provider or activation requires an additional explicit owner decision.

## Exclusive future implementation domain

Any later authorized implementation must name its own exact write grant. This proposal grants no source write paths. Preserve prior v1.1.1 path ownership and historical artifacts unchanged.

## Prohibited scope

- real-human authentication implementation or production activation;
- provider, credential, key, trust-root, or account selection/operation;
- real owner grants, operational leases, controller admission, or operational READY;
- protected/archive media, source mutation, production export/publication/distribution;
- provider/cloud requests, model downloads/inference, or Gate promotion;
- canonical-main changes, remote push, destructive Git operations;
- rewriting historical E02/E03 contracts, artifacts, candidates, or acceptance records.

## Current disposition

`DESIGN_REVIEW_PENDING`. This proposal does not close `H3-E02-CORE-001`, accept an implementation candidate, update the Atlas, authorize E03 work, or establish any operational capability.
