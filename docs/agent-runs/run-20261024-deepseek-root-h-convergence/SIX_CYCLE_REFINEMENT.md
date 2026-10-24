# Six-cycle iterative refinement — Root-H convergence

Goal `VIP-IMPL-20261024-A`. Instance `VIP-IMP-A-RootH-Security`.
Base `17edacbe64983ae284f09a8386377200bf538ec3`. Evidence classes per AGENTS.md.

---

## Cycle 1 — Verify candidate identities, authority, dependencies, original failures

**Candidate identity (MEASURED).** Live `git ls-remote` on 2026-10-24 confirms the three
source PRs at their historical heads and all still `OPEN`, `isDraft=true`,
`mergeable=MERGEABLE`, `baseRefOid=17edacbe`:

| PR | head | branch | disposition |
| --- | --- | --- | --- |
| #130 | `a7f7236705835a0477cc03c355ba5f839c23be57` | `execution/root-h-mutation-admission-20261023-v1` | reject as merge base |
| #131 | `9715d57fc898ef5ad35c17d2f14e99904c5b8be4` | `execution/root-h-mutation-base-v2-20261023-authorized-v1` | **convergence base** |
| #132 | `0edb12adac3fdeabc67bcba53112287ee4542b5c` | `execution/root-h-owner-witness-synthetic-20261023-v1` | retain harness behavior only |

**Original failures re-measured (MEASURED).** #130 aborts on the real frozen authority
corpus (`621385b4`) before evaluating any slot: amendment idx 17 carries a predecessor
domain its parser rejects → `current-write transfer predecessor domain is malformed`;
0 per-path `SOURCE-MUTATION-AUTH` lines in five scenarios. #131 and #132 deny the
unauthorized real-corpus scenario correctly; #132's strict-JSON helper is not on the
admission path (`load_json` is plain `json.loads`). `skip-worktree` /
`assume-unchanged` detection is absent from all three verifier sources and empirically
blind on all three. See `EVIDENCE_LOG.md` §E4/E5 and `artifacts/probe-report.md`.

**Authority (MEASURED).** The protected bootstrap ref `621385b4` contains root
expansions, transfer records and task packets only for five other Root-H goals; none
name this Goal, branch, or writer. Per the approved implementation plan Task 0, absent
owner implementation authorization means STOP, do not infer authority. See
`AUTHORITY_STATUS.md`.

**Dependencies.** #121 head `38ab121f`, #128 head `152a89bc`, #129 head `c9702b06`;
none has `canonical_main_integration_authorized: true`. #129 design records are
unpublished (draft PR only).

---

## Cycle 2 — Shared security invariant matrix

Derived from R1's 68 requirement rows plus the frozen spec RH1:
`artifacts/invariant-matrix.md` (human) and `artifacts/invariant-matrix.json`
(machine). Counts: **KEEP 42 · FIX_P0 13 · FIX_P1 2 · DEFER_OWNER_AUTH 9 ·
DENY_BY_DESIGN 2**; target states 57 SATISFIED / 2 PARTIAL / 9 BLOCKED.

The 13 FIX_P0 rows: `ADM-04, ADM-06, ADM-11, ADM-14, SRC-09, SRC-10, SNAP-04, WIT-05,
FAIL-01, FAIL-04, FAIL-05, FAIL-06, FAIL-07`.

Owner-authority BLOCKED rows (no code can close them): `SNAP-10, WIT-01, WIT-02,
WIT-07, WIT-08, WIT-09, WIT-12, WIT-13, BND-01` — live trust anchor,
accepted-dependency acceptance, exactly-once consumption, protected clock/persisted
floor, and the single-writer grant itself.

Deny-by-design preserved: `SNAP-09` (accepted-dependency admission stays hard DENY) and
`WIT-14` (live Owner trust stays `NOT_OBSERVED`).

---

## Cycle 3 — Minimum coherent fail-closed convergence with TDD

