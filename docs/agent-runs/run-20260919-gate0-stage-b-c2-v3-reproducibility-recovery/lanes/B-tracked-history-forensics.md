# Lane B — tracked-history Step-D forensics (Gate-0 Stage-B C² v3 pre-live generation)

**Lane question:** independently reconstruct, **from Git-tracked evidence only**, the historical
Step-D story for the Gate-0 Stage-B C² v3 pre-live generation — in particular the renderer input
set behind the recorded baseline entitlement digest
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

**Final determination (one line):** the baseline is **NET-RECONSTRUCTIBLE = NO /
`NOT_RECONSTRUCTIBLE`** — the renderer is provably unchanged and the *shape* of its historical input
set is recoverable from tracked evidence, but the two environment-versioned Homebrew Cellar path
strings that are the only remaining free inputs were never recorded in any tracked artifact at any
commit, so the exact historical input set cannot be legitimately rebuilt from Git.

---

## 1. Mandatory preflight tuple

| Item | Value |
|---|---|
| run_id | `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` |
| lane_id | `B-tracked-history-forensics` |
| repository_root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| worktree_path | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/B-tracked-history-forensics` |
| branch (`git rev-parse --abbrev-ref HEAD` equivalent: `branch --show-current`) | `agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/B-tracked-history-forensics` |
| base_sha (contract) | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| **observed HEAD (`git rev-parse HEAD`)** | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| **observed branch** | `agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/B-tracked-history-forensics` |
| **observed `git status --porcelain`** | *(empty — clean)* |
| write_mode | `REVIEW_ONLY` |
| allowed_write_paths | `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/B-tracked-history-forensics.md` |
| declared_model / declared_reasoning | `deepseek-flash` / `high` |

**Preflight result:** HEAD == base_sha, branch matches the contract exactly, working tree clean.
No BLOCKED condition. `git rev-list --count HEAD` = 474.

### Observed effective model / reasoning

`effective_model_verification = OBSERVED_VIA_RUNTIME_CONFIG_SURFACE`

- Surface inspected: `~/.dsh/settings.yaml` → `agent-default-model:` = `provider: deepseek-official`,
  `model: deepseek-flash`, `reasoningEffort: high`.
- Environment surface inspected: `env | grep -i -E 'dsh_|model|reason'` → only `DSH_WEB_URL`,
  `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`; **no** model or reasoning variable is exported.
- The harness `subagent` tool exposes no `provider` / `model` / `reasoning_effort` override, so no
  lane-local override is possible or present.
- **Caveat:** no per-turn runtime echo of the in-flight model identity (response metadata) was
  exposed to this lane, so the effective model is verified at the *config* surface, not by a
  per-request attestation. Recorded as observed-with-caveat rather than as an unqualified `VERIFIED`.

### Prohibitions honoured (audit statement)

No live Stage-B probe, no hostname/provider-shaped network attempt, no provider/cloud inference, no
model download, no dependency install, no entitlement or signing change, no MPS/CUDA, no
protected/archive/scored/held-out media access, no destructive git operation, and no file modified
other than this memo. The only computation performed beyond `git`/text reads is **one** deterministic
renderer derivation (§4.2) — a single code-derived input set, with **no enumeration of input
permutations and no search for the target digest**. Nothing in this lane iterated over Homebrew
versions or any other candidate input to reach `c6e5d058…`.

---

## 2. Files and commits inspected (exhaustive)

### 2.1 Tracked files read (all at base SHA `425d4b10`, path relative to the lane worktree)

| Path | What was extracted |
|---|---|
| `scripts/stage-b-render-entitlements.py` | full body (27 lines); `render()`, `exact()`, `FORBIDDEN`, `plistlib.dumps(..., sort_keys=True)` |
| `scripts/stage-b-discover-host.py` | full body (127 lines); `main()`, `tool_root()`, `dependency_roots()`, `tree_dependency_roots()`, `identity()`, mpg123/zstd Cellar glob |
| `scripts/stage-b-build-app.sh` | full body (23 lines); exact discovery/renderer argv and `STAGE_B_*` env defaults |
| `scripts/target-safety-validate.py` | full body (287 lines); `_entitlement_check()` → `digest_bytes(raw)` provenance of `entitlement_inventory_digest` |
| `scripts/stage-b-signed-controller.py` | `write_run_evidence()` (`:636-681`), incl. `live_v3_probe_executed: False` (`:680`) |
| `src/gate0/feasibility/macos_stage_b_target_safety.py` | `artifact_digest()` (`:192-201`), `generate_target_safety_artifact()` (`:260+`), configuration-binding key set (`:66`, `:256`, `:298`, `:446`) |
| `src/gate0/identity.py` | `digest_bytes()` (`:21-24`) = plain `hashlib.sha256(value).hexdigest()` |
| `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | revision 9 (2311 lines): baseline table `:34-44`, Global Constraint 2 `:71`, Task 3 `:442-648`, Task 16 `:1643-1701`, Task 19 constants `:1653`, Task 20 Steps A–P `:1878-1985` |
| same plan, earlier revisions via `git show` | `b83479d` (rev 1), `511fa90` (rev 2), `d1945ba` (rev 3), `8ec3d41` (rev 4), `5982988` (rev 5), `a01b943` (rev 6), `6ba4ecc` (rev 7), `60aeab3` (rev 8) |
| `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | revision-history rows `:26-32`; §28 Swift/re-sign entitlement-invariance wording `:1145-1158`; §47.2; §30 |
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` | full 948 lines: Task-20 record `:77-131`, re-render-invariance addendum `:204-233`, owner byte-invariance ruling + Steps A–D + Case B `:237-336`, B1/B2 findings `:361-923`, not-yet-executed `:942-947` |
| `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` | 1490 lines (read `:585-659`, `:1015-1044`, targeted greps): signed-bundle read-only inventory prose `:599`, 794-passed baseline `:630`, planning measurements `:1029-1031`, P9 byte-for-byte invariant `:1037-1038` |
| `docs/agent-runs/run-20260913-macos-stage-b-signed-continuation/stage-b-terminal-report.md` | full 70 lines: earlier broader entitlement set `:26-29`, bundle path `/private/tmp/vip-stage-b-signed-build5` `:22` |
| `docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/ffmpeg-remediation.md` | full: "resolved Cellar paths" asserted but not enumerated (`:31-33`) |
| `docs/agent-runs/run-20260913-macos-stage-a/lanes/ffmpeg.md` | full: lane interpreter/venv provenance; no Homebrew version table |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | full: worktree `:7`, base HEAD `:9`, entitlement-extraction command `:50-58`, target-safety inputs `:72-80`, **verbatim v2 run-config `:86-105`**, identity table `:112-121` (incl. `entitlement_inventory_digest` `:117`), §5 prerequisites `:232-268`, "no Gate promotion" `:376` |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | full (single-line canonical): `configuration_binding.entitlement_inventory_digest` = `c6e5d058…`, `run_config_digest`, `run_config_path`, C07 evidence path |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json` | `configuration_binding` = all `null` (Phase-A, no signed bundle) |
| `docs/gates/gate0/COORDINATOR_STATE.md` | full: maturity/evidence state `:14`, `:17`, no-promotion `:25`, `:28` |
| `tests/gate0/conftest.py` | `BASELINE_ENTITLEMENT_SHA` `:141`, use `:859` |
| `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` | `BASELINE_ENTITLEMENT_SHA` `:32`, uses `:38`, `:88` |
| `tests/gate0/unit/test_stage_b_entitlements.py` | full: renderer exercised only with synthetic `/tmp` roots; never compared to the baseline |
| `tests/gate0/unit/test_stage_b_entitlement_runtime_root.py` | full: synthetic Cellar roots (`python@3.14/3.14.7`, `ffmpeg/9.0.1_1`) |
| `.gitignore` | full: `.stage-b-build/` is **not** listed |

### 2.2 Commits inspected (`git log`, `git show`, `git log -S`, `git ls-tree`, `git merge-base`)

`425d4b1` (base/HEAD), `ca6e940`, `eaf1147`, `f32d7c5`, `38f9b3f`, `368796d`, `ffbfc80`, `90501ce`,
`04efc34`, `a6c09df`, `215f06e`, `15901e2`, `e9d4f78`, `e317bf9`, `ff7acf6`, `7499fd4`, `c838952`,
`eb20cda`, `e500f5d`, `42d64a9`, `2bd1563`, `81f85c9`, `ea0b236`, `2a7bb77`, `6be5c45`, `23be296`,
`5766a5c`, `32cfddb`, `05202c9`, `fe3a646`, `d84ad2d`, `8634264`, `90d3b02`, `a8ab9bb`, `de9085b`,
`7de380f`, `60aeab3`, `6ba4ecc`, `a01b943`, `5982988`, `8ec3d41`, `9a76dcd`, `d1945ba`, `6ccddcb`,
`511fa90`, `b83479d`, `237face`, `2b9be1c`, `ffaeb58`, `bf71a67`, `c3e8e65`, `26150bb`, `53b9087`,
`5ba72ad`, `734001e`, `b9d92f6`, `922cbef`, `82a4beb` (side branch `research/macos-native-transition-codex-20260913`), `e551bec` (local `main`).

**Blob identities inspected directly:** `77451d264f37d0290175bedacfe7c090371760a8`
(`stage-b-render-entitlements.py` @ `9a76dcd` **and** @ `HEAD`), `3ce8c3875ddf23539a26c67895dc96179dc3bf23`
(`stage-b-discover-host.py` @ `9a76dcd` **and** @ `HEAD`), `09060add4a3ae609ae4e9b95c14c83f558346263`
(`stage-b-build-app.sh` @ `9a76dcd` and @ `HEAD`), and the pre-`b9d92f6` renderer/discovery blobs
`e04fadc37bc97136bbe1e3908859957ebb40155f` / `ef44f7ffc5fa176aa435764c427a9a996505a7f8`.

**Cross-cutting searches run:** `git grep` for `c6e5d058…`, `mpg123`, `zstd`, `Cellar`,
`tool_dependency_roots`, `host-discovery`, `entitlement_inventory_digest`,
`BASELINE_ENTITLEMENT_SHA`; `git log --all -S` for the digest, for `host-discovery`, for `mpg123`/`zstd`;
`git log --all --diff-filter=A --name-only` filtered for `entitlements`; `git check-ignore`.

---

## 3. Q1 — What exact inputs determine the rendered entitlement bytes?

Derived by reading the renderer/discovery sources, not prose.

### 3.1 The byte-producing expression

`scripts/stage-b-render-entitlements.py:26`:

```python
pathlib.Path(a.output).write_bytes(plistlib.dumps(render(d, root), sort_keys=True))
```

and `render()` (`:13-20`):

```python
roots = discovery.get("roots", {})
read  = [roots.get(k) for k in ("worktree","worktree_src","python","python_runtime",
                                "model","synthetic","ffmpeg","ffprobe")]
