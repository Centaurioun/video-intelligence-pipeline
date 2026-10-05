# H3 E02 / C01 / C02 Shared-Contract Transition Design — B-Minimal+

**Status:** APPROVED ARCHITECTURAL DIRECTION — WRITTEN SPEC AWAITING OWNER REVIEW  
**Date:** 2026-10-05  
**Repository:** Centaurioun/video-intelligence-pipeline  
**Design branch:** design/h3-e02-c01-c02-b-minimal-plus-20261005  
**Pre-transition recovery branch:** snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005  
**Exact pre-transition controller commit:** 7c598e82a3713290613456c9cbf411b0114ef96a  
**Exact pre-transition controller tree:** b486ea879e082391db511edefe479626567b9b1f

This document records the approved architectural direction for resolving the H3-E02 shared-contract transition that affects H3-C01 and H3-C02.

It is intentionally not an implementation plan.

Under the project Superpowers process, this written specification must be reviewed and approved by the owner before writing-plans may be invoked. No implementation, registry mutation, controller cutover, Gate promotion, or canonical-main integration is authorized by this document.

---

## 1. Why this document exists

H3-E02 produced behaviorally meaningful changes to shared Gate-3 / VIP FVS code, including src/vip_fvs/real_source_service.py.

The attempted E02 candidate was strongly tested, but controller adoption was correctly stopped because the existing E02 Frozen Core did not authorize the shared real-source-service transition.

At the same time, current VERIFIED H3-C01 and H3-C02 generations both consume the historical real-source-service contract fingerprint.

Changing the registry without reconciling those consumers would therefore make the controller internally inconsistent.

This document records:

1. the exact problem;
2. the evidence that led to the decision;
3. the external independent reviews;
4. the six-cycle iterative refinement;
5. rejected alternatives;
6. the approved B-Minimal+ architecture;
7. the recovery point that preserves the pre-transition state;
8. the remaining design gates that must be resolved before implementation planning.

---

## 2. Authority and scope

Repository evidence is authoritative over conversational recollection.

The design is anchored to:

    integration/h3-a06-verified-adoption-a07-ready-20261005
    7c598e82a3713290613456c9cbf411b0114ef96a

Any later implementation planning must first verify whether that controller remains the intended transition base or whether a newer authoritative controller has superseded it.

The owner has separately declared newly created migration / post-completion documentation out of scope for current execution.

Therefore post-completion migration documents:

- do not alter this design;
- do not alter the current DAG;
- do not create contract deltas;
- do not create dependencies;
- do not supersede current Frozen Cores;
- must not be used as authority for this transition.

---

## 3. Exact pre-transition facts

At controller commit 7c598e82a3713290613456c9cbf411b0114ef96a:

### H3-C01

State:

    VERIFIED

Candidate:

    c52b1b8089b2f903cab08ceb673913bab736d5d0

Tree:

    fe0e97ca12ad5855b595affd177afb2c8aa9b40e

Consumed contract:

    vip_fvs_real_source_service
    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

The exact C01 candidate contains src/vip_fvs/real_source_service.py with Git blob:

    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

This is a critical fact discovered during the independent review. The transition blast radius is C01 plus C02, not C02 alone.

### H3-C02

State:

    VERIFIED

Candidate:

    44a7d4d931d5219efc781f8da54fab850ba8bcc1

Tree:

    5206b1f5c326596a02ec2295202db374f8d42ce5

Frozen Core:

    h3-c02-core-v1.0.2

Consumed contract:

    vip_fvs_real_source_service
    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

### H3-C03

State:

    DIRTY_BY_CONTRACT_DELTA

Candidate:

    null

C03 does not directly list vip_fvs_real_source_service in its consumed-contract table, but it hard-depends on C02 and currently has src/vip_fvs/real_source_service.py in its write domain.

### H3-E02

State:

    READY

Candidate in controller:

    null

Historical attempted candidate:

    68e43c3c4e833f3ec4b8cf40a5445c3bdef61b6e

Tree:

    cac6717d105f0c803ba1af4cce367b144ced5ca2

