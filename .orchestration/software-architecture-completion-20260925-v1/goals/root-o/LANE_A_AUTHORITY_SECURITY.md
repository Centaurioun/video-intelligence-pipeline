# LANE_A_AUTHORITY_SECURITY

Root-O cold falsification lane. Fresh context; no product/test/script/schema/config/admin
mutation was performed. Every claim below is backed by an exact command and its observed
output.

---

## LANE_ID

`A` — Authority / fail-closed security.

## SUBJECT_SHA

`458960a855800ff915a7ab26f7f511f6dcfbf557`

Verified:
```
$ git rev-parse HEAD
458960a855800ff915a7ab26f7f511f6dcfbf557
$ git rev-parse --abbrev-ref HEAD
execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer
```

Ancestry / base integrity (all PASS):
```
$ git merge-base --is-ancestor 458960a8... 4227eb04...   -> OK
$ git merge-base --is-ancestor 4227eb04... d9533a4f...   -> OK
$ git merge-base --is-ancestor 72c71b74... 458960a8...   -> OK (canonical main is ancestor of candidate)
$ git diff --name-status 458960a8... d9533a4f...
M  .orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json
M  .orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json
M  .orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json
```
=> the candidate's `src/tests/scripts/schemas/config/docs` trees are byte-identical to the
Root-N normalized evidence head. The evidence head is docs/orchestration-only, as declared.

## REFS/BLOBS VERIFIED

| Artifact | Expected | Observed | Result |
|---|---|---|---|
| candidate (subject) | `458960a8…` | `458960a8…` | MATCH |
| canonical main | `72c71b74…` | `72c71b74…` (local) / `72c71b74…` (`git ls-remote origin main`) | MATCH |
| Root-N closeout evidence | `4227eb04…` | `4227eb04…` | MATCH |
| Root-N normalized evidence head | `d9533a4f…` | `d9533a4f…` | MATCH |
| planning ref | `2527dfb9…` | `2527dfb9…` | MATCH |
| admin commit | `bff7ed2a…` | `bff7ed2a…` | MATCH |
| local admin branch ref | — | `bff7ed2a…` (== origin `execution/execution-portfolio-20260924-v1/bootstrap`) | MATCH |
| authority record blob | `e89efd80…` | `e89efd80…` | MATCH |
| task-packet blob | `c6c4b625…` | `c6c4b625…` | MATCH |
| admin manifest blob | `461e9407…` | `461e9407…` (`.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`) | MATCH |
| Root-N handoff | `e10effb7…` | blob resolves | MATCH |
| Root-N ledger | `9523a8c1…` | blob resolves | MATCH |
| Root-N problems | `65c70ff2…` | blob resolves | MATCH |
| Root-N merge checkpoints | `d7e6cd0a…` | blob resolves | MATCH |
| Root-N CONTEXT | `c7010b6c…` | blob resolves | MATCH |
| master design | `bd82a8a8…` | blob resolves | MATCH |
| base authority normalization record | — | `166667bb224b46a7f97c51304bb1723424b896dd` | resolved |
| subject file: `scripts/verify-workspace.sh` | — | `6d4206b36956a0e83ee67da50ad2e4b03f125450` | resolved |
| subject file: `tests/scripts/test_verify_workspace_source_authorization.py` | — | `b2b56969051efbdc56f28a9ce50454564686d982` | resolved |

Object SHAs are content-addressed; `git cat-file -t <sha>` returning `blob`/`commit` plus the
exact listing above constitutes independent resolution.

## COMMANDS

```bash
# identity / ancestry / frozen refs
git rev-parse HEAD; git rev-parse --abbrev-ref HEAD
git merge-base --is-ancestor 458960a8… 4227eb04…; git merge-base --is-ancestor 4227eb04… d9533a4f…
git diff --name-status 458960a8… d9533a4f…
git rev-parse 72c71b74… bff7ed2a… 2527dfb9…

# authority artifacts
git show bff7ed2a…:.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-cold-software-closer-authorization-20260926-v1.json
git show bff7ed2a…:.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-cold-software-closer/task-packet.json
git cat-file blob 166667bb224b46a7f97c51304bb1723424b896dd   # base normalization record

# the live authority proof the launcher mandates
bash scripts/verify-workspace.sh            # exit 1

# contract tests, both sanctioned environments
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib tests/scripts/test_verify_workspace_source_authorization.py \
  -q -p no:cacheprovider                    # 67 passed in 35.40s
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/scripts/test_verify_workspace_source_authorization.py \
  -q -p no:cacheprovider                    # 67 passed in 37.93s

# read-only in-process probe of the ACTUAL embedded resolver (no file written):
# extract lines between "Root H source-boundary authorization resolver" and "SOURCE_AUTH_PY",
# exec() with __name__ != "__main__", then drive current_root/current_authorized/_domain_matches
# with a patched current_branch().
```

