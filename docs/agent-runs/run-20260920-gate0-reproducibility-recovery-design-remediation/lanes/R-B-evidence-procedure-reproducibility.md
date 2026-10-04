# R-B — Evidence procedure / reproducibility — independent verification lane memo

## 0. MANDATORY PREFLIGHT (recorded verbatim before any substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-B-evidence-procedure-reproducibility
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-B-evidence-procedure-reproducibility
base_sha=9c3fea78c3356829a4ac0459b656066c059346e6
head_sha=9c3fea78c3356829a4ac0459b656066c059346e6
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-B-evidence-procedure-reproducibility.md
```

Gate checks (all pass, so this lane is substantive):

| Check | Observed | Result |
|---|---|---|
| `git rev-parse HEAD` | `9c3fea78c3356829a4ac0459b656066c059346e6` | equals `base_sha` — PASS |
| `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-B-evidence-procedure-reproducibility` | matches assigned branch — PASS |
| Branch is not `main` | as above | PASS |
| Worktree ≠ canonical controller worktree | `pwd` → `…/gate0-recovery-remediation-20260920/lanes/R-B-evidence-procedure-reproducibility`; canonical = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | PASS |
| Starting tree clean | `git status --porcelain` → empty | PASS |
| Frozen subject unchanged | design `git hash-object` → `de0e1ebabad696593421105972db8c959ec7c1d5`; `wc -l` → 932 | same blob/count as the final-certification subject — PASS |

## 1. Model / reasoning

Declared intent for this lane: `deepseek-flash`, reasoning `high`. Session default observed for this
run: `deepseek-flash` / `high`. `deepseek-max` was **not** used and is not authorized. The work
(evidence-lifecycle reconciliation, adversarial anti-laundering analysis, procedure design) is
`high`-class per `AGENTS.md` §21; no escalation was required. An independently child-scoped reasoning
value is `NOT_OBSERVED` — the harness exposes only a session-level default. Recorded honestly.

## 2. Scope and write compliance

- Authorized scope: independently verify material blockers **MB-4** and **MB-5**; triage **NB-1,
  NB-3, NB-4, NB-5, NB-6, NB-8**; then perform the lane's distinctive design work — a corrected
  end-to-end evidence lifecycle (A) and a check of the OD-1(a) `B1` predicate against it (B).
- `REVIEW_ONLY`. The only file created or modified is this memo. Nothing was edited in the recovery
  design, `COORDINATOR_STATE.md`, any spec, plan, runtime code, script, test, schema, ledger, or
  another lane's memo. No build, no signing, no `codesign --sign`, no `stage-b-build-app.sh`
  invocation, no live probe, no provider/network request, no dependency installation, no test run.
  No mutating git command was run in the canonical controller worktree (read-only reads only).
- All experiments that wrote anything wrote only inside `mktemp -d /tmp/rb-*`. The lane tree was
  clean before the single memo commit.
- Read-only `codesign -d --entitlements :-` on the pre-existing bundle in the canonical worktree was
  used to re-verify `B1`'s literal (explicitly permitted by the turn contract, and necessary to
  assess requirement B).

## 3. Files inspected

| Path | What was read |
|---|---|
| `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` | §1 `:44–67`, §2.4 `:145–222`, §5.1–5.8 `:311–565`, §6 `:552–590`, §7 `:594–608`, §8 `:615–644`, §9 `:649–662`, §10 OD-1/OD-3/OD-9 `:668–775`, §13 `:866–881`, §14 `:885–907`, §15 `:910–932` |
| `scripts/stage-b-build-app.sh` | whole file (23 lines) |
| `scripts/stage-b-render-entitlements.py` | whole file (27 lines) |
| `scripts/stage-b-discover-host.py` | `:48–124` (root/dependency computation, emitted discovery schema) |
| `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` | `:1–60`, `:160–186`, `:275–335` |
| `tests/gate0/conftest.py` | `:970–1010` (signed-app deselection) |
| `.gitignore` | whole file |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md` | whole file |
| `…/lanes/FC2-reproducibility-evidence.md` | §3.5, §3.8, §4 blockers 1–2, §5, §7 (consulted; not treated as authority) |
| Canonical worktree `.stage-b-build/` | `host-discovery.json`, `StageBSandboxRunner.entitlements`, `codesign-entitlements.txt`, `designated-requirement.txt`, `StageBSandboxRunner.app` (read-only) |

## 4. Method

Every claim below cites a file+line, a git object, or a command with its observed output. `NOT_OBSERVED`
is used where a fact could not be established on this host. MB-4 and MB-5 were re-derived from the
design text and re-measured from scratch; the prior certifier memo (FC2) was read only after my own
measurements were taken, and is cited as a pointer, never as authority. No majority vote was taken.

## 5. Independently measured evidence

### 5.1 Design text (read in full at the cited ranges)

Confirmed present at the frozen base `9c3fea7`:

- §5.2 C7a `:331`: `| C7a | **Pre-sign binding (see §5.7).** Require the entitlements file about to
  be signed to be **byte-identical** to A2 and to the manifest record | SIGNING_ENTITLEMENTS_NOT_FROZEN |`
- §5.2 C12 `:338`: `| C12 | One evidence-package commit, whose direct parent is the frozen
  substantive candidate | EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION, EVIDENCE_PACKAGE_PARENT_MISMATCH,
  EVIDENCE_PACKAGE_IS_THE_CANDIDATE |`
- §5.2 `:340–341`: "**Every failure code in the §8 table is bound to a step above, and every step
  above has at least one code.**"
- §5.3 A14 `:362`: "Its **own** digest is anchored in the run ledger **before** the build step
  (§5.7), so a post-build rewrite cannot launder a clobbered artifact".
- §5.7 `:468–471`: "record the digests of A1, A2, the manifest A14, the entitlements allowlist A15,
  and the tool-source identity A7 **in the run ledger**. The manifest and its digest are therefore
  fixed **before** the build exists, so a post-build manifest rewrite cannot launder a clobbered
  artifact."
- §5.7 `:474–479`: the four-row C7a post-build table, whose fourth row is
  `| git status --porcelain over the tracked evidence paths is empty | EVIDENCE_NOT_RETAINED |`.
- §8 `:641`: `| EVIDENCE_NOT_RETAINED | C12 | stop; an evidence digest cites scratch state |`.
- §8 `:631`: `| BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE | C7a / **B1** (§5.7b) | … |`.

There is **no** step in §5.2 `:322–338` that creates a commit before C12, and **no** step that writes
A4/A5/A8/A9/A15/A16/A17 (see §5.5 below).

### 5.2 Real git semantics for the `EVIDENCE_NOT_RETAINED` row

Throwaway repository under `mktemp -d /tmp/rb-git-XXXXXX` (outside this repository), modelling the
generation-B evidence directory `docs/gate0/runs/gen-B/` on top of a frozen candidate commit:

```
$ git status --porcelain -- docs/gate0/runs/gen-B          # after capture, untracked dir
?? docs/gate0/runs/gen-B/

$ git add docs/gate0/runs/gen-B && git status --porcelain -- docs/gate0/runs/gen-B
A  docs/gate0/runs/gen-B/host-discovery.json
A  docs/gate0/runs/gen-B/render.entitlements

$ git commit -qm "evidence package" && git status --porcelain -- docs/gate0/runs/gen-B
                                                           # (empty) -> satisfied only AFTER commit
```

Narrow reading ("only paths already tracked in git"), implemented as a filter of the porcelain lines
to index-tracked paths:

```
--- case A: whole generation dir untracked ---
--- narrow (impl: grep index-tracked paths from porcelain) ---
(no lines => narrow reading is a vacuous no-op = satisfied at C7a)

--- case B: run-config.json already tracked, host-discovery.json new ---
--- case B whole-dir porcelain ---
?? docs/gate0/runs/gen-B/host-discovery.json
--- case B narrow ---
(no lines)
```

Additional implementation trap measured: the naive narrow implementation
`git status --porcelain -- $(git ls-files <dir>)` degenerates when the tracked set is **empty** — the
empty pathspec makes `git status` report the **whole tree**, so it returns
`?? docs/gate0/runs/gen-B/host-discovery.json` and fails. So the narrow reading is
(a) a vacuous no-op when implemented as a per-path filter, and (b) accidentally equivalent to the
whole-tree reading when implemented as an empty pathspec expansion.

