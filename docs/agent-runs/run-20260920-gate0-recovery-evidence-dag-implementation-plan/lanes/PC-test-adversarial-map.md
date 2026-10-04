# PC-test-adversarial-map — current test framework/fixture map + minimal revision-7 test categories

**Lane identity**

| Field | Value |
|---|---|
| `run_id` | `run-20260920-gate0-recovery-evidence-dag-implementation-plan` |
| `lane_id` | `PC-test-adversarial-map` |
| Base SHA | `8a5e4fd91d85b19218687c425a6a579cacb72a9d` (`gate0(spec-r7): sanitize local-user-path class in the reconciliation memo copy`, 2026-09-20 19:56:55 +0300) |
| Lane branch | `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PC-test-adversarial-map` |
| Worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PC-test-adversarial-map` |
| Write mode | `REVIEW_ONLY` — exactly one file written (this memo). No other path touched, no push, main checkout untouched. |
| Subject spec | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, revision-7 freeze commit `9c9d1f7e…`, blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` (verified by `git rev-parse HEAD:<path>`) |
| Declared model contract | `deepseek-flash` / reasoning `high` |
| Effective model (observable) | `provider=deepseek-official, model=deepseek-flash, reasoningEffort=high` read from `~/.dsh/storages/session_projcache/sessions/59e49785-f440-4753-a161-15d3f5a99592.json` → `record.rows.modelSelection.val.lastUsed.*`. Matches the declared contract. No self-escalation; no nested delegation. |

**Method / evidence discipline.** Everything below is `MEASURED` by read-only inspection of the base-SHA tree unless a
statement is explicitly labelled `NOT_OBSERVED` or is a quotation of a tracked document (which is cited with its path
and line). No build, no signing, no `codesign` execution, no network, no dependency install, and **no pytest run** were
performed: no usable interpreter exists in this lane (see §1.3). Running the suite was deliberately **not attempted**;
if in doubt, the instruction was to say so.

---

## 1. Framework facts

### 1.1 Test runner and configuration

| Fact | Value | Evidence |
|---|---|---|
| Runner | **pytest** (not unittest, not nose) | every test module imports `pytest`; `pytest.Parser`/`pytest.Config` used in conftest |
| Pytest version | **`pytest==8.3.3`** — exact pin, hash-locked | `requirements/gate0.lock` (a 2-line file: a comment plus `pytest==8.3.3`); `requirements/gate0-macos-stage-a.in:1`; `requirements/gate0-macos-stage-a.lock` (`pytest==8.3.3 --hash=sha256:a6853c7375b2663155079443d2e45de913a911a11d669df02a50814944db57b2`) |
| Config file | **none of the usual ones.** There is **no `pytest.ini`, no `pyproject.toml`, no `setup.cfg`, no `tox.ini`**, and `git ls-files` shows `tests/gate0/conftest.py` as the only conftest in the repository | `git ls-files \| grep -E 'pytest\.ini\|pyproject\.toml\|setup\.cfg\|tox\.ini\|conftest'` → `tests/gate0/conftest.py` only |
| Effective config | `tests/gate0/conftest.py` is the **entire** pytest configuration surface (its own docstring, `tests/gate0/conftest.py:3–8`, states this: *"This is the repository's only pytest configuration file"*). There is **no `addopts`**, no `testpaths`, no ini `markers` section, no ini-level deselection filter. Behaviour is driven by CLI flags + the three conftest hooks in §1.4 | `tests/gate0/conftest.py:1–30`, `:983–1008` |
| CI | **NOT_OBSERVED / absent.** No `.github/`, `.gitlab-ci.yml`, `.circleci/`, `Jenkinsfile`, or any workflow YAML outside `reference-pack/` | directory listing + `find -maxdepth 3 -name '*.yml'` |
| Workspace verifier | `scripts/verify-workspace.sh` (280 lines) **does not run pytest at all**. It checks file presence, doc counts, secret scan, reference-pack integrity, src-path boundaries, and GitHub privacy. Its only Python execution is `py_compile`, `bootstrap-references.py --dry-run`, `build-reference-pack.py --check` and an inline `json`/`pathlib` snippet | `scripts/verify-workspace.sh` (full read) |

### 1.2 `PYTHONPATH` and import path

`PYTHONPATH=src` is **mandatory** and is set on every documented invocation; `src/` is not installed and the repo has
no packaging metadata. Evidence:

- `tests/gate0/conftest.py:8` — *"``PYTHONPATH=src`` remains mandatory and unaffected."*
- `scripts/gate0-run.sh:16` — `export PYTHONPATH="$REPO_ROOT/src"`.
- `scripts/run-stage-b-feasibility.sh:12` — `export PYTHONPATH="$repo_root/src${PYTHONPATH:+:$PYTHONPATH}"`.
- Every subprocess-based test passes it explicitly, e.g. `tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py:46`,
  `tests/gate0/integration/test_macos_stage_b_v3_dispatch.py:27`, `tests/gate0/unit/test_macos_stage_b_v3_source_identity.py:75`.
- `tests/gate0/conftest.py:3–8` also explains that pytest inserts each test file's own directory into `sys.path`, and
  that there are **no `__init__.py` files**, which is why the shared fixture module must be a `conftest.py` and not a
  plain helper (a second `conftest.py` anywhere in the tree would resolve to the same module name and displace it —
  `tests/gate0/conftest.py:975–980`).

### 1.3 Pinned interpreter