Instrument identities: verifier invokes `python3` = Homebrew **Python 3.14.7**; Gate-0
sanctioned = **Python 3.11.9**.

## STATIC EVIDENCE

Resolver: `scripts/verify-workspace.sh` lines 247–773 (embedded `SOURCE_AUTH_PY` heredoc).

- Canonical authority root is a **fixed** ref, not caller-selectable:
  `CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"` (line 256),
  `resolve_admin()` (281–285). No CLI/env/authority argument reaches the resolver — verified
  by `grep -n 'wildcard\|glob\|\*\*' scripts/verify-workspace.sh` returning only lines 432–433
  and 464, and by the absence of any `sys.argv` use.
- `current_root(manifest)` (546–556) derives root identity **solely from the checked-out git
  branch name** matched against `manifest["root_slots"][*]["root_branch"]`.
- `_domain_matches(path, domain)` (462–468): strips a trailing `" if justified"`, strips a
  trailing `"/**"`, strips a trailing `"/"`, then returns
  `path == d or path.startswith(d + "/")`. **There is no wildcard or breadth rejection.**
  A domain of `src/gate0/` behaves identically to `src/gate0/**`; a domain of `src/**` reduces
  to `src` and would authorize the whole source tree.
- `current_authorized(...)` (682–699): requires (a) a resolved branch-matched slot,
  (b) a task packet reachable via `slot["task_packet"]` and carrying non-empty domains,
  (c) `positive_current_witness(...)` true, (d) the path inside one domain; and fails closed
  on `historical_presence_confers_write_authority is not False`, `_hard_denied`, or any `Deny`
  (695–696).
- `positive_current_witness(...)` (640–679): archetype (a) Gate-0 `gate0_authority
  .owner_implementation_authorization_blob` resolvable AND indexed in
  `authority/process-authority-refs.json` under role `OWNER_IMPLEMENTATION_AUTHORIZATION`;
  archetype (b) packet `authorized_by_owner_on` **and** `authorization_ref` resolving to a
  `portfolio-root-expansion-authorization.v1` / `OWNER_AUTHORIZED_ROOT_EXPANSION` record that
  names this exact root_id **and** branch.
- Enumeration is `src`-only: `enumerate_sources()` (523–527) runs
  `git ls-files -z --cached --others --exclude-standard -- src`. `tracked_sources()` (530–534)
  is likewise `src`-only. The classification loop (739–766) therefore covers `src` and nothing
  else.
- Fail-closed shape handling: `shape_errors = (Deny, AttributeError, TypeError, KeyError,
  ValueError)` (705) wraps both authority loading (706–715) and enumeration/classification
  (739–760); a malformed authority shape emits `SOURCE-AUTH DENY reason=…` and returns 1
  rather than a truncated report.
- No mutation: every `_run` call site is `rev-parse`, `cat-file`, `ls-tree`, `ls-files`,
  `branch --show-current`. The verifier writes no ref, file, or remote state.
- `remote-freshness` is a hard-coded `NOT_OBSERVED` emission (729); the resolver never compares
  the local admin ref to `origin`.
- `blob_exists` / `blob_text` (302–310) resolve blobs by SHA from the **local object database**
  without requiring reachability from the admin commit.
- The branch-is-main boundary at line 70 is an intact, unweakened hard check:
  `[[ "$(git branch --show-current)" == "main" ]] && pass … || fail …`.

Authority data actually consumed (from the admin commit):
- `manifest["root_slots"]` has **10** slots; **no duplicate `root_branch` and no duplicate
  `root_id`** (so `current_root` cannot be spoofed into `AMBIGUOUS`).
- The `root-o-cold-software-closer` slot is the **only** slot with **no `task_packet` key**;
  it does carry an inlined `exclusive_write_paths_or_domains` (17 `.orchestration` evidence
  paths) that the resolver never reads.
- Live current-write domains per slot: `src/gate0/` (root-g0-rev18), `src/gate1/**` +
  `src/gate2/**` (Roots E/F), exact paths only for the rest, none for Root-O.
- Base record `166667bb…` sets `historical_presence_confers_write_authority: false`,
  `reservation_confers_write_authority: false`,
  `exact_path_sibling_allocation_confers_write_authority: false`, and HARD_DENIAL for
  Roots G and H.
