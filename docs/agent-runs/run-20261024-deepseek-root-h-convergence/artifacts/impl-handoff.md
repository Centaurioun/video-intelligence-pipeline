# Root-H P0 convergence — implementation handoff

## Identity

- Repo: `/tmp/rooth-impl` (isolated scratch clone; canonical repo never touched, nothing pushed/merged).
- Branch: `root-h-converged`
- Base: `9715d57fc898ef5ad35c17d2f14e99904c5b8be4` (pr131 = "feat(root-h): publish fail-closed v2 canonical snapshots")
- Head: `1bf4b71c6d036d388078902cb69e81badbc2f604`
- Commits on top of base:
  - `bc66b9b3d` test(root-h): remove shadowed duplicate tests and restore strict guards (H1)
  - `2ae4f2c14` fix(root-h): pin canonical-main provenance and resolve selection source refs (P1)
  - `1bf4b71c6` fix(root-h): make source mutation inventory exhaustive and fail closed (P2 + P3 guard)
- Patch artifact: `/tmp/rooth-impl/root-h-converged.patch` (`git diff origin/main...root-h-converged`, 4057 lines; this includes the pr131 base delta because origin/main is only the merge-base). Diff limited to the convergence work (`pr131..head`) is 386 insertions / 288 deletions across the two paths below.

## Changed paths

- `scripts/verify-workspace.sh`
- `tests/scripts/test_verify_workspace_source_authorization.py`
- (untouched by design: `scripts/root_h_owner_witness.py`, docs, schemas)

## Test command and results

Command:

```
/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rooth-env/bin/python -m pytest tests/scripts/test_verify_workspace_source_authorization.py -q
```

- Baseline on pr131: exit 0, **141 passed**, 159.40s (independent Lead measurement: 141 passed / 159.53s / exit 0).
- After convergence: exit 0, **150 passed**, 133.99s. Net +9 tests (4 P1 regressions, 5 P2/P3 regressions); 14 shadowed duplicate definitions removed (pytest had collected 141 unique names before and after, so no coverage was lost).

TDD evidence recorded during the session (RED before implementation, by temporarily reverting only `scripts/verify-workspace.sh` against the new tests):
- P1: 4 failed (`repointed origin/main`, `unresolvable source ref`, `pinned corpus used`, `missing pin fails closed`) → GREEN.
- P2: 2 failed (`skip-worktree blind spot`, `assume-unchanged blind spot`) → GREEN.

## Per-fix status

### P1 — Immutable canonical provenance (SNAP-04 / R1 H2 / probe I8) — COMPLETED

`scripts/verify-workspace.sh`:

- `_validate_mutation_packet_v1` (~1246-1267): after the existing commit/tree/ancestry checks, the declarative `mutation_base_selection.source_ref` is now *resolved* (`rev-parse --verify <ref>^{commit}` and `^{tree}`) and must equal the recorded `commit_sha` / `tree_sha`. A repointed mutable `refs/remotes/origin/main` yields `Deny("mutation-base selection source ref is repointed")`; an absent ref yields `Deny("mutation-base selection source ref is not resolvable")`. Existing non-ancestor/mismatch messages are unchanged because the new check runs after the ancestor check.
- New `_pinned_canonical_main_base(manifest, admin_commit)` (~1954-1999): derives the non-writer comparison base only from `manifest["root_h_mutation_base_v2"].observations` entries of `record_type == CANONICAL_REF_SNAPSHOT`. Each pin's blob digest must match the immutable admin commit, the observation record must say `observation_type=CANONICAL_REF_SNAPSHOT` / `source_ref=refs/remotes/origin/main` / matching `commit_sha`+`tree_sha`, and all pins must agree on exactly one commit/tree pair. Missing/empty/malformed/disagreeing pins fail closed with `canonical-main comparison base is unavailable`.
- No-root branch of `source_mutation_authorization` (~2001-2030): deleted the mutable `refs/remotes/origin/main^{commit}` fallback. It now uses the pinned corpus base, verifies commit type + pinned tree + ancestry against HEAD, then runs the inventory. The mutable local ref is never read on this path, so repointing it cannot move the admission base.
- v2 canonical-observation path is deliberately unchanged: pinned observations remain the trust anchor (per `test_mutation_v2_pinned_canonical_observation_ignores_later_source_ref_move`).

Tests added (~2985-3100): repointed origin/main rejects current writes; unresolvable selection ref rejects; no-root admission keeps the pinned base when the live ref is repointed to an orphan commit; a nonexistent pinned base fails closed; existing no-root `origin/main`-deleted test now explicitly configures a *missing corpus pin*.

Fixture change: `build_authority(..., canonical_main_pin=True)` now writes a pinned canonical-main observation by default (mirrors the real v2 trust index); `canonical_main_pin=False` models a corpus without a pin; dict overrides model a stale pin. The one v2 fixture that supplies its own trust index still wins.

### P2 — Exhaustive inventory (ADM-11 / probes A1,A2,A8,A16) — COMPLETED

`scripts/verify-workspace.sh`:

- New `_canonical_src_path(raw)` (~1841) shared strict decoder: must start `src/`, strict UTF-8, no absolute/backslash/empty/dot/dotdot parts.
- New `_nul_name_status_paths(args)` (~1855): parses `git diff --name-status -z -M`, validating status tokens (R/C consume two paths), NUL safety, empty-record rejection, and canonical paths.
- New `_nul_flagged_src_paths(args)` (~1887): runs `git ls-files -v -z -- src/`; any tag other than `H` fails closed with `source mutation inventory is blind to an index-flag path: "<path>" (<skip-worktree|assume-unchanged|index-flag>)`. This catches `S` skip-worktree, lowercase assume-unchanged, and any other non-normal index state.
- `_source_mutation_inventory(base)` (~1918-1952): keeps committed/staged/worktree no-renames enumeration, untracked non-ignored and ignored-src enumeration (all `-z`, `-- src/`), adds `-M` rename-aware enumeration for committed and staged layers, and enforces parity: if the rename-aware path set differs from the exhaustive no-renames set, admission fails closed (`source mutation rename-aware inventory disagrees with no-renames`) rather than trusting either view. Renames are therefore evaluated on BOTH sides; staged-only, worktree-deleted-tracked, untracked non-ignored and ignored-under-src are covered; output order stays deterministic (`sorted`).

Tests added (~3150-3200): skip-worktree blind spot, assume-unchanged blind spot, both sides of a committed rename, staged-only + worktree-deleted evaluation.

### P3 — Ignored-artifact scope regression (ADM-14 / probes A11,A12) — COMPLETED (guard only)

Empirical probe on pr131 showed the behavior was already correct: a clean checkout with ignored `docs/.DS_Store` and `tools.pyc` outside `src/` produced `SOURCE-MUTATION-AUTH status=PASS changed-path-count=0 unauthorized-change-count=0`. No behavior change was needed; a permanent regression guard was added (`test_ignored_files_outside_src_do_not_regress_clean_checkout`, ~3216) asserting PASS/0/0 and no "unexpected source file" failure. Ignored files under `src/` deliberately remain admission scope.

### P4 — Exact path/domain matching (ADM-06 / probe A7) — SKIPPED

Not started. Still permissive: legacy `_domain_matches` expands `dir/**` and directory prefixes for historical citations; `_validated_current_write_domains` still allows one terminal `/**`; `current_authorized` ignores `product_paths`/`test_paths`. Making only exact literal paths authorize requires rewriting ~10 authority/mutation fixtures and several expectations (documented during exploration); this was out of the time-box and was left untouched rather than partially changed.

### P5 — Candidate-content safety (F7 / probes A13,A15) — SKIPPED

Not started: no merge-conflict-marker rejection (`<<<<<<<` / `>>>>>>>`), no symlink-escape/domain check for authorized candidate files, and authority loading still aborts on the first malformed record instead of isolating per-record/per-amendment failures. The existing inventory test still accepts an escaping symlink as an inventory entry (~line 3020 region); that is unchanged, not regressed.

### P6 — Strict JSON on the admission path — SKIPPED

Not started: admission parsing still uses plain `json.loads` via `load_json`; duplicate keys, NaN/Infinity, lone surrogates, non-UTF-8 payloads and >1 MiB documents are not rejected by a dedicated strict parser.

### H1 — Test integrity — COMPLETED

- Deleted the 14 shadowed duplicate test definitions that were appended at the end of the suite (previously lines 3668-3936). The earlier (active) definitions are the stricter ones: contiguity check `seen == list(range(1, len(entries) + 1))`, branch negative recheck (checkout of a non-main branch must print `FAIL  local branch is not main` and not the PASS line), and the network ban.
- Network-ban guard was raised to at least main/#130 strictness: the resolver is normalized by removing only the immutable field name `observed_after_fresh_fetch`, then plain `"ls-remote"` and `"fetch"` token bans plus `\bgh\s+repo\b` are asserted (broader than the previously weakened `_run([...` regex).
- No other test was deleted.

## Residual risks / known gaps

1. P4-P6 are open security gaps (see above): wildcard/prefix write-domain grants, `product_paths` not honored, conflict-marker/symlink candidate content not rejected, per-record failure isolation absent, and non-strict JSON admission parsing.
2. New fail-closed behavior is operationally stricter: a real bootstrap authority corpus without `root_h_mutation_base_v2.observations` pins will make every non-writer verifier run FAIL (`canonical-main comparison base is unavailable`). The real `bootstrap-admin` corpus has three agreeing pins (commit `17edacbe6...`, tree `2f44c4da3...`), so this is intended, but it is a behavior change from trusting the mutable ref.
3. P2 index-flag detection fails closed on *any* non-`H` tag under `src/` (including unmerged/removed/other states). This is intentional for ADM-11 but may surface noisy failures in dirty worktrees rather than a specific flag diagnosis.
4. Rename parity adds two extra `git diff` invocations per admission run (minor cost) and relies on Git producing a rename-aware path set identical to the no-renames set; any future divergence fails closed.
5. P3 had no failing behavior to fix on pr131 — it is a guard, so it cannot demonstrate RED.
6. The v2 canonical observation path still trusts the pinned admin record rather than resolving the live ref (intentional per existing v2 test); only the v1 selection and the non-writer base now resolve/pin provenance.
