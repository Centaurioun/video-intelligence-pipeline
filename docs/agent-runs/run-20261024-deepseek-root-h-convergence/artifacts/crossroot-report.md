# CROSS_ROOT_CONTRACT_STATUS — Root-H source-authorization convergence constraints

Read-only cross-root analysis of three independent-review evidence commits for the
video-intelligence-pipeline repo. No file outside this report was modified; nothing was
pushed. Isolated clone: `/tmp/vip-crossroot`.

- Canonical main (frozen reference for this report): `17edacbe64983ae284f09a8386377200bf538ec3`
  ("Merge pull request #124", 2026-10-21). Tree `2f44c4da3bb7b5fa68d1760d1a01d20988690417`.
- Evidence commits (each has parent `17edacbe6`, each is **NOT** an ancestor of `origin/main`):
  - R2 `9eec7034bea6af6e0b0e7c15a5092738de1a77c1` — independent review of PR #129 Root-H design convergence.
  - R3 `c72192a290541fa7b1b9f3da12bd6b035da512c6` — source-snapshot convergence assessment for PR #121.
  - R6 `20d043c50617a209397758ca8c64a2d5e6d19b08` — Gate-2 #122/#128 convergence.
- Frozen Root-H design spec (on canonical main only): `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`
  (blob `14a0419091a88282059b7e4fa345a13f2e91e0d8`).
- Retrieval method: `git show <sha>:<path>` for all 12 evidence docs (4 per commit; no checkout required).
  Note: `git fetch origin 9eec7034b` fails — short SHAs are not remote refs; all four target objects
  already existed locally in this clone.

All three reports are **docs-only** additions under
`docs/agent-runs/2026-10-24-deepseek-pr-convergence/<R2|R3|R6>/`
(`FINAL_REPORT.md`, `DECISION_MATRIX.json`, `EVIDENCE_LOG.md`, `SIX_CYCLE_REFINEMENT.md`).

---

## 1. Publication status (authority surfaces)

| Artifact | Where it exists | On canonical main? | Authority status stated |
|---|---|---|---|
| Root-H frozen design spec `2026-09-25-root-h-workspace-source-authorization-design.md` | canonical main | **yes** (`14a0419…`) | Design contract only. §16: `ROOT_H_IMPLEMENTATION_AUTHORIZED=false`, `ROOT_G_IMPLEMENTATION_AUTHORIZED=false` |
| Root-H implementation plan `docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md` | canonical main | **yes** | plan only; not an authority record |
| G1 `ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md`, `OWNER_ROOT_H_DESIGN_APPROVAL.md`, plan `2026-10-23-root-h-mutation-admission-implementation-plan.md` | **only PR #129 head** `c9702b065d75191a8c779e1a05e4152153c7a61a` (unmerged, OPEN draft, base `17edacb`) | no | approval says `OWNER_APPROVED_FOR_IMPLEMENTATION_PLANNING`, explicitly **not** `IMPLEMENTATION_AUTHORIZED` |
| G2 `ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md`, `OWNER_ROOT_H_V2_DESIGN_APPROVAL.md`, plan `2026-10-23-root-h-mutation-base-v2-successor-implementation-plan.md` | **only PR #129 head** | no | design approval only; denies active current-write grants, merge, dependency-candidate acceptance |
| G3 `docs/superpowers/specs/2026-10-23-root-h-owner-decision-witness-hybrid-design.md`, `OWNER_ROOT_H_WITNESS_HYBRID_DESIGN_APPROVAL.md`, plan `2026-10-23-root-h-owner-decision-witness-implementation-plan.md` | **only PR #129 head** | no | approves hybrid design; **does not** approve real Owner key provisioning, real dependency acceptance, source/test/schema/trust writes, merge |
| G4 `ROOT_H_CP3_CERTIFICATION_AND_ROLLOUT.md` | **only PR #129 head** | no | operational protocol over a stale candidate; certifies `c3ad024` while live #130 head is `a7f7236` (+2) |
| G1/G2/G3 implementation candidates | separate PRs #130 `a7f723670`, #131 `9715d57fc`, #132 `0edb12ad` (branches, not reachable from #129 head) | no | each trust slot grants only exact source paths: `canonical_main_integration_authorized: false`, `gate_promotion_authorized: false`, `wildcard_source_grants_authorized: false` |
| PR #129's G1–G4 doc set (17 added paths, 1443 insertions) | only PR #129 head | no | R2 F8: none of the 17 docs registered in `docs/INDEX.md`; F1: Owner approvals exist only as quoted replies inside unsigned agent-committed docs (0 GitHub reviews) |
| R2/R3/R6 evidence commits themselves | sibling unmerged commits from `17edacb` | no | evidence only; R3 §14 records "R1/R6 lane documents: NOT_OBSERVED (absent from repo)" — lanes did not cross-read each other |