Relevant exact blobs in that candidate:

    vip_fvs_real_source_service
    0649d75ef004bf164407d3e69b4b3fe0334f118d

    vip_fvs_review_bundle
    0e0f802385e8393caf63c92e9b4629cefb2bc258

    vip_fvs_human_decision
    ecc7c76ff8153f75c85e7e328a4bd22c38fea18d

Candidate-focused verification reported 142 focused tests passing, but the state was correctly recorded as adoption blocked rather than controller-level VERIFIED.

### H3-E03

State:

    DIRTY_BY_CONTRACT_DELTA

Candidate:

    null

E03 consumes the historical ReviewBundle and HumanDecision fingerprints and must remain fail-closed until separately reconciled.

### Contract registry

Current real-source service:

    fingerprint:
    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

    source:
    src/vip_fvs/real_source_service.py@main

Current ReviewBundle:

    fingerprint:
    7224d355e885f7bcedaf82b095e9b3c51f44657d

    source:
    src/vip_fvs/review_bundle.py@main

Current HumanDecision:

    fingerprint:
    91a442e74b8109aaa195a422c7b7e1d46039f5c7

    source:
    src/vip_fvs/human_decision.py@main

The mutable @main provenance is not acceptable for newly transitioned GIT_BLOB entries.

---

## 4. Root problem

The problem is not simply that E02 failed an adoption check.

There are three coupled authority problems.

### 4.1 Producer authority

The historical E02 Frozen Core does not:

- consume vip_fvs_real_source_service;
- list src/vip_fvs/real_source_service.py in its write domain;
- authorize E02 as producer of that shared contract.

The historical candidate therefore cannot be retrospectively relabelled as an authorized producer.

### 4.2 Current-consumer validity

Both C01 and C02 are current VERIFIED consumers of:

    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

If the current registry advances to:

    0649d75ef004bf164407d3e69b4b3fe0334f118d

while C01 or C02 remains current VERIFIED on the old fingerprint, the controller would be false-green.

### 4.3 Publication semantics

Even a coherent future tree is not authoritative merely because:

- it exists locally;
- it is committed;
- its objects are pushed;
- a proposal branch is pushed.

The project must distinguish a durable proposal from the authoritative controller generation.

That requires an explicit authoritative controller ref / pointer and stale-base / compare-and-swap publication semantics before implementation planning may complete.

---

## 5. Why the real-source-service delta is treated as meaningful

An earlier alternative attempted to preserve the historical service blob and move validation elsewhere.

That alternative was not demonstrated safe.

The E02 candidate changes pre-publication behavior in two material ways:

1. it independently reruns Gate-3 binding eligibility against the authoritative refinement record instead of trusting only a transport-level boolean;
2. it requires the measured timebase numerator to be exactly one before publication.

ReviewBundle v2 can reject a non-unit numerator later, but that later refusal does not prove that the historical service cannot already have written a refinement artifact.

Therefore this design does not assume that restoring the old service blob is behaviorally equivalent.

---

## 6. Evidence considered

### 6.1 Earlier internal design

Durable design branch:

    design/h3-e02-c02-real-source-service-transition-20261005

Design commit:

    eca7050158b68492b8b93415c2c8f4847cb9a55a

That design concluded that governed contract advancement was the strongest available family of solutions, but it focused on C02 and did not yet close the controller-publication semantics.

### 6.2 Independent architecture analysis

External analysis file identity:

    Independent architecture solution.md
    SHA256 ac3cbf653037ea7c32c9bbfc654cee02e20745ad74724ea3a4259d3fae823a57

Major contribution:

- independently discovered that C01 is also a current VERIFIED consumer of the old real-source-service fingerprint;
- recommended explicit E02 producer authority;
- recommended successor consumers and atomic authority publication;
- rejected generic historical-consumer compatibility;
- required immutable candidate provenance.

### 6.3 Adversarial critique of B-Atomic

External critique file identity:

    Critique of the proposed solution.md
    SHA256 0a5bbb720216b2baa518b854e05459aff47c04fc8614f77c4780ebddeacbcf81

Major contributions:

- accepted the direction but rejected the original B-Atomic as underspecified;
- required whole-root staging rather than Atlas-only / registry-only staging;
- required all changed E02 GIT_BLOB sources to be pinned to the exact successor candidate;
- identified candidate SHA-to-tree verification as a hardening need;
- required verifier-generation pinning;
- distinguished Git content atomicity from controller authority atomicity;
- required an explicit authoritative ref and CAS publication rule;
- proposed Invalidate-and-Advance as the simpler design when uninterrupted C02 VERIFIED status is not required.

---

## 7. Six-cycle iterative refinement

The final decision was produced through six sequential refinement cycles.

### Cycle 1 — Fact and authority audit

The first correction was material:

    C01 is also VERIFIED against the old service contract.

Therefore any C02-only cutover is incomplete.

Other facts confirmed:

- historical E02 authority is insufficient;
- service delta is behaviorally meaningful;
- C03 and E03 are already dirty;
- all three changed E02 GIT_BLOB entries currently use mutable @main provenance.

Result:

    The transition must address producer authority, C01, C02 and controller publication together.

### Cycle 2 — Alternative pressure test

The smaller no-contract-delta approach was reconsidered.

It failed because equivalence at the pre-write boundary is not demonstrated.

Historical-consumer compatibility waivers were rejected because the registry represents exact GIT_BLOB identity, not an abstract semantic-version interface.

Generic transition-ledger generalization was rejected as unnecessary infrastructure.

Result:

    Governed forward-only advancement remains necessary.

### Cycle 3 — Bootstrap simplification

The original B-Atomic idea assumed both successor consumers should be VERIFIED before cutover.

The critique showed that this is only necessary if uninterrupted VERIFIED consumer availability is a real requirement.

No current repository requirement establishes such a need.

A simpler safe transition therefore exists:

    advance the producer and registry atomically;
    mark current consumers dirty;
    rebuild/reverify consumers afterward under ordinary new-registry semantics.

Result:

    Prefer Invalidate-and-Advance over zero-gap B-Atomic+.

### Cycle 4 — Atomicity, crash and concurrency

A Git commit gives multi-file content atomicity.

It does not by itself give authority atomicity.

The final design therefore requires:

- one complete non-authoritative controller candidate tree;
- exact whole-root verification;
- one authoritative controller ref / pointer;
- expected-old-SHA stale-base check;
- exclusive controller writer;
- compare-and-swap / lease-like update semantics.

If publication fails before the authority ref moves, the old controller remains authoritative.

Result:

    No partial registry / Atlas / node-state publication is authoritative.

### Cycle 5 — Downstream and historical evidence

Historical generations remain immutable.

After cutover:

- historical C01 VERIFIED evidence remains historical;
- historical C02 VERIFIED evidence remains historical;
- E02 attempted candidate remains strong blocked-adoption evidence;
- C01 current state becomes DIRTY_BY_CONTRACT_DELTA until successor qualification;
- C02 current state becomes DIRTY_BY_CONTRACT_DELTA until successor qualification;
- C03 remains dirty;
- E03 remains dirty.

Task15 impact is not inferred without evidence.

Result:

    The transition is forward-only and does not rewrite prior truth.

### Cycle 6 — Hostile review and simplification

The design was attacked for unnecessary mechanisms.

Explicitly removed:

- separate staged-registry subsystem;
- generic transition ledger;
- historical-consumer waiver;
- contract split;
- retroactive E02 ratification;
- zero-gap consumer qualification requirement.

Explicitly retained:

- E02 successor Frozen Core;
- immutable candidate source pins;
- whole-controller candidate staging;
- consumer invalidation;
- post-cutover C01 then C02 successor qualification;
- controller ref CAS;
- candidate-tree and verifier-generation hardening.

Result:

    B-Minimal+ is the narrowest design found that preserves the project's evidence and authority invariants.

---

## 8. Approved architecture: B-Minimal+ / Governed Invalidate-and-Advance