**Reported result.** At C7a the design's row would evaluate to:

| Reading | Evaluation at C7a | Detects §8's gloss ("an evidence digest cites scratch state")? |
|---|---|---|
| Natural (`git status --porcelain -- <evidence dir>`) | `?? docs/gate0/runs/gen-B/` → **non-empty → fires `EVIDENCE_NOT_RETAINED` on a correct run** (unsatisfiable) | n/a — procedure is unexecutable |
| Narrow, per-path filter | empty → **passes vacuously** | **No** — a manifest citing `.stage-b-build/host-discovery.json` leaves the tracked evidence dir clean |
| Narrow, empty-pathspec expansion | whole-tree porcelain → non-empty → fails | No |

There is no reading under which the row is both satisfiable at C7a **and** tests the property §8 names.

### 5.3 Write targets of `scripts/stage-b-build-app.sh`

```
4:BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"
7:DISCOVERY="${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}"
8:ENTITLEMENTS="${STAGE_B_ENTITLEMENTS:-$BUILD_ROOT/StageBSandboxRunner.entitlements}"
9:APP="$BUILD_ROOT/StageBSandboxRunner.app"
10:mkdir -p "$BUILD_ROOT"
11:... --output "$DISCOVERY" ...
12:... --output "$ENTITLEMENTS" ...
13:BIN_PATH="$(swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"
16:mkdir -p "$APP/Contents/MacOS"
17:cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"
18:cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"
19:/usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" ... "$APP"
21:/usr/bin/codesign -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1
22:/usr/bin/codesign -d -r- "$APP" > "$BUILD_ROOT/designated-requirement.txt" 2>&1
```

```
$ grep -n 'docs/' scripts/stage-b-build-app.sh
NO_MATCH: stage-b-build-app.sh contains no docs/ path
$ grep -rn 'docs/gate0' scripts/
NO_MATCH in scripts/
```

**Confirmed:** every write target is under `$BUILD_ROOT` (default `$ROOT/.stage-b-build`) plus the
`swift build` products directory (`macos/stage_b/.build` by default). The script **never** writes
`docs/gate0/**`. This corroborates the parent-verified fact and means the design's C7a
"tracked evidence paths" can only be the generation directory — which is uncommitted at C7a.

### 5.4 Renderer/discovery field coupling (for the "every anchored artifact is post-checked" question)

`scripts/stage-b-render-entitlements.py:13–20` reads exactly:

- `roots.{worktree, worktree_src, python, python_runtime, model, synthetic, ffmpeg, ffprobe}`
- `tool_dependency_roots`
- `python_dependency_roots`
- and the **`--output-root` argument**, falling back to `discovery["roots"]["output"]` at `:24`.

Confirmed `roots.output` is consumed at `:24`. `scripts/stage-b-discover-host.py:125` emits exactly
those keys plus `schema_version`, `signing`, `tools`, `status`. So A1's load-bearing content is
`roots.*`, `tool_dependency_roots`, `python_dependency_roots`, `roots.output`; `signing.*`,
`tools.*.digest`, `schema_version`, `status` are read by nothing in the render path (§5.4 step 6's
"unread field" half is therefore structurally correct). This matters because A5 (the effective input
projection) and A7 (tool-source identity) are the artifacts that record the effective surface, while
A1 is the byte input — which is why **A7 must be in the post-build anchor re-check set** (it is
currently anchored but never checked: see §5.5 and MB-5).

### 5.5 §5.2 ↔ §8 correspondence, measured

Mechanical name-set difference between the §5.2 step table (`:322–338`) and the §8 table (`:620–644`):

```
§8-only (NOT in §5.2 step table): ['BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE',
 'BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA', 'C07_NOT_VERIFIER_DERIVED',
 'ENTITLEMENT_DIGEST_BINDING_MISMATCH', 'EVIDENCE_NOT_RETAINED',
 'FROZEN_EVIDENCE_MUTATED_BY_BUILD', 'GENERATION_NAMESPACE_REUSE']
§5.2-only: []
```

**NB-3 is CONFIRMED and understated.** The closeout named the `:631`, `:640`, `:641`, V1 and V2
entries — six codes across five entries (the `:640` cell carries two). The measurement finds
**seven**: it additionally shows `FROZEN_EVIDENCE_MUTATED_BY_BUILD`
(`:630`) is bound in §8 to C7a but is **absent from the C7a row of §5.2** (`:331` lists only
`SIGNING_ENTITLEMENTS_NOT_FROZEN`), and that `GENERATION_NAMESPACE_REUSE` shares the `:640` cell with
`GENERATION_IDENTITY_COLLISION` while the C11 row (`:337`) lists only the latter. Direction 2 of the
claim (every §5.2 step has ≥1 code) holds; direction 1 (every §8 code is bound to a §5.2 step) fails
for seven codes.

### 5.6 NB-1 measured (environment-dependent test figure)

```
$ git check-ignore -v .stage-b-build/stage-b-v2-run-config.json
check-ignore-exit=1                       # NOT ignored
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate0 status --porcelain -- .stage-b-build
?? .stage-b-build/                        # untracked in the canonical worktree
$ git -C … ls-files .stage-b-build
(empty)                                   # no tracked file
$ ls -la .stage-b-build
-rw-------  1139  stage-b-v2-run-config.json ; host-discovery.json ; StageBSandboxRunner.app ; …
```

Lane worktree: `ls: .stage-b-build: No such file or directory`. The test reads the file
**unguarded** at module-test scope:

```
279:    config = json.loads(DEFAULT_RUN_CONFIG.read_text(encoding="utf-8"))
290:        run_config_identity=controller.run_config_digest(DEFAULT_RUN_CONFIG),
319:    config = json.loads(DEFAULT_RUN_CONFIG.read_text(encoding="utf-8"))
330:        run_config_identity=controller.run_config_digest(DEFAULT_RUN_CONFIG),
```

with `40: DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"` and no
`skipif`/existence guard. In a clean worktree this raises `FileNotFoundError` for each node that
reaches those lines. The `2 deselected` count is independently accounted for by
`tests/gate0/conftest.py:1001–1008` (the two `requires_signed_app` nodes are deselected unless
`--run-signed-app` is passed).

**Exact counts `1028 passed / 1026 passed + 2 failed / 1030 collected` are `NOT_OBSERVED`**: no
interpreter with `pytest` exists in this lane worktree (`ModuleNotFoundError: No module named
'pytest'`; no `.venv`; `requirements/` holds only `.in`/`.lock` files) and installation is
prohibited. The **mechanism** is CONFIRMED as above.

### 5.7 NB-4 measured (`python_dependency_roots` is empty on this host)

From the retained canonical discovery `.stage-b-build/host-discovery.json`
(`sha256=1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f`):

```
python_dependency_roots = []          len = 0
tool_dependency_roots   = [...]       len = 2
roots = {worktree: …/video-intelligence-pipeline-gate0, worktree_src: …/src,
         output: …/.stage-b-build/output, ffmpeg: null, ffprobe: null,
         model: null, python: null, python_runtime: null, synthetic: null}
```