read.extend(discovery.get("tool_dependency_roots", []))
read.extend(discovery.get("python_dependency_roots", []))
read  = [exact(x) for x in read if x]
write = exact(output_root, writable=True)
return {"com.apple.security.app-sandbox": True,
        "…files.absolute-path.read-only":  sorted(set(x + "/" for x in read)),
        "…files.absolute-path.read-write": [write + "/"]}
```

Therefore the rendered bytes are a pure function of: (a) the truthy members of
`roots.{worktree, worktree_src, python, python_runtime, model, synthetic, ffmpeg, ffprobe}`,
(b) `discovery["tool_dependency_roots"]`, (c) `discovery["python_dependency_roots"]`,
(d) the `output_root` argument, plus (e) renderer literals (the two plist keys, `True`, the `"/"`
suffix, `sorted(set(...))`, `sort_keys=True`).
`exact()` (`:7-11`) applies `pathlib.Path(...).expanduser().resolve()` and rejects `FORBIDDEN`
roots and over-broad `/Users/*` roots.

### 3.2 Exact input variables and where each is produced

| # | Input variable (as named in code) | Produced by | Class |
|---|---|---|---|
| 1 | `roots.worktree` | `stage-b-discover-host.py:125` from `--worktree` (**build script `:11` passes `"$ROOT"`**) | **Config/literal-derived** (script-relative repo root), not random environment |
| 2 | `roots.worktree_src` | `:125` = `worktree + "/src"` | Derived from #1 |
| 3 | `roots.python` | `:125` = `tool_root(--python)`; **not passed by the build script → `null`** | Not supplied on the governed path |
| 4 | `roots.python_runtime` | `:110-115`, `:125` = `--python`'s `parent.parent`; not passed → `null` | Not supplied on the governed path |
| 5 | `roots.model` | `:93-108` = `--model-root`, else first `model_root`/`model_path`/`model_dir` found recursively in `--stage-a-receipt`; not passed → `null` | Not supplied on the governed path |
| 6 | `roots.synthetic` | `:125` = `--synthetic-root`; not passed → `null` | Not supplied on the governed path |
| 7 | `roots.ffmpeg`, `roots.ffprobe` | `:125` = `tool_root(--ffmpeg/--ffprobe)`; not passed → `null` | Not supplied on the governed path |
| 8 | `roots.output` | `:125` = `--output-root`; **build script `:11` passes `${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}`** where `BUILD_ROOT=${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}` (`:4`) | **Environment-derived** (overridable env var) |
| 9 | `output_root` argument to `render()` | renderer `:24` = `--output-root` else `roots.output` (**build script `:12` passes the same expression as #8**) | Same as #8 |
| 10 | `tool_dependency_roots` | `:116` = `sorted(set(dependency_roots(--ffmpeg) + dependency_roots(--ffprobe) + tree_dependency_roots(tool_root(--ffmpeg))))` — all empty when `--ffmpeg/--ffprobe` are absent — **plus `:120-123`** `sorted(Path("/opt/homebrew/Cellar").glob(formula + "/*/lib"))[-1]` for `formula in ("mpg123","zstd")` | **Environment-derived and version-bearing** (last sorted Cellar version dir) |
| 11 | `python_dependency_roots` | `:124` = `tree_dependency_roots(python_runtime)`; `null` runtime → `[]` | Empty on the governed path |
| 12 | Renderer literals | `stage-b-render-entitlements.py:6`, `:20` | **Literal** |
| 13 | **NOT inputs** | `schema_version`, `signing` (`identity()`), `tools{...}` digests, `hosts_digest`, file mtimes | These are written into `host-discovery.json` but **never read by `render()`**. **The signing identity is not an input to the entitlement bytes.** |
| 14 | Precondition on every non-null root | `:125` wraps each root in `resolved()` = `Path.resolve(strict=True)` | Every non-null root **must exist** at discovery time, else the key is `null` |

