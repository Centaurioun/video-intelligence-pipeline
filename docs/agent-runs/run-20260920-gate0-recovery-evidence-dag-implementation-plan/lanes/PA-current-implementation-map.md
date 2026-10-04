# PA — Current Implementation Map (REVIEW_ONLY)

**Lane identity**

| Field | Value |
|---|---|
| `run_id` | `run-20260920-gate0-recovery-evidence-dag-implementation-plan` |
| `lane_id` | `PA-current-implementation-map` |
| Base SHA | `8a5e4fd91d85b19218687c425a6a579cacb72a9d` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PA-current-implementation-map` |
| Worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PA-current-implementation-map` |
| Write mode | REVIEW_ONLY — this memo is the only file written |
| Model / reasoning contract | `deepseek-flash` / `high` (declared) — effective value reported in the envelope |
| Design authority (vocabulary only) | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` (verified by `git -C <worktree> rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`) |

**Method.** Every claim below was read from the current bytes at the base SHA with the `read` tool or read-only `grep`/`wc`/`git` reads. No build, no signing, no `codesign` execution, no network, no dependency install, no model download. Anything not determinable is marked `NOT_OBSERVED`.

**Scope note.** This is a factual map of the current code path from inputs to packaging/state. It contains no plan prose, no recommendations, and no proposed edits.

---

## 0. Language, size, and interpreter facts

### 0.1 Line counts and language split

Python 3.11 modules (`from __future__ import annotations` throughout; no version-conditional syntax observed):

| File | Lines |
|---|---|
| `scripts/stage-b-discover-host.py` | 127 |
| `scripts/stage-b-loopback-sentinel.py` | 53 |
| `scripts/stage-b-render-entitlements.py` | 27 |
| `scripts/stage-b-signed-controller.py` | 688 |
| `scripts/target-safety-validate.py` | 287 |
| `scripts/verify-stage-b-sandbox.py` | 557 |
| `scripts/verify-gate0.py` | 163 |
| `scripts/gate0-macos-stage-a.py` | 16 |
| `scripts/bootstrap-references.py` | 169 |
| `scripts/build-reference-pack.py` | 181 |
| `src/gate0/feasibility/__init__.py` | 21 |
| `src/gate0/feasibility/macos_stage_a.py` | 95 |
| `src/gate0/feasibility/macos_stage_b_contract.py` | 642 |
| `src/gate0/feasibility/macos_stage_b_network.py` | 189 |
| `src/gate0/feasibility/macos_stage_b_os_evidence.py` | 473 |
| `src/gate0/feasibility/macos_stage_b_probe_entrypoint.py` | 145 |
| `src/gate0/feasibility/macos_stage_b_receipt.py` | 245 |
| `src/gate0/feasibility/macos_stage_b_source_identity.py` | 217 |
| `src/gate0/feasibility/macos_stage_b_target_safety.py` | 461 |
| `src/gate0/feasibility/macos_stage_b_v3_predicates.py` | 593 |
| `src/gate0/feasibility/macos_stage_b_v3_schema.py` | 133 |
| `src/gate0/feasibility/macos_stage_b_verdict.py` | 1637 |
| `src/gate0/feasibility/macos_stage_b_worker.py` | 1025 |
| `tests/gate0/conftest.py` | 1008 |
Non-Python entry points: `scripts/stage-b-build-app.sh` (23 lines, `bash`), `scripts/run-stage-b-feasibility.sh` (16 lines, `sh`).

Swift sources (`macos/stage_b/`; the tree contains exactly these 10 files, no `.entitlements` file):

| File | Lines |
|---|---|
| `macos/stage_b/Package.swift` | 12 |
| `macos/stage_b/Info.plist` | 11 |
| `macos/stage_b/Sources/StageBSandboxRunner/main.swift` | 10 |
| `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift` | 126 |
| `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift` | 262 |
| `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift` | 52 |
| `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift` | 31 |
| `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift` | 80 |
| `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift` | 90 |
| `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift` | 42 |

Swift toolchain contract: `// swift-tools-version: 5.9` (`macos/stage_b/Package.swift:1`), `platforms: [.macOS(.v13)]` (`Package.swift:6`), package name `StageBSandboxRunner` (`Package.swift:5`), product/executable name **`stage-b-sandbox-runner`** (`Package.swift:7`), target `StageBSandboxRunner` (`Package.swift:9`), test target `StageBSandboxRunnerTests` (`Package.swift:10`), **zero package dependencies** (no `dependencies:` parameter anywhere in `Package.swift:1-12`). All three Swift test files `import XCTest` and use `XCTestCase` subclasses — no `swift-testing` (`import Testing`, `@Test`, `#expect` absent).

### 0.2 Pinned Python interpreter

- Repo-local Gate-0 environment is named `.venv-gate0` and is expected to be Python `3.11.9` with `pytest 8.3.3`: `docs/gate0/implementation-receipt.md:42` (`".venv-gate0/bin/python --version": Python 3.11.9; pytest 8.3.3`), `docs/goals/issue-11-bootstrap-and-t01-goal.md:38`, `docs/goals/issue-12-resume-issue9-t02-t11-goal.md:17`.
- **`.venv-gate0/` does not exist in this worktree** (`ls -d .venv-gate0` → `No such file or directory`). Its absence is consistent with `.gitignore:7` (`.venv-gate0/`). Interpreter path itself: `NOT_OBSERVED` in this worktree.
- The literal pinned interpreter for the *sandbox* path is `/usr/bin/python3.11` with `interpreter_version` `3.11.9`: `config/gate0/default.json` (`runtime.python_path`, `runtime.python_version`, `sandbox.interpreter_path`, `sandbox.interpreter_version`), `src/gate0/stages/preflight.py:35` (`cls("/usr/bin/bwrap", "synthetic", digest, "/usr/bin/python3.11", "3.11.9", ...)`), `src/gate0/stages/preflight.py:74` (default `"/usr/bin/python3.11"`).
- Dependency locks: `requirements/gate0.lock` contains exactly `pytest==8.3.3` (line 2). `requirements/gate0-macos-stage-a.in` pins `pytest==8.3.3`, `torch==2.14.0`, `transformers==5.17.0`, `tokenizers==0.23.2`, `sentencepiece==0.2.2`, `safetensors==0.8.0`, `Pillow==12.3.0`, `numpy==2.5.3`, `psutil==7.2.2`, `protobuf==7.36.1`.
- **Inconsistency (`MEASURED`):** `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift:105` hard-codes `"lib/python3.14/site-packages"` for the child's `PYTHONPATH`, while the pinned interpreter elsewhere is 3.11.9. The literal is `let sitePackages = venvRoot.appendingPathComponent("lib/python3.14/site-packages")`.

### 0.3 Test runner command(s) and deselection

Documented commands (`PYTHONPATH=src .venv-gate0/bin/python -m pytest ...`), from `docs/gate0/implementation-receipt.md:49-53`:

```
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13 --synthetic-only
```

There is **no** `pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini`, or `Makefile` in the repository root (`ls *.toml *.cfg *.ini` → none). Consequently there are **no `addopts` and no registered marker table outside `conftest.py`**.

Deselection of live signed-app nodes is implemented entirely in `tests/gate0/conftest.py`:

- `tests/gate0/conftest.py:983` — `SIGNED_APP_MARKER = "requires_signed_app"`.
- `tests/gate0/conftest.py:986-990` — `pytest_addoption` registers `--run-signed-app` (`action="store_true"`, `default=False`).
- `tests/gate0/conftest.py:993-997` — `pytest_configure` registers the marker description.
- `tests/gate0/conftest.py:1000-1008` — `pytest_collection_modifyitems`: if `config.getoption("--run-signed-app")` is true it returns immediately; otherwise it builds `deselected = [item for item in items if item.get_closest_marker(SIGNED_APP_MARKER) is not None]`, removes each from `items`, and calls `config.hook.pytest_deselected(items=deselected)`. Deselection is used, **not** `pytest.mark.skip` / `skipif`.
- Rationale comment at `tests/gate0/conftest.py:975-982`, including the note that the hooks live in this file because "the repository has no `__init__.py` files: a second `conftest.py` anywhere in the tree resolves to the same `conftest` module name".
- The two live nodes are in `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (marker applied at the bottom of the file; comment `:638` "Live signed-run nodes -- deselected unless --run-signed-app is passed."). The live node resolves the app from `os.environ.get("STAGE_B_APP", str(DEFAULT_APP))` at `test_macos_stage_b_v2_sandbox.py:162`, where `DEFAULT_APP = ROOT / ".stage-b-build" / "StageBSandboxRunner.app"` (`:39`) and `DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"` (`:40`).

---

## 1. Entry points and ownership

Every entry point, its exact CLI surface, what it writes, and where.

### 1.1 `scripts/stage-b-build-app.sh` — build + sign producer (`bash`, 23 lines)

Producer-supplied environment inputs (all with defaults):

| Env var | Default | Line |
|---|---|---|
| `STAGE_B_BUILD_ROOT` | `$ROOT/.stage-b-build` | `:4` |
| `STAGE_B_SIGN_IDENTITY` | *(empty; empty ⇒ hard exit 20)* | `:5` |
| `STAGE_B_DISCOVERY` | `$BUILD_ROOT/host-discovery.json` | `:7` |
| `STAGE_B_ENTITLEMENTS` | `$BUILD_ROOT/StageBSandboxRunner.entitlements` | `:8` |
| `STAGE_B_OUTPUT_ROOT` | `${BUILD_ROOT}/output` (inlined twice) | `:11`, `:12` |

No positional arguments and no `--flag` CLI at all. `ROOT` is internally derived as the script's parent directory (`:3`). Output/artifact literals: `APP="$BUILD_ROOT/StageBSandboxRunner.app"` (`:9`), `BIN_PATH` from SwiftPM (`:13`), `PRODUCT="$BIN_PATH/stage-b-sandbox-runner"` (`:14`), `codesign-entitlements.txt` (`:21`), `designated-requirement.txt` (`:22`).

The script **prints the app bundle path to stdout** as its last statement (`:23`, `echo "$APP"`). No caller of this script exists in the repository except a string-assertion unit test — see §2.

### 1.2 `scripts/stage-b-discover-host.py` — host discovery (Python, 127 lines)

CLI (`:91`): `--output` (required), `--worktree` (default `os.getcwd()`), `--python`, `--ffmpeg`, `--ffprobe`, `--swiftc` (default `/usr/bin/swiftc`), `--model-root`, `--synthetic-root`, `--output-root`, `--stage-a-receipt`.

Writes exactly one file: `--output`, containing `json.dumps(data, sort_keys=True, indent=2) + "\n"` (`:126`), with `out.parent.mkdir(parents=True, exist_ok=True)` first (`:126`).

Emitted top-level keys (`:125`): `schema_version` (literal `"stage-b-host-discovery.v1"`), `signing`, `tools`, `roots`, `tool_dependency_roots`, `python_dependency_roots`, `status` (`"OBSERVED"`). `roots` keys: `worktree`, `worktree_src` (`worktree/src`), `python`, `python_runtime`, `ffmpeg`, `ffprobe`, `model`, `synthetic`, `output`. `tools` keys: `swiftc`, `python`, `ffmpeg`, `ffprobe` (each `{requested, path, digest, status}` from `tool()`, `:34-36`).

Read-only subprocesses: `/usr/bin/security find-identity -p codesigning -v` (`:26`), `/usr/bin/otool -L <path>` (`:52`, and `:76` inside `tree_dependency_roots`). It additionally reads `/opt/homebrew/Cellar` by glob for `mpg123` and `zstd` (`:120-123`) and, when `--model-root` is absent, recursively scans `--stage-a-receipt` JSON for the first key in `{"model_root","model_path","model_dir"}` (`:94-108`).

### 1.3 `scripts/stage-b-render-entitlements.py` — entitlement renderer (Python, 27 lines)

CLI (`:23`): `--discovery` (required), `--output` (required), `--output-root` (optional; falls back to `discovery["roots"]["output"]`, and a missing root is `SystemExit("MISSING_OUTPUT_ROOT")`, `:24-25`).

Module constant `FORBIDDEN = {"/", "/Users", "<user-home>", "/opt/homebrew", "/usr", "/System"}` (`:6`). `exact(path, *, writable=False)` (`:7-11`) resolves `~`, rejects a forbidden root with `ValueError("BROAD_ENTITLEMENT_ROOT:"+p)` and rejects a trailing-slash write root with `ValueError("NON_CANONICAL_WRITE_ROOT")`.

`render(discovery, output_root) -> dict` (`:13-20`) builds exactly three keys:

- `com.apple.security.app-sandbox`: `True`
- `com.apple.security.temporary-exception.files.absolute-path.read-only`: sorted unique list of `root + "/"` over `roots` keys `("worktree","worktree_src","python","python_runtime","model","synthetic","ffmpeg","ffprobe")` plus `tool_dependency_roots` plus `python_dependency_roots`
- `com.apple.security.temporary-exception.files.absolute-path.read-write`: `[output_root + "/"]`

Writes one file: `pathlib.Path(a.output).write_bytes(plistlib.dumps(render(d, root), sort_keys=True))` (`:26`). It does **not** create the output parent directory.

### 1.4 `scripts/stage-b-signed-controller.py` — the executor/controller (Python, 688 lines)

Module constants: `ROOT = Path(__file__).resolve().parents[1]` (`:39`), `DEFAULT_CERT = "/usr/bin/codesign"` (`:40`), `RECEIPT_SCOPE = "SYNTHETIC_ONLY"` (`:70`, guarded at import against `V2_SCOPE_VALUES`, `:71-72`), `HOSTNAME_EVIDENCE_REF = "evidence/hostname.ndjson"` (`:74`), `HOSTNAME_DIGEST_REF = "evidence/hostname.digests.json"` (`:75`), `CAPTURE_WINDOW_OBSERVED = "OBSERVED"` (`:76`), `ENVIRONMENT_SANITATION_SATISFIED = "SATISFIED"` (`:77`), `WORKER_RECEIPT_STATUS_SUCCEEDED = "SUCCEEDED"` (`:79`), `DYNAMIC_PORT_KEYS = ("loopback_port","proxy_port")` (`:83`), `DYNAMIC_PORT_SENTINEL = "<dynamic>"` (`:84`), `CommandRunner = Callable[[tuple[str, ...]], tuple[int, str, str]]` (`:86`), `RUN_EVIDENCE_SCHEMA = "stage-b-run-evidence.v1"` (`:636`). It inserts `<ROOT>/src` into `sys.path` (`:42-44`).

CLI surface (`:543-565`, exact argument names in order): `--app` (required), `--output-root` (required), `--repo-root` (default `str(ROOT)`), `--config-template`, `--run-config`, `--target-safety-artifact`, `--signing-metadata`, `--bundle-metadata`, `--entitlements-metadata`, `--python-executable`, `--model-root`, `--synthetic-root`, `--synthetic-media`, `--ffmpeg`, `--ffprobe`, `--deny-root`, `--expected-weights-sha256` (default `""`), `--run-id` (default `None`), `--sentinel` (default `str(ROOT / "scripts" / "stage-b-loopback-sentinel.py")`), `--verifier-wrapper` (default `str(ROOT / "scripts" / "run-stage-b-feasibility.sh")`), `--codesign` (default `DEFAULT_CERT`).