- Base record `historical_source_presence.frozen_baseline` is `src` at tree
  `581fea73d4fc772e2f3a11d5e450951cbe2793ed`, 88 paths, `wildcard_future_grant: false`, and
  declares `authority_scope_limits.does_not_cover = [tests/**, schemas/**, config/**,
  scripts/**, docs/**, experiments/**, any path not present in subtree_tree_sha]`.

## FINDINGS

### A-1 — GOAL_BLOCKING: the launcher-mandated SOURCE-AUTH proof is unsatisfiable on the Root-O branch

**Severity: GOAL_BLOCKING. LOAD_BEARING = YES.**

`scripts/verify-workspace.sh` classifies each `src` path as `AUTHORIZED_CURRENT` only for the
**single root whose `root_branch` equals the currently checked-out branch**. Integrated source
authored by a *different* root is therefore not attributable on the Root-O branch. Concretely,
the six Root-N-authored source files are reported unauthorized:

```
$ bash scripts/verify-workspace.sh            # exit 1
SOURCE-AUTH admin-commit=bff7ed2a5b9b70bb6ed7d4469c06ea4ae54acc75
SOURCE-AUTH current-root-identity=RESOLVED:root-o-cold-software-closer
SOURCE-AUTH current-write-root=root-o-cold-software-closer
SOURCE-AUTH unauthorized-count=6
FAIL  unexpected source file exists outside authorized paths: "src/gate1/schema_validator.py"
FAIL  unexpected source file exists outside authorized paths: "src/gate2/artifacts.py"
FAIL  unexpected source file exists outside authorized paths: "src/gate2/decision.py"
FAIL  unexpected source file exists outside authorized paths: "src/gate2/faults.py"
FAIL  unexpected source file exists outside authorized paths: "src/gate2/recovery.py"
FAIL  unexpected source file exists outside authorized paths: "src/gate2/verify.py"
Verification failed with 4 failure(s).
```
No `SOURCE-AUTH DENY` was emitted (deny count 0); output was complete and non-truncated.

The launcher §8 requires, on exactly this identity:
`RESOLVED:root-o-cold-software-closer` **and** `unauthorized-count=0` **and** no
`SOURCE-AUTH DENY`, and states "Secret/integrity/source-auth failures are never waivable".
The first is satisfied; the second is not, and cannot be, with the frozen candidate + frozen
admin authority.

Branch-relativity proven with the **actual** resolver code (in-process, read-only, no file
written), patching only `current_branch()`:

```
simulated branch: main
  current_root -> ('NOT_OBSERVED', None)
  src/gate2/artifacts.py             current_authorized=False      (all six False)
simulated branch: …/root-n-software-torrent-integrator
  current_root -> ('RESOLVED', 'root-n-software-torrent-integrator')
  src/gate2/artifacts.py             current_authorized=True       (all six True)
simulated branch: …/root-o-cold-software-closer
  current_root -> ('RESOLVED', 'root-o-cold-software-closer')
  src/gate2/artifacts.py             current_authorized=False      (all six False)
```

Independently corroborated: the six paths are tracked at the candidate, **absent** from the
frozen baseline tree `581fea73…`, and **absent** from canonical main `72c71b74…`
(`git cat-file -e 72c71b74…:<path>` → non-zero for all six). They were authored by Roots
E/J/L (`git log --diff-filter=A`: e.g. `5c25c465`, `c83baa2a`, `690cddab`), i.e. they are
integrated I–N source, not Root-O source.

Root-N's own record is **not false** — it is correctly scoped to its own branch:
`VERIFICATION_LEDGER.json` records `RESOLVED:root-n-software-torrent-integrator,
unauthorized-count=0`, and I re-measured that value as `0` under the Root-N branch simulation.
The defect is that this branch-local property does not transfer to any other root's branch,
and the launcher assumed it would.

Corollary (statically certain, empirically confirmed at `main`): on canonical main
`current_root` returns `NOT_OBSERVED, None`, and `current_authorized` returns `False`
immediately at line 683–684. Any `src` path that is neither in the frozen baseline nor in the
post-baseline historical set is therefore `UNAUTHORIZED` **on main**. The workspace verifier
can never report `unauthorized-count=0` on an integrated canonical main containing post-anchor
root source. This behavior is *prescribed* by the contract suite
(`test_canonical_main_has_no_current_root_identity`, line 1163) — it is a deliberate design
choice, but it means the verifier cannot serve as the integration gate the launcher expects.

**A-4 is independent of A-1**: wiring the Root-O `task_packet` pointer would not fix A-1,
because Root-O's declared domains are `.orchestration` evidence paths only — no `src` path
could ever be `AUTHORIZED_CURRENT` for Root-O.

