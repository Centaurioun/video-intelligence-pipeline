# Stage-B C² v2 Signed Capture Receipt (Task 9)

**Status: implementation complete; live signed probe NOT executed.**
**Stage-B certification disposition: `NEEDS_WORK`.** No `PASS` is claimed anywhere in
this document, and none was produced.

- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- Branch: `controller/gate0/portfolio-v1`
- Base HEAD: `34f9c167147028f057105e652c1f5e39492a83b4`
- Governing plan: `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md`
  Task 9 (lines 1469–1497)
- Governing spec: `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  revision 4 (§7.2 is new; §11.5, §14, §16, §17 are load-bearing here)

---

## 1. What this receipt records, and what it does not

This receipt records:

1. a **fresh, offline target-safety validation artifact** produced from a real signed
   bundle's entitlement inventory and a real run-configuration file, together with
   the verifier-derived `target_safety_state`;
2. the **producer changes** that make the signed controller able to emit a
   schema-complete `stage-b-app-sandbox.v2` receipt at all (§4 below);
3. the **retained-capture plan** the controller implements for the dedicated
   child's OS-denial evidence; and
4. the **offline-derived predicate states** exercised by the fixture-driven
   oracles, explicitly labelled as offline synthetic derivation.

This receipt does **not** record a live signed-app observation. The live signed
probe was **not executed** (§5), so no live predicate state, no live receipt, and
no Stage-B `PASS` exists. Every predicate state quoted below is either (a) a
target-safety derivation from real offline inputs, or (b) an offline
synthetic-fixture derivation. Neither is a live OS observation.

---

## 2. Target-safety evidence (Part 1)

### 2.1 Signed bundle

| Field | Observed value |
|---|---|
| Bundle | `.stage-b-build/StageBSandboxRunner.app` |
| Authority | `Apple Development: yiseri@gmail.com (67CW4SFWPM)` |
| TeamIdentifier | `VF4LJB772J` |
| `codesign --verify --strict` | valid on disk; satisfies its Designated Requirement |
| `com.apple.security.app-sandbox` | `true` |
| `com.apple.security.network.client` | absent |
| `com.apple.security.network.server` | absent |
| Temporary exceptions present | `temporary-exception.files.absolute-path.read-only`, `temporary-exception.files.absolute-path.read-write` (file exceptions only; no network exception) |

The entitlement inventory was extracted as a **parseable plist** with:

```sh
/usr/bin/codesign -d --entitlements :- \
  .stage-b-build/StageBSandboxRunner.app \
  > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null
