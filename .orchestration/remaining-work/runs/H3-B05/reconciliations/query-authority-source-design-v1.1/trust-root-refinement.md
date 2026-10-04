# H3-B05 Query Authority Source Design v1.1: Trust-Root Refinement

**Task:** `H3-B05-QUERY-AUTHORITY-SOURCE-DESIGN-V1.1-TRUST-ROOT-REFINEMENT`  
**Date:** 2026-10-04  
**Status:** `DESIGN_V1_1_AWAITING_OWNER_APPROVAL`  
**Base branch:** `codex/h3-b05-query-policy-scope-reconciliation-20261004`  
**Base HEAD:** `af4cf383fa5db650477abead2fcc4b6abc5c0b7e`  
**Prior proposal:** `../query-authority-source-design-v1/authority-source-design-proposal.md` (`h3-b05-query-authority-source-design-v1.0.0`)  
**Governing core:** `h3-b05-core-v1.0.2`  
**Current real query-local behavior:** Fail closed with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`.

## 1. Purpose and boundary

This note resolves one flaw in Family A before the owner decides whether to approve it: Git can give an authorization record and a revocation entry immutable identities, but Git object identity does not say that either object is the latest owner/controller state. An old valid commit remains valid content. A revocation bit in an immutable authorization record cannot change, and a revocation overlay from an old commit can be replayed along with that record.

This is a design refinement only. It does not approve Family A, amend `h3-b05-core-v1.0.2`, resolve `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED`, change the Atlas, create a revocation ledger or keys, implement an adapter, or enable real query-local. The existing fail-closed result remains authoritative.

## 2. Threat models and caller control

### T1 — ordinary caller, trusted invocation held outside caller control

The caller controls query-local arguments and ordinary files it can write, including arbitrary JSON files, copied authorization records, caller-selected paths, environment variables, and files in its working checkout. It may replay or alter those inputs.

By definition for T1, the caller cannot select or alter the controller-selected launch pack, the controller's current snapshot, the checked-out candidate identity used by the trusted invocation, or the trusted orchestration invocation itself. This is an explicit environmental assumption, not a property supplied by Git. T1 does not claim protection against compromise of the trusted controller, its protected state, its invocation channel, or its host security boundary.

The runtime must therefore ignore caller-supplied selectors and digests as authority. A JSON file, environment variable, CLI flag, Git author field, branch name, or commit supplied by the query caller is not evidence that the controller selected it.

### T2 — caller can replay an older valid repository/controller snapshot

The caller may deliberately select an earlier repository checkout and replay the controller/launch state contained in that snapshot. That old state may include a valid authorization record and a matching, non-revoked overlay. The caller can choose an internally consistent older combination.

In T2 the attacker controls the Git view from which local checks would infer “current.” Unless some trusted state outside that replayable view identifies the latest authorized controller snapshot or revocation state, the runtime cannot distinguish an old valid snapshot from the current one. If controller state and all its selectors are themselves replayed with the repository, they are not an independent root.

## 3. Rollback and freshness result

**Git-only current revocation is impossible under T2.** A Git object ID proves the identity of bytes. A commit ID proves the identity of a commit and its ancestry. Neither proves that the commit is the newest owner-authorized state. A caller can check out an earlier valid commit and obtain its then-valid authorization record and then-current revocation overlay. Hashing, pinning both old objects, checking parent history, or naming the overlay a “registry” does not reveal a later revocation when the later state is absent from the selected view.

Consequently, Git-only Family A can provide integrity and stable identity, but cannot guarantee that a record has not been revoked today if the caller can roll the repository/controller state back. No combination of immutable Git blobs, commit pins, unkeyed digests, expiry fields, or a revocation vector inside the same replayable history repairs this. Short expiry only bounds exposure if a trusted, non-rollbackable clock is assumed; it does not establish current revocation status.

## 4. Minimum designs evaluated

### A1 — controller-mediated query only

**Disposition: required entry policy for the recommended T1 design.** Real query-local is reachable only through a trusted controller invocation. The controller independently selects and supplies the authorization identity and launch context. Direct user invocation of `vip-fvs query-local` for real mode is not authorized and must fail closed with the current error, `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`.

The runtime must not accept a file path, blob ID, commit ID, overlay path, environment variable, or CLI argument as proof that the controller selected it. The authentication boundary is the trusted controller invocation itself: the controller calls a private query entry point with a live launch-context capability it constructed from its selected current snapshot. If process separation is used, the context must arrive over a controller-authenticated channel; a caller-readable/replayable JSON handoff alone does not authenticate its issuer. If the runtime cannot establish that trusted invocation/channel, it fails closed.

This design is sound only within T1's explicit assumption that the caller cannot impersonate or replay the trusted orchestration invocation. A1 alone does not establish freshness after the controller has restarted or when the controller itself reads replayable state.

### A2 — current controller snapshot as trust root

**Disposition: required companion to A1 under T1; it must be outside the caller-selected Git view.** “Current” means the owner-authorized controller snapshot selected for this invocation by the live trusted controller, including its current authorization/revocation view and a controller-owned invocation/generation identity. It does not mean “the newest commit visible in whichever checkout the caller chose.”

The controller, not the query caller or candidate repository, selects the snapshot. It passes its snapshot identity and the record identity to the runtime through the authenticated invocation boundary in A1. The runtime checks that the supplied launch context is from that controller invocation and is bound to that invocation's selected snapshot and checked-out candidate. The controller must reject a launch context from a prior invocation/snapshot rather than relabel it as current. A candidate checkout's own overlay is data to compare against the controller selection; it is not the selector of currentness.

To survive a process restart under T1, the controller must reload the current owner/controller snapshot and revocation state from durable state that the ordinary query caller cannot roll back. If no such trusted current snapshot/selector is available after restart, the controller cannot assert currentness and the query must fail closed. This is a trust assumption about the controller environment, not a claim that a Git object or a proposed file format supplies anti-rollback protection. The repository evidence reviewed for this task does not establish a T2-resistant currentness mechanism.

### A3 — owner-current revocation ledger

**Disposition: reject a Git-only ledger; a ledger is useful only after its selector has an independent currentness root.** An append-only ledger, `revocations.jsonl`, or a repository “registry” in ordinary Git history has the same rollback gap. A latest sequence number stored beside the ledger also rolls back with it. Calling it owner-current does not make it current.

A ledger is eligible only if a non-rollbackable/current selector is independently established and authenticated, for example by the trusted controller state assumed in T1 or by an external monotonic trust service under T2. No such selector is established by this design task. No ledger or revocation file is created here.

### A4 — external monotonic or keyed trust

**Disposition: necessary class of solution only if T2 must be covered; outside this B05 scope.** A T2-capable design needs an anchor that the caller cannot replay with the checkout: for example, a trusted online owner/controller service that provides the current signed state, or a locally protected monotonic counter/current-state store outside the repository. A signature can authenticate who issued a snapshot, but signatures alone do not establish that the presented signed snapshot is the newest one. The verifier also needs a non-rollbackable latest-version selector (or a trusted online freshness check). A key or “latest” pointer stored only in the replayable repository is insufficient.

These choices introduce new trust provisioning, key/host protection, update and recovery procedures, possible availability/network dependencies, and a threat boundary beyond B05. They require a separately approved architecture and must not be silently invented here. No keys, signatures, or external service are created or selected by this refinement.

### A5 — short-lived authorization plus controller mediation

**Disposition: useful defense in depth under T1, not a substitute for revocation currentness.** A short validity window limits how long an authorization can be reused if the controller is unavailable, and controller mediation ensures the caller does not choose the launch context. But an unexpired authorization can still have been revoked; a valid clock and short TTL do not reveal a revocation stored only in a newer, unseen commit. Expiry also depends on a clock the threat model trusts.

To satisfy the explicit current-revocation requirement, every real query invocation still needs the controller's current revocation decision under A2. Short TTL may limit exposure during bounded controller outages only if the owner explicitly accepts revocation latency up to that TTL; that would weaken the existing “revocation checked at use time” requirement and is not recommended as the B05 interpretation.

## 5. Refined T1 design and operational answers

| Question | Refined answer |
|---|---|
| Exact trust root | The live, trusted orchestration controller invocation plus its independently selected current controller snapshot and revocation view. Git is an integrity/identity source for record and candidate bytes, not the freshness root. This trust root is an explicit T1 assumption and is not yet implementation evidence. |
| Who invokes query-local? | The trusted controller only, through its private runtime entry point and a launch-context capability selected by the controller. |
| Direct user CLI allowed? | No for real mode. Direct user CLI must fail closed with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`. Any future CLI front end must ask the trusted controller to initiate the invocation; it may not supply the authority selector itself. |
| How is the controller-selected ref authenticated? | By the trusted invocation boundary: controller-created live context passed in-process or over a controller-authenticated channel, bound to the selected snapshot, record identity, and candidate identity. A path, env var, CLI value, JSON field, or Git ref by itself is unauthenticated. If that channel cannot be verified, fail closed. |
| How are stale controller snapshots rejected? | The live controller selects its current snapshot independently of the candidate checkout and binds the invocation context to that snapshot's controller-owned identity/generation. Context from an earlier controller invocation is rejected. The controller must not derive “current” solely from the caller-selected checkout. |
| How does revocation survive restart? | The controller reloads the current revocation view from durable trusted controller state outside caller-controlled inputs and evaluates it for every query. The immutable record's `revoked=false` is not revocation authority. If durable trusted current state is unavailable after restart, fail closed. |
| What does “current” mean? | The owner/controller snapshot selected as current by the live trusted controller for this invocation, not latest-in-local-Git, latest by commit timestamp, or the newest object the caller happens to possess. |
| Is Git checkout rollback in scope? | Excluded only under T1's stated assumption that the caller cannot change controller-selected snapshot, checked-out candidate identity, or trusted invocation. Explicitly in scope under T2. |
| Can revocation be guaranteed under T2? | Not with Git-only state. It requires a separately approved non-rollbackable trust anchor outside the replayable repository/controller snapshot. |
| Failure when current trust is unavailable | Do not instantiate the model/runtime or dispatch the query. Preserve the current error `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`; do not fall back to the record's `revoked` field, an older overlay, or a direct CLI selector. |