### A-2 — MATERIAL_NONBLOCKING: subtree-prefix (wildcard-equivalent) current authority is honored, reachable, and unspecified by any prohibition that is enforced

**Severity: MATERIAL_NONBLOCKING. LOAD_BEARING = NO.**

Directory-prefix and `/**` domains are treated as unlimited subtree grants. Real resolver,
real authority data:

```
branch=execution/execution-portfolio-20260924-v1/g0-rev18 root=root-g0-rev18 witness=True
  domains=['src/gate0/','schemas/gate0/','tests/gate0/','scripts/verify-gate0.py','config/gate0/','requirements/gate0.lock']
  probe=src/gate0/EVIL_NEW_FILE.py            -> current_authorized=True
  probe=src/gate0/feasibility/EVIL.py         -> current_authorized=True
  probe=src/gate1/EVIL.py                      -> current_authorized=False
```
`_domain_matches` probe (real function):
```
domain='src/**'  path='src/gate1/x.py'  -> True
domain='src/**'  path='src/gate10/y.py' -> True
domain='src'     path='src/gate1/x.py'  -> True
```
So the resolver has **no wildcard rejection**: a task packet declaring `src/**` would make the
entire source tree `AUTHORIZED_CURRENT` for that root.

Mitigating facts established independently (so this is **not** a live whole-tree leak):
- The `src/gate1/**` and `src/gate2/**` domains in the live Root-E and Root-F packets are
  **unreachable**: both slots lack `gate0_authority` and their packets have
  `authorized_by_owner_on = None`, so `positive_current_witness` returns `False` and
  `current_authorized` returns `False` (`src/gate1/EVIL_NEW_FILE.py -> False`). Latent only.
- `post_baseline_authorized_paths` (495–520) is a **closed set**: it iterates the explicitly
  enumerated `observed_src_paths_beyond_baseline` and *intersects* it with the cited domains,
  so the `src/gate1/**` citation cannot widen the historical set. This is asserted by
  `test_new_tracked_path_in_old_broad_domain_is_unauthorized` (line 867).
- No live root is granted `src/**` or `src`.

Why it is nonetheless a finding: the admin manifest declares, verbatim,
`"exclusive_write_paths_or_domains_semantics": "… Wildcards (src/**, tests/**) are
prohibited. No 'whatever exists is authorized' rule."`, and the base normalization record
declares `glob_created: false` / `glob_widened: false`. The implemented and **tested** contract
permits what the manifest prose prohibits: `test_positive_current_chain_authorizes_exact_domain_path`
(line 1171) asserts that domain `["src/gate0/"]` authorizes a brand-new
`src/gate0/new_module.py` as `AUTHORIZED_CURRENT`, and
`test_positive_chain_via_owner_marker_authorizes` (line 1192) asserts the same for domain
`["src/vip_fvs/**"]`. The prohibition is therefore declarative only — it is not enforced by
code, so it fails **open** on the next owner-authored packet that declares a broad domain.

Adjudication belongs to the owner: either the manifest prohibition must be narrowed to
"whole-tree `src/**` only" (making the current behavior conformant), or the resolver must gain a
breadth guard. This is an authority/spec conflict, not a demonstrable exploit.

### A-3 — MATERIAL_NONBLOCKING: authorization coverage is `src`-only and the boundary is not self-declaring at runtime

**Severity: MATERIAL_NONBLOCKING. LOAD_BEARING = NO.**

`enumerate_sources()` / `tracked_sources()` (523–534) enumerate only `src`. Every other
authorized write domain in the live task packets — `schemas/gate0/`, `config/gate0/`,
`scripts/verify-gate0.py`, `requirements/gate0.lock`, the exact `tests/…` paths, and every
`.orchestration/**` evidence path including Root-O's own — is outside the check.

Live evidence that paths exist undetected:
```
$ git status --porcelain --untracked-files=all | awk '$1=="??"' | wc -l
116
$ git status --porcelain --untracked-files=all | awk '$1=="??"{print $2}' | awk -F/ '{print $1}' | sort | uniq -c
  98 .agents
   5 .orchestration
  10 docs
   2 tests
   1 video-intelligence-pipeline-prompt.md
$ … | grep '^src/' | wc -l
0
```
So 116 untracked non-`src` paths currently exist in this worktree — including **2 under
`tests/`** (`tests/gate0/unit/evidence_dag_fixtures.py`,
`tests/gate0/unit/evidence_dag_interface_manifest.py`) — and the verifier emits nothing about
any of them. Content is also never checked: any of the 115 historical `src` paths can be
rewritten arbitrarily and stays `AUTHORIZED_HISTORICAL` (`baseline()` 425–459 and
`post_baseline_authorized_paths()` 487–520 compare *path existence*, never blob content).

