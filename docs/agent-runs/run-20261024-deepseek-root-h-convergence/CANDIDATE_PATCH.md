# Candidate patch — Root-H mutation admission convergence

Status: **CANDIDATE / NOT APPLIED TO ANY REPOSITORY REF**. Prepared under Goal
`VIP-IMPL-20261024-A` with no owner current-write grant present
(`AUTHORITY_STATUS.md`).

## What this patch is

A minimal, fail-closed repair of the Root-H `SOURCE-MUTATION-AUTH` admission gate built
on PR #131's verifier tree. It is delivered as a text patch plus an isolated local
branch; it is **not** committed to `main`, to PR #131, or to any other published branch.

| item | value |
| --- | --- |
| convergence base | PR #131 head `9715d57fc898ef5ad35c17d2f14e99904c5b8be4` |
| merged-base | `17edacbe64983ae284f09a8386377200bf538ec3` (current `main`) |
| candidate head | `1bf4b71c6d036d388078902cb69e81badbc2f604` (local branch `root-h-converged`) |
| files changed | `scripts/verify-workspace.sh`, `tests/scripts/test_verify_workspace_source_authorization.py` |
| delta vs #131 | +386 / −288 |
| delta vs main | +3592 / −38 (includes the #131 base delta; see `full-proposal-vs-main.patch`) |
| commits | `bc66b9b3d` (test integrity), `2ae4f2c14` (P1), `1bf4b71c6` (P2 + P3 guard) |

Two patch files are published for review and for a future authorized application:

- `candidate-delta-vs-pr131.patch` — the actual convergence change (776 lines, 2 files),
  to be applied **on top of PR #131**.
- `full-proposal-vs-main.patch` — the complete proposal against `main`, for a reviewer
  who wants to read #131's own delta plus this change in one tree.

Apply with `git apply --check` first; the delta patch is generated with `git diff
pr131...root-h-converged`, i.e. it applies to a checkout of #131.

## Fixes implemented

### P1 — immutable canonical provenance (SNAP-04 / ADM-04 / SRC-09)

- A v1 mutation-base packet's `source_ref` is resolved with
  `git rev-parse --verify <ref>^{commit}` and must equal the packet's recorded
  `commit_sha`; the tree is resolved the same way and must equal `tree_sha`.
  A repointed or unresolvable ref is an explicit denial
  (`mutation-base selection source ref is repointed` /
  `mutation-base selection source tree is repointed`) instead of a silent trust in the
  declaration.
- No-root runs no longer read mutable `refs/remotes/origin/main`. The comparison base is
  derived from `CANONICAL_REF_SNAPSHOT` observations in the immutable authority corpus:
  each entry's blob digest is re-verified against the admin commit, the entry and record
  must agree, and all observations must pin exactly one `(commit_sha, tree_sha)` pair.
  Zero or disagreeing pins fail closed.
- Tree identity and ancestry checks are retained on the derived base.

### P2 — exhaustive source-mutation inventory (ADM-11 / FAIL-04)

- `git ls-files -v -z -- src/` is inspected; any index tag other than `H` (for example
  `S` for skip-worktree, `h` for assume-unchanged) fails closed with
  `source mutation inventory is blind to an index-flag path`. A hidden edit can no
  longer make `changed-path-count` read `0`.
- Committed and staged layers are enumerated twice — rename-aware (`-M`) and exhaustive
  (`--no-renames`) — and any disagreement fails closed, so a rename can hide neither the
  source nor the destination side.
- Worktree-deleted-but-tracked, staged-only, untracked non-ignored, and ignored-under-
  `src` paths remain in scope; path bytes are NUL-safe and UTF-8-canonicalized.

### P3 — ignored-artifact scope guard (ADM-14)

Test-only guard ensuring ignored artifacts outside `src/` do not count as source
mutations (behavior measured correct on #131; now pinned by a regression test).

### H1 — test integrity (FAIL-05)

Fourteen shadowed duplicate test definitions removed (each name had an active later
definition; no unique coverage lost). Three guards that PR #131 had weakened relative to
`main`/`#130` are restored at least as strictly: record contiguity/ordinal check, branch
negative recheck, and the breadth of the network-ban assertion (only the immutable field
name `observed_after_fresh_fetch` is normalized away).

## Explicitly NOT implemented in this candidate

- **P4** recursive `/**` and prefix-domain rejection on v2 write paths; `product_paths`
  honoring.
- **P5** candidate-content conflict-marker detection; symlink-escape rejection;
  per-record failure isolation.
- **P6** strict JSON (duplicate keys, NaN/Infinity, lone surrogates, size cap) on the
  admission path — `load_json` is still `json.loads`; the strict helper remains only in
  `scripts/root_h_owner_witness.py`.

These remain open P0 gaps and must be repaired before this patch could be considered
integration-ready. They are declared here rather than silently deferred.

## Owner-authority items that no patch can close

Live Owner trust anchor, accepted-as-mutation-base decisions for real dependencies,
exactly-once consumption, protected clock, persisted checkpoint floor, and the exact
single-writer grant for these two paths. Accepted-dependency admission stays **DENY**.

## Tests

Command (repository-relative, run from the candidate clone root):

```
/worktrees/rooth-env/bin/python -m pytest tests/scripts/test_verify_workspace_source_authorization.py -q
```

| tree | result | wall time |
| --- | --- | --- |
| PR #131 baseline | 141 passed, exit 0 | 159.53 s |
| candidate `1bf4b71c6` | 150 passed, exit 0 | 133.99 s |

TDD RED→GREEN was demonstrated for P1 (4 tests) and P2 (2 tests) by reverting the script
hunks in the test-efficacy lane.

Reproduction prerequisite (TEST-01): three real-corpus tests read
`origin/main` and `origin/execution/execution-portfolio-20260924-v1/bootstrap`, so the
clone must have those local tracking refs (`17edacbe` and `621385b4` respectively).
In a pristine clone without them the suite reports 3 failed / 147 passed with
`fatal: invalid object name 'origin/execution/.../bootstrap'` — that is a fixture
precondition, not a candidate behavior failure.

## Residual risks / open gaps

1. **P4, P5, P6, P0-X1, P0-X2 remain open P0 gaps** (see above). The candidate is
   `NOT_INTEGRATION_READY`.
2. **Sparse-checkout usability (CODE-01):** a `skip-worktree` path outside a
   sparse-checkout cone makes the gate deny. This is the intended fail-closed behavior
   for index-flag-hidden source, but it means sparse checkouts of this repository will
   fail the gate until a path-set-aware rule is designed; documented, not worked around.
3. **No-root base is a pinned corpus base:** when the real corpus carries no
   `CANONICAL_REF_SNAPSHOT` pins the run fails closed; when `main` advances past the
   pinned base, ordinary non-writer runs compare against the older pin (fail-closed but
   noisy). The bootstrap corpus currently has three agreeing pins.
4. **Inventory is intentionally noisy in dirty worktrees:** any uncommitted `src/`
   change is a mutation unless an exact current-write grant covers it.
5. **v2 canonical observation still trusts the pinned admin record** rather than a live
   ref, consistent with the frozen spec (no network, `REMOTE_FRESHNESS=NOT_OBSERVED`);
   P6 strictness on that path is not implemented.
6. **Unrelated workspace state (ENV-01):** the canonical checkout had a pre-existing
   staged test-file change; it is not touched by this candidate or by this Goal.