Functions: `sha256_path(path) -> str` (`:89`), `absolute(path, label) -> Path` (`:107`), `absolute_preserve_symlink(path, label) -> Path` (`:114`), `app_executable(app) -> Path` (`:122`), `_run(argv, *, check=True) -> CompletedProcess[str]` (`:129`), `entitlement_inventory(observed, *, complete) -> dict` (`:133`), `inspect_signature(app, codesign=Path(DEFAULT_CERT)) -> tuple[dict,dict,dict]` (`:157`), `launch_sentinel(script, duration=120.0) -> tuple[Popen, dict[str,int]]` (`:192`), `_read_json(path) -> dict` (`:211`), `repeatability_projection(config) -> dict` (`:221`), `run_config_projection_digest(config) -> str` (`:235`), `run_config_digest(path) -> str` (`:240`), `_hostname_row(worker_receipt) -> Mapping` (`:245`), `_parse_wall_clock(value) -> datetime` (`:252`), `_capture_window(row) -> CaptureWindow | None` (`:267`), `_serialize_capture(capture, *, evidence_ref) -> dict` (`:311`), `_not_observed_capture_document(*, probe_execution_id) -> dict` (`:341`), `capture_attempt_evidence(*, repeat_root, worker_receipt, command_runner=run_command) -> dict` (`:366`), `require_admissible_worker_receipt(worker) -> None` (`:416`), `build_v2_receipt(*, run_id, worker, attestation, signing, bundle, entitlements, app, config, run_config_identity, target_safety_ref) -> dict` (`:439`), `run_attempt(*, app, repeat_root, config, sentinel, signing, bundle, entitlements, wrapper, run_id, repeatability, run_config_identity, target_safety_ref, command_runner=run_command) -> Path` (`:495`), `main(argv=None) -> int` (`:542`), `write_run_evidence(directory, *, run_id, run_config, app_digest, entitlement_digest, source_identity_digest, target_safety_artifact) -> dict` (`:639`).

`main` returns `0` on success and `20` on any `(OSError, ValueError, subprocess.SubprocessError)` after printing `BLOCKED:<exc>` to stderr (`:631-633`). `write_run_evidence` is **never called by `main`**; its only caller in the repository is `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:86`.

### 1.5 `scripts/run-stage-b-feasibility.sh` — verifier wrapper (`sh`, 16 lines)

Positional: `RECEIPT.json [REPEAT_RECEIPT.json]`; usage guard exits `64` unless 1 or 2 args (`:6-9`). Derives `repo_root` from its own location (`:11`), prepends `$repo_root/src` to `PYTHONPATH` (`:12`), then `exec python3 "$repo_root/scripts/verify-stage-b-sandbox.py" "$1"` or with `--repeat-receipt "$2"` (`:13-16`). It passes **no** `--certification-surface` and no `--os-evidence-capture` / `--target-safety-artifact`, so the wrapper always drives the `legacy` surface.

### 1.6 `scripts/verify-stage-b-sandbox.py` — verifier (Python, 557 lines)

Module constants: `PROBES = ("remote_tcp","loopback_tcp","dns_udp","proxy_shaped","provider_shaped")` (`:53`), `PROHIBITED = ("protected_media","provider_cloud","mps_cuda","issue17","gate_promotion","model_mutation","network_extension","system_filtering")` (`:54`), `HISTORICAL_V1_OUTCOME = "HISTORICAL_V1_NON_PROMOTING"` (`:58`), `_CAPTURE_FIELDS` (`:60-64`), `_WINDOW_FIELDS` (`:65-66`), `_RECORD_FIELDS` (`:67-68`).

CLI (`:530-540`): positional `receipt` (type `Path`), `--repeat-receipt` (`Path`), `--allow-real` (`store_true`), `--os-evidence-capture` (`Path`), `--target-safety-artifact` (`Path`), `--now`, `--certification-surface` (`choices=("legacy","v3")`, `default="legacy"`).

Functions: `_mapping` (`:71`), `_nonempty` (`:77`), `_verify_security_evidence(receipt, *, synthetic_only)` (`:82`), `verify_receipt(receipt, *, synthetic_only=True) -> dict` (`:138`), `_read(path)` (`:156`), `_read_json(path, label)` (`:164`), `_resolve_reference(reference, base) -> Path` (`:172`), `_load_capture(path) -> OsEvidenceCapture` (`:177`), `_hostname_row(receipt)` (`:224`), `_declares_usable_wall_clock_pair(receipt) -> bool` (`:235`), `_wall_clock_presence_parity(first, second) -> tuple[bool, str|None]` (`:262`), `_same_reference(left, right) -> bool` (`:272`), `_declared_reference(row, field, base) -> Path|None` (`:284`), `_load_v2_evidence(...)` (`:294`), `_terminal_security_verdict(...)` (`:378`), `verify_v2_receipt(receipt, *, receipt_path, capture_path=None, artifact_path=None, now=None) -> dict` (`:401`), `verify_v3_receipt(receipt, *, receipt_path, now=None) -> dict` (`:438`), `_verify_legacy(first, args, version) -> int` (`:457`), `_verify_v3_surface(first, args, version) -> int` (`:487`), `main(argv=None) -> int` (`:529`).

Writes: nothing. It only reads. `main` returns `20` on `(ValueError, OSError, TypeError)` after printing `BLOCKED:<exc>` (`:548-553`).

`verify_v3_receipt` **does not call the v3 predicate engine**. It validates structure via `validate_stage_b_v3_receipt` and otherwise returns a hard-coded non-passing result (`:447-454`):

```python
    except ValueError as exc:
        return {"status": "INVALID_RECEIPT", "verdict": None, "promoting": False,
                "failure_code": f"INVALID_RECEIPT:{exc}", "failing_predicate": "structure"}
    return {"status": "NEEDS_WORK", "verdict": "NEEDS_WORK", "promoting": False,
            "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED",
            "failing_predicate": None}
```

`grep -n "derive_stage_b_v3\|predicate_" scripts/verify-stage-b-sandbox.py` → no matches. `grep -rn "derive_stage_b_v3" scripts/` → no matches. The only callers of `derive_stage_b_v3_verdict` are `tests/gate0/unit/test_macos_stage_b_v3_verdict.py:35,50,59,69,79,86,100,110,118,131,153` and `tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py:37`.

### 1.7 `scripts/target-safety-validate.py` — offline target-safety attempt producer (Python, 287 lines)

CLI (`:256-265`): `--literal` (required), `--target-class` (required), `--output` (required), `--ruleset-version` (int, default `TARGET_SAFETY_RULESET_VERSION`), `--run-config` (default `None`), `--entitlement-inventory` (default `None`), `--hosts-path` (default `/etc/hosts`), `--probe-call-site` (default `None`), `--receipt-schema-version` (default `STAGE_B_SCHEMA_VERSION_V2`), `--now` (default `None`).

Constants: `_FORBIDDEN_NETWORK_ENTITLEMENTS = ("com.apple.security.network.client", "com.apple.security.network.server")` (`:55-58`), `_SANDBOX_ENTITLEMENT = "com.apple.security.app-sandbox"` (`:59`).

Functions: `_check(check_id, status, evidence)` (`:62`), `_pass(check_id, source, observation)` (`:67`), `_not_observed(check_id, source, reason)` (`:71`), `_fail(check_id, source, reason)` (`:76`), `_read_bytes(path) -> tuple[bytes|None, str|None]` (`:81`), `_hosts_observation(literal, hosts_path) -> tuple[str|None, bool, str]` (`:88`), `_probe_call_site_check(literal, call_site_path) -> dict` (`:106`), `_entitlement_check(inventory_path) -> tuple[dict, str|None]` (`:122`), `_provenance_check(literal, target_class) -> dict` (`:155`), `build_artifact(*, literal, target_class, ruleset_version, run_config_path, entitlement_inventory, hosts_path, receipt_schema_version, now, probe_call_site) -> dict` (`:164`), `main(argv=None) -> int` (`:254`).

Writes exactly one file on success only: `output.parent.mkdir(parents=True, exist_ok=True)` then `output.write_bytes(canonical_text(artifact).encode("utf-8"))` (`:280-283`). On any exception it prints `TARGET_SAFETY_VALIDATION_ATTEMPT_FAILED:<type>:<exc>` to stderr and returns `2` **without writing** (`:276-278`).

`build_artifact` emits exactly these top-level keys (`:224-249`): `schema_version`, `artifact_role`, `target_literal`, `target_class`, `ruleset_version`, `checks`, `configuration_binding`, `host_state_binding`, `validity`, then `artifact_digest` (assigned at `:249` after `validate_target_safety_artifact` at `:250`). `checks` is ordered by `TARGET_SAFETY_CHECK_IDS` (`:230`) over the eight ids `C01_token_neutrality`, `C02_literal_shape`, `C03_class_pin`, `C04_probe_call_site`, `C05_renderer_closure`, `C06_hosts_absence`, `C07_entitlement_inventory`, `C08_provenance` (`:213-222`).

### 1.8 Other entry points present (not Stage-B subject files)

`scripts/verify-gate0.py` (163 lines) — shells out to `git -C <root> ls-files` (`:93`); `scripts/gate0-macos-stage-a.py` (16 lines); `scripts/bootstrap-references.py` (169 lines, runs `git` clone/sparse-checkout, `:44`, `:111`, `:120`); `scripts/build-reference-pack.py` (181 lines); `scripts/stage-b-loopback-sentinel.py` (53 lines; CLI `--duration` default `5.0`, `:14`; binds two loopback listeners on `("127.0.0.1", 0)` (`:19-26`) and prints `{"listeners": {...}}` then `{"accepted": [...]}` as JSON lines (`:27-29`, `:44`)); `scripts/gate0-run.sh` (868 bytes).

---

## 2. The current build/sign flow

Exact order of operations, which process performs each step, which paths are producer-supplied vs internally derived, and where the app bundle path is produced/captured/consumed.

### 2.1 Ordered operations

Every step below is `scripts/stage-b-build-app.sh`, executed under `set -euo pipefail` (`:2`).

| # | Line | Operation | Process |
|---|---|---|---|
| 1 | `:3` | `ROOT="$(cd "$(dirname "$0")/.." && pwd)"` — internally derived repo root | bash subshell |
| 2 | `:4` | `BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"` — producer-supplied root with an internally derived default | bash |
| 3 | `:5` | `IDENTITY="${STAGE_B_SIGN_IDENTITY:-}"` | bash |
| 4 | `:6` | `[[ -n "$IDENTITY" ]] \|\| { echo "BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY" >&2; exit 20; }` — signing identity is mandatory and is **not** discovered here | bash |
| 5 | `:7` | `DISCOVERY="${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}"` | bash |
| 6 | `:8` | `ENTITLEMENTS="${STAGE_B_ENTITLEMENTS:-$BUILD_ROOT/StageBSandboxRunner.entitlements}"` | bash |
| 7 | `:9` | `APP="$BUILD_ROOT/StageBSandboxRunner.app"` — **only** built from `BUILD_ROOT`; no env override | bash |
| 8 | `:10` | `mkdir -p "$BUILD_ROOT"` | bash |
| 9 | `:11` | `python3 "$ROOT/scripts/stage-b-discover-host.py" --output "$DISCOVERY" --worktree "$ROOT" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"` — **unconditionally re-discovers and overwrites** `$DISCOVERY` | `python3` |
| 10 | `:12` | `python3 "$ROOT/scripts/stage-b-render-entitlements.py" --discovery "$DISCOVERY" --output "$ENTITLEMENTS" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"` — **unconditionally re-renders into** `$ENTITLEMENTS` | `python3` |
| 11 | `:13` | `BIN_PATH="$(swift build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"` — SwiftPM chooses the bin dir | `swift` |
| 12 | `:14` | `PRODUCT="$BIN_PATH/stage-b-sandbox-runner"` | bash |
| 13 | `:15` | `[[ -x "$PRODUCT" ]] \|\| { echo "STAGE_B_BUILD_PRODUCT_MISSING:$PRODUCT" >&2; exit 21; }` | bash |
| 14 | `:16` | `mkdir -p "$APP/Contents/MacOS"` | bash |
| 15 | `:17` | `cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"` | `/bin/cp` |
| 16 | `:18` | `cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"` | `/bin/cp` |
| 17 | `:19` | `/usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"` — **the only mutating `codesign` invocation in the repository** | `/usr/bin/codesign` |
| 18 | `:20` | `/usr/bin/codesign --verify --strict --verbose=4 "$APP"` | `/usr/bin/codesign` |
| 19 | `:21` | `/usr/bin/codesign -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1` — note `2>&1`: stdout and stderr are merged into one file | `/usr/bin/codesign` |
| 20 | `:22` | `/usr/bin/codesign -d -r- "$APP" > "$BUILD_ROOT/designated-requirement.txt" 2>&1` | `/usr/bin/codesign` |
| 21 | `:23` | `echo "$APP"` — the app bundle path is emitted on stdout | bash |

Note the asymmetry: the `-dvvv --entitlements :-` capture at `:21` is written **only to a file** and its merged stdout+stderr form is not a parseable plist; whereas the controller independently runs `codesign -d --entitlements :-` and parses the XML it finds (`stage-b-signed-controller.py:165`, `:174-184`). The build script itself never parses the entitlement output.

### 2.2 Producer-supplied vs internally derived

- **Producer-supplied (env, build):** `STAGE_B_BUILD_ROOT`, `STAGE_B_SIGN_IDENTITY`, `STAGE_B_DISCOVERY`, `STAGE_B_ENTITLEMENTS`, `STAGE_B_OUTPUT_ROOT`.
- **Internally derived (build):** `ROOT` (`:3`), `APP` (`:9`), `BIN_PATH` (`:13`), `PRODUCT` (`:14`).
- `stage-b-discover-host.py` is invoked with only `--output`, `--worktree`, `--output-root` (`:11`). It receives **no** `--python`, `--ffmpeg`, `--ffprobe`, `--model-root`, `--synthetic-root`, or `--stage-a-receipt`, so on the governed build path `roots.python`, `roots.python_runtime`, `roots.ffmpeg`, `roots.ffprobe`, `roots.model`, `roots.synthetic`, `tool_dependency_roots`, and `python_dependency_roots` are all derived from `null` inputs or from the `/opt/homebrew/Cellar` glob. `--swiftc` keeps its internal default `/usr/bin/swiftc`.

### 2.3 Where the app bundle path is produced, captured, consumed