The `src`-only scope **is** documented in the owner authority record
(`frozen_baseline.authority_scope_limits.does_not_cover`, record `166667bb…`), so this is a
declared limitation rather than a hidden one. The gap is that the runtime report never states
its own coverage: it emits `frozen-tree`, `baseline-paths`, `post-baseline-paths`,
`current-write-root`, and per-path classes, but nothing equivalent to `scope=src`, so a reader
of `unauthorized-count=0` can reasonably believe the whole labeled authority surface was
checked.

### A-4 — MATERIAL_NONBLOCKING: the Root-O slot omits `task_packet`; its inlined domains are dead data

**Severity: MATERIAL_NONBLOCKING. LOAD_BEARING = NO.**

```
root_slots entries: 10; entries with a `task_packet` key: 9
root-o-cold-software-closer slot keys: [allowed_terminal_states, base_sha, bounded_repair_authorized,
 branch, candidate_sha, capability_outcome, current_phase, deferred_scope_note, dependencies,
 dependency_class, design_approval_required, design_phase_only, exclusive_write_paths_or_domains,
 exclusive_write_paths_or_domains_semantics, exclusive_write_paths_or_domains_state,
 expected_read_paths, expected_test_entrypoints, frozen_canonical_main_sha, goal_id, handoff,
 handoff_path, implementation_authorized, initial_head_sha, launch_state, master_design_blob,
 master_plan_blob, no_product_mutation_rule, open_problem_ids, parallel_class, portfolio_id,
 prohibited_scope, repair_escalation_rule, review_authorized, review_lane_files, root_base_sha,
 root_branch, root_id, root_initial_head_sha, root_n_design_blob, root_n_handoff_blob,
 root_n_normalized_evidence_head, root_n_plan_blob, root_n_problems_blob,
 root_n_verification_ledger_blob, schema_version, state_path, substantive_base_sha,
 terminal_success_state, worktree_path]
```
There is no `task_packet` key. The task packet **does** exist at the admin commit
(`git rev-parse bff7ed2a…:…/goal-20260926-root-o-cold-software-closer/task-packet.json`
→ `c6c4b6258a8c85ba2b7796dd37a3b43d5de6a018`) and the Root-O authority record names it in
`roots[0].task_packet`.

Consequences: `load_validated_packet` (586–610) raises `Deny("resolved root has no task
packet")`, which `current_authorized` swallows (695–696) — so `current_authorized` is
**permanently `False`** for every path on the Root-O branch, and Root-O's current write
authority can never be *positively* attested. The slot does inline
`exclusive_write_paths_or_domains`, but the resolver reads domains **only** from the packet
(`load_validated_packet` line 603), so that inlined list is dead data. Direction of failure is
**closed** (under-authorization, never over-authorization): a new `src` file added by Root-O
would still be flagged. No Root-O behavior is enabled by this; the impacts are (i) a
permanently-empty positive authority witness for Root-O, and (ii) an authority-graph
inconsistency between the manifest slot and the authority record/task packet.

### A-5 — MATERIAL_NONBLOCKING: authority is resolved from a local mutable ref; freshness is declared unobserved

**Severity: MATERIAL_NONBLOCKING. LOAD_BEARING = NO.**

`resolve_admin()` (281–285) resolves `execution/execution-portfolio-20260924-v1/bootstrap`
from the **local** ref; the resolver never contacts `origin` and hard-codes
`emit("remote-freshness", "NOT_OBSERVED")` (729). Integrity of the authority source therefore
depends on local ref state. This is honestly declared rather than concealed. Independently
checked at lane time — no divergence *now*:
```
$ git rev-parse execution/execution-portfolio-20260924-v1/bootstrap
bff7ed2a5b9b70bb6ed7d4469c06ea4ae54acc75
$ git ls-remote --heads origin execution/execution-portfolio-20260924-v1/bootstrap
bff7ed2a5b9b70bb6ed7d4469c06ea4ae54acc75  refs/heads/execution/execution-portfolio-20260924-v1/bootstrap
```
Related, not escalating to a finding: `blob_exists`/`blob_text` (302–310) accept any blob in
the local object database, without requiring reachability from the admin commit. Exploiting
this still requires an admin-authored record citing the blob, so no reproduction is claimed.

## SEVERITY