Decisive finding: **no reachable authority record sets `canonical_main_integration_authorized: true`**
(R3 authority analysis, grep result `0`). Every Root-H design record for G1/G2/G3 is
publication-pending on an unmerged draft PR and cannot be cited as authority to edit the verifier,
to admit new `src/` paths, or to activate trust. PR #129 also modifies **no** code and leaves the
frozen `2026-09-25` spec byte-identical to main (empty diff against `origin/main`).

---

## 2. R2 — independent review of PR #129 Root-H design convergence

Source: `docs/agent-runs/2026-10-24-deepseek-pr-convergence/R2/FINAL_REPORT.md` (+ `DECISION_MATRIX.json`,
`SIX_CYCLE_REFINEMENT.md`). Goal `VIP-PRC-20261024-R2`, READ_ONLY, DeepSeek Flash / LOW.

Disposition (verbatim from report):
`ADOPT_DESIGN_DIRECTION_WITH_BOUNDED_NORMALIZATION; PRESERVE_PR129_AS_DATED_EVIDENCE; DO_NOT_MERGE_DIRECTLY_TO_MAIN; NO_IMPLEMENTATION_OR_TRUST_ACTIVATION_AUTHORITY_IS_CREATED_BY_THIS_REVIEW.`

### 2.1 Requirement/contract IDs established

- **G1 / G2 / G3 / G4** — the four design generations (mutation-admission erratum; v2 typed mutation
  base; Owner-Witness hybrid; CP3 certification), each with approval doc + implementation plan + candidate PR.
- **F1–F12** — findings. Contract-constraining ones: F1 (approvals not independently attestable),
  F2 (authority statements must be generation/branch/writer/base/time-qualified),
  F3 (trust identity drift: cited fixed SHAs `27dc1d1`/`68d72be`/`ae048af` vs live tip `621385b4`),
  F4 (candidate lineages are siblings from `17edacb`, not a chain, so certification does not transfer),
  F5 (v2/witness plans under-specify the admin/schema surface), F8 (docs unregistered in `docs/INDEX.md`).
- **Trust-slot IDs**: `root-h-mutation-admission-20261023` (2 exact paths),
  `root-h-mutation-base-v2-authorized-20261023` (same 2 + 11 exact admin/schema paths),
  `root-h-owner-witness-synthetic-20261023-v1` (4 paths, synthetic, `published: false`).
  All bound to named writer thread `01a162d8-71dc-7af3-ad77-2cde09ca3e13` and carry
  `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED: true` but `CANONICAL_MAIN_INTEGRATION_AUTHORIZED: false`,
  `GATE_PROMOTION_AUTHORIZED: false`, `WILDCARD_SOURCE_GRANTS_AUTHORIZED: false`.
