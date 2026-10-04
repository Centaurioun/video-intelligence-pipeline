# LANE-A — Build / Sign Dataflow (REVIEW_ONLY)

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Lane:** `LANE-A-build-sign-dataflow`
**Task:** trace the *actual current implementation* `input -> build command -> output root -> .app path -> signing -> verification`.
**Mode:** DESIGN RESEARCH ONLY / REVIEW_ONLY. **No proposed fix. No recommended architecture. Dataflow only.**
**Subject under review (read-only, not modified):** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` §6 `P9`, §7.2 (the accepted defect `P-MB-14` / `U-12`).

---

## 0. Preflight (verbatim, observed)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A
branch=agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-A-build-sign-dataflow
base_sha=59b8bfaeeab9aa74763543755c38ca4384102687
write_mode=REVIEW_ONLY
allowed_write_paths=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-A-build-sign-dataflow.md
```

Preflight commands, run first, with `workdir=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A`:

```console
$ git rev-parse HEAD
59b8bfaeeab9aa74763543755c38ca4384102687
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-A-build-sign-dataflow
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A
```

`observed head_sha = 59b8bfaeeab9aa74763543755c38ca4384102687` **==** `base_sha`. **Preflight PASS.** `git status --porcelain` on the lane worktree was **empty** at preflight. `[MEASURED: git rev-parse HEAD; git rev-parse --abbrev-ref HEAD; git status --porcelain]`

### 0.1 Model / reasoning declaration with observable evidence

| Item | Value | Basis |
|---|---|---|
| Intended provider | `deepseek-official` | spawn contract (this lane's task text) |
| Intended model | `deepseek-flash` | spawn contract |
| Intended reasoning | `high` | spawn contract |
| **Effective** provider | `deepseek-official` | supported runtime config |
| **Effective** model | `deepseek-flash` | supported runtime config |
| **Effective** reasoning effort | `high` | supported runtime config |

Evidence basis — the only runtime identity surface I can observe from inside this session:

```console
$ cat ~/.dsh/settings.yaml
...
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
$ env | grep -i '^DSH_'
DSH_HOME=/Users/yusuf/.dsh
DSH_SESSION_ID=f31d01ed-7920-4bff-bf27-e2fe77f01bbb
DSH_SHELL=1
DSH_WEB_URL=http://127.0.0.1:3080
```

`[MEASURED: cat ~/.dsh/settings.yaml; env | grep -i '^DSH_']`

**Honest limitation.** `~/.dsh/settings.yaml` exposes a **per-agent default** model target (`agent-default-model`), not a per-turn record of the model that actually served this turn, and there is **no harness runtime identity line** visible to me in this session's tool output. The `DSH_*` environment exposes no model/reasoning field. I therefore claim the effective provider/model/reasoning as **`deepseek-official` / `deepseek-flash` / `high`**, consistent with the spawn contract, on the basis of the supported runtime config — and I explicitly record that I **cannot** independently verify the served model from this session. `[NOT_OBSERVED: a per-turn served-model record or harness runtime identity line.]`

Reasoning difficulty check: the lane is trace-only, deterministic source reading plus read-only artifact observation. It is **not** materially harder than `high`. No `ESCALATION_REQUIRED`.

### 0.2 Evidence-labelling convention

Every factual claim below carries one of `MEASURED`, `INFERRED_FROM_CODE`, `INFERRED`, or `NOT_OBSERVED`, as this lane's contract requires.

Note on taxonomy: repository `AGENTS.md` §6 defines five assertion-level evidence classes and makes `NOT_OBSERVED` an availability/status condition, not a class. In this memo, **`MEASURED` means "I ran the stated command and quote its observed output"**, and backtick-quoted `file:line` source readings are also labelled `MEASURED` because the source bytes were read deterministically by the file tool; where I state what those lines *mean* for the dataflow without executing them, I label it `INFERRED_FROM_CODE`. Repository-taxonomy equivalents: source readings ≈ `MATCHED`; my semantic interpretation ≈ `EDITORIAL_INFERENCE`.

---

## 1. Scope

**Assigned read scope:** `scripts/stage-b-build-app.sh`, `scripts/stage-b-render-entitlements.py`, `scripts/stage-b-discover-host.py`, `scripts/stage-b-signed-controller.py`, `scripts/run-stage-b-feasibility.sh`, `scripts/verify-stage-b-sandbox.py`, `scripts/target-safety-validate.py`, `src/gate0/feasibility/**`, `src/gate0/identity.py`, `macos/stage_b/**`, `.gitignore`, `docs/gate0/**`, the frozen rev-9 plan (read-only), the 774-line spec §7.2 + `P9` only, and read-only inspection of retained `.stage-b-build/` artifacts in the **canonical** worktree.

**Assigned write scope:** exactly one file —
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-A-build-sign-dataflow.md`
(absolute: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-A-build-sign-dataflow.md`).

### Files inspected