The approved sequence is:

    CURRENT AUTHORITY

    C01 = VERIFIED on old service
    C02 = VERIFIED on old service
    E02 = READY
    registry = old fingerprints

                |
                v

    E02-vNext Frozen Core

                |
                v

    E02-vNext candidate
    exact verification

                |
                v

    NON-AUTHORITATIVE CONTROLLER CANDIDATE C*

    registry:
      service       = 0649... @ exact E02 successor SHA
      review_bundle = 0e0f... @ exact E02 successor SHA
      human_decision= ecc7... @ exact E02 successor SHA

    Atlas:
      E02 = VERIFIED successor
      C01 = DIRTY_BY_CONTRACT_DELTA
      C02 = DIRTY_BY_CONTRACT_DELTA
      C03 = DIRTY_BY_CONTRACT_DELTA
      E03 = DIRTY_BY_CONTRACT_DELTA

                |
                v

    WHOLE-ROOT VERIFICATION

                |
                v

    AUTHORITATIVE CONTROLLER REF CAS

                |
                v

    C01-vNext Frozen Core
    C01-vNext candidate
    exact reverification

                |
                v

    C02-vNext Frozen Core
    C02-vNext candidate
    exact reverification

                |
                +------> C03 dependency reconciliation
                |
                +------> E03 dependency / contract reconciliation

---

## 9. E02 successor authority requirements

Historical H3-E02 v1.0.1 must remain unchanged.

A new E02 Frozen Core generation is required.

A documentary addendum alone is insufficient unless a repository-governed machine authority mechanism for that addendum already exists and is independently proven applicable.

The successor must explicitly bind, at minimum:

### Historical inputs

    vip_fvs_real_source_service
    f90ec1430a83e125f42e88d8a76e7c9d4910fb0f

    vip_fvs_review_bundle
    7224d355e885f7bcedaf82b095e9b3c51f44657d

    vip_fvs_human_decision
    91a442e74b8109aaa195a422c7b7e1d46039f5c7

plus the unchanged required E02 inputs.

### Intended outputs

    vip_fvs_real_source_service
    0649d75ef004bf164407d3e69b4b3fe0334f118d

    vip_fvs_review_bundle
    0e0f802385e8393caf63c92e9b4629cefb2bc258

    vip_fvs_human_decision
    ecc7c76ff8153f75c85e7e328a4bd22c38fea18d

### Write authority

The successor must explicitly own every path needed for the transition, including:

    src/vip_fvs/real_source_service.py

This ownership is forward-only.

It must not be applied retroactively to the historical E02 core or candidate.

---

## 10. New E02 candidate generation

The successor must produce a genuinely new candidate generation.

The relevant product blobs may prove byte-identical to the strongly tested historical candidate.

However, the historical candidate must not simply be relabelled.

The new generation must have real new authority-bound material, including:

- successor Frozen Core identity;
- successor overlay / launch binding;
- exact consumed-contract snapshot;
- exact produced-contract intent;
- run/evidence identity;
- exact candidate commit and tree.

A meaningless empty commit created only to mint a new SHA is not acceptable.

---

## 11. Registry transition requirements

All changed E02-produced GIT_BLOB entries touched by this transition must leave the transition with immutable candidate provenance.

Required pattern:

    src/vip_fvs/real_source_service.py@<E02_SUCCESSOR_SHA>
    src/vip_fvs/review_bundle.py@<E02_SUCCESSOR_SHA>
    src/vip_fvs/human_decision.py@<E02_SUCCESSOR_SHA>

The transition must not retain @main for these entries.

This is a ratchet rule for entries touched by this transition.

It is not authorization for a repository-wide migration of unrelated legacy @main entries.

No generic registry history database is introduced.

Historical contract facts remain in immutable cores, candidates, receipts and reconciliation records.

---

## 12. Whole-root transition staging

There is no separate proposed-registry subsystem.

The staging object is one complete non-authoritative Git controller candidate commit.

Its exact repository tree must contain all mutually dependent future authority surfaces required for verification.

Verification must be bound to that exact root.

Forbidden mixed-root pattern:

    proposed Atlas from controller candidate C*
    plus
    registry loaded from old controller root

Whole-root staging requires:

    verification root HEAD == proposed controller candidate SHA

and all authority files used by the verifier must come from that same root unless an exact external immutable source is explicitly part of the governing contract.

---

## 13. Cutover state

The B-Minimal+ cutover intentionally invalidates current consumer authority.

The cutover controller candidate must not claim historical C01 or C02 remains current VERIFIED under the new service contract.