`render-entitlements.py:17` does `read.extend(discovery.get("python_dependency_roots", []))`, so an
**empty list contributes nothing**: there is no entry to mutate, hence "a mutated
`python_dependency_roots` entry" (`:389`) is a **no-op** on this host and cannot produce a divergent
digest. Confirmed exactly as reported. The channel-level reading ("populate the list with a new
entry") would work — `read.extend` would then add a path — but that is a different control.

### 5.8 NB-8 measured (build script environment surface)

From §5.3:

| Variable | Default | Effect |
|---|---|---|
| `STAGE_B_BUILD_ROOT` | `$ROOT/.stage-b-build` | parent of discovery/entitlements/app and the two `codesign` capture files |
| `STAGE_B_SIGN_IDENTITY` | `""` (required; exit 20 if empty) | signing identity |
| `STAGE_B_DISCOVERY` | `$BUILD_ROOT/host-discovery.json` | discovery **write** target |
| `STAGE_B_ENTITLEMENTS` | `$BUILD_ROOT/StageBSandboxRunner.entitlements` | render **and sign** target |
| `STAGE_B_OUTPUT_ROOT` | `$BUILD_ROOT/output` | read-write root rendered into entitlements |
| `APP` | **not settable** — hardcoded `$BUILD_ROOT/StageBSandboxRunner.app` | `codesign --force` target |

§5.7 `:465–467` redirects only `STAGE_B_DISCOVERY` and `STAGE_B_ENTITLEMENTS` to scratch copies.
`$APP` is **not** parameterized, so `codesign --force … "$APP"` at `:19` still replaces any
pre-existing bundle under `$BUILD_ROOT`; `codesign-entitlements.txt` / `designated-requirement.txt`
also still land in `$BUILD_ROOT`. If `STAGE_B_BUILD_ROOT` is left at its default, the pre-existing
bundle in `.stage-b-build/` (the one that carries `c6e5d058…`) is overwritten. Confirmed; already
disclosed as §9 R10 `:661` + OD-9 `:761–775` and as Tier-0 proceduralism in §5.7c `:521–531`.

### 5.9 NEW measurement — A3's byte stream is under-specified and the repository's only existing extraction surface produces a digest that fails `B1`

Read-only, canonical worktree bundle:

```
d--ent-stdout-only     stdout-only bytes=768  sha256=c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
dvvv--ent-stdout-only  stdout-only bytes=768  sha256=c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
d      stderr_bytes=226
dvvv   stderr_bytes=1093
d+stderr    bytes=994  sha=6bcc75cc2a0336a9ce3c4cd664d2f671249e8965eeda87b1c5e175d11d01dad7
dvvv+stderr bytes=1861 sha=93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866
designated requirement bytes=396 sha=7a386ca89a01d9f85002226d9fc5a1deca90d24eb50fa9af54111b9d27e468d2
```

`scripts/stage-b-build-app.sh:21` writes exactly the `dvvv+stderr` stream
(`/usr/bin/codesign -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1`),
and the retained `.stage-b-build/codesign-entitlements.txt` is 1861 bytes /
`93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866`. The design's §2.4 `:149`
(`codesign -d --entitlements :- … | shasum -a 256`) and §5.7b `B1` (`sha256(A3) == c6e5d058…`) are
satisfiable **only** if A3 is the **stdout-only** stream of a fresh `codesign -d --entitlements :-`
(768 bytes) with stderr kept out of the artifact. §5.3 A3 `:351` does not say this.

**Consequence.** A correct generation-B run that reuses the build script's own retained extraction
(as the natural reading of "extract the bundle's entitlements with `codesign` as distinct evidence",
§5.2 C9 `:333`) yields `sha256(A3) = 93dfdaa2…` and fires `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`
against the unmodified, honest bundle. This does **not** break `B1` — `B1` is satisfiable — but it
makes the predicate unexecutable *as unspecified*. Reported below as **NB-16 (lane-discovered)**;
disposition `FIX_NOW` (a one-line artifact-definition fix, exactly the documentation-defect class this
turn is authorized to remediate). It is fail-closed, so it is not a security regression.

## 6. MB-4 — verdict and correction

**VERDICT: `CONFIRMED`.**

**Root cause (precise).** §5.7's C7a block mixes two different kinds of condition into one
"all must hold" table:

1. genuinely pre/post-build **byte-binding** conditions that are satisfiable at their step
   (`:476`, `:477`, `:478`); and
2. a **git-cleanliness** condition (`:479`) that is a property of the *commit* state, not of the
   render/sign bytes.

The design's only commit is **C12**, placed after C7a (and after C8, C9, C9a, C9b, C10, C11). So at
C7a the generation directory is necessarily uncommitted: measured `?? docs/gate0/runs/gen-B/`, and
after `git add`, `A  …`. The condition is therefore unsatisfiable as naturally read, and a vacuous
no-op as narrowly read. §8 `:641` binds the same code to **C12** with the gloss "an evidence digest
cites scratch state", while §5.7 `:479` binds it to **C7a** — two steps, one code.

The deeper cause is that §5.1's rule ("no evidence digest may cite an artifact whose only home is
untracked scratch state") is a **path-provenance** property of the finished package; it is not
decidable, and not even meaningful, at C7a, where the package does not yet exist (A3 `:333`, A10
`:335`, A11 `:336`, A12 `:337`, A13, A16, A17 are all created after C7a).

**Dependency.** MB-4 and MB-5 share one root cause: the design has **exactly one commit, placed
after the build**. Consequently (a) no pre-build clean-tree condition can be satisfied, and (b) no
pre-build anchor has an immutable home. Removing the cleanliness row alone would leave MB-5 open;
fixing the pre-build commit (MB-5) automatically supplies the durable home that makes a *re-founded*
retention check meaningful at C12. See §8.

**Correction.** (i) Delete the `git status --porcelain` row from C7a. (ii) Re-found
`EVIDENCE_NOT_RETAINED` at **C12** as a **path-provenance audit**: no digest recorded anywhere in the
package (A14 and the A11/A12/A13/A16/A17 records) may name an artifact whose bytes exist only outside
the C12 commit's tree. (iii) Bind the code to C12 in §5.2, §5.7, §8 and §14 identically.
Ready-to-apply text in §12.

## 7. MB-5 — verdict and correction

**VERDICT: `CONFIRMED`** (the specific claimed property is not delivered by the specified mechanism).

**Root cause (precise).** The anchor is specified as digests "record[ed] … in the run ledger"
(§5.7 `:468–471`), with **no commit, immutability, or content-addressing requirement**, and "the run
ledger" is not disambiguated between the generation's own run directory and the coordinator's
`docs/agent-runs/<run_id>/ledger.md`. Both candidate homes are mutable text in the very tree the
anchor is meant to police. The other named home, A17 (`:365`), is an artifact of the *post-build*
package whose only commit is C12 — so it is created **after** the build it is supposed to precede.
Additionally, A7 is named in the anchor set (`:365`, `:469`) but **absent** from the C7a post-check
set (`:476` checks only A1/A2/A14/A15), so part of the anchor set is inert.

**Nuance, stated honestly and confirmed.** The *primary* C7a condition
`sha256(scratch entitlements) == manifest[A2]` (`:477`) is **anchor-independent**: it compares the
bytes actually about to be signed against the frozen manifest. An honest clobbering build therefore
**does** fail closed. The unmet burden is specifically the case the design claims closed — a build
that clobbers and then **rewrites A1/A2/A14 and the anchor** so that the package becomes
self-consistent. Under the current text that path is live. MB-5's materiality is therefore bounded to
the post-build-rewrite case, not to the honest-clobber case.

**Counterweight honestly recorded.** §7 Tier 0 `:597` and §5.7c `:521–531` already concede that the
*no-overwrite* property is "a procedure" at Tier 0, with machine enforcement deferred to Tier 1. One
could argue the anchor's non-immutability is consistent with that declared proceduralism. It is not:
§5.3 A14 `:362` and §5.7 `:470–471` state the anti-laundering property **without** any procedural
caveat, and the design's own §5.1 rule requires durability. The design cannot both defer enforcement
and assert the property as delivered.

**Correction.** Give the anchor a **content-addressed, pre-build commit home** and make the post-build
check read the anchors **from that commit object**, not from any mutable file. The minimal form that
preserves C12's parent rule verbatim is: the pre-build anchor commit **is** generation B's frozen
substantive candidate `S`, and the evidence-package commit `E` remains its single direct child. See
§10.3 and the ready-to-apply text at §12.5.

## 8. Dependency between MB-4 and MB-5 (as required)

```
MB-4  git-clean precondition at C7a is unsatisfiable / vacuous
                                          \
                                           >--- single root cause: the design has ONE commit,
                                          /     placed AFTER the build (C12), so nothing is
MB-5  pre-build anchor has no immutable    \     durably retained or content-addressed before
      home (only a mutable "run ledger")   \    the build, and the package only exists at C12.
```

- Fixing MB-4 alone (moving/reshaping the retention check) leaves the anchor mutable → MB-5 open.
- Fixing MB-5 alone (a pre-build anchor commit) leaves a C7a row that still cannot be satisfied → MB-4 open.
- The single structural fix — **a pre-build freeze commit before the build, and exactly one
  evidence-package commit whose direct parent it is** — closes both, and simultaneously closes NB-5
  (every artifact gets a creating step and a consuming check) and the `B1` step-binding error
  (`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` is currently bound to C7a, where A3 does not yet exist).

## 9. Evidence that CONTRADICTS the expected grouping (honest counterweights)

1. **Fail-closed direction.** Neither MB-4 nor MB-5 can let a widened generation through: MB-4's row
   fails a correct run, and MB-5's primary check is anchor-independent. Both are
   executability/claim defects, not security weakenings. They belong in the "must fix before the
   procedure is executable and honestly described" class, not the "security predicate weakened" class.
2. **Tier-0 proceduralism.** As in §7, §7/§5.7c already concede procedure-not-enforcement for
   no-overwrite. If the owner prefers, MB-5 could be **downgraded** to "delete the impossibility
   claim and apply the same procedural caveat" instead of adding the pre-build commit. I do **not**
   recommend that: §5.1's durability rule is the design's whole stated purpose, and a pre-build
   commit costs no code (Tier 0 "new code: none" is preserved — a commit is not code).
3. **MB-4 alone could be labelled a binding fix.** Moving `EVIDENCE_NOT_RETAINED` to C12 and
   re-founding its meaning *is* independently sufficient to make C7a satisfiable. The MB-4/MB-5
   *grouping* is justified not by MB-4's minimal fix but by the shared root cause and by MB-5's
   requirement for a pre-build commit home.
4. **A3/B1 (lane-discovered, §5.9) is in the same family but is NOT a third instance of MB-4.**
   MB-4 is an unsatisfiable *precondition*; A3's under-specification is an exception to requirement B
   below, and `B1` remains satisfiable. It is recorded separately rather than folded into MB-4.

## 10. A. Corrected evidence lifecycle

### 10.1 The lifecycle as an ordered list

```
capture → pre-build anchoring → scratch copy → build/sign → post-build checks → evidence-package commit
```

| Phase | Steps | Artifacts written | Commit state |
|---|---|---|---|
| **1. Capture** | C1 identity/tool-source freeze; C2 discovery once into the generation-scoped tracked path; C3 re-read + digest verify; C4 draft `MANIFEST.sha256`; C5 resolve + record output root and its source | A7, A8, A12(open), A15, A1, A14(draft), A5 | no commit yet |
| **2. Render + pre-build anchoring** | C6 render from frozen A1 with the recorded `--output-root`; C7 verify render digest; C7a render-side scratch binding; C8 environment provenance + generation identity; **C7b freeze the pre-build anchor commit `S`** | A2, A4, A6, A9, **A17**, A14(final), A16(pre-build portion) | **`S` created — one commit, before any build/sign** |
| **3. Scratch copy** | part of C7a, re-asserted at C9: copy A1/A2 to an ephemeral scratch dir; set `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS` to the scratch copies | (scratch only) | `S` unchanged |
| **4. Build/sign** | C9 build + sign from the scratch copies; extract A3; allowlist validation; C9a root existence; C9b target-safety regeneration | A3, A9(validated), A10 | `S` unchanged |
| **5. Post-build checks** | **C7c** anchored-artifact immutability read from `S`; scratch-vs-manifest binding; `parsed(A3)==parsed(A2)`; `B1`; C10 deterministic re-render proof; C11 generation record | A11, A12(final), A13, A16(B1 result) | working tree dirty (new artifacts), `S` unchanged |
| **6. Evidence-package commit** | C12: one commit `E` whose direct parent is `S`; **path-provenance audit → `EVIDENCE_NOT_RETAINED`**; package-binding invariants | `E` | `E` created; `S` is `E`'s direct parent |

### 10.2 Discharge of the six required properties

1. **No condition requires a clean tracked tree before the evidence is committed.** The
   `git status --porcelain` row is deleted from C7a. Every remaining C7a condition is a
   byte/digest relation over files that exist at C7a (A1, A2, A5, A7, A14, A15). Precisely: the C7a
   post-check set is the **anchor set** {A1, A2, A7, A14, A15}, and all five exist before the build.
   A correct run satisfies every C7a condition with the generation's evidence uncommitted.
2. **`EVIDENCE_NOT_RETAINED` has exactly ONE step and ONE meaning.** Canonical step: **C12**.
   Canonical meaning: **path-provenance** — *no digest recorded anywhere in the evidence package may
   name an artifact whose bytes exist only outside the C12 commit's tree (untracked scratch such as
   `.stage-b-build/**`, the ephemeral scratch-copy directory, or the build's own
   `codesign-entitlements.txt` / `designated-requirement.txt` / `.app` bundle).* Every digested
   artifact must be either (a) inside `docs/gate0/runs/<generation_b_run_id>/` and present in the
   single evidence-package commit, or (b) a tracked path that already existed at the frozen
   substantive candidate.
   **Assessment of the proposed meaning: YES, it is the right canonical meaning.** It is exactly what
   §5.1's second clause says; it is decidable only on the finished package (hence C12); and it detects
   the real hazard that git-cleanliness cannot — a manifest that is "clean" while citing
   `.stage-b-build/host-discovery.json`. It is also materially stronger than the current row: the
   current row can only ever be satisfied (`EVIDENCE_NOT_RETAINED` at C12 binds a stop condition to
   the commit step but specifies no audit), whereas the path-provenance audit is a positive,
   falsifiable check.
