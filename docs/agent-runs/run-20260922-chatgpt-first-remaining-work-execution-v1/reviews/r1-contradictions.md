# R1 Contradiction Ledger — Lanes A, C, E

## Purpose

This ledger records disagreements or apparent disagreements without silently reconciling them.

## X-1 — Gate-2 DEP-4 label disagreement

**State:** OPEN / NON-BLOCKING FOR CURRENT PARKED FRONTIER.

Sources:

- owner-approved Gate-2 design §21.3:
  `DEP-4=PARKED_UPSTREAM_GATE0`;
- current Gate-2 coordinator:
  groups DEP-4 with `PARKED_GATE0_REMEDIATION`;
- canonical-main current handoff:
  repeats the remediation grouping;
- Lane C:
  preserves the conflict explicitly.

R1 classification:

**meaningful state inconsistency, not a deeper contract mismatch.**

All sources agree on the load-bearing facts: the projection-rebuild entrypoint is absent; it is Gate-0-owned; Gate 2 may only fake it synthetically; it does not unblock real Gate-2 work.

No reviewer rewrite is authorized. Portfolio synthesis must carry the disagreement until the owning authority reconciles the state token.

## X-2 — E portability evidence versus A/C Codex residuals

**State:** NO CONTRADICTION.

Lane E shows that many pure Python/schema/parser/verifier/generated-media surfaces are portable in principle.

Lane A already classifies its exact-repo portable test work separately from genuine Mac nodes and leaves it `NOT_OBSERVED` because an exact runnable snapshot was unavailable.

Lane C likewise classifies the certified Gate-2 synthetic suite as
`CHATGPT_PORTABLE_EXECUTABLE`, not Mac-local, and leaves execution `NOT_OBSERVED`.

Therefore E does **not** require shrinking A or C's Mac residuals. The Mac nodes in A and C concern actual target-environment signing/sandbox/model/runtime or future real workload observations, not merely historical executor choice.

## X-3 — E surface map versus off-main Gate-2 implementation

**State:** COVERAGE NOTE / NO CONTRADICTION.

Lane E's test-surface map is based on canonical main `12e3b199...`, where the Gate-2 synthetic implementation is not present. It therefore does not enumerate the off-main Gate-2 candidate suite in detail.

Lane C explicitly preserves that suite as `CHATGPT_PORTABLE_EXECUTABLE` at candidate
`88bff2e1...`.

Portfolio synthesis should use C's exact candidate classification for Gate 2 and E's cross-cutting principle that portable work must not be relabeled Mac-only merely because Codex previously executed it.

## X-4 — workspace verifier versus current source tree

**State:** VERIFIED CONTRADICTION IN REPOSITORY SURFACES.

`scripts/verify-workspace.sh@12e3b199...` authorizes only
`src/README.md` and `src/gate0/**`.

The same canonical main contains `src/gate3/**` and `src/vip_fvs/**`.

Ruling:

- this is a stale/false-red verifier seam;
- it does not invalidate current Gate-3/VIP-FVS source merely because the historical guard fails;
- it must not be "fixed" by deleting the guard without authority;
- future A/C/E Mac bundles or validation workflows that invoke it must preserve the failure and classify it as verifier-scope evidence pending reconciliation.

This affects validation workflow interpretation, not the substantive Lane-A or Lane-C state.

## X-5 — Lane E standalone FFmpeg claim versus durable evidence completeness

**State:** SCIENTIFIC RESULT CONFIRMED / LANE PROVENANCE INCOMPLETE.

R1 independently reproduces Lane E's 7.1.5 versus n9.0.2 `duration_ts` difference, including with a common source file.

There is therefore no scientific contradiction in the summarized result.

However the frozen Lane-E package does not persist the exact executed behavioral argv/raw probe results required by its own plan. This is E-B1 and prevents accepted synthesis until corrected.

## X-6 — FVS evidence versus Gate-2 outcome state

**State:** NO CONTRADICTION.

Canonical main records a bounded real-source non-production FVS success. Lane C correctly refuses to reinterpret that milestone as:

- archive-scale reliability;
- real Gate-2 throughput;
- restart/recovery evidence;
- a Gate-2 workload authorization;
- closure of DEP-1/5/6/9;
- mechanism justification.

The two evidence streams answer different questions.

## X-7 — Lane-A remediation packet versus governing Gate-0 spec

**State:** NO CONTRADICTION.

R1 traced PB-1..PB-12 against the frozen-plan closeout and certified rev7 spec. The packet describes corrections to make a new plan executable/conformant; it does not alter the certified architecture or authorize implementation.

The synthetic Git observations remain premises only and are not promoted into Gate-0/Stage-B success.

## Portfolio consequence

- Lane A: accepted.
- Lane C: accepted with C-N1/C-N2 preserved.
- Lane E: not accepted until E-B1/E-B2 correction and cold review.
- Lane F synthesis must not silently consume Lane E as PASS while those blockers remain.