Instead:

    H3-C01 = DIRTY_BY_CONTRACT_DELTA
    H3-C02 = DIRTY_BY_CONTRACT_DELTA

Their historical candidate generations and verification refs remain preserved as historical evidence.

H3-C03 remains dirty.

H3-E03 remains dirty.

This temporary loss of current VERIFIED C01/C02 availability is an accepted design consequence because no present operational requirement for zero-gap consumer validity has been established.

If such a requirement later becomes real before implementation, this design must be reconsidered and B-Atomic+ becomes the preferred alternative.

---

## 14. Post-cutover C01 successor

After the new registry is authoritative, C01 receives a new Frozen Core generation that consumes the new service fingerprint.

It then receives:

- a new candidate generation;
- exact service-blob equality certification;
- focused regression;
- exact-candidate verification.

Historical C01 remains historical evidence.

The new C01 candidate becomes current only after exact verification and governed controller adoption.

---

## 15. Post-cutover C02 successor

C02 follows C01.

Its successor must bind:

- exact new C01 dependency;
- new service fingerprint;
- unchanged other required contracts unless independently changed.

It requires:

- new Frozen Core;
- new candidate generation;
- exact reverification.

An overlay alone cannot rewrite Frozen Core consumed-contract authority.

Historical C02 candidate 44a7d4d... remains historical evidence and must never be described as verified against 0649d75e....

---

## 16. C03 and E03 after cutover

### C03

C03 already has candidate null and DIRTY_BY_CONTRACT_DELTA.

It does not directly consume vip_fvs_real_source_service, but it hard-depends on C02.

Therefore C03 remains dirty until the exact new C02 successor exists and its dependency/materialization state is reconciled.

C03's broad write ownership of src/vip_fvs/real_source_service.py must be reviewed before C03 execution.

This design does not itself remove that path; the ownership question belongs to the later C03 reconciliation unless an earlier governing spec establishes the answer.

### E03

E03 remains DIRTY_BY_CONTRACT_DELTA.

After E02 cutover, it requires fresh binding to:

- exact E01 generation;
- exact E02 successor;
- new ReviewBundle fingerprint;
- new HumanDecision fingerprint;
- any other already-existing E03 contract deltas.

Registry movement does not make E03 READY.

---

## 17. Verifier hardening required before cutover

Two hardening items are mandatory transition prerequisites.

### 17.1 Candidate SHA-to-tree binding

For every candidate generation used in transition certification:

    git rev-parse <candidate_sha>^{tree}

must equal:

    candidate_generation.tree

Syntactic presence of a tree hash is not sufficient.

This hardening must not create a compatibility exception.

It only strengthens evidence integrity.

### 17.2 Verifier-generation binding

Transition evidence must record the exact Git blob / generation of every verifier script whose result is relied upon.

Running an unspecified or moving latest verifier is insufficient because verifier behavior can itself drift between controller generations.

---

## 18. Authoritative controller pointer and CAS gate

This is the principal unresolved architecture prerequisite.

Before implementation planning can be approved, repository evidence must establish one of the following:

1. an existing exact Git ref already serves as the authoritative Remaining-Work controller pointer; or
2. a narrowly scoped new authoritative controller pointer / adoption contract must be designed and owner-approved.

The cutover event must be equivalent to:

    expected_old_controller_sha
        ->
    verified_new_controller_candidate_sha

under:

- one exclusive controller writer;
- fetch-before-adopt;
- stale-base rejection;
- compare-and-swap / expected-SHA semantics;
- non-destructive Git behavior.

If the expected old SHA no longer matches:

    STALE_NOT_ADOPTED

The correct response is reconciliation and re-verification, not blind retry.

A proposal branch push is not adoption.

A locally created commit is not adoption.

Git object upload is not adoption.

---

## 19. Crash and recovery semantics

### Before authority ref movement

Any failure leaves the old controller authoritative.

Examples:

- E02 successor candidate fails;
- verification fails;
- controller candidate fails validation;
- local commit exists but push fails;
- proposal branch push succeeds but authority ref is unchanged;
- CAS loses a race.

No rollback of Git history is required.

### After successful authority ref movement

The new exact controller generation is authoritative.

If a defect is later found, publish a new forward corrective generation.