3. **Pre-build anchors have an immutable/durable home before the build.** Recommended **option (i)
   fused with (iii)**: the anchor record **A17** and all pre-build frozen inputs are committed in a
   **dedicated pre-build commit `S`**, and A17 records the digests as read **from that commit object**.
   Options (ii) "commit the run ledger before the build" and a bare "append-only record" were
   considered and rejected: they still leave the anchor inside a tree the builder can rewrite, and the
   disambiguation problem ("the run ledger" = generation dir vs `docs/agent-runs/<run_id>/ledger.md`)
   remains. The commit object is the only home that is immutable **by construction** (content-addressed)
   and needs no new tooling. **Commit graph — stated precisely (see §10.3).**
4. **Post-build rewriting cannot launder changed evidence.** Mechanism: the anchor is a **git commit
   object `S`**, immutable by content addressing. C7c and §5.4 step 1 read the anchored digests
   **from `S`** (`git cat-file -p S:<path>` / `git show S:<path>`) and compare them against the
   working-tree artifacts; a post-build rewrite of A1/A2/A14/A15/A7 therefore shows as a difference
   from `S` and fires **`FROZEN_EVIDENCE_MUTATED_BY_BUILD`**. A post-build *commit* cannot alter `S`'s
   object content; producing a different candidate `S'` is a different generation, not a rewrite of
   this one. `S`'s SHA is recorded in A12 and A16 and is `E`'s direct parent.
5. **Every pre-build anchor is included in the corresponding post-build check.** C7c's anchored
   re-check set is **exactly** the A17 anchor set: `{A1, A2, A7, A14, A15}`. **A7 is added**
   (reconciling the current A1/A2/A14/A15 check against the A1/A2/A7/A14/A15 anchor). A17's own digest
   is additionally re-read from `S` and compared, so the anchor record is self-covering.
6. **A1–A17 creation/ownership/order is explicit.** See §11. Every artifact has a creating step; every
   load-bearing artifact is consumed by ≥1 check; A12 is the only artifact §5.5 declares
   non-load-bearing.

### 10.3 The commit graph and how C12's parent rule is preserved

Generation B creates **exactly two commits**:

```
H  (pre-existing head; the substantive content generation B freezes)
│
├─ S  = the FROZEN SUBSTANTIVE CANDIDATE  (created at C7b, BEFORE any build/sign)
│       tree = H's substantive content  +  the pre-build frozen inputs and anchors
│       adds: A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15, A16(pre-build), A17
│       docs-only additions; A7 proves the substantive blobs are unchanged from H
│       SHA recorded in A12/A16 and in the run ledger
│
└─ E  = the ONE EVIDENCE-PACKAGE COMMIT  (created at C12)
        direct parent = S          <-- C12's parent rule preserved VERBATIM
        adds: A3, A10, A11, A12(final), A13, A16(B1 result)
```

