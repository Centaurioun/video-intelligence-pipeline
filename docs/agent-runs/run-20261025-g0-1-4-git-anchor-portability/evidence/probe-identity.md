# Probe: identity and determinism of the Stage-B S7 Git anchor

- Run: `run-20261025-g0-1-4-git-anchor-portability`
- Task: shared task `task-1` (probe-lab), docs-only measured evidence
- Worktree: `$HOME/Repos/video-intelligence-pipeline/.git-anchor-worktrees/design`
- Branch: `docs/g0-stageb-git-anchor-portability-design-20261025`
- Base SHA: `078fd6f4b25cc1f684b16e249700e241b79cbe1c`
- Probe script: `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-script.py`
  (sha256 `0fb8969d4aac02c293bb1acc6fe6c0f79465c440b4e6e7a83a112ecb8badfdae`)
- Raw logs: `probe-raw/probe-run.log`, `probe-raw/baseline-pytest.log`, `probe-raw/environment.log`
- Product code under probe: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py`
  (`create_s7_anchor` :157, `_git_input` :39, `commit-tree` :171-174) and
  `src/gate0/feasibility/macos_stage_b_evidence_git.py:48`
  (`_discover_repository_root_from_module_location`, monkeypatched as the s8 harness does).

## Purpose

Measure, without changing product code, whether the Stage-B S7 evidence anchor commit is
(1) creatable under the product's scrubbed Git environment, (2) dependent on Git identity,
(3) dependent on wall-clock time, and (4) affected by repo-local Git configuration such as
`i18n.commitEncoding`. Also determine whether any historical repository artifact depends on a
real S7 anchor SHA, so a later portability design knows what is safe to change.

Scope constraint: every product `create_s7_anchor` call was executed against a throw-away
repository created under the OS temp directory. The real worktree Git state was never written,
and no product/source/test file was modified.

## Environment (sanitized, MEASURED)

| Fact | Value |
| --- | --- |
| Python | CPython 3.11.9 (`$HOME/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`) |
| Git | `git version 2.55.0` |
| OS | macOS 27.0.1 (Build 26A434), Darwin 27.0.0, arm64; `uname -a` hostname redacted to `<hostname>` |
| Worktree HEAD when measured | `078fd6f4b25cc1f684b16e249700e241b79cbe1c` |
| Artifacts S1/S2 fed to every call | S1 sha256 `9ba2b3a9a6f2f8bf1694ef4589c1022c86d95bd00d4db2fb532df6015daab6af` (420 bytes); S2 sha256 `60528c803cef798cc4b1d54f7b53d6b81f36c106d4155c5ae3cc396189d6c902` (802 bytes); S3/S4 = `b"{}"` (exactly the `test_evidence_s8.py::_build_lineage` construction) |
| Anchor tree SHA | identical in every scenario: `723b099491fcea41b3977789defffff3d4921bc3` |

Personal values (host user name, email, hostname) are replaced with `<host>` placeholders here
and in the raw log; `$HOME` folds the host home path. Synthetic probe identities
(`probe-a@example.invalid`, etc.) are printed verbatim because they are deliberate fixtures.

## Baseline tests (MEASURED)

Command:

```
cd "$HOME/Repos/video-intelligence-pipeline/.git-anchor-worktrees/design"
PYTHONPATH=.:src "$HOME/Repos/video-intelligence-pipeline/.venv-gate0/bin/python" \
  -m pytest -q tests/gate0/unit/test_evidence_s8.py tests/gate0/unit/test_evidence_seal.py
```

Observed: `.................. [100%]` → `18 passed in 45.07s`, exit code 0 (recorded run;
an earlier run of the same command reported `18 passed in 70.18s`, exit 0). No test was
skipped, xfailed, or failed. Both entry nodes exercise real `create_s7_anchor` calls in
pytest temp dirs with repo-local `user.name=test` / `user.email=test@example.invalid`.

## Method

`probe-script.py` (stdlib + product imports only) for each scenario:

1. creates a fresh temp dir and temp repo (`git init -q`), then one base commit;
2. builds the S1–S4 `FrozenArtifacts` exactly as `tests/gate0/unit/test_evidence_s8.py::_build_lineage` does;
3. monkeypatches only `git_mod._discover_repository_root_from_module_location` to the temp root;
4. calls the real product `anchor_mod.create_s7_anchor(base, artifacts)`;
5. converts the returned anchor into `git cat-file -p` / `-s` facts (author/committer lines,
   epoch, encoding header, parent, tree, size) and prints one `[MEASURED]` record per fact.

The product's own scrubbed environment is reproduced exactly for every `git` call made inside
the probe: `PATH`, `HOME`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`,
`GIT_TERMINAL_PROMPT=0`, `LC_ALL=C`. The only unscrubbed Git calls are explicitly labelled
"manual repro" supplements used to recover the stderr the product discards.