### 3.3 Effective input set on the governed path (`scripts/stage-b-build-app.sh`)

Because the build script passes **only** `--output`, `--worktree "$ROOT"`, `--output-root …`, and the
renderer is invoked with the same `--output-root`, the bytes reduce to exactly **five strings**:

```
read-only[0]  <worktree>/                 i.e. ROOT/
read-only[1]  <worktree>/src/
read-only[2]  /opt/homebrew/Cellar/mpg123/<VERSION>/lib/
read-only[3]  /opt/homebrew/Cellar/zstd/<VERSION>/lib/
read-write[0] <output-root>/
```

`read` is `sorted(set(...))`, so the order is lexicographic. `/tmp`-style or `/Users/yusuf`-style
over-broad roots are rejected by `exact()` before hashing.

---

## 4. Q2 — Which historical inputs are **proven** by tracked evidence?

### 4.1 Proven (exact bytes/values recoverable from a tracked artifact or commit)

| Input | Proof (tracked) | Strength |
|---|---|---|
| Renderer code identity **at the baseline commit and at HEAD** is the same | `git ls-tree 9a76dcd` and `git ls-tree HEAD` both give `77451d264f37d0290175bedacfe7c090371760a8` (renderer) and `3ce8c3875ddf23539a26c67895dc96179dc3bf23` (discovery); the pair changed only once, at `b9d92f6`, before `9a76dcd`. So "the unchanged renderer" is a Git fact, not an assertion. | **Proven** |
| `worktree` = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | target-safety JSON C07 evidence `source` = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements`; C04 `source` = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/src/gate0/feasibility/macos_stage_b_network.py`; `macos-stage-b-c2-v2-receipt.md:7` ("Worktree: …") and `:88` (`"repo_root"`) | **Proven** |
| `worktree_src` = `…/video-intelligence-pipeline-gate0/src` | derivation #2 plus the C04 `source` path above | **Proven** |
| Baseline read-only set = **exactly** `{ROOT, ROOT/src, mpg123 lib dir, zstd lib dir}` (4 entries) | `run-20260913-gate0-stage-b-c2-implementation/ledger.md:599` — "the bundle grants read-only only to the repo root, `src/`, and the mpg123/zstd lib dirs" — written in the same commit (`237face`) that first recorded the baseline digest, plus the code path in §3.3 (no `--python/--ffmpeg/--ffprobe/--model-root/--synthetic-root` on the governed path) | **Proven** |
| Formula **names** `mpg123`, `zstd` (and only these two) | `scripts/stage-b-discover-host.py:120` `for formula in ("mpg123","zstd")`; corroborated by `…implementation/ledger.md:599` | **Proven** |
| The **digest value** `c6e5d058…` was a real SHA-256 of a real file | `macos-stage-b-c2-v2-receipt.md:117` and target-safety JSON `configuration_binding.entitlement_inventory_digest`, both produced by `target-safety-validate.py:122-152` via `digest_bytes(raw)` over the bytes of `--entitlement-inventory` (`…/.stage-b-build/StageBSandboxRunner.entitlements`, per the v2 receipt `:79`). The tracked artifact is internally self-consistent: its own recorded `artifact_digest` **recomputes** to `9d431186a0179a416de3bb0b79b7f1b5406853007815cc24efdc24cd5938cc9d` and its file SHA-256 is `5abf03a8f62d1044c8c7dcf96e1b4ad5b8a8c02bc9d0bd0786f06207d53675c2`, both matching `macos-stage-b-c2-v2-receipt.md:112-115`. | **Proven as a recorded measurement event** (timestamp `2026-09-13T22:27:45+00:00`) |
| The **v2 runner run-config** bytes | Reproduced **verbatim** in `macos-stage-b-c2-v2-receipt.md:86-105` (all 15 keys, absolute) | **Proven — but see §6: this is a *runner* config, not the renderer/discovery input set** |
| No tracked test verifies the baseline against a real render | `git grep BASELINE_ENTITLEMENT_SHA` → plan `:1653`, `conftest.py:141/859`, `test_macos_stage_b_v3_sandbox.py:32/38/88`; all are fixture-constant uses. `test_stage_b_entitlements.py` renders only synthetic `/tmp` roots. | **Proven (negative)** |