- **§12 durable-guidance items (7)** that R2 recommends turning into durable architecture records,
  notably the *mutation admission invariant* and the *typed mutation-base policy* ("canonical vs
  accepted-dependency snapshots are separate authorization classes; dependency acceptance only by a
  separate scoped Owner decision — never from PR/CI/review/`dependency_authorized`/Gate").

### 2.2 Constraints that bind Root-H convergence

1. **Authority is not created by design or review.** Adoption of a design direction, and this review
   itself, create no implementation or trust-activation permission. Any convergence step must cite a
   separate exact-path, writer-bound grant.
2. **Generation-scoped authority.** F2: a statement like "implementation awaits grant" is stale;
   grants exist for G1/G2 as *prospective* trust-tree records. Any claim of authority must be qualified
   by generation + branch + writer + base SHA + time; unqualified claims must be rejected.
3. **Lineage/certification does not transfer.** F3/F4: CP3 certifies `c3ad024` while #130 head is
   `a7f7236`; #131 is not a descendant of #130; all candidates share merge-base `17edacb`. A
   convergence plan must pick one integration base and re-run certification; it may not inherit CP3.
4. **Mutation gate boundary is `src/` only.** G1 approval (`OWNER_ROOT_H_DESIGN_APPROVAL.md:12-15`)
   extends the gate to ignored paths inside `src/` but explicitly denies blanket tests/schemas/scripts
   authority; `:19-25` requires a byte-safe deterministic fail-closed current-mutation predicate bound
   to an immutable task-packet/slot identity, forbids caller-selected base/path/root/trust refs, and
   states that positive root identity or `unauthorized-count=0` is **not** current-mutation proof.
5. **No production trust activation by implication.** G2 approval `:31` (condensed):
   "do not treat design approval as open-ended trust-root authority." G3 approval `:20` records the
   local trust-root path, Owner-only provisioning evidence and offline freshness mechanism as
   *not independently observed*. Witness `records = []`, `actual_dependency_acceptance_issued: false`,
   `owner_private_key_generation_authorized: false`, production trust activation = NONE / NOT_OBSERVED.

### 2.3 Hard incompatibilities with the frozen spec (R2 crosses into spec territory)

- **G2 vs §13 exactly-two-paths.** G2's trust slot requires the 2 source paths **plus 11 exact
  admin/schema paths**, and introduces a new authority record type `root-h-mutation-base.v2` with
  `CANONICAL_REF_SNAPSHOT` / `ACCEPTED_DEPENDENCY_SNAPSHOT`. Spec §13 (`:405`) is:
  "No other path. No README, no `src/**`, no schema, no configuration, no governance artifact, and
  no other test path." §19.9 (`:530`) declares "Root H receives write authority for any path beyond
  the two in §13" a **reconsideration trigger**, and §19.7 (`:528`) the same for "an authority schema
  version or record type changes". Conclusion: **G2 is incompatible as-written**; it requires an
  explicit Owner spec amendment (not a bounded normalization).
- **G3 vs §8 frozen trust root.** §8 fixes exactly one locally resolved ref
  `execution/execution-portfolio-20260924-v1/bootstrap` as the trust root, §8.1 (`:266`) forbids "No
  public, argument, or environment-selectable override" (including `--authority-ref`, root-id,
  manifest, authority-record, external freshness evidence), and §12 (`:384`) mandates
  `REMOTE_FRESHNESS=NOT_OBSERVED` with no caller freshness input. G3 adds a second, Owner-held
  Ed25519 trust anchor with a signed freshness-bounded checkpoint. §19.5 (`:526`) flags "the authority
  namespace moves off the bootstrap/admin branch" as a reconsideration trigger. Conclusion:
  **G3 is incompatible without spec amendment**; and its trust material is NOT_OBSERVED, so it cannot
  be used as an authority source meanwhile.
- **G1 is compatible-with-normalization.** G1 keeps the check inside the two §13 paths, forbids
  caller-selected refs (consistent with §8.1), does not collapse `HISTORICAL_SOURCE_PRESENCE_AUTHORIZED`
  / `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED` (spec §4.1/4.2 at `:103`/`:111`, non-implication at
  `:122-123`), and explicitly refuses `unauthorized-count=0` as proof (consistent with §4.3/§11).

---

## 3. R3 — source-snapshot convergence assessment for PR #121

Source: `docs/agent-runs/2026-10-24-deepseek-pr-convergence/R3/FINAL_REPORT.md`,
`R3/DECISION_MATRIX.json`. Goal `VIP-PRC-20261024-R3`. Disposition
`CONVERGENCE_RECOMMENDED_WITH_ADAPTATION`.

Reviewed surface: PR #121 head `38ab121f6a6c76458c9ea5fa94eafb3578b1418a`, 25 paths, +3205/−124,
base `bae340ae`; merges cleanly onto main (merge-tree `91afda17f85e9ac341aa0999bcfad7528f7b2ff0`).

### 3.1 Requirement/contract IDs established