## Results

All SHAs below are from the single recorded run (`probe-raw/probe-run.log`); they are sample
values, not stable constants across runs (see implications).

| # | Scenario | Command | Observed | Class |
| --- | --- | --- | --- | --- |
| 0 | Baseline tests | pytest as above | `18 passed in 45.07s`, exit 0 | MEASURED |
| a1 | repo-local identity `probe-a@example.invalid`, same parent/tree/artifacts, repeat | product `create_s7_anchor` | anchor `881634cff5b5ba1f256e58a92c9b268975a1805d`, tree `723b09…`, size 240 B; second call in same second → **identical SHA** | MEASURED |
| a2 | identity `probe-a` vs `probe-b`, same parent/tree/message/artifacts/same second | product `create_s7_anchor` for A then B | `146702c5e0f193f937db479d12a7622c3c306d95` vs `6d3bfe1a3175467baa5df7507fa2586a20fc979a`; **SHAs differ**, differing header keys `[author, committer]` | MEASURED |
| b | no repo-local `user.name`/`user.email` (host auto-detection allowed) | product `create_s7_anchor` | success; anchor `c9519d012a6f3d7d6aaea7f7ce16f889b6252a01`, size 248 B; `git config --get user.name` rc=1, `--get user.email` rc=1; `git var GIT_AUTHOR_IDENT` rc=0 (host auto-detected); sanitized commit body: `author <host-derived-name> <host-derived-email> 1792940625 +0300` / `committer <host-derived-name> <host-derived-email> 1792940625 +0300` | MEASURED |
| c | repo-local `user.useConfigOnly=true`, no name/email | product `create_s7_anchor` | `EvidenceDagError`, code `EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED`, reason `Git anchor operation failed`; error text contains **no rc and no stderr** | MEASURED |
| c-repro | same repo, manual `commit-tree` with the product env | `git commit-tree …` | rc **128**, stderr verbatim: `fatal: no email was given and auto-detection is disabled` (full text below) | MEASURED |
| c2 | repo-local `user.name=""` / `user.email=""` | product `create_s7_anchor` | same generic `EvidenceDagError`; manual `commit-tree` rc **128**, stderr ends `fatal: empty ident name (for <>) not allowed` | MEASURED |
| d1 | identity A vs B, same parent/tree/message/artifacts/same second | product `create_s7_anchor` for A then B | `20b11ff2f075805ea91a5250805406a147af5998` (size 240 B, author/committer probe-a) vs `839f3785277ac59704eae70ad8884b87277b6b0b` (size 240 B, probe-b); parent `f19831146cee3cb0cec50103152b5fd9292a4248` and tree `723b09…` identical; **anchor bytes are identity-dependent** | MEASURED |
| d-controlled | same, but fixed timestamps (`GIT_AUTHOR_DATE=GIT_COMMITTER_DATE=1792940400 +0000`) for both identities → timestamp cannot explain the difference | manual `commit-tree` ×2 | `626014d89b0357ddf5deac0ff1f797b1d43fe8be` (`author probe-a <probe-a@example.invalid> 1792940400 +0000`) vs `2310f7560c59425f804f873185c97a3225afe867` (`author probe-b <probe-b@example.invalid> 1792940400 +0000`); **identity alone changes commit bytes and the S7 SHA** | MEASURED |
| e1 | repeated product call, same parent/artifacts/identity, started at second boundary | product `create_s7_anchor` ×2 | both `09d888ceca0bfe257506d1566ff41637b6c08fee`; same second, same SHA; elapsed 0.1933 s / 0.2039 s | MEASURED |
| e2 | same repo, different parent commit | product `create_s7_anchor` | `54d1f7fd93b84ccfc931a88052ec357b23b69213` with parent `f8068774a86e85cc780a917afe2015ad0678aaef`; SHA differs from e1 | MEASURED |
| e-controlled | fixed timestamps + same parent/tree/message | manual `commit-tree` ×2 | identical `bc468c9345567f4e9f2d4dd60c7fae3e39daffd7` | MEASURED |
| f | same parent/artifacts/identity, sleep ≈1.2 s between calls | product `create_s7_anchor` ×2 | `ccc1653848dd5fed9b7867e2851e76d1a651866d` (epoch 1792940628) vs `6a120becf96268eb9d34eb6951da71be02aa13df` (epoch 1792940630); epoch delta 2, SHA differs, differing keys `[author, committer]` | MEASURED |
| g1 | repo-local `i18n.commitEncoding=ISO-8859-1` vs default | product `create_s7_anchor` | default `e682aa06f186e9dd027f8ac698995100a07dc217` (240 B, no header); encoded `15cca21dd7d6ffd5012b6dbae1cb03001dd6f09d` (260 B, header `encoding ISO-8859-1`) | MEASURED |
| g2 | controlled same-second pair, encoding config the only variable | product `create_s7_anchor` encoded, `git config --unset i18n.commitEncoding`, product call again, same second | encoded `15cca21d…` (260 B) vs plain `678ccaacf98f4e6cae2f75dbc47c979c9dba3300` (240 B): **SHA differs by +20 bytes and a `encoding` header alone**, differing keys `[encoding]` | MEASURED |
| h1 | grep tracked tree for `create_s7_anchor`, `S7AnchorCreateResult`, `s7_commit_sha`, `evaluation_commit` | `git grep -n -E` | 97 lines in 15 files (8 src anchor lines, 25 plan lines, 17 s8 interface-manifest lines); 7 of 97 are under `docs/agent-runs/`, all symbol/mechanism discussion, no persisted anchor SHA | MEASURED |
| h2 | every unique 40-hex token in `docs/` (3270) and `tests/` (95), resolved against the worktree object DB | `git grep -h -o -E '[0-9a-f]{40}'` + `git cat-file --batch-check/--batch` | docs: 2354 tokens resolve (1337 of them commit objects), 916 do not resolve, **0 commit tokens carry the anchor message**; tests: 49 resolve (16 commit objects), 46 do not resolve, **0 anchor commits** | MEASURED |
| h3 | does any object in the worktree object database carry the anchor message? | `git cat-file --batch-all-objects` + `git cat-file --batch` over all 9473 commit objects | 80 826 objects total; **0 commits contain `Gate-0 S7 evidence anchor`** | MEASURED |