Do not:

- hard reset;
- rewrite historical cores;
- rewrite historical receipts;
- force-push away the adopted state.

---

## 20. Pre-transition recovery point

The immutable recovery branch is:

    snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005

It points exactly to:

    7c598e82a3713290613456c9cbf411b0114ef96a

Tree:

    b486ea879e082391db511edefe479626567b9b1f

This branch is a named recovery anchor.

It must not be advanced as part of the transition.

Before the authoritative cutover, returning to the pre-transition architecture means creating new work from this exact snapshot or its exact commit.

It does not authorize destructive reset of existing branches.

After an authoritative cutover, this snapshot remains historical evidence only; recovery from an adopted defect must be forward-corrective rather than history-rewriting.

---

## 21. Rejected alternatives

### Restore historical service blob and move checks elsewhere

Status:

    NOT_DEMONSTRATED

Reconsider only if an existing pre-write boundary can reproduce all E02 no-partial-publication and Gate-3 eligibility semantics.

### B-Atomic+ zero-gap consumer validity

Status:

    SAFE BUT NOT CURRENTLY JUSTIFIED

Use if a real operational requirement appears that C01/C02 must remain continuously VERIFIED during the cutover.

It requires pre-cutover successor qualification and is more complex.

### Generalized historical-consumer transition ledger

Status:

    REJECTED

It would weaken exact-generation semantics and add infrastructure without demonstrated need.

### Generalize the persistent-index transition ledger

Status:

    REJECTED FOR THIS TRANSITION

That ledger solves a different ordered-producer problem.

### Split vip_fvs_real_source_service

Status:

    DEFERRED

Reconsider only if repeated independent changes continue to force unrelated C/E consumers through expensive reverification.

### Dedicated service producer authority

Status:

    FALLBACK ONLY

Reconsider if the owner later decides that E02 must never own the real-source-service transition.

### Registry-first transition

Status:

    REJECTED

No authoritative generation may expose new registry values while stale consumers remain claimed VERIFIED.

### Mutable @main provenance for touched entries

Status:

    REJECTED

All changed E02-produced GIT_BLOB entries must be candidate-pinned.

---

## 22. Explicit non-goals

This design does not authorize:

- implementation;
- writing-plans yet;
- canonical-main merge;
- Gate promotion;
- production deployment;
- protected archive execution;
- model download;
- provider calls;
- source-media edits;
- generic contract-version infrastructure;
- migration/post-completion work.

---

## 23. Preconditions for writing-plans

Before writing-plans begins, the owner must review and approve this written specification.

The planning phase must also resolve, from current repository evidence:

1. the exact authoritative controller ref / pointer;
2. the exact CAS / expected-SHA publication operation;
3. the exact verifier hardening ownership and sequencing;
4. the exact E02 successor core version and write domain;
5. the exact order in which current in-flight unrelated work is reconciled around the transition base.

If any of these cannot be resolved without a new architectural choice, planning must stop and return to brainstorming.

---

## 24. Reconsideration triggers

Reopen this design if any of the following becomes true before implementation:

- uninterrupted C01/C02 VERIFIED availability becomes an actual requirement;
- repository evidence shows an existing authority pointer that materially changes the cutover model;
- E02 is forbidden from owning the shared service path;
- another VERIFIED current consumer of the old service fingerprint is discovered;
- a newer controller generation materially changes the affected contract graph;
- candidate-tree binding is already solved by a stronger mechanism not considered here;
- a pre-write equivalence proof makes the service delta unnecessary.

---

## 25. Decision summary

Approved architectural direction:

    B-Minimal+
    Governed Invalidate-and-Advance

Core rule:

    create a legitimate forward-only E02 producer successor;
    verify it;
    stage one complete future controller tree;
    advance all three changed E02 GIT_BLOB registry entries with immutable candidate pins;
    mark C01 and C02 dirty instead of falsely preserving VERIFIED;
    verify the whole proposed controller root;
    atomically adopt it through an explicit authoritative controller ref CAS;
    then qualify C01 successor and C02 successor under ordinary new-registry semantics;
    reconcile C03 and E03 afterward.

Historical evidence remains immutable throughout.