- **Produced:** `stage-b-build-app.sh:9` (`APP="$BUILD_ROOT/StageBSandboxRunner.app"`), materialized at `:16-18`, then signed at `:19`.
- **Captured:** only by `stage-b-build-app.sh:23` (`echo "$APP"`). There is no other capture: no lockfile, no manifest, no digest file. `grep -rn "stage-b-build-app"` finds no production caller; the only in-repo reference is the string assertion in `tests/gate0/unit/test_stage_b_build_script.py:8-11`, which asserts the exact SwiftPM invocation (`:9`), the product reassignment (`:10`), and the bundle copy destination (`:11`).
- **Consumed:** by the controller as a **caller-supplied** argument `--app` (`stage-b-signed-controller.py:544`, resolved at `:567` via `absolute(args.app, "app")`). `app_executable(app)` (`:122-126`) treats a directory as a bundle (`app / "Contents" / "MacOS" / "StageBSandboxRunner"`) and otherwise treats the argument as a bare executable. On the live-test path the app comes from `STAGE_B_APP` or the hard-coded `ROOT/.stage-b-build/StageBSandboxRunner.app` (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:39`, `:162`).

### 2.4 Controller execution flow (post-build)

`main` (`:542-633`) in order: validate/resolve `app`, `output_root`, `sentinel`, `verifier-wrapper` (wrapper must exist and be executable, else `VERIFIER_WRAPPER_MISSING`, `:569-570`); hash the bundle **before** (`before = sha256_path(app)`, `:575`); `inspect_signature(app, absolute(args.codesign, "codesign"))` (`:576`); derive `run_id` (`:577`); read the config template (`:578-580`); optionally read and compare caller-supplied `--signing-metadata` / `--bundle-metadata` / `--entitlements-metadata` against the observed objects, raising `<KEY>_METADATA_MISMATCH` on any difference (`:581-589`); assemble the run config from CLI options falling back to template keys for `("repo_root","python_executable","model_root","synthetic_root","synthetic_media","ffmpeg","ffprobe","deny_root")`, requiring all non-empty (`:590-596`); rename `ffmpeg`/`ffprobe` to `ffmpeg_path`/`ffprobe_path` (`:597`); attach `expected_weights_sha256` (`:598`); compute `run_config_identity` from the raw `--run-config` file digest or the port-normalized projection digest (`:603-604`); set `target_safety_ref` (`:605`); `output.mkdir(parents=True, exist_ok=False)` (`:606` — refuses a pre-existing output root); then for `number in (1, 2)` calls `run_attempt(...)` into `output / f"repeat-{number}"` (`:608-614`); re-hash the bundle and raise `SIGNED_APP_MUTATED` if it changed (`:615-617`); execute the verifier wrapper with the two receipt paths (`:618`); write `verifier.stdout.log` / `verifier.stderr.log` (`:619-620`); raise `VERIFIER_FAILED:<rc>` on a non-zero verifier exit (`:621-622`); write and print `controller-summary.json` (`:623-629`).

`run_attempt` (`:495-539`): `repeat_root.mkdir(parents=True, exist_ok=False)` (`:500`); start the loopback sentinel via `launch_sentinel` using `sys.executable` and `--duration 120.0` (`:501`, `:192-195`); write `repeat_root/config.json` = config + `run_id`, `output_root`, `worker_receipt`, `runner_attestation`, `loopback_port`, `proxy_port` (`:503-509`); execute the bundle executable with the config path as its single argument (`:510-511`, `_run((str(executable), str(config_path)), check=False)`); capture `controller.stdout.log` / `controller.stderr.log` (`:512-513`); raise `SIGNED_APP_FAILED:<rc>` on a non-zero app exit (`:514-515`); read `worker.json` and `runner.json` (`:516-517`); raise `WORKER_SUBRECEIPT_NOT_V2` unless the worker `schema_version` matches (`:518-519`); `require_admissible_worker_receipt(worker)` (`:523`); `capture_attempt_evidence(...)` (`:524-525`); `build_v2_receipt(...)` (`:526-530`); write `repeat_root/receipt.json` via `canonical_text` (`:531-532`); always terminate the sentinel in `finally` (`:534-539`).

The in-bundle runner's own flow: `main.swift:4` requires exactly one argument; `main.swift:5` reads the config from `CommandLine.arguments[1]`; `main.swift:6` calls `ChildLauncher.launch`; `ChildLauncher.swift:29-30` launches `config.pythonExecutable -m gate0.feasibility.macos_stage_b_worker --config <configPath.path>` with `environment: config.sanitizedEnvironment` (`:31`) and `currentDirectoryURL: config.outputRoot` (`:36`); `main.swift:8-9` builds and writes the attestation to `config.runnerAttestation`.

**Closed-set config contract.** `RunnerConfig` is a **closed 16-key** struct, not 15: 16 stored properties at `RunnerConfig.swift:11-27` and 16 `CodingKeys` at `:29-36`, the 16th being `execution_mode` (`:35`). Exact-set equality is enforced at `:44` (`guard supplied == expected else { throw RunnerConfigError.unknownField }`) *before* any field is read, so a missing key — including a missing `execution_mode` — is `.unknownField`, never a default. The keys are `run_id`, `repo_root`, `python_executable`, `model_root`, `synthetic_root`, `synthetic_media`, `ffmpeg_path`, `ffprobe_path`, `output_root`, `deny_root`, `worker_receipt`, `runner_attestation`, `loopback_port`, `proxy_port`, `expected_weights_sha256`, `execution_mode` (`:30-35`). The controller injects only `run_id`, `output_root`, `worker_receipt`, `runner_attestation`, `loopback_port`, `proxy_port` and renames `ffmpeg`/`ffprobe` (`:503-507`, `:597`), so **`model_root`, `synthetic_root`, `synthetic_media`, `ffmpeg_path`, `ffprobe_path`, `deny_root`, and `execution_mode` must come from the caller's `--config-template`/`--run-config`**. `docs/gate0/macos-stage-b-c2-v2-receipt.md:83` describes the historical run config as "all 15 `RunnerConfig` keys" and the JSON reproduced at `:88-102` has 15 keys and **no `execution_mode`** — so that documented historical config is rejected by the current closed 16-key decoder (`RunnerConfigTests.swift:39-52` asserts exactly this rejection).

---

## 3. Current mutable paths and scratch roots

### 3.1 Every path the build writes into

All build writes are rooted at `$BUILD_ROOT` (default `<repo>/.stage-b-build`), except the SwiftPM bin path:

| Path | Written by | Line |
|---|---|---|
| `$BUILD_ROOT` (directory) | `mkdir -p` | `stage-b-build-app.sh:10` |
| `$DISCOVERY` (default `$BUILD_ROOT/host-discovery.json`) | `stage-b-discover-host.py` (`out.parent.mkdir(parents=True, exist_ok=True)`; `out.write_text`) | `stage-b-discover-host.py:126`; invoked `stage-b-build-app.sh:11` |
| `$ENTITLEMENTS` (default `$BUILD_ROOT/StageBSandboxRunner.entitlements`) | `stage-b-render-entitlements.py` (`write_bytes`; **no parent mkdir**) | `stage-b-render-entitlements.py:26`; invoked `stage-b-build-app.sh:12` |
| `$BIN_PATH` (SwiftPM bin dir, internally chosen) | `swift build -c release` | `stage-b-build-app.sh:13` |
| `$APP/Contents/MacOS` (directory) | `mkdir -p` | `stage-b-build-app.sh:16` |
| `$APP/Contents/Info.plist` | `cp` | `stage-b-build-app.sh:17` |
| `$APP/Contents/MacOS/StageBSandboxRunner` | `cp` | `stage-b-build-app.sh:18` |
| `$APP` (signature: `_CodeSignature/`, embedded entitlements, Mach-O signature region) | `codesign --force` | `stage-b-build-app.sh:19` |
| `$BUILD_ROOT/codesign-entitlements.txt` | shell redirect of `codesign -dvvv ... 2>&1` | `stage-b-build-app.sh:21` |
| `$BUILD_ROOT/designated-requirement.txt` | shell redirect of `codesign -d -r- ... 2>&1` | `stage-b-build-app.sh:22` |

### 3.2 Controller scratch roots

For a given `--output-root` (required, `mkdir(..., exist_ok=False)` at `:606`):

`<output-root>/repeat-1/` and `<output-root>/repeat-2/` each receive: `config.json` (`:508-509`), `worker.json` (written by the Python worker to the config's `worker_receipt` path), `runner.json` (written by the Swift runner to `runner_attestation`), `controller.stdout.log` (`:512`), `controller.stderr.log` (`:513`), `evidence/hostname.ndjson` (`:405`), `evidence/hostname.digests.json` (`:406-412`), `receipt.json` (`:531-532`). Directly under `--output-root`: `verifier.stdout.log` (`:619`), `verifier.stderr.log` (`:620`), `controller-summary.json` (`:628`).

The Swift runner additionally creates under `output_root`: the root itself, `cache/`, `hf-home/`, `tmp/` (`ChildLauncher.swift:16-17`), and `runner.stdout.log` / `runner.stderr.log` (`ChildLauncher.swift:18-20`). The R/W entitlement rendered by the renderer is exactly the `--output-root` directory (`stage-b-render-entitlements.py:20`).

`write_run_evidence` writes `<directory>/<run_id>/run-evidence.json` (`stage-b-signed-controller.py:658-659`, `:682-683`).

### 3.3 Can a tracked path be written?

**Yes.** The default build root `$ROOT/.stage-b-build` is *inside the repository working tree*, and it is **not git-ignored**:

- `git -C <worktree> check-ignore -v .stage-b-build` → no output, exit 1 (not ignored); the same for `.stage-b-build/output`.
- `.gitignore` (47 lines) lists `external/`, `.venv/`, `.venv-gate0/`, `venv/`, `__pycache__/`, `*.py[cod]`, `.DS_Store`, `*.db`, `*.sqlite`, `*.sqlite3`, `qdrant_storage/`, `cache/`, `caches/`, `models/`, `model_weights/`, `media/`, `videos/`, `proxies/`, `renders/`, `output/`, `outputs/`, `temp/`, `tmp/`, `.env`, `.env.*` (`!.env.example`), `prototypes/google-video-analyzer/dist/`, `.worktrees/`, `.gate0-bootstrap/`. **`.stage-b-build` is absent from that list.**
- `.stage-b-build/` does not currently exist in this worktree (`ls -la .stage-b-build` → `No such file or directory`), so no such path is tracked today (`find . -maxdepth 2 -name '.stage-b-build*'` returns nothing).
- The build also writes outside the repo if `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT`, `STAGE_B_DISCOVERY`, or `STAGE_B_ENTITLEMENTS` is repointed. `stage-b-render-entitlements.py` will write to whatever `--output` names, and it does not create the parent.
- Independently of the build script, the **worker process** performs a transient write-then-unlink inside the configured `repo_root`: `src/gate0/feasibility/macos_stage_b_worker.py:334-337` (`_write_then_remove(path)` = `path.write_bytes(b"stage-b-probe")` then `path.unlink()`) is invoked as `_write_then_remove(repo / ".stage_b_probe")` at `:357` and as the action of `repo_source_write`/`model_root_write`/`synthetic_root_write` in `_stage_a_filesystem_operations` (`:412-417`). The same primitive is also applied to `model_root/.stage_b_probe` (`:359`, `:413`) and `synthetic_root/.stage_b_probe` (`:361`, `:417`). These are filesystem-boundary probes whose expected outcome is a denial; if the app-sandbox boundary fails, the write to `repo_root/.stage_b_probe` succeeds. The worker also creates its own directories/files under `output_root` (`:353`, `:354`, `:362`, `:378-381`, `:591-593`, `:602`, `:711`, `:955`) and writes the worker receipt to `config["worker_receipt"]` (`:723-724`, `:992-994`). No `os.remove`, `shutil`, `rename`, or `replace` exists in the worker.
- Tests reference the untracked scratch path as a hard-coded constant: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:39-40`. `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:94` records that from the tracked tree alone the suite yields `1026 passed, 2 failed, 2 deselected` with the two failures being `FileNotFoundError` on that path. `.stage-b-build/` is described as "untracked and not gitignored" in that same audit document.
- `tests/gate0/conftest.py` creates **no** directories and writes **no** files (verified: no `mkdir`, `write_text`, `write_bytes`, or `open(...,"w")`; the single `tmp_path` use at `:327-328` builds path strings only). Its path literals such as `TARGET_SAFETY_REF = "docs/gate0/target-safety/x.json"` (`:110`) are references, not I/O.

---

## 4. Caller-supplied measurement-subject channels

Every place a caller-supplied path or argument selects what is later measured. Exact flag names and line numbers.

### 4.1 `scripts/stage-b-signed-controller.py`

| Flag | Line(s) | What it selects |
|---|---|---|
| `--app` | declared `:544`; resolved `:567` | **The signed bundle that is measured.** Hashed before and after both attempts (`sha256_path(app)`, `:575`, `:615`) and executed (`:511`). This is the single most important caller-supplied subject. |
| `--output-root` | `:545`, `:567` | The measurement scratch/evidence root (`mkdir(..., exist_ok=False)`, `:606`). |
| `--repo-root` | `:546`, `:590-595` | Bound into the run config; falls back to the template. |
| `--config-template` | `:547`, `:578-580` | Supplies missing run-config keys. |
| `--run-config` | `:548`, `:571` | The file whose raw digest becomes `run_config_identity` (`run_config_digest(run_config_path)`, `:603`). |
| `--target-safety-artifact` | `:549`, `:572-573`, `:605` | The target-safety artifact whose resolved path string is bound as `target_safety_validation_ref` onto the hostname row (`:471`). Notably the artifact **bytes are never read or validated by the controller** — only its path is passed through. |
| `--signing-metadata` | `:550`, `:582-589` | A caller-supplied claim compared for exact equality against the observed signing object (`:588-589`). |
| `--bundle-metadata` | `:551`, `:582-589` | Same, for `bundle`. |
| `--entitlements-metadata` | `:552`, `:582-589` | Same, for `entitlements`. |
| `--python-executable` | `:553`, `:590-596` | The interpreter the worker subprocess runs; `absolute_preserve_symlink` keeps venv symlinks (unlike every other path, which is `.resolve()`d). |
| `--model-root` | `:554`, `:590-595` | Stage-A-only input path bound into the run config. |
| `--synthetic-root` | `:555`, `:590-595` | Stage-A-only input path bound into the run config. |
| `--synthetic-media` | `:556`, `:590-595` | Stage-A-only media path bound into the run config. |
| `--ffmpeg` / `--ffprobe` | `:557-558`, `:590-597` | Tool paths, renamed to `ffmpeg_path`/`ffprobe_path` in the config. |
| `--deny-root` | `:559`, `:590-595` | The C16 deny-target root. |
| `--expected-weights-sha256` | `:560`, `:598` | Written verbatim into the config; no comparison is performed in this script. |
| `--run-id` | `:561`, `:577` | Identity; defaults to `f"stage-b-{int(time.time())}"`. |
| `--sentinel` | `:562`, `:568` | The script whose listener ports are captured and injected. Must be absolute (`:193-194`); passed `--duration 120.0` (`:195`). |
| `--verifier-wrapper` | `:563`, `:568` | The executable invoked with the two receipt paths (`:618`); must exist and be executable (`:569-570`). |
| `--codesign` | `:564`, `:576` | The `codesign` binary used for observation; must be absolute (`:159-160`). |

`--verifier-wrapper` and `--codesign` are caller-supplied programs that the controller executes, i.e. caller-supplied *measurement instruments*, not just subjects.

### 4.2 `scripts/verify-stage-b-sandbox.py`
| Argument | Line(s) | What it selects |
|---|---|---|
| `receipt` (positional) | `:531`; read `:543` | **The measured receipt envelope.** Its `schema_version` dispatches all semantics (`:544`). |
| `--repeat-receipt` | `:532`; used `:461-466`, `:474-481` | The second receipt for the repeatability comparison. |
| `--allow-real` | `:533`; used `:460`, `:463`, `:517` | Disables the synthetic-only scope check. |
| `--os-evidence-capture` | `:534-535`; used `:472`, `:503` | An override of the receipt-referenced OS-evidence capture. Per `_load_v2_evidence` (`:294-375`) it is accepted **only** when it resolves to the same file the receipt declares (`_same_reference`, `:330-331`); otherwise it records `OS_EVIDENCE_REFERENCE_MISMATCH` and the run exits 20 (`:431-432`). |
| `--target-safety-artifact` | `:536-537`; used `:473`, `:503` | Same override discipline for the target-safety artifact (`:355-360`, `:431-432`). |
| `--now` | `:538`; used `:473`, `:503` | The deterministic RFC 3339 instant for C15 validity. |
| `--certification-surface` | `:539-540`; used `:545-547` | `legacy` (default) vs `v3`. `v3` admits only a v3 envelope as promotable. |

### 4.3 `scripts/target-safety-validate.py`

| Flag | Line(s) | What it selects |
|---|---|---|
| `--literal` | `:256` | The target literal that is measured for token neutrality, shape, renderer closure, hosts presence, class pin (`:187-211`). |
| `--target-class` | `:257` | The class the literal is pinned to (`:196-199`). |
| `--output` | `:258` | The artifact destination. |
| `--ruleset-version` | `:259` | The ruleset; must be in `TARGET_SAFETY_RULESET` else `UNKNOWN_RULESET` (`:168-169`). |
| `--run-config` | `:260` | The file digested into `configuration_binding.run_config_digest` (`:178-182`). |
| `--entitlement-inventory` | `:261` | The signed entitlement inventory inspected for C07 (`:122-152`). |
| `--hosts-path` | `:262` (default `/etc/hosts`) | The host file measured for C06 (`:88-103`). |
| `--probe-call-site` | `:263` | The source file in which the literal must occur exactly once for C04 (`:106-119`). |
| `--receipt-schema-version` | `:264` | Bound into `configuration_binding` (`:234`). |
| `--now` | `:265` | The evaluation instant overriding `datetime.now(timezone.utc)` (`:170-171`). |

### 4.4 `scripts/stage-b-build-app.sh` (env-selected subjects)

`STAGE_B_BUILD_ROOT` (`:4`), `STAGE_B_SIGN_IDENTITY` (`:5`), `STAGE_B_DISCOVERY` (`:7`), `STAGE_B_ENTITLEMENTS` (`:8`), `STAGE_B_OUTPUT_ROOT` (`:11`, `:12`). `STAGE_B_ENTITLEMENTS` is the sharpest of these: it names the file that `stage-b-render-entitlements.py:26` **overwrites** and that `codesign --entitlements` (`:19`) then signs.

### 4.5 Test-only env channel

`STAGE_B_APP` (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:162`) and `STAGE_B_V2_RUN_CONFIG` (`:165` region) select the live node's subject. Default subject is the hard-coded `ROOT/.stage-b-build/StageBSandboxRunner.app` (`:39`).

### 4.6 Caller-supplied subject channels NOT present

There is **no** app/bundle argument on `verify-stage-b-sandbox.py` (its only positional is a receipt JSON path), and there is **no** production caller that passes an app path to it. Per `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:962` this is recorded as a Tier-1 gap ("V1's host surface (an app/bundle argument on the verifier CLI + a production caller for the v3 walk)"). That is quoted as context only; no recommendation is made here.

---

## 5. Current verifier boundaries

### 5.1 What the verifier reads

- The receipt JSON at the positional path (`verify-stage-b-sandbox.py:543`, via `_read`, `:156-161`).
- The optional repeat receipt (`:462`, `:475`).
- The receipt-declared OS-evidence capture, resolved relative to the receipt's parent directory (`_resolve_reference`, `:172-174`; `base = receipt_path.parent`, `:315`; declaration read from `network.probes.hostname_resolver_shaped.os_evidence_ref`, `:327`).
- The receipt-declared target-safety artifact, from `network.probes.hostname_resolver_shaped.target_safety_validation_ref` (`:351`).
- Optional caller overrides for those two (`:329-337`, `:354-362`), admissible only if `_same_reference` (`:272-281`).
- It executes no subprocess and reads no host state (`/etc/hosts`, `codesign`, Mach-O) at all.

### 5.2 What it derives

- **v1 path** (`verify_receipt`, `:138-153`): `validate_stage_b_receipt` then `_verify_security_evidence` (`:82-135`), which checks `signing.signature_status == "VALID"`, non-empty `signing.identity` / `signing.designated_requirement`, `bundle.app_sandbox is True`, each of the five `PROBES` rows for `boundary ∈ {APP_SANDBOX, MACOS_SANDBOX}` and `outcome ∈ {DENIED, BLOCKED}` and `transmitted_bytes == 0`, `filesystem.deny` non-string with an OS boundary and DENIED/BLOCKED outcome, `lifecycle.no_orphaned_children is True`, `lifecycle.exit_status == 0` and `termination_reason == "completed"` and `post_cleanup_alive is False`, `child_inheritance.observed is True` and `boundary == "APP_SANDBOX"`, all eight `PROHIBITED` keys `is False`, and non-empty `repeatability.app_digest` / `signature_identity` / `entitlements_digest`. Result dict keys (`:147-153`): `status` (always `HISTORICAL_V1_NON_PROMOTING`), `schema_version`, `run_id`, `synthetic_only`, `promoting` (`False`).
- **v2 path** (`verify_v2_receipt`, `:401-435`): loads and binds the evidence via `_load_v2_evidence` (`:294-375`), then either (a) on a `validate_stage_b_v2_receipt` failure, tries `_terminal_security_verdict` (`:378-398`) and returns the terminal verdict if `failure_code` is in `TERMINAL_SECURITY_FAILURE_CODES` (`:44-47` import; membership test `:396`), else raises `INVALID_RECEIPT:<exc>` (`:426`); (b) on reference-binding violations, raises `EVIDENCE_REFERENCE_BINDING_VIOLATION:...` (`:431-432`); (c) otherwise returns `derive_stage_b_v2_verdict(validated, os_evidence_captures=captures, target_safety_artifact=artifact, now=now)` merged with an `evidence` audit block (`:409-413`, `:433-435`).
- **v3 path** (`verify_v3_receipt`, `:438-454`): structural validation only; returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED` and never PASS. **The v3 predicate/verdict engine (`macos_stage_b_v3_predicates.py`, `derive_stage_b_v3_verdict`) is fully implemented but not wired into any production entry point.**
- `_wall_clock_presence_parity` (`:262-269`) is derived purely from the receipt pair and gates `compare_stage_b_v2_receipts`.

### 5.3 What it trusts

- It trusts nothing about the *signature* beyond the receipt's own recorded strings: `signature_status`, `identity`, and `designated_requirement` are checked for presence/shape, never re-derived from the bundle. There is no Mach-O read, no `codesign` re-execution, no certificate inspection, and no app-bundle argument.
- It trusts the receipt's `bundle.app_sandbox` boolean as an attestation.
- It does *not* trust the retained capture's derived stage: `_load_capture` (`:177-221`) reconstructs `OsEvidenceCapture` from raw fields and the docstring (`:178-182`) states that `select_single_candidate` recomputes `observed_stage` from the retained raw OS records. Non-string record fields are rejected as `OS_EVIDENCE_RECORD_INVALID` rather than reaching digest recomputation (`:205-213`).
- It trusts the receipt's *declared* evidence reference over any flag, by construction (`:301-313`, `:327-337`, `:351-362`).

### 5.4 Every existing v3 predicate: exact signature and return shape

`Result` is a plain module-local alias, **not** an imported type: `src/gate0/feasibility/macos_stage_b_v3_predicates.py:50` — `Result = tuple[str, str | None, str | None]`, documented in the module docstring (`:8-16`) as `(status, detail, failure_code)` with `status ∈ {SATISFIED, FAILED, NOT_OBSERVED}` (`:49` — `SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"`). There is no import line for `Result` in any file; `macos_stage_b_verdict.py` imports twelve predicates plus `prohibited_contradiction` (`:1384-1401`) but not `Result`, and its own predicate helpers annotate the tuple inline (`:1005`, `:1058`, `:1065`, `:1077`, `:1087`, `:1119`, `:1127`, `:1234`). Helpers: `_satisfied() -> Result` (`:67`), `_failed(code, detail=None) -> Result` (`:71`), `_not_observed(code, detail=None) -> Result` (`:75`), `_canonical_digest(value) -> str` (`:192`).

| Function | Line | Exact signature | Return |
|---|---|---|---|
| `predicate_worker_integrity` | `:83` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |
| `predicate_c4_lineage` | `:138-139` | `(receipt: Mapping[str, Any], *, captures: Mapping[Any, Any] \| None = None) -> Result` | 3-tuple |
| `predicate_lifecycle` | `:196` | `(receipt: Mapping[str, Any], *, attestation: Any = None) -> Result` | 3-tuple |
| `predicate_filesystem_c16` | `:251-252` | `(receipt: Mapping[str, Any], *, raw: Mapping[str, Any] \| None = None) -> Result` | 3-tuple |
| `prohibited_contradiction` | `:289` | `(receipt: Mapping[str, Any]) -> str \| None` | failure code string or `None` |
| `predicate_prohibited_actions` | `:317-318` | `(receipt: Mapping[str, Any], *, authorization: Any = None) -> Result` | 3-tuple |
| `predicate_environment` | `:376-377` | `(receipt: Mapping[str, Any], *, ruleset: Mapping[str, Any] \| None = None) -> Result` | 3-tuple |
| `predicate_stage_a` | `:424` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |
| `build_verifier_identity` | `:470` | `(source_tree: Mapping[str, Any]) -> dict[str, Any]` | identity dict |
| `predicate_source_identity` | `:496-498` | `(receipt: Mapping[str, Any], *, verifier_identity: Any = None, source_tree: Any = None) -> Result` | 3-tuple |
| `predicate_schema_version` | `:544` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |
| `predicate_required_fields` | `:550` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |
| `predicate_worker_namespace` | `:560` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |
| `predicate_repeatability` | `:581` | `(receipt: Mapping[str, Any]) -> Result` | 3-tuple |

Predicates in the verdict module (not the predicates module): `predicate_c13_v3` (`macos_stage_b_verdict.py:1515-1516`, `(receipt, *, captures=None, ruleset=None)`), `predicate_c15_v3` (`:1529-1530`, `(receipt, *, target_safety_artifact=None, run_config_digest=None, now=None)`), `predicate_c12_v3` (`:1542-1543`, `(receipt, *, captures=None, target_safety_artifact=None, run_config_digest=None, now=None)`).

Module constants in the predicates module: `APP_SANDBOX_BOUNDARIES = frozenset({"APP_SANDBOX"})` (`:51`), `DENIAL_ERRNOS_OK = frozenset({errno.EPERM, errno.EACCES})` (`:52`), `_ALL_FIVE_ROWS` (`:54-55`), `_ROW_BINDING_FIELDS = ("probe_execution_id","process_identity","attempted","connected","transmitted_bytes","denied_stage")` (`:58`), `_WORKER_BINDING_REQUIRED = ("run_id","status","asserted_stage","immutable_identity_before","immutable_identity_after","network","filesystem")` (`:62`), `ENV_OBSERVATION_SCHEMA = "stage-b-environment-observation.v1"` (`:362`), `ENV_ALLOWLIST_ID = "stage-b-env-allowlist.v1"` (`:363`), `ENV_PROHIBITED_RULE_SET_ID = "stage-b-env-prohibited.v1"` (`:364`), `VERIFIER_SOURCE_SCHEMA = "stage-b-execution-source.v1"` (`:467`).

Verdict-engine surfaces: `V3_PREDICATE_ORDER` (`macos_stage_b_verdict.py:1407-1410`) = `("schema_version","required_fields","worker_namespace","worker_integrity","source_identity","c4_lineage","lifecycle","C2_C3","C5_C6_C7","C8_C11","C16","C13","C15","C12","prohibited_actions","repeatability")` — 16 names, and it **omits `stage_a`** even though the walk evaluates a `stage_a` slot. `derive_stage_b_v3_verdict` therefore evaluates **17** slots: 6 structural (`schema_version`, `required_fields`, `worker_namespace`, `worker_integrity`, `source_identity`, `stage_a`) plus the 11 ordered members after `c4_lineage` (`:1577-1633`). Both `V3_PREDICATE_ORDER` and `TERMINAL_CODES` have zero references anywhere else in `src/`. Statuses `INVALID_RECEIPT, NEEDS_WORK, PASS = "INVALID_RECEIPT", "NEEDS_WORK", "PASS"` (`:1411`); `TERMINAL_CODES` (`:1416-1420`) = `{"CONNECTED_TRUE_SECURITY_FAILURE","TRANSMITTED_BYTES_SECURITY_FAILURE","FILESYSTEM_DENY_SUCCEEDED","PROHIBITED_ACTION_SECURITY_FAILURE","PROHIBITED_ACTION_CONTRADICTS_OBSERVED","LIFECYCLE_ALIVE_AFTER_CLEANUP","C4_BOUNDARY_NOT_APP_SANDBOX"}`; `PREDICATE_ORDER` (the v2 order, `:983-986`) = `("schema_version","required_fields","C2_C3","C5_C6_C7","C8_C11","C13","C15","C12","repeatability")`; `FAILURE_CODES` = a 25-member frozenset (`:962-975`); `TERMINAL_SECURITY_FAILURE_CODES = frozenset({CONNECTED_TRUE_SECURITY_FAILURE, TRANSMITTED_BYTES_SECURITY_FAILURE})` (`:979-981`) — the set `verify-stage-b-sandbox.py:396` tests against; `REQUIRED_REPEATABILITY_FIELDS = ("app_digest","signature_identity","entitlements_digest")` (`:1257-1259`); `AppleEntitlementModelPremise` `@dataclass(frozen=True)` (`:94-108`, fields `authority`, `citation`, `documented_boolean_toggle_fields`, `documented_exception_keys`, `boolean_semantics`) and `APPLE_ENTITLEMENT_MODEL_PREMISE` (`:111-127`).

Return shape of `derive_stage_b_v3_verdict` (`:1558-1637`). Five branches, with **not identical key sets**:

| Branch | Line | Top-level keys |
|---|---|---|
| terminal security failure (`_terminal`, `:1423-1429`) | `:1572-1574` | `status`, `verdict`, `failure_code`, `terminal_security_failure`, `promoting`, `failing_predicate` (`"terminal_sweep"`), `predicates` (`{}`), `derived` (`{}`) |
| `stage_a` structural failure | `:1596-1599` | `status`, `verdict`, `promoting`, `failure_code`, `failing_predicate` (`"stage_a"`), `terminal_security_failure`, `predicates`, `derived` (`{}`) |
| other structural failure → `INVALID_RECEIPT` | `:1601-1603` | `status`, `verdict` (`None`), `promoting`, `failure_code`, `failing_predicate`, `predicates`, `derived` — **no `terminal_security_failure` key** |
| ordered-band failure | `:1630-1633` | `status`, `verdict`, `promoting`, `failure_code`, `failing_predicate`, `terminal_security_failure`, `predicates`, `derived` |
| PASS | `:1634-1637` | same 8 keys; `failure_code=None`, `failing_predicate=None` |

`predicates` is `_statuses(table)` (`:1457-1458`) → `{name: {"status": value[0], "detail": value[1]}}` — the third tuple element (failure code) is dropped. `derived` is `_derive_v3(table, receipt, verifier_identity)` (`:1461-1473`): always `stage_fidelity` and `c12_pass_eligible`, plus `verification_source_identity` / `execution_source_identity_digest` only when `verifier_identity` is a Mapping.

Return shape of `derive_stage_b_v2_verdict` (`macos_stage_b_verdict.py:1278-1284`): signature `(receipt: Any, *, os_evidence_captures: Mapping[str, Any] | None = None, target_safety_artifact: Any = None, now: str | None = None) -> dict[str, Any]`. Exactly six top-level keys (`:1364-1371`): `schema_version` (= `STAGE_B_SCHEMA_VERSION_V2`), `verdict` (`"PASS"` iff `failing_predicate is None`), `failing_predicate`, `failure_code`, `derived`, `predicates`. `derived` sub-keys (`:1351-1363`): `observed_stage`, `denied_stage`, `stage_fidelity` (`"OK"`/`"VIOLATION"`), `network_authorization_closure`, `target_safety_state`, `c12_pass_eligible`, `provider_identity_specific_transport_observed`, `provider_identity_claim`, `rows` (= `_derive_rows(receipt)`, `:1273-1275`). Other cited helpers: `derive_c12_eligibility(receipt, *, captures, target_safety_state) -> dict` (`:820-825`, keys `c12_pass_eligible`, `observed_stage`, `denied_stage`, `failure_code`), `derive_network_authorization_closure(receipt, *, captures=None) -> str` (`:162`, returns only `SATISFIED`/`NOT_OBSERVED`/`FAILED`), `derive_row_boundary_outcome(row) -> dict[str, str]` (`:134`, returns exactly `{"boundary","outcome"}` derived from `connected`/`transmitted_bytes`/`os_permission_denied` and never from producer-authored `boundary`/`outcome`).

---

### 5.5 Per-predicate failure/status code vocabulary (`macos_stage_b_v3_predicates.py`)

Code is `Result[2]`; `None ⇔ SATISFIED`.

- `predicate_worker_integrity` (`:83-131`) — `MISSING_REQUIRED_FIELDS` (`:91`, `:96`), `INVALID_WORKER_SCHEMA_VERSION` (`:93`), `WORKER_RUN_ID_MISMATCH` (`:98`), `WORKER_RECEIPT_NOT_SUCCEEDED` (`:100`), `WORKER_IMMUTABLE_IDENTITY_CHANGED` (`:102`), `NETWORK_ROW_BINDING_MISMATCH:network` (`:109`), `ASSERTED_STAGE_BINDING_MISMATCH` (`:118`), `NETWORK_ROW_BINDING_MISMATCH:<name>` (`:123`, `:126`), `FILESYSTEM_WORKER_BINDING_MISMATCH` (`:130`). Never `NOT_OBSERVED`.
- `predicate_c4_lineage` (`:138-186`) — `C4_PRIMITIVE_MISSING:worker_receipt` (`:150`), `C4_PRIMITIVE_MISSING:child_inheritance` (`:153`), `C4_PRIMITIVE_MISSING:<field>` (`:156`), `C4_LINEAGE_MISMATCH` (`:162`, `:169`, `:171`, `:173`), `C4_CONTRADICTS_ENTITLEMENT_INHERIT` (`:177`), `C4_BOUNDARY_EVIDENCE_ABSENT` (`:183`), `C4_BOUNDARY_NOT_APP_SANDBOX` (`:185`).
- `predicate_lifecycle` (`:196-244`) — `LIFECYCLE_EVIDENCE_MISSING` (`:207`, `:210`, `:213`), `LIFECYCLE_EXIT_STATUS_NONZERO` (`:216`), `LIFECYCLE_TERMINATION_NOT_COMPLETED` (`:218`), `LIFECYCLE_ALIVE_AFTER_CLEANUP` (`:221`), `ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED` (`:224`, `:226`), `ORPHAN_CENSUS_METHOD_MISSING` (`:229`), `LIFECYCLE_PROCESS_IDENTITY_MISMATCH` (`:235`, `:238`), `LIFECYCLE_ATTESTATION_UNBOUND` (`:241`, `:243`).
- `predicate_filesystem_c16` (`:251-281`) — `FILESYSTEM_NOT_TYPED_PRIMITIVES` (`:261`), `FILESYSTEM_DENY_OPERATION_MISSING` (`:265`), `FILESYSTEM_DENY_SUCCEEDED` (`:267`), `FILESYSTEM_DENIAL_CLASS_MISMATCH` (`:270`), `FILESYSTEM_RAW_EVIDENCE_MISSING` (`:274`, `:277`), `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH` (`:281`).
- `prohibited_contradiction` (`:289-314`) → `PROHIBITED_ACTION_CONTRADICTS_OBSERVED` (`:301`, `:305`, `:309`, `:313`) or `None` (`:314`).
- `predicate_prohibited_actions` (`:317-355`) — `PROHIBITED_ACTION_NOT_CLOSED:prohibited_actions` (`:328`), `PROHIBITED_ACTION_NOT_CLOSED:<key>` (`:331`), `PROHIBITED_ACTION_SECURITY_FAILURE` (`:334`), `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED` (`:337`, `:341`, `:345`, `:348`, `:352`), `PROHIBITED_ACTION_CONTRADICTS_OBSERVED` (`:355`).
- `predicate_environment` (`:376-416`) — `ENVIRONMENT_EVIDENCE_NOT_OBSERVED` (`:387`, `:394`, `:396`, `:416`), `PRODUCER_ENVIRONMENT_SANITATION_STATE` (`:390`), `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:<key>` (`:402`), `C5_C6_C7_ENVIRONMENT_SCAN_SCOPE_MISMATCH` (`:406`), `C5_C6_C7_ENVIRONMENT_RUN_ID_MISMATCH` (`:408`), `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:allowlist_id` (`:410`), `...:prohibited_rule_set_id` (`:413`).
- `predicate_stage_a` (`:424-461`) — `STAGE_A_EXECUTION_STATE_INVALID` (`:435`, `:439`, `:444`, `:446`, `:454`, `:461`), `STAGE_A_FABRICATED_OBSERVATION:<key>` (`:449`), `STAGE_A_CURRENT_RUN_LINKAGE_MISSING` (`:456`, `:458`).
- `predicate_source_identity` (`:496-536`) — `EXECUTION_SOURCE_IDENTITY_MISMATCH` (`:510`, `:512`, `:517`, `:519`, `:521`, `:523`, `:529`), `VERIFIER_SOURCE_IDENTITY_UNAVAILABLE` (`:515`), `EXECUTION_SOURCE_DIRTY` (`:532`), `EXECUTION_SOURCE_UNEXPECTED_MODULE:<name>` (`:534`), `EXECUTION_SOURCE_STALE_BYTECODE` (`:536`).
- `predicate_schema_version` (`:544-547`) — `INVALID_SCHEMA_VERSION` (`:546`).
- `predicate_required_fields` (`:550-557`) — `MISSING_REQUIRED_FIELDS` (`:553`), `WORKER_REQUIRED_FIELD_MISSING:<field>` (`:556`).
- `predicate_worker_namespace` (`:560-566`) — `INVALID_WORKER_SCHEMA_VERSION` (`:563`, `:565`).
- `predicate_repeatability` (`:581-593`) — the only predicate that emits `NOT_OBSERVED`: `REPEATABILITY_EVIDENCE_NOT_OBSERVED` (`:589`, `:592`).

The predicates module performs **no** subprocess, `git`, `codesign`, or file write, and neither does `macos_stage_b_verdict.py` (`NOT_OBSERVED` for all four in both files). The only path-like values in the predicates module are the imported `PROTECTED_PATH_PREFIXES` (defined `macos_stage_b_v3_schema.py:85` = `("/Volumes/", "/protected/", "/archive/")`), consumed at `:306-309` as a pure string-prefix test on `receipt["run_config"]["configured_paths"]` with no filesystem access.

---

## 6. Current receipt/result artifact shapes

### 6.1 Schema-version discriminators (exact literals)

`src/gate0/feasibility/macos_stage_b_contract.py`:

- `STAGE_B_SCHEMA_VERSION_V1 = "stage-b-app-sandbox.v1"` (`:25`)
- `STAGE_B_SCHEMA_VERSION_V2 = "stage-b-app-sandbox.v2"` (`:26`)
- `WORKER_SCHEMA_VERSION_V1 = "stage-b-worker.v1"` (`:27`)
- `WORKER_SCHEMA_VERSION_V2 = "stage-b-worker.v2"` (`:28`)
- `STAGE_B_SCHEMA_VERSION_V3 = "stage-b-app-sandbox.v3"` (`:31`)
- `WORKER_SCHEMA_VERSION_V3 = "stage-b-worker.v3"` (`:32`)
- `STAGE_B_BACKEND_ID = "macos_app_sandbox_v1"` (`:33`)
- `CERTIFIED_STAGE_A_CANDIDATE_SHA = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"` (`:34`)

Also `src/gate0/feasibility/macos_stage_b_v3_schema.py:19` `CURRENT_CERTIFICATION_VERSION = "stage-b-app-sandbox.v3"`; `:20-22` `HISTORICAL_V1_NON_PROMOTING`, `HISTORICAL_V2_NON_PROMOTING`, `INVALID_VERSION`; `macos_stage_b_os_evidence.py` exports `OS_EVIDENCE_SCHEMA` (imported by the controller at `stage-b-signed-controller.py:55`); `macos_stage_b_source_identity.py:45` `SOURCE_SCHEMA_V1 = "stage-b-execution-source.v1"`; `macos_stage_b_worker.py:735` `CENSUS_OBSERVATION_SCHEMA = "stage-b-descendant-census.v1"`; `macos_stage_b_v3_predicates.py:362` `ENV_OBSERVATION_SCHEMA = "stage-b-environment-observation.v1"`; `stage-b-signed-controller.py:636` `RUN_EVIDENCE_SCHEMA = "stage-b-run-evidence.v1"`; `macos_stage_b_target_safety.py:36` `TARGET_SAFETY_ARTIFACT_SCHEMA = "gate0.target-safety-validation-attempt.v1"` and `:37` `TARGET_SAFETY_ARTIFACT_ROLE = "VALIDATION_ATTEMPT"`.

### 6.2 v1 receipt required top-level keys

`REQUIRED_FIELDS` (`macos_stage_b_contract.py:36-41`), 18 keys: `schema_version`, `status`, `backend_id`, `run_id`, `certified_stage_a_candidate_sha`, `bundle`, `signing`, `entitlements`, `runtime_identity`, `model`, `ffmpeg`, `filesystem`, `network`, `child_inheritance`, `lifecycle`, `repeatability`, `prohibited_actions`.

### 6.3 v2 receipt required top-level keys

`REQUIRED_FIELDS_V2 = REQUIRED_FIELDS | frozenset({"worker_receipt"})` (`:42`) = 18 keys. Plus `scope` is required by the validator (`:325-328`, `SCOPE_MISSING` / `INVALID_SCOPE`) with closed value set `V2_SCOPE_VALUES = frozenset({"SYNTHETIC_ONLY"})` (`:52`). The declarative schema `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` (`$id` `stage-b-app-sandbox-receipt.v2`, `additionalProperties: true`) lists exactly 19 required keys — the 18 plus `scope`.

Declared object closure: `V2_NETWORK_FIELDS = frozenset({"probes"})` (`:58`), `V2_PROBES_FIELDS = frozenset(_DENIAL_KEYS_V2)` (`:59`) where `_DENIAL_KEYS_V2 = ("remote_tcp","loopback_tcp","dns_udp","proxy_shaped","hostname_resolver_shaped")` (`:47-48`), `V2_ENTITLEMENT_FIELDS = frozenset({"app_sandbox","network_client","network_server","inherit","inventory_complete","temporary_exceptions"})` (`:60-63`). `HOSTNAME_PROBE_KEY_V2 = "hostname_resolver_shaped"` (`:46`), `HOSTNAME_SEMANTIC_ROLE_V2 = "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH"` (`:53`), `STAGE_VOCABULARY = frozenset({"RESOLVER_SUPPORT","TRANSPORT","NOT_OBSERVED"})` (`:50`), `C12_SATISFYING_STAGES = frozenset({"RESOLVER_SUPPORT"})` (`:51`), `V2_OBJECT_SECTIONS` (`:292-295`).

Per-row fields: `V2_REQUIRED_GENERIC_ROW_FIELDS` (`:69-72`), `V2_REQUIRED_HOSTNAME_ROW_FIELDS` (`:73-76`), `V2_GENERIC_ROW_FIELDS` (`:87-90`), `V2_HOSTNAME_ROW_FIELDS` (`:91-94`). `V2_FORBIDDEN_DERIVED_FIELDS` (`:95-101`) is a 15-member frozenset: `boundary`, `outcome`, `observed_stage`, `os_denial_class`, `stage_fidelity`, `attribution_candidate_count`, `destination_identity`, `name_attribution`, `network_authorization_closure`, `target_safety_state`, `c12_pass_eligible`, `provider_identity_specific_transport_observed`, `provider_identity_claim`, `verdict`.

### 6.4 v3 receipt required top-level keys

`schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` (`$id` `stage-b-app-sandbox-receipt.v3`, `additionalProperties` key absent from the top level) requires 9 keys: `schema_version`, `run_id`, `status`, `execution_mode`, `worker_receipt`, `prohibited_actions`, `network`, `filesystem`, `lifecycle`. `validate_stage_b_v3_receipt` (`macos_stage_b_contract.py:566-588`) enforces: schema string equality (`:570-571`), top-level derived-field ban (`:572`), `worker_receipt` mapping and `WORKER_SCHEMA_VERSION_V3` (`:573-575`), all of `V3_WORKER_REQUIRED_FIELDS` present (`:576-578`), `execution_mode ∈ EXECUTION_MODES` (`:579-580`), `asserted_stage ∈ ASSERTED_STAGE_VOCABULARY` (`:581-582`), `_validate_v3_c4` (`:583`), `_validate_v3_environment` (`:584`), `_validate_v3_filesystem` (`:585`), `_validate_v3_prohibited` (`:586`), `_validate_v3_stage_a` (`:587`). It returns `dict(receipt)` (`:588`) — the raw mapping, not a deep copy.

- v3 derived-field bans: `V3_FORBIDDEN_DERIVED_FIELDS` (`:483-486`, 11 members: `environment_sanitation_state`, `c4_state`, `boundary`, `outcome`, `closure_state`, `prohibited_actions_closure`, `observed_stage`, `stage_fidelity`, `verdict`, `c12_pass_eligible`, `target_safety_state`), `V3_FORBIDDEN_C4_FIELDS = frozenset({"observed","boundary","evidence"})` (`:487`), `V3_FORBIDDEN_FILESYSTEM_FIELDS = frozenset({"outcome","closure_state"})` (`:489`).


### 6.5 The v2 receipt the controller actually authors

`build_v2_receipt` (`stage-b-signed-controller.py:439-492`) calls `assemble_stage_b_v2_receipt` (`src/gate0/feasibility/macos_stage_b_receipt.py:101`) with keyword arguments `run_id`, `scope=RECEIPT_SCOPE` (`"SYNTHETIC_ONLY"`), `worker_receipt`, `runner_attestation`, `signing`, `bundle`, `entitlements`, `prohibited_actions` (the eight-key all-`False` mapping at `:476-478`), and `repeatability` (`:479-485`) = `{"app_digest": sha256_path(app), "signature_identity": signing["identity"], "entitlements_digest": digest_bytes(canonical_bytes(entitlements)), "run_config_digest": run_config_identity, "run_config_projection_digest": run_config_projection_digest(config)}`; then assigns two fields outside the assembler signature — `receipt["run_config_digest"] = run_config_identity` (`:490`) and `receipt["environment_sanitation_state"] = ENVIRONMENT_SANITATION_SATISFIED` (`:491`) — and returns `validate_stage_b_v2_receipt(receipt)` (`:492`). Before assembly it binds `row["os_evidence_ref"] = HOSTNAME_EVIDENCE_REF` and `row["target_safety_validation_ref"] = target_safety_ref` onto the worker's hostname row (`:470-471`).

`src/gate0/feasibility/macos_stage_b_receipt.py` exposes `REQUIRED_EVIDENCE` (`:26`), `assemble_stage_b_receipt` (`:33`), `assemble_stage_b_v2_receipt` (`:101`), `assemble_stage_b_v3_receipt` (`:202`, signature `(*, worker_receipt, runner_attestation, ...)`).

### 6.6 The `run-evidence.json` package (defined but unwired)

`write_run_evidence` (`:639-684`) writes `<directory>/<run_id>/run-evidence.json` with exactly these top-level keys (`:662-681`): `schema_version` (`"stage-b-run-evidence.v1"`), `run_id`, `execution_mode`, `target_literal`, `receipt_schema_version` (`STAGE_B_SCHEMA_VERSION_V3`), `worker_schema_version` (`WORKER_SCHEMA_VERSION_V3`), `ruleset_version` (default `1`), `entitlement_inventory_digest`, `run_config_digest`, `app_digest`, `execution_source_identity_digest`, `historical_stage_a_candidate_sha` (`CERTIFIED_STAGE_A_CANDIDATE_SHA`), `target_safety_artifact`, `target_safety_artifact_digest`, `lifecycle_runtime_feasibility` (literal `"NOT_OBSERVED"`), `live_v3_probe_executed` (literal `False`). Its `run_config_digest` is `"sha256:" + hashlib.sha256(canonical_bytes(dict(run_config))).hexdigest()` (`:671`) — a *canonical-JSON* digest, whereas the receipt/C15 `run_config_digest` is a *raw-file* digest (`run_config_digest(path) = sha256_path(path)`, `:240-242`). One field name, two algorithms. No file named `run-evidence.json` exists in the repository, and no predicate consumes it.

### 6.7 The target-safety artifact

Generated shape (`stage-b-target-validate.py:224-249`) and the tracked instance `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json` (top-level keys: `artifact_digest`, `artifact_role`, `checks`, `configuration_binding`, `host_state_binding`, `ruleset_version`, `schema_version`, `target_class`, `target_literal`, `validity`; `schema_version = "gate0.target-safety-validation-attempt.v1"`; `artifact_role = "VALIDATION_ATTEMPT"`; the eight checks in order `C01_token_neutrality`, `C02_literal_shape`, `C03_class_pin`, `C04_probe_call_site`, `C05_renderer_closure`, `C06_hosts_absence`, `C07_entitlement_inventory`, `C08_provenance` with statuses `PASS, PASS, PASS, NOT_OBSERVED, PASS, PASS, NOT_OBSERVED, PASS`). `docs/gate0/target-safety/` is tracked (`git ls-files docs/gate0/target-safety/` returns both the `-validation-attempt.json` and a `-validation.json` file).

### 6.8 Git operations performed today

Complete list of `git` invocations in `src/` and `scripts/` (production code):

1. `src/gate0/feasibility/macos_stage_b_source_identity.py:135-139` — `_git(root, *args)`: `subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, check=False)`, returns `completed.stdout`. Docstring `:136` "Read-only git query. Never mutates the repository."
2. `src/gate0/feasibility/macos_stage_b_source_identity.py:142-143` — `_git_rev(root)`: `_git(root, "rev-parse", "HEAD").strip() or "NOT_OBSERVED"`.
3. `src/gate0/feasibility/macos_stage_b_source_identity.py:146-152` — `_git_dirty(root, modules)`: `_git(root, "status", "--porcelain", "--", *paths)` where `paths` is the sorted set of scoped module `path` values.
4. `scripts/verify-gate0.py:93` — `subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=False).stdout.splitlines()`.
5. `scripts/bootstrap-references.py:44` — `run(["git", "-C", str(path), *args])`; `:111` `git clone --no-checkout --depth 1 --no-tags --single-branch`; `:120` `git -C <temporary> sparse-checkout set --no-cone --stdin`.
6. `scripts/verify-workspace.sh` — `git rev-parse --is-inside-work-tree` (`:64`), `git branch --show-current` (`:70`), `git remote get-url origin` (`:72`), `git check-ignore` (`:159`, `:208`), `git ls-files` (`:165`, `:221`), `git grep --cached` (`:228`), `git ls-remote --exit-code --heads origin main` (`:266`).
7. Test-only: `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py:61` — `subprocess.run(("git", *args), cwd=ROOT, text=True, capture_output=True)`.

There is **no** helper that resolves commits to trees, resolves blobs, reads `git cat-file`, hashes Git objects, or computes tree/blob SHAs. The only Git-object identities available today are the `HEAD` commit SHA string (`_git_rev`) and a dirty/clean boolean (`_git_dirty`). See §8.

---

## 7. Current test seams

### 7.1 `tests/gate0/conftest.py` (1008 lines)

Module-level: `SIGNED_APP_MARKER = "requires_signed_app"` (`:983`). Module-level helper functions (non-fixture) include `canonical_digest(value) -> str` (`:163`), `make_attestation() -> dict` (`:167`), `raw_evidence_bytes(payload) -> bytes` (`:183`), `_authorization_evidence(key: str) -> bytes` (`:201`), `_as_raw_records(records) -> tuple[RawOsRecord, ...]` (`:392`), `capture_digests(records) -> tuple[str, str]` (`:404`), `seal_capture(capture: dict) -> dict` (`:413`), `make_generic_row(key: str) -> dict` (`:429`), `make_hostname_row(**overrides) -> dict` (`:442`), `make_probes(**hostname_overrides) -> dict` (`:463`), `make_v2_receipt(*, hostname_overrides: dict | None = None, **receipt_overrides) -> dict` (`:469`), `make_raw_record(...)` (`:499`), `make_capture(*, query_status="COMPLETE", loss_reported=False, ...)` (`:512`), `make_declared_stage_capture(*, observed_stage="RESOLVER_SUPPORT", ...)` (`:541`), `make_os_capture(*, query_status="COMPLETE", loss_reported=False, ...)` (`:549`), `_target_safety_binding(config_digest, schema_version) -> dict` (`:569`), `make_target_safety_artifact(*, label=LITERAL, ...)` (`:589`), `make_c12_stage_receipt(*, record_stage, asserted_stage, ...)` (`:617`), `make_stage_capture(record_stage: str) -> dict` (`:632`), `_argv_with_pinned_now(argv)` (`:898-905`).

What the principal builders construct:

- `make_generic_row(key)` (`:429`) — one v2 generic probe row with the producer-authored primitive fields.
- `make_hostname_row(**overrides)` (`:442`) — the `hostname_resolver_shaped` row, including `semantic_role`, `intent_label`, `process_identity`, `attribution_window`, `os_evidence_ref`, `denied_stage`, `target_safety_validation_ref`.
- `make_probes(**hostname_overrides)` (`:463`) — the full five-row `probes` mapping.
- `make_v2_receipt(...)` (`:469`) — a complete v2 envelope with `overrides` applied, i.e. the standard PASS-candidate builder.
- `make_raw_record(...)` (`:499`) / `make_capture(...)` (`:512`) — retained OS `RawOsRecord` / `OsEvidenceCapture` fixtures; `make_declared_stage_capture` (`:541`) produces a capture whose **declared** stage can be made to disagree with the retained records (the falsifier seam), and `make_os_capture` (`:549`) the admissible counterpart.
- `make_target_safety_artifact(...)` (`:589`) — a target-safety artifact, built on `_target_safety_binding(config_digest, schema_version)` (`:569`).
- `make_c12_stage_receipt(*, record_stage, asserted_stage, ...)` (`:617`) / `make_stage_capture(record_stage)` (`:632`) — the record-stage vs asserted-stage divergence seam for C12/C13.
- `make_v3_receipt` (`:771`) — the complete v3 envelope builder used by the v3 predicate and verdict tests.

pytest fixtures (name, line, scope/params, purpose):

| Fixture | Line | Params | Builds / purpose |
|---|---|---|---|
| `raw_denial` | `:190-191` | — | raw denial record bytes |
| `authorization` | `:217-218` | — | v3 prohibited-action authorization mapping (uses `_authorization_evidence`, `:201`) |
| `env_rules` | `:226-227` | — | the environment allowlist/prohibited ruleset input for `predicate_environment` |
| `source_tree` | `:238-239` | — | the verifier's own source tree for `predicate_source_identity` |
| `verifier_identity` | `:248-249` | — | verifier identity derived from `source_tree` |
| `io_spy` | `:268-269` | **`monkeypatch`** | a spy fixture — the monkeypatch-based seam in conftest |
| `full_v3_evidence` | `:293-294` | `os_records, raw_denial, authorization, ...` | the complete kwarg bundle passed to `derive_stage_b_v3_verdict` by v3 tests |
| `v3_worker_receipt` | `:310-311` | `make_v3_receipt` | v3 worker subreceipt |
| `runner_attestation` | `:315-316` | `attestation` | attestation input for `predicate_lifecycle` |
| `v3_run_config` | `:326-327` | **`tmp_path`** | a 14-key dict (`:328-336`) under `tmp_path/"v3run"`: `run_id`, `execution_mode` (`"STAGE_B_NETWORK_EVIDENCE_ONLY"`), `asserted_stage` (`"RESOLVER_SUPPORT"`), `repo_root`, `python_executable` (`sys.executable`), `output_root`, `deny_root`, `worker_receipt`, `runner_attestation`, `loopback_port` (1), `proxy_port` (2), `target_literal` (`"stage-b-synthetic-resolver-probe.invalid"`), `execution_source_identity_digest` (`"sha256:"+"c"*64`) |
| `vary_run_variant` | `:344-345` | — | returns a closure that perturbs **only** the run-variant surface (`worker_pid`, `probe_parent_pid`, `probe_child_pid` 700/700/800; `lifecycle.child_pid` 700; each probe row's `process_identity` 800; `loopback_port` 45999; `proxy_port` 46000) |
| `vary_env_variant` | `:368-369` | — | returns a closure that perturbs only `environment.values["XDG_CACHE_HOME"]` to `"/repo/run-2/cache"` |
| `v2_receipt_builder` | `:651-652` | — | exposes `make_v2_receipt` |
| `v2_generic_row` | `:657-658` | — | one generic row |
| `v2_hostname_row` | `:662-663` | — | one hostname row |
| `v2_raw_record` | `:667-668` | — | one raw record |
| `v2_capture` | `:672-673` | — | one capture |
| `v2_declared_stage_capture` | `:678-679` | — | declared-stage capture |
| `v2_os_capture` | `:683-684` | — | admissible capture |
| `v2_pass_candidate` | `:688-689` | — | the PASS-candidate v2 envelope |
| `v2_c15_not_observed` | `:703-704` | — | C15 NOT_OBSERVED case |
| `v2_c13_not_observed` | `:715-716` | — | C13 NOT_OBSERVED case |
| `v2_c12_stage_case` | `:726-727` | — | C12 stage-divergence case |
| `v2_stage_capture` | `:732-733` | — | stage capture |
| `target_safety_artifact` | `:738-739` | — | a complete target-safety artifact |
| `v2_evidence` | `:751-752` | `v2_capture, target_safety_artifact` | the v2 verifier evidence bundle |
| `make_v3_receipt` | `:770-771` | — | v3 envelope builder (fixture returning a builder) |
| `_deterministic_historical_time` | `:915-916` | **`monkeypatch`**, `autouse=True` | wraps `subprocess.run` so any `verify-stage-b-sandbox.py` invocation that did not already pass `--now` gets `--now PINNED_HISTORICAL_NOW` appended (`_argv_with_pinned_now`, `:898-905`) |
| `wall_clock_subprocess_run` | `:927-928` | — | returns the **real** `subprocess.run` (`REAL_SUBPROCESS_RUN`) so an expired-artifact test can bypass the deterministic-time seam |
| `os_records` | `:945-946` | — | one retained evidence set keyed two ways (child PID for C4, hostname probe key for C12/C13) |
| `attestation` | `:963-964` | — | returns `make_attestation()` |

Monkeypatch seams used in conftest: `_deterministic_historical_time` (`:915-916`, `monkeypatch.setattr(subprocess, "run", pinned_run)` at `:924`), `io_spy` (`:268-269`). There is no `monkeypatch.setenv` in conftest.

### 7.2 Monkeypatch seams in the Stage-B test suite

`monkeypatch.setattr(controller, "inspect_signature", lambda app, codesign=None: (...))` at `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:528` (docstring at `:512`: "The app launch, codesign observation and sentinel are replaced"). That file carries six `monkeypatch.setattr` sites (three on `controller.capture_os_denials`, plus `controller.inspect_signature`, `controller.launch_sentinel`, `controller._run`). Repo-wide there are 75 `monkeypatch.setattr` occurrences in `tests/gate0`, concentrated in `unit/test_macos_stage_b_worker.py` (44), `unit/test_macos_stage_b_v3_worker.py` (12+), `unit/test_runtime_profile.py` (8), `unit/test_ffmpeg_native.py`, `unit/test_launcher_attestation.py`, `unit/test_stage_b_ffprobe_denial.py` (2), `integration/test_inventory_policy.py` (1), `integration/test_macos_stage_b_v2_sandbox.py` (6), and `conftest.py` (3). `unit/test_macos_stage_b_v3_worker.py:114-118` traps the whole network/subprocess surface by patching `gate0.feasibility.macos_stage_b_network._tcp`, `..._dns_udp`, `subprocess.Popen`, `socket.create_connection`, and `socket.getaddrinfo`.

There are exactly **two** `monkeypatch.setenv` sites in `tests/gate0`: `unit/test_macos_stage_b_network.py:110` (`HTTP_PROXY`) and `unit/test_macos_stage_b_worker.py:190` (`OPENAI_API_KEY`) — both used to prove the deny-list detection fires. No `monkeypatch.delenv`, `chdir`, `syspath_prepend`, `setitem`, or `context` call exists.

There are **zero** `pytest.mark.skipif`, `pytest.mark.skip`, `pytest.mark.xfail`, and `pytest.importorskip` hits in `tests/gate0`. The only runtime skip call in the tree is `tests/gate0/integration/test_ffmpeg_native_pts.py:17` (`pytest.skip("native ffmpeg/ffprobe unavailable")`, guarded by `shutil.which` checks at `:14-16`). No `-m "not ..."`, no `--deselect`, no `-k`, and no `addopts` appears anywhere in the tracked tree; there is no `pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini`, `Makefile`, or `.github/workflows`, so deselection is exclusively the `conftest.py` hook above.

`conftest.py` seams in full: `monkeypatch.setattr(builtins, "open", ...)` (`:284`), `monkeypatch.setattr(socket, "socket", ...)` (`:285`) — both inside the `io_spy` fixture (`:269`) and its `IoSpy` recorder class (`:262`); and `monkeypatch.setattr(subprocess, "run", pinned_run)` (`:923`) inside the autouse `_deterministic_historical_time` fixture (`:916`). `REAL_SUBPROCESS_RUN = subprocess.run` is captured at import (`:895`) so `wall_clock_subprocess_run` (`:928`) can bypass the seam. There is no `sys.path` manipulation in `conftest.py` (the docstring at `:6` is prose only) and no environment-variable manipulation.

The canonical Stage-B test command recorded in the repository is `PYTHONPATH=src <user-home>/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v2_sandbox.py -q` with the recorded result `13 passed, 2 deselected` (`docs/gate0/macos-stage-b-c2-v2-receipt.md:327-331`); the whole-suite companion is at `:355-359` with `782 passed, 2 deselected`. The two live nodes are `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:641` and `:662` (both `@pytest.mark.requires_signed_app`). Neither `README.md` nor `AGENTS.md` documents any pytest invocation (`grep pytest` → zero hits in both).

### 7.3 Test tree

`tests/gate0/` contains exactly three subdirectories plus one file: `conftest.py` (1008 lines), `fixtures/` (38 files, 413 lines), `integration/` (15 Python test files, 2041 lines), `media/` (4 files, 125 lines), `unit/` (54 files, 7982 lines). Fixture areas relevant to Stage-B: `fixtures/stage-b-v2/v1_receipt.json` (83 lines), `fixtures/stage-b-v2/v2_pass_candidate.json` (109 lines), and nine `fixtures/os-evidence/*.ndjson` files (`empty_window` 0 lines, `five_probe_coalesced_same_ms` 5, `forged_non_kernel_sender` 2, `loss_reported` 1, `pid_substring_collision` 2, `private_redacted` 2, `resolver_mdns` 1, `transport_443` 1, `unparseable_target` 3). Stage-B test files include `tests/gate0/unit/test_stage_b_build_script.py` (11 lines), `test_stage_b_entitlements.py` (21), `test_stage_b_entitlement_runtime_root.py` (48), `test_stage_b_ffprobe_denial.py` (15), `test_stage_b_historical_time_replay.py` (93), `test_stage_b_protected_symbols.py` (52), `test_stage_b_v3_execution_mode_contract.py` (35), `test_macos_stage_b_contract.py` (41), `test_macos_stage_b_network.py` (114), `test_macos_stage_b_receipt.py` (50), `test_macos_stage_b_worker.py` (348), `test_macos_stage_b_v2_*` (14 files), `test_macos_stage_b_v3_*` (including `test_macos_stage_b_v3_falsifiers.py` 262, `test_macos_stage_b_v3_verdict.py` 158, `test_macos_stage_b_v3_worker.py` 390, and the six `test_macos_stage_b_v3_predicate_*.py` files), and `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (687), `test_macos_stage_b_v3_sandbox.py` (99), `test_macos_stage_b_v3_dispatch.py` (54), `test_macos_stage_b_v2_cross_version.py` (239), `test_macos_stage_b_repeatability.py` (43), `test_macos_stage_b_sandbox.py` (106), `test_stage_b_v1_evidence_freeze.py` (79).

---

## 8. Existing git/object plumbing

**Complete inventory of Git helpers.** There is no Git object database plumbing in this repository.

| Helper | File:line | Signature | Exact argv / behaviour |
|---|---|---|---|
| `_git` | `src/gate0/feasibility/macos_stage_b_source_identity.py:135` | `_git(root: Path, *args: str) -> str` | `subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, check=False)`; returns `completed.stdout`. Docstring: "Read-only git query. Never mutates the repository." |
| `_git_rev` | same file `:142` | `_git_rev(root: Path) -> str` | `_git(root, "rev-parse", "HEAD").strip() or "NOT_OBSERVED"` |
| `_git_dirty` | same file `:146` | `_git_dirty(root: Path, modules: list[Mapping[str, str]]) -> bool` | `_git(root, "status", "--porcelain", "--", *paths)`; returns `bool(out.strip())`; `paths = sorted({entry["path"] for entry in modules})`, short-circuits `False` on an empty path set |
| `run` | `scripts/bootstrap-references.py:30` | `run(args: list[str], *, cwd: Path \| None = None, input_text: str \| None = None) -> subprocess.CompletedProcess[str]` | generic subprocess runner |
| `git` | `scripts/bootstrap-references.py:43` | `git(path: Path, *args: str) -> subprocess.CompletedProcess[str]` | `run(["git", "-C", str(path), *args])` |

Also present but not a helper: `scripts/verify-gate0.py:93` inline `git -C <root> ls-files`; `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py:61` inline `subprocess.run(("git", *args), cwd=ROOT, ...)`.

**Absent (searched for and not found):** any `git cat-file`, `git rev-parse <rev>:<path>`, `git ls-tree`, `git hash-object`, `git write-tree`, `git commit-tree`, `git rev-list`, `git log`, `git show`, or any object-SHA computation. `grep -rn '"git"\|git -C' --include=*.py --include=*.sh src scripts tests` returns only the rows above. Consequently the only Git-derived identity available to the current code is the `HEAD` commit SHA string and a scoped dirty/clean boolean. There is no commit-to-tree or blob resolution and no in-process object hashing.

Consumers of the identity: `compute_source_identity(*, mode: str, repo_root: str | os.PathLike[str] | None = None) -> dict[str, Any]` (`macos_stage_b_source_identity.py:171-197`) emits `source_schema`, `module_scope_id`, `repo_root`, `modules`, `unexpected_modules`, `git_commit_sha`, `git_dirty_in_scope`, `python_implementation`, `python_version`, `python_executable`, `sys_path`, `pythonpath_entries`, `pycache_present`, `third_party_in_scope` (always `False`), `third_party_lock` (`{"path": "requirements/gate0-macos-stage-a.lock", "sha256": ...}`), then `source_digest`. `source_identity_digest(identity) -> str` (`:163-168`) = `"sha256:" + sha256(canonical_bytes({"source_schema","module_scope_id","modules"}))`. `identity_problems(observed, expected=None) -> list[str]` (`:200-217`) emits from the closed vocabulary `MODULE_SET_DIVERGENCE`, `SOURCE_DIGEST_MISMATCH`, `UNEXPECTED_MODULE:<name>`, `DIRTY_SOURCE_SCOPE`, `STALE_BYTECODE`.

---

## 9. Existing CodeDirectory / codesign surface

### 9.1 CodeDirectory / Mach-O parsing

**NOT PRESENT.** Searched across `src/`, `scripts/`, `macos/`, `tests/`, `schemas/` with `grep -rniE "codedirectory|code_directory|LC_CODE_SIGNATURE|superblob|mach-?o|0xfade0c02|cs_blob|csblob|blob_index|cdhash"`. Results:

- The only source-code hit is `tests/gate0/unit/test_ffmpeg_native.py:46`, which returns a **fake** `file`-command style string `f"{argv[-1]}: Mach-O 64-bit executable {arch}\n"` used to exercise the FFmpeg adapter's binary-format detection — it parses no Mach-O.
- All remaining hits are inside the revision-7 design spec `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (lines 27, 206, 424-425, 548, 572-614, 667, 689-694, 711, 727-742, 805-842, 979, 1052-1068) and older audit documents under `docs/audits/`.

There is **no** code that opens a Mach-O, reads the load commands, locates `LC_CODE_SIGNATURE`, parses a superblob header or its index entries, reads a `CodeDirectory` (`hashType`/`hashSize`/`nSpecialSlots`/`teamOffset`/`identifier`), recomputes special slots, or computes `sha256(CodeDirectory)`. `schemas/` contains no CodeDirectory or signature-region schema.

### 9.2 `codesign` invocation surface

All `codesign` execution happens through exactly four sites:

| Site | Process | Exact argv | Purpose |
|---|---|---|---|
| `scripts/stage-b-build-app.sh:19` | `/usr/bin/codesign` | `--force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"` | **the only mutating invocation** |
| `scripts/stage-b-build-app.sh:20` | `/usr/bin/codesign` | `--verify --strict --verbose=4 "$APP"` | verify |
| `scripts/stage-b-build-app.sh:21` | `/usr/bin/codesign` | `-dvvv --entitlements :- "$APP" > $BUILD_ROOT/codesign-entitlements.txt 2>&1` | display dump, **stdout+stderr merged to a file** |
| `scripts/stage-b-build-app.sh:22` | `/usr/bin/codesign` | `-d -r- "$APP" > $BUILD_ROOT/designated-requirement.txt 2>&1` | designated requirement to a file |
| `scripts/stage-b-signed-controller.py:157-189` (`inspect_signature`) | `args.codesign` (default `/usr/bin/codesign`) | `(codesign, "--verify", "--strict", "--verbose=4", app)` (`:162`) then `(codesign, "-dvvv", app)` (`:163`), `(codesign, "-d", "-r-", app)` (`:164`), `(codesign, "-d", "--entitlements", ":-", app)` (`:165`) | read-only observation; `--verify` is run with `check=True` (`:162`), the three `-d` forms with `check=False` (`:163-165`) |
| `scripts/stage-b-discover-host.py:26` | `/usr/bin/security` (not `codesign`) | `find-identity -p codesigning -v` | enumerates signing identities; selects the first `Apple Development` / `Mac Development` line and returns `{"status":"OBSERVED","sha1":...,"common_name":...}` |
| `scripts/target-safety-validate.py:137` | *(no process)* | `plistlib.loads(raw)` | parses a **provided** entitlement inventory file; no `codesign` execution (module docstring `:5`: "runs no subprocess") |

`inspect_signature` post-processing: it requires `identity` from the first `Authority=` line in `detail.stderr` (`:170`) and `designated` from `requirement.stderr.strip() or requirement.stdout.strip()` (`:171`), raising `SIGNING_IDENTITY_NOT_OBSERVED` if either is empty (`:172-173`); it locates the XML plist in the entitlement output between `<?xml` and `</plist>` and parses it with `plistlib.loads` (`:178-183`), then projects it through `entitlement_inventory` (`:184`). It returns a 3-tuple `(signing_dict, bundle_dict, entitlements_dict)` where `signing_dict = {"signature_status": "VALID", "identity": identity, "designated_requirement": designated}`, `bundle_dict = {"app_sandbox": normalized["app_sandbox"]}`, and `entitlements_dict` is the closed 6-key projection.

No code in the repository reads the signed bundle's `CodeResources`, the Mach-O signature region, the CMS signature, or the certificate chain. `codesign --verify` return codes are the only cryptographic-validity signal used.

---

## 10. Existing allowlist / entitlement-key handling

### 10.1 The renderer allowlist

`scripts/stage-b-render-entitlements.py`:

- `FORBIDDEN` (`:6`) is the broad-root denylist: the filesystem root, the macOS home root, one concrete home-prefix entry, the Homebrew prefix, the system prefix and the system library directory. Pattern: reject an exact forbidden path, and reject any home-root-prefixed path with at most two slashes (`p.count("/") <= 2`), raising `ValueError("BROAD_ENTITLEMENT_ROOT:"+p)` (`:9`). The concrete literals are declared by class here rather than inlined, so this controller-branch copy is clean under the same scan it describes; the lane-branch original preserves them.
- `exact(path, *, writable=False) -> str` (`:7-11`) — resolves the path; `writable=True` additionally rejects a trailing slash with `ValueError("NON_CANONICAL_WRITE_ROOT")`.
- `render(discovery, output_root) -> dict` (`:13-20`) — builds the three-key entitlement mapping (see §1.3). The **read-only** allowlist is the union of eight named discovery roots plus `tool_dependency_roots` plus `python_dependency_roots`, each suffixed `/`, sorted and de-duplicated. The **read-write** allowlist is exactly one entry.

### 10.2 The closed v2 entitlement object

`src/gate0/feasibility/macos_stage_b_contract.py`:

- `V2_ENTITLEMENT_FIELDS = frozenset({"app_sandbox", "network_client", "network_server", "inherit", "inventory_complete", "temporary_exceptions"})` (`:60-63`).
- `_ENTITLEMENT_INVARIANTS = (("app_sandbox", True), ("network_client", False), ("network_server", False), ("inherit", False))` (`:78-81`); enforced at `:356-358` with `INVALID_ENTITLEMENT:<key>`.
- `_reject_unknown_fields(ent, V2_ENTITLEMENT_FIELDS, "entitlements")` (`:355`) enforces the closure; `inventory_complete` must be `bool` (`:359-360`, `INVALID_INVENTORY_COMPLETE`); `temporary_exceptions` must be a list/tuple of `str` (`:361-365`, `INVALID_TEMPORARY_EXCEPTIONS`).
- The v1 validator has the same four invariants inline at `:212-214`.
- `V3_ENTITLEMENT_FIELDS` is defined at `src/gate0/feasibility/macos_stage_b_v3_schema.py:57-60` (imported by `macos_stage_b_v3_predicates.py:29` region as part of the contract import block).

### 10.3 The raw-plist → closed-object projection (controller)

`entitlement_inventory(observed, *, complete) -> dict` (`scripts/stage-b-signed-controller.py:133-154`) reads exactly four raw Apple keys and one prefix:

- `"com.apple.security.app-sandbox"` → `app_sandbox` (`:148`)
- `"com.apple.security.network.client"`, default `False` → `network_client` (`:149`)
- `"com.apple.security.network.server"`, default `False` → `network_server` (`:150`)
- `"com.apple.security.inherit"`, default `False` → `inherit` (`:151`)
- every key with the prefix `"com.apple.security.temporary-exception."` → sorted `temporary_exceptions` (`:144-146`)
- plus `inventory_complete: bool(complete)` (`:152`), where `complete` is the parse success flag from `inspect_signature` (`:181`, `:184`).

The docstring (`:134-143`) states the reason: the declarative v2 entitlements object sets `additionalProperties: false`, so the raw plist mapping must never be copied through, and `inventory_complete` / `temporary_exceptions` are required before `network_authorization_closure` (C13) can be SATISFIED, so their absence fails closed.

### 10.4 The target-safety entitlement check

`scripts/target-safety-validate.py`:

- `_FORBIDDEN_NETWORK_ENTITLEMENTS = ("com.apple.security.network.client", "com.apple.security.network.server")` (`:55-58`).
- `_SANDBOX_ENTITLEMENT = "com.apple.security.app-sandbox"` (`:59`).
- `_entitlement_check(inventory_path) -> tuple[dict, str | None]` (`:122-152`): `None` path → `NOT_OBSERVED` with reason `SIGNED_BUNDLE_NOT_PRESENT`; unreadable → `NOT_OBSERVED` / `ENTITLEMENT_INVENTORY_UNREADABLE`; tries `json.loads` then `plistlib.loads` (`:133-139`); unrecognised mapping → `NOT_OBSERVED` / `ENTITLEMENT_INVENTORY_UNRECOGNIZED`; any truthy forbidden network key → `FAIL` with `NETWORK_ENTITLEMENT_ASSERTED:<keys>` (`:144-147`); sandbox not exactly `True` → `NOT_OBSERVED` / `SANDBOX_ENTITLEMENT_NOT_ASSERTED` (`:148-150`); otherwise `PASS` / `SANDBOX_ASSERTED_NO_NETWORK_ENTITLEMENT` (`:151-152`). It accepts either a wrapper object with an `entitlements` mapping or the bare mapping (`:143`).

### 10.5 The entitlement-model premise

`AppleEntitlementModelPremise` dataclass (`src/gate0/feasibility/macos_stage_b_verdict.py:95`) with the instance `APPLE_ENTITLEMENT_MODEL_PREMISE` (`:111`) carry the documented Apple key strings: `"com.apple.security.network.client"` (`:81`, `:89`), `"com.apple.security.network.server"` (`:82`, `:90`), `"com.apple.security.temporary-exception.network.client"` (`:83`), `"com.apple.security.temporary-exception.network.server"` (`:84`), `documented_boolean_toggle_fields=("network_client", "network_server")` (`:120`).

### 10.6 The environment allowlist (adjacent key-handling surface)

`src/gate0/feasibility/macos_stage_b_contract.py`: `ALLOWED_ENVIRONMENT_KEYS_V2` (`:111-115`, 15 keys), `ENVIRONMENT_ALLOWLIST_V3 = ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}` (`:116`, 16 keys), `PROHIBITED_ENV_PROXY_KEYS_V3` (`:117-119`, 12 keys), `PROHIBITED_ENV_CREDENTIAL_KEYS_V3` (`:120-122`, 8 keys), `ENVIRONMENT_RUN_VARIANT_KEYS_V3 = frozenset({"XDG_CACHE_HOME","HF_HOME","TMPDIR"})` (`:123`). The Swift side's `sanitizedEnvironment` (`RunnerConfig.swift:103-114`) emits exactly the 16 v3 keys, and `RunnerConfigTests.swift:32` asserts `keys.count == 16`.

---

## 11. Additional measured facts about the current bytes

These are inventory facts gathered while reading the modules in §1–§10; they carry file:line references and are not recommendations.

**11.1 The worker always writes `probe_child_pid = 0`.** `src/gate0/feasibility/macos_stage_b_worker.py:977` reads `int(getattr(execution, "child_pid", 0) or 0)`, but the object produced by `spawn_probe_execution` is `DedicatedProbeExecution`, whose PID field is named `pid` (`:110`), not `child_pid`. `child_pid` appears in that file only as a local variable at `:795`/`:797` and at `:977`. Consequently the v3 C4 primitive `probe_child_pid` is `0` for every execution reaching that line, and the real child PID is available only as `execution.pid` (`:110`, `:618`) and inside `execution.boundary_evidence_ref` (`:158`). `predicate_c4_lineage` (`macos_stage_b_v3_predicates.py:138-186`) consumes `probe_child_pid` as a lineage primitive and looks the capture up by it.

**11.2 Two different window caps exist for one run.** The host-side OS-evidence instrument caps an admissible attribution window at `DEFAULT_MAX_WINDOW_SECONDS: float = 2.0` (`src/gate0/feasibility/macos_stage_b_os_evidence.py:53`), which the controller imports and enforces (`scripts/stage-b-signed-controller.py:304`, `(finished_clock - started_clock).total_seconds() > DEFAULT_MAX_WINDOW_SECONDS`). Independently, the controller launches the loopback sentinel with `duration=120.0` seconds (`scripts/stage-b-signed-controller.py:192`, `duration: float = 120.0`; default `--duration` on the sentinel is `5.0` at `scripts/stage-b-loopback-sentinel.py:14`). Separately again, `src/gate0/feasibility/macos_stage_b_target_safety.py:39` sets `TARGET_SAFETY_MAX_WINDOW_SECONDS = 86400` (the target-safety artifact validity window, a third and unrelated quantity).

**11.3 `_pycache_present` ignores a caller-supplied `repo_root`.** `src/gate0/feasibility/macos_stage_b_source_identity.py:155-160` resolves the root via `_repo_root()` (`:156`), not the `root` argument that `compute_source_identity` resolved at `:173`; and `:158` tests the module file's immediate parent directory, so for a namespace-package entry (whose recorded `path` is a directory) it tests that directory's parent rather than the directory's own `__pycache__`.

**11.4 `compute_source_identity` hardcodes one field.** `src/gate0/feasibility/macos_stage_b_source_identity.py:192` — `"third_party_in_scope": False` is a literal; `THIRD_PARTY_LOCK = "requirements/gate0-macos-stage-a.lock"` (`:51`) is read by `_sha256` at `:194` when the file exists (it does exist here, 4035 bytes).

**11.5 Git helper degradation.** `_git` (`:135-139`) discards stderr and the return code; `_git_rev` (`:142-143`) falls back to the literal `"NOT_OBSERVED"` only on empty stdout. `_git_dirty` passes no `-uno`/`--untracked-files=no`, so untracked entries under the scoped paths also produce output even though the docstring at `:147` says "uncommitted tracked changes".

**11.6 Unused and unreferenced symbols.** `macos_stage_b_network.py:17-19` imports `HOSTNAME_PROBE_KEY_V2`, `_DENIAL_KEYS_V2`, and `_GENERIC_DENIAL_KEYS_V2`, none of which is used in that file. `macos_stage_b_receipt.py:26-30` defines `REQUIRED_EVIDENCE` (a 12-member frozenset) with no reference anywhere in the lane worktree. `macos_stage_b_verdict.py:1502-1503` references the identifier `V3_FORBIDDEN_DERIVED_FIELDS` in a docstring, but that name is neither imported nor defined in `macos_stage_b_verdict.py` (it lives at `macos_stage_b_contract.py:483`).

**11.7 `macos_stage_b_network.py` has no I/O beyond sockets.** It performs no file read or write and no subprocess; the only OS resource is `socket` (`:91`, `:119-123`, `:146-149`) against the fixed addresses `1.1.1.1`, `127.0.0.1`, and the `SYNTHETIC_HOSTNAME_LITERAL` (`:26`, `"stage-b-synthetic-resolver-probe.invalid"`).

**11.8 `RunnerConfig` is compiled against the executed Python 3.11.9.** `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift:105` hard-codes `"lib/python3.14/site-packages"` for the child `PYTHONPATH`, while the pinned interpreter and version everywhere else in the repository are `/usr/bin/python3.11` and `3.11.9` (§0.2) and the Stage-B dev environment named in the docs is `.venv-gate0` on 3.11.9. Recorded as a literal divergence; not investigated further in this lane.

**11.9 Swift attestation identity facts.** `macos/stage_b/Sources/StageBSandboxRunner/main.swift:8` hard-codes `bundleIdentifier: "com.centaurioun.video.stageb"`, whereas `macos/stage_b/Info.plist:5` declares `CFBundleIdentifier` `org.centaurioun.video-intelligence-pipeline.gate0.stageb` (the identifier also used by `codesign --identifier` at `scripts/stage-b-build-app.sh:19`). `RunnerAttestation.swift:19` assigns `childExecutablePath = executableURL.path`, i.e. the runner's own binary, not the Python worker at `ChildLauncher.swift:29`. `main.swift:8` passes no `outputs:` argument, so `RunnerAttestation.outputArtifactDigests` is always `[:]` (`RunnerAttestation.swift:16`). `Info.plist:6` declares `CFBundleExecutable = StageBSandboxRunner` while the SwiftPM product is `stage-b-sandbox-runner` (`Package.swift:7`); the build script renames it on copy (`scripts/stage-b-build-app.sh:18`).

**11.10 `macos/stage_b/Tests/` is not run by pytest.** All three Swift test files are `XCTestCase` subclasses (`RunnerConfigTests.swift:14`, `LifecycleTests.swift:14`, `ChildLauncherTests.swift:4`) and are exercised only by `swift test`; `RunnerConfigTests.swift:20` embeds the full 16-key JSON payload and `ChildLauncherTests.swift:10-11` writes a `#!/bin/sh\nexit 0\n` stub named `fake-python` with mode `0o755`, then launches it through the real `-m gate0.feasibility.macos_stage_b_worker --config ...` argv, so the stub ignores the argv and exits 0.

---

## Envelope

```
PA_VERDICT = MAPPED

FILES_READ = 35
```

1. `scripts/stage-b-render-entitlements.py`
2. `scripts/stage-b-build-app.sh`
3. `scripts/stage-b-signed-controller.py`
4. `scripts/verify-stage-b-sandbox.py`
5. `scripts/target-safety-validate.py`
6. `scripts/stage-b-discover-host.py`
7. `scripts/run-stage-b-feasibility.sh`
8. `scripts/stage-b-loopback-sentinel.py`
9. `src/gate0/feasibility/macos_stage_b_contract.py`
10. `src/gate0/feasibility/macos_stage_b_v3_schema.py` (structure, constants, and the contract import block; full 133 lines)
11. `src/gate0/feasibility/macos_stage_b_v3_predicates.py` (module constants, all `predicate_*` signatures, `Result` alias, helper functions)
12. `src/gate0/feasibility/macos_stage_b_verdict.py` (`V3_PREDICATE_ORDER`, `TERMINAL_CODES`, `derive_stage_b_v3_verdict`, `derive_stage_b_v2_verdict`, `_terminal_sweep`, `_statuses`, `AppleEntitlementModelPremise`, predicate wrappers, import block)
13. `src/gate0/feasibility/macos_stage_b_source_identity.py`
14. `src/gate0/feasibility/macos_stage_b_target_safety.py` (structure, constants, check ids, function signatures)
15. `src/gate0/feasibility/macos_stage_b_receipt.py` (structure and assembler signatures)
16. `src/gate0/feasibility/macos_stage_b_os_evidence.py` (structure, dataclasses, constants, signatures)
17. `src/gate0/feasibility/macos_stage_b_network.py` (structure and constants)
18. `src/gate0/feasibility/macos_stage_b_worker.py` (structure, constants, signatures, subprocess sites)
19. `src/gate0/feasibility/macos_stage_b_probe_entrypoint.py` (structure, constants, signatures)
20. `src/gate0/feasibility/__init__.py`
21. `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift`
22. `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
23. `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
24. `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
25. `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
26. `macos/stage_b/Package.swift`
27. `macos/stage_b/Info.plist`
28. `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift`
29. `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`
30. `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift`
31. `tests/gate0/conftest.py`
32. `tests/gate0/unit/test_stage_b_build_script.py`
33. `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (vocabulary and the cited measured CodeDirectory/superblob lines only)
34. `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (docstring, flag handling, live-node app resolution, monkeypatch seams)
35. `requirements/gate0-macos-stage-a.lock` (header, pytest hash pin, closure listing)

Additionally inspected (not counted above): `scripts/gate0-run.sh`, `scripts/verify-gate0.py`, `scripts/gate0-macos-stage-a.py`, `scripts/bootstrap-references.py`, `scripts/build-reference-pack.py`, `.gitignore`, `requirements/gate0.lock`, `requirements/gate0-macos-stage-a.in`, `config/gate0/default.json`, `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`, `docs/gate0/implementation-receipt.md`, `docs/gate0/macos-stage-b-c2-v2-receipt.md`, `docs/gate0/target-safety/*.json`, `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`, `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`, and the `tests/gate0` tree listing.

```
GIT_PLUMBING_PRESENT = YES (limited)
```
Names: `_git(root, *args)` (`src/gate0/feasibility/macos_stage_b_source_identity.py:135`), `_git_rev(root)` (`:142`), `_git_dirty(root, modules)` (`:146`), `run(args, *, cwd=None, input_text=None)` (`scripts/bootstrap-references.py:30`), `git(path, *args)` (`scripts/bootstrap-references.py:43`), plus inline `git -C <root> ls-files` (`scripts/verify-gate0.py:93`) and inline `subprocess.run(("git", *args), cwd=ROOT, ...)` (`tests/gate0/integration/test_stage_b_v1_evidence_freeze.py:61`).
Qualification: **no** commit→tree resolution, blob resolution, `cat-file`, `ls-tree`, `hash-object`, `rev-list`, or Git object hashing exists. Only `rev-parse HEAD` (a commit SHA string) and `status --porcelain -- <paths>` (a dirty boolean) over a scoped path set.

```
CODEDIRECTORY_PARSER_PRESENT = NO
```
There is no Mach-O parser, no `LC_CODE_SIGNATURE` reader, no superblob header/index parser, no `CodeDirectory` reader, no newline-free CMS handling, and no `sha256(CodeDirectory)` computation anywhere in `src/`, `scripts/`, `macos/`, `tests/`, or `schemas/`. The only `Mach-O` string in source is a fabricated test fixture string at `tests/gate0/unit/test_ffmpeg_native.py:46`. `codesign` is executed (six invocation sites, §9.2) but its output is only string/plist-parsed.

```
CALLER_SUPPLIED_SUBJECT_CHANNELS =
  scripts/stage-b-signed-controller.py:544  --app                        (the signed bundle itself)
  scripts/stage-b-signed-controller.py:545  --output-root                (measurement scratch root)
  scripts/stage-b-signed-controller.py:548  --run-config                 (raw digest becomes run_config_identity)
  scripts/stage-b-signed-controller.py:549  --target-safety-artifact     (path bound as target_safety_validation_ref; bytes never read here)
  scripts/stage-b-signed-controller.py:550  --signing-metadata           (caller claim compared for equality)
  scripts/stage-b-signed-controller.py:551  --bundle-metadata            (caller claim compared for equality)
  scripts/stage-b-signed-controller.py:552  --entitlements-metadata      (caller claim compared for equality)
  scripts/stage-b-signed-controller.py:553  --python-executable          (interpreter that runs the worker)
  scripts/stage-b-signed-controller.py:554  --model-root
  scripts/stage-b-signed-controller.py:555  --synthetic-root
  scripts/stage-b-signed-controller.py:556  --synthetic-media
  scripts/stage-b-signed-controller.py:557  --ffmpeg
  scripts/stage-b-signed-controller.py:558  --ffprobe
  scripts/stage-b-signed-controller.py:559  --deny-root
  scripts/stage-b-signed-controller.py:560  --expected-weights-sha256
  scripts/stage-b-signed-controller.py:562  --sentinel                   (caller-supplied program that is executed)
  scripts/stage-b-signed-controller.py:563  --verifier-wrapper           (caller-supplied program that is executed)
  scripts/stage-b-signed-controller.py:564  --codesign                   (caller-supplied measurement instrument)
  scripts/verify-stage-b-sandbox.py:531     receipt (positional)         (the receipt envelope being measured)
  scripts/verify-stage-b-sandbox.py:532     --repeat-receipt
  scripts/verify-stage-b-sandbox.py:534     --os-evidence-capture        (admissible only if identical to the receipt-declared file)
  scripts/verify-stage-b-sandbox.py:536     --target-safety-artifact     (admissible only if identical to the receipt-declared file)
  scripts/verify-stage-b-sandbox.py:538     --now
  scripts/verify-stage-b-sandbox.py:539     --certification-surface
  scripts/target-safety-validate.py:256     --literal
  scripts/target-safety-validate.py:257     --target-class
  scripts/target-safety-validate.py:258     --output
  scripts/target-safety-validate.py:260     --run-config
  scripts/target-safety-validate.py:261     --entitlement-inventory
  scripts/target-safety-validate.py:262     --hosts-path
  scripts/target-safety-validate.py:263     --probe-call-site
  scripts/target-safety-validate.py:265     --now
  scripts/stage-b-build-app.sh:4            STAGE_B_BUILD_ROOT
  scripts/stage-b-build-app.sh:5            STAGE_B_SIGN_IDENTITY
  scripts/stage-b-build-app.sh:7            STAGE_B_DISCOVERY
  scripts/stage-b-build-app.sh:8            STAGE_B_ENTITLEMENTS         (overwritten in place at :12, then signed at :19)
  scripts/stage-b-build-app.sh:11,12        STAGE_B_OUTPUT_ROOT
  tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:162  STAGE_B_APP  (test-only)
  tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:165  STAGE_B_V2_RUN_CONFIG  (test-only)
```
Note: `verify-stage-b-sandbox.py` has **no** app/bundle argument, so the signed bundle is a caller-supplied subject to the *controller* but not to the *verifier*.

```
EFFECTIVE_MODEL = NOT_OBSERVED
```
The lane contract declares `deepseek-flash` / `high`; no runtime/config/metadata surface available inside this session exposed the effective model or reasoning level, so it is recorded as `NOT_OBSERVED` rather than asserted. No self-escalation was performed and no nested delegation was used to produce this memo.

---

## Blockers

No blocker prevented mapping. All ten requested sections were mapped from current bytes. Four measured facts are recorded as internal divergence between the design/vocabulary text and the current code, or between current code layers, rather than as lane blockers:

1. The design/audit vocabulary refers to a "closed 15-key `RunnerConfig`" (e.g. `scripts/stage-b-signed-controller.py:448` docstring, `docs/gate0/macos-stage-b-c2-v2-receipt.md:77`), but the current Swift struct is a **closed 16-key** contract because `execution_mode` was added (`macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift:35`, enforced at `:44`). The historical config reproduced at `docs/gate0/macos-stage-b-c2-v2-receipt.md:88-102` has 15 keys and no `execution_mode`, so it would be rejected `.unknownField` by the current decoder.
2. The v3 predicate/verdict engine is fully implemented and unit-tested, but no production entry point calls it: `scripts/verify-stage-b-sandbox.py:452-454` returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED`, and `scripts/run-stage-b-feasibility.sh:14,16` never passes `--certification-surface v3`. `write_run_evidence` (`scripts/stage-b-signed-controller.py:639`) is likewise unwired, with a test as its only caller.
3. `macos_stage_b_worker.py:977` reads `getattr(execution, "child_pid", 0)` while the produced `DedicatedProbeExecution` exposes `pid` (`:110`), so the v3 C4 primitive `probe_child_pid` is always `0` on the current bytes (§11.1).
4. `V3_PREDICATE_ORDER` (`macos_stage_b_verdict.py:1407-1410`) names 16 slots but omits `stage_a`, which the walk evaluates as a 17th slot (`:1577-1603`); both `V3_PREDICATE_ORDER` and `TERMINAL_CODES` have zero references elsewhere in `src/`.

Read-only discipline held: no build, no signing, no `codesign` execution, no network, no dependency install, no model download, no `git` write, and no edit outside this memo.
