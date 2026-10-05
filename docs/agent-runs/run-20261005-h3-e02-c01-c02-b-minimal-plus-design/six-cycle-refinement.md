# B-Minimal+ — Six-Cycle Iterative Refinement Record

**Date:** 2026-10-05  
**Base controller:** 7c598e82a3713290613456c9cbf411b0114ef96a  
**Outcome:** B-Minimal+ / Governed Invalidate-and-Advance

This record preserves how the final design changed across six sequential refinement cycles.

## Cycle 1 — Fact / authority audit

Initial model:

    E02 producer problem
    plus C02 stale-consumer problem

Repository verification and the independent review expanded this to:

    E02 producer problem
    plus C01 stale-consumer problem
    plus C02 stale-consumer problem
    plus controller-publication problem

Critical new fact:

    H3-C01 is VERIFIED at c52b1b8089b2f903cab08ceb673913bab736d5d0
    and consumes vip_fvs_real_source_service=f90ec143...

Result:

    any C02-only architecture is incomplete.

## Cycle 2 — Pressure-test the smaller alternatives

Re-tested:

- restore old service blob;
- compatibility declaration;
- generic transition ledger;
- contract split.

The no-delta solution still lacked a proof that all required refusal occurs before refinement publication.

Compatibility declarations conflict with exact GIT_BLOB identity semantics.

Generic ledger infrastructure was not justified.

Contract split caused excessive churn.

Result:

    governed producer advancement remains necessary.

## Cycle 3 — Remove unnecessary zero-gap bootstrap

Original B-Atomic aimed to verify successor producer and successor consumers before publication.

The adversarial review asked whether continuous C01/C02 VERIFIED status is actually required.

No current operational requirement proves that.

Therefore the transition can safely:

    verify producer;
    cut over registry + producer;
    mark C01/C02 dirty;
    qualify consumers afterward.

Result:

    choose Invalidate-and-Advance.

## Cycle 4 — Define atomicity correctly

A commit is an atomic content snapshot.

A commit is not automatically current authority.

Therefore final publication requires:

- whole-controller candidate root;
- exact verification of that root;
- explicit authoritative ref;
- expected-old-SHA / CAS;
- one exclusive controller writer;
- stale-base rejection.

Result:

    content atomicity and authority atomicity are separate requirements.

## Cycle 5 — Preserve downstream and historical truth

Historical:

- E02 attempted candidate remains blocked-adoption evidence;
- C01 historical VERIFIED generation remains historical;
- C02 historical VERIFIED generation remains historical.

Current after cutover:

- E02 successor may be VERIFIED;
- C01 DIRTY;
- C02 DIRTY;
- C03 DIRTY;
- E03 DIRTY.

Post-cutover:

- C01 successor qualifies first;
- C02 successor qualifies second;
- C03/E03 reconcile later.

Result:

    no historical rewrite and no false-green descendants.

## Cycle 6 — Hostile simplification

Removed as unnecessary:

- separate proposed-registry subsystem;
- generic transition ledger;
- historical-consumer waiver;
- zero-gap consumer qualification;
- contract split.

Retained as necessary:

- E02 successor Frozen Core;
- exact immutable pins for all changed E02 GIT_BLOB outputs;
- whole-root controller candidate;
- candidate SHA-to-tree check;
- verifier-generation pin;
- authoritative-ref CAS;
- pre-transition recovery snapshot.

Final result:

    B-Minimal+ is the narrowest currently demonstrated architecture that preserves the project's exact-generation authority model.

## Trigger to choose B-Atomic+ instead

Switch to B-Atomic+ before implementation if uninterrupted C01/C02 VERIFIED availability becomes a real requirement.

