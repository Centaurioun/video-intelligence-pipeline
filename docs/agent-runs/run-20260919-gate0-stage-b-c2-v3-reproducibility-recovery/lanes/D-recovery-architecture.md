# Lane D — Recovery architecture: a byte-reproducible pre-live generation

`run_id`: `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
`lane_id`: `D-recovery-architecture`
Mode: **REVIEW_ONLY / DESIGN ONLY**. No live probe, no hostname or provider attempt, no
network, no model download, no dependency install, no entitlement/signing change, no
MPS/CUDA, no protected media. Exactly one file written: this memo.

---

## 1. Preflight

### 1.1 Mandatory preflight tuple (observed)

| Field | Observed value |
|---|---|
| `run_id` | `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` |
| `lane_id` | `D-recovery-architecture` |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/D-recovery-architecture` |
| `branch` (observed) | `agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/D-recovery-architecture` |
| `base_sha` (contract) | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| `HEAD` (observed) | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| HEAD vs base | **MATCH** |
| branch vs contract | **MATCH** |
| `status --porcelain` at preflight | **empty (clean)** |
| `write_mode` | `REVIEW_ONLY` |
| `allowed_write_paths` | `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/D-recovery-architecture.md` |
| `declared_model` / `declared_reasoning` | `deepseek-flash` / `high` |

**Preflight disposition: PASS — no blocker.**

### 1.2 Observed effective model / reasoning

`effective_model_verification = NOT_OBSERVED_VIA_RUNTIME_SURFACE`.