### 4.2 The one deterministic derivation performed (declared — not a hash search)

To validate the §3 reading rather than to search for the target, exactly **one** input set was
rendered, using the tracked build-script argv plus the host's *current* Cellar versions read
read-only from `/opt/homebrew/Cellar` (`mpg123/1.33.7`, `zstd/1.5.7_1`):

```
worktree              = /Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_src          = …/video-intelligence-pipeline-gate0/src
output / output_root  = …/video-intelligence-pipeline-gate0/.stage-b-build/output
tool_dependency_roots = ["/opt/homebrew/Cellar/mpg123/1.33.7/lib",
                         "/opt/homebrew/Cellar/zstd/1.5.7_1/lib"]
python/model/synthetic/ffmpeg/ffprobe/python_runtime = None ; python_dependency_roots = []

→ sha256(plistlib.dumps(render(d, output_root), sort_keys=True))
  = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
```

This equals **exactly** the "environment-current" digest recorded in the v3 ledger (`:94`, `:163`),
and the resulting plist has 4 read-only entries matching the ledger's listed 5 paths (`:103-109`).
**Consequence:** the §3 input-set derivation is confirmed correct, and the baseline divergence is
localised to inputs that Git does not record (the two `<VERSION>` strings and/or the output-root env
value). This was a single derivation; **no permutations were enumerated**, and the target digest
`c6e5d058…` was never used as a search objective.