- **Q1–Q12** — evidence/contract questions about the snapshot mechanism.
- **R-01…R-15** — risk register. Contract-relevant: R-03 (identity/authorization_id are free strings,
  never linked to bundle/receipt authorization), R-09 (shared verifier diverges 656/1336 lines from the
  authorized four-gate branch), R-10 (PR red on its own head), R-11 (new `src/` path classed
  `UNAUTHORIZED`), R-12 (snapshot lacks temporal authority — successors add it), R-14 (full verifier
  "must NOT be reported PASS"), R-15 (shared-security tests NOT_OBSERVED).
- **UA-1…UA-4** — adaptation requirements:
  - UA-1 repair 4 out-of-diff tests (`tests/vip_fvs/adversarial/test_real_cli_isolation.py`,
    `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`,
    `tests/vip_fvs/integration/test_real_preview_cli.py`).
  - UA-2 obtain shared-side source admission for `src/vip_fvs/source_snapshot.py` (+ successor test)
    before any verifier-clean push; owner = Root-H mutation-admission (`68d72be43`).
  - UA-3 decide carriage of successors `d6acbba8e` / `e17d08f91` (or written deferral).
  - UA-4 schema version policy + jsonschema conformance tests for the 3 new schemas.
- **OD-1…OD-8 / OB-1…OB-4** — owner decisions and open blockers. OB-2: shared paths + new-`src`
  admission belong to the Root-H owner; four-way divergence #121/#128/#130/#131/#132 unresolved.

### 3.2 Constraints that bind Root-H convergence

1. **Source admission is an authority-record act, not a verifier edit.** The frozen spec is behaving
   correctly: a new `src/` path satisfying neither predicate is `UNAUTHORIZED` (§10/§11). Under §6,
   admitting `src/vip_fvs/source_snapshot.py` requires **all six** conditions: tracked in index; exact
   member of the owner-recorded `observed_src_paths_beyond_baseline`; a positive
   `recorded_write_domain_citation`; the citation `blob_sha` resolving to the exact local blob; the
   `json_pointer` resolving to exactly `values_verbatim`; and the exact path inside the positively
   cited domain. §6.1 forbids domain-only matching; §6.2 consumes "the exact cited blob SHA, not
   branch-relative path". Widening the verifier's classification is not a valid substitute — that would
   hit §19.3 (wildcard/prefix grant) and §19.9 (authority beyond two paths).
2. **Two shared security paths have a single Root-H owner.** `scripts/verify-workspace.sh` and
   `tests/scripts/test_verify_workspace_source_authorization.py` may be changed only under the
   Root-H mutation-admission grant (`root-expansion-root-h-mutation-admission-20261023-v1`,
   branch `execution/root-h-mutation-admission-20261023-v1`, base `17edacbe`, 2 exact paths,
   `canonical_main_integration_authorized: false`). R3 explicitly defers them (2 "D" paths) to that owner.
3. **Adoption is all-or-nothing and gate-dependent.** The 23 non-shared paths may be adopted only as
   one coherent unit, and remain blocked on the shared source admission (UA-2). No partial merge.
4. **Identity/revision binding is partially unproven** (R-03, Q2): `authorization_id` is a free string
   never linked to authorization records; `probe_refs`/`policy_digest`/`scope_digest` are unbound.
   Any convergence that makes root identity or authorization_id evidence-bearing must first bind it
   ("positive root identity is not proof" aligns with spec §4.3/§9.2).
5. **Temporal authority is not in PR #121.** Gate-3 requires native PTS/timebase carry with
   `BYTE_BOUND_SOURCE_AUTHORITY_REQUIRED` and fail-closed `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES`
   (successors `d6acbba8e`/`e17d08f91`, not merged). Byte binding alone is insufficient for temporal claims.
6. **Verification status cannot be upgraded by convergence.** R-14: the full verifier carries inherited
   findings and must not be reported PASS; R-15: shared-security tests are NOT_OBSERVED in this lane.
   Any merged lineage must be re-verified from a clean base with the shared test executed by the owner.

### 3.3 Publication/authority observations relevant to Root-H

- R3 wrote only report artifacts; it did not execute the shared test file.
- R3 §14 lists as NOT_OBSERVED: shared-security behavior, full `verify-workspace.sh` run,
  "R1/R6 lane documents: NOT_OBSERVED (absent from repo)", real-media/provider/Gate behavior,
  any verifier PASS claim, malicious same-user cost.