| Form | Value | Evidence |
|---|---|---|
| Canonical (documented) | `<venv>/bin/python`, realised as **`.venv-gate0/bin/python`** | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md:1873`, `:1887`; `docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-a-feasibility.md:113` |
| Historical absolute form | `<user-home>/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` | `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md:446` (paths in that plan predate the current `…-gate0` checkout name) |
| Launcher-pinned runtime | **`/usr/bin/python3.11`** | `scripts/gate0-run.sh:12` (`test -x /usr/bin/python3.11 \|\| …`), `:17` (`exec /usr/bin/python3.11 -m gate0.launcher_attestation …`) |
| Runtime-profile pin | the executed-source identity records `python_executable`/`python_version` and compares them; the *fixture* value is `/repo/.venv/bin/python` / `3.11.9` | `tests/gate0/conftest.py:797`; `src/gate0/runtime_profile.py:50–52` |
| **At this lane** | **`NOT_OBSERVED` — the pinned virtualenv does not exist.** `.venv-gate0/` is absent from both this worktree and the main checkout; the only interpreters on the machine are `/opt/homebrew/bin/python3` (= 3.14) and `/usr/bin/python3` (blocked: Xcode licence not accepted). Neither has `pytest` importable, and installing it is out of scope | `ls -d .venv-gate0` → not found (worktree and main checkout); `python3 -c 'import pytest'` → `ModuleNotFoundError` |

**Consequence:** no collected-node count and no pass/fail result can be produced in this lane. Both are reported
`NOT_OBSERVED` below, with the repository's own recorded figures quoted as documented values.

### 1.4 How tests are deselected (`--run-signed-app`)

The mechanism exists **only** in `tests/gate0/conftest.py:969–1008`, using three hooks:

- `pytest_addoption` (`:986–990`) — adds `--run-signed-app`, `action="store_true"`, `default=False`.
- `pytest_configure` (`:993–997`) — registers the marker `requires_signed_app` so it is not an unknown-mark warning.
- `pytest_collection_modifyitems` (`:1000–1008`) — when the flag is absent, every item whose closest marker is
  `requires_signed_app` is **removed from `items`** and reported through `config.hook.pytest_deselected(items=…)`.

The contract is explicit that they are **deselected, not skipped** — `tests/gate0/conftest.py:974–977` — *"They are
selected ONLY by the explicit ``--run-signed-app`` flag and are otherwise *deselected* -- not skipped -- so a run
without the flag never collects them as passing and never reports them as a silently-satisfied skip."* The same
contract is restated at `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:5–11`.

**Marked nodes — exactly two**, both in `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`:

| Line | Node |
|---|---|
| `:641–659` | `test_i1_signed_app_run_produces_schema_complete_v2_receipt` |
| `:662–687` | `test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed` |

`grep -rn '@pytest.mark.requires_signed_app' tests/` returns exactly those 2 lines (5 total `requires_signed_app`
occurrences, 3 of them prose/docstring). There are **no other markers** declared anywhere: the string
`addinivalue_line("markers", …)` appears once, in conftest. Every other test in the suite runs unconditionally
(including the ones that shell out to `scripts/verify-stage-b-sandbox.py`, see §1.6).

### 1.5 How many tests exist

| Measurement | Value | Class |
|---|---|---|
| Test modules | **73** files matching `tests/gate0/**/test_*.py` | `MEASURED` (glob) |
| `def test_*` functions | **666** | `MEASURED` (AST walk over all 73 files) |
| Statically expanded cases (literal `@pytest.mark.parametrize` lists only) | **752** | `MEASURED` (lower bound; dynamic/non-literal parametrize arguments — e.g. module-level constants such as `ALL_FIVE_ROWS`, `STAGE_A_OBSERVATION_KEYS`, `TARGET_SAFETY_CHECK_IDS` — are not counted) |
| **Collected nodes at base SHA** | **`NOT_OBSERVED`** — no interpreter/pytest in this lane | — |
| Repository's own most recent documented figure | **`1028 passed, 2 deselected, 0 failed`** (so **1030 collected**), recorded 27× across `docs/agent-runs/`; primary: `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:59` (`Full suite **1028 passed, 2 deselected, 0 failed**`) and `:83` | documented |
| Same figure **from the tracked tree alone** (i.e. without the untracked `.stage-b-build/` scratch) | **`1026 passed, 2 failed, 2 deselected`** — the two failures are `FileNotFoundError` on `.stage-b-build/stage-b-v2-run-config.json` | documented, `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:94` |
| Older baseline (2026-09-13/14 plans) | **`794 passed, 2 deselected`** | documented, `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md:43`; `docs/gates/gate0/COORDINATOR_STATE.md:69` |

The `1028+2` figure is **environment-dependent on an untracked, non-gitignored scratch path**. That dependence is
itself a recorded defect (`docs/audits/2026-09-19-…-reproducibility-recovery-design.md:1464`, `NB-1`: *"a
self-violation of §5.1"*). §6 restates it, because revision 7 forbids exactly this class of reliance.

### 1.6 Exact commands

**Full `tests/gate0` regression** (the repository's canonical form, `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md:1887`; also `:1873`, `:1963`; older form with the venv path spelled out at `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md:446`):

```
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q
```

For this machine, `<venv>/bin/python` is **not** available (§1.3), so the command is **`NOT_RUNNABLE`** as written.

**Single file** (e.g. the runtime-profile oracle, `docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-a-feasibility.md:188`):

```
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_runtime_profile.py -q
```

**Single test node** — the suite uses pytest's standard node-id form throughout; the repository's own plan text uses
the file form with `-q` and records per-task expectations (`… -q` → `PASS (3 passed)`). The exact single-node form is
therefore:

```
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py::test_v3_validator_rejects_a_v2_envelope -q
```

**Collect-only** (mandated by the plan before any GREEN claim about a count — `…v3-implementation-plan.md:1285`):

```
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py --collect-only -q
```

**Live signed-app selection** (never run in this lane):

```
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 --run-signed-app -q
```

**Deselection semantics check the suite relies on** — a run *without* the flag must not report the two nodes as skips,
and a run *with* `--collect-only --run-signed-app` must list them without executing
(`docs/gate0/macos-stage-b-c2-v2-receipt.md:345–349`).

---

## 2. Fixture inventory (`tests/gate0/conftest.py`, read in full — 1008 lines)

`tests/gate0/conftest.py` is the only shared fixture surface. **Fixture scope is `function` for every fixture** (no
`scope=` argument appears anywhere in the file — verified by inspection); no fixture is `session`/`module`/`class`
scoped except the integration-local `controller` fixture declared *inside* `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:50–52` (`scope="module"`), which is **not** in conftest.

**I/O legend:** `FS` = real filesystem write/read; `SUB` = real subprocess; `NET` = real network; `MONKEY` = installs a
monkeypatch (no live I/O of its own); `tmp` = consumes pytest's `tmp_path`; `—` = pure in-memory.

### 2.1 The 31 conftest fixtures

| # | Fixture | Line | Scope | Builds / returns | I/O |
|---|---|---|---|---|---|
| 1 | `raw_denial` | 190–193 | function | `{RAW_DENIAL_REF: bytes}` — the retained raw C16 deny payload, keyed by the ref the receipt records | `—` |
| 2 | `authorization` | 217–219 | function | `copy.deepcopy(AUTHORIZATION)` — 4 digest-verified authorization refs + their retained evidence bytes | `—` |
| 3 | `env_rules` | 226–231 | function | contract-owned v3 environment rule set: `allowlist` (`ENVIRONMENT_ALLOWLIST_V3`), `allowlist_id`, `prohibited_rule_set_id`, `prohibited` (proxy ∪ credential keys) | `—` |
| 4 | `source_tree` | 238–245 | function | the verifier's own expected source tree (`stage-b-execution-source.v1`, module scope id, `/repo`, one module with a `"9"*64` digest) | `—` |
| 5 | `verifier_identity` | 248–255 | function | a distinct verifier-owned identity (`VERIFIER_SCOPE_ID`, `scripts/verify-stage-b-sandbox.py`, `source_digest = "sha256:"+"1"*64`) | `—` |
| 6 | `io_spy` | 268–286 | function | `IoSpy(opened=[], socket_calls=0)` while monkeypatching `builtins.open` and `socket.socket` to *record*; used to **prove** a predicate performs no operation | `MONKEY` (+ real open/socket pass-through) |
| 7 | `full_v3_evidence` | 293–303 | function | the complete v3 verdict-walk evidence bundle: `os_evidence_captures`, `target_safety_artifact` (v3-bound), `run_config_digest` (`V3_RUN_CONFIG_DIGEST`), `raw`, `authorization`, `attestation`, `verifier_identity`, `source_tree`, `ruleset`, `now="2026-09-13T22:30:00+00:00"`. Depends on `os_records`, `raw_denial`, `authorization`, `attestation`, `verifier_identity`, `source_tree`, `env_rules` | `—` |
| 8 | `v3_worker_receipt` | 310–312 | function | `make_v3_receipt()["worker_receipt"]` — the v3 worker sub-envelope | `—` |
| 9 | `runner_attestation` | 315–323 | function | `attestation` + the **OUTER** `lifecycle` block (`exit_status 0`, `termination_reason "completed"`, `post_cleanup_alive False`, `child_pid 100`, `orphaned_child_pids []`, `census_method CENSUS_METHOD`, `attestation_ref "r1"`) | `—` |
| 10 | `v3_run_config` | 326–337 | function | a run-config mapping whose `repo_root`/`output_root`/`deny_root`/`worker_receipt`/`runner_attestation` are all **under `tmp_path`**, plus `python_executable = sys.executable`, `loopback_port 1`, `proxy_port 2`, the synthetic literal, and `execution_source_identity_digest = "sha256:"+"c"*64` | `tmp` (path strings only; creates nothing) |
| 11 | `vary_run_variant` | 344–365 | function | closure that perturbs **only** the run-variant surface (worker/probe PIDs, probe `process_identity` where already present, `loopback_port`, `proxy_port`, `lifecycle.child_pid`) | `—` |
| 12 | `vary_env_variant` | 368–375 | function | closure that perturbs **only** the allowlisted env value that tracks the run root (`XDG_CACHE_HOME`) | `—` |
| 13 | `_deterministic_historical_time` | 915–924 | **function, `autouse=True`** | monkeypatches `subprocess.run` so that a `verify-stage-b-sandbox.py` invocation **without** an explicit `--now` gets `--now 2026-09-13T12:00:00+00:00` appended; every other `subprocess.run` passes through untouched (`:898–912`) | `MONKEY` (wraps real `subprocess.run`) |
| 14 | `wall_clock_subprocess_run` | 927–934 | function | the **real** `subprocess.run` object captured at import (`REAL_SUBPROCESS_RUN`, `:895`), bypassing #13 | `—` |
| 15 | `os_records` | 945–960 | function | retained OS evidence **keyed two ways**: by `CHILD_PID` for the Task-8 C4 boundary lookup (`{capture_id, probe_execution_id, boundary:"APP_SANDBOX", records:[{record_id,pid,probe_execution_id,denial_class:"APP_SANDBOX_DENIED"}]}`), **and** by `HOSTNAME` with a deep copy of `make_capture()` for the C13/C12 closure machinery | `—` |
| 16 | `attestation` | 963–966 | function | `make_attestation()` — deep copy of `ATTESTATION` (`stage-b-runner-attestation.v3`, bundle id, `child_pid 100`, `child_exit_status 0`) | `—` |
| 17 | `v2_receipt_builder` | 651–654 | function | the raw `make_v2_receipt` factory | `—` |
| 18 | `v2_generic_row` | 657–659 | function | `make_generic_row` | `—` |
| 19 | `v2_hostname_row` | 662–664 | function | `make_hostname_row` | `—` |
| 20 | `v2_raw_record` | 667–669 | function | `make_raw_record` | `—` |
| 21 | `v2_capture` | 672–675 | function | `make_capture` — a COMPLETE, lossless, raw-record-bearing capture mapping | `—` |
| 22 | `v2_declared_stage_capture` | 678–680 | function | `make_declared_stage_capture` — the deliberately **non-admissible** "declares its own stage, retains no records" mapping | `—` |
| 23 | `v2_os_capture` | 683–685 | function | `make_os_capture` — a real `OsEvidenceCapture` dataclass instance whose records select one resolver candidate | `—` |
| 24 | `v2_pass_candidate` | 688–700 | function | **Class A fixture** — `build(**hostname_overrides)` returns a complete v2 envelope; refuses `asserted_stage`/`stage` overrides (raises `ValueError`, directing the caller to `v2_c12_stage_case`) | `—` |
| 25 | `v2_c15_not_observed` | 703–712 | function | **Class B fixture** — complete PASS candidate with no/invalid target-safety artifact | `—` |
| 26 | `v2_c13_not_observed` | 715–723 | function | **Class C fixture** — `make_v2_receipt(entitlements={… "inventory_complete": False})`, so C13 fails before C15 | `—` |
| 27 | `v2_c12_stage_case` | 726–729 | function | **Class D fixture** — `make_c12_stage_receipt`; isolates only the stage outcome | `—` |
| 28 | `v2_stage_capture` | 732–735 | function | `make_stage_capture` — the raw-record capture matching `v2_c12_stage_case(record_stage=…)`; `TRANSPORT` is represented by a transport-class record (proving it is **refused**, not admitted), `NOT_OBSERVED` by an empty record set | `—` |
| 29 | `target_safety_artifact` | 738–741 | function | `make_target_safety_artifact` — digest-valid, unexpired, all-eight-checks-PASS artifact bound to the receipt | `—` |
| 30 | `v2_evidence` | 751–754 | function | `{"captures": {"hostname_resolver_shaped": v2_capture()}, "artifact": target_safety_artifact()}` | `—` |
| 31 | `make_v3_receipt` | 770–864 | function | **the v3 envelope factory**: `_make(*, mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT", run_id="r1", **overrides)` builds the schema-complete `stage-b-app-sandbox.v3` receipt (see §2.2) | `—` |

**No conftest fixture touches the network or spawns a process.** The only two that touch I/O-adjacent surfaces are
`io_spy` (installs recorders) and `_deterministic_historical_time` (wraps `subprocess.run`). Neither performs a real
network call or a real subprocess of its own. No conftest fixture writes a file; `v3_run_config` only computes
`tmp_path`-rooted path strings.

### 2.2 The v3 fixtures in detail

- **`make_v3_receipt` (conftest:770–864)** is the load-bearing v3 factory. It assembles:
  - `c4 = {worker_pid: 100, probe_parent_pid: 100, probe_child_pid: CHILD_PID(7001), probe_execution_id: EXECUTION_ID}` (`:779–780`) — mutually consistent so a clean envelope derives SATISFIED without caller override.
  - rows from `make_probes()` with `denied_stage` set on all five keys (`:784–787`). The comment at `:781–783` records *why*: the hostname row's `probe_execution_id` must remain the capture's own `EXECUTION_ID` or the A1–A6 attribution envelope cannot bind row → selected record and C12 reports `ATTRIBUTION_LINKAGE_BROKEN`.
  - `source` = a full `stage-b-execution-source.v1` map (`:788–801`) with `source_digest` **recomputed** via `source_identity_digest(source)` (`:802–804`) — explicitly *"a DERIVED, never a placeholder"*.
  - `worker` = `stage-b-worker.v3` with `immutable_identity_before/after`, `child_inheritance`, `network`, `environment` (13 fields incl. `identity_value_digest = "sha256:"+"b"*64`), `filesystem.operations[0] = deny_root_read` with `raw_evidence_ref=RAW_DENIAL_REF` and `raw_evidence_digest=RAW_DENIAL_DIGEST`, both execution-source identities, `stage_a` (mode-dependent `NOT_PERFORMED`/`PERFORMED`), and `final_descendant_observation`.
  - `receipt` = the outer `stage-b-app-sandbox.v3` with `signing` (`signature_status VALID`, `identity APPROVED_CN`, `designated_requirement DR_FORM`), `bundle`, `entitlements` (6 fields), `prohibited_actions` = all `V3_PROHIBITED_ACTIONS` `False`, `network.probes`, `filesystem`, outer `lifecycle` (with `attestation_digest = canonical_digest(ATTESTATION)`), and `repeatability` (`app_digest "a"*64`, `signature_identity APPROVED_CN`, `entitlements_digest BASELINE_ENTITLEMENT_SHA`).
  - v3 pinned identities at `:138–141`: `APPROVED_CN = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"`, `DR_FORM = 'identifier "org.centaurioun.…" and anchor apple generic and certificate leaf[subject.CN]'`, `BASELINE_ENTITLEMENT_SHA = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"`.
- **`full_v3_evidence` (conftest:293–303)** is the matching *verifier-side* input bundle for the whole v3 verdict walk.
- **`v3_worker_receipt` / `runner_attestation` / `v3_run_config` / `vary_run_variant` / `vary_env_variant`** (conftest:310–375) are the Task-16/17 assembler + repeatability inputs.
- **`os_records` (conftest:945–960)** is the retained-OS-evidence fixture that serves **both** v3 readers (C4 boundary by PID, C13/C12 closure by hostname key).

**`BASELINE_ENTITLEMENT_SHA` is already the revision-7 B1 normative constant.** `conftest:141` and revision-7 §10.2
(`…design.md:928`) both use `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. It is currently used as a
*repeatability* value, not as a B1 assertion.

### 2.3 Synthetic Stage-B fixtures

Two disjoint families exist:

- **v2 family** — `make_v2_receipt` (conftest:469–496), the four fixture classes `v2_pass_candidate` /
  `v2_c15_not_observed` / `v2_c13_not_observed` / `v2_c12_stage_case` (conftest:688–729), the capture factories
  `make_capture` / `make_declared_stage_capture` / `make_os_capture` / `make_stage_capture` (conftest:512–566, 632–644),
  row factories `make_generic_row` / `make_hostname_row` / `make_probes` (conftest:429–466) and
  `make_target_safety_artifact` / `artifact_digest` (conftest:589–614, imported from the module under test).
- **v3 family** — `make_v3_receipt` (conftest:770–864) plus the v3-only fixtures listed in §2.2, and the v3 schema
  constant module `src/gate0/feasibility/macos_stage_b_v3_schema.py` (`CENSUS_METHOD`, `V3_PROHIBITED_ACTIONS`,
  `EXECUTION_MODES`, `ASSERTED_STAGE_VOCABULARY`, `STAGE_A_ALLOWED_WHEN_NOT_PERFORMED`).
- **Worker-level doubles** live *outside* conftest, inside `tests/gate0/unit/test_macos_stage_b_v3_worker.py`:
  `SyntheticExecution` (`:50–55`), `_synthetic_source_identity` (`:58–69`), `SpawnRecorder`/`Counter`/`ProbeSpy`/`PathSpy`
  (`:76–105`), and the fixtures `_forbid_live_network` (`:108–118`, autouse), `_isolate_stage_a_import_state`
  (`:121–138`, autouse), `spawn_log` (`:141–145`), `probe_spy` (`:148–168`), `stage_a_spy` (`:171–181`),
  `ffprobe_spy` (`:184–193`), `path_spy` (`:196–209`), `worker_harness` (`:212–219`), `worker_config` (`:222–242`).
- **Census double**: `FakeProcListchildpids` (`tests/gate0/unit/test_macos_stage_b_v3_census.py:29–75`) — a
  deterministic, recursion-safe stand-in for the bound `libproc` function implementing the real three-argument ABI
  (`ppid`, buffer, **byte**-count), with distinct `fill_until_pids` vs `always_full_pids` behaviours and errno injection.

### 2.4 Fake signed bundle / fake `codesign` output — what exists

There is **no fixture that constructs a fake signed `.app` bundle at the byte level**. What exists is:

| Seam | Location | What it fakes |
|---|---|---|
| Whole-function signature patch | `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:528–532` — `monkeypatch.setattr(controller, "inspect_signature", lambda app, codesign=None: (SIGNING, {"app_sandbox": True}, controller.entitlement_inventory(OBSERVED_ENTITLEMENT_PLIST, complete=True)))` | Replaces **the entire** `inspect_signature` (`scripts/stage-b-signed-controller.py:157–191`), i.e. the `codesign --verify`/`-dvvv`/`-d -r-`/`-d --entitlements :-` sequence **and** the plist parse, with a canned triple. The entitlement "capture" is a **plain Python dict** `OBSERVED_ENTITLEMENT_PLIST` (`:74–78`), never bytes. |
| Stub "bundle" | `_write_stub_executable` (`:503–506`, `#!/bin/sh\nexit 0`, chmod 755) + `app = _write_stub_executable(tmp_path / "StageBSandboxRunner")` (`:517`) | A single executable file, **not** an `.app` directory; no `Info.plist`, no `_CodeSignature/CodeResources`, no CodeDirectory, no superblob. |
| Real preserved bundle (read-only) | `DEFAULT_APP = ROOT / ".stage-b-build" / "StageBSandboxRunner.app"` (`:39`) | The real locally built/signed bundle, used only through `controller.sha256_path(app)` and as a path string — never opened for `codesign` in a test that runs by default. |

**No test anywhere executes `codesign`, and no test constructs CodeDirectory/superblob/entitlement-blob bytes.**
`grep -rn codesign tests/` returns exactly 2 hits: the `inspect_signature` patch above, and a *source-text* assertion
`assert "codesign --force" not in source` at `tests/gate0/integration/test_macos_stage_b_repeatability.py:37`.

### 2.5 Fixtures that would touch the real macOS build/sign path

None of the conftest fixtures do. The only paths that would touch it are the two `requires_signed_app` nodes
(`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:641`, `:662`), which call `_run_signed_controller`
(`:172–177`) → `subprocess.run([sys.executable, CONTROLLER, "--app", …, "--run-config", …, "--target-safety-artifact", …])`
→ `scripts/stage-b-signed-controller.py`. They are **deselected by default** and were never executed
(`docs/gates/gate0/COORDINATOR_STATE.md:69`: *"the two `requires_signed_app` live nodes … were never executed"*).

The **non-deselected** tests that read the untracked build scratch path are:
`test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence` (`:264`) and
`test_i2_controller_missing_child_window_yields_explicit_not_observed` (`:306`) — both at `:279` and `:319`
respectively do `json.loads(DEFAULT_RUN_CONFIG.read_text(...))`. They do **not** sign anything, but they **fail**
without the untracked scratch file (see §6/§7).

---

## 3. Test conventions in the existing suite

Read in full (or in the cited ranges): `test_macos_stage_b_v3_falsifiers.py`, `…_v3_structure.py`,
`…_v3_predicate_{c4,lifecycle,prohibited,environment,source_identity,filesystem}.py`, `…_v3_verdict.py`,
`…_v3_census.py`, `…_v3_legacy_freeze.py`, `…_v3_worker.py`, `…_v3_versioning.py`, `…_v3_repeatability.py`,
`…_v3_source_identity.py`, `…_v3_sandbox.py` (integration), `…_v3_dispatch.py`, `…_v2_sandbox.py` (integration),
`test_stage_b_{build_script,entitlements,entitlement_runtime_root,protected_symbols,v3_execution_mode_contract}.py`,
`test_failure_retention.py`, `test_schemas.py`, `test_stage_b_v1_evidence_freeze.py`,
`test_macos_stage_b_repeatability.py`, `tests/gate0/conftest.py`. Establish conventions:

**3.1 How receipts are assembled.** Never by hand-writing JSON files. Two layers: (i) pure factory **functions**
(`make_v2_receipt`, `make_generic_row`, `make_hostname_row`, `make_probes`, `make_capture`, `make_raw_record`,
`make_target_safety_artifact`, `make_c12_stage_receipt`, `make_stage_capture`, `make_attestation`) at
`conftest:163–644`; (ii) **factory fixtures** that expose them (`v2_receipt_builder`, `v2_pass_candidate`, …,
`make_v3_receipt`). Tests then mutate a `copy.deepcopy`/fresh instance, e.g.
`r = make_v3_receipt(); r["worker_receipt"]["schema_version"] = "stage-b-worker.v2"`. Overrides are applied by
keyword (`make_v3_receipt(mode=…, asserted_stage=…)`) or by direct dict mutation. Two tests deliberately document
**plan-text corrections** where the literal plan mutation was a no-op or a test-setup `KeyError`:
`…_v3_structure.py:5–13` and `…_v3_repeatability.py:43–45` (*"The plan's literal mutation writes "0"*40, which is
ALREADY the fixture's value -- a no-op that makes this oracle vacuous."*).

**3.2 Failure-code assertions.** Four idioms, in order of frequency:

1. **Parametrized `(mutate, code)` table + a `_fail` helper.** `…_v3_falsifiers.py:36–41` defines
   ```python
   def _fail(receipt, evidence, code):
       out = derive_stage_b_v3_verdict(receipt, **evidence)
       assert out.get("promoting") is False, f"a falsifier reached PASS: {code}"
       assert out["verdict"] != "PASS"
       assert out["failure_code"] == code, (out["failure_code"], code)
       return out
   ```
   Predicate-level files assert the triple directly: `status, _detail, failure_code = predicate_x(...)` then
   `assert status == "FAILED"; assert failure_code == code` (`…_v3_predicate_c4.py:45–50`, `…_lifecycle.py:51–56`,
   `…_environment.py:45–46`, `…_source_identity.py:73–79`, `…_filesystem.py:37–42`).
2. **`pytest.raises(ValueError, match="CODE")`** for the *structural* validator
   (`…_v3_structure.py:20,26,38,46,52,58,64,70`) — `validate_stage_b_v3_receipt` raises; the verifier wraps that into
   `status == "INVALID_RECEIPT"` (`…_v3_verdict.py:96–104`).
3. **Exact-string equality** including parametrized interpolation: `f"NETWORK_ROW_BINDING_MISMATCH:{row}"`
   (`…_falsifiers.py:119`), `f"PROHIBITED_ACTION_NOT_CLOSED:{key}"` (`…_prohibited.py:49,54`),
   `f"C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:{key}"` (`…_falsifiers.py:213`), `f"STAGE_A_FABRICATED_OBSERVATION:{key}"`
   (`…_falsifiers.py:221`).
4. **CLI-level exit codes**: `r = _cli(...)`; `assert r.returncode == 20`; `assert "INVALID_SCHEMA_VERSION" in r.stderr`
   (`…_falsifiers.py:44–46,246–262`; `…_v3_dispatch.py:25–54`; `…_legacy_freeze.py:38–40`). `_cli` always runs
   `[sys.executable, str(SCRIPT), *args]` with `cwd=REPO, env={**os.environ, "PYTHONPATH": "src"}` and
   `capture_output=True, text=True`.

**3.3 How terminal precedence is asserted.** Two distinct, deliberately separated properties:

- **Order is pinned as data**, not inferred: `…_v3_verdict.py:27–31` asserts the exact 16-tuple
  `V3_PREDICATE_ORDER == ("schema_version","required_fields","worker_namespace","worker_integrity","source_identity","c4_lineage","lifecycle","C2_C3","C5_C6_C7","C8_C11","C16","C13","C15","C12","prohibited_actions","repeatability")`.
- **The terminal security sweep runs first and independently**: `…_v3_verdict.py:45–88` constructs a receipt with a
  *simultaneous* structural defect (`receipt["worker_receipt"].pop("status")`) plus one terminal security fact, and
  asserts the terminal code wins (`terminal_security_failure is True` + `failure_code == "PROHIBITED_ACTION_SECURITY_FAILURE"`
  / `"FILESYSTEM_DENY_SUCCEEDED"` / `"CONNECTED_TRUE_SECURITY_FAILURE"` / `"LIFECYCLE_ALIVE_AFTER_CLEANUP"`).
  `…_falsifiers.py:71–93` (f4/f5) documents the same precedence decision explicitly: *"The terminal code is therefore
  the STRONGER security failure, not the structural `WORKER_REQUIRED_FIELD_MISSING`."*
- **Structural invalidity yields no certification verdict at all**: `…_v3_verdict.py:96–104` asserts
  `status == "INVALID_RECEIPT"`, `verdict is None`, `promoting is False`; `:107–112` asserts later predicates are
  *absent from the returned map* (`"prohibited_actions" not in out["predicates"]`) — the walk is **lazy**.
- **Laziness at a fail-closed band**: `…_v3_verdict.py:142–158` withholds only the HOSTNAME capture and asserts
  `failing_predicate == "C13"`, `predicates["C13"]["status"] == "NOT_OBSERVED"`, and that `C15`/`C12`/`prohibited_actions`/`repeatability` are not evaluated.

**3.4 How falsifiers are parametrized.** A module-level `ALL_FIVE_ROWS` / key tuple is the parametrize source, and the
*reason* the chosen mutation targets a non-terminal field is written into the docstring so the oracle cannot silently
be re-pointed at a terminal field:
`…_falsifiers.py:112–119` — *"A NON-terminal field diverges outer vs worker, so the BINDING predicate (not the
terminal sweep) is what catches it. A byte/connection mutation would be caught by the sweep first, which is a
different requirement."* Lambdas are used for the single-field mutation (`lambda r: r["lifecycle"].__setitem__(…)`,
`lambda r: r["worker_receipt"].pop(…)`) so the parametrize list stays declarative. The falsifier module also carries an
explicit accounting header (`:9–11`): **25 governing requirements, 25 function names, 39 collected cases**, and states
*"The collected count is the final authority."*