Because no current-write grant exists (`AUTHORITY_STATUS.md`), the candidate was
implemented **only** in an isolated `/tmp/rooth-impl` clone that is not a repository
ref. Branch `root-h-converged`, base PR #131 `9715d57fc`, head
`1bf4b71c6d036d388078902cb69e81badbc2f604`. Delta vs #131: **+386/−288 across the two
authorized surfaces and no other path**.

Completed fixes (TDD RED→GREEN proven):

- **P1 — immutable canonical provenance (SNAP-04/ADM-04/SRC-09).** v1 mutation-base
  `source_ref` is resolved to commit+tree and must equal the recorded
  `commit_sha`/`tree_sha`; a repointed or unresolvable ref is an explicit `Deny`. The
  no-root admission base is no longer read from mutable `refs/remotes/origin/main`;
  it is derived from digest-checked, mutually agreeing `CANONICAL_REF_SNAPSHOT` pins in
  the immutable authority corpus (real bootstrap corpus carries three agreeing pins
  `17edacbe…`/`2f44c4da3…`), with tree-identity and ancestry checks.
- **P2 — exhaustive inventory (ADM-11/FAIL-04).** `git ls-files -v -z -- src/` with any
  non-`H` index tag fails closed (skip-worktree and assume-unchanged are never silently
  invisible); rename-aware `-M` vs exhaustive `--no-renames` parity over committed and
  staged layers; staged-only, worktree-deleted-but-tracked, untracked non-ignored, and
  ignored-under-`src` paths all covered; NUL-safe deterministic UTF-8 canonicalization.
- **P3 — ignored-artifact scope guard (ADM-14).** Regression test proving ignored
  artifacts outside `src/` do not count as source mutations (measured already correct on
  #131; guard added so it cannot regress).
- **H1 — test integrity (FAIL-05).** 14 shadowed duplicate test definitions removed
  (no unique coverage lost); three weakened guards restored at least as strict as
  main/#130 (contiguity/ordinal check, branch negative recheck, network-ban breadth —
  only the immutable field name `observed_after_fresh_fetch` is normalized away).

Not implemented in this candidate (documented, not silently claimed):

- **P4** — recursive `/**`/prefix-domain rejection and `product_paths` honoring.
- **P5** — candidate-content conflict-marker detection, symlink-escape rejection,
  per-record failure isolation.
- **P6** — strict JSON (duplicate keys/NaN/surrogates/size) on the admission path.

Test result (MEASURED, independent re-run by the root in `/tmp/rooth-impl`):
`pytest tests/scripts/test_verify_workspace_source_authorization.py -q`
baseline #131 **141 passed / exit 0** (~159s) → candidate **150 passed / exit 0**
(~134s). Artifacts: `artifacts/candidate-delta-vs-pr131.patch`,
`artifacts/full-proposal-vs-main.patch`, `artifacts/impl-handoff.md`.

---

## Cycle 4 — Synthetic, adversarial, and frozen-corpus regression tests