- R3 records that the Roots' authority chain itself is split: T9 record `b3d54620` is
  classification-only (`implementation_authorized: false`); live general owner auth `27dc1d182` covers
  Gate-2 paths plus the 2 shared-security files but `canonical_main_integration_authorized: false`;
  the Root-H mutation-admission record at `68d72be43` is the current vehicle; **no reachable record
  sets `canonical_main_integration_authorized: true`**.

---

## 4. R6 — Gate-2 #122/#128 convergence

Source: `docs/agent-runs/2026-10-24-deepseek-pr-convergence/R6/FINAL_REPORT.md`,
`R6/DECISION_MATRIX.json`. Goal `VIP-PRC-20261024-R6`, base main `17edacb`.

Dispositions: PR #122 head `5e7a9e13` → `RETAIN_WITH_REPAIR — DO NOT MERGE AS-IS (bundle superseded)`;
PR #128 head `152a89bc` → `RETAIN_GATE2_SUBSET (4 paths) / DEFER_SHARED_VERIFIER (2 paths) — DO NOT MERGE AS-IS`.
Union candidate ran `781 passed` on tests/gate2 (decision digest
`11f2dd39fdd3145eb4187b48b0d2748384bfb9c1b977a22c547c614ae14d4447`); `production_eligible=false`,
`gate_promotion=false`, `mechanism_adopted=false`.

### 4.1 Requirement/contract IDs established

- **OPEN-R6-01…OPEN-R6-17** — open problems. Shared/cross-root ones below; Gate-2-local ones are non-blocking here.
- **AFM-4** — the "`AUTHORIZED_DEPENDENCY` binds `HEAD:<path>` rather than worktree bytes" defect
  (a modified dependency file passes authorization).
- Gate-2 status remains `M3_SYNTHETIC_READY` / `PARKED_UPSTREAM_DEPENDENCY`.

### 4.2 The two shared Root-H security paths and their semantics

PR #128's WP-E changes `scripts/verify-workspace.sh` (+354, blob `f343aa52`) and
`tests/scripts/test_verify_workspace_source_authorization.py` (+978, blob `adbcd4a5`):

- current-write domains resolve **literal exact paths only**;
- **recursive authorization requires a terminal `/**`**; allowed prefixes restricted to
  `src/`, `tests/`, `schemas/`, `scripts/`, `docs/`;
- backslashes, `//`, dot-segments, wildcard/glob metacharacters, control chars and duplicates rejected;
- `resolved_slot` changed from first-match to unique-match-or-None; `load_validated_packet` gains
  `expected_goal_id`;
- **new source class `AUTHORIZED_DEPENDENCY`** — new authorization semantics, not only narrowing;
  requires exact `source_dependency_refs`, ancestor-commit proof, named-branch presence, exactly one
  matching owner slot, golden-goal match, and blob identity between `candidate:path` and `HEAD:path`;
- new prospective current-write transfer chain validation (`portfolio-current-write-transfer.v1`) with
  replay/sequence/identity checks; secret regex hardened to `(^|[^[:alnum:]]])sk-[A-Za-z0-9_-]{20,}`.

### 4.3 Constraints that bind Root-H convergence

1. **WP-E semantics are superior to the current frozen spec** (exact literal paths, unique slot
   resolution, no silent first-match, hostile-char rejection). But the frozen spec §8.3/§10 already
   requires deterministic, complete, non-first-match enumeration, so these are convergent refinements —
   provided they are carried under the Root-H owner's 2-path grant and not merged as Gate-2 work.
2. **`AUTHORIZED_DEPENDENCY` is a new authorization channel and conflicts with the spec's admission
   model.** It authorizes new `src/` paths from dependency refs/ancestor proofs instead of the owner's
   exact recorded path + `recorded_write_domain_citation` (§6). The spec's §6.3 requires novel
   amendment shapes to fail closed until owner-supported. **Hard incompatibility unless (a) it is
   removed from the shared verifier or (b) the spec is amended with a separate Owner decision.**
   OPEN-R6-17 compounds this: the new record type `portfolio-current-write-transfer.v1` and packet
   `source_dependency_refs` have no schema/docs in the PR tree.
