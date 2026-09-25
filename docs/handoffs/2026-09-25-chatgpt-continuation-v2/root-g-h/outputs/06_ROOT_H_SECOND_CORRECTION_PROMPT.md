# DeepSeek Prompt — Root H Second Corrective Design Turn

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H design session** that produced the returned corrected design.

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

This remains **design-only**.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-H DESIGN CONTROLLER.

Your corrected authority model is substantially improved, but independent repository review found four remaining trust-boundary defects plus one exact test-path authority blocker.

Do not restart from scratch.

Perform one bounded corrective design turn over the accepted core.

NO IMPLEMENTATION.
NO `scripts/verify-workspace.sh` EDIT.
NO TEST FILE CREATION.
NO README EDIT.
NO GOVERNANCE FILE WRITE.
NO SPEC.
NO IMPLEMENTATION PLAN.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED MEDIA.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. READ CURRENT REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_CORRECTED_DESIGN_ADJUDICATION.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/FINAL_G_H_SYNTHESIS.md`

Then independently re-verify:

- canonical main;
- Root H;
- bootstrap/admin;
- Root-H task packet;
- normalization + ordinal-1 amendment;
- current `scripts/verify-workspace.sh` blob.

At coordinator review time:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root H `=d3b477db97541d7cd2775e7c42381eb4875de519`
- admin `=fc21dc587321ba73b82b3cfe3644ce4fcc7c68fe`
- script blob `=7b681fd60408b39b48f15f148e4247a142865b20`

Do not assume they remain unchanged.

If the target script materially changed, return:

`STATUS=ROOT_H_SECOND_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE ACCEPTED CORE

Do not reopen unless fresh higher evidence falsifies:

- historical source presence != current write authority;
- exact frozen baseline tree membership;
- schema evolution is not retroactive revocation;
- explicit current false is a hard denial;
- reservations/allocations are not writes;
- no product-side duplicated governance manifest;
- branch-local portfolio metadata is unnecessary;
- local ref != remote freshness;
- complete deterministic source scan;
- NUL-safe hostile-path handling;
- overall PASS/FAIL only;
- README drift separate;
- unrelated verifier checks unchanged;
- implementation remains unauthorized.

## 3. CORRECTION A — FREEZE THE OPERATIONAL TRUST ROOT

Remove the proposed public:

`--authority-ref`

acceptance surface.

The operational verifier must use exactly the owner-authorized bootstrap/admin ref:

`execution/execution-portfolio-20260924-v1/bootstrap`

Reason:

a caller-selectable authority ref allows a locally forged ref to become the verifier's trust root.

Required design:

- canonical admin ref name is a stable trust-anchor/parser constant;
- resolve it locally via Git;
- report its exact commit SHA;
- if absent/unresolvable -> fail closed;
- no caller-provided ref can change operational authority;
- tests may inject a different ref only through an internal test seam that normal CLI execution cannot select.

Do not add `--root-id`, `--manifest`, `--authority-file`, or equivalent authority injection.

## 4. CORRECTION B — POST-BASELINE HISTORICAL PRESENCE MUST BE EXACT, NOT DOMAIN-ONLY

Your previous rule can turn an old broad write domain into a perpetual historical grant.

Example:

- historical domain = `src/gate1/**`;
- new file `src/gate1/forged.py` is created today and staged;
- it is now tracked;
- domain-only historical matching would incorrectly call it historical.

Correct rule:

```
POST_BASELINE_HISTORICAL_SOURCE_PRESENCE =
    TRACKED
    AND EXACT_MEMBER_OF(
        normalization.post_baseline_authority_sources[source].observed_src_paths_beyond_baseline
    )
    AND POSITIVE_RECORDED_WRITE_DOMAIN_CITATION
    AND EXACT_CITED_PREIMAGE_VALID
    AND PATH_INSIDE_CITED_DOMAIN
```

Mechanically:

1. choose a post-baseline source only from the owner normalization record;
2. require the candidate path to be exact string member of that source's owner-recorded `observed_src_paths_beyond_baseline`;
3. require `recorded_write_domain_citation`;
4. resolve the citation by the exact recorded `blob_sha`;
5. follow the exact `json_pointer`;
6. require the resolved node equals `values_verbatim`;
7. evaluate the exact path against those domain values;
8. if any step fails -> historical presence DENIED.

A broad domain alone is never enough.

Do not infer historical paths from:

- current branch existence;
- current worktree existence;
- directory prefix alone;
- a currently tracked file not present in the owner-recorded observed set;
- branch advancement.

A later legitimate new path can become historical only through later owner/admin authority state that records it. This is exactly why amendment consumption is dynamic.

## 5. CORRECTION C — DYNAMIC DIGESTS ARE RUNTIME ENFORCEMENT ANCHORS

Withdraw the wording that cited blob SHAs are merely optional provenance cross-checks.

Correct distinction:

### Forbidden

Hard-coding the entire mutable owner-state snapshot/digest in `scripts/verify-workspace.sh` such that every owner amendment requires a code edit.

### Required

Enforcing digests/identities **declared by the dynamically consumed authority artifacts**.

At runtime require:

1. manifest base-normalization `record_blob_sha` == actual Git blob at `record_path` under resolved admin commit;
2. every amendment manifest `record_blob_sha` == actual amendment blob;
3. amendment `amends_record_blob_sha` == actual base normalization blob;
4. any cited `recorded_write_domain_citation.blob_sha` resolves exactly;
5. cited pointer value == `values_verbatim`;
6. frozen subtree SHA/path-count/listing digests validate exactly;
7. wrong/missing/inconsistent identities -> DENY.

These pins come from owner data at runtime; they are not an embedded allowlist.

## 6. CORRECTION D — DEFINE CURRENT ROOT IDENTITY WITHOUT CALLER INJECTION

`CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED` is root-relative.

Define the root identity source.

Required bounded rule:

- determine actual checked-out branch with Git;
- match that branch exactly against root entries in the resolved owner/admin portfolio metadata;
- require exactly one matching root;
- zero matches -> `CURRENT_ROOT_IDENTITY=NOT_OBSERVED`;
- multiple matches -> `CURRENT_ROOT_IDENTITY=AMBIGUOUS`;
- neither state may yield `AUTHORIZED_CURRENT`;
- canonical `main` has no active root identity and therefore no `AUTHORIZED_CURRENT` classification;
- no CLI or environment override may inject root identity;
- branch!=main remains the existing independent verifier failure and must not be weakened.

Current-write classification additionally requires the positive current owner/task-packet chain for that derived root and path.

## 7. CORRECTION E — UNTRACKED IS ALWAYS UNAUTHORIZED

Replace the contradictory wording with:

```
ANY_UNTRACKED_PATH_UNDER_SRC = UNAUTHORIZED
```

Even if the string lies under:

- a historical domain;
- an observed post-baseline path name;
- a current authorized domain.

A file must be tracked before it can participate in either historical or current source-presence classification.

Do not use worktree existence as authority.

## 8. CORRECTION F — REMOTE FRESHNESS HAS NO IN-SCRIPT TRUST INPUT

Remove the proposed external-freshness-evidence public flag.

Inside `verify-workspace.sh`:

```
REMOTE_FRESHNESS=NOT_OBSERVED
```

always.

A separate owner/controller synchronization step may independently fetch/compare remote refs and report that observation outside this offline verifier.

Root H must not define a new user-supplied freshness-evidence format.

## 9. RESULT VOCABULARY

Correct wording:

Per-path states:

- `AUTHORIZED_HISTORICAL`
- `AUTHORIZED_CURRENT`
- `UNAUTHORIZED`

Overall:

- PASS
- FAIL

The first two are informational authorization/provenance states.
`UNAUTHORIZED` contributes to FAIL.
No new assertion-level evidence classes.

## 10. EXACT FUTURE WRITE SET

Keep:

Product:

- `scripts/verify-workspace.sh`

Proposed new test:

- `tests/scripts/test_verify_workspace_source_authorization.py`

No other path.

The test path is NOT yet allocated at the time of this prompt unless fresh admin evidence says otherwise.

Do not assume it writable.

A separate higher owner/admin exact-path allocation is required before implementation.

## 11. REQUIRED FALSIFICATION PASS

Run one bounded Builder → Critic/Falsifier → Refinement pass over at least:

1. canonical baseline path -> historical;
2. untracked baseline-named path -> unauthorized;
3. exact owner-recorded post-baseline path + valid cited domain -> historical;
4. new tracked file inside same old broad domain but absent from recorded observed set -> unauthorized;
5. later owner amendment adds that exact path -> consumable without code edit;
6. forged local ref with permissive fake normalization -> cannot be selected by normal CLI;
7. canonical admin ref absent locally -> deny;
8. manifest base record digest mismatch -> deny;
9. amendment digest mismatch -> deny;
10. cited task-packet path at current ref changed, but cited exact blob still exists -> resolve exact cited blob;
11. unknown schema/type -> deny;
12. branch maps uniquely to active root with positive current authority -> current classification may be available;
13. zero branch-root match -> no current classification;
14. multiple branch-root match -> no current classification;
15. canonical main -> no current-root classification;
16. caller cannot inject root id;
17. offline freshness -> NOT_OBSERVED;
18. two unauthorized paths -> complete deterministic diagnostics;
19. hostile newline/glob/leading-dash paths -> no bypass;
20. unrelated branch/reference/env/gh checks remain independent.

## 12. REQUIRED OUTPUT

Return:

```
STATUS=ROOT_H_CORRECTED_DESIGN_V2_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
CURRENT_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=
IMPLEMENTATION_AUTHORIZED=false

ACCEPTED_CORE_PRESERVED=

OPERATIONAL_AUTHORITY_REF_RULE=
POST_BASELINE_HISTORICAL_RULE=
DYNAMIC_DIGEST_ENFORCEMENT_RULE=
CURRENT_ROOT_IDENTITY_RULE=
UNTRACKED_SOURCE_RULE=
REMOTE_FRESHNESS_RULE=
RESULT_VOCABULARY=

EXACT_FUTURE_WRITE_PATHS=
H_TEST_PATH_ADMIN_ALLOCATION_STATUS=

PRODUCED_CONTRACT_DELTAS=
UPDATED_OPEN_PROBLEMS=
UPDATED_REJECTED_ALTERNATIVES=
OWNER_ADMIN_AMENDMENT_REQUIRED=

ARCHITECTURE_CLASSIFICATION=BOUNDED
OWNER_APPROVAL_REQUIRED=YES
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false
```

Do not write repository files in this turn.
STOP.