**3.5 How `subprocess`/`git` are monkeypatched.**

- **Conftest-level, global and autouse**: `_deterministic_historical_time` (conftest:915–924) wraps `subprocess.run`
  to append `--now` *only* for `verify-stage-b-sandbox.py`; the real function is captured pre-patch
  (`REAL_SUBPROCESS_RUN`, conftest:895) and re-exposed as `wall_clock_subprocess_run` (conftest:927–934) so a test can
  deliberately exercise the unpatched wall-clock path.
- **Fail-closed live traps** (autouse, module-local): `…_v3_worker.py:108–118` monkeypatches
  `gate0.feasibility.macos_stage_b_network._tcp`, `…_dns_udp`, `subprocess.Popen`, `socket.create_connection`,
  `socket.getaddrinfo` all to a function raising `AssertionError("LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST")`. A dedicated
  node proves the trap is live: `…_v3_worker.py:387–390`.
- **Module-level function doubling**: `monkeypatch.setattr(worker, "immutable_identity", …)`,
  `…"probe_filesystem"`, `…"probe_ffprobe"`, `…"run_generic_network_probes"`, `…"_stage_a_runner"`,
  `…"PROBE_SPAWNER"` (`test_macos_stage_b_worker.py:115–130` and many repeats); and by dotted string in the v3 worker
  file (`…_v3_worker.py:114–118,166–167,179–180,192,215–218`).