3. **AFM-4 / HEAD-blob binding.** Binding `HEAD:<path>` instead of worktree bytes produces a
   false success (modified dependency file passes authorization). This contradicts the spec's
   exact-blob consumption (§6.2) and R2's typed mutation-base requirement (authenticated snapshot
   identity, not path- or HEAD-relative identity). **Blocking for G2-style dependency acceptance.**
4. **OPEN-R6-16 (P1) — WP-E self-deny.** The strict prospective domain grammar rejects 69 of 224 live
   authority domains across 14 of 43 packets, silently revoking valid grants, and poisons the transfer
   chain so the whole chain denies at current authority revision `621385b4` (self-deny error
   `SOURCE-AUTH DENY reason=current-write transfer predecessor domain is malformed`,
   `scripts/verify-workspace.sh:697`; cause: `validated_current_write_transfers` at `:474` evaluating
   predecessor packet domains with the strict `_validated_current_write_domains`, rejecting historical
   `.orchestration/...`, `config/...`, `requirements/gate0.lock`, `experiments/...` forms; transfer
   sequence 9 `root-o-source-auth-contract-ordinal-remediation` is the first malformed record; denial
   reproduces at `621385b4` but not at `27dc1d18`). This is not an argument against fail-closed
   (spec §11.3 mandates DENY); it is an argument that **any Root-H convergence MUST first decide
   grandfathering of predecessor packets**, otherwise the converged verifier denies its own Root-H chain.
5. **§13 / §8 / §19 constraints apply to the shared surface too.** R6's recommendation is explicit:
   "DEFER to Root-H cross-root convergence; do not integrate here." Both paths are outside Gate-2
   ownership and must land under the Root-H grant; the current workspace has them as the only two
   Root-H-allocated paths (spec §13/§13.1, lines `402-403`).
6. **R6's owner decisions required (shared)** — record in any convergence plan:
   (a) grandfather historical `config/`, `.orchestration/`, `experiments/`, `requirements/` domains for
   predecessor packets while strict parsing applies to new successors;
   (b) accept or reject the narrowed secret regex independently;
   (c) decide whether `AUTHORIZED_DEPENDENCY` must bind worktree bytes and under which authorization class.
7. **Verification honesty.** R6 does not claim a full-workspace pass; inherited failures include the
   secret-scan match and branch-not-main. Convergence receipts must not upgrade this to PASS.

---

## 5. Consolidated cross-root contract constraints (C-series)

Derived only from R2/R3/R6 against the frozen spec. These are the constraints "any Root-H
source-authorization convergence must respect".

**C-1 — Two predicates, never collapsed (spec §4.1/4.2, `:103`/`:111`/`:122-123`).**
Historical presence and current-write authority are independent questions; adding a mutation-admission
predicate (G1) is additive and permitted, but no convergence may derive current-write authority from
historical classification, root identity, or `unauthorized-count=0` (also R2 G1 approval `:19-25`).

**C-2 — Publication ≠ authority (R2 F1/F2/F8; R3 authority section).**
Every Root-H design record for G1/G2/G3 exists only on unmerged PR #129 head `c9702b0`; no reachable
record sets `canonical_main_integration_authorized: true`; approvals are quoted Owner replies inside
unsigned agent-committed docs, not independently attested; 17 docs are unregistered in `docs/INDEX.md`.
Convergence must cite exact-path, writer-bound grants, and the durable records must be committed and
indexed on canonical main through a normalized successor — "preserve PR #129 as dated evidence,
do not merge directly to main" (R2 disposition).

**C-3 — Exactly-two implementation paths (§13, `:405`; §19.9, `:530`).**
`scripts/verify-workspace.sh` and `tests/scripts/test_verify_workspace_source_authorization.py` are the
only permitted Root-H surfaces: "No other path. No README, no `src/**`, no schema, no configuration, no
governance artifact, and no other test path." G2's 11 additional admin/schema paths and G3's 4 trust
paths are **hard-incompatible** as-written; each requires an explicit Owner spec amendment and hits a
reconsideration trigger (§19.7, §19.9). No convergence may silently widen this set.