## 6. Recommendation, rejected designs, and decision boundary

Recommend **A1 + A2 for an explicitly bounded T1 threat model**, with optional short expiry from A5 as defense in depth while retaining a current revocation check at each invocation. Direct real-mode CLI invocation remains unavailable. This recommendation does not establish that current controller infrastructure already meets the A1/A2 trust assumptions; the later implementation contract would need to verify those assumptions before enabling anything.

Do not claim T2 coverage for this design. If owner intent includes rollback-capable local callers, preserve fail-closed behavior and request a separately scoped external monotonic/keyed trust design under A4. Do not treat a Git-only A3 ledger, a signed-but-replayable manifest, or TTL-only A5 as a T2 solution.

Rejected as sufficient solutions:

- `revoked=false` in the immutable authorization record;
- a tombstone, vector, ledger, registry, or sequence number stored only in replayable Git state;
- a controller overlay selected by the caller or read from the caller-selected historical checkout;
- immutable blob/commit identity presented as proof of freshness;
- short expiration without a current revocation source;
- a signature without an independently current selector.

## 7. Contract impact and owner decision required

This refinement leaves the core unchanged and resolves only trust-root selection and freshness. Before any later implementation authorization, the owner must decide whether the supported threat model is T1 only or includes T2. Under T1, the eventual contract must specify a concrete caller-isolation/authenticated-invocation mechanism, the controller-owned current-generation selector and independently selected snapshot, how both survive restart outside caller-controlled inputs, and fail-closed behavior when either cannot be verified. If that boundary is not established, real query-local remains fail-closed; this design does not claim those mechanisms exist today. Under T2, the eventual contract must additionally name and approve a non-rollbackable trust anchor and its lifecycle; a Git-only solution must not be approved as satisfying current revocation.

Any successor implementation contract must retain all applicable `h3-b05-core-v1.0.2` requirements, including exact authority-record identity; `QUERY_LOCAL` operation, query, index/generation, semantic-space/model, candidate, and policy/scope bindings; source-revision membership where exposed; output boundaries; pre-runtime checks; runtime-derived semantic-space comparison; and refusal of all six specified replay/substitution dimensions. This refinement does not implement or waive those requirements.

Until that owner decision and any separately required authority are made:

- `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED` remains open;
- `h3-b05-core-v1.0.2` remains the governing frozen core;
- real query-local continues returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`;
- no product, test, Atlas, provider, model, or media behavior changes.

## 8. Independent review evidence

The independent reviewer is assigned to check this note against the exact base and the threat-model requirements, including whether the T2 impossibility claim follows when all state is replayable. Review disposition and findings are recorded separately in `trust-root-review-evidence.json`. Review is not owner approval of Family A.