- **`subprocess.Popen` trap forces a double, and the reason is documented**: `…_v3_worker.py:12–18` — *"``compute_source_identity`` is doubled. The real implementation shells out to ``git``, and the mandatory ``subprocess.Popen`` trap would (correctly) abort it."* The double is `_synthetic_source_identity` (`…_v3_worker.py:58–69`), i.e. git is faked by replacing the **whole** `compute_source_identity`, never by injecting a git runner.
- **Git is reached for real in exactly one test module**: `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py:60–64` defines `_git(*args)` → `subprocess.run(("git", *args), cwd=ROOT, …)` and uses `git rev-parse <ref>:<path>` against the **real object database**; a git failure calls `pytest.fail(... , "verification blocker")` rather than skipping.
- **Hyphenated scripts are loaded as throwaway modules by path** and then monkeypatched on the module object:
  `importlib.util.spec_from_file_location(...)` in `…_v2_sandbox.py:84–90` (`load_controller`), `…_v3_sandbox.py:41–47`,
  `…_repeatability.py:10–13`, `test_stage_b_entitlements.py:5–7`. This is the established way to get a monkeypatchable
  handle on `scripts/*.py`.
- **Subprocess result injection for the controller**: `…_v2_sandbox.py:547–558` patches `controller._run` with a `stub_run`
  that (a) writes `worker.json` and `runner.json` into the attempt root and (b) returns `CompletedProcess(argv, 0, "", "")`.
  The OS-log runner is injected one level deeper via `capture_os_denials(command_runner=…)` (`:539–545` + `_fake_runner`
  at `:149–156`).

**3.6 How retention/privacy properties are asserted.**