**C-4 — Single frozen trust root (§8/§8.1, `:266-266ff`; §9.2; §12, `:384`).**
The verifier's trust root is exactly the local admin ref
`execution/execution-portfolio-20260924-v1/bootstrap`; no caller/env/arg override is permitted; canonical
`main` never yields `AUTHORIZED_CURRENT`; `REMOTE_FRESHNESS=NOT_OBSERVED` always. G3's Owner-held
Ed25519 witness adds a new trust anchor and is incompatible until amended; its material is NOT_OBSERVED
and must not be treated as an authority source.

**C-5 — Exact-path membership + cited exact blob (§5, §6, §6.1, §6.2).**
Post-baseline `src/` paths require all six §6 conditions; domain-only or branch-relative matching is
forbidden. This is the only admissible route for R3 UA-2 (`src/vip_fvs/source_snapshot.py`), and it
excludes both verifier-classification widening and `HEAD:<path>` dependency binding (R6 AFM-4).

**C-6 — Deterministic, complete, fail-closed enumeration (§10, §11, §11.3; §17 cases 1-20).**
No first-hit discovery, no silent truncation, NUL-safe hostile filenames, overall verdict only PASS/FAIL,
"An empty derived authority set is a failure condition, not a pass." (`:377`). Any inherited DENY logic
must still report both predicates per path deterministically.

**C-7 — No wildcard/prefix source grants (§5.1, §18 `:501`, §19.3 `:524`).**
`src/**` authorization "Forfeits exact membership; explicitly prohibited". WP-E's terminal-`/**`
recursion and prefix allowlist must be confined to non-`src` current-write domains or removed before any
Root-H convergence adopts the shared verifier.

**C-8 — New authorization classes need an Owner act (§6.3, §19.7).**
`AUTHORIZED_DEPENDENCY` (R6) and `ACCEPTED_DEPENDENCY_SNAPSHOT`/`root-h-mutation-base.v2` (G2) each
introduce new record types and authorization semantics. None may be introduced by code convergence,
CI evidence, PR review, or `dependency_authorized` flags; each requires a separate scoped Owner decision
(R2 §12 typed mutation-base policy).

**C-9 — Grandfathering before strict DENY (R6 OPEN-R6-16).**
The converged verifier must classify predecessor packets' historical domains
(`config/`, `.orchestration/`, `experiments/`, `requirements/gate0.lock`, and dotted/uppercase forms)
before applying strict successor grammar; otherwise the Root-H chain denies itself at the live authority
revision. This is the single most likely "convergence breaks the workspace" failure.

**C-10 — Authority claims are generation/writer/base/time bound (R2 F2/F3/F4).**
Trust identity drift (`27dc1d1`/`68d72be`/`ae048af` vs live `621385b4`), sibling candidate lineages, and
stale CP3 (`c3ad024` vs `a7f7236`) mean convergence must freeze one chosen base SHA, one writer, one
generation, and re-run certification; no certification transfer.

**C-11 — Verification honesty.** No convergence step may inherit or emit a PASS for the full workspace
while inherited failures and shared-security NOT_OBSERVED states remain (R3 R-14/R-15; R6 inherited 5
failures).

### 5.1 BLOCKING risks (must be resolved before any Root-H source-authorization convergence lands)