- **C12's invariant is unchanged.** "One evidence-package commit, whose direct parent is the frozen
  substantive candidate" holds exactly, because `S` **is** generation B's frozen substantive
  candidate (this is G-8's own resolution of the phrase, §14 `:902`, made concrete).
- **Only one evidence-package commit exists** (`E`). `S` is not an evidence package; it is the
  candidate freeze, which was always going to be a commit.
- **No third commit is introduced**, so §5.2's step list, C12's `EVIDENCE_PACKAGE_*` guards and §5.5's
  generation-separation rule are untouched.
- **No `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` conflict:** the implementation paths are untouched by
  `E`; the docs-only pre-build artifacts live in `S` (the candidate), not in `E`.
- **§5.1 needs one re-founding** to be internally consistent (otherwise "no render may be produced
  from an input that is not already durably retained" is violated by C6, which renders A2 before `S`
  exists). The operative hazard is what gets **signed**, so §5.1 clause 1 becomes "*no **build or
  sign** may run unless every input to the bytes it signs is already durably committed*". This keeps
  the anti-laundering substance exactly where it matters and removes an ordering impossibility.
  Ready-to-apply text at §12.1.

### 10.4 Canonical binding of `EVIDENCE_NOT_RETAINED`

| Surface | Canonical content |
|---|---|
| §5.1 | the retention rule, re-founded (clause 2 = path-provenance) |
| §5.2 | C12 row lists `EVIDENCE_NOT_RETAINED` alongside the three `EVIDENCE_PACKAGE_*` codes |
| §5.7 | the audit is defined as part of the C12 block, not in C7a |
| §8 | `EVIDENCE_NOT_RETAINED \| C12 \| stop; a digest names an artifact whose only home is untracked scratch` |
| §14 | the remediation record lists the C12 re-founding as its own row (the historical C7a mis-binding is recorded, not silently rewritten) |

## 11. Full A1–A17 lifecycle table (required)

Legend — **Creating stage**: which lifecycle phase introduces the artifact. **Owning step**: the §5.2
step that writes it. **LB**: load-bearing (consumed by ≥1 check). **Consumed by**: every check that
reads it. **Commit home**: `S` = frozen substantive candidate (pre-build), `E` = evidence-package
commit, both = open at `S`, finalized at `E`.

| ID | Artifact | Creating stage | Owning step | LB | Consumed by | Commit home |
|---|---|---|---|---|---|---|
| A1 | frozen `host-discovery.json` | Capture | C2 (write), C3 (digest re-read) | YES | C6 render input; C7a scratch binding; **C7c** anchor re-check; C10 renders #1–#3; §5.4 step 6 controls | `S` |
| A2 | renderer output plist | Render | C6 | YES | C7a `bytes(scratch)==A2`; C9 signs the scratch copy; C7c; C10 renders #3/#4/#5 | `S` |
| A3 | bundle entitlement extraction | Build/sign | C9 — fresh `codesign -d --entitlements :-`, **stdout-only** (see NB-16) | YES | C7c `parsed(A3)==parsed(A2)` and `B1`; C9 allowlist parse; C11 app-package binding | `E` |
| A4 | `run-config.json` + digest | Provenance | C8 | YES | C12 package binding; §5.5 | `S` |
| A5 | `render-inputs.json` (projection + argv + `--output-root` source) | Capture | C5 | YES | C7a argv/output-root echo; C12 package binding; §5.8 no-pinned-absent rule | `S` |
| A6 | `environment-provenance.json` | Provenance | C8 | YES | C10 interpreter/tool pin; C12 | `S` |
| A7 | `tool-source-identity.json` | Identity freeze | C1 | YES | **C7c anchor re-check (NEW — closes NB-5)**; §5.4 step 2; C12 | `S` |
| A8 | `execution-source-identity.json` | Identity freeze | C1 | YES | §5.5; C12 | `S` |
| A9 | `signing-identity.json` | Provenance | C8 | YES | C9 `SIGNING_IDENTITY_DRIFT`; C12 | `S` |
| A10 | target-safety artifact + `target_safety_state` | Post-build (offline) | C9b | YES | plan Step J; C12 | `E` |
| A11 | `reproducibility-attestation.json` | Post-build proof | C10 | YES | C12; **also carries the C7c verification result** (so A17 need not be a post-build artifact — this is MB-5's A17 fix) | `E` |
| A12 | `generation.json` | Identity | C1 (open), C11 (finalize) | **NO** (§5.5 declares it non-load-bearing) | C11 collision check | `S` + `E` |
| A13 | app digest | Build/sign | C9 (post-sign), C11 | YES | C12 package binding; OD-9/R10 | `E` |
| A14 | `MANIFEST.sha256` | Manifest freeze | C4 (draft), **C7b (committed in `S`)** | YES | C7a; C7b re-read from `S`; **C7c anchor re-check**; §5.4 step 1; C12 | `S` |
| A15 | `entitlement-allowlist.json` | Identity/policy freeze | C1 | YES | C9 validation; C7b anchor; **C7c anchor re-check** | `S` |
| A16 | `baseline-identity.json` | Anchor freeze | C7b (pre-build portion), C7c (B1 result) | YES | C7c `B1`; §8. *(Its load-bearing content spec vs §5.5 is MB-7's scope — another lane owns it; this table only asserts it has a creating step and a consumer.)* | `S` + `E` |
| A17 | `signer-input-anchors.json` | Anchor freeze | **C7b (NEW)** | YES | **C7c — the post-check set is exactly the A17 anchor set {A1, A2, A7, A14, A15}** | `S` |

Coverage audit (mechanical, from the table): every artifact has a creating step; every LB artifact has
≥1 consumer; the only artifact with no consumer is A12, which §5.5 explicitly declares
non-load-bearing. `.stage-b-build/` receives no artifact row and remains scratch (`:367`).

## 12. Ready-to-apply replacement text

> All replacements are for
> `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`. Line numbers are
> the frozen base `9c3fea7`. No runtime code, script, test, schema, plan, spec or ledger is changed by
> any of this text — it is design documentation only.

### 12.1 §5.1 (`:313–318`) — re-found the rule so the lifecycle is executable

Replace:

```
> **No render may be produced from an input that is not already durably retained, and no evidence
> digest may cite an artifact whose only home is untracked scratch state.**
```

with:

```
> **No build or sign may run unless every input to the bytes it signs is already durably committed,
> and no evidence digest may cite an artifact whose only home is untracked scratch state.**

Clause 1 is the anti-laundering rule and it is enforced where the hazard actually is — at the
build/sign step (§5.2 C9): the entitlements and discovery bytes that `codesign` signs must already
be committed in the pre-build frozen substantive candidate `S` (§5.2 C7b) before C9 runs. It is
deliberately *not* phrased as a constraint on the render: C6 legitimately renders A2 before `S`
exists, because A2 is one of the frozen inputs that `S` commits. Clause 2 is a **path-provenance**
property of the finished package and is enforced at §5.2 C12, not earlier, because the package does
not exist before C12.
```

### 12.2 §5.2 (`:320–341`) — the C-step table

Replace the whole table and the two-line correspondence claim with:

```
| Step | Action | Fail-closed condition |
|---|---|---|
| C1 | Freeze the generation identity, the tool-source identities (renderer, discovery, build-app blobs) and the §5.6 entitlement allowlist | `GENERATION_IDENTITY_ALREADY_EXISTS` |
| C2 | Run discovery **once** into a **generation-scoped tracked** path, using a **frozen, recorded argv** (§5.7) | `BASELINE_INPUT_EXISTS`; `MANIFEST_INCOMPLETE` |
| C3 | Re-read the discovery and verify its recorded digest | `CAPTURE_DIGEST_MISMATCH` |
| C4 | Freeze a draft `MANIFEST.sha256` over all captured inputs | `MANIFEST_INCOMPLETE` |
| C5 | Resolve and record the output root **and which source supplied it** (CLI arg vs discovery); record the effective input projection and the exact argv | `OUTPUT_ROOT_SOURCE_CONFLICT` |
| C6 | Render from the **frozen** discovery bytes with the unchanged renderer, with the recorded `--output-root` | `RENDER_INPUT_NOT_FROZEN` |
| C7 | Verify the render digest against the manifest | `RENDER_DIGEST_MISMATCH` |
| C7a | **Render-side binding (pre-build).** Copy A1 and A2 into an ephemeral scratch directory. Require `sha256(scratch discovery) == manifest[A1]`, `bytes(scratch entitlements) == A2`, and `sha256(scratch entitlements) == manifest[A2]`. No build or sign may run before this holds | `SIGNING_ENTITLEMENTS_NOT_FROZEN`; `RENDER_INPUT_NOT_FROZEN` |
| C8 | Record environment provenance, the effective run configuration, the signing identity, and the generation identity | `PROVENANCE_INCOMPLETE` |
| C7b | **Freeze the pre-build anchor commit `S`** (see §5.7). Commit the pre-build frozen inputs and anchors — A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15, A16(pre-build), A17 — as **one commit whose parent is the pre-existing substantive head**. Re-read every anchored digest **from the commit object `S`** and verify it. Record `S`'s SHA in A12/A16 and in the run ledger. `S` **is** generation B's frozen substantive candidate | `PREBUILD_ANCHOR_NOT_FROZEN` |
| C9 | **Build and sign from the scratch copies** (never from the tracked A1/A2); extract the bundle's entitlements with `codesign` as distinct evidence (A3); validate against the declared allowlist (§5.6) | `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`; `ENTITLEMENT_ALLOWLIST_VIOLATION`; `SIGNING_IDENTITY_DRIFT` |
| C9a | Validate every pinned/discovered root exists before any render is relied upon | `PINNED_ENTITLEMENT_ROOT_ABSENT` |
| C9b | Regenerate the v3-bound target-safety artifact offline for **this** generation and derive `target_safety_state` | `TARGET_SAFETY_STATE_NOT_VALIDATED` |
| C7c | **Post-build integrity verification.** For each anchored artifact X in {A1, A2, A7, A14, A15} and for A17 itself, require `sha256(worktree X) == sha256(git cat-file -p S:<X>)`. Re-assert `sha256(scratch entitlements) == manifest[A2]` and `sha256(scratch discovery) == manifest[A1]`. Assert `parsed(A3) == parsed(A2)`. Evaluate `B1` (§5.7b) on A3 | `FROZEN_EVIDENCE_MUTATED_BY_BUILD`; `SIGNING_ENTITLEMENTS_NOT_FROZEN`; `RENDER_INPUT_NOT_FROZEN`; `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| C10 | Prove deterministic re-render (§5.4) | `RENDER_NOT_BYTE_REPRODUCIBLE`; `REPRODUCIBILITY_PROOF_VACUOUS` |
| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION`; `GENERATION_NAMESPACE_REUSE` |
| C12 | **One evidence-package commit `E`, whose direct parent is the pre-build anchor commit `S`** — i.e. the frozen substantive candidate (§5.7). Apply the package-binding invariants and the **retention path-provenance audit** (§5.7) before the commit is created | `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`; `EVIDENCE_PACKAGE_PARENT_MISMATCH`; `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`; `EVIDENCE_NOT_RETAINED` |

**Every failure code in the §8 table is bound to a step above, and every step above has at least one
code.** This correspondence is a checklist item for any future certifier. The correspondence is
two-way **by construction**: `PREBUILD_ANCHOR_NOT_FROZEN` is the only code introduced by the
generation-2 remediation of MB-4/MB-5, and it is bound to C7b.
```

### 12.3 §5.3 (`:347–365`) — the artifact rows that change

Replace row **A3** (`:351`):

```
| A3 | bundle entitlement extraction | a **fresh** `codesign -d --entitlements :-` invocation on the signed bundle, **stdout only** (the XML plist; stderr is captured to a separate diagnostic path and is **not** part of A3), byte-exact, **on a path distinct from A2**. The build script's own `$BUILD_ROOT/codesign-entitlements.txt` is `-dvvv` merged with stderr and is **not** A3 |
```

Replace row **A14** (`:362`):

```
| A14 | `MANIFEST.sha256` | every artifact's digest, verifiable with `shasum -c`. A14 is committed **before the build** inside the pre-build anchor commit `S` (§5.2 C7b), and its digest is recorded in A17. The post-build anchor re-check (§5.2 C7c) reads `sha256` and A14's own bytes **from the commit object `S`**, so a post-build rewrite of A14 is detectable and cannot launder a clobbered artifact |
```

Replace rows **A16** and **A17** (`:364–365`):

```
| A16 | `baseline-identity.json` | **load-bearing** record of generation A's verbatim baseline digest, the OD-1 reading applied, and — under OD-1(a) — the `B1` pass-condition result. Under OD-1(b) it records the owner-authorized delta. The pre-build portion is committed in `S` (§5.2 C7b); the `B1` result is committed in `E` (§5.2 C12). This is deliberately **not** `generation.json`, which §5.5 declares non-load-bearing |
| A17 | `signer-input-anchors.json` | the pre-build anchors required by §5.7 — the digests of **A1, A2, A7, A14, A15** and of A17's own bytes, as read from the commit object `S` — **committed in `S` before the build** (§5.2 C7b). A17 is a **pre-build** artifact only; the C7c verification result is recorded in A11, not here. The C7c re-check set is exactly A17's anchor set |
```

Also replace the following line (`:367`) to make the scratch boundary explicit:

```
`.stage-b-build/` remains **scratch** and must **not** become an evidence home. The ephemeral
scratch-copy directory used by C7a/C9 is likewise scratch and is never named as the home of any
digest in the package (§5.7 retention audit).
```

### 12.4 §5.4 step 1 (`:371–372`) and step 8 (`:399–402`)

Replace step 1 with:

```
1. Verify `MANIFEST.sha256`, and verify every anchored digest (A1, A2, A7, A14, A15 and A17 itself)
   is unchanged **between the working tree and the pre-build anchor commit `S`** — read the anchored
   values from the commit object (`git cat-file -p S:<path>`), never from a working-tree or ledger
   copy (see §5.7). Failure ⇒ `FROZEN_EVIDENCE_MUTATED_BY_BUILD`.
```

Replace step 8's "pre-sign" clause with:

```
8. Record the signing consequence: the bundle's extracted inventory must match the frozen render's
   **parsed content**, and the render-to-signed-bytes bindings of §5.7 must hold — the **render-side**
   binding at C7a (the scratch bytes about to be signed are byte-identical to A2 and to
   `manifest[A2]`) and the **post-build** verification at C7c. The asserted relation is therefore
   *(i)* A2 ≡ the bytes actually signed (byte-exact) and *(ii)* parsed(A3) == parsed(A2) — never
   raw-byte equality between A2 and A3, which are legitimately different serializations.
```

### 12.5 §5.7 (`:456–484`) — the whole C7a block, replaced

Replace from **C7a — signing-input integrity at Tier 0 (normative).** through the end of the
"After signing" paragraph with:

```
**C7a — render-side binding, before the build (normative).** The hazard is structural:
`scripts/stage-b-build-app.sh:8,11–12,19` reads `$ENTITLEMENTS`, **re-renders into that same
path**, and then signs it — all inside one invocation, with no interposable step and with no
`set -C` in the script (`:2` is `set -euo pipefail` only). Therefore:

- **The build script must never be pointed at the tracked A1/A2 paths.** Pointing
  `STAGE_B_ENTITLEMENTS` at A2 lets `:12` overwrite the frozen artifact in place before `:19`
  signs the overwritten bytes. **This is prohibited.**
- **Tier 0 procedure.** Copy A1 and A2 into an ephemeral scratch directory; set
  `STAGE_B_DISCOVERY` and `STAGE_B_ENTITLEMENTS` to the **scratch copies**; run the build there.
  The tracked A1/A2 are read-only inputs to this step and are never the script's write targets.
  (`STAGE_B_BUILD_ROOT` should also be pointed at a scratch root, so that the pre-existing bundle
  under the default `.stage-b-build/` is not replaced — disclosure R10/OD-9.)
- **C7a pre-build acceptance (all must hold before any build or sign runs):**

  | Condition | Failure code |
  |---|---|
  | `sha256(scratch discovery) == manifest[A1]` | `RENDER_INPUT_NOT_FROZEN` |
  | `sha256(scratch entitlements) == manifest[A2]` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
  | `bytes(scratch entitlements) == A2` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |

**C7b — the pre-build anchor commit `S` (normative).** Before invoking the build, commit the
pre-build frozen inputs and anchors as **one commit `S` whose parent is the pre-existing substantive
head**: A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15, A16(pre-build) and A17. The anchored
set is **A1, A2, A7, A14, A15 — and A17 itself**. Immediately after creating `S`, re-read every
anchor's bytes **from the commit object** (`git cat-file -p S:<path>`) and verify it equals the
working-tree artifact; failure ⇒ `PREBUILD_ANCHOR_NOT_FROZEN`. Record `S`'s SHA in A12, A16 and the
run ledger.

`S` **is** generation B's frozen substantive candidate. Consequently the design creates exactly two
commits: `S` (this step) and the single evidence-package commit `E` (C12), whose **direct parent is
`S`** — so C12's invariant is preserved verbatim, and none of the pre-build artifacts is duplicated
into a second evidence commit. There is no anchor "in the run ledger" as the load-bearing home: the
run ledger records `S`'s SHA for human traceability, but the **commit object** is the immutable,
content-addressed anchor of record. This closes the post-build-rewrite path that the previous text
asserted closed without a mechanism.

**C7c — post-build integrity verification (all must hold, else fail closed).** Runs after C9/C9a/C9b:

  | Condition | Failure code |
  |---|---|
  | For each X in {A1, A2, A7, A14, A15} **and A17 itself**: `sha256(worktree X) == sha256(git cat-file -p S:<X>)` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
  | `sha256(scratch entitlements) == manifest[A2]` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
  | `sha256(scratch discovery) == manifest[A1]` | `RENDER_INPUT_NOT_FROZEN` |
  | `parsed(A3) == parsed(A2)`, where A3 is the **stdout-only** extraction defined in §5.3 | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
  | `B1` (§5.7b): `sha256(A3) == c6e5d058…` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |

C7c is the only post-build step that consumes A3, so `B1` is evaluated where A3 actually exists (it
does not exist at C7a — see §8). The build's own `app_digest` binding into the package is asserted
at C11/C12.

**C12 — retention audit and the evidence-package commit (normative).** `EVIDENCE_NOT_RETAINED` is
bound to **C12 only**, with a **path-provenance** meaning:

> No digest recorded anywhere in the evidence package — in A14, A11, A12, A13, A16 or A17 — may name
> an artifact whose bytes exist only outside the single evidence-package commit's tree. Every digested
> artifact must be either (a) inside `docs/gate0/runs/<generation_b_run_id>/` and present in that
> commit, or (b) a tracked repository path that already existed at the frozen substantive candidate
> `S`.

The audit is mechanical: for each digested path, require `git ls-files --error-unmatch <path>` to
succeed against the staged package, and require the path not to resolve under `.stage-b-build/`, the
ephemeral scratch-copy directory, or the `swift build` products directory. It is evaluated with the
evidence still **uncommitted** (staged for `E`) — a clean tracked tree is **not** a condition of this
design anywhere.
```

### 12.6 §8 (`:620–644`) — rows that change

Replace rows `:629–631`, `:640–641` and add the new row; leave all others unchanged:

```
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | C7a; re-asserted C7c | **stop**; the scratch entitlements to be signed differ from the frozen A2, or the signed extraction's parsed content differs from A2 |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | **C7c** | **stop**; an anchored artifact (A1/A2/A7/A14/A15/A17) differs from its bytes in the pre-build anchor commit `S` — the original overwrite defect and the post-build-rewrite path, both caught |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | **C7c** / **B1** (§5.7b) | **security failure under OD-1(a)**; the signed bundle's extracted inventory no longer equals `c6e5d058…` |
| `PREBUILD_ANCHOR_NOT_FROZEN` | **C7b** | **stop**; the pre-build anchor commit `S` was not created, or an anchored digest read from `S` does not equal the working-tree artifact — no build may run |
| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | C11 | stop; new attempt requires a new identity |
| `EVIDENCE_NOT_RETAINED` | **C12** | stop; a digest recorded in the package names an artifact whose only home is untracked scratch (path-provenance audit, §5.7). **Not** a git-cleanliness condition, and not bound to C7a |
```

Also update the sentence at `:617–618` to:

```
Every condition below is bound to a step in §5.2. The only codes not bound to a §5.2 step are the
four explicitly self-declared non-§5.2 entries — `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` (the
`B1` predicate, §5.7b), `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` (V1) and
`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (V2) — each of which says so in its own row.
```

### 12.7 "pre-sign" wording, everywhere

| Line | Current text | Replacement |
|---|---|---|
| `:331` | C7a "**Pre-sign binding (see §5.7).**" | replaced wholesale by §12.2 (C7a / C7b / C7c) |
| `:400` | "the pre-sign byte binding of §5.7 must hold" | "the render-to-signed-bytes bindings of §5.7 must hold (C7a pre-build, C7c post-build)" |
| `:597` | "**C7a pre-sign byte binding**" | "**C7a/C7c render-to-signed-bytes binding (pre-build scratch binding + post-build verification)**" |
| `:605` | "and a pre-sign byte binding" | "and a render-to-signed-bytes binding that is fixed before the build (C7b) and verified after it (C7c)" |
| `:895` | "new normative **C7a pre-sign byte binding**" | "new normative **C7a render-side byte binding**, whose **post-build enforcement point is C7c** (the earlier 'pre-sign' naming was wrong: A3 does not exist until after C9)" — and add a new §14 row: `| MB-4/MB-5 (final-certification generation) — C7a's EVIDENCE_NOT_RETAINED row unsatisfiable at its step; pre-build anchor had no immutable home | FC2 | **FIXED** — C7a reduced to the render-side binding; a pre-build anchor commit (C7b) added; EVIDENCE_NOT_RETAINED re-founded as a C12 path-provenance audit; FROZEN_EVIDENCE_MUTATED_BY_BUILD moved to C7c; A7 added to the post-check set |` |

## 13. B. The OD-1(a) `B1` predicate against the corrected lifecycle

**`B1` is preserved, not broken, and is made evaluable.**

```
B1:  sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
     Failure => BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE
```

| Question | Finding |
|---|---|
| Does the corrected lifecycle change A3? | **No.** A3 is still the `codesign` extraction of the signed bundle's embedded entitlements, created at C9. My correction only *pins the invocation* (fresh, `-d --entitlements :-`, stdout-only — §12.3 / NB-16). |
| Is `B1`'s literal still satisfiable? | **YES — re-measured read-only on the pre-existing bundle: `codesign -d --entitlements :- <bundle>` stdout = 768 bytes, `sha256 = c6e5d058…`, exactly the literal.** `NOT_OBSERVED` for a *generation-B* bundle, which does not exist. |
| Does moving `EVIDENCE_NOT_RETAINED` to C12 affect `B1`? | **No.** The two are independent codes and independent steps. |
| Does the new C7b commit change `B1`? | **No.** `S` contains pre-build artifacts only; A3 is created at C9 and committed in `E`. |
| **Does the correction fix a latent `B1` step-binding error?** | **YES.** §8 `:631` currently binds `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` to "C7a / B1", but **A3 is created at C9**, after C7a — so the predicate cannot be evaluated at C7a at all. It is now bound to **C7c**. This is a third instance of the same ordering defect as MB-4 and is **strengthening, not weakening**. |
| Does the correction touch MB-6/MB-7 authority semantics? | **No.** Which artifact Step D names (OD-1(a) vs OD-1(b)), the OD-3/M1 grant instrument, and A16's load-bearing content specification are another lane's authority scope. This lane asserts only that (i) `B1`'s pass condition is unchanged, (ii) it is evaluable at C7c, and (iii) the C7a/C7c/§8 bindings above are the correct lifecycle placement. **Flagged for the MB-6/MB-7 owner:** the corrected §8 `B1` row reads **C7c**, not C7a. |

**One flag to that owner (not a blocker for this lane):** §8 `:631`'s "C7a / B1" is unexecutable at
C7a for the same reason MB-4's row is; if MB-6/MB-7 remediation edits that row independently, it must
use **C7c**.

## 14. NB triage table (required)

| NB | Independently verified fact | Disposition | One-line justification |
|---|---|---|---|
| **NB-1** | CONFIRMED. `.stage-b-build/stage-b-v2-run-config.json` is untracked and **not** gitignored (`git check-ignore` exit 1); the test reads it unguarded at `test_…v2_sandbox.py:279,:290,:295,:319,:330`. Exact counts `NOT_OBSERVED` (no `pytest` in this worktree; install prohibited), mechanism confirmed. | **DISCLOSE_ONLY** | The figure is environment-dependent and reproducible in the canonical worktree; the fix is a §1 basis note ("measured in the canonical worktree, which carries untracked `.stage-b-build/` state"), not a design change — and it is already the exact untracked-scratch reliance §5.1 targets, so disclosure is required, but a test-hygiene change is out of this turn's authorized write scope. |
| **NB-3** | CONFIRMED **and understated**: 7 §8 codes are absent from the §5.2 table (`…DIVERGENCE`, `…SUPERSESSION…`, `C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`, `EVIDENCE_NOT_RETAINED`, **`FROZEN_EVIDENCE_MUTATED_BY_BUILD`**, `GENERATION_NAMESPACE_REUSE`); direction 2 holds. `FROZEN_EVIDENCE_MUTATED_BY_BUILD` is bound to C7a in §8 but missing from the §5.2 C7a row. | **FIX_NOW** | The two-way correspondence is a self-declared checklist invariant (§5.2 `:340–341`) and the replacement text in §12.2/§12.6 makes it hold exactly; leaving a false invariant after a remediation is exactly the defect this turn exists to remove. |
| **NB-4** | CONFIRMED. Retained canonical `host-discovery.json` has `python_dependency_roots = []`; `render-entitlements.py:17` extends by it, so mutating "an entry" is a no-op. Channel-level reading still works. | **DISCLOSE_ONLY** | §5.4 step 6 is explicitly labelled "(measured, not assumed)"; the honest fix is a parenthetical that the control is host-conditional and must be exercised by **adding** an entry when the list is empty — a one-line clarification, and the channel is already exercised by the `tool_dependency_roots` control (len 2). |
| **NB-5** | CONFIRMED. A4/A5/A8/A9/A15/A16/A17 have no §5.2 creating step — the §5.2 table has no row that writes them (A12 *does* have one, C11 "Write the generation record", and is not part of this finding); A7 is anchored but never post-checked. | **FIX_NOW** | The corrected §5.2 table (§12.2) and the A1–A17 table (§11) give every artifact a creating step and every load-bearing artifact a consumer; A7 is added to the C7c re-check set. This is the same edit that closes MB-5, so it costs nothing extra. |
| **NB-6** | CONFIRMED. "pre-sign"/"Pre-sign" appears at `:331`, `:400`, `:597`, `:605`, `:895`; the C7a mechanism's enforcement point is post-build (C9/C7c). | **FIX_NOW** | Purely a naming defect that mis-describes the procedure an operator must execute; §12.7 gives exact replacements. It must be fixed in the same pass as MB-4 because the step is being relabelled anyway. |
| **NB-8** | CONFIRMED. `APP` is hardcoded (`$BUILD_ROOT/StageBSandboxRunner.app`) and not env-settable; only `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS` are redirected by §5.7, so `codesign --force` still replaces the pre-existing bundle and `codesign-entitlements.txt`/`designated-requirement.txt` still land under `$BUILD_ROOT`. Fail-closed; disclosed via §9 R10 `:661` + OD-9 `:761–775`. | **DISCLOSE_ONLY** | Already explicitly disclosed as a residual risk and an owner decision (OD-9); the corrected §5.7 text (§12.5) adds the one operational sentence that `STAGE_B_BUILD_ROOT` should also point at a scratch root, which is a clarification, not new architecture. |
| **NB-16 (new, lane-discovered; §5.9)** | CONFIRMED. Three distinct A3 byte streams exist (768 / 994 / 1861 bytes → `c6e5d058` / `6bcc75cc` / `93dfdaa2`); `B1` accepts **only** the 768-byte stdout-only stream; `scripts/stage-b-build-app.sh:21` produces the 1861-byte stream that **fails** `B1`; §5.3 A3 `:351` does not specify stdout-only. | **FIX_NOW** | A normative security predicate (`B1`) is unexecutable as unspecified and the repository's only existing extraction surface fails it; the fix is one artifact-definition clause (§12.3) that changes no runtime code and lowers nothing (fail-closed as written). |

## 15. `NOT_OBSERVED` register

| Item | Why `NOT_OBSERVED` |
|---|---|
| Exact test counts `1028 passed, 2 deselected, 0 failed` / `1030 collected` / `1026 passed, 2 failed` | No interpreter with `pytest` exists in this lane worktree (`ModuleNotFoundError: No module named 'pytest'`, no `.venv`), and installation is prohibited. The **mechanism** is confirmed (§5.6); the **figures** are inherited from the closeout, not reproduced here. |
| A generation-B signed bundle, and `sha256(A3)` for generation B | Generation B does not exist; no build/sign was run (prohibited). `B1`'s literal was re-measured read-only against the **pre-existing** bundle only. |
| Whether a future generation-B run would actually satisfy the corrected lifecycle | Design-level correction only; no implementation exists and none may be produced in this turn. |
| `codesign`/`swift build` network behaviour (§9 R7) | Requires network monitoring, prohibited. |
| Per-child reasoning-effort value | The harness exposes only a session-level default. |
| Any `docs/gate0/runs/**` content | The directory does not exist (`ls docs/gate0/runs` → No such file or directory); there is no generation-B evidence to inspect. |
| Whether the retention path-provenance audit would pass on a real generation-B package | Package does not exist. The audit is *specified* here; it is not *executed*. |

## 16. Final verdict

| Item | Verdict |
|---|---|
| **MB-4** (§5.7 `EVIDENCE_NOT_RETAINED` row unsatisfiable + double binding) | **`CONFIRMED`** — measured natural reading fires on a correct run; narrow reading is a vacuous no-op; §5.7 `:479` (C7a) and §8 `:641` (C12) disagree. Correction: delete the git-clean row; re-found the code at **C12** as a path-provenance audit (§10.4, §12.5). |
| **MB-5** (pre-build anchor anti-laundering asserted, not delivered) | **`CONFIRMED`** — the anchor's only homes are mutable run-ledger text and a post-build artifact (A17); A7 is anchored but never post-checked. Nuance honoured: the primary check is anchor-independent and does fail closed on an honest clobber; the unmet burden is the post-build-rewrite case the design claims closed. Correction: a **pre-build anchor commit `S`** read back from the commit object, with A17 + A7 in the C7c re-check set (§10.3, §12.5). |
| **MB-4/MB-5 dependency** | Shared single root cause: the design's only commit is C12, after the build. One structural fix (pre-build candidate commit `S` + single child evidence commit `E`) closes both and preserves C12's parent rule **verbatim**. |
| **Requirement A (lifecycle correction)** | Delivered: ordered phases (§10.1), six-property discharge (§10.2), commit graph (§10.3), full A1–A17 table (§11), ready-to-apply text for §5.1/§5.2/§5.3/§5.4/§5.7/§8/§14 (§12). |
| **Requirement B (`B1` / OD-1(a))** | `B1` is **preserved** (fail-closed, satisfiable, literal re-measured to `c6e5d058…` on the pre-existing bundle); the correction additionally **fixes** its step binding from the unexecutable "C7a / B1" to **C7c**, where A3 exists. Flagged for the MB-6/MB-7 owner. |
| **NB-1 / NB-3 / NB-4 / NB-5 / NB-6 / NB-8** | All six `CONFIRMED` as reported; NB-3 is understated (7 mismatches, not 5). Dispositions: `FIX_NOW` ×3 (NB-3, NB-5, NB-6), `DISCLOSE_ONLY` ×3 (NB-1, NB-4, NB-8). |
| **NB-16 (new)** | `CONFIRMED`, `FIX_NOW` — A3's byte stream is under-specified and the build script's own extraction surface fails `B1`. |
| **Scope compliance** | `REVIEW_ONLY` honoured. Only this memo was written and committed on the lane branch. No design/spec/plan/code/script/test/schema/ledger edit; no build, sign, probe, network, install, or canonical-worktree write. No push. |

**Disposition for the coordinator:** MB-4 and MB-5 are both real, both material to procedural
executability and to the honesty of a claimed anti-laundering property, and both are closed by one
structural change to the design (a pre-build frozen-candidate commit). The correction is documentation
only, adds no runtime code, changes no entitlement policy, and preserves every security predicate
(`B1` included). Recommend applying §12 as a single remediation pass, because §12.2, §12.5, §12.6 and
§12.7 are mutually dependent — applying any one alone leaves the §5.2↔§8 correspondence invariant
false again.
