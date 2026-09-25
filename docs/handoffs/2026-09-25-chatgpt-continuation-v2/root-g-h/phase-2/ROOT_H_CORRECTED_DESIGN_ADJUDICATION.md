# Root H Corrected-Design Adjudication — Continuation Coordinator

**Date:** 2026-09-25  
**Reviewed report:** user-supplied `ROOT H — CORRECTED DESIGN (authority model repaired)`  
**Repository basis:** fresh GitHub verification after receiving the report  
**Disposition:** review-only; no Root-H implementation authority

```
STATUS=ROOT_H_CORRECTED_DESIGN_NEEDS_BOUNDED_CORRECTION
ARCHITECTURE_CLASSIFICATION=BOUNDED

ROOT_H_IMPLEMENTATION_AUTHORIZED=false
ROOT_H_SPEC_WRITING_AUTHORIZED=false
ROOT_H_PLAN_WRITING_AUTHORIZED=false

ADMIN_NORMALIZATION=VERIFIED
ADMIN_HEAD=fc21dc587321ba73b82b3cfe3644ce4fcc7c68fe
SCRIPT_TARGET_STABLE=YES
```

## 1. Fresh state verification

Verified current remote refs:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root H `=d3b477db97541d7cd2775e7c42381eb4875de519`
- bootstrap/admin `=fc21dc587321ba73b82b3cfe3644ce4fcc7c68fe`
- `scripts/verify-workspace.sh` remains blob `7b681fd60408b39b48f15f148e4247a142865b20`.

The admin normalization precondition passes and the ordinal-1 amendment is remotely durable.

The returned H report is correct that implementation remains unauthorized.

## 2. Accepted core

The following Root-H conclusions are accepted:

1. Historical source presence and current implementation write authority are distinct predicates.
2. Exact frozen baseline membership must be evaluated against the owner-admitted frozen Git tree, not current existence and not `src/**`.
3. Later-schema field absence is not retroactive revocation; explicit current `implementation_authorized=false` is a hard denial.
4. Reservations and allocations do not grant writes.
5. Branch-local portfolio metadata is not required; the verifier may consume the higher admin authority lineage through local Git objects.
6. Local ref resolution does not prove remote equality; offline freshness remains `NOT_OBSERVED`.
7. The source scan must be complete and deterministic; first-hit `find ... -print -quit` is inadequate.
8. Shell-hostile names require NUL-delimited enumeration and no word-splitting/globbing.
9. Overall verifier result remains PASS/FAIL.
10. README drift remains separate from Root H.
11. Unrelated verifier checks must remain unchanged.
12. No new product-side governance manifest is required.

These are compatible with current repository authority and code.

## 3. Blocking finding H-R2-1 — caller-selectable `--authority-ref` makes the trust root injectable

The returned design proposes:

```
optional --authority-ref
default = execution/execution-portfolio-20260924-v1/bootstrap
```

This is unsafe as a public acceptance surface.

A caller could create or point to an arbitrary local ref carrying forged admin/normalization artifacts and ask the verifier to trust it. The source-boundary result would then be rooted in caller-selected authority rather than repository/owner authority.

The prior coordinator correction allowed a **configured/local** admin ref or exact commit, but did not authorize an untrusted per-invocation authority switch.

### Required correction

The operational verifier trust anchor is frozen to the owner-authorized bootstrap/admin ref:

`execution/execution-portfolio-20260924-v1/bootstrap`

No public `--authority-ref` override.

Tests may inject alternate refs only through an internal test seam that cannot alter normal CLI trust semantics.

The verifier reports the exact locally resolved commit SHA.

If the canonical admin ref is absent/unresolvable locally, fail closed.

## 4. Blocking finding H-R2-2 — broad post-baseline historical domains can admit newly staged future files

The returned design says a post-baseline tracked path can become historical presence by matching a cited historical write domain.

That is too broad.

Example failure mode:

- old authority cites `src/gate1/**`;
- today a new, never-observed file `src/gate1/forged.py` is created and `git add`ed;
- it is now tracked;
- broad historical-domain matching would label it `AUTHORIZED_HISTORICAL` even though it is not part of the historical output preimage.

That is exactly the future-grant behavior the frozen-baseline discipline exists to prevent.

### Required correction

For **post-baseline historical presence**, require all of:

1. path is tracked in the index;
2. path is an exact member of the owner normalization's `observed_src_paths_beyond_baseline` for the relevant source;
3. the relevant source carries a positive `recorded_write_domain_citation`;
4. the cited authority preimage is resolved by its exact recorded blob SHA;
5. the cited JSON pointer resolves to `values_verbatim` exactly;
6. the exact observed path is inside that positively cited domain.

Thus:

```
POST_BASELINE_HISTORICAL =
  TRACKED
  AND EXACT_MEMBER_OF_OWNER_RECORDED_OBSERVED_PATH_SET
  AND POSITIVE_CITED_DOMAIN_PROOF
```

A broad domain alone is never sufficient historical presence.

A future legitimate new path requires either:

- current positive write authority while it is current work, and/or
- a later owner/admin normalization/amendment that records it into a historical output preimage.

This retains dynamic owner amendment consumption without turning an old domain into a perpetual historical allowlist.

## 5. Blocking finding H-R2-3 — internal digests are enforcement anchors, not optional provenance cross-checks

The returned `AUTHORITY_DIGEST_RULE` says cited blob SHAs are "provenance attestations to cross-check, not enforcement pins."

That wording conflicts with the report's own post-baseline rule and with fail-closed internal consistency.

The correct distinction is:

- **do not hard-code the full mutable owner-state digest into source code**;
- **do enforce every digest/blob identity declared by the authority artifacts consumed at runtime**.