| ID | Risk | Source |
|---|---|---|
| B-1 | G2's +11 admin/schema paths + `root-h-mutation-base.v2` record type violate §13/§19.7/§19.9; require Owner amendment | R2 F5, spec §13/§19 |
| B-2 | G3 Owner-Witness trust anchor conflicts with §8/§8.1 single trust root and §12 freshness; §19.5 trigger | R2 G3 approval, spec §8/§19 |
| B-3 | `AUTHORIZED_DEPENDENCY` is a new authorization channel granted by code, not Owner; conflicts with §6 exact-path model | R6 §4.2, OPEN-R6-17, spec §6.3 |
| B-4 | `HEAD:<path>` dependency binding (AFM-4) yields false success vs §6.2 exact-blob semantics | R6 AFM-4, spec §6.2 |
| B-5 | WP-E strict grammar self-denies the live chain at authority `621385b4` (69/224 domains, 14/43 packets) — no convergence until grandfathering decided | R6 OPEN-R6-16 |
| B-6 | Design records/approvals unmerged, unindexed, not independently attestable; no reachable `canonical_main_integration_authorized: true` | R2 F1/F8, R3 authority section |
| B-7 | R3 UA-2: `src/vip_fvs/source_snapshot.py` is `UNAUTHORIZED`; 2 shared paths have 4 competing unintegrated lineages (#121/#128/#130-132) | R3 R-11/UA-2/OB-2 |
| B-8 | Any convergence inheriting R6's shared verifier must not also import Open-R6-11/12/15 string-only/ancestry-free bindings as authority proof | R6 OPEN-R6-11/12/15 |

### 5.2 NON-BLOCKING risks (record in CROSS_ROOT_CONTRACT_STATUS, do not gate convergence)

- R3 R-01 (verify→consume reopen window), R-02 (opaque `source_revision_id`), R-04 (no candidate
  id/digest), R-05 (schema conformance tests), R-10 (PR #121 red on own head), OD-3…OD-6.
- R3 R-12 temporal authority gap: required for Gate-3 claims, not for source-authorization convergence.
- R6 Gate-2-local problems: OPEN-R6-01/02/03/04/05/07/08/09/10/11/13/14/15; narrowed secret regex
  decision (b) is independent of Root-H.
- R2 document hygiene/plan defects: F6 (zero-collecting pytest `-k` selectors, divergent test counts),
  F7 (v2 proposal still marked pending ratification), F9 (stale PR body HEAD), F10/F11/F12.
- R2 §12 durable-guidance publication itself is a recommendation; only its "no authority by implication"
  content is blocking.
- Conditionally blocking: OPEN-R6-17 schema/docs absence for `portfolio-current-write-transfer.v1` —
  non-blocking while the mechanism is `mechanism_adopted=false`, blocking if any convergence adopts it.

### 5.3 Explicit NOT_OBSERVED

- No Root-H implementation was run; no candidate pytest run exists for R2's designs; G1/G2/G3 code
  candidates were not executed by R2.
- No full `scripts/verify-workspace.sh` PASS exists on any converged lineage (inherited 5 failures:
  branch-not-main, Python bootstrap compile, reference-pack integrity, prototype `.env.local`,
  secret-scan match).
- Shared-security test behavior in R3 was NOT_OBSERVED by rule; R3's own PR was red on its head
  (`tests/vip_fvs`: 4 failed / 613 passed vs main 597 passed).
- R2/R3/R6 lanes did not read each other's documents (R3 §14); no lane observed real-media, provider,
  or Gate promotion behavior. Production trust activation: NONE / NOT_OBSERVED.

### 5.4 Minimum admissible convergence shape (synthesis)

1. Freeze one base SHA (currently canonical `17edacb`) and one writer/generation; re-resolve trust
   identity to the live admin tip and state it explicitly (C-10, B-6).
2. Publish the normalized durable records on canonical main and register them in `docs/INDEX.md`;
   do not merge PR #129 (C-2).
3. Obtain explicit Owner spec amendments for the parts that exceed §13/§8 (§19.7/§19.9/§19.5) — i.e.
   G2 admin/schema paths, G3 trust anchor — or scope convergence to the two §13 paths plus G1 (C-3, C-4).
4. Carry WP-E's exact-path/unique-slot/hostile-char refinements under the Root-H 2-path grant; drop or
   separately authorize `AUTHORIZED_DEPENDENCY`; bind any dependency evidence to worktree bytes and
   exact blob SHAs (C-5, C-7, C-8).
5. Decide grandfathering for predecessor authority packets before enabling strict grammar (C-9, B-5).
6. Admit R3's new source path only via the §6 six-condition authority record; execute the shared test
   in the owner's clean worktree; then re-run the full verifier and report honestly (C-5, C-11, B-7).

---

### Appendix — commands used (read-only)

```
git rev-parse origin/main
git show 9eec7034b --stat --format='' --name-only
git show <R2|R3|R6 sha>:docs/agent-runs/2026-10-24-deepseek-pr-convergence/<lane>/FINAL_REPORT.md
git show <sha>:.../DECISION_MATRIX.json
git diff --name-status origin/main c9702b065d75191a8c779e1a05e4152153c7a61a
git show origin/main:docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md
git merge-base --is-ancestor <sha> origin/main
```
