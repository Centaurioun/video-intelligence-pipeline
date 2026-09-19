# Parent-side verification memo — Gate-0 Stage-B C² v3 reproducibility recovery

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Author:** parent/coordinator (main agent), model `deepseek-flash`, reasoning `high`
**Frozen base SHA:** `425d4b100d83ff42bac66817c7dc30ea0bbda78c`
**Purpose:** record evidence the parent verified **directly**, independently of the six
discovery lanes, so that (a) synthesis is not dependent on any single child, and (b) the
certification wave has a parent-attributable evidence surface to check.

This memo is **append-only evidence**. It records observations and one falsification
experiment with full command disclosure. It does **not** decide the recovery design.

---

## 1. Authority state verified directly by the parent

| Item | Verified value | How verified |
|---|---|---|
| Controller HEAD | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse HEAD` |
| `origin/controller/gate0/portfolio-v1` | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse` |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `git rev-parse main` |
| `origin/main` after fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `git fetch --prune origin` |
| merge-base(`main`, controller) | `805e1e555185c3bde97e7a2cfe2b8efd31718465` | `git merge-base` |
| Governing C² spec blob at HEAD | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` (revision-6 metadata) / semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` per plan line 11 | `git rev-parse HEAD:docs/superpowers/specs/...` |
| v3 plan blob at HEAD | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` (revision 9) | `git rev-parse HEAD:docs/superpowers/plans/...` |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `git rev-parse` |
| Plan revision-9 commit | `7de380f5b113182cd9f5bbbc7c85b67b365937a0`, 2026-09-14 | `git log -1 7de380f` |
| Workspace verifier at HEAD | exactly the three historical `FAIL` lines + `PASS high-confidence secret scan` | `bash scripts/verify-workspace.sh` |

Therefore the Coordinator State's claim that revision 9 is "AWAITING_OWNER_APPROVAL" while
implementation "is NOT AUTHORIZED" is **superseded by later durable evidence**: the v3 run
ledger records owner authorization of the revision-9 pre-live scope (Tasks 1–20), and
commits `90501ce`, `368796d`, `38f9b3f`, `f32d7c5`, `eaf1147` are the executed
consequences. Historical wording is preserved; only the *current-state* projection is stale.

---

## 2. The entitlement renderer's exact input surface (read from source, not prose)

`scripts/stage-b-render-entitlements.py` (blob `77451d264f37d0290175bedacfe7c090371760a8`)
computes the rendered policy as a **pure function** of exactly:

- `discovery["roots"]` keys: `worktree`, `worktree_src`, `python`, `python_runtime`,
  `model`, `synthetic`, `ffmpeg`, `ffprobe` (renderer lines 15, 18);
- `discovery["tool_dependency_roots"]` (line 16);
- `discovery["python_dependency_roots"]` (line 17);
- the `output_root` argument (lines 19, 24);
- the constant policy key set `app-sandbox: true` + read-only array + read-write array (line 20).

`scripts/stage-b-discover-host.py` (blob `3ce8c3875ddf23539a26c67895dc96179dc3bf23`)
re-derives every one of those values from the **live host at invocation time**:

- `roots.python` = `tool_root(a.python)` — resolved interpreter prefix (line 125);
- `roots.ffmpeg` / `roots.ffprobe` = `tool_root(...)` — line 42–46 deliberately returns an
  **exact versioned Homebrew formula root** when the path contains `Cellar`;
- `tool_dependency_roots` = `dependency_roots()` + `tree_dependency_roots()` + explicitly
  globbed `mpg123` / `zstd` Cellar `*/lib` directories (lines 116–123);
- signing identity from `/usr/bin/security find-identity` (lines 25–32).

**Conclusion (parent-measured).** The rendered entitlement bytes are a function of
absolute, versioned, host-derived paths. Two components are structurally
environment-versioned: the `Cellar/<formula>/<version>` reads and the resolved
interpreter/ffmpeg prefixes.

---

## 3. Script-identity check

`scripts/stage-b-build-app.sh`, `scripts/stage-b-discover-host.py` and
`scripts/stage-b-render-entitlements.py` are **byte-identical** between the plan's
baseline-measurement commit `9a76dcd443156fa663c80b4b412ac8f4fea02da1` and the frozen base
`425d4b10` (identical blob IDs; `git diff 9a76dcd HEAD -- <the three scripts>` is empty).
`9a76dcd` is an ancestor of HEAD. **The renderer and discovery tools are therefore not the
divergence source; the input set is.**

---

## 4. Parent falsification experiment — the build path cannot consume the full input surface

**Motivation (derived from source in §2, not from hash-hunting).** The full
`tool_dependency_roots` / resolved-root closure is reachable **only** when discovery is
invoked with tool arguments. `scripts/stage-b-build-app.sh:11` invokes discovery with
**only** `--output`, `--worktree "$ROOT"` and `--output-root ...` — it passes **no**
`--python`, `--ffmpeg`, `--ffprobe`, `--model-root` or `--synthetic-root`.

**Command disclosure (both variants).** Repository root
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`; outputs written to a `mktemp -d`
directory under `/tmp` and removed afterwards. **No repository file, working-tree artifact,
run artifact, entitlement file or build output was created or modified**; no network,
provider, model, dependency or live-probe activity occurred.