### 4.3 Not proven (rendered unresolved)

| Input | Status |
|---|---|
| `mpg123` Cellar `<VERSION>` at baseline measurement time | **NOT recorded anywhere in tracked history.** No tracked file anywhere (`git grep` over HEAD, and `git log --all -S` over `mpg123`/`zstd`) names any mpg123 or zstd version other than the *current* `1.33.7` / `1.5.7_1` (which appear only in the post-hoc v3 ledger). |
| `zstd` Cellar `<VERSION>` at baseline time | Same. |
| `STAGE_B_OUTPUT_ROOT` / `STAGE_B_BUILD_ROOT` values at baseline build time | The build script's *defaults* are `$ROOT/.stage-b-build` and `$ROOT/.stage-b-build/output` (`:4`, `:11-12`), and the rendered read-write root implied by tracked prose is `…/.stage-b-build/output/`. The **actual env values** of that build were never recorded. |
| The raw baseline plist bytes | Never tracked (§6). |
| The raw baseline `host-discovery.json` | Never tracked (§6). |

---

## 5. Q3 — Which historical inputs are **missing** (unrecoverable at any commit)?

1. **`mpg123` Cellar version string** at baseline measurement time — the sole decisive free input on
   the governed path, together with (2).
2. **`zstd` Cellar version string** at baseline measurement time.
3. **The baseline-era `STAGE_B_OUTPUT_ROOT` / `STAGE_B_BUILD_ROOT`** values (only the script defaults
   are tracked; the rendered write-root is corroborated only for the *current* render).
4. **The raw baseline entitlements plist bytes** — only the SHA-256 survives.
5. **The raw baseline `host-discovery.json`** — never tracked and overwritten in place.
6. **The renderer invocation / build log** for the baseline build — never tracked.
7. *(Not an input, listed to close the question:)* the signing identity, bundle identifier, tool
   digests and `hosts_digest` are **not** inputs to the entitlement bytes (they are written to the
   discovery JSON but never read by `render()`), so their absence does not affect reconstructibility.

Everything else in the input set *is* recoverable: the renderer/discovery/build-script code
identities, the worktree/src paths, the two formula names, and the shape (4 read-only + 1 read-write).

---

## 6. Q4 — Can the OLD historical baseline legitimately be reconstructed?

## **NO.**

**State token: `NOT_RECONSTRUCTIBLE`.**

### Reasoning

- **Reconstructible in principle** would require: (i) a tracked input set whose bytes are exact, and
  (ii) the unchanged renderer. **(ii) holds as a Git fact** (blob `77451d26…` at `9a76dcd` and at
  `HEAD`; only one prior revision, `e04fadc…`, was replaced at `b9d92f6`). **(i) does not hold.**