### Exact failure strings (sanitized, verbatim)

Scenario c, manual reproduction with the product env exactly:

```
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "you@example.com"
  git config --global user.name "Your Name"

to set your account's default identity.
Omit --global to set the identity only in this repository.

fatal: no email was given and auto-detection is disabled
```

rc = 128. Scenario c2 (empty `user.name`/`user.email` values) ends
`fatal: empty ident name (for <>) not allowed`, rc = 128.

Product-level failure surface (both c and c2):

```
EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED: Git anchor operation failed
```

Recorded fact: `stderr_present_in_product_error=False`. The product raises `EvidenceDagError`
with a fixed reason string; the underlying Git rc and stderr captured by `_git_input()` are not
propagated into the observable error.

### h classification notes

`[0-9a-f]{40}` is an over-broad tokenizer: it also matches SHA-256 prefixes and sentinel values
in fixtures (e.g. `tests/gate0/fixtures/semantic-closure/run_manifest.json` `payload_digest`
prefixes, the all-zero sentinel). Those are digests, not commit SHAs; the 46 unresolvable test
tokens are of this kind (plus other checked-in digest literals), and no token that resolves is
an anchor commit. The decisive fact is h3: this worktree's object database contains 0 commit
objects whose message is the product anchor message. No real S7 anchor SHA is persisted in any
tracked document or test fixture.

## Implications

- **Identity dependence.** `create_s7_anchor` shells out to `commit-tree`, so the anchor commit
  object embeds author and committer identity. With parent, tree, message, artifacts and second
  identical, two identities produce different anchor SHAs (d1, and d-controlled with fixed
  timestamps proving identity alone is sufficient). The anchor SHA therefore identifies
  "(content, parent, identity, second, repo config)" — not content alone.