Variant 1 — the *exact* `stage-b-build-app.sh` invocation form (no tool flags):

```
python3 scripts/stage-b-discover-host.py --output <tmp>/host-discovery.json \
  --worktree <repo> --output-root <repo>/.stage-b-build/output
python3 scripts/stage-b-render-entitlements.py --discovery <tmp>/host-discovery.json \
  --output <tmp>/ent.plist --output-root <repo>/.stage-b-build/output
```

Variant 2 — the same discovery **plus** the tool/resource arguments the renderer's input
surface can consume:

```
python3 scripts/stage-b-discover-host.py --output <tmp>/disc-1.json --worktree <repo> \
  --python /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  --ffmpeg /opt/homebrew/bin/ffmpeg --ffprobe /opt/homebrew/bin/ffprobe \
  --synthetic-root <repo>/.stage-b-build/synthetic \
  --output-root <repo>/.stage-b-build/output
```

**Observed results (parent-measured):**

| # | Measurement | Observed sha256 |
|---|---|---|
| 1 | Variant 1 discovery bytes | `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f` |
| 2 | Variant 1 rendered entitlements | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` |
| 3 | Current working-tree `.stage-b-build/StageBSandboxRunner.entitlements` | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` |
| 4 | Variant 2 discovery bytes (two independent runs, byte-compared) | `a82078f228cfe7b4480fb8304ac335f9d4f253026d6436e52984865d221734db` (IDENTICAL both runs) |
| 5 | Variant 2 rendered entitlements | `6de6d8dc44572b7ebe12df4314851d43662a8745907aa6b1dde294c9c2500089` |
| 6 | Historical plan baseline | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |

**Determinism.** Both discovery variants are byte-deterministic: variant 2's two
independent invocations produced byte-identical discovery JSON, and two renders from one
discovery input produced byte-identical plists. **The renderer and discovery tools are
deterministic; only their inputs vary.**

**Variant 2's observed input set (parent-measured):**

```
roots.ffmpeg            = /opt/homebrew/Cellar/ffmpeg/9.0.1_1
roots.ffprobe           = /opt/homebrew/Cellar/ffmpeg/9.0.1_1
roots.python            = /Users/yusuf/Repos/video-intelligence-pipeline/.gate0-bootstrap/python-prefix/Versions/3.11/bin
roots.python_runtime    = /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0
roots.synthetic         = <repo>/.stage-b-build/synthetic
roots.model             = null   (no --model-root and no --stage-a-receipt)
tool_dependency_roots   = [/opt/homebrew/Cellar/mpg123/1.33.7/lib, /opt/homebrew/Cellar/zstd/1.5.7_1/lib]
python_dependency_roots = []
```

Variant 1's input set is the same **except** all of `ffmpeg`, `ffprobe`, `python`,
`python_runtime`, `synthetic` are `null`, which removes five entries from the read-only
temporary-exception array.

**Why measurement 5 is the informative one.** Variant 2 is the *maximal evidence-supported
reconstruction reachable from the renderer's own documented input surface on this host*.
It does **not** reproduce the baseline. This is a falsification of the "reachable from this
host's current full input surface" hypothesis — stated as a falsification, **not** as a
claimed reconstruction, and no input permutation was searched to force a hash match.

**Narrowing the residual divergence (parent-measured).** The Homebrew versions themselves
are **not** the explanation. From each formula's own `INSTALL_RECEIPT.json`:

| Formula | Version | Install epoch | ISO-8601 (UTC) |
|---|---|---|---|
| `mpg123` | `1.33.7` | `1789294996` | `2026-09-13T10:23:16Z` |
| `ffmpeg` | `9.0.1_1` | `1789294997` | `2026-09-13T10:23:17Z` |
| `zstd` | `1.5.7_1` | `1783711327` | `2026-07-10T19:22:07Z` |