Required runtime checks include:

1. manifest `authority_normalization_20260925.record_blob_sha` equals the actual blob at its declared record path under the resolved admin commit;
2. each manifest amendment entry's `record_blob_sha` equals the actual amendment blob;
3. amendment `amends_record_blob_sha` matches the base record blob it claims to amend;
4. cited `recorded_write_domain_citation.blob_sha` is resolved as that exact Git blob;
5. cited JSON pointer/value equals the recorded `values_verbatim`;
6. frozen subtree/tree and listing digests match the normalization record.

These are **dynamic authority-internal enforcement anchors**, not source-code pins.

A legitimate owner amendment remains consumable without a source edit because the verifier reads the new manifest/record state from the canonical admin ref.

## 6. Important finding H-R2-4 — `AUTHORIZED_CURRENT` needs a non-injectable root identity

The current-write predicate is root-relative:

> May this root create/modify this source path now?

The returned design does not freeze how "this root" is identified.

Do not add a caller-controlled `--root-id` or equivalent.

Required bounded rule:

- derive current root identity only from the actual checked-out branch name matched uniquely against the owner/admin manifest/root records;
- if the branch maps to zero or multiple roots, current-root identity is `NOT_OBSERVED` and no path may receive `AUTHORIZED_CURRENT`;
- on canonical `main`, there is no active execution-root identity, so current-write classification is not used;
- branch!=main remains an independent existing verifier failure and is not weakened.

Current positive authority must still come from the applicable current owner/task-packet chain. Historical presence cannot substitute.

## 7. Clarification — untracked source paths

The report's wording:

> "An untracked path is unauthorized unless it is also a tracked member..."

is internally contradictory.

Freeze the simpler rule:

```
ANY_UNTRACKED_PATH_UNDER_SRC = UNAUTHORIZED
```

Even if its name lies inside a historical or current domain.

This is consistent with the report's own adversarial case 8.

## 8. Clarification — result vocabulary

The report says "Exactly two informational classes" and then lists three states.

Freeze:

- `AUTHORIZED_HISTORICAL` — informational admitted provenance;
- `AUTHORIZED_CURRENT` — informational current positive authority;
- `UNAUTHORIZED` — failure-producing state.

Overall result remains only PASS/FAIL.

## 9. Remote freshness

The operational verifier should not accept a caller-provided "external freshness evidence" flag in this Root-H scope.

Remote freshness remains:

`NOT_OBSERVED`

inside the offline verifier.

A separate owner/controller synchronization step may compare remote state outside the verifier and report that evidence separately. Root H must not invent an in-script trust format for it.

Therefore the two proposed public CLI deltas are rejected:

- `--authority-ref`;
- external-freshness-evidence acceptance flag.

The verifier may add reporting output but should not add caller-selectable authority/freshness trust inputs.

## 10. Future implementation write-domain blocker

The design proposes one new test:

`tests/scripts/test_verify_workspace_source_authorization.py`

Current Root-H authority reserves only:

`scripts/verify-workspace.sh`

The test path is not currently reserved/allocated.

Therefore implementation remains blocked on an exact higher owner/admin allocation for that one new test path.

The allocation must:

- name exactly `tests/scripts/test_verify_workspace_source_authorization.py`;
- grant no other `tests/**` path;
- preserve `implementation_authorized=false`;
- authorize no test creation until a later explicit Root-H implementation authorization.

## 11. Required adversarial additions

The corrected design must add at least these falsification cases:

1. local forged ref containing a permissive fake normalization -> cannot influence operational verifier because no public authority-ref override exists;
2. tracked new path inside old `src/gate1/**` domain but absent from owner-recorded observed path set -> UNAUTHORIZED;
3. same exact path added later by a valid owner/admin amendment -> newly consumable with no source edit;
4. manifest record path valid but `record_blob_sha` mismatches actual blob -> DENY;
5. amendment path valid but amendment blob digest mismatches -> DENY;
6. cited task-packet path at current ref differs while cited blob SHA still resolves -> consume exact cited blob, not mutable path;
7. branch maps to zero current roots -> no AUTHORIZED_CURRENT;
8. branch maps ambiguously -> no AUTHORIZED_CURRENT;
9. canonical main -> historical source presence only; no current root identity;
10. untracked path inside current or historical domain -> UNAUTHORIZED.

## 12. Final adjudication

```
H_CORE_TWO_PREDICATE_MODEL=ACCEPTED
H_FROZEN_BASELINE_MODEL=ACCEPTED
H_COMPLETE_ENUMERATION_MODEL=ACCEPTED
H_README_DISPOSITION=ACCEPTED
H_UNRELATED_CHECK_PRESERVATION=ACCEPTED

BLOCKER_1=CALLER_SELECTABLE_AUTHORITY_REF
BLOCKER_2=POST_BASELINE_DOMAIN_CAN_BECOME_FUTURE_HISTORICAL_GRANT
BLOCKER_3=DYNAMIC_DECLARED_DIGESTS_NOT_FROZEN_AS_ENFORCEMENT_ANCHORS
BLOCKER_4=CURRENT_ROOT_IDENTITY_UNSPECIFIED
BLOCKER_5=NEW_TEST_PATH_NOT_ALLOCATED

OWNER_APPROVAL_OF_CURRENT_H_REPORT=NO
NEXT_ACTION=ONE_BOUNDED_ROOT_H_CORRECTION_PLUS_EXACT_H_TEST_PATH_ADMIN_ALLOCATION

ROOT_H_IMPLEMENTATION_AUTHORIZED=false
```

No new portfolio and no replacement Root H are justified.