Independent probe lane measured PR #131 baseline and the same probes against the
candidate. Baseline (all `DEFECT_PRESENT` on #131): A1 skip-worktree, A2
assume-unchanged, canonical-main committed mutation erased by repointing
`refs/remotes/origin/main`, A13 merge-conflict markers, A15 symlink escape, A8b
authorized rename out of `src`. Correct on #131: ordinary worktree/committed
detection, canonical-main deletion fail-closed, v2 wildcard rejection, ignored-artifact
handling, unauthorized rename, v2 observation pinning by design.

Frozen-corpus compatibility (#130 fails operationally; #131/#132 classify correctly)
was re-measured on the real `621385b4` corpus rather than trusted from the prior report.
Cross-check matrix is in `artifacts/probe-report.md`.

---

## Cycle 5 — Cross-root #121/#128/#129 compatibility review

See `CROSS_ROOT_CONTRACT_STATUS.md` and `artifacts/crossroot-report.md`. Key outcomes:
#129 design records remain unpublished and its v2 admin/schema-path and trust-anchor
extensions conflict with the frozen spec §13/§8/§12; #121 source admission remains an
authority-record act (§6 UA-2), not a verifier edit; #128 WP-E exact-path refinements
are convergent while `AUTHORIZED_DEPENDENCY`, HEAD-blob binding, and the OPEN-R6-16
predecessor-grammar self-deny remain blocking decisions for integration. No regression
was introduced by the candidate for these constraints; the candidate stays inside the
two authorized paths and keeps accepted-dependency admission DENY.

---

## Cycle 6 — Independent review of the frozen candidate and authority claims

Independent reviewer lane (`frozen-reviewer`) received the frozen patch, the review
clone, the test suite, and the published evidence documents, with instructions to
(i) enumerate fail-open paths and weakened checks, (ii) prove test efficacy by reverting
the script hunks, (iii) re-measure A1/A2/A5/A13/A15/A8b on the candidate, (iv) check
that skipped fixes are honestly declared, and (v) audit the authority-status and
cross-root claims.

Verdict: **ACCEPT_WITH_REQUIRED_REVISIONS** — no code BLOCKER; one MAJOR
documentation overclaim plus minor documentation fixes, all applied before delivery.
Full record: `artifacts/frozen-review.md`; summary in `FINAL_REPORT.md` §Cycle 6.

Measured by the reviewer:

- Code diff is exactly +386/−288 (verifier +176/−13), all hunks inside the two intended
  regions; no new authority reference, no new swallowed exception, no unrelated check
  altered, **no fail-open path introduced**.
- Test efficacy by reverting script hunks: candidate tests on the #131 verifier gave
  **6 failed / 3 passed** (RED); restored verifier gave **9 passed** (GREEN). P1 4/4 and
  P2 2/5 new tests proven regression-sensitive (the other three are regression guards).
- Probe deltas on the candidate: A1 skip-worktree, A2 assume-unchanged, A5/A24 committed
  mutation with repointed `origin/main`, and A5d missing v1 ref all now **DENY** (were
  `PASS` on #131); A13 conflict markers, A15 symlink, A8b rename-out, A7 wildcards
  unchanged from #131 (open P4/P5 scope). No `DENY → PASS` regression anywhere.
- H1 verified: #131 had 155 test definitions / 141 unique / 14 shadowed duplicates; the
  removed block is exactly those 14, no unique coverage lost; the three restored guards
  are at least as strict as `main`.
- Real frozen corpus re-measured: exactly three agreeing `CANONICAL_REF_SNAPSHOT` pins
  (`17edacbe` / tree `2f44c4da3`), record blobs `c9e09123`, `732006fa`, `bd33fbe1` all
  match their computed hashes.

Required revisions raised and disposition:

| id | severity | disposition |
| --- | --- | --- |
| DOC-01 invariant matrix implied as-built status for P4/P6/P0-X1/P0-X2 | MAJOR | FIXED — matrix retitled as TARGET scope, six rows marked `TARGET_ONLY`, as-built section added (md + json) |
| DOC-02 authority table attributed task-packet writer fields to the transfer record | MINOR | FIXED — source column added; successor packet's four exclusive paths / two product paths documented |
| DOC-03 cycle-6 text referenced not-yet-existing documents | MINOR | FIXED — `FINAL_REPORT.md` and `artifacts/frozen-review.md` now exist |
| DOC-04 "published" artifacts were untracked at review time | MINOR | FIXED — wording states committed on the report branch, never part of the patch |
| CODE-01 sparse-checkout `skip-worktree` outside the cone now fails closed | MINOR | ACKNOWLEDGED — correct fail-closed behavior; usability residual documented in `CANDIDATE_PATCH.md` |
| TEST-01 candidate suite needs local `origin/main` and bootstrap refs | MINOR | ACKNOWLEDGED — prerequisite documented (3 real-corpus tests fail in a pristine clone otherwise) |
| ENV-01 unrelated staged test-file change in canonical checkout | NIT | ACKNOWLEDGED — pre-existing workspace state, not touched |

No reviewer objection required a code change, and no objection was rejected.