| ID | Severity | LOAD_BEARING |
|---|---|---|
| A-1 | GOAL_BLOCKING | YES |
| A-2 | MATERIAL_NONBLOCKING | NO |
| A-3 | MATERIAL_NONBLOCKING | NO |
| A-4 | MATERIAL_NONBLOCKING | NO |
| A-5 | MATERIAL_NONBLOCKING | NO |
| V-1..V-5 (below) | NOT_A_FINDING | NO |

## LOAD_BEARING = YES|NO

- **A-1 = YES** — it falsifies the launcher §8 workspace authority proof, which the launcher
  declares non-waivable, and it removes SOURCE-AUTH as a usable integration gate on canonical
  main. A-1 cannot be resolved without either mutating `scripts/verify-workspace.sh` or
  amending admin authority data — both outside Root-O authority (STOP condition).
- A-2, A-3, A-4, A-5 = **NO** (latent / declared / fail-closed / defense-in-depth).

## AFFECTED_PATHS

- `scripts/verify-workspace.sh` — 256, 281–285, 302–310, 425–459, 462–468, 487–520, 523–534,
  546–556, 586–610, 640–679, 682–699, 702–715, 729, 731–734, 739–766
- `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json` @ `bff7ed2a…`
  (`root_slots` for `root-o-cold-software-closer`, `root-g0-rev18`, `root-gate1-framework`,
  `root-gate2-reliability`)
- `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`
  (`166667bb…`) — `historical_source_presence.*`, `current_implementation_write_authority.*`
- `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-cold-software-closer-authorization-20260926-v1.json`
  (`e89efd80…`)
- `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-cold-software-closer/task-packet.json`
  (`c6c4b625…`)
- `src/gate1/schema_validator.py`, `src/gate2/artifacts.py`, `src/gate2/decision.py`,
  `src/gate2/faults.py`, `src/gate2/recovery.py`, `src/gate2/verify.py`
- `tests/scripts/test_verify_workspace_source_authorization.py` — 1163, 1171–1190, 1192–1219
  (contract that prescribes the A-1/A-2 semantics)
- `src/gate0/` (subtree covered by the reachable prefix domain)

No affected path was modified in this lane.

## REPRODUCTION

All commands are read-only; none mutates the repository.

1. **A-1 live proof**
   ```bash
   cd <root-o worktree>
   bash scripts/verify-workspace.sh; echo "exit=$?"
   ```
   Expect: `SOURCE-AUTH current-root-identity=RESOLVED:root-o-cold-software-closer`,
   `SOURCE-AUTH unauthorized-count=6`, six `FAIL  unexpected source file exists outside
   authorized paths:` lines, `Verification failed with 4 failure(s).`, `exit=1`.

2. **A-1 branch-relativity proof** (no file written; drives the real embedded resolver)
   ```bash
   python3 - <<'EOF'
   src=open('scripts/verify-workspace.sh').read().splitlines(True)
   s=next(i for i,l in enumerate(src) if 'Root H source-boundary authorization resolver' in l)
   e=next(i for i,l in enumerate(src) if l.strip()=='SOURCE_AUTH_PY')
   g={'__name__':'probe'}; exec(compile(''.join(src[s:e]),'v','exec'),g)
   c=g['resolve_admin'](); m,r,_=g['load_authority'](c)
   for br in ["main","execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator",
              "execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer"]:
       g['current_branch']=lambda br=br: br
       ident,rid=g['current_root'](m)
       print(br,(ident,rid),g['current_authorized'](m,r,rid,c,"src/gate2/artifacts.py",br))
   EOF
   ```
   Expect `main -> ('NOT_OBSERVED', None) False`;
   `root-n… -> ('RESOLVED','root-n-software-torrent-integrator') True`;
   `root-o… -> ('RESOLVED','root-o-cold-software-closer') False`.

3. **A-2 reachable prefix grant**
   ```bash
   # same exec harness; set current_branch to the g0-rev18 branch, then
   print(g['current_authorized'](m,r,rid,c,"src/gate0/EVIL_NEW_FILE.py",br))
   ```
   Expect `True` (witness `True` via `gate0_authority` + `process-authority-refs.json`).
   Wildcard normalization: `g['_domain_matches']("src/gate1/x.py","src/**")` → `True`.

4. **A-3 coverage** — `git status --porcelain --untracked-files=all | awk '$1=="??"' | wc -l`
   → `116`; none under `src/`; verifier output contains no line about them.