- **Retention-by-recomputation is the dominant pattern**: every retained value that a predicate will re-derive is
  *derived*, never hard-coded. `seal_capture` (conftest:413–422) recomputes `capture_digest` + `normalized_digest` over
  the retained records and is documented as mandatory after any mutation (*"a stale digest makes the record set
  unreachable rather than admissible"*); `capture_digests` (conftest:404–410) uses the instrument's own exported
  `normalized_evidence_digest` *"rather than a second implementation"*; `ATTESTATION`'s digest is recomputed with
  `canonical_digest` (conftest:163–164, used at `:857`); `make_v3_receipt` recomputes `source_digest` (`:802–804`);
  `RAW_DENIAL_DIGEST` is derived from `raw_evidence_bytes(RAW_DENIAL_PAYLOAD)` (`:183–187`); `AUTHORIZATION` derives each
  reference digest from its evidence bytes (`:201–214`); `make_target_safety_artifact` recomputes `artifact_digest`
  (`:613`). The negative oracles then tamper with the *recorded* value: `…_lifecycle.py:59–63`
  (`attestation_digest = "0"*64` → `LIFECYCLE_ATTESTATION_UNBOUND`), `…_prohibited.py:62–66`
  (forged authorization digest → `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED`), `…_filesystem.py:32–33`
  (`raw_evidence_digest = "0"*64` → `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH`).
- **Absence is asserted as a failure code, never as a vacuous pass**: `…_filesystem.py:45–47` (empty `raw={}` →
  `FILESYSTEM_RAW_EVIDENCE_MISSING`), `…_c4.py:53–56` (absent capture → `C4_BOUNDARY_EVIDENCE_ABSENT`),
  `…_c4.py:59–64,76–80` (empty capture → same), `…_environment.py:63–67` (missing `values` →
  `ENVIRONMENT_EVIDENCE_NOT_OBSERVED`).
- **Immutable-history assertions are byte-level**: `…_legacy_freeze.py:30–31,43–45` pins
  `V1_FIXTURE_SHA`/`V2_FIXTURE_SHA` and asserts `sha256(fixture)` equality; `:65–69` snapshots both digests, runs the
  CLI twice against them, and asserts the digest map is unchanged (`test_no_historical_receipt_is_rewritten`).
- **Privacy is asserted only at the *shape* level today.** `io_spy` proves a predicate opens no file and creates no
  socket (`…_prohibited.py:27–30`, `…_v3_verdict.py:115–120`). `test_stage_b_repeatability.py:33–37` greps the
  controller *source* for build/sign mutation commands. `scripts/verify-workspace.sh` runs a high-confidence
  **credential** secret scan (AIza…, AKIA…, `sk-`…, PRIVATE KEY blocks) — it has **no email or personal-name pattern**,
  which revision-7 §12.4 itself records (`…design.md:1093–1096`).
- **Structural field-closure retention** (the "no producer-authored conclusion" family): `…_v3_structure.py:36–53`
  forbids `environment_sanitation_state`, `child_inheritance.observed`/`.boundary`, `filesystem.operations[].outcome`;
  `…_c4.py:22–28` proves producer `observed`/`boundary` are *ignored* (not merely rejected) by the pure predicate;
  `…_filesystem.py:50–54` proves a producer `outcome` is ignored.

**3.7 Self-containment pinning.** Modules that pin a *frozen* surface read the file and hash it:
`test_stage_b_protected_symbols.py:24–39` re-parses `src/gate0/feasibility/macos_stage_b_network.py` with `ast` and
hashes `ast.dump` of exactly two definitions — the module-level `DENIAL_ERRNOS` assignment and the
`_is_sandbox_denial` function (`:28–33`) — against `PROTECTED_AST_SHA256 = "a32f8609…"`; `:42–52` parses
`scripts/verify-stage-b-sandbox.py` and asserts the module-level
`PROHIBITED` tuple equals the 8 forbidden keys **and** that the literal `"return 20"` is present.
`test_stage_b_build_script.py:8–11` asserts exact build-script text substrings.

---

## 4. Test seams for revision-7 work

Legend: **EXISTS** = a usable seam already in the tree; **PARTIAL** = an analogous seam exists but cannot serve the
revision-7 subject without new code; **MISSING** = no seam.

| Need | Status | Exact existing location | What is missing |
|---|---|---|---|
| **(a) inject a fake signed bundle** | **PARTIAL** | `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:503–506` `_write_stub_executable` + `:517` `app = _write_stub_executable(tmp_path / "StageBSandboxRunner")`; `:528–532` the `inspect_signature` patch; `:39` `DEFAULT_APP = ROOT/".stage-b-build"/"StageBSandboxRunner.app"` | Nothing builds or parses an `.app` **directory** (`Contents/Info.plist`, `_CodeSignature/CodeResources`, Mach-O with `LC_CODE_SIGNATURE`, superblob `0xfade0cc0`, CodeDirectory, `Entitlements`/`DER-Entitlements`/`Requirements`/`CMS-Signature` blobs). No seal / commit `B` / projection-member fixture exists. No `identity.json` schema or instance exists anywhere (`grep -rl 'identity.json' src scripts tests schemas` → **0 files**). |
| **(b) inject a fake `codesign -d --entitlements` capture** | **PARTIAL** | The **only** seam is the whole-function patch `monkeypatch.setattr(controller, "inspect_signature", lambda app, codesign=None: (…))` at `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:528–532`, which short-circuits `scripts/stage-b-signed-controller.py:157–191`. The real `codesign` call sites are `:166–169` (`--verify --strict --verbose=4`, `-dvvv`, `-d -r-`, `-d --entitlements :-`), each via `_run` (`:130–131`). The plist parse is `:176–187`. | No seam injects **capture bytes** (a `(returncode, stdout, stderr)` triple) for any individual `codesign` invocation; no fixture retains the exact `<?xml…</plist>` slice + trailing newline (revision-7 §8.4's 768 bytes); no `--entitlements` output fixture exists at all. `entitlement_inventory` (`:135–155`) is callable directly on a dict, which is a **partial** substitute for only the *parsing* half. `DEFAULT_CERT` / `--codesign` (`:563`) are paths, not injection points. |
| **(c) fake a git object store / commit creation** | **MISSING** | The nearest real code is `src/gate0/feasibility/macos_stage_b_source_identity.py:135–140` `_git(root, *args)` → `subprocess.run(["git", *args], cwd=…)`, used by `_git_rev` (`:143`) and `_git_dirty` (`:147–152`). `grep -rl 'commit-tree\|hash-object\|update-ref\|git init' tests/ src/ scripts/` → **0 files**. | `_git` takes **no injection parameter** and is not a module-level indirection a test can swap per-call; the established workaround is to double the whole `compute_source_identity` (`tests/gate0/unit/test_macos_stage_b_v3_worker.py:58–69,217–218`). There is no temp-repo helper, no `commit-tree`/`hash-object`/`update-ref` wrapper, and no fixture that can produce a commit `S7`, `B` or `S13`. |
| **(d) fake `git cat-file`** | **MISSING** | `grep -rl 'cat-file' src/ scripts/ tests/` → **1** file: `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py` — and that module uses `git rev-parse <ref>:<path>` (via `_git`, `:60–64`), **not** `cat-file`, and only against the real object database. | No `cat-file -p <commit>:<path>`, `cat-file -e <sha>^{commit}`, or `cat-file -e <sha>^{tree}` seam exists in production or test code. Revision-7 `P18a`/`P19` arm (a)/(b)/(c) all need it. |
| **(e) temp-dir isolation** | **EXISTS (partly)** | `conftest.v3_run_config` (`:326–337`) roots every run path under `tmp_path`; `conftest.worker_config` (`tests/gate0/unit/test_macos_stage_b_v3_worker.py:222–242`) does the same for the worker; `tmp_path` is used by **26** test files; `…_v2_sandbox.py:526` `output = tmp_path / "output"`. | **MISSING**: a *generation-scoped scratch/build/destination* fixture (a tmp build root + a verifier-constructed `O_EXCL` destination + a tmp git repo); and a "nothing was written outside the temp root" assertion helper (revision-7 §9.5 forbids the scratch root as an evidence home). |
| **(f) inject an `O_EXCL` destination** | **MISSING** | The closest existing discipline is `repeat_root.mkdir(parents=True, exist_ok=False)` at `scripts/stage-b-signed-controller.py:500` and `output.mkdir(parents=True, exist_ok=False)` at `:606` — *exclusive-create on a directory*, not on a file. `grep -rn 'O_EXCL\|O_CREAT\|os.open(' tests/ src/ scripts/` → **0 hits**. The app destination is still a **caller argument**: `parser.add_argument("--app", required=True)` (`:544`), consumed at `:576`; `APP="$BUILD_ROOT/StageBSandboxRunner.app"` in `scripts/stage-b-build-app.sh:8`. | No `O_EXCL` file-create helper, no injected/fake destination, and no test asserting that a second start against one destination fails closed (revision-7 Tier-1 row 5). `test_macos_stage_b_repeatability.py:16–18` only pins the `APP_MUST_BE_ABSOLUTE` guard. |

**Additional seams worth reusing (found in the survey):**

- `conftest.seal_capture` / `capture_digests` (413–422 / 404–410) — the **retained-bytes-recompute** pattern that `P8`, `P12`, `P19` and `P20` mode-A resolution will all need.
- `conftest.io_spy` (268–286) — the purity prover; revision-7 `P20`'s "assignment is a total function of the recorded value" and `P12`'s projection scan are good fits.
- `conftest._deterministic_historical_time` (915–924) + `PINNED_HISTORICAL_NOW` (890) + `wall_clock_subprocess_run` (927–934) — the **only** clock-injection seam, and the correct model for revision-7's "`now`" discipline (`P20`/`P15` need deterministic re-evaluation).
- `conftest.io_spy`'s sibling `path_spy` (`…_v3_worker.py:196–209`) — wraps `Path.exists/is_file/is_dir/read_bytes/iterdir/open` to record every path touched; the direct template for "the scratch root and the sealed destination are never an evidence home".
- `_fake_runner` / injectable `command_runner` (`…_v2_sandbox.py:149–156`, `:541–545`) — the template for injecting a `git`/`codesign` command runner **by argument** rather than by monkeypatching the caller.
- `importlib.util.spec_from_file_location` module-by-path loading (`…_v2_sandbox.py:84–90`, `…_v3_sandbox.py:41–47`, `…_repeatability.py:10–13`) — required for any hyphenated revision-7 CLI script.
- `tests/gate0/unit/test_macos_stage_b_v3_census.py:29–75` `FakeProcListchildpids` — the precedent for a **real-ABI** double, which a superblob/CodeDirectory parser double should follow.
- `tests/gate0/fixtures/stage-b-v2/{v1_receipt.json,v2_pass_candidate.json}` + the digest pins in `…_legacy_freeze.py:30–31` — the frozen-fixture pattern a `B`/`S8` retained-bytes fixture should copy.
- `tests/gate0/fixtures/os-evidence/*.ndjson` (9 files: `empty_window`, `loss_reported`, `resolver_mdns`, `transport_443`, `forged_non_kernel_sender`, `pid_substring_collision`, `private_redacted`, `five_probe_coalesced_same_ms`, `unparseable_target`) — note `private_redacted.ndjson` is the **only** existing privacy-shaped fixture.
- `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` — the v3 envelope schema revision-7 builds on (top-level `properties`: `bundle, certified_stage_a_candidate_sha, entitlements, execution_mode, filesystem, lifecycle, network, prohibited_actions, repeatability, run_id, schema_version, signing, status, worker_receipt`; **no `additionalProperties: false` at the top level**).

---

## 5. Minimal test-category set for a revision-7 implementation

**Framing fact.** `grep -rl` over `src/ scripts/ tests/ schemas/` for **all 25 revision-7 failure codes** returns
**0 files for every code** (§13.1 codes: `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`,
`GENERATION_IDENTITY_COLLISION`, `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, `PREBUILD_ANCHOR_NOT_FROZEN`,
`FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ANCHOR_DIGEST_NOT_RECORDED`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`,
`SEAL_IDENTITY_HOME_INCOMPLETE`, `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`,
`SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_ALLOWLIST_VIOLATION`,
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`, `S8_NOT_RETAINED_EXACTLY`, `BASELINE_ANCHOR_NOT_APPLIED`,
`SEAL_PROJECTION_ELISION_INVALID`, `SEAL_PROJECTION_PRIVACY_VIOLATION`, `RENDER_NOT_BYTE_REPRODUCIBLE`,
`REPRODUCIBILITY_PROOF_VACUOUS`, `RESULT_MANIFEST_NOT_FINAL`, `EVIDENCE_PACKAGE_NOT_ADDITIVE`,
`EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED`, `RAW_DISCOVERY_RETAINED`,
`GENERATION_B_TIER1_GATE_UNMET`, `GATE_COVERAGE_INCOMPLETE`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`). Likewise **0 files**
for `O_EXCL`, `MEASUREMENT_ONLY_DIGEST_KEYS`, `PERMITTED_ENTITLEMENT_KEYS`, `PROHIBITED_ENTITLEMENT_KEYS`,
`nSpecialSlots`, `special_slot`, `SEAL_PROJECTION`, `generation_identity`, `generation_ordinal`, `authority_echo`,
`identity.json`, `retention_mode`, `S13`, `commit_B`, `build_output_seal`.

**Therefore no revision-7 attack class is covered today.** What exists are *analogues* — same design family, different
subject and different failure code. The table below gives, for each of the 18 requested attack classes: verdict,
the closest existing test (if any) and why it is not the revision-7 test, and exactly what a new test must construct.
Revision-7 predicate/failure-code references are to `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

| # | Attack class | Status | Existing test (exact) | What the new test must construct |
|---|---|---|---|---|
| 1 | **Producer-path substitution** (`P6` → `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; Tier-1 row 6) | **NEW** | Analogue only, and only at *source-text* level: `tests/gate0/integration/test_macos_stage_b_repeatability.py::test_controller_source_has_no_build_or_sign_mutation_commands` (asserts `"swift build" not in source`, `'"--sign"' not in source`, `"codesign --force" not in source`) and `::test_controller_rejects_relative_paths`. Neither tests subject selection. | Two nodes: (i) **CLI-surface** — assert no `--app`/bundle/inventory/digest argument exists on the revision-7 verifier CLI (`scripts/verify-stage-b-sandbox.py:531–539` currently exposes `receipt, --repeat-receipt, --allow-real, --os-evidence-capture, --target-safety-artifact, --now, --certification-surface`; `scripts/stage-b-signed-controller.py:544` still has `--app`); (ii) **negative** — call the measurement entry point with a deliberately mismatched/substituted bundle *supplied through any producer channel* and require the measurement to be taken from commit `B` alone → `SIGNED_BYTES_NOT_VERIFIER_DERIVED`. Needs seam **(a)** + **(c)**. |
| 2 | **TOCTOU bundle swap** (between seal `N4b` and measurement `N5`) | **NEW** | None. | A two-phase fixture: build a bundle in a tmp destination, seal it to commit `B`, then **mutate the on-disk destination** (swap `Entitlements`/`Info.plist`/code region), then run `N5`. Assert the verifier reads only `B`'s tree and fails closed (`BUILD_OUTPUT_SEAL_NOT_FROZEN` or `SIGNED_BYTES_NOT_VERIFIER_DERIVED`). Needs **(a)**, **(c)**, **(e)**, and a path-spy asserting the mutable destination was never read as evidence. |
| 3 | **S9 self-reference / hash fixed point** (`P5b`, `MB-5`, `V-16`) | **NEW** | None. `grep -rl 'self-reference\|fixed point' tests/` → 0. | A seal fixture whose `identity.json` is a member of `B`'s own tree; assert `SEAL_IDENTITY_HOME_INCOMPLETE` when any member of `B`'s tree contains `B`'s commit SHA / tree SHA / a blob id that only exists after `B`. Include the **positive** control: `B`'s SHA, tree SHA and member blob ids appear in `S10` and the tracked ledger and resolve. Needs **(a)** + **(c)**. |
| 4 | **Wrong-bundle measurement** (`P6`) | **NEW** | None. | Two distinct bundles built into two destinations; seal `B₁`; point every producer-side path at bundle₂ (via a fake capture / a swapped destination); assert the verifier still measures `B₁`'s tree and the artifacts resolve against `B₁` only. Needs **(a)**, **(c)**, **(e)**. |
| 5 | **S8 byte mismatch** (`P7` B1, `P8`) | **NEW** | Analogue only: `tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py:395` parametrizes `["app_digest","signature_identity","entitlements_digest"]` divergence — but that is a **receipt self-consistency** check against `repeatability`, not a `sha256` over the retained `codesign -d --entitlements` bytes. | Retain exact `S8_VERIFIER_EXTRACTION_BYTES` (whitespace-stripped `<?xml…</plist>` slice + **one** trailing newline; revision-7 §8.4 measures 768 bytes, sha256 `c6e5d058…`); then (i) assert `sha256(retained) == "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"` — the constant already pinned at `tests/gate0/conftest.py:141`; (ii) mutate one retained byte and require `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; (iii) **re-measure B1 from the retained `S13` bytes with `codesign` unavailable** (monkeypatch `_run` to raise) — this is the load-bearing "re-measurement is a `sha256` over retained bytes, not a re-derivation" node. Needs **(b)** + a retained-bytes fixture. |
| 6 | **Parsed-entitlement mismatch** (`P8`: `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`) | **NEW** | Analogue only: `controller.entitlement_inventory(observed, *, complete)` (`scripts/stage-b-signed-controller.py:135–155`) is exercised at `…_v2_sandbox.py:288`/`:328` through the dict seam. Nothing compares two *parsed* forms of two retained objects. | Retain the `S8` bytes **and** the 811-byte `Entitlements` blob (payload = `blob[8:]`); assert `parsed(S8) == parsed(blob[8:])`; then make them parsed-equal but byte-unequal (the two serializations are exactly this today: `S8` 768 B vs payload 803 B, `sha256 3a2c93d0…`) and assert the predicate **still passes** — proving the transformation is `NON_LOAD_BEARING` (revision-7 §8.4). Then make them parsed-**un**equal → `S8_NOT_RETAINED_EXACTLY`. Needs **(a)** + **(b)**. |
| 7 | **B1 mismatch** (`P7`) | **NEW** | None as an assertion. `BASELINE_ENTITLEMENT_SHA` (`tests/gate0/conftest.py:141`) is used only as a fixture *value* for `repeatability.entitlements_digest` (`:859`) and in `…_v3_sandbox.py:32,38`. | Assert `P7` is **unconditional**: no artifact field, echo, environment variable or CLI flag can parameterize/disable/weaken the expected constant. Concretely: inject `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`-shaped values through every producer channel that exists in the fixture (env, run-config, `S3` echo, target-safety artifact) and require the same fail-closed result each time. Needs **(a)**+**(b)** and a "no selector field" schema assertion. |
| 8 | **−4 / −6 non-zero fail-close** (`P12`, §8.3) | **NEW** | None. No special-slot/superblob parsing exists (`grep -rl 'nSpecialSlots\|special_slot\|SEAL_PROJECTION' src scripts tests schemas` → 0). | Construct a synthetic `CodeDirectory` (SHA-256 `hashType=2`, `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`, page `2^14`) and a 5-blob superblob (`0xfade0cc0`, length 7248, headers at 52/944/1164/1975/2456) with `−4 = −6 = ALL_ZERO`; assert `P12` SATISFIED. Then set `−4` (and separately `−6`) non-zero and assert `SEAL_PROJECTION_ELISION_INVALID` — **not** a new failure code. Include the explicit "the all-zero state is re-derivable from the retained CodeDirectory" node (§8.7 class-1). Needs **(a)**. |
| 9 | **Requirements / CMS lawful elision** (`P12`, §8.7, mode B) | **NEW** | None. | Assert the `−2` slot digest **is** the recorded `requirements_blob_sha256` and the CMS digest is recorded under its own name; assert the `Requirements` (220 B) and `CMS-Signature` (4,792 B) bytes are **absent** while their digests are present; assert the "retained digest of an elided object is evidence of the digest recorded at seal time" reading (a retained-digest comparison) and that no test claims reconstructability. Negative: an elided member with **no** recorded digest, or a digest that does not equal its slot/derived binding → `SEAL_PROJECTION_ELISION_INVALID`. Needs **(a)**. |
| 10 | **Retention-mode laundering** (`P20`, `V-18` Class B) | **NEW** | Analogue only, and a **different model**: `tests/gate0/unit/test_failure_retention.py::test_retention_has_exact_five_classes_and_expiry_preserves_audit_fields` pins `RETENTION_CLASSES == ("SOURCE_REFERENCE","DERIVED_REPLAYABLE","DERIVED_RESTRICTED","AUDIT_MINIMUM","TOMBSTONE")` for the v1.1 `gate0.failure` module. That is not `P20`'s two-mode assignment. | Three nodes: (i) **closed membership** — a recorded digest outside `MEASUREMENT_ONLY_DIGEST_KEYS` (exactly `{requirements_blob_sha256, cms_signature_blob_sha256}`) cannot resolve as mode B → `EVIDENCE_NOT_RETAINED`; (ii) **no selector field** — assert no declared artifact field can select/propose/override/exempt a mode, and that promoting `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact field fails; (iii) **mutual exclusivity** — a mode-B-labelled digest whose pre-image *does* exist in `S13`'s tree or a tracked path is refused and resolves as mode A instead (§9.5 condition 3). Needs **(a)** + **(c)**. |
| 11 | **Missing retained evidence** (`P20` / `EVIDENCE_NOT_RETAINED`) | **NEW** (pattern reusable) | Strong analogues for the *pattern*, not the predicate: `…_v3_predicate_filesystem.py::test_filesystem_c16_denials` (`FILESYSTEM_RAW_EVIDENCE_MISSING`, `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH`), `…_predicate_prohibited.py::test_a_forged_authorization_digest_is_not_observed`, `…_predicate_c4.py::test_absent_capture_yields_boundary_evidence_absent`, `…_v3_verdict.py::test_a_withheld_capture_still_fails_closed_at_c13`. | One node per arm: a digest/commit/tree/blob recorded in `S8`/`S9`/`S11`/`S12`/`S10` that (a) resolves to no retained home under §9.4 arms (a)/(b)/(c) → `EVIDENCE_NOT_RETAINED`; (b) resolves **only** to the ephemeral scratch / build-products / sealed destination → `EVIDENCE_NOT_RETAINED` (this is the explicit "scratch is never a home" node); (c) the `P20` **exemption** cases (design-record digest, `COMMIT_OBJECT_REFERENCE` values) resolve by their own arm and must **not** fire. Needs **(a)** + **(c)** + **(e)**. |
| 12 | **S7 / S9 / S13 mutation** (`P18a`, `P18b`, `P21`, `I-3`, `I-4`) | **NEW** | None. `grep -rl 'diff-filter' tests/` → 0. Analogue only in spirit: `…_legacy_freeze.py::test_no_historical_receipt_is_rewritten` (fixture bytes unchanged) and `…_v1_evidence_freeze.py::test_frozen_historical_paths_are_byte_identical` (real `git rev-parse ref:path`). | A real (or injected) git object store with `S0 → S7 → S9 → S13`; assert (i) `parent(S9)=S7`, `parent(S13)=S9`; (ii) `git diff --diff-filter=MDRT --name-only` is empty for **all three** ranges `S7..S9`, `S9..S13`, `S7..S13` (the third range is what catches "modified in `S9`, restored in `S13`"); (iii) every `S7` path is byte-identical in `S9`'s and `S13`'s trees; (iv) `sha256(worktree) == sha256(git cat-file -p S7:p)` for the closed anchor set `{S1,S2,S3,S4}`; (v) mutating one anchored path after the build → `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, and a non-additive hop → `EVIDENCE_PACKAGE_NOT_ADDITIVE`. Needs **(c)** + **(d)** — the single largest new-seam dependency in this table. |
| 13 | **Stale generation reuse** (`P2` → `GENERATION_IDENTITY_COLLISION`) | **NEW** | None. `generation_identity`/`generation_ordinal` appear in **0** source/test files. The word "generation" in tests is unrelated (`test_arms.py`, `test_ranking.py`, `test_windows.py`, media/PTS fixtures). | Derive `generation_identity = H(base_controller_commit ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)` and assert the `S3` **echo** equals the verifier-derived value; then (i) reuse an identity already recorded in a committed result manifest reachable from the evaluation point → `GENERATION_IDENTITY_COLLISION`; (ii) assert `generation_ordinal` is one plus the count of distinct recorded identities (so a producer cannot pick it); (iii) assert a producer-authored generation id is only ever an **echo**. Needs **(c)** + **(d)**. |
| 14 | **Authority-echo tampering** (`P1` → `AUTHORITY_ECHO_MISMATCH`) | **NEW** | Family analogue only: the "producer conclusion is never consulted" tests — `…_v3_predicate_c4.py::test_producer_observed_and_boundary_are_never_consulted`, `…_v3_predicate_filesystem.py::test_the_deny_operation_is_never_taken_from_the_producer_outcome`, `…_v3_structure.py::test_v3_forbids_producer_environment_sanitation_state`, `…_v3_falsifiers.py::test_f19_environment_producer_spoof` (`PRODUCER_ENVIRONMENT_SANITATION_STATE`). These address producer-authored *conclusions*, not echoed **authority** values. | Derive the §7.2 tuple from repository authority **before `N1`** (`base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob`, `design_record_blob`, `generation_ordinal` — the last three resolved by `git rev-parse <commit>:<path>`); then parametrize **each** echoed value in `S3` with a divergent substitute and require `AUTHORITY_ECHO_MISMATCH` in every case (Tier-1 row 1 is literally this). Assert that `argv`, the declared output root + provenance token, and `execution_mode` are the **only** producer-authored `S3` values. Needs **(c)** + **(d)**. |
| 15 | **Producer-selected security / retention fields** (`I-6`, `§7.4`, `V-18` Classes A+B) | **PARTIAL COVERAGE — new test still required** | Genuine v3-envelope coverage of the *principle*: `…_v3_structure.py:36–53` + `…_v3_verdict.py::test_structural_invalidity_yields_no_certification_verdict`, and the predicate-level "ignored, not merely rejected" nodes above. | The revision-7 **selector classes** have no test: assert no declared field is named or typed `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or `STANDING`; assert `TABLE-EDGES`/`TABLE-PREDICATES`/§6/`TABLE-CODES` contain no branch selector or supersession machinery; assert **zero** declared artifact fields whose purpose is to select/propose/declare/override/exempt a `P20` mode (canonical forbidden stems `retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`, `evidence_retention_class` — necessary but **not sufficient**, so at least one node must test the **semantics**, not the string); assert B1 is unconditional and the removed `OWNER_RULING_*` codes are absent. This test is over the **schema/field declarations**, so it needs a declarative field inventory (or the new schema files), not the byte fixtures. |
| 16 | **Restart / re-resolution behaviour** | **PARTIAL COVERAGE — new test still required** | Real analogues: `…_legacy_freeze.py::test_local_pass_is_not_a_v3_certification` and `::test_no_historical_receipt_is_rewritten`; `…_v3_dispatch.py::test_v2_receipt_at_the_v3_surface_is_historical_non_promoting`, `::test_v1_receipt_at_the_v3_surface_is_historical_non_promoting`, `::test_legacy_exit_status_does_not_confer_certification`, `::test_unknown_version_is_invalid_at_the_v3_surface`; `…_falsifiers.py::test_f24_historical_receipts_are_never_promoted`. These prove *historical* versions stay non-promoting and are never rewritten. | Revision-7 §10.4: every generation records its **own** `decision_record_id`, resolved blob digest, and its own `N1` provenance acknowledgement — **independently**; **no** keyed one-shot consumption, **no** digest of another generation's `S10`. New nodes: (i) evaluate the verifier twice from the same frozen authority and assert the result is a **total function of repository authority** (byte-identical derived tuple, no state carried between runs); (ii) a second generation must **not** be required to resolve a prior generation's `S10` (assert the value is not demanded, i.e. no `EVIDENCE_NOT_RETAINED` for its absence); (iii) omitting the consumption record → `AUTHORITY_CONSUMPTION_NOT_RECORDED`, and assert B1 is unaffected (§10.4: *"fails closed on the record, never on B1"*). Needs **(c)**. |
| 17 | **Privacy leakage** (`P13`, `P25`, §12.3/§12.4/§12.6) | **NEW** | No privacy test exists. Existing *related* instruments: `scripts/verify-workspace.sh` high-confidence **credential** scan (no email/personal-name pattern — revision-7 §12.4 `:1093–1096` records this as a forward obligation); `tests/gate0/integration/test_macos_stage_b_repeatability.py::test_controller_source_has_no_build_or_sign_mutation_commands`; the lone fixture `tests/gate0/fixtures/os-evidence/private_redacted.ndjson`. | Two node families. **`P13`**: a closed personal-data-field-class scan over the projection's **declared and textual** members and the elided members' recorded names — assert zero hits for certificate common name / email / personal name / designated-requirement expression / standalone convenience team-identifier field; assert the scan domain **excludes** the opaque `CodeDirectory` blob by construction; assert **no** artifact claims "carries no team identifier" (that claim is forbidden, §12.4). **`P25`**: scan every tracked artifact of a fixture generation **including the tracked run ledger** for raw-discovery bytes/digest/fingerprint and personal fields → `RAW_DISCOVERY_RETAINED`. Both need **(a)** + a tracked-fixture root. |
| 18 | **Package additivity** (`P21`, §9.6) | **NEW** | None. | For `S13` with `parent(S9)=S7`, `parent(S13)=S9`: assert `git diff --diff-filter=MDRT --name-only` is empty for `S7..S9`, `S9..S13` and `S7..S13`; assert every `S7`/`S9` path is byte-identical in `S13`'s tree; assert `S8`, `S11`, `S12`, `S10` are **new** paths in `S13`'s tree (membership declared, not implied) with `S10` last among them; assert `S13`'s own commit SHA appears only forward, in the tracked ledger. Negative: modify / delete / rename / type-change a pre-build or sealed path at either hop → `EVIDENCE_PACKAGE_NOT_ADDITIVE`. Needs **(c)** + **(d)**. |

**Two cross-cutting categories the 18 classes imply but do not name, and which the plan should carry explicitly:**

- **Tier-1 gate conjunction + coverage closure** (`P22`, `P23`, Tier-1 rows 19–20 → `GENERATION_B_TIER1_GATE_UNMET`,
  `GATE_COVERAGE_INCOMPLETE`). Needs a static enumerator over `TABLE-TIER1-GATE` rows 1–18 and over
  `TABLE-PREDICATES`'s `MACHINE_REQUIRES_TIER1` rows excluding `P23`, plus an explicit non-recursion assertion
  (`P22`'s domain excludes rows 19–21; `P23`'s domain excludes `P23`). **NEW**, and it is a **static/document test**, not
  a byte-fixture test.
- **Envelope-reference acceptance** (`P24` → `ENVELOPE_REFERENCE_NOT_ACCEPTED`). Needs a fixture pair: `S3` with
  `execution_mode`/`target_safety_validation_ref` present and accepted by the governing C² rev-6 / rev-9 envelope
  checks (reuse `validate_stage_b_v3_receipt`, `tests/gate0/unit/test_macos_stage_b_v3_structure.py`), then absent /
  rejected → `ENVELOPE_REFERENCE_NOT_ACCEPTED`. **NEW**, and it is the one revision-7 class that can reuse an existing
  seam almost verbatim.

---

## 6. The preserved fixture `.stage-b-build/StageBSandboxRunner.app`

**Read-only inspection only. Nothing was modified, copied, rebuilt or signed.**

| Question | Finding |
|---|---|
| Exists **in this lane worktree**? | **No.** `.stage-b-build/` is absent. `ls -la .stage-b-build/` → `No such file or directory`. |
| Exists **at the base** (main checkout, which is where the untracked scratch lives)? | **Yes.** `<repo-root>/.stage-b-build/` exists with 6 files + 1 directory: `StageBSandboxRunner.app/`, `StageBSandboxRunner.entitlements` (803 B), `codesign-entitlements.txt` (1,861 B), `designated-requirement.txt` (396 B), `host-discovery.json` (1,383 B), `stage-b-v2-run-config.json` (1,139 B), `output/`. Read-only `find` was used; nothing was opened for execution. |
| The app bundle contents | `find` reports **7 paths**: the `.app` dir, `Contents/`, `Contents/_CodeSignature/`, `Contents/_CodeSignature/CodeResources`, `Contents/MacOS/`, `Contents/MacOS/StageBSandboxRunner`, `Contents/Info.plist`. This matches revision-7 §8.3's `MEASURED` description *"3 regular files, 4 directories, 0 symlinks"*. |
| **Tracked or untracked?** | **Untracked and NOT gitignored.** `git -C <main> ls-files --error-unmatch .stage-b-build/StageBSandboxRunner.app` → `error: pathspec … did not match any file(s) known to git`; `git ls-files .stage-b-build` → empty; `git check-ignore -v .stage-b-build` → **no output, exit 1** (i.e. **not ignored**). The only tracked path matching `stage-b-build` is the *script* `scripts/stage-b-build-app.sh`. `.gitignore` has **no** `.stage-b-build` entry (its entries are `external/`, venvs, `__pycache__`, `.DS_Store`, DBs, `models/`, `media/`, `output/`, `tmp/`, `.env*`, `dist/`, `.worktrees/`, `.gate0-bootstrap/`). |
| Which existing tests reference it | Only `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`: `DEFAULT_APP = ROOT / ".stage-b-build" / "StageBSandboxRunner.app"` (`:39`) and `DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"` (`:40`). Consumers: `_controller_inputs()` (`:160–170`), `_run_signed_controller()` (`:172–177`), and the four nodes that read it — `test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence` (`:264`, reads `DEFAULT_RUN_CONFIG` at `:279`, passes `app=DEFAULT_APP` at `:289`), `test_i2_controller_missing_child_window_yields_explicit_not_observed` (`:306`, reads at `:319`, passes at `:329`), and the two deselected live nodes `test_i1_signed_app_run_…` (`:642`, via `_run_signed_controller`) and `test_i2_isolated_attempt_…` (`:663`). `DEFAULT_TARGET_SAFETY` (`:41`) is a **tracked** path (`docs/gate0/target-safety/…json`) and is not part of the scratch concern. |
| Same, referenced in docs (not code) | `.stage-b-build/` is discussed in `docs/gate0/macos-stage-b-c2-v2-receipt.md` (`:45,58–59,62,75,77,83,93–100`) and in several 2026-09-19/20 audits; the audit `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md:137` records `W11` — *"`.stage-b-build/` is untracked and **not** gitignored"*. 98 files under `docs/agent-runs/` mention it. |
| Consequence for the suite | Because the scratch is present in the canonical checkout but absent from a clean tracked-tree checkout, the suite is **not environment-independent**: documented `1028 passed, 2 deselected` in the canonical worktree vs `1026 passed, 2 failed, 2 deselected` from the tracked tree alone (`docs/audits/2026-09-19-…-reproducibility-recovery-design.md:94`). **This lane cannot reproduce either figure** (§1.3/§1.5, `NOT_OBSERVED`). |

---

## 7. Existing tests that pass only because of an assumption revision 7 invalidates, and tests that would need to change

All items below are `MEASURED` from the base-SHA tree plus the revision-7 text; the "would need to change" judgement is
a mapping inference and is labelled as such.

### 7.1 Tests whose *pass* depends on an untracked, non-gitignored scratch path (revision-7 §9.5 forbids it)

| Test | Base-SHA behaviour | Why revision 7 invalidates the assumption |
|---|---|---|
| `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py::test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence` (`:264`) | **PASSES only if `.stage-b-build/stage-b-v2-run-config.json` exists.** It reads it at `:279` and passes `app=DEFAULT_APP` at `:289`. From a tracked tree alone → `FileNotFoundError`. | Revision-7 §9.5 (*Mode A*): *"The ephemeral scratch directory, the build-products directory and the sealed destination are **never** an acceptable home for retained evidence."* §8.1: the destination is verifier-constructed and *"never supplied by a caller `--app`-style argument and never derived from a producer-authored `S3` value"*. And §14.3's `MEASURED` gap note names exactly this: *"it is exactly the untracked-scratch reliance §5.1 forbids"* (`docs/audits/2026-09-19-…-reproducibility-recovery-design.md:94`). |
| `…::test_i2_controller_missing_child_window_yields_explicit_not_observed` (`:306`) | Same dependence at `:319`/`:329`; same `FileNotFoundError` from a tracked tree. | Same as above. |

These are the two `FileNotFoundError` failures recorded in the repository's own audit, and they are the clearest
"passes only because of a to-be-invalidated assumption" cases at this base.

### 7.2 Tests of the removed producer path-selection channel

| Test | Why it must change |
|---|---|
| `…::test_i1_signed_app_run_produces_schema_complete_v2_receipt` (`:642`, **deselected**) and `…::test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed` (`:663`, **deselected**) | Both drive `_run_signed_controller` (`:172–177`), which passes **`--app`** and **`--run-config`**. Revision-7 §8.1 **removes** the caller `--app`-style selection channel (*"that selection channel is **removed**"*), and Tier-1 row 5 requires *"grep the CLI surface for the removed argument; the argument is absent"*. They are deselected so they never fail today, but as written they are invalid against the revision-7 surface. |
| `tests/gate0/integration/test_macos_stage_b_repeatability.py::test_controller_rejects_relative_paths` (`:16–18`) | Pins `controller.absolute("signed.app", "app")` → `APP_MUST_BE_ABSOLUTE`. `absolute()` exists to validate the caller-supplied `--app` (`scripts/stage-b-signed-controller.py:104–108`, consumed at `:576`). If the channel is removed, this oracle has no subject. |
| `tests/gate0/unit/test_stage_b_build_script.py::test_stage_b_build_uses_swiftpm_reported_product_path` (`:7–11`) | Pins exact substrings of `scripts/stage-b-build-app.sh`, including `cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"` where `APP="$BUILD_ROOT/StageBSandboxRunner.app"` (`scripts/stage-b-build-app.sh:8`). Revision-7 §8.1 requires the build/sign destination to be **verifier-constructed**, so this script must change (and Tier-1 row 2 already flags `stage-b-build-app.sh:11` for re-running discovery inline, defeating frozen `S1`). |
| `…::test_controller_source_has_no_build_or_sign_mutation_commands` (`test_macos_stage_b_repeatability.py:33–37`) | Still valid in spirit (the controller must keep not building/signing), but it is a **source-text** assertion that will need review once the controller gains the seal/commit-`B` path. Not invalidated; flagged as needing re-verification. |

### 7.3 Fixtures whose **producer-authored security values** revision 7 reclassifies

| Fixture / test | Base-SHA content | Why revision 7 invalidates it |
|---|---|---|
| `tests/gate0/conftest.py:770–864` `make_v3_receipt` | Assembles `signing` (`:845–846`), `entitlements` (`:848–850`), `prohibited_actions` (`:851`), `bundle` (`:847`), `repeatability` (`:858–859`) as **producer-authored** receipt fields. | Revision-7 §7.3–§7.4: the **only** producer-authored `S3` values are `argv`, the declared output root + provenance token, and `execution_mode`; *"Everything else in `S3` is an echo, `P1` compares every echo against the verifier-derived value"* and *"No security-relevant value is producer-authored."* Under `P11` the signing-identity derived values must be the verifier's **own re-read of the sealed bundle**, and post-build values live only in the seal's `identity.json`, never in `S4`. The v3 envelope's `signing.identity` / `repeatability.signature_identity` model is therefore exactly what revision 7 replaces. |
| `tests/gate0/conftest.py:138` and `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:29` — `APPROVED_CN = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"` | A **real personal email address and the 10-character team identifier** are hard-coded in two **tracked** test files and used as `signing.identity` (`conftest:846`, `:858`) and `repeatability.signature_identity` (`…_v3_sandbox.py:37`). | Revision-7 §12.4: *"human-readable certificate common name — **NOT RETAINED** — in any artifact, in any generation, for any reason"*; *"email address — **NOT RETAINED**"*; *"personal name — **NOT RETAINED**"*; *"there is … no redundant standalone team-identifier field merely for convenience"*. §12.6's forward rule binds from the remediation turn onward: *"no concrete local username, home-directory prefix, or personal signing value is transcribed into any new tracked document."* `P13`/`P25` are the enforcement predicates. A revision-7 fixture set that keeps this value is incompatible with the spec's own privacy rule (note the **v2** fixture at `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json` already uses the privacy-clean string `"Apple Development: synthetic"` — the v3 path is the outlier). **This is the single most concrete "existing test needs to change" finding in this lane.** |
| `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json:14–19` + `:111` | Requires `signing.{signature_status, identity, designated_requirement}` (all strings, `minLength: 1`) and a `repeatability` object. Top level has **no `additionalProperties: false`**. | Revision-7 §12.4 forbids retaining the CN, the email, the personal name and the designated-requirement **expression**; `P11` moves the post-build derived values into the seal's `identity.json`. The v3 schema's `signing`/`repeatability` surface therefore must be re-modelled (and the missing top-level closure is a `V-12`-family concern: *"no unbound normative field"*). |

### 7.4 Tests that pin surfaces revision 7 explicitly keeps or removes — re-verification required, not invalidation

| Test | Note |
|---|---|
| `tests/gate0/unit/test_stage_b_protected_symbols.py:37–51` | Pins the verifier's module-level `PROHIBITED` tuple to the 8 forbidden keys **and** asserts the literal `"return 20"` exists in `scripts/verify-stage-b-sandbox.py`. Revision 7 adds a large verifier surface; if `PROHIBITED` moves (e.g. into `macos_stage_b_v3_predicates.py`, where `V3_PROHIBITED_ACTIONS` already lives) this pin breaks. The `DENIAL_ERRNOS`/`_is_sandbox_denial` AST pin (`:24–39`, sha `a32f8609…`) is unaffected by revision 7 and should stay. |
| `tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py:30–31,43–45` | Pins `V1_FIXTURE_SHA`/`V2_FIXTURE_SHA`. Revision 7 keeps v1/v2 frozen (§13.1 removes the `OD-1(b)` machinery; `P18b` freezes anchored evidence), so these should remain valid — but they must be re-run after any fixture change. |
| `tests/gate0/unit/test_macos_stage_b_v3_structure.py::test_v3_worker_receipt_is_valid_without_a_lifecycle_object` (`:30–33`) | Asserted as a **strengthening** correction in that file's docstring (`:5–13`). Revision 7 keeps the outer-lifecycle model (§8.2/§9.3), so this stays valid. |
| `…_v3_falsifiers.py` (25 requirements / 39 cases) | Its failure codes are v3-envelope codes, all still present. Revision 7 **adds** predicates; it does not remove v3 envelope codes. The module's own accounting header (`:9–11`, *"The collected count is the final authority"*) is the model a revision-7 falsifier module should repeat. |
| `tests/gate0/unit/test_macos_stage_b_v3_verdict.py:27–31` | Pins the 16-tuple `V3_PREDICATE_ORDER`. Revision 7 introduces a **new** predicate set (`P1`…`P25`) at a new execution surface; if the revision-7 walk is added *into* the same verifier, either a second order constant or an explicit supersession statement is needed. Flagged as a **decision the plan must make explicitly**, not as an invalidation. |

### 7.5 Summary of §7

- **Provably pass-only-due-to-invalidated-assumption (2):** `test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence`, `test_i2_controller_missing_child_window_yields_explicit_not_observed` — both depend on untracked, non-gitignored `.stage-b-build/stage-b-v2-run-config.json`, which revision-7 §9.5 forbids as an evidence home.
- **Invalid against the removed producer channel (2 deselected + 1 harness + 1 script pin):** the two `requires_signed_app` live nodes, `test_controller_rejects_relative_paths`, `test_stage_b_build_uses_swiftpm_reported_product_path`.
- **Fixture/schema must be re-modelled (3):** `make_v3_receipt`, the `APPROVED_CN` personal-value constant (2 files), `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`.
- **Re-verify after change (5):** `test_denial_errnos_and_classifier_are_frozen`, `test_prohibited_action_tuple_and_exit_code_are_unchanged`, the legacy-freeze digest pins, the v3 falsifier module, `test_precedence_order_is_exactly_the_governed_order`.

---

## Envelope

```
PC_VERDICT = MAPPED
```

Disclosed `NOT_OBSERVED` items inside an otherwise-complete map: (1) the base-SHA collected-node count and any
pass/fail result — no interpreter or pytest is available in this lane, and installing one was out of scope;
(2) live `requires_signed_app` execution — never run, by instruction and by design; (3) the exact upstream commit at
which the documented `1028 passed, 2 deselected` figure was taken — quoted from the repository's own ledger, not
re-measured here. No requested mapping item is unmapped.

```
TEST_FILES_INSPECTED = 28
  tests/gate0/conftest.py                                                    (full, 1008 lines)
  tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py                       (full)
  tests/gate0/unit/test_macos_stage_b_v3_structure.py                        (full)
  tests/gate0/unit/test_macos_stage_b_v3_verdict.py                          (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_c4.py                     (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_lifecycle.py              (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_prohibited.py             (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_environment.py            (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_source_identity.py        (full)
  tests/gate0/unit/test_macos_stage_b_v3_predicate_filesystem.py             (full)
  tests/gate0/unit/test_macos_stage_b_v3_census.py                           (full)
  tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py                    (full)
  tests/gate0/unit/test_macos_stage_b_v3_worker.py                           (full)
  tests/gate0/unit/test_macos_stage_b_v3_versioning.py                       (full)
  tests/gate0/unit/test_macos_stage_b_v3_repeatability.py                    (full)
  tests/gate0/unit/test_macos_stage_b_v3_source_identity.py                  (full)
  tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py                (full)
  tests/gate0/unit/test_stage_b_protected_symbols.py                         (full)
  tests/gate0/unit/test_stage_b_build_script.py                              (full)
  tests/gate0/unit/test_stage_b_entitlements.py                              (full)
  tests/gate0/unit/test_stage_b_entitlement_runtime_root.py                  (full)
  tests/gate0/unit/test_failure_retention.py                                 (full)
  tests/gate0/unit/test_schemas.py                                           (full)
  tests/gate0/integration/test_macos_stage_b_v2_sandbox.py                   (lines 1-90, 95-235, 262-371, 490-687)
  tests/gate0/integration/test_macos_stage_b_v3_sandbox.py                   (full)
  tests/gate0/integration/test_macos_stage_b_v3_dispatch.py                  (full)
  tests/gate0/integration/test_macos_stage_b_repeatability.py                (full)
  tests/gate0/integration/test_stage_b_v1_evidence_freeze.py                 (full)
  (+ targeted grep/AST sweeps across all 73 test modules; + read-only inspection of
     src/gate0/**, scripts/**, schemas/**, requirements/**, tests/gate0/fixtures/**)
```

```
EXISTING_SEAMS =
  1. conftest.make_v3_receipt (770-864)                         -- complete synthetic v3 envelope factory
  2. conftest.full_v3_evidence (293-303) + os_records (945-960) + attestation (963-966)
     + verifier_identity (248-255) + source_tree (238-245) + env_rules (226-231)
     + raw_denial (190-193) + authorization (217-219)           -- full v3 verdict-walk input bundle
  3. conftest.seal_capture (413-422) + capture_digests (404-410) -- retained-bytes digest recomputation
  4. conftest.make_target_safety_artifact (589-614) + artifact_digest (imported) -- digest-sealed artifact
  5. conftest.make_attestation (167-168) + canonical_digest (163-164) + ATTESTATION (155-160)
  6. conftest.vary_run_variant (344-365) + vary_env_variant (368-375) -- normalization-surface closures
  7. conftest.v3_run_config (326-337) + worker_config (v3_worker:222-242) -- tmp_path-scoped run config
  8. conftest._deterministic_historical_time autouse (915-924) + REAL_SUBPROCESS_RUN (895)
     + wall_clock_subprocess_run (927-934) + PINNED_HISTORICAL_NOW (890) -- clock/subprocess.run seam
  9. conftest.io_spy (268-286)                                   -- purity prover (open + socket)
 10. v3_worker._forbid_live_network autouse (108-118)            -- fail-closed _tcp/_dns_udp/Popen/socket traps
 11. v3_worker.probe_spy/stage_a_spy/ffprobe_spy/path_spy/spawn_log (141-209) -- worker side-effect doubles
 12. v2_sandbox.528-532  monkeypatch.setattr(controller, "inspect_signature", ...) -- ONLY fake codesign seam
 13. v2_sandbox.149-156 + 539-545  injectable capture_os_denials(command_runner=...) -- injected log runner
 14. v2_sandbox.547-558  monkeypatch.setattr(controller, "_run", stub_run) -- subprocess result + artifact write
 15. v2_sandbox.503-506 + 517  _write_stub_executable -> fake "bundle" executable on tmp_path
 16. v3_census.29-75  FakeProcListchildpids                     -- real-ABI ctypes double precedent
 17. v3_worker.58-69 + 217-218  monkeypatch compute_source_identity -- ONLY current git doubling (whole-function)
 18. test_stage_b_v1_evidence_freeze.60-64  _git() -> git rev-parse on the REAL object database
 19. tests/gate0/fixtures/stage-b-v2/{v1_receipt.json,v2_pass_candidate.json} + digest pins
 20. importlib.util.spec_from_file_location module-by-path loading (v2_sandbox, v3_sandbox, repeatability,
     entitlements) -- how hyphenated scripts become monkeypatchable module objects
 21. pytest tmp_path (pytest builtin), used by 26 test modules
```

```
MISSING_SEAMS =
  a. fake signed bundle (byte-level .app: Info.plist / CodeResources / Mach-O LC_CODE_SIGNATURE /
     superblob 0xfade0cc0 / CodeDirectory / Entitlements+DER+Requirements+CMS blobs / identity.json)
  b. injected codesign -d --entitlements capture BYTES  (only the whole-function inspect_signature patch exists)
  c. fake git object store / commit creation  (no _git injection point, no commit-tree/hash-object/update-ref/temp repo)
  d. fake git cat-file  (cat-file appears in 0 src/script files and 0 real uses in tests)
  e. generation-scoped scratch/build/sealed-destination fixture + "nothing written outside tmp root" assertion
  f. O_EXCL destination injection (O_EXCL appears in 0 files; nearest is mkdir(exist_ok=False) at
     stage-b-signed-controller.py:500,606; the app destination is still the caller --app at :544)
  g. CodeDirectory / superblob parser + synthetic byte-builder (no special-slot handling anywhere)
  h. declared-artifact field inventory for the P20/V-18 "no selector field" semantics test
  i. TABLE-TIER1-GATE / TABLE-PREDICATES static enumerator (P22/P23 closure + non-recursion)
  j. tracked-artifact personal-value / raw-discovery scanner fixture root (P13/P25)
```

```
ATTACK_CLASSES_ALREADY_COVERED =
  (none r7-exact -- all 25 r7 failure codes and all r7 selector identifiers are absent from src/scripts/tests/schemas)
  Pattern-level analogues only, which a new test can extend rather than replace:
   * producer-authored security truth is ignored/rejected (v3 envelope layer):
       test_macos_stage_b_v3_structure.py::test_v3_forbids_producer_environment_sanitation_state
       test_macos_stage_b_v3_structure.py::test_v3_forbids_producer_c4_observed_and_boundary
       test_macos_stage_b_v3_structure.py::test_v3_forbids_producer_filesystem_outcome
       test_macos_stage_b_v3_predicate_c4.py::test_producer_observed_and_boundary_are_never_consulted
       test_macos_stage_b_v3_predicate_filesystem.py::test_the_deny_operation_is_never_taken_from_the_producer_outcome
       test_macos_stage_b_v3_falsifiers.py::test_f19_environment_producer_spoof
       -> partially covers attack class 15 (producer-selected security fields); does NOT cover r7 selector classes
   * retained-evidence absence / digest tampering fails closed (v3 predicate layer):
       test_macos_stage_b_v3_predicate_filesystem.py::test_filesystem_c16_denials (FILESYSTEM_RAW_EVIDENCE_MISSING/DIGEST_MISMATCH)
       test_macos_stage_b_v3_predicate_prohibited.py::test_a_forged_authorization_digest_is_not_observed
       test_macos_stage_b_v3_predicate_c4.py::test_absent_capture_yields_boundary_evidence_absent
       test_macos_stage_b_v3_verdict.py::test_a_withheld_capture_still_fails_closed_at_c13
       test_macos_stage_b_v3_predicate_lifecycle.py::test_a_forged_attestation_digest_is_unbound
       -> reusable PATTERN for attack class 11 (missing retained evidence); not the P20 predicate
   * historical non-promotion / no in-place rewrite (dispatch + freeze layer):
       test_macos_stage_b_v3_legacy_freeze.py::test_local_pass_is_not_a_v3_certification
       test_macos_stage_b_v3_legacy_freeze.py::test_no_historical_receipt_is_rewritten
       test_macos_stage_b_v3_dispatch.py::test_v2_receipt_at_the_v3_surface_is_historical_non_promoting
       test_macos_stage_b_v3_dispatch.py::test_v1_receipt_at_the_v3_surface_is_historical_non_promoting
       test_macos_stage_b_v3_dispatch.py::test_legacy_exit_status_does_not_confer_certification
       test_macos_stage_b_v3_falsifiers.py::test_f24_historical_receipts_are_never_promoted
       -> reusable PATTERN for attack class 16 (restart/re-resolution); not the P17/P2 semantics
   * digest-bound repeatability divergence (receipt self-consistency):
       test_macos_stage_b_v2_attribution_binding.py:395  parametrized app_digest/signature_identity/entitlements_digest
       -> closest thing to attack class 5/7 (S8/B1); NOT a sha256 over retained codesign bytes
```

```
ATTACK_CLASSES_NEEDING_NEW_TESTS =
   1. producer-path substitution                       (P6  -> SIGNED_BYTES_NOT_VERIFIER_DERIVED)
   2. TOCTOU bundle swap                               (N4b->N5)
   3. S9 self-reference / hash fixed point             (P5b -> SEAL_IDENTITY_HOME_INCOMPLETE)
   4. wrong-bundle measurement                         (P6)
   5. S8 byte mismatch                                 (P7/P8 -> BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE / S8_NOT_RETAINED_EXACTLY)
   6. parsed-entitlement mismatch                      (P8)
   7. B1 mismatch (unconditionality)                   (P7, I-6)
   8. -4 / -6 non-zero fail-close                      (P12 -> SEAL_PROJECTION_ELISION_INVALID)
   9. Requirements / CMS lawful elision                (P12, mode B, §8.7)
  10. retention-mode laundering                        (P20, V-18 Class B -> EVIDENCE_NOT_RETAINED)
  11. missing retained evidence                        (P20)
  12. S7 / S9 / S13 mutation                           (P18a/P18b/P21 -> PREBUILD_ANCHOR_NOT_FROZEN /
                                                        FROZEN_EVIDENCE_MUTATED_BY_BUILD / EVIDENCE_PACKAGE_NOT_ADDITIVE)
  13. stale generation reuse                           (P2  -> GENERATION_IDENTITY_COLLISION)
  14. authority-echo tampering                         (P1  -> AUTHORITY_ECHO_MISMATCH)
  15. producer-selected security / retention fields    (I-6, §7.4, V-18 A+B)   [pattern-covered; r7 field set uncovered]
  16. restart / re-resolution behaviour                (P17, §10.4 -> AUTHORITY_CONSUMPTION_NOT_RECORDED)  [pattern-covered]
  17. privacy leakage                                  (P13, P25 -> SEAL_PROJECTION_PRIVACY_VIOLATION / RAW_DISCOVERY_RETAINED)
  18. package additivity                               (P21 -> EVIDENCE_PACKAGE_NOT_ADDITIVE)
  + cross-cutting, implied but unnamed:
  19. Tier-1 gate conjunction + coverage closure + non-recursion (P22/P23 -> GENERATION_B_TIER1_GATE_UNMET /
                                                                    GATE_COVERAGE_INCOMPLETE)
  20. envelope-reference acceptance                    (P24 -> ENVELOPE_REFERENCE_NOT_ACCEPTED)  [closest reuse: v3 structure tests]
```

```
REGRESSION_COMMAND = PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q
  single file      = PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_runtime_profile.py -q
  single node      = PYTHONPATH=src <venv>/bin/python -m pytest <module>::<test_name> -q
  collect-only     = PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py --collect-only -q
  with live nodes  = PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 --run-signed-app -q
  NOT_RUNNABLE HERE: <venv> (.venv-gate0) does not exist in this worktree or the main checkout; pytest is
  importable from no interpreter on this machine and installing it is out of scope (NOT_OBSERVED).
```

```
EFFECTIVE_MODEL = deepseek-flash / reasoningEffort=high   (OBSERVED)
  source: ~/.dsh/storages/session_projcache/sessions/59e49785-f440-4753-a161-15d3f5a99592.json
          -> record.rows.modelSelection.val.lastUsed = {provider: "deepseek-official",
             model: "deepseek-flash", reasoningEffort: "high"}
  matches the declared lane contract; no self-escalation, no nested delegation.
```

**Blockers:** none. Two scope limits are disclosed rather than blocking: (1) no interpreter/pytest ⇒ the base-SHA node
count and any pass/fail claim are `NOT_OBSERVED`; (2) the preserved `.stage-b-build/` fixture is untracked and absent
from this worktree, so its bytes could not be (and were not) inspected beyond a read-only path listing in the main
checkout.
