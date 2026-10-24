# AUTHORITY LEDGER — Root-H Final Closure

All values below were read back from GitHub or from a local repository state that was itself verified against GitHub.
Anything not directly observed is marked `NOT_OBSERVED`.

## 1. Repository and refs

| Item | Value | How observed |
| --- | --- | --- |
| `origin/main` | `17edacbe64983ae284f09a8386377200bf538ec3` | `git ls-remote`, `gh api` |
| admin bootstrap ref | `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` | `git ls-remote` |
| admin bootstrap ref AFTER this Goal | `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` (unchanged) | `git ls-remote` re-check |
| PR #131 head (authorized v2 base) | `9715d57fc898ef5ad35c17d2f14e99904c5b8be4` | `gh api` |
| PR #143 head / tree | `4ae2acf49…` / `f7bf8bfae73581f55f4ce8d5ad578a6ec736c7dc` | `git ls-remote` + `git rev-parse` |
| PR #144 head / tree | `f0e3a9aeb2c55845c11bb9321a7ebbf306d7326e` / `26a8d8fc90e4af480c33539171223185fa3e3333` | `git ls-remote` + `git rev-parse` |
| PR #139 head / tree | `8a6e7a7ba5191f40380205928ed35821983bebe3` / `eb03dad3ca9ec46ab6c6d91e39e4c5971d95df53` | `git fetch origin pull/139/head` |

## 2. Rulesets (observed via `gh api .../rulesets/<id>`)

| Ruleset | id | Enforcement | Rules | Bypass |
| --- | --- | --- | --- | --- |
| `protect-main-canonical` | 23927496 | ACTIVE | deletion, non_fast_forward, pull_request | — |
| `protect-portfolio-trust-integrity` | 25755888 | ACTIVE | deletion, non_fast_forward | none |
| `protect-portfolio-trust-bootstrap` | 25754313 | **DISABLED** | update | Integration 5447523 (always) |

The disabled `update` rule makes a non-force push to the bootstrap ref *mechanically* possible for the authenticated
account. It does **not** make it authorized. The agent did not push to the bootstrap ref.

## 3. Authority mechanism (as implemented in the candidate verifier)

1. `resolve_admin()` resolves the literal constant `CANONICAL_REF = execution/execution-portfolio-20260924-v1/bootstrap`
   via `git rev-parse`. No caller override.
2. `load_authority(commit)` reads `manifest.json`, then the base normalization record named by the manifest, requiring
   exact schema / record_type / status.
3. `current_root(manifest)` matches `manifest.root_slots[*].root_branch` against the **current named git branch**
   (`git branch --show-current`). Detached HEAD yields `NOT_OBSERVED`.
4. `current_authorized(...)` additionally requires: a task packet whose `schema_version`, `root_id`, `root_branch` and
   `goal_id` match the slot; non-empty exact `exclusive_write_paths_or_domains`; `product_paths`/`test_paths`
   narrowing; a positive witness from an `OWNER_AUTHORIZED_ROOT_EXPANSION` record whose `roots[]` entry names the same
   root+branch+goal; and a current-write transfer that does **not** name this root as a predecessor of the path.
5. v2 mutation gate adds an exact `assigned_writer` binding, exact domain-list equality with the slot, and a pinned
   canonical-main observation record whose blob is present in the trust index.

Consequence: a grant is a *manifest-root-slot + task-packet + expansion-record + observation-pin* tuple. All four were
authored and cross-checked, then validated against the real resolver in a throwaway clone.

## 4. A/B resolution proof (synthetic, isolated clone at /tmp, deleted afterwards)

Positive control — canonical ref pointed at the packet commit `f0e3a9aeb`, checked out on the named branch:

```
SOURCE-AUTH admin-commit=f0e3a9aeb2c55845c11bb9321a7ebbf306d7326e
SOURCE-AUTH current-root-identity=RESOLVED:root-h-authorized-final-20261024
SOURCE-AUTH current-write-root=root-h-authorized-final-20261024
SOURCE-AUTH unauthorized-count=0
current_root=(RESOLVED, root-h-authorized-final-20261024)
current_authorized('scripts/verify-workspace.sh')=True
current_authorized('tests/scripts/test_verify_workspace_source_authorization.py')=True
current_authorized('scripts/other-script.sh')=False
current_authorized('scripts/verify-workspace-extra.sh')=False
current_authorized('tests/scripts/test_other.py')=False
current_authorized('src/vip_fvs/source_snapshot.py')=False
current_authorized('src/gate3/refinement.py')=False
```

Negative control — canonical ref at the real current admin commit `621385b4`:

```
current_root=(NOT_OBSERVED, None)
current_authorized('scripts/verify-workspace.sh')=False
current_authorized('tests/scripts/test_verify_workspace_source_authorization.py')=False
```

Interpretation: the packet is exactly sufficient and exactly scoped; **and** nothing is effective today. The full
`scripts/verify-workspace.sh` in the clone exits 1 for unrelated environment reasons (`local branch is not main`,
`origin is unexpected or missing`, reference-pack integrity absent in the clone, `prototype .env.local` absent); those
checks are outside the SOURCE-AUTH sub-report and are recorded here rather than hidden.

## 5. Existing grants that remain live (not revoked, not superseded)

Six pre-existing Root-H slots retain write authority over the same two paths. The new packet claims **no**
exclusivity and revokes nothing. Two slots hold `current_implementation_write_authorized=true` for the same two shared
files:

- `root-h-mutation-base-v2-authorized-20261023` (branch `execution/root-h-mutation-base-v2-20261023-authorized-v1`)
- `root-h-owner-witness-synthetic-20261023-v1` (branch `execution/root-h-owner-witness-synthetic-20261023-v1`, four
  paths including `scripts/root_h_owner_witness.py`)

Reconciling overlapping writers is an Owner decision (OD-11) and was not silently resolved here.

## 6. Facts that must not be treated as authority

- GitHub write access, a verified commit badge, a successful push, or a merged PR.
- The disabled bootstrap ruleset.
- A valid-looking JSON record with an unsigned `issuer_id`.
- A positive `SOURCE-AUTH` result produced against a locally rewritten canonical ref.
- The empty witness registry, or a filled copy of the witness template.

`issuer_id: portfolio-worktree-admin` is a **role label**, not a signature. The only authorizing act in this Goal is the
Owner merging PR #144.
