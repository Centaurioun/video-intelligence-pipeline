# LANE_D — Gate-0 Runtime Software (Cold Falsification)

LANE_ID: LANE_D_GATE0_RUNTIME

SUBJECT_SHA: `458960a855800ff915a7ab26f7f511f6dcfbf557` (verified: `git rev-parse HEAD` in
`.worktrees/software-architecture-completion-20260925-v1/root-o`, branch
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`, tracked tree clean).
Review-only. Fresh context; Roots I–N not authored by this lane. No repair performed.

## REFS/BLOBS VERIFIED

All verified with `git rev-parse <ref>:<path>` / `git cat-file` before consumption.

| Ref / path | Expected | Observed | Status |
|---|---|---|---|
| `ceae63b3…:docs/handoffs/…/prompts/ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | `3ae9bdac33b3c632fb9fd8d96bc3d9b79b678f8f` | same | VERIFIED |
| `bd82a8a878ff28771ff57f98ad617655869c1df7` (master design blob) | itself | same | VERIFIED |
| `d9533a4f…:…/root-n/handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | same | VERIFIED |
| `d9533a4f…:…/root-n/VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | same | VERIFIED |
| `d9533a4f…:…/root-n/PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | same | VERIFIED |

Note: the normalized Root-N `PROBLEMS.json` contains only `PROB-ROOT-N-001/002/003`. The IDs
`V-REPEAT-001 / F-SANDBOX-001 / E2-3 / U1 / U3 / U5 / FL2R6B-S1 / M3-OPEN-3` are **absent** from that
normalized file (raw string search returns index −1 for each). Their re-adjudication is Root-O §11 scope
and is **NOT_VERIFIABLE from this lane's assigned inputs**; flagged under DEFERRED_ITEMS.

## COMMANDS

Sanctioned environment for every Gate-0 run: `env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (Python 3.11.9).
Host facts: `.venv-gate0/bin/python` = 3.11.9; repo `.venv/bin/python` = 3.14.7; `/usr/bin/python3` = 3.9.6;
`/usr/bin/python3.11` **ABSENT**; `/usr/bin/bwrap` **ABSENT**; `ffmpeg`/`ffprobe` present at `/opt/homebrew/bin/`.

```
# C1 baseline suite (reproduces Root-N T-GATE0 exactly)
env -u PYTHONPATH .venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider
  -> 721 passed in 13.28s   (exit 0)   [second run: 721 passed in 12.78s]

# C2 wrong-interpreter probe
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest tests/gate0 -q -p no:cacheprovider
  -> 7 failed, 714 passed in 14.14s

# C3 verifier axes
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --config --digests
  -> config_digest=fbab74c76529a7950c15afdd814226ae8ad65a93c7cfc78aa2b6371e03ceca87
     dependency_lock_digest=bfe36fb15e17f245e9cd8f133e25d6939546c63d0ded7d11868b26bbd3c2e9ec
     python_version=3.11.9     exit=0
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
  -> artifact_count=13 ; T01_INVALID: --candidate-root is required for semantic foreign-key validation ; exit=30
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --foreign-keys --manifest-closure \
    --candidate-root tests/gate0/fixtures/semantic-closure
  -> foreign_keys=PASS ; manifest_closure=PASS ; exit=0

# C4 fail-open probe: --config combined with --schemas / --artifact-count
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --config --schemas \
    --config-path /tmp/<mutated>/malformed.json --lock-path requirements/gate0.lock
  -> schemas=PASS ; exit=0            # CONFIG_INVALID NEVER EMITTED
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --config \
    --config-path /tmp/<mutated>/malformed.json --lock-path requirements/gate0.lock
  -> CONFIG_INVALID: schema enum at $.runtime.python_version ; exit=30
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --config --schemas --determinism \
    --config-path /tmp/<mutated>/malformed.json --lock-path requirements/gate0.lock
  -> VERIFY_UNIMPLEMENTED: --determinism check could not be performed: ConfigError: schema enum at $.runtime.python_version ; exit=31
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --config --artifact-count=13 \
    --config-path /tmp/<mutated>/malformed.json
  -> artifact_count=13 ; exit=0       # CONFIG_INVALID NEVER EMITTED

# C5 --invalidation without candidate root
env -u PYTHONPATH .venv-gate0/bin/python scripts/verify-gate0.py --invalidation
  -> invalidation=PASS ; exit=0

# C6 hostile-PYTHONPATH shadowing of the `gate0` package
H=$(mktemp -d); mkdir -p $H/gate0
printf 'import sys; print("HOSTILE_GATE0_SHADOW_ACTIVE", file=sys.stderr)\n' > $H/gate0/__init__.py
printf 'raise SystemExit("HOSTILE_GATE0_CONFIG_EXECUTED")\n' > $H/gate0/config.py
PYTHONPATH=$H .venv-gate0/bin/python scripts/verify-gate0.py --config --digests
  -> HOSTILE_GATE0_SHADOW_ACTIVE
     HOSTILE_GATE0_CONFIG_EXECUTED
     exit=1
PYTHONPATH=$H .venv-gate0/bin/python -m pytest tests/gate0/unit/test_identity.py -q -p no:cacheprovider
  -> ERROR tests/gate0/unit/test_identity.py ; Interrupted: 1 error during collection ; exit=2

# C7 namespace-precedence proof (src inserted at index 0, hostile later)
hostile run: sys.path[0]=src ; resolved gate0 origin=/tmp/<H>/gate0/__init__.py
             resolved gate0 search=['/tmp/<H>/gate0']
clean   run: resolved gate0 origin=None
             resolved gate0 search=['.../src/gate0']      # PEP 420 namespace package

# C8 candidate-commit package marker presence
git cat-file -e 458960a8…:src/gate0/__init__.py   -> ABSENT-IN-COMMIT
git cat-file -e 458960a8…:src/gate1/__init__.py   -> IN-COMMIT
git cat-file -e 458960a8…:src/gate2/__init__.py   -> IN-COMMIT
git cat-file -e 458960a8…:src/gate3/__init__.py   -> IN-COMMIT

# C9 candidate-root fail-closed battery
rm <copy>/gate_decision.md ; verify --foreign-keys --candidate-root <copy>
  -> T01_INVALID: candidate root must contain exactly 13 result files ; exit=30
printf '{not json' > <copy>/metrics.json ; verify --foreign-keys --candidate-root <copy>
  -> T01_INVALID: cannot parse candidate metrics.json: … ; exit=30
append verbatim duplicate envelope to run_manifest.artifact_envelopes (14 envelopes)
  -> MANIFEST_CLOSURE_INVALID: duplicate artifact envelope id 'artifact_source'
     MANIFEST_CLOSURE_INVALID: artifact closure is incomplete: source_manifest.json has 2 envelopes, exactly one is required
     foreign_keys=PASS ; exit=30
re-type copied envelope to a second filename sharing artifact_id
  -> T01_INVALID: duplicate artifact envelope id ; exit=30

# C10 synthetic inventory/policy fail-closed battery (16 attacks, inline, no repo writes)
DUP-REVISION / EMPTY-INVENTORY / ABSENT-PROBE / FAILED-PROBE / DUP-POLICY-SCOPE / EMPTY-POLICY-SCOPE /
POLICY-PURPOSE-PROCESS / POLICY-DENY / POLICY-REVOKED / POLICY-EXPIRED-AT-USE / POLICY-JSON-MISSING-KEY /
POLICY-NOT-A-DICT / POLICY-DECISION-NONE / SELECTED-STREAM-NOT-ELIGIBLE / AMBIGUOUS-STREAM / SOURCE-UNREADABLE
  -> 16/16 REFUSED (ValueError / PolicyDenied / TypeError / AttributeError). No silent accept.

# C11 live runtime identity (sanctioned interpreter)
build_runtime_identity(load_config(config/gate0/default.json, requirements/gate0.lock), ffmpeg, ffprobe)
  -> python_version=3.11.9 ; os_release_digest=842b01da… ; runtime_executable_digest=f4d4b2ea…
     dependency_lock_digest=98d2d751… ; config_digest=fbab74c7… ; blas_thread_control_digest=3e05142d…
     tool_environment_digest=ced2cba1…

# C12 launcher fail-closed on this host
INPUT_ROOT=/tmp OUTPUT_ROOT=/tmp RUN_ID=probe bash scripts/gate0-run.sh prepare
  -> SANDBOX_ATTESTATION (stderr) ; exit=20
```

## STATIC EVIDENCE

- `scripts/verify-gate0.py:17` — `sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))` (explicit src-first intent).
- `scripts/verify-gate0.py:1774-1776` — inside the T01 block: `if not (args.schemas or args.foreign_keys or args.artifact_count is not None or args.manifest_closure): return 0`.
- `scripts/verify-gate0.py:1852-1867` — `if args.schemas: print("schemas=PASS")` then `return 0` at 1854; the `load_config` / `config_digest` / `dependency_lock_digest` / `python_version` block at 1858-1867 is therefore **only reachable when no schema/fk/artifact-count/manifest-closure flag is set**.
- `scripts/verify-gate0.py:1247-1276` — `check_invalidation(candidate_root)`: all checks are in-process self-tests of `gate0.failure`; `if candidate_root is None: return failures` at 1275-1276 (no candidate read).
- `scripts/verify-gate0.py:1823-1831` — `--foreign-keys` and `--manifest-closure` explicitly `raise ValueError("--candidate-root is required …")` (asymmetric with `--invalidation`).
- `scripts/verify-gate0.py:548-549` — `CHECK_VIOLATION_EXIT = 30`, `CHECK_REFUSAL_EXIT = 31`.
- `scripts/verify-gate0.py:1866` — `print("runtime_feasibility=NOT_OBSERVED")` unconditional; matches `check_determinism` guard at 942-943 (`golden.get("runtime_feasibility") != "NOT_OBSERVED"` → failure).
- `src/gate0/adapters/decoder.py:537-541` — `_python_version` reads **top-level** `config.get("python_version")`; the declared value lives at `runtime.python_version`, so the branch is unreachable and the value falls through to live `sys.version.split()[0]`.
- `src/gate0/adapters/decoder.py:705-712` — `_runtime_value` is the helper that *does* handle the nested `runtime` section correctly; `_python_version` does not use it.
- `src/gate0/adapters/decoder.py:715-772` — 7-key runtime identity; live py version, live OS probe, live executable digest, lock-file digest, computed config digest, live BLAS env, live tool observation.
- `src/gate0/adapters/decoder.py:553-563` — `_os_release_material`: Darwin = live `/usr/bin/sw_vers` + `/usr/bin/uname -r`; Linux = `/etc/os-release`; otherwise explicit `platform=<live sys.platform>|release=NOT_OBSERVED`.
- `src/gate0/launcher_attestation.py:38-51` — `ARGV_TEMPLATE` hardcodes `/usr/bin/bwrap` and `/usr/bin/python3.11`, `--unshare-net`, `--clearenv`, `--setenv PYTHONPATH REPO_ROOT/src`.
- `src/gate0/cli.py:218-224` — `load_config(...)` failure → `SANDBOX_CONFIG` / `BLOCKED_PREREQUISITE` / exit 20, persisting nothing.
- `src/gate0/cli.py:124-155, 244-257` — V2-003 host re-observation of configured binaries; unobservable → `SANDBOX_CONFIGURED_BINARY_UNAVAILABLE`; declared-vs-observed conflict → `SANDBOX_BINARY_IDENTITY`.
- `schemas/gate0/config.json` — `$.properties.runtime.properties.python_version.enum = ["3.11.9"]` and `$.properties.sandbox.properties.interpreter_version.enum = ["3.11.9"]` (the 3.11 pin is schema-enforced, not merely documentary).
- `src/gate0/contracts/validator.py:116-135` — `_envelopes()` keys by artifact FILENAME, so same-owner duplicates collapse here; they are nonetheless refused downstream (see C9).
- `src/gate0/contracts/validator.py:148-158` — cross-filename `duplicate artifact envelope id` refusal.
- `src/gate0/inventory.py:76-102` — duplicate/empty revision refusal, `PROBE_MISSING`, `PROBE_FAILED`, `SOURCE_UNREADABLE`.
- `src/gate0/policy.py:80-93, 117-144` — unique non-empty scope; `require_allow` denies missing/non-ALLOW/out-of-scope/not-allowed/boundary/retention/egress/revoked/expired.
- `tests/gate0/conftest.py:26-31` — prepends `src` to `sys.path` and to `PYTHONPATH`; does not remove foreign entries.
- `config/gate0/default.json:17` — `bwrap_version: "NOT_OBSERVED"`, `bwrap_digest`/`interpreter_digest` = 64 zeros: explicit placeholders, not fabricated measurements.

## FINDINGS

### F-LD-01 — `--config`/`--digests` are silently skipped inside a combined verifier invocation (MATERIAL_NONBLOCKING)
`main()` returns 0 at `scripts/verify-gate0.py:1854` for any invocation carrying `--schemas`,
`--foreign-keys`, `--artifact-count` or `--manifest-closure`, so the config-identity block at 1858-1867
never runs even when `--config --digests` were requested. Exact observed evidence (C4): a config whose
`runtime.python_version` is schema-invalid is rejected (`exit 30, CONFIG_INVALID: schema enum at
$.runtime.python_version`) when `--config` is passed alone, but **accepted with `exit 0` and
`schemas=PASS`** when `--config --schemas` is passed. Root-N's recorded `T-GATE0-VERIFIER`
("Complete Gate-0 verifier battery", `exit_code: 0, pass_axes: 17`) is exactly such a combination, and
its log `/tmp/rootn-gate0-verifier-final.log` contains **no `config_digest=` / `dependency_lock_digest=` /
`python_version=` line** — independently re-read from the Root-N evidence blob.
Blast radius is bounded: the same recorded battery also carried `--determinism`, which re-loads the config
through `load_config` and compares `config_digest`, `dependency_lock_digest` and `python_version` against
the checked-in golden, and adding it to the malformed-config combination yields `exit 31`
(`VERIFY_UNIMPLEMENTED: --determinism … ConfigError: schema enum at $.runtime.python_version`).
The three config facts are therefore still covered by that battery via a different axis; the defect is a
fail-open in the `--config` flag itself, not a hole in the recorded closure evidence.
AFFECTED_PATHS: `scripts/verify-gate0.py:1774-1776,1852-1867`
Narrowest remediation authority: verifier-wiring repair to a separate `--config`/`--digests` block (or an
early `return` only when neither was requested).

### F-LD-02 — `--invalidation` reports PASS without verifying any candidate (MATERIAL_NONBLOCKING)
`check_invalidation` runs only in-process invariants of `gate0.failure` and returns at
`scripts/verify-gate0.py:1275-1276` when `--candidate-root` is absent, yet the caller prints
`invalidation=PASS` (1771). Observed (C5): `verify-gate0.py --invalidation` → `invalidation=PASS`, `exit 0`,
having read no candidate artifact set. Its sibling flags are stricter: `--foreign-keys` and
`--manifest-closure` both `raise ValueError` for the same missing argument (`exit 30`). Root-N's recorded
battery passed `--invalidation` **without** `--candidate-root`, so that `PASS` line is an in-process
self-test, not a candidate verification — one of the counted "pass_axes" overstates executed coverage.
AFFECTED_PATHS: `scripts/verify-gate0.py:1247-1276,1757,1771`

### F-LD-03 — `src/gate0` is an implicit namespace package, so `src`-first path insertion does not protect the verifier or the suite from a shadowing `gate0` package (MATERIAL_NONBLOCKING; escalates to verification-integrity CRITICAL under an untrusted `PYTHONPATH`)
`src/gate0/__init__.py` is **absent** in the frozen candidate commit `458960a8…`, while
`src/gate1|2|3/__init__.py` are present (C8). `gate0` therefore resolves as a PEP 420 namespace package
(`origin=None`, search `[.../src/gate0]`, C7). Per PEP 420 a *regular* package found **later** in the path
scan wins over an earlier namespace portion, so a `PYTHONPATH` entry containing `gate0/__init__.py`
silently takes over the whole package despite `sys.path.insert(0, …src)` at
`scripts/verify-gate0.py:17` and `tests/gate0/conftest.py:26-27`. Reproduced (C6): with such an entry the
verifier printed `HOSTILE_GATE0_SHADOW_ACTIVE` and executed the substituted `gate0.config`
(`HOSTILE_GATE0_CONFIG_EXECUTED`, `exit 1`) instead of the repository code; the same entry broke the suite
(`Interrupted: 1 error during collection`). This directly answers the lane question "does Gate-0 fail
closed with `PYTHONPATH` set?" — **no, it silently imports the shadowing package.**
Not load-bearing for the frozen closure because every sanctioned invocation uses `env -u PYTHONPATH`
(Root-N T-GATE0 and T-GATE0-VERIFIER both do) and the production launcher runs under `bwrap --clearenv`
with `--setenv PYTHONPATH REPO_ROOT/src` (`launcher_attestation.py:39-46`); with a clean environment
`gate0` resolves to `src/gate0` and all evidence above was produced that way.
AFFECTED_PATHS: `src/gate0/**` (missing `src/gate0/__init__.py`), `scripts/verify-gate0.py:17`,
`tests/gate0/conftest.py:26-31`
Narrowest remediation authority: one-file package-marker addition `src/gate0/__init__.py` (parity with
gate1/2/3). NOT performed by this lane.

### F-LD-04 — "Complete Gate-0 verifier battery" label overstates the axes actually executed (MATERIAL_NONBLOCKING)
The recorded `T-GATE0-VERIFIER` command omits `--foreign-keys`, `--manifest-closure`, `--artifact-count`
and `--candidate-root`, so the artifact FK/closure axes and schema *instance* validation did not run in
that invocation (schema compilation did). The only directory in the tree containing all 13 artifact
filenames is `tests/gate0/fixtures/semantic-closure`, and it is validator-shaped rather than
schema-shaped: `--schemas --foreign-keys --manifest-closure --candidate-root tests/gate0/fixtures/semantic-closure`
emits ~120 `SCHEMA_INVALID` lines (`source_manifest.json $: missing required property 'record_id'`, …)
and `exit 30`, while the same root passes `--foreign-keys --manifest-closure` alone (`exit 0`). No shipped
candidate root therefore exercises the `--schemas --candidate-root` green path
(`schema_instances_validated=N`). The recorded log also shows 20 `=PASS` lines against a recorded
`pass_axes: 17` (bookkeeping discrepancy). Coverage of the FK/closure behaviour is in fact supplied by the
T-GATE0 integration tests (`test_integration/test_verifier_semantic_closure.py`), which pass; the defect
is in the battery's label/booking, not in the underlying software.
AFFECTED_PATHS: `scripts/verify-gate0.py:1664-1689` (battery surface), `tests/gate0/fixtures/semantic-closure/**`
Cross-lane note: the unexercised `--schemas --candidate-root` green path is a test-efficacy question →
Lane J.

### F-LD-05 — `_python_version` declared-value branch is unreachable (MATERIAL_NONBLOCKING, informational)
`src/gate0/adapters/decoder.py:537-541` reads top-level `config.get("python_version")`, but the frozen
config nests it at `runtime.python_version`; the helper that handles nesting (`_runtime_value`, 705-712) is
not used. The emitted `python_version` is therefore always live `sys.version.split()[0]`. This is
anti-fabrication-positive but contradicts the "declared python version" wording in the test name
(`tests/gate0/unit/test_tool_identity.py:211`) and makes the declared value inert at this layer. No
runtime effect under the frozen config because `schemas/gate0/config.json` pins the value to `["3.11.9"]`
and `check_determinism` compares against the golden.
AFFECTED_PATHS: `src/gate0/adapters/decoder.py:537-541`

## SEVERITY

| Finding | Severity |
|---|---|
| F-LD-01 `--config` silently skipped in combination | MATERIAL_NONBLOCKING |
| F-LD-02 `--invalidation` PASS without candidate | MATERIAL_NONBLOCKING |
| F-LD-03 namespace-package shadowing of `gate0` | MATERIAL_NONBLOCKING (CRITICAL-class if an untrusted `PYTHONPATH` is in force) |
| F-LD-04 battery label vs executed axes | MATERIAL_NONBLOCKING |
| F-LD-05 unreachable declared-python branch | MATERIAL_NONBLOCKING |

No CRITICAL, GOAL_BLOCKING, or DEFERRED_EMPIRICAL finding confirmed inside Gate-0 runtime software.

## LOAD_BEARING = NO

F-LD-01..05 are **not load-bearing** for the current-charter software closure:
- The sanctioned Gate-0 test axis is independently green and exactly reproduces Root-N's count
  (721 passed / 0 failed / 0 errors / 0 skipped / 0 xfail / 0 xpass, C1).
- The config-identity facts that F-LD-01 can skip are independently verified by the `--determinism` axis
  present in the recorded battery (C4 shows it catches the injected defect with `exit 31`).
- F-LD-03 requires an external `PYTHONPATH` containing a regular `gate0` package; with the sanctioned
  `env -u PYTHONPATH` and the `bwrap --clearenv` launcher the repository package is used.
- F-LD-02/F-LD-04 reduce reported verification coverage but the underlying properties are covered by other
  axes/tests that this lane re-ran green.

## AFFECTED_PATHS

- `scripts/verify-gate0.py`
- `src/gate0/__init__.py` (absent; marker file)
- `src/gate0/adapters/decoder.py`
- `src/gate0/cli.py`, `src/gate0/launcher_attestation.py` (read-only examined; no defect found)
- `tests/gate0/conftest.py`
- `tests/gate0/fixtures/semantic-closure/**` (schema-instance mismatch, cross-lane)
- `schemas/gate0/config.json` (read-only; source of the 3.11 pin)

## REPRODUCTION

Every finding is reproducible from the frozen SHA with the commands in COMMANDS, using only
`env -u PYTHONPATH .venv-gate0/bin/python`, `-p no:cacheprovider`, and scratch files under `mktemp -d`
(no protected/archive media, no network, no installs, no repo mutation). F-LD-01/02 need no synthetic
input (the shipped config and flag combination suffice); F-LD-01's fail-open proof needs a mutated copy of
`config/gate0/default.json` in `/tmp` with `runtime.python_version` set to a schema-forbidden value;
F-LD-03 needs a `/tmp` directory containing `gate0/__init__.py`. Scratch directories were removed after
evidence capture; the repository tracked tree was left byte-identical (`git status --porcelain` shows only
the untracked `.orchestration/…/root-o/` evidence directory).

## REJECTED_FALSE_POSITIVES

1. **"Runtime/tool identity is hardcoded or fabricated."** REJECTED. `python_version`, `os_release_digest`,
   `runtime_executable_digest`, `dependency_lock_digest`, `blas_thread_control_digest` and
   `tool_environment_digest` are all live-derived (C11); the 3.14 run changes `python_version` to `3.14.7`
   (C2), proving derivation rather than a constant. `config_digest` is computed from the validated config
   and matches `verify-gate0.py --config` (`fbab74c7…`). No hardcoded platform string is presented as a
   measurement; absent facts carry the explicit `NOT_OBSERVED` marker.
2. **"Python 3.11 is documentary, not genuinely required/enforced."** REJECTED. The pin is schema-enforced
   (`enum ["3.11.9"]` on `runtime.python_version` and `sandbox.interpreter_version`); under 3.14 the
   preflight CLI refuses `SANDBOX_CONFIG` / `BLOCKED_PREREQUISITE` / exit 20, and the 3.14 suite fails
   7/721. `scripts/gate0-run.sh:11-12` additionally hard-requires `/usr/bin/bwrap` and `/usr/bin/python3.11`
   and exits 20 here where both are absent.
3. **"Gate-0 fails open on the wrong interpreter."** REJECTED — it fails closed at the config-schema
   boundary (see 2). The 3.14 failures are pinned test expectations (interpreter version / refusal-reason
   identity), not silent acceptance.
4. **"Malformed/absent/duplicate inventory and policy inputs are accepted."** REJECTED. 16/16 synthetic
   API attacks refused (`DUP-REVISION`, `EMPTY-INVENTORY`, `ABSENT-PROBE`, `FAILED-PROBE`,
   `DUP-POLICY-SCOPE`, `EMPTY-POLICY-SCOPE`, `POLICY-PURPOSE-PROCESS`, `POLICY-DENY`, `POLICY-REVOKED`,
   `POLICY-EXPIRED-AT-USE`, `POLICY-JSON-MISSING-KEY`, `POLICY-NOT-A-DICT`, `POLICY-DECISION-NONE`,
   `SELECTED-STREAM-NOT-ELIGIBLE`, `AMBIGUOUS-STREAM`, `SOURCE-UNREADABLE`); duplicate envelopes,
   missing/extra files and malformed JSON in a candidate root refused (`exit 30`).
5. **"`_envelopes()` filename-keyed dict silently swallows duplicate envelopes."** REJECTED as a real hole.
   The collapse exists at `validator.py:116-135`, but `check_manifest_closure` independently refuses
   ("source_manifest.json has 2 envelopes, exactly one is required" + "duplicate artifact envelope id"),
   and cross-filename duplicates are refused by `_validate_envelope_refs` (`exit 30`). Caught.
6. **"`--invalidation` / `--foreign-keys` silently pass without a candidate."** PARTIALLY REJECTED:
   `--foreign-keys` and `--manifest-closure` refuse by name (`exit 30`). Only `--invalidation` degrades
   (F-LD-02), and it does execute its named in-process checks.
7. **"Malformed policy mapping raises a non-`PolicyDenied` type, i.e. not fail-closed."** REJECTED as a
   finding: `require_allow` with a truncated mapping raises `TypeError` and with a non-mapping raises
   `AttributeError`; both refuse (no silent accept), and production callers pass a constructed
   `PolicyUseContext` (`inventory.py:84`).
8. **"`runtime_feasibility=NOT_OBSERVED` is a fabricated (hardcoded) platform claim."** REJECTED. It is an
   honest non-observation declaration, and `check_determinism:942-943` fails the run if the golden ever
   claims otherwise.

## DEFERRED_ITEMS

1. **Real `bwrap` launcher/attestation path — DEFERRED_EMPIRICAL.** `/usr/bin/bwrap` and
   `/usr/bin/python3.11` are absent on this macOS host, so `scripts/gate0-run.sh` exits 20
   (`SANDBOX_ATTESTATION`) before any real sandboxed launch. The real-sandbox attestation is exercised only
   hermetically; live sandbox behaviour cannot be observed here (no install permitted, rule 4/58).
2. **`--schemas --candidate-root` instance-validation green path — DEFERRED to Lane J (test efficacy).**
   No shipped candidate root satisfies the registered artifact schemas; `schema_instances_validated=N` was
   never observed to run green on a positive input.
3. **`V-REPEAT-001 / F-SANDBOX-001 / E2-3 / U1 / U3 / U5 / FL2R6B-S1 / M3-OPEN-3` re-adjudication —
   NOT_VERIFIABLE from this lane.** These IDs are absent from the normalized Root-N `PROBLEMS.json`
   (`65c70ff2…`), which contains only `PROB-ROOT-N-001/002/003`. Root-O §11 owns this; no Gate-0-runtime
   claim is made about them here.
4. **`_python_version` dead declared-value branch** — non-blocking; no runtime effect under the frozen
   `["3.11.9"]` enum. Not repaired (review-only).

## LANE_DISPOSITION

LANE_D_PASS — NO LOAD-BEARING GATE-0 RUNTIME SOFTWARE DEFECT CONFIRMED.

Gate-0 runtime/config/tool identity is genuinely measured from the live environment; the Python 3.11 proof
environment is genuinely used (`.venv-gate0` 3.11.9) and genuinely enforced (schema enum pin + preflight
`SANDBOX_CONFIG` refusal + launcher hard path check); the sanctioned suite is green at **721 passed,
0 failed, 0 errors, 0 skipped** and exactly reproduces Root-N's recorded T-GATE0 count; fail-closed
behaviour for malformed/absent/duplicate inventory and policy inputs is real (16/16 attacks refused);
no fabricated platform/runtime evidence was found.

Five MATERIAL_NONBLOCKING defects are recorded, all `LOAD_BEARING = NO`:
three in verifier closure/reporting (F-LD-01, F-LD-02, F-LD-04), one in package-shadowing robustness
(F-LD-03, CRITICAL-class only under an untrusted `PYTHONPATH`), and one dead declared-preference branch
(F-LD-05). The highest-value remediation is the one-file `src/gate0/__init__.py` marker (F-LD-03); the
narrowest verifier remediation is to stop `--schemas`/`--artifact-count`/`--foreign-keys`/
`--manifest-closure` from short-circuiting an explicitly requested `--config`/`--digests` (F-LD-01).
Lane D does not require Root-O to terminate on `ROOT_O_BLOCKED_LOAD_BEARING_SOFTWARE_DEFECT` for Gate-0
runtime software, and it implies no Gate-0 promotion.