| Path | Purpose |
|---|---|
| `scripts/stage-b-build-app.sh` (23 lines, whole file) | the build/sign entry point |
| `scripts/stage-b-render-entitlements.py` (27 lines, whole file) | entitlement rendering |
| `scripts/stage-b-discover-host.py` (127 lines, whole file) | host discovery |
| `scripts/stage-b-signed-controller.py` (688 lines, whole file) | post-build measurement + receipt production |
| `scripts/run-stage-b-feasibility.sh` (16 lines, whole file) | verifier wrapper |
| `scripts/verify-stage-b-sandbox.py` (557 lines; argparse, security-evidence and main bodies) | the verifier CLI |
| `scripts/target-safety-validate.py` (function index + argparse) | target-safety artifact producer |
| `src/gate0/identity.py`, `src/gate0/feasibility/macos_stage_b_receipt.py`, `macos_stage_b_contract.py` (extracts), `macos_stage_b_v3_predicates.py:570-596`, `macos_stage_b_verdict.py:1245-1275` | digest helpers, receipt assembly, verifier-side repeatability checks |
| `macos/stage_b/Package.swift`, `macos/stage_b/Info.plist`, `macos/stage_b/Sources/**` (write-surface grep) | SwiftPM product name, bundle layout, app write surface |
| `.gitignore` (47 lines, whole file) | ignore rules |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` (`:40-75`), `docs/gate0/runs/**`, `docs/gate0/target-safety/**` | receipts / run evidence |
| frozen rev-9 plan `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (`:34-68`, `:1878-1985`) | governed build/sign procedure (Task 20 Steps D/E/I/L) |
| spec `2026-09-20-...-design.md` `:80-121`, `:286`, `:323-334`, `:490-502` | `P9`, §7.2, `S8`/`S9` definitions |
| `docs/audits/2026-09-19-...-recovery-design.md` `:660-677`, `:1495-1505` | `RD-1`'s three simultaneous preconditions |
| `tests/gate0/unit/test_stage_b_build_script.py`, `tests/gate0/integration/test_macos_stage_b_repeatability.py`, `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (`:30-200`, `:630-660`), `tests/gate0/conftest.py` (`:975-1008`) | the only in-repo consumers / harness surface |
| canonical worktree `.stage-b-build/**`, `macos/stage_b/.build/**` | retained artifacts (READ-ONLY) |

**Candidate files changed: `NONE`.**

---

## 2. ASCII dataflow, annotated with `file:line`

```
[out-of-band human operator]  —  NO in-repo caller exists; the only in-repo reference to the
     |                            build script is a unit test that reads its text
     |                            [MEASURED: grep -rn "stage-b-build-app\.sh" . → only tests/gate0/unit/test_stage_b_build_script.py:8]
     |  caller-supplied env: STAGE_B_SIGN_IDENTITY (required), STAGE_B_BUILD_ROOT,
     |                       STAGE_B_DISCOVERY, STAGE_B_ENTITLEMENTS, STAGE_B_OUTPUT_ROOT
     v
scripts/stage-b-build-app.sh                                          (23 lines total)
  :3   ROOT        = "$(cd "$(dirname "$0")/.." && pwd)"        <- derived from SCRIPT LOCATION
  :4   BUILD_ROOT  = "${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"
  :5   IDENTITY    = "${STAGE_B_SIGN_IDENTITY:-}"               <- caller chooses
  :6   fail closed : BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY (exit 20) if empty
  :7   DISCOVERY   = "${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}"
  :8   ENTITLEMENTS= "${STAGE_B_ENTITLEMENTS:-$BUILD_ROOT/StageBSandboxRunner.entitlements}"
  :9   APP         = "$BUILD_ROOT/StageBSandboxRunner.app"      <=== THE .app PATH
  :10  mkdir -p "$BUILD_ROOT"
  :11  python3 .../stage-b-discover-host.py --output "$DISCOVERY" --worktree "$ROOT" \
             --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"
             -> writes host-discovery.json         [discover-host.py:125-126]
  :12  python3 .../stage-b-render-entitlements.py --discovery "$DISCOVERY" \
             --output "$ENTITLEMENTS" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"
             -> writes entitlements plist          [render-entitlements.py:19-20, :26]
             ^^^^^^ THE BYTES SIGNED AT :19 ARE PRODUCED HERE, IMMEDIATELY BEFORE SIGNING
  :13  BIN_PATH = "$(swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"
  :14  PRODUCT  = "$BIN_PATH/stage-b-sandbox-runner"
  :15  [[ -x "$PRODUCT" ]] || STAGE_B_BUILD_PRODUCT_MISSING (exit 21)
  :16  mkdir -p "$APP/Contents/MacOS"
  :17  cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"
  :18  cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"   <=== FIRST materialization of the exe
  :19  /usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" \
             --identifier org.centaurioun...stageb "$APP"        <=== SIGN; LAST MUTATING STATEMENT
  :20  /usr/bin/codesign --verify --strict --verbose=4 "$APP"                       (read-only)
  :21  /usr/bin/codesign -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1
  :22  /usr/bin/codesign -d -r- "$APP" > "$BUILD_ROOT/designated-requirement.txt" 2>&1
  :23  echo "$APP"        <=== the script's ONLY output; NOTHING in-repo consumes or persists it

  ==== MISSING IDENTITY BOUNDARY ==================================================
  The build script computes NO digest, writes NO manifest, and records NO path.
  The retained receipt carries NO bundle path at all: bundle = {"app_sandbox": <bool>}.
  The only bundle digest (repeatability.app_digest) is produced LATER by a DIFFERENT
  component from a CALLER-SUPPLIED path, and is a bare hex string with no home.
  =================================================================================

[operator / shell / test harness]   --app <ABSOLUTE PATH, REQUIRED, ARBITRARY>
     |                                    [stage-b-signed-controller.py:544, :567]
     |   NOTHING validates that path against $APP from :23        (A11)
     v
scripts/stage-b-signed-controller.py
  :544  --app required=True
  :567  app = absolute(args.app, "app")     <- only requires absolute + .resolve()
  :574  executable = app_executable(app)    <- dir? <app>/Contents/MacOS/StageBSandboxRunner : bare file (A10)
  :575  before = sha256_path(app)
  :576  signing, bundle, entitlements = inspect_signature(app, ...)   [read-only codesign :157-189]
  :603  run_config_identity = run_config_digest(run_config_path) | run_config_projection_digest(config)
  :605  target_safety_ref   = str(target_safety_path) | "NOT_OBSERVED"
  :606  output.mkdir(parents=True, exist_ok=False)
  :608-614  for number in (1, 2): run_attempt(...)
              :500  repeat_root.mkdir(exist_ok=False)
              :501  launch_sentinel -> dynamic loopback/proxy ports
              :509  config.json written into repeat_root
              :511  result = _run((str(executable), str(config_path)))   <=== app EXECUTED
              :516-517 worker.json, runner.json read back
              :524  capture_attempt_evidence -> evidence/hostname.ndjson
              :526  build_v2_receipt -> :480 "app_digest": sha256_path(app)   <=== per-attempt digest
              :532  receipt.json written
  :615  after = sha256_path(app)
  :616-617  if before != after: SIGNED_APP_MUTATED
  :618  run-stage-b-feasibility.sh  <receipt-1>  <receipt-2>          <=== ONLY the receipts cross
  :623-628  controller-summary.json {app_sha256_before, app_sha256_after, receipts, ...}
  :629  print(summary)  -> exit 0

scripts/run-stage-b-feasibility.sh
  :6-8   usage: $0 RECEIPT.json [REPEAT_RECEIPT.json]   (1..2 args)
  :14    verify-stage-b-sandbox.py "$1" --repeat-receipt "$2"
  :16    verify-stage-b-sandbox.py "$1"

scripts/verify-stage-b-sandbox.py
  :529-541 argparse: receipt (positional), --repeat-receipt, --allow-real,
                     --os-evidence-capture, --target-safety-artifact, --now,
                     --certification-surface
          ** NO app / bundle / path / digest argument. **
          ** The file contains ZERO occurrences of hashlib or sha256. **
  :134-135  for key in ("app_digest", "signature_identity", "entitlements_digest"):
                _nonempty(repeatability.get(key), ...)   <=== non-empty STRING check only
  verifier never opens, hashes, stats or re-reads the bundle.
```

`[MEASURED: read of every file above; `grep -n "sha256\|hashlib" scripts/verify-stage-b-sandbox.py` → no matches]`

---

## 3. Answers A1 – A11

### A1. Who/what creates the bundle — exact commands and the materialization/signing lines

- **Creator:** `scripts/stage-b-build-app.sh` (23 lines), run by an **out-of-band human operator**. There is **no** in-repo caller: no Makefile, no `.github/workflows`, no packaging script, and `scripts/verify-workspace.sh` contains no `stage-b`/`codesign`/`swift` reference. The only in-repo mention is a unit test that **reads the script's text**: `tests/gate0/unit/test_stage_b_build_script.py:8`. `[MEASURED: grep -rn "stage-b-build-app\.sh" . (excluding .git and docs/agent-runs) → tests/gate0/unit/test_stage_b_build_script.py:8 + docs citations only; grep -n "stage-b\|codesign\|swift" scripts/verify-workspace.sh → no output]`
- **The three commands that create the bundle:**
  - `scripts/stage-b-build-app.sh:16` — `mkdir -p "$APP/Contents/MacOS"` (creates the bundle skeleton; the `.app` directory itself is materialized here).
  - `scripts/stage-b-build-app.sh:17` — `cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"`.
  - `scripts/stage-b-build-app.sh:18` — `cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"` — **this is the line that first materializes `Contents/MacOS/<exe>`.**
- **The build that produces `$PRODUCT`:** `scripts/stage-b-build-app.sh:13` — `BIN_PATH="$(swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"`, then `:14` `PRODUCT="$BIN_PATH/stage-b-sandbox-runner"`. SwiftPM produces a **bare Mach-O executable**; the `.app` wrapper is hand-assembled by the three commands above. `[MEASURED: scripts/stage-b-build-app.sh:13-18; macos/stage_b/Package.swift:6 products: `.executable(name: "stage-b-sandbox-runner", ...)`; macos/stage_b/Info.plist CFBundleExecutable = StageBSandboxRunner]`
- **The line that signs:** `scripts/stage-b-build-app.sh:19` — `/usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"`. `[MEASURED]`
- **Return channel:** `:23 echo "$APP"` — a single line on stdout. `[MEASURED]` Nothing in the repository captures it. `[MEASURED: no in-repo invocation exists]`

### A2. Exact `.app` output-path derivation; caller-supplied vs derived-from-repository-state

Derivation chain, in order:

| # | Value | Expression | Source | Caller-supplied? |
|---|---|---|---|---|
| 1 | `ROOT` | `"$(cd "$(dirname "$0")/.." && pwd)"` | `:3` | **No** — derived from the *script's own location* (repository state) |
| 2 | `BUILD_ROOT` | `${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}` | `:4` | **Yes** (env), default derived from (1) |
| 3 | `IDENTITY` | `${STAGE_B_SIGN_IDENTITY:-}` | `:5` | **Yes** (env, required; exit 20 if empty) |
| 4 | `DISCOVERY` | `${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}` | `:7` | **Yes** (env), default derived from (2) |
| 5 | `ENTITLEMENTS` | `${STAGE_B_ENTITLEMENTS:-$BUILD_ROOT/StageBSandboxRunner.entitlements}` | `:8` | **Yes** (env), default derived from (2) |
| 6 | **`APP`** | `"$BUILD_ROOT/StageBSandboxRunner.app"` | `:9` | **Yes, transitively** — a pure function of (2); the producer picks the whole path |
| 7 | `STAGE_B_OUTPUT_ROOT` | `${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}` | `:11`, `:12` | **Yes** (env), used twice |
| 8 | `BIN_PATH` | `swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path` | `:13` | **No** — *observed* from SwiftPM; depends on `$ROOT` and on SwiftPM's own `.build` layout |
| 9 | `PRODUCT` | `"$BIN_PATH/stage-b-sandbox-runner"` | `:14` | **No** — derived from (8) |
| 10 | `DISCOVERY` content (`roots.*`) | `--worktree "$ROOT"`, **no** `--python/--ffmpeg/--ffprobe/--model-root/--synthetic-root` args | `:11` → `discover-host.py:91` | **Partially** — the *script* hardcodes `--worktree "$ROOT"`; **all tool roots are unset** and therefore `null` in the artifact |

`[MEASURED: scripts/stage-b-build-app.sh:3-14]`

- **Default `.app` value:** `<script-location>/../.stage-b-build/StageBSandboxRunner.app`. Observed concretely for this repository: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app` (confirmed independently by the retained designated requirement, which embeds that absolute path). `[MEASURED: cat .stage-b-build/designated-requirement.txt → `Executable=/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner`]`
- **Every environment override:** exactly five — `STAGE_B_BUILD_ROOT`, `STAGE_B_SIGN_IDENTITY`, `STAGE_B_DISCOVERY`, `STAGE_B_ENTITLEMENTS`, `STAGE_B_OUTPUT_ROOT`. `[MEASURED: grep -n "STAGE_B_" scripts/stage-b-build-app.sh → lines 4,5,7,8,11,12]`
- **Which of them the producer can choose:** *all five*, plus the caller's own choice to run the script from a different copy of the repository (which changes `ROOT` at `:3`). The `.app` path is therefore **entirely producer-chosen**, not repository-determined. `[INFERRED_FROM_CODE]`
- **Consequence already measured in this repository:** because `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS` default *into* `BUILD_ROOT` and are re-written **unconditionally** at `:11-12`, and `:16-19` overwrite/sign unconditionally, the retained canonical bundle's own mtimes show a **later run overwriting a bundle whose directory predates it**. `[MEASURED: stat → `.app`=Sep 14 01:17:44, `Contents/_CodeSignature` dir=Sep 14 01:17:44, but `Contents/Info.plist`=Sep 15 20:23:54, `Contents/MacOS/StageBSandboxRunner`=Sep 15 20:23:54, `Contents/_CodeSignature/CodeResources`=Sep 15 20:23:54]` This corroborates `RD-1`'s "Consequence 1 — the pre-existing bundle" in the recovery design (`docs/audits/2026-09-19-...-recovery-design.md:660-666`). `[MEASURED for mtimes; INFERRED for the causal story]`
- **`stage-b-discover-host.py` inputs:** its argparse surface is `--output --worktree --python --ffmpeg --ffprobe --swiftc --model-root --synthetic-root --output-root --stage-a-receipt` (`:91`). The build script passes only `--output`, `--worktree`, `--output-root`; `--swiftc` keeps its default `/usr/bin/swiftc`. The retained artifact confirms the unset ones are `null`: `roots.ffmpeg/ffprobe/model/python/python_runtime/synthetic = null`, `tools.python/ffmpeg/ffprobe.status = NOT_OBSERVED`, `tools.swiftc.status = OBSERVED`. `[MEASURED: sed -n '1,60p' .stage-b-build/host-discovery.json]`
- **`stage-b-render-entitlements.py` inputs:** `--discovery --output --output-root` (`:23`); it reads `roots` for the read-only set and appends `/` to each, and uses `output_root + "/"` as the single read-write entry (`:19-20`). So **`STAGE_B_OUTPUT_ROOT` is a *signed* value**: changing it changes the bytes that `codesign` embeds. `[MEASURED for the code; INFERRED_FROM_CODE for the "signed value" consequence — corroborated by the retained entitlement plist, whose read-write entry is exactly `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/`]`

### A3. The instant signing "finishes"

- **Last mutating statement in the entire build:** `scripts/stage-b-build-app.sh:19` (the `codesign --force --sign ...`). Everything after it — `:20` `codesign --verify --strict`, `:21` `codesign -dvvv ... > $BUILD_ROOT/codesign-entitlements.txt`, `:22` `codesign -d -r- ... > $BUILD_ROOT/designated-requirement.txt`, `:23` `echo "$APP"` — is **read-only with respect to the bundle**. `[MEASURED: scripts/stage-b-build-app.sh:19-23]`
- **What is written *into* the bundle after signing begins (i.e. by `codesign` itself during `:19`):**
  - `Contents/_CodeSignature/CodeResources` — created/overwritten. `[MEASURED: find .stage-b-build/StageBSandboxRunner.app -maxdepth 3 → exactly 3 files: Contents/Info.plist, Contents/MacOS/StageBSandboxRunner, Contents/_CodeSignature/CodeResources; MEASURED mtime = Sep 15 20:23:54, same second as the script's dump files]`
  - the embedded code signature inside `Contents/MacOS/StageBSandboxRunner` (the Mach-O gains/updates its signature blob). `[MEASURED for the file existing and being re-written (mtime Sep 15 20:23:54); INFERRED_FROM_CODE for the LC_CODE_SIGNATURE mechanism]`
- **What is written *outside* the bundle after signing completes:** `$BUILD_ROOT/codesign-entitlements.txt` (`:21`) and `$BUILD_ROOT/designated-requirement.txt` (`:22`). Both are siblings of the `.app`, not members of it. `[MEASURED: those two files exist in `.stage-b-build/` with mtime Sep 15 20:23:54, and `find` shows they are not inside the bundle]`
- **Bundle members `sha256_path` would see:** exactly three — `Contents/Info.plist` (`0o644`), `Contents/MacOS/StageBSandboxRunner` (`0o755`), `Contents/_CodeSignature/CodeResources` (`0o644`). No symlinks exist anywhere in the retained bundle. `[MEASURED: computed per-member listing, see Appendix §5.2]`
- **No xattrs are attached** to the bundle or to any member, so the signature contributes zero xattr bytes on this host. `[MEASURED: xattr -l on the .app, on Contents/MacOS/StageBSandboxRunner, and on Contents/_CodeSignature/CodeResources → empty output, exit 0 for all three]`
- **No file is created *inside* the bundle by any component after `:19`.** `[INFERRED_FROM_CODE: the script's remaining operations are `codesign -d*`/`codesign --verify` and two redirects into `$BUILD_ROOT`; the controller only ever invokes `codesign --verify`/`-dvvv`/`-d -r-`/`-d --entitlements :-` (`stage-b-signed-controller.py:162-165`), which are read-only]`
- **Note on the `.app` directory's own mtime:** `:16 mkdir -p` does not re-touch an existing directory, which is why the retained `.app`/`Contents`/`_CodeSignature` **directory** mtimes (Sep 14 01:17:44) precede the **file** mtimes (Sep 15 20:23:54) — an in-place `--force` re-sign over a pre-existing bundle. `[MEASURED: stat; INFERRED_FROM_CODE for the mkdir semantics]`

### A4. Every process that can mutate the bundle after signing

| # | Process | Filesystem window in which it is reachable | Mutates the bundle? |
|---|---|---|---|
| M1 | **`scripts/stage-b-build-app.sh` re-run** (same or default `BUILD_ROOT`) | `:16` → `:19` of the *next* invocation; the window opens the moment `:19` of the previous invocation returns and never closes. The script has `set -euo pipefail` (`:2`) but **no `set -C`**, no `O_EXCL`, no `--if-absent`, no backup. `[MEASURED: :2, :16-19]` | **YES** — `cp` overwrites `Info.plist` and the exe; `codesign --force` replaces the signature. Already observed once (A2 mtimes). |
| M2 | **Two concurrent `stage-b-build-app.sh` runs** sharing one `BUILD_ROOT` (two shells, two worktrees pointed at one root) | interleaved between each run's `:16` and `:19` | **YES** — last writer wins; `codesign` from run A can seal run B's bytes, or vice versa. |
| M3 | **Manual `--force` re-sign / `cp` over the bundle in place** by any operator | any time after `:19`; unbounded | **YES** — `--force` is exactly the flag needed and it is the flag the script itself uses. |
| M4 | **`scripts/stage-b-signed-controller.py`** | n/a — it never builds or signs. It *does* execute the app (`:511`) and run `codesign --verify`/`-d*` (`:162-165`). | **NO** for the bundle. `[MEASURED: grep -rn "codesign" scripts/ → the controller has no `--force`/`--sign`; and `tests/gate0/integration/test_macos_stage_b_repeatability.py:33-37` asserts `"swift build" not in source`, `'"--sign"' not in source`, `"codesign --force" not in source`]` |
| M5 | **The launched app itself** (Stage-B worker) | after `:511` | **NO to its own bundle** — the Swift sources never reference `Bundle.main`; the only writes are `attestation.write(to: config.runnerAttestation)` (`RunnerAttestation.swift:24-26`, called at `main.swift:9`) and `fileManager.createFile(atPath: out.path/err.path)` for the child's stdout/stderr (`ChildLauncher.swift:20`), all into the run's output root. The sandbox grants read-write only to `roots.output` (`render-entitlements.py:19-20`). `[MEASURED: grep -rn "write\|FileManager\|createFile\|Bundle.main" macos/stage_b/Sources/; INFERRED_FROM_CODE for "no bundle write"]` |
| M6 | **`scripts/verify-stage-b-sandbox.py`** (the verifier) | n/a | **NO** — it never opens the bundle at all; the file contains no `hashlib`/`sha256` and no filesystem access to an app path. `[MEASURED: grep -n "sha256\|hashlib" scripts/verify-stage-b-sandbox.py → no output; argparse has no app argument (:529-541)]` |
| M7 | **The pytest harness.** Only two nodes are live-app nodes, and in normal runs they are **deselected, not skipped** | only under `--run-signed-app` | **NO for the bundle** — they invoke the controller with `--app` resolved from `STAGE_B_APP` or the hardcoded `ROOT/.stage-b-build/StageBSandboxRunner.app` (`test_macos_stage_b_v2_sandbox.py:39, :161-175`), and the controller does not mutate. `[MEASURED: tests/gate0/conftest.py:1000-1008 (`pytest_collection_modifyitems` removes `requires_signed_app` items unless `--run-signed-app`); test file `:172-175`]` |
| M8 | **`swift build`** into `macos/stage_b/.build/` | any time | **NO** to `$APP` — the bundle holds a **copy** (`cp`, `:18`). But a rebuild changes `$PRODUCT`, so it changes what the **next** M1 run would seal. |
| M9 | **Another worktree's build** | any time | **NO** unless its `STAGE_B_BUILD_ROOT` is pointed at this bundle. Two worktrees with default settings write to two distinct `<worktree>/.stage-b-build/` roots. `[MEASURED: `.stage-b-build` is absent from the LANE-A worktree (`ls: .stage-b-build: No such file or directory`) while present in the canonical worktree]` |
| M10 | **`git clean -fdx` / worktree removal / `rm -rf`** | any time | **YES in effect** — destroys the artifact. `.stage-b-build/` is **untracked and NOT ignored** (A9), so `git clean -fdx` removes it. `[MEASURED: `git status --porcelain` → `?? .stage-b-build/`; `git check-ignore -v --no-index .stage-b-build/` → exit 1]` |

`[NOT_OBSERVED: any in-repo hook, watcher, CI job, launchd/systemd unit, or editor integration that could mutate the bundle; none was found.]`

### A5. What the verifier currently receives — quoted CLI surface

`scripts/verify-stage-b-sandbox.py:529-541`, verbatim:

```python
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--repeat-receipt", type=Path)
    parser.add_argument("--allow-real", action="store_true", help="disable synthetic-only scope check")
    parser.add_argument("--os-evidence-capture", type=Path,
                        help="override the receipt-referenced OS-evidence capture (v2)")
    parser.add_argument("--target-safety-artifact", type=Path,
                        help="override the receipt-referenced target-safety artifact (v2)")
    parser.add_argument("--now", help="deterministic RFC 3339 instant for C15 validity (v2)")
    parser.add_argument("--certification-surface", choices=("legacy", "v3"), default="legacy",
                        help="legacy keeps version-local evaluation; v3 admits only a v3 envelope")
    args = parser.parse_args(argv)
```

`[MEASURED: scripts/verify-stage-b-sandbox.py:529-541]`

- **Does it take an app/bundle argument? `NO`.**
- **Does it take a digest argument? `NO`.**
- **Does it take a path? Only *evidence-artifact* paths** (`receipt`, `--repeat-receipt`, `--os-evidence-capture`, `--target-safety-artifact`) — **never** a path to the signed bundle or to the built product.
- **Does it take nothing?** Not nothing, but the only mandatory input is a **receipt JSON**: the positional `receipt` (`:531`). No signed-artifact input exists.
- **It also computes no digest at all.** `grep -n "sha256\|hashlib" scripts/verify-stage-b-sandbox.py` → **no matches**. `[MEASURED]`
- **What it does with the one bundle-digest field it sees** — `:134-135`:
  ```python
  for key in ("app_digest", "signature_identity", "entitlements_digest"):
      _nonempty(repeatability.get(key), f"REPEATABILITY_{key.upper()}")
  ```
  with `_nonempty` at `:77-79` raising unless the value is a non-empty `str`. **Any non-empty string passes**, e.g. the test fixture's `"a"`. The v3 and verdict paths are equally weak: `macos_stage_b_v3_predicates.py:590` requires `identity.get(field)` truthy; `macos_stage_b_verdict.py:1262-1268` requires `isinstance(..., str) and bool(...strip())`. `[MEASURED: scripts/verify-stage-b-sandbox.py:77-79,134-135; src/gate0/feasibility/macos_stage_b_v3_predicates.py:581-596; src/gate0/feasibility/macos_stage_b_verdict.py:1255-1269; tests/gate0/integration/test_macos_stage_b_sandbox.py:43 uses app_digest "a"]`
- **What `stage-b-signed-controller.py` passes it** — `:618`, verbatim:
  ```python
  verify = _run((str(wrapper), str(receipts[0]), str(receipts[1])), check=False)
  ```
  i.e. exactly two **receipt paths**. It does **not** pass `--os-evidence-capture` or `--target-safety-artifact`, so the verifier falls back to the receipt-referenced paths. `[MEASURED: scripts/stage-b-signed-controller.py:618]`
- **Wrapper** — `scripts/run-stage-b-feasibility.sh:6-16`, verbatim surface: `usage: $0 RECEIPT.json [REPEAT_RECEIPT.json]`, then `exec python3 ".../verify-stage-b-sandbox.py" "$1" --repeat-receipt "$2"` (2 args) or `"$1"` (1 arg). `[MEASURED]`

### A6. Exhaustive swap windows between "build signs" and "measurement reads"

Notation: `B` = the moment `scripts/stage-b-build-app.sh:19` returns (bundle signed); measurement = the controller's reads of the bundle (`sha256_path` at `:575`, `:480`, `:615`, and `inspect_signature` at `:576`). "Who can mutate" abbreviates the A4 actors.

| Win | From | To | Who can mutate | Observable that WOULD detect a swap | Exists today? |
|---|---|---|---|---|---|
| **W1** | `build-app.sh:18` (`cp $PRODUCT`) | `build-app.sh:19` (`codesign`) | M2, M3, any concurrent writer | a pre-sign digest of the assembled bundle published for later comparison | **absent** — no digest computed before signing anywhere |
| **W2** | `B` (`:19` returns) | controller `:575 before = sha256_path(app)` | M1, M2, M3, M10 | any binding between `$APP` (`:23` stdout) and the `--app` value the controller receives | **absent** — A11: no binding exists |
| **W3** | controller `:567 absolute(args.app)` | controller `:574 app_executable(app)` | M3 | re-read + compare at `:576` | **partially present but not a swap detector**: `:576` observes the bundle *after* the swap, so it faithfully describes the *new* bytes — detection requires a *prior* pinned value, which does not exist |
| **W4** | `:575 before = sha256_path(app)` | `:576 inspect_signature(app)` | M3, M1 | `before` is compared to `signing`, or `signing` is bound to a digest | **absent** — the two observations are never related to each other (different observables: tree digest vs. codesign output) |
| **W5** | `:576 inspect_signature` | `:608` start of attempt 1 | M1, M2, M3 | a digest compared across the two attempts against a pinned value | **absent** |
| **W6** | `:480 "app_digest": sha256_path(app)` (attempt *k*) | `:511 _run((str(executable), str(config_path)))` (attempt *k*) | M3, M1 | digest computed *after* launch, or the launched bytes bound to the digest (e.g. hash of the executed inode/fd) | **absent** — the digest precedes the execution and is never re-related to it |
| **W7** | attempt 1 ends (receipt 1 written, `:532`) | attempt 1's app digest is *re*-used for attempt 2 | M1, M2, M3 | the two attempts' `repeatability.app_digest` values compared to each other | **absent as a *swap* detector** — the values are *recorded* but never *compared* by the verifier; and each is recomputed independently at `:480`, so they can legitimately differ and nothing fails |
| **W8** | `:511` launch (attempt *k*) | `:615 after = sha256_path(app)` | M3, M1 | — | **present in a narrow form**: `:616-617 if before != after: SIGNED_APP_MUTATED`. This catches only a swap that *persists* across the whole window and changes the tree digest. It does **not** catch a swap-and-restore, and it does **not** cover `:480`'s per-attempt digests (three independent hash computations, only two of which are compared). `[MEASURED: :575, :480, :615, :616-617]` |
| **W9** | `:615 after = sha256_path(app)` | `:618` verifier invoked | M1, M2, M3, M10 | any post-`:615` re-read | **absent** — the verifier never touches the bundle; a swap here changes nothing in any artifact, and the run still reports `"status": "PASS"` / `"verifier": "PASS"` (`:623-628`) |
| **W10** | `:618` verifier returns | the receipt is `git add`-ed / archived by a later step | M1, M2, M3, M10 | re-measurement by a later auditor | **absent** — `repeatability.app_digest` is a bare 64-hex string with **no path and no retained-artifact home** (A7); nothing in the repository ties it to bytes that still exist |
| **W11** | indefinite future | — | M10 (`git clean`, `rm`), or the operator simply rebuilding | durable retention of the measured bytes | **absent** — `.stage-b-build/` is **untracked and not ignored**; nothing copies the bundle to a durable home. The spec itself acknowledges this at `:352-358` ("`.stage-b-build/`, the ephemeral scratch directory") and the recovery design files the durable home as an owner decision (`OD-9`, `docs/audits/2026-09-19-...-recovery-design.md:665-666`) |

**Corroborating measurement.** The retained canonical `.build/release/stage-b-sandbox-runner` and the retained bundle's `Contents/MacOS/StageBSandboxRunner` hold **different bytes**:

```
sha256(Contents/MacOS/StageBSandboxRunner) = fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef  (279856 bytes)
sha256(.build/arm64-apple-macosx/release/stage-b-sandbox-runner)
                                          = 6f94314d9472e473a831a05e2c9bb97f47b4394cd598707efdd7fa95fb18f396  (261576 bytes)
```

`[MEASURED: python3 recomputation, Appendix §5.2]` **Interpretation caveat:** the 18 280-byte difference is *consistent with* `codesign` appending the signature blob to the copied Mach-O, so this pair is **not** proof of divergence between the build output and the shipped bundle. It **is** direct evidence that **no observable in the repository relates these two byte streams to each other** — which is the `P-MB-14` shape. `[INFERRED; explicitly flagged as not a divergence proof]`

### A7. Is the signed bundle's own digest recorded anywhere?

**Yes — three producer-authored places, all with the same limitations; and nowhere verifier-authored.**

| Where | Who writes it | Algorithm | Bound to a path? | Bound to retained bytes? |
|---|---|---|---|---|
| `repeatability.app_digest` in each `repeat.json` | **producer** (controller) `:480` | `sha256_path(app)` | **No** — the receipt's `bundle` section is only `{"app_sandbox": <bool>}` (`:186-188` returns `{"app_sandbox": normalized["app_sandbox"]}`), and `encoding`/`contract` require exactly that (`macos_stage_b_contract.py:339-341` raises `INVALID_BUNDLE_ATTESTATION` unless `bundle["app_sandbox"] is True`). `--app` is not recorded in the receipt. `[MEASURED]` | **No** |
| `app_sha256_before`, `app_sha256_after` in `controller-summary.json` | **producer** `:623-628` | `sha256_path(app)` | **No** — keys are digest values under a `--app` the summary does not record | **No** |
| `app_digest` in a `run-evidence.json` package | **producer** — `write_run_evidence(...)`, `:639-684`, `:672` | takes `app_digest` as a **parameter** | records `target_safety_artifact` path and digest, but **not** an app path | **No** |

`[MEASURED: scripts/stage-b-signed-controller.py:186-188, :480, :623-628, :639-684; src/gate0/feasibility/macos_stage_b_contract.py:336-341]`

Additional, decisive facts:

- **`write_run_evidence` is never called by `main()`.** Its only caller in the repository is a test: `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:86`. No `run-evidence.json` exists anywhere in the repository or in either worktree. `[MEASURED: grep -rn "write_run_evidence" scripts/ src/ tests/ → definition + one test caller; find . -name "run-evidence.json" -not -path "./.git/*" → no output]`
- **The verifier records nothing and recomputes nothing.** No bundle digest is verifier-derived today (A5). `[MEASURED]`
- **The plan's own Step E** (`docs/superpowers/plans/2026-09-14-...-implementation-plan.md:1910-1911`) is literally *"establish the app digest (`sha256` of the signed bundle)"* and **Step L** (`:1940`) lists "the app digest" among the package contents — but Step E names **no command**, **no root**, and **no algorithm**, and Step L names **no digest home**. `[MEASURED: plan:1910-1911, :1940]`

**`sha256_path` semantics (`scripts/stage-b-signed-controller.py:89-104`) — exactly:**

```python
def sha256_path(path: Path) -> str:
    """Hash a file or deterministic directory tree, including relative names."""
    path = path.resolve()
    if path.is_file():
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    if not path.is_dir():
        raise ValueError(f"PATH_NOT_FOUND:{path}")
    digest = hashlib.sha256()
    for child in sorted((p for p in path.rglob("*") if p.is_file()), key=lambda p: str(p.relative_to(path))):
        digest.update(str(child.relative_to(path)).encode("utf-8"))
        digest.update(sha256_path(child).encode("ascii"))
    return digest.hexdigest()
```

| Member metadata | Included? | Evidence |
|---|---|---|
| **File bytes** | **Yes** | `:96 digest.update(chunk)`, `:103 sha256_path(child)` |
| **Relative path of each member** | **Yes** | `:102 digest.update(str(child.relative_to(path)).encode("utf-8"))` |
| **Ordering** | **Yes** — deterministic `sorted(...)` by relative-path **string** | `:101` |
| **Which members** | **Only `p.is_file()`** — empty directories contribute **nothing**; the tree shape is represented *only* through member path names | `:101` |
| **File modes / permissions** | **IGNORED** — no `st_mode` term anywhere | `[MEASURED: :89-104 has no mode term]` → an `chmod 644→755` on `Contents/MacOS/StageBSandboxRunner` leaves the digest unchanged `[INFERRED_FROM_CODE]` |
| **Symlinks** | **IGNORED as symlinks.** `rglob("*")` + `is_file()` follows symlinks, so a symlink→file is hashed as its **target's bytes** under the **link's** relative name; a symlink→directory is not traversed and contributes nothing; a dangling symlink is skipped. The link target string itself is never recorded, so retargeting a symlink to a byte-identical file is invisible. | `[INFERRED_FROM_CODE for pathlib `rglob`/`is_file` semantics; NOT_OBSERVED for a concrete instance — the retained bundle contains zero symlinks (MEASURED: `[str(p) for p in app.rglob("*") if p.is_symlink()]` → `[]`)]` |
| **xattrs (incl. `com.apple.*` provenance/quarantine)** | **IGNORED** — no `os.listxattr`/`xattr` call anywhere | `[MEASURED: :89-104]`; also currently vacuous — `xattr -l` on the bundle and each member is empty `[MEASURED]` |
| **mtime / ctime / inode / owner / group / ACL / Finder flags** | **IGNORED** | `[MEASURED: :89-104]` |
| **Bundle directory's own name** | **IGNORED** — the root is `path`, so relative names start at `Contents/...`; renaming `StageBSandboxRunner.app` → `X.app` leaves the digest unchanged | `[INFERRED_FROM_CODE]` |
| **Separators/length prefixes between members** | **None** — concatenation of `<relative name><64-hex digest>`. Unambiguous in practice only because each digest is fixed-length 64 hex chars. | `[INFERRED_FROM_CODE]` |
| **`resolve()` at entry** | **Path symlinks are collapsed before hashing** (`:91`), so a symlinked alias resolves to the same object | `:91 [MEASURED]` |

**Measured value for the retained canonical bundle:** `sha256_path(.stage-b-build/StageBSandboxRunner.app) = a1e688bf0e7c6d56310e5b3f94bf880f88caf5c15b21bedb57ab4cc233f4b21c`, composed of exactly three members. `[MEASURED: Appendix §5.2]` **This value is recorded nowhere in the repository** — `grep -rn "a1e688bf" .` and `[NOT_OBSERVED: no artifact in either worktree contains it]`. It is a value a *later* auditor could recompute, which is exactly what `(C) RETAINED EVIDENCE` would require — but no *recorded* digest references it, so nothing today would notice if it changed.

### A8. Is the bundle path reproducible across runs and machines?

**No.** Three independent reasons, each measured:

1. **`${STAGE_B_BUILD_ROOT}` defaults to a path derived from the *script's own* location** (`:3-4`). Every worktree yields a different default root. Observed: the canonical worktree has `.stage-b-build/`; the LANE-A worktree does **not** (`ls: .stage-b-build: No such file or directory`). Two machines give `/Users/<a>/...` vs `/Users/<b>/...` vs `/home/<c>/...`. `[MEASURED]`
2. **The default path is absolute and machine-specific, and it is *signed*.** The retained designated requirement embeds the literal absolute path `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner`, and the entitlement plist embeds four absolute read-only roots plus one absolute read-write root, all under `/Users/yusuf/...` and `/opt/homebrew/Cellar/...`. So a different machine or worktree path changes the **signed bytes**, not merely the location. `[MEASURED: cat .stage-b-build/designated-requirement.txt; cat .stage-b-build/StageBSandboxRunner.entitlements]`
3. **`swift build --show-bin-path` is observed, not pinned.** `:13-14` derive `$PRODUCT` from SwiftPM. The build products land in `macos/stage_b/.build/`, whose platform directory is host-specific. Observed on this host: `.build/release -> arm64-apple-macosx/release` (a **symlink**), `.build/debug -> arm64-apple-macosx/debug`, product at `.build/arm64-apple-macosx/release/stage-b-sandbox-runner`. `--show-bin-path`'s value is therefore a function of host architecture, Swift toolchain and SwiftPM version — none of which the build script records. `[MEASURED: ls -la macos/stage_b/.build/ (canonical); find .build/arm64-apple-macosx -maxdepth 1]`
4. **The path is not recorded in any receipt**, so it is not even *recoverable* from the evidence: the receipt's `bundle` section is `{"app_sandbox": bool}` only (`:186-188`; contract `:339-341`). `[MEASURED]`
5. `RD-1`'s three simultaneous preconditions confirm the path is *load-bearing* for `B1` and therefore explicitly **not** free: the build root must be a scratch root, **`STAGE_B_OUTPUT_ROOT` must equal the canonical recorded `<canonical worktree>/.stage-b-build/output`**, and the build must be invoked from the **canonical script copy** — otherwise `roots.worktree`/`roots.worktree_src` change and `B1` fails. `[MEASURED: docs/audits/2026-09-19-...-recovery-design.md:667-677; :1505]` There is **no** machine-enforcement of these three in `stage-b-build-app.sh`; the script's own defaults (`:4`, `:11-12`) *violate* precondition 2 as soon as `STAGE_B_BUILD_ROOT` alone is set — which is `RD-1`'s finding. `[MEASURED]`

### A9. Do build products land in a tracked path anywhere?

**No build product is tracked today.** But the signed bundle is **untracked and NOT ignored**, which puts it in the accidental-staging zone.

Measured `git check-ignore -v --no-index` results (`--no-index` is required because a tracked path is reported as un-ignored regardless of patterns; none of these paths is tracked: `git ls-files .stage-b-build/` → 0 entries, `git ls-files macos/stage_b/.build` → 0 entries):

| Path | Verdict | Observed output |
|---|---|---|
| `.stage-b-build/StageBSandboxRunner.app` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/codesign-entitlements.txt` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/designated-requirement.txt` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/host-discovery.json` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/StageBSandboxRunner.entitlements` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/stage-b-v2-run-config.json` | **NOT ignored** | `exit=1`, no output |
| `.stage-b-build/deny`, `.stage-b-build/synthetic` | **NOT ignored** | `exit=1`, no output |
| **`.stage-b-build/output`** | **IGNORED** | `.gitignore:30:output/	.stage-b-build/output` |
| `macos/stage_b/.build/debug`, `macos/stage_b/.build/release` | **NOT ignored** | `exit=1`, no output |
| **`macos/stage_b/.build/build.db`** | **IGNORED** | `.gitignore:16:*.db	macos/stage_b/.build/build.db` |
| `docs/gate0/runs` | **NOT ignored** | `exit=1`, no output |

`[MEASURED: the loop of `git check-ignore -v --no-index <path>` above, Appendix §5.3]`

Consequences, all `[MEASURED]` unless noted:

- `.gitignore` has **no** rule for `.stage-b-build`, `.build`, `*.app`, or `docs/gate0/runs`. The rules that *do* fire inside these trees are `.gitignore:30 output/` (a bare directory pattern matching **any** depth) and `.gitignore:16 *.db`. Other possibly-relevant rules are `.gitignore:9 __pycache__/`, `:23-33 models/ model_weights/ media/ videos/ proxies/ renders/ output/ outputs/ temp/ tmp/`, `:41 prototypes/google-video-analyzer/dist/`, `:44 .worktrees/`, `:47 .gate0-bootstrap/`.
- `git status --porcelain --untracked-files=all` lists the three bundle members individually as `??`:
  ```
  ?? .stage-b-build/StageBSandboxRunner.app/Contents/Info.plist
  ?? .stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner
  ?? .stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources
  ```
- **`.build/` is only partially ignored**: `.build/build.db` is ignored by `*.db`, but `.build/.lock`, `.build/debug.yaml`, `.build/release.yaml`, `.build/plugin-tools.yaml`, `.build/workspace-state.json`, and the whole `.build/arm64-apple-macosx/{debug,release}/…` tree (including `ModuleCache/*.pcm`, `description.json`, the product binary and the `.dSYM`) are **untracked and not ignored**.
- **`docs/gate0/runs/**` is untracked and not ignored** — four files survive there: `run-config.json`, `run-config.sha256`, `source-identity.json`, `target-safety-artifact.json`. Present in the canonical worktree only (the LANE-A worktree does not carry untracked files; `cat` there returned `No such file or directory`). `[MEASURED]`
- Therefore `git add -A` / `git add .` **would stage the signed bundle, the whole SwiftPM `.build` tree, and `docs/gate0/runs/`**. `[INFERRED from the two MEASURED facts "untracked" + "not ignored"; I deliberately did **not** run `git add -n` against the canonical worktree, which is read-only for this lane.]`
- `.stage-b-build/` **is absent from the lane worktree** (`ls: No such file or directory`), confirming that untracked build output is not carried by a `git worktree add`. `[MEASURED]`

### A10. `app_executable()` accepts either a directory `.app` or a bare file — what that implies for "the artifact"

`scripts/stage-b-signed-controller.py:122-126`, verbatim:

```python
def app_executable(app: Path) -> Path:
    executable = app / "Contents" / "MacOS" / "StageBSandboxRunner" if app.is_dir() else app
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError(f"SIGNED_APP_EXECUTABLE_MISSING:{executable}")
    return executable
```

`[MEASURED: :122-126]`

Implications for what "the artifact" is:

1. **The identity-bearing object's *kind* is chosen by the caller, not by the build.** With `--app <dir>` the measured object is a **directory tree** (in practice 3 files, per A3) and `sha256_path` walks it. With `--app <file>` the measured object is **one file**: `sha256_path` takes the `is_file()` branch at `:92-97` and hashes **only those bytes** — no `Info.plist`, **no `Contents/_CodeSignature/CodeResources`**, no `signing`/entitlement evidence from the bundle. `[INFERRED_FROM_CODE]`
2. **The same `.app` therefore has two different, non-comparable digest values** depending on which form the caller passes, while the receipt field name (`repeatability.app_digest`) is identical. Nothing in the contract or verifier distinguishes them: `verify-stage-b-sandbox.py:134-135` only requires a non-empty string. `[INFERRED_FROM_CODE; MEASURED for the verifier check]`
3. **"The artifact" is not defined by the producer at all.** The producer (`stage-b-build-app.sh:23`) emits a path to the **directory** form; the consumer accepts either and never records which form it used. So two receipts can both say `app_digest: <64 hex>` while one attests to a sealed bundle and the other to a lone Mach-O with **no signature resource and no Info.plist**. `[INFERRED_FROM_CODE]`
4. **A bare-file `--app` also skips the bundle-level signature surface** that `inspect_signature` would otherwise observe: `codesign --verify --strict <bare exe>` still succeeds for an ad-hoc/signed single file, but there is no `_CodeSignature/CodeResources` to bind, and the `bundle` section becomes `{"app_sandbox": False}` — which the contract then **rejects** (`macos_stage_b_contract.py:339-341`, `INVALID_BUNDLE_ATTESTATION`), because `app_executable`-style dispatch does not apply to `inspect_signature`, which is called with the raw `app` path at `:576`. `[INFERRED_FROM_CODE for the codesign behaviour; MEASURED for the contract rejection rule]` — i.e. the bare-file mode is reachable for `sha256_path`/execution but not for a valid receipt, so the two `sha256_path` call sites at `:480`/`:575` and the `inspect_signature` call at `:576` can in principle describe **different objects**. `[INFERRED_FROM_CODE]`
5. **Because `absolute()` calls `.resolve()` (`:107-111`), symlink aliases collapse**, so the same bytes reached through two different paths produce the same digest and are indistinguishable in the record. `[MEASURED: :107-111]`

### A11. Is the `--app` value validated against what the build produced?

**`MEASURED: no binding exists.`**

The only operations performed on `--app` before use:

```python
parser.add_argument("--app", required=True)                                  # :544
app = absolute(args.app, "app")                                              # :567  absolute + .resolve() only
executable = app_executable(app)                                             # :574  is_file() + X_OK only
before = sha256_path(app)                                                     # :575
signing, bundle, entitlements = inspect_signature(app, absolute(args.codesign, "codesign"))  # :576
```

with `absolute` (`:107-111`) raising only `APP_MUST_BE_ABSOLUTE` for a relative path, and `app_executable` (`:122-126`) raising only `SIGNED_APP_EXECUTABLE_MISSING`. `[MEASURED: :107-111, :122-126, :544, :567, :574-576]`

Specifically, there is **no** validation that:

- the value equals the `$APP` the build script echoed at `stage-b-build-app.sh:23` — nothing captures that echo (`[MEASURED: no in-repo invocation of the script]`);
- the value equals the `$APP` recorded in the designated requirement — although such a record *exists* (`Executable=...` at `designated-requirement.txt:1`) and the controller *reads* that text into `signing["designated_requirement"]` (`:164-171`), it **never parses or compares the `Executable=` line** to `app`. `[MEASURED: :164-171 — `designated = requirement.stderr.strip() or requirement.stdout.strip()` is stored verbatim; `grep -n "Executable" scripts/stage-b-signed-controller.py` → no output]`
- the value lives under any particular root, or under `$ROOT`, or under `BUILD_ROOT`;
- the value matches what `swift build --show-bin-path` reported;
- the digest equals anything recorded earlier (there is nothing to compare to);
- the app was produced by the `scripts/stage-b-build-app.sh` at all.

The same is true of the **other** independent hardcoded copy of the path: the test harness defaults `STAGE_B_APP` to `ROOT/.stage-b-build/StageBSandboxRunner.app` (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:39`, used at `:161`), a **third** producer-independent spelling of the same location, again with no binding check. `[MEASURED: :39, :161-168, :172-175]`

**Worst-case consequence, stated as dataflow (no fix proposed):** an operator can pass `--app /any/path/AnyOther.app`; the controller will hash it, run it twice, produce two schema-valid v2 receipts with `repeatability.app_digest` equal to that bundle's digest, write `controller-summary.json` with matching before/after values, and the verifier will return PASS — because the verifier's entire view of the bundle is the non-empty string at `verify-stage-b-sandbox.py:134-135`. `[INFERRED_FROM_CODE, and covered by the existing negative-control test `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:395` (`@pytest.mark.parametrize("field", ["app_digest", ...])`) which exercises the missing-field direction only]`

---

## 4. Closing: SWAP WINDOW TABLE

| Window | From | To | Who can mutate | Observable today | Detected? |
|---|---|---|---|---|---|
| W1 | `stage-b-build-app.sh:18` (`cp $PRODUCT`) | `stage-b-build-app.sh:19` (`codesign`) | concurrent build run (M2), manual writer (M3) | none — no pre-sign digest | **N** |
| W2 | `stage-b-build-app.sh:19` returns (signed) | controller `:575 sha256_path(app)` | build-script re-run (M1), M2, M3, `git clean`/`rm` (M10) | none — no binding from `:23` stdout to `--app` (A11) | **N** |
| W3 | controller `:567 absolute(args.app)` | controller `:574 app_executable` | M3 | `:576` observes post-swap bytes faithfully; no prior pinned value | **N** |
| W4 | controller `:575 before` | controller `:576 inspect_signature` | M3, M1 | none — `before` never related to `signing` | **N** |
| W5 | controller `:576 inspect_signature` | controller `:608` attempt 1 | M1, M2, M3 | none | **N** |
| W6 | controller `:480 sha256_path(app)` (attempt k) | controller `:511` executes app (attempt k) | M3, M1 | none — digest taken before launch, never re-bound to the launched bytes | **N** |
| W7 | attempt 1 `:532` receipt written | attempt 2 `:480` digest recomputed | M1, M2, M3 | receipts' `app_digest` values *exist* but are never compared (by controller or verifier) | **N** (values present, comparison absent) |
| W8 | controller `:511` launch | controller `:615 after = sha256_path(app)` | M3, M1 | `:616-617 SIGNED_APP_MUTATED` — catches only a **persistent** tree-digest change across the joint window (partial) | **Y (partial only)** |
| W9 | controller `:615 after` | controller `:618` verifier invoked | M1, M2, M3, M10 | none — verifier never opens the bundle; run still prints `"verifier": "PASS"` | **N** |
| W10 | controller `:618` verifier returns | receipt staged/archived | M1, M2, M3, M10 | `repeatability.app_digest` is a bare hex string with **no path**, no retained home (A7) | **N** |
| W11 | indefinite future | — | M10, or any rebuild/re-sign | none — `.stage-b-build/` is untracked + not ignored (A9); durable home is an open owner decision (`OD-9`) | **N** |

**Net:** of eleven windows, exactly **one** has any detector, and that detector (`:616-617`) is a producer-authored self-consistency check over a jointly-defined interval — it is never re-derived by the verifier and does not cover any window that begins after `:615`, nor any swap-and-restore. `[INFERRED_FROM_CODE, grounded in the MEASURED lines cited above]`

---

## 5. Appendix — commands and observed output

### 5.1 Preflight, ignore rules, layout

```console
$ git rev-parse HEAD                                     # workdir=LANE-A
59b8bfaeeab9aa74763543755c38ca4384102687
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-A-build-sign-dataflow
$ git status --porcelain
                                        # empty
$ ls -la .stage-b-build && ls -la macos/stage_b/.build
ls: .stage-b-build: No such file or directory
ls: macos/stage_b/.build: No such file or directory
```

Canonical worktree (`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`), read-only:

```console
$ ls -la .stage-b-build/
StageBSandboxRunner.app/          StageBSandboxRunner.entitlements  codesign-entitlements.txt
deny/                             designated-requirement.txt        host-discovery.json
output/                           stage-b-v2-run-config.json        synthetic/
$ ls -la macos/stage_b/.build/
.lock  arm64-apple-macosx/  artifacts/  build.db  checkouts/  debug@  debug.yaml
plugin-tools.yaml  release@  release.yaml  repositories/  workspace-state.json
$ find macos/stage_b/.build/arm64-apple-macosx -maxdepth 1
…/arm64-apple-macosx
…/arm64-apple-macosx/release
…/arm64-apple-macosx/debug
$ ls -la macos/stage_b/.build/arm64-apple-macosx/release/
ModuleCache/  Modules/  StageBSandboxRunner.build/  StageBSandboxRunnerPackageTests.build/
StageBSandboxRunnerTests.build/  description.json  plugin-tools-description.json
stage-b-sandbox-runner*  stage-b-sandbox-runner.dSYM/  stage-b-sandbox-runner.product/
swift-version-4881011CECF3EC49.txt
```

### 5.2 `sha256_path` recomputation on the retained canonical bundle (read-only)

```console
$ python3 - <<'PY'   # imports the controller by path and calls its own sha256_path
… m.sha256_path(app) …
PY
sha256_path(app)  = a1e688bf0e7c6d56310e5b3f94bf880f88caf5c15b21bedb57ab4cc233f4b21c
sha256(exe)       = fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef
sha256(buildprod) = 6f94314d9472e473a831a05e2c9bb97f47b4394cd598707efdd7fa95fb18f396
exe size          = 279856
prod size         = 261576
  member: Contents/Info.plist eeca4de87622d341 mode= 0o644
  member: Contents/MacOS/StageBSandboxRunner fa016551103e239a mode= 0o755
  member: Contents/_CodeSignature/CodeResources 6686de10a28a2fe1 mode= 0o644
dirs: ['Contents', 'Contents/MacOS', 'Contents/_CodeSignature']
symlinks anywhere in app: []
```

```console
$ xattr -l .stage-b-build/StageBSandboxRunner.app                    # exit=0, no output
$ xattr -l .stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner   # exit=0, no output
$ xattr -l .stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources # exit=0, no output
$ stat -f "%Sm %N" <bundle members>
Sep 14 01:17:44 2026 .stage-b-build/StageBSandboxRunner.app
Sep 14 01:17:44 2026 .stage-b-build/StageBSandboxRunner.app/Contents
Sep 15 20:23:54 2026 .stage-b-build/StageBSandboxRunner.app/Contents/Info.plist
Sep 15 20:23:54 2026 .stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner
Sep 14 01:17:44 2026 .stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature
Sep 15 20:23:54 2026 .stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources
Sep 15 20:23:54 2026 .stage-b-build/codesign-entitlements.txt
Sep 15 20:23:54 2026 .stage-b-build/designated-requirement.txt
```

### 5.3 `git check-ignore -v --no-index` sweep (canonical worktree)

```console
$ git ls-files .stage-b-build/ | wc -l          → 0
$ git ls-files macos/stage_b/.build | wc -l     → 0
$ git status --porcelain --ignored
?? .agents/
?? .stage-b-build/
?? docs/gate0/runs/
?? macos/stage_b/.build/
!! .DS_Store
!! .pytest_cache/
!! macos/stage_b/.build/build.db
!! scripts/__pycache__/
…
$ for p in …; do git check-ignore -v --no-index "$p"; done
.stage-b-build/StageBSandboxRunner.app                                 NOT_IGNORED (exit=1)
.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner NOT_IGNORED (exit=1)
.stage-b-build/codesign-entitlements.txt                               NOT_IGNORED (exit=1)
.stage-b-build/designated-requirement.txt                              NOT_IGNORED (exit=1)
.stage-b-build/host-discovery.json                                     NOT_IGNORED (exit=1)
.stage-b-build/StageBSandboxRunner.entitlements                        NOT_IGNORED (exit=1)
.stage-b-build/stage-b-v2-run-config.json                              NOT_IGNORED (exit=1)
.stage-b-build/output                                                  IGNORED -> .gitignore:30:output/	.stage-b-build/output
.stage-b-build/deny                                                    NOT_IGNORED (exit=1)
.stage-b-build/synthetic                                               NOT_IGNORED (exit=1)
macos/stage_b/.build/debug                                             NOT_IGNORED (exit=1)
macos/stage_b/.build/release                                           NOT_IGNORED (exit=1)
macos/stage_b/.build/build.db                                          IGNORED -> .gitignore:16:*.db	macos/stage_b/.build/build.db
docs/gate0/runs                                                        NOT_IGNORED (exit=1)
$ git status --porcelain --untracked-files=all | grep -E "stage_b/\.build|stage-b-build"
?? .stage-b-build/StageBSandboxRunner.app/Contents/Info.plist
?? .stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner
?? .stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources
?? .stage-b-build/StageBSandboxRunner.entitlements
?? .stage-b-build/codesign-entitlements.txt
?? .stage-b-build/designated-requirement.txt
?? .stage-b-build/host-discovery.json
?? .stage-b-build/stage-b-v2-run-config.json
?? macos/stage_b/.build/.lock
?? macos/stage_b/.build/arm64-apple-macosx/debug/ModuleCache/…/*.pcm
…
```

### 5.4 No binding / no digest computation on the verifier side

```console
$ grep -n "sha256\|hashlib" scripts/verify-stage-b-sandbox.py
                                        # no output
$ grep -rn "write_run_evidence" scripts/ src/ tests/
scripts/stage-b-signed-controller.py:639:def write_run_evidence(…
tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:86:    controller.write_run_evidence(…
$ find . -name "run-evidence.json" -not -path "./.git/*"
                                        # no output
$ grep -rn "controller-summary" scripts/ src/ tests/ docs/ | grep -v docs/agent-runs
scripts/stage-b-signed-controller.py:628: … (output / "controller-summary.json").write_text(…
tests/gate0/integration/…:601, :617, :633, :659   (test assertions only)
$ grep -n "Executable" scripts/stage-b-signed-controller.py
                                        # no output
$ grep -rn "stage-b-build-app\.sh" . | grep -v "^\./\.git/" | grep -v docs/agent-runs
./tests/gate0/unit/test_stage_b_build_script.py:8:  (reads the script's TEXT only)
./docs/audits/…  ./docs/superpowers/plans/…   (citations only — no execution)
```

---

## 6. Findings (dataflow only — no proposed fix)

1. **The producer emits a path and nothing else.** `stage-b-build-app.sh:23` echoes `$APP`; the script computes no digest, writes no manifest, and nothing in the repository captures the echo. The consumer's `--app` is a required, arbitrary, caller-chosen absolute path (`stage-b-signed-controller.py:544, :567`) accepted after only `is_absolute()` and `is_file()+X_OK` (`:107-111`, `:122-126`). **`MEASURED: no binding exists` (A11).**
2. **The receipt carries no bundle path at all.** `bundle = {"app_sandbox": bool}` (`:186-188`; contract `:339-341`), so `repeatability.app_digest` is a bare 64-hex string whose referent is not recorded anywhere. (A7)
3. **No verifier-side measurement of the bundle exists.** The verifier CLI has no app/bundle/path/digest argument (`:529-541`), contains zero `hashlib`/`sha256` references, and checks `repeatability.app_digest` only for non-emptiness (`:134-135`). The controller passes it two receipt paths and nothing else (`:618`). (A5, A6-W9, A7)
4. **The one self-consistency check is producer-authored and narrow.** `SIGNED_APP_MUTATED` (`:616-617`) compares only two of three independent `sha256_path` computations (`:575`, `:480`×2, `:615`), covers only the joint window around the attempts, and is never re-derived by the verifier. (A4-M4, A6-W8)
5. **The path is not reproducible and is load-bearing for the signed bytes.** `$ROOT` follows the script's location (`:3`); `BUILD_ROOT` derives from it (`:4`); `APP` is a pure function of `BUILD_ROOT` (`:9`); and the absolute path, the four absolute read-only roots and the one absolute read-write root are all **signed** (A2, A8). `RD-1`'s three preconditions (`recovery-design.md:667-677`) are stated in prose only; the script's own defaults violate precondition 2 the moment `STAGE_B_BUILD_ROOT` is set alone. (A2, A8)
6. **The signed bundle is untracked and NOT ignored**, and so is the whole SwiftPM `.build` tree and `docs/gate0/runs/`. Only `.stage-b-build/output/`, `*.db` and bare `output/` directories are ignored. The retained bundle has already been overwritten in place by a later `--force` run (dir mtime Sep 14 vs file mtimes Sep 15). (A2, A9)
7. **`app_executable()`'s dir-or-file dispatch means "the artifact" has two incomparable identities** under one receipt field name, and the caller never records which was used. (A10)
8. **Corroborating observation, not a divergence proof.** The retained `.build` release product and the retained bundle's executable hold different bytes (`6f94314d…` / 279 856 B vs `fa016551…` / 261 576 B); the size delta is consistent with `codesign` appending a signature. Either way, **no observable in the repository relates the two.** (A6, A7)

**Relationship to the accepted defect (stated as alignment, not as a fix):** the retained implementation exhibits exactly the `(A)/(B)/(C)` separation the governing principle forbids collapsing — the *path* exists (`stage-b-build-app.sh:9`, `:23`), a *digest of the bytes measured* exists (`repeatability.app_digest`, controller-side only), and *retained evidence* does not exist for the measured bundle (untracked, not ignored, no path recorded, `OD-9` open). There is **no node, field, or argument in the current implementation that plays the role of the missing identity boundary**. `[INFERRED_FROM_CODE, grounded in the MEASURED citations above]`

---

## 7. `NOT_OBSERVED` / blockers / unresolved

- `NOT_OBSERVED` — a per-turn served-model record or harness runtime identity line for this session; effective model/reasoning is asserted from `~/.dsh/settings.yaml` only (§0.1).
- `NOT_OBSERVED` — any in-repo, CI, or hook caller of `scripts/stage-b-build-app.sh`; the producer is out-of-band (§A1).
- `NOT_OBSERVED` — the value of `swift build --show-bin-path` on this host, because running `swift build` is prohibited in this lane. The SwiftPM `.build` layout was observed read-only instead (`macos/stage_b/.build/release -> arm64-apple-macosx/release`) (§A8).
- `NOT_OBSERVED` — the historical `$APP` string that produced the retained bundle: the receipt records no path, and `controller-summary.json` does not exist in either worktree.
- `NOT_OBSERVED` — any concrete instance of `sha256_path` mis-handling a symlink, because the retained bundle contains none; that row is `INFERRED_FROM_CODE` (§A7).
- `NOT_OBSERVED` — any artifact in either worktree containing `a1e688bf0e7c6d56310e5b3f94bf880f88caf5c15b21bedb57ab4cc233f4b21c` (§A7).
- `NOT_OBSERVED` — a fresh `codesign -d --entitlements :-` extraction to compare against the recorded `c6e5d058…` baseline: the lane prohibits mutating codesign and I chose not to run `codesign -d*` at all, so the entitlement-bytes comparison rests on the already-recorded receipt and design-doc values (§A2).
- **Blocker:** none. Preflight matched; nothing in the read scope was inaccessible; the lane's reasoning load was within `high`.
- **Unresolved by design:** this lane proposes no fix, no owner ruling, and no architecture. All architecture-level conclusions are the parent's.

**Candidate files changed: `NONE`.** No repository file other than this memo was created, modified, deleted, chmod'ed, or signed. No build, sign, mutating codesign, `swift build`, live probe, network call, provider call, model download, dependency install, or protected-media touch was performed. The canonical worktree was read only; the retained `.stage-b-build/` artifacts were read only; the only `git` write commands were `git add <this memo>` and a single `git commit` of it on this lane branch (no push, no branch creation, no `main`).

---

## 8. Memo commit

```
MEMO_COMMIT (the commit that first introduced this memo):
    fd943e149d9f0be7f6fd446ed839d0c41b200537
```

The **branch tip** is the single `git commit --amend` that inserted the SHA above; it is the commit
that carries this memo and its SHA is one `git rev-parse HEAD` away on this lane branch. A commit
cannot contain its own hash, so the memo text records the introducing commit and the tip is its
metadata-only successor: the two differ **only** by this section's SHA line, and
`git show <introducing SHA>:<memo path>` exists and is identical apart from it.

Verification for the parent:

```bash
git -C /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A log --oneline -3
git -C /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A rev-parse HEAD
git -C /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-A show --stat HEAD   # exactly one file: this memo
```

---

## 9. Final verdict

**`LANE_A_COMPLETE`** — the current build/sign dataflow in `scripts/stage-b-build-app.sh` → `scripts/stage-b-signed-controller.py` → `scripts/verify-stage-b-sandbox.py` has **no identity-bearing home for the signed bundle**: the producer emits only a caller-choosable path (`:9`, `:23`), the receipt records only a producer-authored digest with no path and no retained home (`:480`; `bundle = {"app_sandbox": bool}`), and the verifier receives only receipts, never the artifact (`verify-stage-b-sandbox.py:529-541`, `:134-135`), leaving eleven distinct post-sign mutation windows of which exactly one has a partial, producer-authored detector (`:616-617`).