- **Host-config dependence.** On this macOS host, with no repo-local identity, Git auto-detected
  the host identity and the product succeeded (b). The same product code path has no identity
  fallback of its own; it inherits whatever the caller's repository/host provides. Where Git
  cannot auto-detect and the repo has no identity (simulated with `user.useConfigOnly=true`),
  the product fails at `commit-tree` (c). *(EDITORIAL_INFERENCE: this is the mechanism behind
  Linux-CI “empty ident name”; the Linux host behavior itself is NOT_OBSERVED here.)*
- **Opaque failure surface.** When identity resolution fails, the observable product error is
  `EVIDENCE_REFERENCE_UNRESOLVED: Git anchor operation failed` with no rc/stderr (c). A CI
  failure would therefore not identify missing Git identity from the product error alone.
- **Timestamp dependence.** Because `commit-tree` stamps `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE`
  from the wall clock at second resolution, the same parent+artifacts+identity produces the same
  anchor SHA only while both calls land in the same second (a1, e1); a ~1.2 s gap changes the SHA
  (f, epoch delta 2). Same-second repeatability is real but is a timing coincidence, not a
  content guarantee.
- **Encoding leakage.** A repo-local `i18n.commitEncoding=ISO-8859-1` adds an `encoding
  ISO-8859-1` header (+20 bytes) to the anchor object and changes its SHA even when parent,
  tree, message, identity and second are identical (g2). Local Git configuration is therefore
  part of the anchor's byte identity.
- **Historical artifacts do not pin a real anchor SHA.** No tracked document, plan, or test
  fixture persists a real S7 anchor SHA: h2 found 0 anchor-message commits among all documented
  and test-cited 40-hex tokens, and h3 found 0 anchor-message commit objects in the worktree
  object database (80 826 objects / 9473 commits). The synthetic lineage tests create anchors at
  runtime in temp repos and never record the value. *(EDITORIAL_INFERENCE: changing the anchor
  commit construction would not invalidate a recorded historical S7 SHA in this repository,
  because none has been recorded.)*
- **Test-suite posture.** The s8/seal baseline passes because the harness sets repo-local
  `user.name=test` / `user.email=test@example.invalid`. The measured product behavior is only
  as portable as the harness's explicit identity setup; the tests do not exercise the
  no-identity failure path.

## Reproducibility

From the design worktree root:

```
PYTHONPATH=.:src "$HOME/Repos/video-intelligence-pipeline/.venv-gate0/bin/python" \
  docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-script.py \
  > docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-raw/probe-run.log
```

The run takes ~5 s on this host and prints `[MEASURED]` records; it cleans its temp repos and
restores the monkeypatch. It requires only stdlib plus the worktree's `src` package on
`PYTHONPATH`. It never writes to the real repository; the only tracked-tree reads are the `git
grep`/`cat-file` scans in scenario h. Because timestamps are real wall-clock values, anchor SHAs
in a fresh run will differ from the table above; the deterministic fixed-timestamp supplements
are reproduced with the same fixed date and identity but still include the run's temp parent SHA.

Baseline tests were also re-runnable with the command in the Baseline section
(`18 passed`, ~45–70 s on this host).

## NOT_OBSERVED / limitations

- **Linux host behavior with empty GECOS (`fatal: empty ident name`) is NOT_OBSERVED.** It cannot
  be executed on this macOS host. The `user.useConfigOnly=true` / empty-value scenarios are a
  local *simulation* of "Git cannot auto-detect an identity", not the Linux empty-gecos runtime.
- **GitHub macOS runner behavior is NOT_OBSERVED.** No CI runner was executed and no network was
  used.
- **Host identity values are NOT_OBSERVED in this evidence by design** (sanitized to
  `<host-derived-name>` / `<host-derived-email>`); only their presence/absence was recorded.
- Repo-local identity of the worktree itself was recorded as presence only (`git config --get
  user.name` rc=0 in `probe-raw/environment.log`), not as a value.
- `NOT_OBSERVED` here is an availability/status condition, not an evidence class: the table
  above is all `MEASURED`, and the items in this section were not measured.