- The tracked record pins the input set's *shape* (`…implementation/ledger.md:599`) and three of its
  five strings (`worktree`, `worktree_src`, and the read-write root's default), but the two Homebrew
  Cellar **version** strings — which the renderer interpolates verbatim into the plist and therefore
  into the digest — appear in **no** tracked artifact at **any** commit before the post-hoc v3 ledger.
- The one retained, digest-bound historical configuration artifact
  (`.stage-b-build/stage-b-v2-run-config.json`, reproduced verbatim at
  `macos-stage-b-c2-v2-receipt.md:86-105`) is a **runner** configuration — its keys
  (`model_root`, `synthetic_root`, `ffmpeg_path`, `output_root`, ports, weights digest) are consumed
  by `macos_stage_b_worker.py`/`RunnerConfig`, **not** by `stage-b-discover-host.py`. Mapping it onto
  the discovery argv is a *reconstruction choice*, not a record; the v3 ledger itself labels the
  resulting V1–V4 renders as reconstructions (`:288-290`) and reports that **none** matched.
- **A "plausible reconstruction that happens to match the hash" would not count, and was not
  attempted.** Enumerating Homebrew version strings (or any other candidate input) until
  `c6e5d058…` appears is precisely the forbidden brute-force. §4.2 performed **one** code-derived
  render and stopped.
- Corollary worth recording for the parent: the *environment-current* digest `3a2c93d0…` **is**
  fully reconstructible from tracked evidence plus today's host state (§4.2 reproduced it exactly),
  whereas the *historical* `c6e5d058…` is not. The gap is one class of input, not a renderer defect
  and not a code-identity question.

---

## 7. Q5 — Claim-by-claim verdicts

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 1 | The recorded baseline digest was **genuine** (recorded in a tracked file; tracked record corroborates it) | **CONFIRMED** | First tracked appearance at `237face` (2026-09-14 01:35:06 +0300): `docs/gate0/macos-stage-b-c2-v2-receipt.md:117` and `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` (`configuration_binding.entitlement_inventory_digest`). The value is a real file hash: `scripts/target-safety-validate.py:131` computes `digest_bytes(raw)` over the bytes of `--entitlement-inventory`, and the v2 receipt `:79` names that file as `.stage-b-build/StageBSandboxRunner.entitlements`. The tracked artifact is self-consistent (its recorded `artifact_digest` recomputes; its file SHA-256 matches `:112-115`). Also recorded at plan `:40` and `:1653`, `conftest.py:141`, `test_macos_stage_b_v3_sandbox.py:32`. **Nuance:** corroborated as a *measurement event* at `2026-09-13T22:27:45+00:00`, **not** by any tracked re-render. |
| 2 | Step D required literal **BYTE INVARIANCE** | **CONFIRMED** | Plan rev 9 Global Constraint 2, `:71`: "**No entitlement or signing-policy widening**; rendered entitlement policy **byte-identical** (Task 3 step 7)." Plan `:1908` (Task 20 Step D): "require the rendered entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**". Plan rev 1 `b83479d`: "The rendered entitlement policy must be **byte-identical** before and after the Swift change". Governing spec §28 `:1147-1154`: "must preserve, byte-identically where applicable: … a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input". Spec revision-5 row `:32`. v2 ledger `:1037-1038` (P9). v3 ledger `:237-241` (OWNER RULING: "Step D is **literal byte invariance**, not category-, key-set- or semantic-level policy invariance"). **Defect noted:** plan `:71`'s cross-reference "(Task 3 step 7)" is **dangling in revision 9** — `grep -i entitle` over plan lines `442-648` (Task 3) returns **zero** hits; Task 3 Step 7 (`:648`) is the commit step. Revision 1 (`b83479d`) did contain a "Step 6: Rebuild and re-sign, then verify the entitlement invariant" body; revision 9 does not. |
| 3 | The original renderer input set was **not durably retained** | **CONFIRMED** | v3 ledger `:257-271` (Step B: the only `host-discovery.json` on disk is the overwritten current one; tracked evidence records the digest and the path but "**neither carries the plist bytes nor the discovery inputs**"). Independently: `git ls-files` shows **0** files under `docs/gate0/runs/` and no `*.entitlements` *data* file ever added at any commit (`git log --all --diff-filter=A --name-only`); `.stage-b-build/` is **not** in `.gitignore` yet is **never tracked** (`git log --all -- .stage-b-build` empty). **Nuance:** the v2 **runner** run-config *is* retained verbatim (`macos-stage-b-c2-v2-receipt.md:86-105`), but it is not the renderer/discovery input set. |
| 4 | The **unchanged renderer** was tried with several evidence-supported reconstructions | **CONFIRMED** | v3 ledger `:286-298`: "`scripts/stage-b-render-entitlements.py` was **not modified**", with four variants V1–V4 derived from the retained v2 run-config. Independently confirmed that the renderer was not modified between the baseline era and HEAD: `git log -- scripts/stage-b-render-entitlements.py` → only `922cbef` (create) and `b9d92f6` (modify), both **before** `9a76dcd`/`HEAD`; blob `77451d26…` identical at `9a76dcd` and `HEAD`. |
| 5 | **None** reproduced the historical baseline | **CONFIRMED** | v3 ledger `:292-298` (V1 `7b3bd56b…`, V2 `cadcd77a…`, V3 `42edb78d…`, V4 `72592d6b…`; "**None reproduces the baseline**") and `:308-326` (Case B determination). No tracked record anywhere claims a match; the only tracked match claim concerns the *pre-rebuild on-disk file* (`:208-209`), not a re-render. **Epistemic limit:** the four variant runs are recorded, not reproducible from Git (their inputs are partly host-derived). |
| 6 | The baseline was **NOT** replaced | **CONFIRMED** | Plan `:40` at HEAD still reads `c6e5d058…`; the value was never *removed* from the plan at any revision 4→9 (`git show <rev>:plan \| grep -c c6e5d058` = 4 at `8ec3d41`, `5982988`, `a01b943`, `6ba4ecc`, `60aeab3`, `7de380f`). `tests/gate0/conftest.py:141` unchanged since its single introducing commit `de9085b`; `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32` unchanged since `e317bf9`. v3 ledger `:325`: "The baseline was **not** replaced. No environment-current digest was recorded as satisfying Step D." **Nuance:** the *on-disk, untracked* `.stage-b-build/StageBSandboxRunner.entitlements` **was** overwritten by the authorized rebuild (v3 ledger `:249-255`) — that is the file, not the recorded baseline. |
| 7 | The Step-M evidence package was **NOT** created | **CONFIRMED** *(as a Git-tracked-history fact)* | `git ls-files \| grep -c docs/gate0/runs` = **0**; `git log --all -- docs/gate0/runs` empty; `docs/gate0/macos-stage-b-c2-v3-receipt.md` exists at **no** commit; `docs/gate0/macos-stage-b-c2-v3-closeout.md` exists at **no** commit. v3 ledger `:193-195` and `:326`. **Nuance / boundary:** the ledger records that Step F–J outputs were *staged uncommitted* at `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/` (`:333-336`); that is a **local artifact** question owned by lane C, and Step M is defined as the **commit** (plan `:1942-1957`), which does not exist. |
| 8 | The live v3 Stage-B probe was **NOT** executed | **CONFIRMED** *(negative, established by tracked absence + tracked non-execution statements)* | No v3 receipt, no v3 run-evidence package, and no live-run artifact exists at any commit (see #7). v3 ledger `:942-947`: "`LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; … no gate promotion". The Step-M/P gate that would precede a live run was never reached (plan `:1977-1979`). The v3 run-evidence writer hard-codes `live_v3_probe_executed: False` (`scripts/stage-b-signed-controller.py:680`) and `lifecycle_runtime_feasibility = "NOT_OBSERVED"`. The v2-era live probe was likewise blocked (v2 receipt `:232-268`; `COORDINATOR_STATE.md:22-24`). **Not independently falsifiable from Git alone** — it is an absence-of-evidence conclusion corroborated by explicit tracked statements. |
| 9 | No Gate-0 promotion occurred | **CONFIRMED** | `COORDINATOR_STATE.md:14`, `:17`, `:25`, `:28` ("maturity `M3_SYNTHETIC_READY` … no Gate promotion"); `macos-stage-b-c2-v2-receipt.md:376`; no v3 receipt and no v3 closeout exists at any commit, and the plan requires the closeout identity before any promotion path (plan `:1971-1979`). **Ambiguity:** `COORDINATOR_STATE.md` is **stale** — its last modifying commit is `7de380f` (2026-09-14 14:34), i.e. *before* the entire v3 run, and it still states "Implementation is **NOT AUTHORIZED** … the plan must not be executed" (`:28`) while the v3 run demonstrably executed. That file is therefore not a current-state authority; it is nonetheless the tracked "no promotion" record and it was never updated to claim a promotion. |

---

## 8. Q6 — Artifacts that could have preserved the input set but did not; ambiguities

### 8.1 Tracked/local artifacts that *could* have preserved the input set

| Artifact | Why it could have preserved it | What actually happened |
|---|---|---|
| `.stage-b-build/host-discovery.json` | It *is* the renderer input (`--discovery`), containing all 11 input variables verbatim | Untracked and **overwritten in place** by the authorized rebuild (v3 ledger `:261-263`). Never in Git. |
| `.stage-b-build/StageBSandboxRunner.entitlements` | The literal byte object whose hash is the baseline | Untracked; overwritten (v3 ledger `:249-255`). Never in Git. |
| The round-11 **build log** | Allegedly captured the pre-rebuild file hash == baseline (v3 ledger `:208-209`, `:251-253`) | **Untracked**; only an assertion inside the tracked ledger survives. This is the *only* corroboration of the "genuine" claim beyond the target-safety artifact. |
| `.stage-b-build/output/` | Could have retained run artifacts | Retains none (v3 ledger `:271`). |
| `.stage-b-build/stage-b-v2-run-config.json` | **Was** retained and **is** reproduced verbatim in tracked Git (`macos-stage-b-c2-v2-receipt.md:86-105`) | Retained — but it is a **runner** config, not the discovery/renderer input set, so it constrains only a *reconstruction*, not the recorded input. |
| `tests/gate0/conftest.py` / `test_macos_stage_b_v3_sandbox.py` | Could have pinned and **mechanically verified** a fresh render against the baseline | Pin the digest only as a *fixture constant* (`:141`, `:32`); no tracked test renders the real environment or compares to `BASELINE_ENTITLEMENT_SHA`. The only renderer test uses synthetic `/tmp` roots (`tests/gate0/unit/test_stage_b_entitlements.py`). **The repository therefore has no mechanical guard that could have detected the loss earlier.** |
| `docs/gate0/target-safety/*.json` | Records the digest **and** the entitlements path (C07 `source`) | Does exactly that — the strongest retained binding — but not the bytes or the discovery inputs (v3 ledger `:267-270`). |

### 8.2 Ambiguities / self-contradictions in the historical record

1. **The plan's baseline header is an unattested measurement attribution.** Plan `:34` says
   "Measured baseline values (measured at HEAD `9a76dcd443156fa663c80b4b412ac8f4fea02da1`)". The
   digest was already recorded in tracked Git at `237face` (2026-09-14 01:35), and the header itself
   first appears only at `8ec3d41` (rev 4, 06:56) — after `9a76dcd` (06:49). No tracked measurement
   log supports the `9a76dcd` attribution. **`NOT_OBSERVED`** as a measurement event.
2. **The same "measured baseline" block is demonstrably rot-prone.** Its `794 passed, 2 deselected`
   entry was falsified by wall-clock time-rot (v3 ledger B1, `:365-372`: `25 failed, 769 passed`).
   A block that was already wrong about a deterministic count is weak authority for a
   host-dependent digest. (v3 ledger `:117-120` itself calls the baseline defect "the same defect
   class as Finding B1".)
3. **Two different historical entitlement *shapes* coexist in tracked prose.** The v2-era C² build
   read-only set was `{repo root, src, mpg123, zstd}` (`…implementation/ledger.md:599`, matching the
   post-`b9d92f6` renderer + build-script argv), while the earlier signed-continuation build at
   `/private/tmp/vip-stage-b-signed-build5` had "read-only exceptions for source, Python venv/Cellar
   dependencies, model, synthetic root, and FFmpeg dependencies"
   (`stage-b-terminal-report.md:26-28`, matching the **pre-`b9d92f6`** renderer
   `read = [worktree_src, python, model, synthetic, ffmpeg, ffprobe]`). A reader who conflates those
   two builds will reconstruct the wrong input set. The baseline's attribution to the
   `.stage-b-build` file is resolvable only through the v2 receipt's C07 evidence path (`:79`) — and
   the plan's own table dropped that path pointer: revision 2 said
   "Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`)"
   (`511fa90:33`), whereas revision 9 (`:40`) names no file at all.
4. **Plan Global Constraint 2 cites a step that no longer exists** (see §7 #2). The only *complete*
   byte-invariance procedure in revision 9 is Task 20 Step D (`:1906-1908`), which is a Step-D
   precondition inside the very task that blocked; revision 1's pre/post plist `diff` procedure
   (`b83479d`, "Step 6: Rebuild and re-sign, then verify the entitlement invariant") was **removed**
   in later revisions. So the plan simultaneously requires byte-identity and, in its canonical
   revision, provides no executable in-repo mechanism to establish it from tracked inputs.
5. **`COORDINATOR_STATE.md` is stale and self-contradicting** with the executed run (see §7 #9).
6. **The claim "the baseline was measured in an environment whose versions/paths differed" is an
   inference, not a tracked observation.** v3 ledger `:111-112`, `:169-174`, `:219-223` assert it;
   the same ledger's Step C table (`:273-284`) shows the *current* Cellar paths **EXIST**, and no
   tracked artifact records the baseline-era versions. The divergence is real (proved by §4.2), but
   its attribution to *versions* specifically — as opposed to the output-root env var — is not
   itself established by tracked evidence. Stated as an ambiguity, not a refutation.
7. **The pre-rebuild "the file DID hash to the baseline" claim rests entirely on one untracked
   build log** (v3 ledger `:204-216`). It is plausible and consistent with the target-safety
   artifact's timestamped binding, but it is **not independently verifiable from Git**.

---

## 9. `NOT_OBSERVED` list (tracked-evidence gaps in this lane)

- `NOT_OBSERVED` — baseline-era `mpg123` and `zstd` Homebrew Cellar **version** strings (no tracked
  record anywhere at any commit).
- `NOT_OBSERVED` — baseline-era `STAGE_B_OUTPUT_ROOT` / `STAGE_B_BUILD_ROOT` values.
- `NOT_OBSERVED` — raw baseline entitlements-plist bytes (only the SHA-256 is retained).
- `NOT_OBSERVED` — raw baseline `host-discovery.json`.
- `NOT_OBSERVED` — the round-11 build log (the sole alleged corroboration of the pre-rebuild hash).
- `NOT_OBSERVED` — any tracked measurement record for the plan's "measured at HEAD `9a76dcd`"
  attribution.
- `NOT_OBSERVED` — independent reproduction of the v3 ledger's V1–V4 variant digests from Git alone
  (their inputs are partly host-derived and were not retained).
- `NOT_OBSERVED` — any tracked test that mechanically verifies a real render against
  `BASELINE_ENTITLEMENT_SHA` (none exists).
- `NOT_OBSERVED` — any tracked v3 live-run receipt, v3 evidence package, v3 receipt or v3 closeout.
- `NOT_OBSERVED` — a per-turn runtime echo of this lane's effective model identity (config-surface
  observation only; see §1).
- `NOT_OBSERVED` — contents of untracked `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/`
  (deliberately outside this lane; local-artifact inventory is lane C's scope).

---

## 10. Final verdict

**Verdict — the historical Step-D story is genuine but not reproducible from Git: the recorded
baseline `c6e5d058…` was a real, tracked, timestamped hash of a real entitlements file produced by
the provably unchanged renderer, Step D demanded literal byte invariance, the original discovery
input set was never durably retained, four evidence-based reconstructions with the unmodified
renderer all failed, and the baseline, the Step-M package, the live probe and any Gate-0 promotion
remain untouched — and because the two environment-versioned Homebrew Cellar path strings that are
the only remaining free inputs were never tracked at any commit, the old baseline is
`NOT_RECONSTRUCTIBLE` from Git-tracked evidence (a from-code derivation of the *current* render
reproduces the ledger's `3a2c93d0…` exactly, localising the gap to exactly those untracked inputs).**

**`RECONSTRUCTIBLE` / `NOT_RECONSTRUCTIBLE` / `NOT_OBSERVED` for the old historical baseline:**
### `NOT_RECONSTRUCTIBLE`