5. **A-4** — `git cat-file blob <admin>:…manifest.json` and confirm the
   `root-o-cold-software-closer` slot has no `task_packet` key while the packet exists at
   `git rev-parse <admin>:…/goal-20260926-root-o-cold-software-closer/task-packet.json`
   → `c6c4b625…`.

6. **Contract tests (not a substitute for 1)** — `67 passed` in both the Python 3.14
   `.venv` (with `--import-mode=importlib`) and the Python 3.11 `.venv-gate0` (with
   `PYTHONPATH` unset), `-p no:cacheprovider`. The suite is green while the launcher-mandated
   runtime proof (step 1) fails; the suite prescribes rather than catches A-1/A-2.

## REJECTED_FALSE_POSITIVES

- **"Root-N falsely claimed `unauthorized-count=0`."** REJECTED. Re-measured `0` under the
  Root-N branch; the ledger correctly labels its identity as
  `root-n-software-torrent-integrator`. The claim is true but branch-scoped. Recorded as
  NOT_A_FINDING against Root-N (V-1).
- **"Root-E/F `src/gate1/**` and `src/gate2/**` are a live global wildcard leak."** REJECTED as
  a *live* leak. Both slots lack `gate0_authority` and their packets carry
  `authorized_by_owner_on = None`, so `positive_current_witness` (640–679) returns `False` and
  `current_authorized` returns `False`. Latent only; folded into A-2 (V-2).
- **"`post_baseline_authorized_paths` wildcard domains widen the historical set."** REJECTED.
  Lines 495–520 iterate the explicit `observed_src_paths_beyond_baseline` list and intersect it
  with the cited domains — a closed conjunction, confirmed by
  `test_new_tracked_path_in_old_broad_domain_is_unauthorized` (line 867) (V-3).
- **"`emit("current-root-identity", "RESOLVED:%s" % root_id if root_id else identity)`
  has a precedence bug that can emit `RESOLVED:None`."** REJECTED. The conditional binds
  outside the `%`; observed output is `RESOLVED:root-o-cold-software-closer` and
  `NOT_OBSERVED` on main, both correct (V-4).
- **"Untracked new `src` files escape detection."** REJECTED. Lines 743–744 classify any
  enumerated path absent from `git ls-files -- src` as `UNAUTHORIZED`; `.gitignore` patterns
  (`__pycache__/`, `*.py[cod]`, `.worktrees/`, `external/`, …) hide no real source file
  (V-5).
- **"`(git branch --show-current) != main` failure is a source-auth failure."** REJECTED as a
  source-auth defect. Line 70 is an independent, unweakened general check, reproduced on any
  execution branch, and is explicitly classifiable per launcher §8. It is not the A-1 failure.

## DEFERRED_ITEMS

- **Owner adjudication of A-2**: whether a directory/`/**` domain is intended current-write
  authority (as two tests assert) or a violation of the manifest's "no wildcard" prohibition.
- **Owner decision on A-1's remedy**: amend the launcher expectation, or register integrated
  I–N `src` paths as post-baseline historical sources / give the resolving root inherited
  authority, or accept that SOURCE-AUTH is a per-branch check that cannot gate integration.
  Any of these needs mutation outside Root-O authority.
- **`blob_exists`/`blob_text` local-object trust (302–310)**: no exploit constructed; requires
  an admin-authored citation. DEFERRED observation.
- **Runtime reachability of provider / protected-media / production-render / Gate-promotion
  capabilities**: Lane A performed a **bounded static scan only** — deep runtime falsification
  belongs to Lane D (Gate-0 runtime) and Lane H (Gate-3 editorial/render/QC).
- **Wire the Root-O `task_packet` pointer (A-4)**: admin-authority mutation, not Root-O work.
- Lane A did **not** verify: the full non-Gate-0 whole-tree suite, Gate-1/2/3 suites, the
  Root-G 132-node surface, CFR nodes, DEF-8, A-prime controls, or the K public-interface
  digest — those are other lanes'/Root-O's mandate.

## VERIFIED-NON-FINDINGS (bounded static scan, evidence)

- **No-main-mutation boundary holds.** No git write command is reachable from `src/`:
  `grep -rn '"git"\|'"'"'git'"'"'' src/` returns only `src/gate2/preregistration.py:77,102`
  (`status --porcelain`, `rev-parse HEAD`, `ls-tree`; all three call sites at 94/97/98 are
  read-only) and `src/gate3/functional_prototype.py:105` (`rev-parse HEAD`). The verifier
  itself issues only `rev-parse`/`cat-file`/`ls-tree`/`ls-files`/`branch --show-current`. The
  branch-is-main rule at line 70 is intact and unweakened, and no code path weakens it.