All three were installed **before** the earliest recorded v2 target-safety artifact
(`2026-09-13T20:08:13Z`) and none has been replaced since, so the `Cellar/<formula>/<version>`
read entries available today are the same ones available at baseline-measurement time.
The residual divergence between variant 2 and the baseline therefore lies in the
**invocation form and the run-state-derived roots** — e.g. the historical `model_root`
(`…/models/gate0-synthetic`, now **missing**), the run-specific `output_root`
(`…/.stage-b-build/output/task9-live` in the retained v2 run-config, versus the plain
`…/.stage-b-build/output` used by `stage-b-build-app.sh`), and the `synthetic`/`python_runtime`
roots — none of which is durably recorded. This is `NOT_OBSERVED`, and it sharpens the
root cause: the lost input is **not** a version drift that a later re-install silently
introduced, but the **unrecorded historical invocation and run-state input set**.

**Additional observation.** Measurement 2 shows the working tree's current entitlements
file is exactly the output of the *zero-argument* discovery form used by
`stage-b-build-app.sh:11`. So the authorized rebuild's render is **faithfully
reproducible** — but from the **narrower** input form only, which is structurally incapable
of consuming the resolved-root closure. The two measured renders differ **only in path
entries**; neither contains any network entitlement:

| Digest | `app-sandbox` | read-only array entries | read-write entries | `network.client` | `network.server` |
|---|---|---|---|---|---|
| `3a2c93d0…` | `true` | 4 (worktree, src, mpg123, zstd) | 1 (output root) | absent | absent |
| `6de6d8dc…` | `true` | **8** (adds ffmpeg prefix, python prefix, python runtime, synthetic; `roots.model` is `null` and the renderer filters falsy roots at `stage-b-render-entitlements.py:18`, so it contributes no entry) | 1 (output root) | absent | absent |

> **Correction (2026-09-19, independent certification).** This table originally said **9**. The measured figure is **8**; the original count double-counted the absent `model` root. The identity findings in this memo are unaffected.

**No network entitlement appears in either render, and no entitlement key was added or
removed.** The difference is path membership only — i.e. **not** widening toward network,
but a **narrowing/shifting of filesystem read scope** between the two forms.

---

## 5. Disposition of the staged pre-live package (observed, not modified)

| Artifact | Observed state |
|---|---|
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json` | 1367 bytes; sha256 `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076`; **untracked** |
| `…/run-config.sha256` | `4be51d78…`; **untracked** |
| `…/source-identity.json` | `git_commit_sha ffbfc807387e0e56702236ac2cf55834d6b22c29`, `git_dirty_in_scope false`, 12 modules, digest `b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67`; **untracked** |
| `…/target-safety-artifact.json` | v3-bound (`receipt_schema_version: stage-b-app-sandbox.v3`), `artifact_digest 3393a386…`, `entitlement_inventory_digest 3a2c93d0…`, `run_config_digest 4be51d78…`, internal `validity` window 2026-09-15T17:25:56Z → 2026-09-16T17:25:56Z (window now elapsed); **untracked** |
| `docs/gate0/target-safety/*.json` (2 files) | **tracked**; both v2-bound (`receipt_schema_version: stage-b-app-sandbox.v2`), the older one with `entitlement_inventory_digest: null`, the newer carrying the baseline `c6e5d058…` |
| `docs/gate0/macos-stage-b-c2-v3-receipt.md` (S25) | **does not exist** → Step M not executed |
| `.stage-b-build/` (whole tree) | **untracked** working-tree build state |
| `docs/gate0/runs/` at HEAD | **no tracked file** — `git ls-files docs/gate0/runs` is empty |

This confirms from the artifact side that the Step-M evidence package was **not** created
and that the entire prospective v3 pre-live package is **untracked staged state**, not
durable evidence.

---

## 6. Parent-side `NOT_OBSERVED` list

- The historical (baseline-producing) `host-discovery.json` bytes: **not retained** in any
  worktree, tracked file or run artifact observable from this repository.
- The historical invocation arguments that produced the baseline discovery: **not recorded anywhere observed**.
- The historical `Cellar` formula versions for `ffmpeg`/other formulae at baseline time:
  **not recorded** (the currently installed `mpg123 1.33.7` and `zstd 1.5.7_1` postdate
  the platform's install receipt and were already installed before the baseline-era v2
  artifact was written, but no record binds them to the baseline render).
- Whether the baseline was rendered in **this** worktree path at all: **not recorded**.
- The baseline plist **bytes**: not retained; only the digest is recorded, corroborated
  once by the pre-rebuild working-tree file value.

---

## 7. Standing

This memo is parent-authored evidence, not a verdict. It is preserved for the synthesis
step and for the independent certification wave. Nothing in it authorizes a live probe, a
provider call, an entitlement change, or a promotion; and it explicitly does **not** claim
that the historical baseline is reconstructible.