The DSH runtime surface exposed to this session provides no model, provider, or reasoning-effort
field: the only `DSH_*` variables present are `DSH_HOME`, `DSH_SESSION_ID`, `DSH_SHELL`,
`DSH_WEB_URL`. No provider/model metadata file was read (reading the parent's
`~/.dsh/settings.yaml` inference is out of this lane's read scope and would not be a
runtime-surface verification in any case). Per the parent run ledger
(`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` §"Executor
model policy (this session)"), the harness default is `deepseek-flash / high`, and the `subagent`
tool exposes no override; this lane was dispatched as a `high` architecture lane consistent with
AGENTS.md rule 21. Recorded as **declared-only, not runtime-verified**.

### 1.3 Local read-only environment observation (not part of any frozen capture)

Observed at review time with `sw_vers`, `uname -m`, `ls -d /opt/homebrew/Cellar/<f>/*` and
`shasum -a 256` only. No discovery script, renderer, `codesign`, keychain, DNS, or network call was
executed.

| Item | Observed |
|---|---|
| macOS product version | `26.6.2` |
| macOS build version | `25G83` |
| architecture | `arm64` |
| `mpg123` installed version | `1.33.7` |
| `zstd` installed version | `1.5.7_1` |
| `ffmpeg` installed version | `9.0.1_1` |
| `.stage-b-build/StageBSandboxRunner.entitlements` sha256 | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` |
| `.stage-b-build/host-discovery.json` sha256 | `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f` |

`.stage-b-build/` is **untracked and not gitignored** (`git check-ignore` produced no rule;
`git ls-files .stage-b-build` is empty). The whole tree is working-tree scratch state, which is
exactly why the baseline's renderer input was lost.

---

## 2. Files inspected (read-only)

Authority / state:
- `docs/gates/gate0/COORDINATOR_STATE.md`
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`
  (rows 88/95/158/165/209/241/297; sections "Task 20 — PARTIAL", "Task-20 Step D adjudication
  required", "Task-20 Steps F–J — COMPLETE (round 11)", "Task-20 Step D clause 1 — FINAL
  DETERMINATION", "Round 12 addendum", "OWNER RULING — Step D requires literal BYTE INVARIANCE",
  Steps A–D and DETERMINATION)
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`
  ("Measured baseline values"; Global Constraints; File and Interface Map S24/S25; Task 20
  Steps A–P and the Identity model / Bounded remediation policy)
- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  (§16 repeatability, §27 Execution mode, §28 Swift / re-sign architecture wording, §29 C1 vs
  source identity, §30 executed/verifier source identity incl. §30.4 mismatch disposition, §31
  worker integrity, §36 environment derivation, §37 Stage-A provenance, §41 run-evidence
  durability, §42 tamper-evidence limitation, §43 shared-contract ruling, §44 self-review,
  §45–§51 revision-6 layering)
- `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` (Task 10 freeze
  checks — renderer and `scripts/stage-b-build-app.sh`/`macos` must show empty diffs)

Exact input surface (code read):
- `scripts/stage-b-discover-host.py` (all 127 lines — the discovery schema and every
  environment-derived derivation)
- `scripts/stage-b-render-entitlements.py` (all 27 lines — the renderer and its `FORBIDDEN`
  broadness guard)
- `scripts/stage-b-build-app.sh` (all 23 lines — the governed build/sign sequence and the
  `STAGE_B_*` override surface)
- `scripts/target-safety-validate.py` (`_entitlement_check`, `build_artifact`)
- `scripts/stage-b-signed-controller.py` (`sha256_path`, `entitlement_inventory`,
  `inspect_signature`, `run_config_digest`, `run_config_projection_digest`, `write_run_evidence`,
  `main` CLI surface)
- `src/gate0/feasibility/macos_stage_b_target_safety.py` (all 461 lines — digest convention,
  binding fields, `derive_target_safety_state`)
- `src/gate0/feasibility/macos_stage_b_source_identity.py` (all 217 lines — module scope,
  aggregate digest, `identity_problems`)
- `src/gate0/feasibility/macos_stage_b_verdict.py` (`_v3_target_safety_state`,
  `REQUIRED_REPEATABILITY_FIELDS` region)
- `src/gate0/feasibility/macos_stage_b_v3_predicates.py` (`predicate_repeatability` region)

Artifacts:
- `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/{run-config.json, run-config.sha256,
  source-identity.json, target-safety-artifact.json}` (staged, **untracked**)
- `.stage-b-build/{host-discovery.json, StageBSandboxRunner.entitlements,
  stage-b-v2-run-config.json, codesign-entitlements.txt, designated-requirement.txt}`
- `docs/gate0/macos-stage-b-c2-v2-receipt.md` (baseline digest row) and
  `docs/gate0/target-safety/*.json` (both v2-bound artifacts)
- `tests/gate0/conftest.py:130-150, 859` and
  `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32-38, 88` (where the baseline literal
  is consumed)
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/{ledger.md,
  parent-verification.md}` (parent-side forensics, for consistency — not duplicated here)

---

## 3. The governing clauses this design must satisfy

| Clause | Text (paraphrase, locator given) | Binding force |
|---|---|---|
| **GC-2** | "No entitlement or signing-policy widening; rendered entitlement policy **byte-identical** (Task 3 step 7)" — plan Global Constraints §2 | literal byte identity |
| **P-BASE** | "Baseline rendered entitlement policy sha256 `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`" — plan "Measured baseline values" | literal anchor |
| **P-20D** | "require the rendered entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**; require `network.client` and `network.server` absent; require the designated-requirement form unchanged" — plan Task 20 Step D | literal byte identity + key absence + identity form |
| **S-28** | "a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input" and "A **new executable/app digest is expected** and must create a **new** target-safety and repeatability binding rather than pretending the previous digest still governs. The previous digest's receipts and artifacts are preserved as historical." — spec §28 | literal byte identity **and** the explicit permission for a new generation |
| **S-41** | a tracked exact run-evidence package must carry, among others, the entitlement-inventory digest, the new signed-app digest, `execution_source_identity`, the exact target-safety artifact reference, the run-configuration digest; the v3 target-safety artifact "must be regenerated offline"; expired/stale/v2 bindings must never be silently reused | retention + regeneration |
| **S-42** | "retain and digest-bind raw evidence wherever this Part specifies retention"; "any evidence-reference mismatch fails closed" | retention + fail-closed |
| **S-30.4** | digest mismatch, module-set divergence, dirty in-scope tree, unexpected module, or present in-scope bytecode is a **binding failure**: exit 20, no verdict | source-identity fail-closed |
| **OWNER-R** | "Step D is **literal byte invariance**, not category-, key-set- or semantic-level policy invariance. The baseline … **must not be replaced** with the environment-current digest, and the drift is a **build-input reproducibility problem**, not permission for the policy to drift." | no downgrade, no replacement |
| **FROZEN-TOOL** | historical plan Task 10 freeze checks require empty diffs for `scripts/stage-b-render-entitlements.py` and `scripts/stage-b-build-app.sh macos`; COORDINATOR_STATE records the renderer as having an empty diff versus the approved base | renderer is a frozen surface |

---

## 4. Measured mechanism (the facts the design is built on)

All of the following were produced read-only in this lane. Nothing was written, built, signed,
discovered, or resolved.

**M-1 — the renderer is a pure function of the discovery bytes.** In a fresh interpreter, loading
`scripts/stage-b-render-entitlements.py` by path (import only; `main()` never called) and calling
`render(discovery, discovery["roots"]["output"])` twice, then `plistlib.dumps(..., sort_keys=True)`:

```
render #1 sha256 : 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
render #2 sha256 : 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
on-disk   sha256 : 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
render1 == render2 (bytes) : True
render1 == on-disk   (bytes) : True          length 803 bytes both
baseline c6e5d058… match     : False
```

This is the load-bearing measurement: **the shipped 803-byte entitlement plist was reproduced
byte-for-byte from nothing but the already-written `host-discovery.json` file, with zero host
discovery, zero keychain access, and zero `otool`/`subprocess` activity.** The reproducibility
defect is therefore **not** in the renderer and **not** in determinism. It is entirely a
**retention** defect in the input set.

**M-2 — the renderer's effective input projection is 4 strings out of a 51-line JSON.**
`render()` reads only `roots.{worktree,worktree_src,python,python_runtime,model,synthetic,ffmpeg,
ffprobe}` plus `tool_dependency_roots` plus `python_dependency_roots`; `exact()` then re-resolves,
drops falsy, and `sorted(set(...))`s with a trailing `/`. From the retained current discovery the
effective read list is exactly:

```
/Users/yusuf/Repos/video-intelligence-pipeline-gate0
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/src
/opt/homebrew/Cellar/mpg123/1.33.7/lib
/opt/homebrew/Cellar/zstd/1.5.7_1/lib
```

plus the read-write root `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/`.
Because `exact()` calls `Path.resolve()`, a discovery entry written as the version-stable
`/opt/homebrew/opt/<formula>` would be **re-resolved back to the versioned Cellar path** — the
renderer structurally undoes that normalization.

**M-3 — the output root has two sources and the CLI argument silently wins.**
`stage-b-render-entitlements.py:24` computes `root = a.output_root or d.get("roots",{}).get("output")`.
When a re-render is invoked with a different (or absent) `--output-root` than the capture, the
rendered bytes change while the frozen discovery is untouched. This is an unrecorded second input.

**M-4 — the tool identity has been stable since before the baseline era.**
`git rev-parse HEAD:<path>` equals `git rev-parse b9d92f6:<path>` for all three build scripts:

| Path | blob at HEAD and at `b9d92f6` | sha256 |
|---|---|---|
| `scripts/stage-b-discover-host.py` | `3ce8c3875ddf23539a26c67895dc96179dc3bf23` | `21a5c2f7dfc8e98c8614979b5d291e5a3922c329a9a82f9a2d938409f397673e` |
| `scripts/stage-b-render-entitlements.py` | `77451d264f37d0290175bedacfe7c090371760a8` | `99ec79d5c9346ca6611db244219e23226495e938bd7eae8d194bb502bea93fec` |
| `scripts/stage-b-build-app.sh` | `09060add4a3ae609ae4e9b95c14c83f558346263` | `3513eca7a5cc6ec20bd882e5d5839b8bdf6e0e49a269bf92c25f9dff5f20db05` |

"So the renderer is unchanged" is therefore a **checkable** claim (pin the blob + the file sha256),
not an assumption.

**M-5 — `stage-b-build-app.sh` cannot consume a retained input.** Line 11 unconditionally runs
discovery and writes to `"${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}"`; line 12
unconditionally re-renders from *that* file. There is no mode in which the governed script renders
from a frozen discovery. This is the mechanical cause of the overwrite.

**M-6 — the plan-time baseline literal is never used as a render oracle.** It appears in
`tests/gate0/conftest.py:141` and `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32`
only as a *fixture value* placed into synthetic receipts/identities (conftest:859, integration:38,
integration:88); no assertion compares a fresh render to it. **Re-anchoring a generation-scoped
baseline therefore requires no test change.**

**M-7 — `run_id` is an unbound placeholder in authority.** The plan writes
`docs/gate0/runs/<run_id>/…`; no code or verifier enumerates `docs/gate0/runs`; the literal
`run-20260915-stage-b-c2-v3-prelive` occurs only inside its own run-config and artifact. A new
generation may choose a new `run_id` with **no authority amendment**.

**M-8 — the staged G0 pre-live package is inadmissible for two independent reasons** (both
measured in-memory this lane):

1. Its `source-identity.json` yields
   `identity_problems(...) == ['UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety']`
   → a §30.4 binding failure (exit 20, no verdict) — the identity was computed in a process that
   had already imported an out-of-scope governed module.
2. Its `target-safety-artifact.json` is structurally valid and *was* `VALIDATED` inside its window
   (`2026-09-15T17:25:56Z` → `2026-09-16T17:25:56Z`), but it is now `STALE`, and its
   `configuration_binding.entitlement_inventory_digest` is `3a2c93d0…` — the
   **environment-current** digest. Adopting it would silently *replace* the owner-protected
   baseline, which is precisely what the ruling forbids.

Additionally, `run-config.json` has **no** `entitlement_inventory_digest` key, so that binding
value was supplied out-of-band to the generator and is not retained anywhere.

**M-9 — the app-digest algorithm is pinned in code.** `scripts/stage-b-signed-controller.py:89-104`
`sha256_path()` = sha256 over, for each file sorted by relative path, the UTF-8 relative path
followed by the ASCII per-file sha256. Step E's "sha256 of the signed bundle" is a paraphrase of
this; it must be named explicitly in the generation record (it is not named in the plan).

**M-10 — a `run_config_digest` seam exists.** `run_config_digest(path)` (controller:240) = raw
file-byte sha256, and that is what the receipt and C15 bind. But
`write_run_evidence()` (controller:636-660) writes
`"run_config_digest": "sha256:" + sha256(canonical_bytes(dict(run_config)))` — a *different* value
under the *same field name*, and with a `sha256:` prefix the target-safety artifact's bare-64-hex
field does not use. No predicate consumes that field today, so this is a **disclosed
inconsistency, not a blocker** — but G1 must bind the file-byte digest and must not let the name
ambiguity decide which value governs.

---

## 5. Design, part 1 — input capture

### 5.1 The single normative rule

> **No render may be produced from an input that is not already durably retained, and no evidence
> digest may cite an artifact whose only home is `.stage-b-build/`.**

The G0 failure was an ordering failure: discovery → render → *then* nothing kept the discovery.
The fix is an ordering inversion plus one retained artifact.

### 5.2 Capture order (normative; each step's failure is fail-closed — see §11)

```
C1  freeze the generation identity and the renderer/tool source identity
C2  run discovery ONCE, --output into the tracked package dir
C3  re-read the written file and re-verify its sha256 against a just-computed digest
C4  write MANIFEST.sha256 covering every frozen input, then `shasum -a 256 -c` it
C5  record the resolved output root AND its source (CLI arg vs discovery field); assert agreement
C6  render #1 from the retained discovery -> tracked package dir
C7  write the render digest; re-read the render and verify
C8  record the environment provenance (OS build, arch, package-manager formula versions, python,
    swift) and the signing/bundle identity observations
C9  ONLY NOW: build + sign with the retained render, and observe the signed bundle
C10 re-render and byte-compare (the determinism proof, §8) — this may be run before or after C9
    but must complete before Step M
C11 write generation.json, render-inputs.json, reproducibility-attestation.json
C12 Step M: one evidence-package commit; assert direct-parent binding to the substantive candidate
```

The ordering invariant is **C2 before C6 before C9**: the discovery is retained *before* it is
consumed, and the render is retained *before* it is signed. Every digest is computed from a
**re-read of the file**, never from the in-memory value that produced it (a partial write otherwise
looks valid).

### 5.3 Artifact set and schemas

Root: `docs/gate0/runs/<g1_run_id>/` — **tracked**. Frozen inputs live in
`docs/gate0/runs/<g1_run_id>/build-inputs/`. Paths below are relative to that root.
All *new descriptive* artifacts use canonical JSON (`json.dumps(obj, sort_keys=True, indent=2)` +
a single `\n`) so that their own digests are stable. Frozen observation artifacts keep their
**verbatim original bytes** and are never re-serialized.

| # | Artifact | Format | Schema fields | Role |
|---|---|---|---|---|
| A1 | `build-inputs/host-discovery.json` | **verbatim bytes** exactly as written by `stage-b-discover-host.py` (`json.dumps(..., sort_keys=True, indent=2) + "\n"`) | as emitted: `schema_version` (`stage-b-host-discovery.v1`), `status`, `signing` (`status`,`sha1`,`common_name`), `tools.{swiftc,python,ffmpeg,ffprobe}.{requested,path,digest,status}`, `roots.{worktree,worktree_src,python,python_runtime,ffmpeg,ffprobe,model,synthetic,output}`, `tool_dependency_roots[]`, `python_dependency_roots[]` | **THE frozen renderer input.** Byte-pinned. |
| A2 | `build-inputs/StageBSandboxRunner.entitlements` | **verbatim bytes** from `plistlib.dumps(..., sort_keys=True)` (no added newline) | XML plist: `com.apple.security.app-sandbox` = `true`; `...read-only` = ordered absolute-path array; `...read-write` = array | **The generation render baseline.** Byte-pinned; the object Step D compares. |
| A3 | `build-inputs/MANIFEST.sha256` | `sha256sum` format, `<hex><2 spaces><relative path>` per line, sorted | every file in `build-inputs/` | one-command verification, location-independent |
| A4 | `render-inputs.json` | canonical JSON | `schema_version: "gate0.stage-b-render-inputs.v1"`, `generation_id`, `discovery_ref{path,sha256,schema_version}`, `output_root{literal,source: "CLI_ARG"|"DISCOVERY_ROOTS_OUTPUT",rendered_literal}`, `read_roots_raw[]` (pre-sort/pre-dedup, in the renderer's fixed key order), `read_roots_effective[]` (post `sorted(set())`, with the appended `/`), `read_write_roots[]`, `excluded_roots[]` (roots present but falsy), `derivation` (which discovery field fed each entry), `root_classification[]` (`{root, class, decision}` from §6), `policy_invariants{app_sandbox, entitlement_key_set[], network_keys_present[], forbidden_root_violations[]}` | **descriptive, non-authoritative.** Exists so a reader can see the projection without parsing the plist. It is a *derived view*: no predicate may consume it. |
| A5 | `run-config.json` + `run-config.sha256` | verbatim run-config bytes; digest file | plan Step G/H keys incl. `execution_mode`, `asserted_stage`, all common keys, inert Stage-A-only keys | Step G/H; the digest is the **raw file-byte sha256** (bare 64-hex) |
| A6 | `source-identity.json` | verbatim `compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")` output | spec §30.1 fields | Step F. **Must be produced in a process that has not imported any out-of-scope governed module** (M-8 reason 1), with `PYTHONDONTWRITEBYTECODE=1`, `__pycache__` cleared, run from outside the repo root |
| A7 | `signing-identity.json` | canonical JSON | `schema_version: "gate0.stage-b-signing-identity.v1"`, `identity_common_name`, `identity_sha1`, `designated_requirement` (literal `codesign -d -r-` string), `signature_status`, `bundle_identifier_from_info_plist`, `bundle_identifier_from_signature`, `codesign_executable`, `codesign_version`, `observed_at_utc`, `discovery_signing_agreement` (bool: A1's `signing` block equals this) | records signing identity **and** cross-checks the discovery's independent observation |
| A8 | `bundle-identity.json` | canonical JSON | `schema_version: "gate0.stage-b-bundle-identity.v1"`, `info_plist_sha256`, `cf_bundle_identifier`, `app_digest_algorithm: "sha256_path (relative-name + per-file sha256, sorted)"`, `app_digest`, `signed_executable_sha256`, `codesign_entitlements_observation_sha256`, `designated_requirement_observation_sha256` | Step E, with the algorithm **named** (M-9) |
| A9 | `build-inputs/tool-source-identity.json` | canonical JSON | `schema_version: "gate0.stage-b-tool-source-identity.v1"`, `generation_id`, `tools[]{path, sha256, git_blob_sha, git_commit_sha, git_dirty}`, `python{executable, implementation, version}`, `swift_version` | **the discovery tool identity** and the "unchanged renderer" proof (M-4) |
| A10 | `environment-provenance.json` | canonical JSON | `schema_version: "gate0.stage-b-environment-provenance.v1"`, `os_product_version`, `os_build_version`, `arch`, `kernel_release`, `package_manager{name:"Homebrew", prefix, version, formula_versions{<formula>:<version>}}`, `python{executable,version}`, `swift_version`, `captured_at_utc`, `capture_actor`, `machine_identity: "NOT_OBSERVED"` (see §12 Q5) | environment provenance required by the lane contract |
| A11 | `generation.json` | canonical JSON | `schema_version: "gate0.stage-b-generation.v1"`; §7 fields | generation identity; **non-load-bearing** |
| A12 | `reproducibility-attestation.json` | canonical JSON | `schema_version: "gate0.stage-b-render-reproducibility.v1"`; §8 fields | the determinism proof |
| A13 | `target-safety-artifact.json` | verbatim generator output | `gate0.target-safety-validation-attempt.v1` | Step I, regenerated offline from A5's bytes |
| A14 | `run-evidence.json` | verbatim `write_run_evidence()` output | `stage-b-run-evidence.v1` | Step L/M |

`A1, A2, A5, A13, A14` are digest-bound. `A4, A7, A8, A9, A10, A11, A12` are **declared records**
and are explicitly labelled non-authoritative; the authoritative statement is always a byte
comparison or a predicate derivation, reproduced by an independent certifier.

### 5.4 Tracked vs untracked

- **Tracked:** everything in `docs/gate0/runs/<g1_run_id>/`, plus the run-config, source identity,
  target-safety artifact, the reproducibility attestation, and (Step L) the pre-live intent record
  `docs/gate0/macos-stage-b-c2-v3-receipt.md`.
- **Untracked:** `.stage-b-build/` remains scratch. **Rule:** it may hold only *regenerable*
  intermediate copies. No artifact whose digest is cited by evidence may exist only there.
- Do **not** gitignore `.stage-b-build/`. Leaving it untracked-but-visible makes `git status`
  surface scratch drift; ignoring it would hide exactly the class of state that caused G0.
- The frozen input set must be committed **before or in the same commit as** the evidence it
  supports. Committing inputs after the render is the G0 failure mode.

---

## 6. Design, part 2 — input classification (literal vs environment-derived)

Classification axes: **constitutional/literal** = fixed by authority or by frozen tool source
bytes, no host dependence, must be byte-pinned; **environment-derived** = a measurement of the
host/invocation, which must be *recorded with provenance* and either **pinned-as-recorded** or
**normalized**. Justification is given per row.

| # | Input | Origin | Class | Decision | Justification |
|---|---|---|---|---|---|
| 1 | `host-discovery.json` **whole file** | live host observation (C2) | env-derived | **PIN-AS-RECORDED** | It *is* the input. It must be retained verbatim; the retained bytes are what re-render consumes. |
| 2 | `schema_version`, `status` in the discovery | tool constant | constitutional | **BYTE-PINNED** (inside A1) | Emitted by frozen tool source; changing them means the tool changed, which A9 detects. |
| 3 | `signing.{status,sha1,common_name}` | live keychain | env-derived | **RECORD** (A1, A7, cross-checked) | Renderer ignores it, so it does not affect rendered bytes; but it is the signing-identity observation and must agree with A7 or fail closed. It must **not** be re-derived at live time and presented as the capture-time measurement. |
| 4 | `tools.*.{requested,path,digest,status}` | live host filesystem | env-derived | **RECORD** (A1, A9) | Renderer ignores them; but `swiftc` digest is tool identity, so record it. Never cite as a current-host claim after the capture date. |
| 5 | `roots.worktree`, `roots.worktree_src` | repo checkout path | env-derived (path) | **PIN-AS-RECORDED** | Entitlements must name absolute real paths; a placeholder or `$VAR` would make the sandbox unable to read the worker. Pinning a path that is then existence-checked is honest; substituting a canonical placeholder would break the sandbox and fabricate nothing useful. |
| 6 | `roots.output` / `--output-root` | invocation arg, else discovery field | env-derived | **PIN-AS-RECORDED + RECORD ITS SOURCE** (A4) | Two sources exist and the CLI silently wins (M-3). The provenance record must name which source produced the rendered literal, and re-render must pass the same literal. |
| 7 | `roots.python` | `tool_root(--python)` → `parent` or Cellar root | env-derived | **PIN-AS-RECORDED** | Resolves through the host. Must not be normalized (see §7). |
| 8 | `roots.python_runtime` | `--python` grandparent, `.resolve()`d | env-derived | **PIN-AS-RECORDED** | Same. |
| 9 | `roots.ffmpeg` / `roots.ffprobe` | `tool_root(...)` → `/opt/homebrew/Cellar/ffmpeg/<ver>` | env-derived, **versioned** | **PIN-AS-RECORDED** | Directly versioned. Also: in network-only mode these are inert stubs in the v3 run-config, so the pinned value is a *file-access* scope decision, not a Stage-A dependency. |
| 10 | `roots.model`, `roots.synthetic` | CLI arg, or scraped from a Stage-A receipt | env-derived | **PIN-AS-RECORDED, with existence check** | Stage-A resources that may not exist. Pinning an absent root risks a *spurious sandbox denial* mis-attributed to the hostname probe; hence the §11 `PINNED_ENTITLEMENT_ROOT_ABSENT` gate. |
| 11 | `tool_dependency_roots[]` | `otool -L` closure + `Cellar/<formula>/*/lib` glob (`mpg123`, `zstd`), `sorted(...)[-1]` | env-derived: **versioned + set-membership** | **PIN-AS-RECORDED. NOT normalized.** | This is the drift axis the ledger blamed. It is also **invocation-form dependent** (the parent measured `3a2c93d0…` with 4 read entries and `6de6d8dc…` with 9), so version normalization would not have prevented the failure. |
| 12 | `python_dependency_roots[]` | recursive `otool` walk of `python_runtime` | env-derived: **versioned + set-membership** | **PIN-AS-RECORDED. NOT normalized.** | Same; additionally its content depends on which `.so`/`.dylib` files exist in the venv. |
| 13 | the entitlement **key set** and value types (`app-sandbox` true, exactly two temporary-exception arrays) | frozen renderer source | constitutional | **BYTE-PINNED + INDEPENDENTLY ASSERTED** | This is the security property. Byte equality is necessary but not sufficient: §8 R6 re-asserts it on the frozen bytes so that a byte-identical-but-widened artifact cannot pass on identity alone. |
| 14 | `network.client` / `network.server` absence | authority (spec §28, GC-2) | constitutional | **LITERAL KEY-ABSENCE TEST** | Never restated semantically. |
| 15 | `scripts/stage-b-{discover-host,render-entitlements}.py`, `scripts/stage-b-build-app.sh` source bytes | repo | constitutional | **BYTE-PINNED** (sha256 + git blob SHA, A9) | "Unchanged renderer" is only checkable against pinned bytes. |
| 16 | `run-config.json` bytes | author | constitutional | **BYTE-PINNED** | Step G/H/K; the C15 binding compares exactly these bytes. |
| 17 | `execution_source_identity` (module manifest + aggregate digest) | executed Python scope | env-derived, but derivable deterministically from the frozen commit | **PIN-AS-RECORDED + RE-DERIVABLE** | A6 must be reproducible from a clean checkout at the recorded commit with no out-of-scope module imported. |
| 18 | environment provenance (OS build, arch, formula versions, python/swift versions) | live host | env-derived | **RECORD ONLY** | It never enters the rendered bytes. Its purpose is to explain a divergence and to detect a moved host, not to grant anything. |
| 19 | run/generation identity | author | constitutional | **BYTE-PINNED** | Must be distinct per generation (§7). |

**What must NOT be pinned, because pinning would fabricate provenance:**

- **P-1** Do not hand-author, edit, reformat, or "repair" A1 to reach any target digest. The ledger
  already refused this under the owner ruling; it remains refused.
- **P-2** Do not present a discovery produced by a *different invocation form* as the original
  input of a historical render (this is exactly the parent's falsified-reconstruction hypothesis).
- **P-3** Do not pin a discovery and then silently claim the live host was re-measured. A pinned
  discovery is a *capture-time* observation; any current-host claim built on it is `NOT_OBSERVED`
  unless separately re-observed and the delta recorded.
- **P-4** Do not let a pinned read root be absent at run time without stopping: an absent root can
  manufacture a sandbox denial that could be mis-attributed to the hostname probe. Absence is a
  hard pre-live blocker, never a run.
- **P-5** Do not pin `signing`/`tools` digests as evidence of *today's* host. They are
  capture-time observations; A7's cross-check is about internal agreement, not currency.
- **P-6** Do not pin the *entitlement digest* value by copying it into a run-config field. The
  digest must remain a function of retained bytes; M-8 shows how G0's out-of-band value ended up
  encoding the environment-current digest while Step D failed.

---

## 7. Design, part 3 — the normalization question

**Answer: there is no legitimate normalization that makes the rendered entitlement bytes
environment-invariant while preserving the literal byte-invariance requirement. Pinning-plus-
recording is the honest alternative. There *is* one legitimate normalization, but it is
representational, not rendering.**

### 7.1 The candidate normalizations, evaluated

| Candidate | What it would do | Verdict |
|---|---|---|
| **N-a** Cellar → `/opt/homebrew/opt/<formula>` | strip `<version>` so a formula bump does not change bytes | **REFUSED.** Three independent reasons. (i) It requires modifying `scripts/stage-b-render-entitlements.py`, a frozen surface (GC-2, FROZEN-TOOL), so it needs an authority amendment *and* a new substantive candidate SHA. (ii) `exact()` calls `Path.resolve()`, so the renderer re-resolves `/opt/homebrew/opt/x` back to the Cellar path unless `exact()` is *also* changed — the normalization cannot be confined to the input. (iii) It changes what the entitlement *authorizes*: from "read exactly these library directories, byte-pinned" to "read whatever these formula names resolve to at access time", so the same signed bundle would authorize different library bytes after a formula upgrade. That is not a network widening, but it is a real change in the precision of an authorization and therefore a policy statement change. |
| **N-b** placeholder/variable for `/Users/...` | make the repo root machine-independent | **IMPOSSIBLE.** macOS temporary-exception entitlements require absolute paths; a placeholder makes the worker unable to read its own source. |
| **N-c** canonicalize plist serialization | remove serialization variance | **NO GAIN.** `plistlib.dumps(..., sort_keys=True)` is already deterministic (M-1). |
| **N-d** drop versioned roots, keep only stable roots | avoid version strings | **REFUSED.** Same objections as N-a plus it *changes the read scope* (grants a different path set), i.e. it is an entitlement change, not a reproducibility fix. |
| **N-e** normalize the *input identity representation*: declare and hash the renderer's effective input projection (`render-inputs.json`, A4) | make "byte-identical" anchor to a declared, retained input rather than to an unrecorded file | **ACCEPTED — representational only.** It changes no rendered byte and no tool source. It converts an implicit input into an explicit, hashable one. It does not make the bytes environment-invariant; it makes the *input* accountable. |

### 7.2 Why normalization cannot solve this failure anyway

The dominant drift axis is **set membership and invocation form**, not version strings. The parent's
measurements show two renders on the *same host with the same formula versions*
(`3a2c93d0…`, 4 read entries vs `6de6d8dc…`, 9 read entries) differing purely because the
discovery invocation supplied different tool roots. Version normalization (N-a/N-d) would leave
that axis untouched. And the capture-side fix is strictly cheaper: retaining the discovery makes
**every** axis reproducible at once, because the render is a pure function of the discovery
(M-1).

### 7.3 What evidence would have to exist if normalization were ever adopted

Recorded for completeness, **not recommended**. It would require: an explicit owner amendment to
GC-2/§28 ("unchanged renderer" would no longer hold); a new substantive candidate SHA with RED/GREEN
re-runs and re-certification; a **containment proof** that `realpath(normalized_root)` is inside the
previously pinned root and readable at the same instant; an **inventory-equality proof** that the
entitlement key set and array cardinalities are unchanged and `network.client`/`network.server`
remain absent; a fresh entitlement digest + new target-safety binding; and a normative statement
that the authorized library bytes are now version-loose. Absent all of that, normalization would be
a silent downgrade from byte identity — forbidden by OWNER-R.

---

## 8. Design, part 4 — deterministic re-render proof (before any live execution)

Everything below reads **only** retained bytes and the pinned tool blob. No discovery re-run, no
keychain, no `otool`, no DNS, no network. It is runnable at a later date or on another machine
(see R8).

**R0 — freeze and verify the input set.**
From `docs/gate0/runs/<g1_run_id>/build-inputs/`:
`shasum -a 256 -c MANIFEST.sha256` must report OK for every line. Fail → `CAPTURE_MANIFEST_MISMATCH`.

**R1 — assert the renderer's identity.**
`sha256(A9's renderer path)` equals the recorded `sha256`; `git rev-parse HEAD:<path>` equals the
recorded blob; `git status --porcelain -- <the three scripts>` is empty. Fail →
`RENDERER_SOURCE_IDENTITY_MISMATCH`.

**R2 — render #1 from the frozen discovery.**
Run from an unrelated CWD with `PYTHONDONTWRITEBYTECODE=1`:

```
python3 scripts/stage-b-render-entitlements.py \
  --discovery docs/gate0/runs/<g1_run_id>/build-inputs/host-discovery.json \
  --output <tmp1>/ent.plist \
  --output-root '<the recorded output_root literal>'
```

Assert `sha256(<tmp1>/ent.plist)` equals A2's recorded digest **and** `cmp` reports byte equality
against A2. Fail → `RENDER_NOT_BYTE_REPRODUCIBLE`.

**R3 — render #2: exercise the other output-root source.**
Same input into a different tmp dir from a different CWD, **omitting `--output-root`** so the
discovery's own `roots.output` is used. Assert byte equality with A2. This closes M-3: the two
output-root sources must agree, or the generation fails closed (`OUTPUT_ROOT_SOURCE_CONFLICT`).

**R4 — render #3: prove input-location independence.**
Copy A1 to a different directory (a scratch path), render from the copy, assert byte equality.
Proves the result depends on the discovery's *content*, not its location.

**R5 — negative control (non-vacuity).**
Make a scratch copy of A1 with exactly one additional read root added (e.g. an extra scratch
directory), render from the copy, and assert the digest **differs** from A2. Never touch A1. The
mutation and both digests are recorded in A12. If the control does *not* differ →
`REPRODUCIBILITY_PROOF_VACUOUS`, STOP. (This is a sensitivity control, not input synthesis to hit a
hash: the mutation is in the *opposite* direction from the target and is declared.)

**R6 — policy re-validation on the frozen bytes.**
Parse A2 and assert: `com.apple.security.app-sandbox is True`; the key set is exactly
`{app-sandbox, ...read-only, ...read-write}`; `network.client`, `network.server`, `inherit` are
absent; the read-only array is non-empty and every entry is an absolute path that is **not** a
`FORBIDDEN` root from `stage-b-render-entitlements.py` and not a `/Users/<single-segment>` shortcut;
the read-write array is exactly the declared output root. Fail →
`ENTITLEMENT_POLICY_INVARIANT_VIOLATION` (a security failure, not a reproducibility failure).
**Byte equality is never accepted as a substitute for this check.**

**R7 — signing consequence.**
Build and sign with A2; then observe the signed bundle (`codesign --verify --strict --verbose=4`,
`-dvvv`, `-d -r-`, `-d --entitlements :-`). Assert: CN literal-equals the approved leaf;
`Identifier` literal-equals the bundle identifier; the designated-requirement form literal-equals
the recorded form; and `entitlement_inventory(parsed_observed, complete=True)` equals
`entitlement_inventory(plistlib.loads(A2), complete=True)`. Record
`codesign_entitlements_observation_sha256` **separately** from A2's digest. Do **not** assert raw
byte equality between A2 and the `codesign -d --entitlements :-` serialization unless that relation
is measured for this toolchain; it is `NOT_OBSERVED` here (§12) and must not be assumed.

**R8 — cross-machine / later-date reproduction.**
On a second machine (or a second checkout prefix), copy **only** `build-inputs/` and materialize
the pinned renderer from git (`git show <blob>:scripts/stage-b-render-entitlements.py`), then repeat
R2 and R3. Record OS build, arch, python version, and whether any prefix symlink resolved
differently. Byte equality is *expected* because the frozen discovery already contains concrete
absolute literals and `Path.resolve()` is idempotent for concrete non-existent paths; a divergence
must be **explained by a differing symlink prefix and recorded**, never smoothed over. If no second
machine is available, `cross_machine_reproduction.status = "NOT_OBSERVED"` — a legitimate value, but
it must be recorded rather than implied.

**R9 — emit A12** with: `discovery_sha256`, `renderer{path, sha256, git_blob_sha, git_commit_sha}`,
`python{executable, version}`, `renders[]{index, invocation_argv, cwd, output_sha256,
byte_length}`, `comparisons[]{left, right, method: "BYTE_CMP", result}`,
`negative_control{mutation, output_sha256, result}`, `policy_invariants_recheck`,
`cross_machine_reproduction`, `generated_at_utc`. A12 is itself covered by `MANIFEST.sha256` so it
cannot be edited after Step M.

**Reproduction count.** Three independent renders in the primary environment (R2, R3, R4) plus a
declared negative control (R5) plus one off-host reproduction (R8). Three is the minimum that
exercises *distinct* mechanisms (frozen input, alternate output-root source, input relocation);
repeating the identical invocation a fourth time adds no discriminating power and is not required.

**Comparison method.** Byte comparison (`cmp`) is the primary act; the sha256 is the recorded
summary. Reporting only a matching digest, without a byte compare, is not sufficient evidence.

**Ordering constraint.** R1–R8 must all complete before Step M, and the R5 control's mutation must
never be applied to a retained artifact. Where R7 signs before R8, the signed bundle's
`app_digest` is recorded and the reproducibility verdict remains about the *entitlement* bytes
(Step D), with the app digest explicitly declared a **new** value per §28.

---

## 9. Design, part 5 — generation separation

### 9.1 Yes: preserve G0 as failed, create G1 as a new, fully retained generation

This is exactly what §28 already contemplates ("A **new** executable/app digest is expected and must
create a **new** target-safety and repeatability binding … The previous digest's receipts and
artifacts are preserved as historical").

### 9.2 G0 — freeze as failed (do not repair, do not adopt, do not delete)

- `run_id`: `run-20260915-stage-b-c2-v3-prelive` (unchanged, never reused for a new generation).
- Status: `FAILED` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`.
- Recommended: commit the four staged artifacts **verbatim, unedited**, together with a
  `generation.json` (`gate0.stage-b-generation.v1`) declaring:
  `generation_index: 0`, `generation_status: "FAILED"`,
  `reason_code: "BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE"`,
  `step_d_clause_1_satisfied: false`,
  `step_m_package_created: false`,
  `admissible_for_certification: false`,
  `predecessor_plan_baseline_entitlement_sha256: "c6e5d058…"` (referenced, `satisfied: false`),
  `inadmissibility_grounds: ["UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety",
  "ENTITLEMENT_INVENTORY_DIGEST_IS_ENVIRONMENT_CURRENT", "TARGET_SAFETY_WINDOW_ELAPSED"]`,
  `supersedes: null`, `superseded_by: "<g1_run_id>"`.
  Committing these as **historical-failure evidence** is honest precisely because the manifest says
  they are inadmissible; leaving them untracked risks silent loss or later accidental adoption;
  deleting them is destructive and forbidden.
- Known digests for durable identification even if not committed:

| G0 artifact | sha256 |
|---|---|
| `run-config.json` | `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076` |
| `run-config.sha256` | `46680f953dcbf234913d2c85de8ad8767435cd8fc05afc8a8ffd936dddebdcd9` |
| `source-identity.json` | `647f471070d4c7e55db9d0d29696d5781bfef1bf3fd06dfc089729811a18cb6f` |
| `target-safety-artifact.json` | `0653a10485af6420da89b5555347d45af0cad65c636bd887af5897a556d4c65c` |

- Do **not** create `docs/gate0/macos-stage-b-c2-v3-receipt.md` (S25) for G0. Its absence is the
  Step-M-not-executed fact; record that absence as a field (`step_m_package_created: false`) so it
  is durable rather than merely unobserved.
- Never edit `c6e5d058…` anywhere it appears (plan:40, plan:1653, conftest:141,
  integration-test:32, `docs/gate0/macos-stage-b-c2-v2-receipt.md:117`,
  `docs/gate0/target-safety/…target-safety-validation.json`).

### 9.3 G1 — the new generation

- `run_id` (suggested): `run-<capture-date>-stage-b-c2-v3-prelive-g1`. The `g1` suffix plus a new
  date makes textual collision with G0 impossible and is free of authority constraint (M-7).
- `generation.json` (A11):

```
schema_version            : "gate0.stage-b-generation.v1"
generation_id             : "stage-b-c2-v3-prelive-g1"
generation_index          : 1
generation_label          : "G1"
run_id                    : "<g1_run_id>"
supersedes                : {run_id: "run-20260915-stage-b-c2-v3-prelive",
                            generation_index: 0,
                            status: "FAILED",
                            reason_code: "BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE"}
predecessor_plan_baseline_entitlement_sha256 :
                            "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"
predecessor_baseline_satisfied : false
render_baseline_entitlement_sha256 : "<sha256 of A2>"
render_baseline_discovery_sha256   : "<sha256 of A1>"
entitlement_bytes_provenance       : "RETAINED_FROZEN_INPUT"
substantive_candidate_sha          : "<Step C SHA>"
prelive_evidence_package_sha       : "<Step M SHA or NOT_OBSERVED>"
plan_time_baseline_reused          : false
baseline_replacement_claimed       : false
```

- Reuse prohibition: G0's `target-safety-artifact.json` must not be copied, re-dated, re-signatured,
  or rebound. G1's artifact is regenerated offline from G1's own run-config bytes (Step I).
- **Machine-enforced distinctness** (this is what actually keeps the generations apart; A11 is
  decoration and must never be load-bearing): distinct `run_id` bound into the run-config, the
  Swift attestation/config digest, the worker receipt, the v3 outer receipt, the repeatability
  identity and the run-evidence package (spec §27 rule 4); distinct `run_config_digest`; distinct
  `execution_source_identity_digest`; distinct `app_digest`; distinct
  `target_safety_artifact`/digest; distinct commit SHAs and a distinct directory.
- **Hard wording rule:** `c6e5d058…` may appear in G1 only inside a field whose name states
  non-satisfaction (`predecessor_plan_baseline_entitlement_sha256`, `predecessor_baseline_satisfied:
  false`). Any field that asserts satisfaction, or any G1 artifact whose
  `entitlement_inventory_digest` equals the plan baseline, is a generation-confusion defect →
  `GENERATION_IDENTITY_COLLISION`, STOP.

### 9.4 The honest boundary

**G1 is only legitimate together with the owner amendment in §10.2.** Under the frozen plan as
written, Step D clause 1 requires equality with `c6e5d058…`; a G1 that declares its own retained
baseline while still claiming `STAGE_B_C2_V3_PRELIVE_CANDIDATE_READY_FOR_EXTERNAL_CERTIFICATION`
would be an **unauthorized relaxation of a frozen requirement** — forbidden. So the two honest
outcomes are:

1. **Owner amends the anchor** (§10.2 A/B) → G1 becomes certifiable pre-live under the amended
   clause, with the plan-time literal preserved and marked unsatisfied; or
2. **Owner declines** → G0 remains terminal at `GOAL_BLOCKED_TECHNICAL` /
   `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`, and no G1 pre-live candidate is claimed.
   The reproducibility machinery in this memo is still worth capturing for the *next* authorized
   generation, because it prevents a recurrence.

---

## 10. Design, part 6 — byte-invariance preservation

### 10.1 Must remain literal (no restatement permitted, and none proposed here)

1. The rendered entitlement **file bytes** are the object of comparison; equality is a byte compare,
   not a semantic diff.
2. `network.client` / `network.server` absence is a literal key-absence test.
3. Signing-identity CN, bundle identifier, and designated-requirement form are literal equalities.
4. `run-config.json` bytes and their bare-64-hex file sha256 (Step H/K).
5. The frozen discovery bytes and their sha256.
6. The renderer, discovery, and build-script **source bytes**, pinned by sha256 *and* git blob SHA
   ("unchanged renderer" is meaningless without pinned bytes).
7. The `c6e5d058…` literal itself: never edited, redefined, or claimed satisfied.
8. Task 20 Step M's direct-parent assertions (`EVIDENCE_PACKAGE_IS_THE_CANDIDATE`,
   `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`).
9. §30.4 source-identity binding failures (exit 20, no verdict) — including the `UNEXPECTED_MODULE`
   trap that G0's staged identity already trips.

### 10.2 Could legitimately be restated — but only by the owner, as an **authority change**

These are **not** design choices. This lane proposes them for owner decision and does not apply
them.

- **A — re-anchor Step D clause 1.** Change the *anchor value's provenance* from the plan-time
  literal to a generation-scoped literal derived from a retained, tracked input set. The clause's
  **form** is preserved literally: "a fresh render, produced by the unchanged renderer from the
  generation's retained input bytes, must byte-equal the recorded baseline; `network.client` and
  `network.server` must be absent; the designated-requirement form must be unchanged." Only *which
  literal* is the anchor changes. Rationale: the plan-time anchor's inputs are provably not
  retained, and synthesizing them to hit the hash is forbidden by the owner ruling.
- **B — restate GC-2 / spec §28's "byte-identical rendered entitlement policy".** As written,
  "byte-identical" has no referent other than the lost input set. Restatement: "byte-identical to
  the render of the generation's retained, tracked input set, produced by the **unchanged**
  renderer". The renderer-unchanged and no-widening halves are preserved verbatim.
- **C — disambiguate §41's "entitlement-inventory digest" and the `run_config_digest` field.**
  Two byte objects exist and must never be conflated: (i) the **rendered entitlement file** (the
  object Step D and C07 read; currently the baseline role) and (ii) the **signed-bundle-observed**
  entitlements (`codesign -d --entitlements :-`). §41 should name which one the run-evidence
  package binds. Separately, `run_config_digest` denotes the raw-file digest in the receipt/C15 path
  and the canonical-JSON digest inside `write_run_evidence` (M-10); the amended text should name the
  governing algorithm (recommendation: the raw-file bare-hex digest, which is what Step H and C15
  already use).

Any of A/B/C must be recorded as an explicit owner amendment with a new plan/spec revision number,
must not touch a security rule, must not widen an entitlement, must not authorize a live probe, and
must not retro-edit G0, the plan's baseline row, or any frozen test.

### 10.3 Explicit refusal

This lane does **not** propose, and must not be read as proposing, that Step D be satisfied by
"semantic entitlement-policy equivalence", "identical key set and categories", "network
entitlements provably absent", or any other category/key-set/semantic-level notion. OWNER-R
forecloses all of those. Byte identity is retained **as a mechanism**; only the anchor's provenance
is re-pointed, and only by the owner.

---

## 11. Design, part 7 — minimality

### 11.1 Tier 0 — no new code, no source change, no test change (the smallest change set)

Achieves a byte-reproducible pre-live generation:

1. `cp .stage-b-build/host-discovery.json docs/gate0/runs/<g1>/build-inputs/host-discovery.json`
   (verbatim), then `shasum -a 256` → `MANIFEST.sha256`.
2. Re-render from the retained discovery with the **unchanged** renderer CLI (R2/R3/R4), using the
   §8 procedure.
3. Root-existence preflight over every pinned read root (`test -e`).
4. Capture provenance (`sw_vers`, `uname -m`, `ls -d /opt/homebrew/Cellar/<f>/*`, python/swift
   versions) into A10; capture signing/bundle observations into A7/A8.
5. Write A4/A11/A12 and commit as the Step M package.
6. Freeze G0 (§9.2).

**Requires no change to `src/`, `scripts/`, `schemas/`, `tests/`, or `macos/`.** No test change is
needed either, because the plan-time baseline literal is a fixture value, not an oracle (M-6).

**One real wart in Tier 0:** `scripts/stage-b-build-app.sh` cannot render from a frozen discovery
(M-5). Tier 0 therefore either (a) invokes the two unchanged scripts in the documented order and
then the Swift build + `codesign` steps, rather than using the shell script as the single vehicle,
or (b) accepts the script's own discovery/overwrite into a **scratch** path while the *evidence*
render comes from the retained bytes. Both are procedural choices, not code changes, and either
must be recorded verbatim in the evidence package so the c1–c12 order is auditable.

### 11.2 Tier 1 — small new evidence-capture surface (requires a substantive candidate SHA)

Optional, and only if the owner wants the retention **mechanically enforced** rather than
procedurally auditable:

- a capture/render wrapper (e.g. `scripts/stage-b-capture-render-inputs.py`) that performs C2–C8 and
  §8 R0–R6 atomically, writing digests from re-reads and exiting `20` on any divergence; and/or
- a ~3-line passthrough (e.g. `STAGE_B_FROZEN_DISCOVERY`) in `scripts/stage-b-build-app.sh` so the
  governed build can consume a retained input.

Cost: touches `scripts/`, so it changes the substantive candidate; it must land **before** Task 20
Step C's substantive freeze; it needs RED/GREEN re-runs, a §30 source-identity refresh, and a full
re-certification. **Tier 0 is strictly smaller**, so Tier 1 should be justified only by a desire
for machine enforcement.

### 11.3 Tier 2 — authority amendment (owner only)

§10.2 A/B/C. Not a design choice; not applicable by this lane. Without it, G1 cannot claim a
certifiable pre-live state (§9.4).

### 11.4 Runtime implementation vs documentation — scope boundary for this turn

| Tier | Nature | In scope now? |
|---|---|---|
| Tier 0 | executing the capture/render/compare **commands** and committing evidence artifacts | **No** — runtime/evidence-execution work for a future authorized turn. This lane only specifies it. |
| Tier 1 | **source change** under `scripts/` | **No** — out of scope and unauthorized. |
| Tier 2 | **authority amendment** | **No** — owner-only. |
| This memo | design + measured read-only characterization | **Yes** — the only thing written. |

---

## 12. Design, part 8 — failure modes (how each step fails closed)

| # | Step | Failure condition | Closed behavior |
|---|---|---|---|
| F1 | discovery capture (C2) | discovery exits non-zero, or `status != "OBSERVED"` | `DISCOVERY_NOT_OBSERVED` → STOP before render |
| F2 | discovery digest (C3) | re-read digest ≠ just-computed digest; or the file is unparseable JSON; or `schema_version` ≠ `stage-b-host-discovery.v1` | `CAPTURE_DIGEST_MISMATCH` / `DISCOVERY_SCHEMA_INVALID` → STOP |
| F3 | manifest (C4) | any `shasum -c` line not OK | `CAPTURE_MANIFEST_MISMATCH` → STOP |
| F4 | output root (C5) | `--output-root` literal ≠ discovery `roots.output` | `OUTPUT_ROOT_SOURCE_CONFLICT` → STOP (never pick one silently) |
| F5 | render (C6/C7) | renderer non-zero; empty output; output not parseable as a plist; output digest ≠ re-read digest | `RENDER_FAILED` / `RENDER_DIGEST_MISMATCH` → STOP |
| F6 | determinism proof (R2/R3/R4) | any byte compare non-identical | `RENDER_NOT_BYTE_REPRODUCIBLE` → STOP; Step M not created |
| F7 | non-vacuity control (R5) | mutated input renders identically | `REPRODUCIBILITY_PROOF_VACUOUS` → STOP |
| F8 | policy re-validation (R6) | network key present; unexpected key; empty read-only array; a root equal to a `FORBIDDEN` root or a `/Users/<x>` shortcut | `ENTITLEMENT_POLICY_INVARIANT_VIOLATION` → STOP — **security failure**, never a reproducibility nuance |
| F9 | pinned-root existence | any pinned read root absent/unreadable on the run host | `PINNED_ENTITLEMENT_ROOT_ABSENT` → STOP **before live**; never run and never record the resulting denial as probe evidence (P-4) |
| F10 | source identity (A6) | `git_dirty_in_scope`; `unexpected_modules` non-empty; `pycache_present`; module-set divergence; digest mismatch; a scope module outside the repo | §30.4 binding failure → exit 20, **no verdict**. (G0's staged identity trips this — M-8.) |
| F11 | signing | CN ≠ approved leaf; `Identifier` ≠ bundle id; designated-requirement form changed; observed inventory ≠ frozen projection | `SIGNING_IDENTITY_SUBSTITUTION` / `BUNDLE_IDENTIFIER_DRIFT` / `SIGNED_ENTITLEMENT_INVENTORY_MISMATCH` → STOP |
| F12 | target safety (Step I/J) | artifact not `VALIDATED` under `derive_target_safety_state`; digest mismatch; binding mismatch; window elapsed (`> 86400 s`); C07 `PASS` without a measured inventory digest | `STALE`/`NOT_OBSERVED` → `GOAL_BLOCKED_TECHNICAL`; do not run, do not weaken C15 |
| F13 | generation separation | a G1 field asserts the plan baseline satisfied; G1's `entitlement_inventory_digest` equals `c6e5d058…`; a G0 artifact mutated; G0's `run_id` reused; G0's target-safety artifact adopted | `GENERATION_IDENTITY_COLLISION` → STOP |
| F14 | run-config integrity (Step K) | run-config bytes changed after target-safety generation | `RUN_CONFIG_MUTATED_AFTER_TARGET_SAFETY` → STOP |
| F15 | Step M binding | package SHA == substantive SHA; parent ≠ substantive SHA; the package touched `src/scripts/schemas/tests/macos` | existing assertions → STOP |
| F16 | post-M mutation | any frozen input's digest changes after Step M | STALE by construction (all comparisons are digest-based) → re-run from scratch, never patch |
| F17 | retention violation | an evidence-cited artifact exists only under `.stage-b-build/`, or a digest was computed from an in-memory value instead of a re-read | `EVIDENCE_NOT_RETAINED` → STOP; the package must not be committed |
| F18 | scope | any step would modify the renderer, the entitlement policy, the signing identity, the bundle id, or an existing receipt | forbidden by GC-2/§28/OWNER-R → STOP; requires owner amendment |

Every gate above is **structural or digest-based**, so none of them can be talked past in prose.

---

## 13. `NOT_OBSERVED` items

| # | Item | Status |
|---|---|---|
| N1 | The historical baseline-producing `host-discovery.json` bytes | `NOT_OBSERVED` (parent-verified; not re-searched here — redundant with lanes B/C) |
| N2 | The historical invocation `argv` that produced the baseline discovery | `NOT_OBSERVED` |
| N3 | The historical run-state roots (`model_root`, `output_root`, `synthetic`, `python_runtime`) bound by the baseline | `NOT_OBSERVED` |
| N4 | Whether the baseline was rendered in this worktree path at all | `NOT_OBSERVED` |
| N5 | The baseline plist **bytes** | `NOT_OBSERVED` (only the digest survives) |
| N6 | Whether G0's `entitlement_inventory_digest = 3a2c93d0…` came from a legitimate generator call or a post-hoc value | `NOT_OBSERVED` — the run-config carries no such key, so the value was supplied out-of-band and its argument is not retained |
| N7 | The byte relation between the input plist and `codesign -d --entitlements :-` output for this toolchain | `NOT_OBSERVED` — deliberately not measured and deliberately not asserted in R7 |
| N8 | Cross-machine reproduction of the R2–R4 re-render | `NOT_OBSERVED` — design only; not executed |
| N9 | Machine identity (hostname / hardware UUID) | `NOT_OBSERVED` — intentionally not read, to respect this lane's hostname prohibition (see §14 Q5) |
| N10 | Effective model / reasoning via a runtime surface | `NOT_OBSERVED_VIA_RUNTIME_SURFACE` |
| N11 | Whether a second independent certifier reproduces A12 | `NOT_OBSERVED` — a design obligation, not a result |
| N12 | The `run_config_digest` value that G0 would have bound in its Step M package | `NOT_OBSERVED` — no Step M package exists, and two candidate algorithms exist (M-10) |

---

## 14. Open questions for the owner

1. **Amendment A/B.** Does the owner approve re-anchoring Step D clause 1 (and restating GC-2/§28's
   "byte-identical") to a generation-scoped baseline derived from a retained, tracked input set —
   with the plan-time literal `c6e5d058…` preserved, never replaced, and recorded as `satisfied:
   false`? Byte identity is retained as a mechanism; only the anchor's provenance changes.
2. **G0 disposition.** Approve committing G0's four staged artifacts verbatim, plus
   `generation.json` declaring them `FAILED` / `admissible_for_certification: false` (with the
   `UNEXPECTED_MODULE` and environment-current-digest grounds recorded), as a docs-only
   historical-failure commit? (Recommended over leaving them untracked; deleting them is
   destructive and forbidden.)
3. **Tier choice.** Tier 0 (documented command sequence, no source change, no new SHA, no
   re-certification) or Tier 1 (capture wrapper + optional `stage-b-build-app.sh` passthrough, new
   substantive candidate SHA, full re-certification)?
4. **Digest roles (§10.2 C).** Which byte object does §41's "entitlement-inventory digest" bind —
   the rendered entitlement file, or the signed-bundle-observed inventory? And which
   `run_config_digest` algorithm governs the Step M package field (raw file bytes, or canonical
   JSON — M-10)?
5. **Machine identity.** May the environment-provenance record include a local machine identifier
   (e.g. `uname -n` or the hardware model)? I treated it as `NOT_OBSERVED` to stay strictly inside
   this lane's "no hostname attempt" prohibition; the owner may consider a local read admissible,
   or may prefer `hw.model` + `os_build` only.
6. **Live-generation entitlement scope.** Should the future *live* generation re-use G1's frozen
   entitlement bytes (with F9's root-existence preflight as the staleness guard), or take a fresh
   host capture at run time? I recommend re-using G1's frozen bytes: the code signature already
   binds those bytes, so a fresh capture at the live boundary would reintroduce exactly this
   reproducibility failure at the worst possible moment, whereas the preflight proves the pinned
   roots are present and readable without re-deriving them.
7. **Ambient disclosure (not a decision request).** `write_run_evidence()` labels
   `sha256(canonical_bytes(run_config))` as `run_config_digest`, while the receipt and C15 bind the
   raw-file `run_config_digest` (M-10). No predicate consumes the package field today, so this is
   non-blocking — but it should be named before G1 binds it, so that the G1 package does not carry
   two different values under one field name.

---

## 15. Verdict

**One line:** Freezing the host-discovery bytes as tracked evidence *before* any render and
re-rendering from those bytes with the unchanged renderer makes a new pre-live generation byte-
reproducible with no new code and no policy weakening — the render is provably a pure function of
the discovery, so retention, not normalization or a renderer change, is the whole fix — while
Step D's plan-time literal `c6e5d058…` remains unsatisfiable by any honest means and therefore
requires an explicit owner authority amendment that re-anchors the baseline rather than replacing
it.

**Design status: OWNER-READY — STOPPING AT DESIGN APPROVAL.** No implementation plan, no code
change, no live probe, and no evidence-package commit was produced or is authorized by this memo.
