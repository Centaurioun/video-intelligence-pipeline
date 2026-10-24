# Source Admission and Authority Analysis

Goal: `VIP-IMPL-20261024-B` / instance `VIP-IMP-B-Source-Gate3`
Branch: `implementation/deepseek-pr-closure-20261024-source-gate3`
Base: `17edacbe64983ae284f09a8386377200bf538ec3` (current `origin/main` at Goal start)

This memo records the machine-checked authority state observed for this candidate. It is
the authoritative explanation of why the workspace verifier cannot be reported as PASS.

## 1. Resolver identity

- Runner: `scripts/verify-workspace.sh` (unmodified current-main version; the PR #121
  modification of this file is in the deferred shared-security lane and was **not**
  applied).
- Embedded resolver: the `SOURCE-AUTH-PYTHON BEGIN/END` block in that script.
- Canonical authority ref: `execution/execution-portfolio-20260924-v1/bootstrap`
  = `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` (local ref equals remote ref at
  observation time).
- Manifest: `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`
  at that commit; base authority record blob `9f945a80b45ed16b4ae32f78435992035ba6314c`
  plus amendments 1..19 (blobs `9c4991a7…` … `35139e5f…`).
- Frozen source baseline: `subtree_tree_sha` `581fea73d4fc772e2f3a11d5e450951cbe2793ed`,
  88 paths; post-baseline historical authority covers 66 additional paths.
- The resolver enumerates **only** `src/` (`git ls-files --cached --others
  --exclude-standard -- src`), so `schemas/`, `tests/`, and `docs/` changes are not
  classified by this boundary. Source admission here concerns the new `src` file only.

## 2. Observed classification for this branch

Command:

    cd .worktrees/vip-impl-b-source-gate3 && bash scripts/verify-workspace.sh

Observed output (pre-freeze run, identical after freeze for these keys):

    SOURCE-AUTH admin-commit=621385b48d55e3dde9e5d823d7fdb07afffdd8c1
    SOURCE-AUTH frozen-tree=581fea73d4fc772e2f3a11d5e450951cbe2793ed
    SOURCE-AUTH baseline-paths=88
    SOURCE-AUTH post-baseline-paths=66
    SOURCE-AUTH current-root-identity=NOT_OBSERVED
    SOURCE-AUTH current-write-root=NONE
    SOURCE-AUTH unauthorized-count=1
    SOURCE-AUTH path="src/vip_fvs/source_snapshot.py" class=UNAUTHORIZED

Resolution: the manifest has **no** `root_slots[]` entry whose `root_branch` equals
`implementation/deepseek-pr-closure-20261024-source-gate3`. Consequently
`current_root()` returns `NOT_OBSERVED`/`NONE`, and `current_authorized()` can never be
true for any path on this branch.

Source classification totals on this candidate: 123 `AUTHORIZED_HISTORICAL` (frozen
baseline + post-baseline historical), 0 `AUTHORIZED_CURRENT`, 1 `UNAUTHORIZED`:

| path | class | meaning |
| --- | --- | --- |
| `src/vip_fvs/source_snapshot.py` | `UNAUTHORIZED` | new path added by PR #121 + successor carry; not in frozen baseline and no current branch-scoped grant |
| 123 other `src/**` paths (incl. the 10 other PR #121-modified source files) | `AUTHORIZED_HISTORICAL` | tracked historical source; identity preserved |
| `schemas/vip_fvs/*.json`, `tests/vip_fvs/**`, `docs/**` | not enumerated | outside the source boundary |

The gate was **not** bypassed: the resolver ran, denied, and this denial is published as
an outstanding blocker. Only `src/vip_fvs/source_snapshot.py` requires source admission;
all other changed paths are non-source or already `AUTHORIZED_HISTORICAL`.

## 3. Verifier baseline comparison (inherited vs introduced failures)

Pristine worktree at `17edacbe64983ae284f09a8386377200bf538ec3`:

    bash scripts/verify-workspace.sh  ->  exit 1, 49 PASS, 5 FAIL

Our candidate worktree:

    bash scripts/verify-workspace.sh  ->  exit 1, 49 PASS, 6 FAIL

The five failures below are **inherited from current main** (present byte-identically on
the pristine base) and are not introduced by this candidate:

1. `local branch is not main` — inherent to any PR branch.
2. `Python bootstrap or curation script does not compile` — inherited.
3. `reference-pack source/map integrity check failed` — inherited.
4. `prototype .env.local is absent or not ignored` — inherited local-environment check.
5. `high-confidence secret scan matched file(s): docs/audits/2026-10-08-branch-preservation-recovery-certification.json`
   — inherited tracked-file match on current main; not a credential introduced here.

The one introduced difference is the source-admission failure in section 2:

6. `FAIL  unexpected source file exists outside authorized paths: "src/vip_fvs/source_snapshot.py"`

Therefore: **never report full verifier PASS for this candidate.** The verifier result is
`49 PASS / 6 FAIL`, of which 5 are inherited and 1 is the known source-admission blocker.

## 4. Exact requirements to admit `src/vip_fvs/source_snapshot.py`

The resolver admits a new `src` path only through `current_authorized()`, which requires
all of the following, evaluated against the canonical bootstrap ref
`execution/execution-portfolio-20260924-v1/bootstrap` (not against this PR branch):

1. **Branch-scoped root slot** — a `root_slots[]` entry in the manifest at that ref whose
   `root_branch` is exactly `implementation/deepseek-pr-closure-20261024-source-gate3`
   (or an amended equivalent branch name this candidate is re-pushed to), with a
   `root_id` present in `current_implementation_write_authority.roots[]` that is not
   `HARD_DENIAL` and has `implementation_authorized: true`.
2. **Same-root, same-branch task packet** — `slot.task_packet` must resolve at that ref to
   a packet with `schema_version: execution-root-task-packet.v1`, matching `root_id` and
   `root_branch`, and `exclusive_write_paths_or_domains` covering
   `src/vip_fvs/source_snapshot.py`.
3. **Positive owner witness** — the packet must carry `authorized_by_owner_on` plus an
   `authorization_ref` that resolves at that ref to a
   `portfolio-root-expansion-authorization.v1` / `OWNER_AUTHORIZED_ROOT_EXPANSION` record
   whose `roots[]` names this exact `root_id` + branch (and matching `goal_id` when both
   are set). Alternatively the slot's `gate0_authority.owner_implementation_authorization_blob`
   archetype with a process-authority-index entry of role
   `OWNER_IMPLEMENTATION_AUTHORIZATION`.
4. **Non-widening historical rule** — `historical_presence_confers_write_authority` must
   remain `false`; a historical observation alone never grants current write authority.
5. **Canonical-ref delivery** — all of the above live on the canonical bootstrap ref,
   which is advanced only by the owner/admin authority lane. This implementation lane
   cannot create or publish that grant (and this Goal forbids canonical-main/authority
   mutation).

Alternatives that would also clear the boundary, each requiring Owner authority:

- An owner-authorized **authority-normalization amendment** adding
  `src/vip_fvs/source_snapshot.py` to the derived historical set (frozen baseline or
  post-baseline source) via the canonical ref.
- Re-delivering this candidate commit under the already-authorized branch-scoped root
  `root-g3-source-snapshot-adapter-20261022` (`execution/g3-source-snapshot-adapter-20261022-v1`,
  base `38ab121f6`). R3 already declined that blind-merge route; it is listed for
  completeness, not recommended.

## 5. Root-H lane dependency (exact)

- The two shared paths remain **unmodified** from current main in this candidate:
  `scripts/verify-workspace.sh` and
  `tests/scripts/test_verify_workspace_source_authorization.py`. The PR #121 variants of
  those two files were deliberately excluded (R3 disposition
  `DEFER_TO_SHARED_SECURITY_CONVERGENCE`).
- Root-H (`execution/root-h-mutation-admission-20261023-v1`, head `a7f723670` at
  observation) owns that lane but **cannot self-grant** the source admission above; it
  must obtain the owner-authorized canonical-ref record described in section 4 (or an
  owner-authorized amendment), then re-run the verifier.
- Until that record exists, this candidate's verifier state must be reported as
  `49 PASS / 6 FAIL` with `src/vip_fvs/source_snapshot.py` = `UNAUTHORIZED`, and the
  candidate must not be described as source-admitted or verifier-clean.