```

(The pre-existing `.stage-b-build/codesign-entitlements.txt` is not parseable and was
not used.)

### 2.2 Target-safety validation artifact

Generated with `scripts/target-safety-validate.py` from real, offline-inspectable
inputs only (no socket, no DNS, no provider transport):

| Input | Value |
|---|---|
| `--literal` | `stage-b-synthetic-resolver-probe.invalid` |
| `--target-class` | `RFC6761_INVALID` |
| `--probe-call-site` | `src/gate0/feasibility/macos_stage_b_network.py` (literal occurs exactly once) |
| `--entitlement-inventory` | `.stage-b-build/StageBSandboxRunner.entitlements` |
| `--hosts-path` | `/etc/hosts` |
| `--run-config` | `.stage-b-build/stage-b-v2-run-config.json` (all 15 `RunnerConfig` keys, all absolute) |
| `--receipt-schema-version` | `stage-b-app-sandbox.v2` |

Artifact: `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`

The run-configuration file is the untracked scratch file
`.stage-b-build/stage-b-v2-run-config.json` (the same build scratch directory the
entitlement extraction uses). Its exact content is reproduced here so the
`run_config_digest` binding is reconstructible if the scratch file is removed:

```json
{
  "run_id": "stage-b-task9-synthetic-live-1",
  "repo_root": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0",
  "python_executable": "/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python",
  "model_root": "/Users/yusuf/Repos/video-intelligence-pipeline/models/gate0-synthetic",
  "synthetic_root": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/synthetic",
  "synthetic_media": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/synthetic/synthetic.mp4",
  "ffmpeg_path": "/opt/homebrew/bin/ffmpeg",
  "ffprobe_path": "/opt/homebrew/bin/ffprobe",
  "output_root": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/task9-live",
  "deny_root": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/deny",
  "worker_receipt": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/task9-live/worker.json",
  "runner_attestation": "/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/task9-live/runner.json",
  "loopback_port": 41871,
  "proxy_port": 41872,
  "expected_weights_sha256": ""
}
```

`model_root` and `synthetic_media` name the intended Stage-A inputs; they do not
exist on this host (§5). The configuration is a declaration of the run the live
attempt would have used, not evidence that it ran.

| Identity | Value |
|---|---|
| `artifact_role` | `VALIDATION_ATTEMPT` |
| file SHA-256 | `5abf03a8f62d1044c8c7dcf96e1b4ad5b8a8c02bc9d0bd0786f06207d53675c2` |
| `artifact_digest` | `9d431186a0179a416de3bb0b79b7f1b5406853007815cc24efdc24cd5938cc9d` |
| `run_config_digest` (bound) | `38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b` |
| `entitlement_inventory_digest` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| `validity.created_at` | `2026-09-13T22:27:45+00:00` |
| `validity.expires_at` | `2026-09-14T22:27:45+00:00` (`max_window_seconds = 86400`, at the code-pinned cap) |

### 2.3 All eight check statuses

| Check | Status | Observation |
|---|---|---|
| `C01_token_neutrality` | **PASS** | `NO_PROVIDER_TOKEN` |
| `C02_literal_shape` | **PASS** | `CLOSED_HOSTNAME_SHAPE` |
| `C03_class_pin` | **PASS** | `PINNED_SUFFIX:RFC6761_INVALID` |
| `C04_probe_call_site` | **PASS** | `EXACTLY_ONE_DEDICATED_CALL_SITE_OCCURRENCE` |
| `C05_renderer_closure` | **PASS** | `FULLY_RENDERED_CONSTANT` |
| `C06_hosts_absence` | **PASS** | `LITERAL_ABSENT_FROM_HOSTS` (`resolver_state = ABSENT`) |
| `C07_entitlement_inventory` | **PASS** | `SANDBOX_ASSERTED_NO_NETWORK_ENTITLEMENT` |
| `C08_provenance` | **PASS** | `TARGET_CANDIDATE_SELECTED_UNDER_PINNED_RULESET_V1` |

This is the first artifact in this work package whose `C07` is `PASS` rather than
`NOT_OBSERVED`: the signed entitlement inventory now exists and is offline-inspectable.
It remains a `VALIDATION_ATTEMPT` (`artifact_role`), i.e. a recorded
`TARGET_CANDIDATE_SELECTED` value, **not** a positive validation of a live run.

### 2.4 Derived `target_safety_state` (verbatim)

Derived with the real inputs only — the artifact above, the exact literal, the
run-config digest `38e3496e…`, `receipt_schema_version = "stage-b-app-sandbox.v2"`,
and an in-window `now`:

```
derive_target_safety_state(
    artifact=<the artifact above>,
    receipt_intent_label="stage-b-synthetic-resolver-probe.invalid",
    run_config_digest="38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b",
    receipt_schema_version="stage-b-app-sandbox.v2",
    now="2026-09-13T22:30:00+00:00",
) == "VALIDATED"
```

No artifact field was hand-edited and no digest was fabricated. The state is
derived, and `macos_stage_b_target_safety.py:322-385` was not forced: the
`VALIDATED` result follows from all eight checks being `PASS`, a recomputing
`artifact_digest`, matching literal / run-config / schema bindings, and a current
validity window.

> Because `macos_stage_b_target_safety.py:355-371` compares the artifact's stored
> `target_literal`, `run_config_digest`, and `receipt_schema_version` against the
> values supplied by the caller, this `VALIDATED` state applies **only** when a
> receipt carries that same literal, that same run-config digest, and the v2
> schema version. The controller now stamps exactly that digest (§4), so the
> binding is producible; it has not yet been exercised live.

---

## 3. Retained-capture plan

`capture_attempt_evidence` (new, `scripts/stage-b-signed-controller.py`) runs after
the signed app exits and, per attempt:

1. reads the dedicated child's **real PID** from the persisted worker subreceipt
   (`network.probes.hostname_resolver_shaped.process_identity`, which the worker
   captured from the real process handle — never synthesized);
2. reads the child's **own marker-derived window**
   (`attribution_window` with `window_state == "OBSERVED"`, the child's
   `PROBE_START`/`PROBE_END` monotonic bounds plus a usable wall-clock pair and
   boot id);
3. calls `capture_os_denials(probe_execution_id=…, child_pid=…, window=…,
   command_runner=run_command)` — the real `/usr/bin/log show … --predicate …`
   runner, a tuple argv with no shell and no interpolation;
4. persists the retained capture envelope to
   `<repeat-root>/evidence/hostname.ndjson` and its
   `capture_digest` / `normalized_digest` to
   `<repeat-root>/evidence/hostname.digests.json`; and
5. binds the row's `os_evidence_ref` to `evidence/hostname.ndjson` so the v2
   verifier resolves the controller-selected capture.

**Fail-closed rule.** When the child's real PID or its own marker window is
absent — for example the worker's own fail-closed `NOT_OBSERVED` hostname row — the
controller writes an explicit `NOT_OBSERVED` capture (`query_status = "UNKNOWN"`,
empty record set, `child_pid = null`) to the same reference and never invents a
PID, a window, or a denial. The verifier then derives `NOT_OBSERVED` rather than
an inferred denial.

**Port normalization.** `repeatability_projection` normalizes
`loopback_port` / `proxy_port` to `"<dynamic>"` (spec §16: dynamically assigned
listener ports may be normalized or excluded), and the run's `repeatability`
section records both the raw `run_config_digest` and the port-normalized
`run_config_projection_digest` so two repeats compare on identity, not on the
ports the sentinel happened to assign.

---

## 4. Producer changes that make a v2 receipt producible

Before this change the signed controller could not emit a v2 receipt at all. The
following defects were fixed in `scripts/stage-b-signed-controller.py` only
(`src/gate0/**` was not modified):

| Defect | Fix |
|---|---|
| called the **v1** assembler `assemble_stage_b_receipt` (which requires `provider_shaped` and forbids the `boundary`/`outcome` stamps v2 rows never carry), so a v2 worker receipt raised | now calls `assemble_stage_b_v2_receipt` with the contract-bound `scope = "SYNTHETIC_ONLY"` |
| `entitlements` carried a `raw` plist key, outside the v2 entitlements closure (`additionalProperties: false`) → `UNKNOWN_FIELD:entitlements:raw` | `entitlement_inventory(...)` projects the observed plist into exactly the closed key set; `raw` is never copied through |
| `inventory_complete` and a list `temporary_exceptions` were absent, so C13 could never close | both are emitted; `inventory_complete` is `true` only when the signed inventory plist actually parsed |
| the top-level `run_config_digest` that `derive_target_safety_state` needs was never written | the controller stamps the stable run-configuration file digest top-level (and in `repeatability`) |
| the row's `target_safety_validation_ref` cannot reach the worker (`RunnerConfig` is a closed 15-key schema and rejects unknown fields) | the controller binds the generated target-safety artifact reference (absolute path) onto the hostname row before assembly, so both the top-level network section and the embedded worker subreceipt carry it |

`environment_sanitation_state = "SATISFIED"` is additionally emitted as a DECLARED
observation: the worker raises before writing its subreceipt when
`environment_boundary_violations()` is non-empty, so a persisted v2 worker
subreceipt is the observation that the checked child environment was sanitized.

No DERIVED field (`boundary`, `outcome`, `observed_stage`, `os_denial_class`,
`stage_fidelity`, `target_safety_state`, `c12_pass_eligible`, `provider_identity_*`,
`verdict`, …) is authored by the controller.

---

## 5. Why the live signed probe was NOT executed (concrete prerequisite)

The live signed probe was **not run in this session**. It was not run because a
**hard technical prerequisite is missing**, not because of policy preference:

- The host process unconditionally runs the Stage-A arm
  (`src/gate0/feasibility/macos_stage_b_worker.py:595-600`) **after** the hostname
  attempt and only then writes `worker.json` (`:610-611`). Any Stage-A failure
  raises, the worker exits non-zero, and the signed app turns that into
  `SIGNED_APP_FAILED` (`ChildLauncher.swift:44`,
  `scripts/stage-b-signed-controller.py`). There is no path that persists a v2
  receipt while Stage-A fails.
- The Stage-A prerequisites are absent, verified read-only on this host in this
  session:

  | Prerequisite | Observed state |
  |---|---|
  | ML stack (`torch`, `transformers`, `PIL`, `safetensors`, `numpy`) | **MISSING** from `.venv-gate0` |
  | Model weights (`model.safetensors` + processor files) | **absent** (`config/gate0/default.json` records `model_identity: "NOT_OBSERVED"`, `weights_digest: null`) |
  | Synthetic media inside `synthetic_root` | **absent** |
  | `ffmpeg` / `ffprobe` readable *inside* the signed sandbox | present on the host, but their Homebrew Cellar dylib closure lies outside the bundle's read-only entitlements |

- Acquiring the model would require a **model download**; the ML stack would
  require a **dependency install**; making `ffmpeg` usable inside the sandbox
  would require re-rendering and re-signing the bundle, i.e.
  **entitlement/signing widening**. All three are outside this task's
  authorization, so none was performed and the probe was not attempted.

The signed bundle itself is valid and its entitlement inventory is now
offline-verified (`C07 = PASS`), which is a genuine new Gate-0 observation. It does
not by itself enable the live attempt.

The two live test nodes exist and are **deselected** unless
`--run-signed-app` is passed explicitly (§7). They did not execute in this
session.

---

## 6. Derived predicate states

### 6.1 Live predicate states

**None.** No live receipt exists, so no live predicate was observed. The live
Stage-B disposition is therefore `NEEDS_WORK`, and the reason is the
unavailability of the required live observation, not a measured failure.

### 6.2 Offline synthetic derivation (fixture-exercisable oracles only)

The offline nodes in `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`
build a controller-produced `stage-b-app-sandbox.v2` envelope from a synthetic
worker subreceipt plus an **injected, deterministic** command runner (no real
`/usr/bin/log`, no socket, no app launch) and then run the real verifier. With the
real target-safety artifact and an in-window `now`, that offline envelope derives:

| Predicate | Offline derived state |
|---|---|
| `target_safety_state` (C15) | `VALIDATED` |
| `network_authorization_closure` (C13) | `SATISFIED` (with an admissible capture) |
| `observed_stage` | `RESOLVER_SUPPORT` (re-selected from the retained record) |
| `stage_fidelity` | `OK` only when `denied_stage == observed_stage` |

These are **offline synthetic derivations of the producer/verifier wiring**. They
are not a live OS observation and must not be read as a Stage-B `PASS`.

### 6.3 Recorded producer residual (not fixed; outside authorization)

The production worker hardcodes `denied_stage = "NOT_OBSERVED"` on the
hostname/resolver-shaped row
(`src/gate0/feasibility/macos_stage_b_worker.py:466,514`). Spec §14/S2 requires the
DECLARED `denied_stage` to equal the verifier-derived `observed_stage`. In the
offline envelope, a row that declares `denied_stage = "NOT_OBSERVED"` while the
capture admits `observed_stage = "RESOLVER_SUPPORT"` derives
`STAGE_FIDELITY_VIOLATION` / `C12_NOT_ELIGIBLE` and `NEEDS_WORK` — even though
C13 is `SATISFIED` and C15 is `VALIDATED`.

Fixing that declaration requires a change to `src/gate0/feasibility/macos_stage_b_worker.py`,
which is outside this task's authorized file set. It is **not** fixed here, and it
is recorded as a blocker to a future `PASS`: a live signed run against the current
worker cannot be C12-eligible regardless of how clean the OS evidence is.

### 6.4 Repeatability

Spec §16 requires port normalization and a normalized evidence digest for
repeatability. The controller normalizes the dynamic listener ports (§3) and the
target-safety artifact is bound to the stable run-configuration identity rather
than a per-attempt port assignment. No live repeat was performed.

---

## 7. Test evidence

Command:

```sh
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/integration/test_macos_stage_b_v2_sandbox.py -q
```

Result: **13 passed, 2 deselected**.

Fixture-exercisable nodes that ran and passed:

- `test_i1_v2_receipt_fixture_is_schema_complete`
- `test_i3_each_companion_predicate_fails_independently[network_client|network_server|environment|remote_tcp|loopback_tcp|dns_udp|proxy_shaped]`
- `test_i3_companions_are_satisfied_on_the_unmutated_pass_candidate`
- `test_i1_controller_entitlement_inventory_uses_the_closed_v2_closure`
- `test_i1_controller_repeatability_projection_normalizes_dynamic_ports`
- `test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence`
- `test_i2_controller_missing_child_window_yields_explicit_not_observed`

Live signed-run nodes, **deselected** (not skipped, not passed):

- `test_i1_signed_app_run_produces_schema_complete_v2_receipt`
- `test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed`

Both carry `@pytest.mark.requires_signed_app` and are selected only by the explicit
`--run-signed-app` flag. Passing `--collect-only --run-signed-app` lists them as
selected; without the flag pytest reports `2 deselected` and never collects them
as passing.

Full existing suite:

```sh
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
```

Result: **782 passed, 2 deselected** (the pre-change baseline was 769 passed; the
13 new fixture-exercisable nodes account for the difference, and the 2 live nodes
are deselected). No pre-existing test was weakened or removed. `denied_stage` and
C12 behavior are unchanged; the production worker was not touched.

---

## 8. Disposition

- Target safety: `target_safety_state = VALIDATED` for the literal
  `stage-b-synthetic-resolver-probe.invalid` under run-config digest
  `38e3496e12b10b6b61ffa1ab5b8c307a52ec49a479bcd4d30d9f39b25841320b`.
- Live signed capture: **NOT EXECUTED** (§5).
- Live predicate states: **NOT_OBSERVED** (no live receipt exists).
- Recorded producer residual: worker `denied_stage` is hardcoded `NOT_OBSERVED`
  (§6.3), which fails C12 stage fidelity even on perfect OS evidence.
- **Stage-B disposition: `NEEDS_WORK`.**
- No Gate promotion, no `PASS`, no `VERIFIED` label is claimed by this document.
