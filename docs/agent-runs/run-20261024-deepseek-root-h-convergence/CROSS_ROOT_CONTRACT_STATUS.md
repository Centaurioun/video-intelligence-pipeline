# Cross-root contract status — Root-H convergence (Cycle 5)

Goal: `VIP-IMPL-20261024-A`. Base: canonical `main` `17edacbe64983ae284f09a8386377200bf538ec3`.
Evidence source: independent read of the three sibling review commits
(`R2` = 9eec7034b on PR #129 design convergence, `R3` = c72192a29 on PR #121 source
snapshot, `R6` = 20d043c50 on #122/#128). Full extraction:
`artifacts/crossroot-report.md`.

**Overall:** `CROSS_ROOT_CONTRACT_STATUS = CONSTRAINED_BUT_NOT_RELEASED`.
Nothing found in #121/#128/#129 *blocks candidate preparation* inside the two Root-H
paths; several findings block any claim of *live integration* or *trust activation*,
and two findings constrain the verifier design directly.

## Dependencies that constrain this convergence

### #129 (R2) — Root-H design convergence

- Disposition recorded by R2: `ADOPT_DESIGN_DIRECTION_WITH_BOUNDED_NORMALIZATION`
  and `DO_NOT_MERGE_DIRECTLY_TO_MAIN`; **no implementation or trust-activation
  authority is created**.
- The design records (ER/OD1/V2D/OD2/WDS/OW/P1-P3/EV/SEQ) exist only on the unmerged
  PR #129 head `c9702b065d75191a8c779e1a05e4152153c7a61a`; canonical `main` carries
  only the frozen spec + plan. They are **historical design evidence, not published
  contract**.
- Hard conflicts with the frozen spec: G2 needs 11 admin/schema paths beyond the two
  authorized surfaces (spec §13:405 "No other path"), and G3's Owner-Witness Ed25519
  anchor conflicts with the single-frozen-ref trust root (§8/§8.1), §12
  `REMOTE_FRESHNESS=NOT_OBSERVED`, and §19.5.
- Consequence for us: a converged verifier must **not** adopt v2 admin/schema paths or
  any Owner-Witness trust anchor as an authorization channel; it may only keep the
  synthetic witness *harness* behaviour while admission remains DENY.

### #121 (R3) — source snapshot convergence

- Adding `src/vip_fvs/source_snapshot.py` is correctly `UNAUTHORIZED`; the only
  admissible route is the spec §6 six-condition exact-path authority record (UA-2),
  never a verifier edit.
- Both shared security paths are Root-H-owned; no reachable authority record sets
  `canonical_main_integration_authorized: true`.
- R-14: the full verifier must **not** be reported PASS while the inherited failures
  exist (we observed the same 5 failures on `17edacbe`).

### #128 (R6) — shared verifier deferral

- WP-E refinements (literal exact paths, unique-match-or-None, hostile-character
  rejection) are convergent with §10/§8.3 and should be preserved.
- `AUTHORIZED_DEPENDENCY` is a *new authorization channel*, not a narrowing, and
  conflicts with §6.3 → accepted-dependency admission must remain DENY.
- `HEAD:<path>` binding (AFM-4) can report false success against worktree bytes; a
  converged verifier must bind exact blob bytes, not a HEAD path string.
- **OPEN-R6-16 (P1):** the strict grammar rejects 69/224 live domains across 14/43
  packets and poisons the transfer chain — literally
  `SOURCE-AUTH DENY reason=current-write transfer predecessor domain is malformed` at
  `scripts/verify-workspace.sh:697`, denying at `621385b4` but not at `27dc1d18`.
  Predecessor-packet grandfathering must be decided before convergence, or a
  fail-closed verifier self-denies its own live chain.
- OPEN-R6-17: `portfolio-current-write-transfer.v1` and `source_dependency_refs` have
  no published schema/docs.

## Blocking list (must not be claimed in this candidate)

| id | blocker | disposition here |
| --- | --- | --- |
| B-1 | v2 admin/schema paths beyond spec §13 | NOT ADOPTED (candidate stays inside the two paths) |
| B-2 | Owner-Witness trust anchor vs §8/§8.1/§12 | NOT ADOPTED (synthetic harness only; live trust NOT_OBSERVED) |
| B-3 | `AUTHORIZED_DEPENDENCY` new grant channel | KEPT DENY |
| B-4 | `HEAD:<path>` blob binding | CONSTRAINT on P1/P5 implementation |
| B-5 | OPEN-R6-16 self-deny on predecessor grammar | DOCUMENTED; requires Owner grandfathering decision |
| B-6 | no record has `canonical_main_integration_authorized: true` | no integration claimed |
| B-7 | R3 UA-2 source admission + competing shared-path lineages | no source-path admission claimed |
| B-8 | OPEN-R6-11/12/15 are not authority proof | not used as proof |

## What this means for the deliverable

The candidate remains **reviewable but not integrable**: it must preserve exact-path
semantics, keep accepted-dependency admission DENY, keep live Owner trust
`NOT_OBSERVED`, bind exact blob bytes rather than ref/HEAD strings, and must not claim
any cross-root PASS. The two open decisions that need the Owner are
(i) predecessor-packet grandfathering (B-5) and (ii) the exact current-write grant
(see `AUTHORITY_STATUS.md`).