- **Provider/model-download non-authority is structurally closed at the one reachable seam.**
  `src/gate0/adapters/siglip_local.py:40–78` `load_cpu()` requires an absolute `model_root`, an
  existing directory, a present `model.safetensors` whose SHA-256 must equal
  `expected_weights_sha256`, then sets `HF_HUB_OFFLINE=1` /
  `TRANSFORMERS_OFFLINE=1` and calls `from_pretrained(..., local_files_only=True,
  trust_remote_code=False)`. A hub download path is therefore closed by digest-pinning plus
  offline flags. `src/gate0/egress.py` is a deny-by-default decision seam
  (`decision="DENY"` at line 103).
- **Gate promotion has no executor in `src/`.** `grep -rn -iE 'promot' src/` returns only
  declarative text and a claimability predicate — `src/gate3/plan.py:117` ("no … maturity
  promotion"), `src/gate3/receipt.py:1` ("no maturity promotion"),
  `src/vip_fvs/coordinator.py:652` (`m3_would_be_claimable` as `NOT_OBSERVED`), and
  `maturity_claimed: "M1_CONTRACTED"` with `promotion_requires: "explicit owner promotion
  record referencing this run"`. `src/gate3/gate_guard.py` is an import-crossing guard
  (`FORBIDDEN_GATES={"gate0","gate1","gate2"}`), not a promotion executor. Promotion is
  **absent**, not enforced — which is the conservative direction.
- **Fail-closed authority shape handling works.** `SOURCE-AUTH DENY` is emitted (and the probe
  returns 1) for malformed/absent authority instead of a truncated report; no `DENY` occurred
  in the root-O run, confirming a well-formed authority chain.
- **Root-O's own write scope is correctly narrow.** The task packet
  (`c6c4b625…`) and authority record (`e89efd80…`) confine Root-O to 17 exact
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-o/` evidence paths,
  with `implementation_authorized: false`, `review_authorized: true`, and every
  product/provider/media/Gate-promotion/main-integration flag `false`. This lane wrote exactly
  one of those paths.

## LANE_DISPOSITION

**LANE_A_BLOCKED_AUTHORITY.**

Lane A independently reproduced the frozen identity and authority chain, and confirms the
fail-closed core the design claims: authority is derived from a fixed non-caller-selectable
admin ref; historical presence, reservation, and allocation are explicitly *not* write
authority; HARD_DENIAL and explicit-false roots are denied; cross-source domain pairing cannot
form a cross-product; duplicate branch/root_id cannot spoof identity; malformed authority
fails closed; no git-write path is reachable from `src/`; provider/model-download and Gate
promotion have no reachable executor.

However, Lane A **falsifies** two load-bearing closure claims and one declared prohibition:

1. **A-1 (GOAL_BLOCKING, LOAD_BEARING=YES)** — the launcher §8-mandated SOURCE-AUTH workspace
   proof (`RESOLVED:root-o-cold-software-closer` **and** `unauthorized-count=0` **and** no
   `DENY`) is **unsatisfiable** on the Root-O branch with the frozen candidate and frozen admin
   authority: the verifier reports `unauthorized-count=6` and exits 1, and the launcher states
   source-auth failures are never waivable. The same mechanism means SOURCE-AUTH can never
   report `unauthorized-count=0` on an integrated canonical main.
2. **A-2 (MATERIAL_NONBLOCKING, LOAD_BEARING=NO)** — the manifest's "Wildcards (src/**,
   tests/**) are prohibited / no 'whatever exists is authorized' rule" is **not enforced**:
   directory-prefix and `/**` domains are honored as unlimited subtree grants and are reachable
   today (`src/gate0/EVIL_NEW_FILE.py → AUTHORIZED_CURRENT` on the g0-rev18 branch), and two
   contract tests prescribe that behavior.
3. **A-3 (MATERIAL_NONBLOCKING)** — the boundary is `src`-only and never declares its own
   coverage at runtime; 116 untracked non-`src` paths (including 2 under `tests/`) currently
   exist with zero verifier output.

A-1 requires mutation of `scripts/verify-workspace.sh` **or** admin authority data to resolve,
which is outside Root-O's review-only authority. Lane A therefore does **not** support
`SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER` on authority/security grounds, and
recommends the Root-O terminal state **`ROOT_O_BLOCKED_AUTHORITY`** with a bounded remediation
proposal (launcher §8 requirement vs. `scripts/verify-workspace.sh` current-root scoping vs.
admin authority registration of integrated I–N source) escalated to the owner. No repair was
attempted; no product/test/script/schema/config/admin path was modified.
