# LANE E — GATE-1 FRAMEWORK CONTRACTS (COLD FALSIFICATION)

**LANE_ID:** LANE_E_GATE1_FRAMEWORK

**SUBJECT_SHA:** `458960a855800ff915a7ab26f7f511f6dcfbf557`
(`git rev-parse HEAD` in worktree `.worktrees/software-architecture-completion-20260925-v1/root-o`,
branch `execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`).
Merge-base with canonical main = `72c71b7474968fa2dc88ecf9145489226a4cc986` (candidate is a strict descendant).

**AUTHOR:** fresh cold context. Roots I–N were not authored here. No Root-N success claim was inherited.

---

## REFS/BLOBS VERIFIED

| Object | Expected | Observed | Status |
|---|---|---|---|
| Launcher `docs/handoffs/.../ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | `ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9` | present, read | VERIFIED |
| Master design (planning ref `2527dfb91b80ddd3138ecff14f3bf375c84380b8`) | `bd82a8a878ff28771ff57f98ad617655869c1df7` | present, read §6/§6.5/§6.6 | VERIFIED |
| Master plan | `54a882314f2abcb3e9dacb18c0fd478837591373` | present, read Task 3 | VERIFIED |
| Root-N evidence head | `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | present | VERIFIED |
| Root-N `handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | read from evidence head | VERIFIED |
| Root-N `VERIFICATION_LEDGER.json` / `PROBLEMS.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` / `65c70ff2f0442359561d2eb38002b0fc56450739` | present at evidence head | VERIFIED |
| Canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | present | VERIFIED |
| Root-J durable head / product terminal | `5cc12163cb251b3fc0b48d5785f5690a1701342e` / `bf861a9de7925f91aecdb9c88ffda026864f0c55` | present locally | VERIFIED |

Gate-1 introduction commit on this branch:
`187baad58939c7cfc961c31958d11f5dfd34f263` "feat(gate1): port current-main-native Gate-1 synthetic benchmark framework",
author `Root J root-j@local`, and it **is an ancestor of both Root-J certified heads** (`git merge-base --is-ancestor` → true for both).

---

## COMMANDS

All product/test reads used the Gate-0 sanctioned interpreter; no dependency installation, no provider/model call, no benchmark execution.

```
# identity
git rev-parse HEAD                                   # 458960a855800ff915a7ab26f7f511f6dcfbf557
git merge-base HEAD 72c71b7474968fa2dc88ecf9145489226a4cc986

# scope: every gate1 path is an ADDITION, none exists on canonical main
git diff --name-status 72c71b74 HEAD -- src/gate1 schemas/gate1 tests/gate1   # 50 paths, all "A"
for p in $(git diff --name-only 72c71b74 HEAD -- src/gate1 schemas/gate1 tests/gate1); do
  git cat-file -e 72c71b74:"$p" || echo "NOT_ON_MAIN: $p"; done   # 0 exist on main
git diff --name-only 72c71b74 HEAD -- config/                     # (empty) -> no config/gate1

# gate1 suite, Gate-0 sanctioned interpreter
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate1 -q -p no:cacheprovider
# -> 1 failed, 555 passed in 3.10s

# gate1 suite, non-Gate-0 interpreter (control)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest tests/gate1 --import-mode=importlib -q -p no:cacheprovider
# -> 556 passed in 3.42s

# consolidated falsification reproduction (read-only; temp dirs only)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  .orchestration/software-architecture-completion-20260925-v1/goals/root-o/LANE_E_EVIDENCE/verify_findings.py
```

Note: `env -u PYTHONPATH ... -m pytest tests/gate1` fails collection with
`ModuleNotFoundError: No module named 'gate1'` (14 collection errors), because `gate1` lives under `src/`.
The lane command above adds `PYTHONPATH=src`; this is a documentation/harness discrepancy, not a product defect.

Durable evidence: `LANE_E_EVIDENCE/verify_findings.py`, `verify_findings.gate0.py311.out`,
`verify_findings.venv.py314.out`, plus `probe_1..9.py`, `probe_keywords.py`, `probe_registry.py`, `probe_envelopes.py`
(all under `.orchestration/software-architecture-completion-20260925-v1/goals/root-o/LANE_E_EVIDENCE/`).

---

## STATIC EVIDENCE

**S1 — Gate-1 surface is entirely new relative to canonical main.** 50 changed gate1 paths (16 `src/gate1`, 18 `schemas/gate1`, 16 `tests/gate1`), all status `A`; `git cat-file -e 72c71b74:<path>` succeeds for **0 of 50**. No `config/gate1/**` was created.

**S2 — Authorization is explicit and on-scope.** Master plan Task 3 (`git show 54a882314f2abcb3e9dacb18c0fd478837591373 | sed -n '93,100p'`) states verbatim:
```
### Task 3: Root J — Gate-1 Framework Mainline Closure
**Files:**
- Writable:
  - `src/gate1/**`
  - `schemas/gate1/**`
  - `tests/gate1/**`
  - `config/gate1/**` only if justified
```
Design §6.6 lists the same expected ownership family and §6.5 forbids provider calls, model downloads, winner declaration, real-validity claims, Gate-1 promotion, and silent Gate-0/Gate-2 contract changes. No path outside the authorized family carries Gate-1 content.

**S3 — Schema keyword totality holds.** Every keyword used anywhere in all 18 shipped `schemas/gate1/*.json` is in `schema_validator._SUPPORTED_KEYWORDS` (`src/gate1/schema_validator.py:25-33`) → `UNSUPPORTED KEYWORDS IN SHIPPED SCHEMAS: NONE`. The fail-closed "refuse unknown keyword" property is real and not tripped.

**S4 — Registry/schema closure holds.** 14/14 registry schema identifiers resolve; all 18 shipped schemas parse; `registered but not shipped: []`.

**S5 — `_verify_payload_schemas` runs before semantic dispatch** (`src/gate1/verify.py:184-203` called at `:835`, before `:836-:841`), so payload schema conformance precedes all semantics.

**S6 — `verify.py` contains no reference to `stage_status`** (`grep -rn "stage_status" src/gate1/verify.py` → no match). The only gate1 validation of `stage_status` is enum membership (`src/gate1/descriptors.py:177`).

**S7 — Envelope vocabulary is otherwise uniform.** `ranking_envelope`, `candidate_envelope`, `arm_output_envelope`, `evaluation_envelope` all declare `stage_status` = the 7-value `StageStatus` enum and `provider_status` = the 5-value `ProviderStatus` enum, `additionalProperties:false`, and their property sets are exactly `COMMON_ENVELOPE_FIELDS` (± the documented evaluation-only delta).

**S8 — No Gate-1 path is "unmodified-by-Root-N", because Root-N changed none of them.** `git diff --name-only 5cc12163cb251b3fc0b48d5785f5690a1701342e HEAD -- src/gate1 schemas/gate1`, the same against Root-J's product terminal `bf861a9de7925f91aecdb9c88ffda026864f0c55`, and the same for `tests/gate1` all return **empty**. Root-J's Gate-1 surface reached the candidate byte-unchanged; Root-N's repairs did not touch it. The byte-identity-to-canonical-main question is therefore vacuous for Gate-1: there is no canonical-main Gate-1 path to be identical to (S1), and no later root modified Root-J's additions.

---

## FINDINGS

### F1 — `evaluation_envelope.stage_status` is unverified; an incompletely executed stage is reported `SUCCEEDED` — MATERIAL_NONBLOCKING, LOAD_BEARING = NO
- **Producer:** `src/gate1/control.py:222` unconditionally writes `"stage_status": "SUCCEEDED"` in `_evaluation_envelope`, while the same run's `execution_status` is caller-supplied and independently recomputed (`src/gate1/control.py:257,301`; `src/gate1/evaluation.py:124-180`).
- **Validator gap:** `src/gate1/descriptors.py:172-178` only asserts the value is one of the 7 `StageStatus` members. No layer compares `stage_status` to `execution_status`, `validity`, or `outcome` (`src/gate1/verify.py` never reads the field at all — S6).
- **Observed (Gate-0 python 3.11.9):**
```
producer execution_status=BLOCKED   -> envelope.stage_status=SUCCEEDED report.execution_status=BLOCKED   outcome=NO_CONCLUSION VERIFY=PASS
tamper stage_status=PLANNED   over an executed PASS run -> ACCEPTED (verified outcome=PASS)
tamper stage_status=CANCELLED over an executed PASS run -> ACCEPTED (verified outcome=PASS)
tamper stage_status=FAILED    over an executed PASS run -> ACCEPTED (verified outcome=PASS)
```
- **Falsification result (mission target 2 — CONFIRMED):** an unexecuted/incomplete stage IS reported as complete, and a status transition can assert a stage that was never reached (`PLANNED`) or was cancelled (`CANCELLED`) over a fully executed run, with `verify_run` returning PASS. The field is producer attestation, not recomputed state — inconsistent with the module's own design principle that "no producer conclusion is consulted" (`src/gate1/verify.py:511-512`) and with the recomputation discipline applied to every other envelope field (e.g. `ranking_artifact_digest` at `src/gate1/verify.py:869-870`).
- **Why not blocking:** `VerifiedRun.report` (`src/gate1/verify.py:106-112, 924-933`) is built from the independently recomputed `execution_status`/`validity`/`outcome` and does **not** carry `stage_status`, so the forged attestation does not propagate into the verified result. The defect is confined to the envelope artifact. It becomes load-bearing if any future real-benchmark consumer reads `evaluation_envelope.stage_status` as execution evidence.
- **AFFECTED_PATHS:** `src/gate1/control.py:222`, `src/gate1/descriptors.py:155-193`, `src/gate1/verify.py:822-871`, `schemas/gate1/evaluation_envelope.v1.json:109-118`.

### F2 — Interpreter-dependent divergence in the D4 lineage-depth fail-closed control; one shipped gate1 test fails on the sanctioned interpreter — MATERIAL_NONBLOCKING, LOAD_BEARING = NO
- **Command / observed (Gate-0 python 3.11.9):**
```
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate1 -q -p no:cacheprovider
1 failed, 555 passed in 3.10s
FAILED tests/gate1/unit/test_lineage.py::test_deeply_nested_json_text_fails_closed_with_a_typed_error
E  Failed: DID NOT RAISE <class 'gate1.errors.Gate1Error'>
```
- **Command / observed (non-Gate-0 python 3.14.7):** `556 passed in 3.42s` — the same test passes.
- **Mechanism (root cause, both sides measured):**
```
gate0 3.11.9: json.loads("[" * 2000 + "]" * 2000) -> RecursionError   (swallowed)
venv  3.14.7: json.loads("[" * 2000 + "]" * 2000) -> OK (depth 1999)
```
  On 3.11 the `RecursionError` is caught by `_parsed_json` (`src/gate1/lineage.py:264-271`) which returns `None`, so `_find_label_channel_in_text` (`:319-338`) never re-enters `_find_label_channel` and never reaches the depth guard at `:283-284`; the scan returns `None` silently. On 3.14 the text parses, the structural walk proceeds, and the guard raises `INVALID_ARTIFACT_CHANNEL`.
- **Falsification result (partial):** the assertion in the test's own docstring ("must not escape as a raw `RecursionError`") **is** upheld — no raw `RecursionError` escapes on either interpreter. What fails is the stronger assertion that a typed error is raised: on the sanctioned interpreter the control degenerates from *fail-closed-with-typed-error* to *silent truncation of the scan*. `_candidate_references` (`src/gate1/lineage.py:219-220`) has the same silent `return`. No raw-`RecursionError` escape was found on either interpreter.
- **Scope limit (stated honestly):** structural (native container) over-depth still fails closed on **both** interpreters (`depth=65/300/2000 -> INVALID_ARTIFACT_CHANNEL`); the divergence is confined to the textual-preimage path above the parser's recursion limit (~2000 on 3.11). A depth-300 *textual* payload is still caught on 3.11 because 3.11 parses it and the guard fires — so the practical exposure window is narrow and not reachable through the 14 schema-closed registered artifacts of the current run shape.
- **AFFECTED_PATHS:** `src/gate1/lineage.py:219-220, 264-271, 283-284, 319-338`; `tests/gate1/unit/test_lineage.py:344-350`.

### F3 — `capability_descriptor` `*_status` fields carry two incompatible closed vocabularies — MATERIAL_NONBLOCKING, LOAD_BEARING = NO
- **Schema vocabulary:** `schemas/gate1/capability_descriptor.v1.json` declares `provider_status`, `model_status`, `backend_status`, `runtime_status`, `api_status`, `timing_status`, `validation_status` each as `enum: ["NOT_OBSERVED","REQUESTED","OBSERVED"]` (e.g. `:129-131`, `:142-144`).
- **Runtime vocabulary:** `src/gate1/descriptors.py:26` `_OBS_STATUS = {"NOT_OBSERVED","REQUESTED","OBSERVED"}` for presence checks (`:149-151`), but `provider_status` is separately checked against the **5-value** `ProviderStatus` (`{"SUCCESS","PARTIAL","FAILED","UNSUPPORTED","ESCALATED"}`, `src/gate1/types.py:19-24`) — one vocabulary with no path to the other.
- **Observed (Gate-0):**
```
provider_status=OBSERVED      SCHEMA=ACCEPT  DOMAIN=REJECT(SYNTHETIC_RESOLUTION_FORBIDDEN)
provider_status=SUCCESS       SCHEMA=REJECT(INVALID_ARTIFACT_PAYLOAD)  DOMAIN=REJECT(SYNTHETIC_RESOLUTION_FORBIDDEN)
```
- **Falsification result (mission target 3 — CONFIRMED):** the shipped schema is **not** an adequate description of the contract the code enforces. The schema explicitly admits `provider_status: "OBSERVED"` — which the published schema labels a legitimate *observed* descriptor — and the runtime refuses it. Conversely the runtime's accepted `provider_status: "SUCCESS"` is unreachable because the schema rejects it first. The refusal detail is also misleading: `SYNTHETIC_RESOLUTION_FORBIDDEN` is raised for a value that in a real (`fixture_kind: OBSERVED`) fixture would be legitimate under the schema. The envelope schemas do **not** share this divergence (S7), so it is descriptor-specific.
- **AFFECTED_PATHS:** `schemas/gate1/capability_descriptor.v1.json:128-190`, `src/gate1/descriptors.py:26, 143-151`, `src/gate1/types.py:19-24`.

### F4 — `metric_name` producer/schema divergence: the producer API accepts inputs guaranteed to be refused — MATERIAL_NONBLOCKING, LOAD_BEARING = NO
- **Schema:** `schemas/gate1/evaluation_inputs.v1.json:25` `"metric_name": {"type":"string","enum":["mean_label"]}`.
- **Producer/domain:** `src/gate1/control.py:43-47` (`_ALLOWED_SPEC_KEYS`) admits any `metric_name` string in the closed spec; `MetricRules` only requires a non-empty string (`src/gate1/evaluation.py:34, 40-41`); `recompute_outcome` computes `metrics[rules.metric_name]` generically (`:112-116`).
- **Observed (Gate-0):**
```
run_synthetic(metric_name='mean_label')  -> ACCEPTED
run_synthetic(metric_name='ndcg_at_10')  -> REFUSED(INVALID_ARTIFACT_PAYLOAD)
MetricRules('ndcg_at_10')                -> ACCEPTED (domain permits any metric name)
```
- **Falsification result:** the failure is correctly fail-closed (the run is refused rather than verified), so this is not a fail-open defect. It is a contract-coherence defect: the producer advertises metric-name generality that the shipped schema forbids, and the rejection surfaces late (during post-write payload validation) rather than as a typed producer refusal. The `frozen_evaluation_inputs` registry entry (`src/gate1/artifacts.py:85`) carries `'evaluation_inputs.v1'` as its *schema identifier* but `None` as its `payload_schema_version` pin, so no upstream version binding rejects the value either.
- **AFFECTED_PATHS:** `schemas/gate1/evaluation_inputs.v1.json:25`, `src/gate1/control.py:43-47, 250-257`, `src/gate1/evaluation.py:34-41, 112-116`, `src/gate1/artifacts.py:85`.

### F5 — Three of four shipped envelope schemas are unwired surface; ranking/candidate/arm-output stages bypass the common envelope at runtime — MATERIAL_NONBLOCKING, LOAD_BEARING = NO
- **Observed:** the closed synthetic run produces exactly one envelope artifact (`evaluation_envelope.json`); the other three envelope schemas are never produced and never verified.
```
produced envelope files  : ['evaluation_envelope.json']
shipped envelope schemas : ['arm_output_envelope.v1','candidate_envelope.v1','evaluation_envelope.v1','ranking_envelope.v1']
envelope schema identifiers NOT declared by synthetic_v1_registry: ['arm_output_envelope.v1','candidate_envelope.v1','ranking_envelope.v1']
all shipped gate1 schemas (18); declared by registry (14); shipped-but-undeclared=
  ['arm_output_envelope.v1','candidate_envelope.v1','ranking_envelope.v1','registry.v1']
```
- `validate_envelope` supports all four kinds (`src/gate1/descriptors.py:157, 193`) and is exercised for all four by unit tests, but only the `evaluation` branch has a registered artifact and a `verify_run` call site (`src/gate1/verify.py:840`). `registry.v1` is separately justified: it is the registry declaration contract, loaded via a dedicated path, not a run artifact.
- **Falsification result (mission target 3, partial):** the common envelope is **not** genuinely uniform in the executed pipeline — ranking, candidate, and arm-output stages bypass it entirely; no runtime verification ever constrains those three envelope shapes. This is precisely why F1 survived all 556 tests: no test drives a contradictory `stage_status` through `verify_run`. It is framework-completeness debt, not a fail-open in the artifacts actually produced today.
- **AFFECTED_PATHS:** `schemas/gate1/ranking_envelope.v1.json`, `schemas/gate1/candidate_envelope.v1.json`, `schemas/gate1/arm_output_envelope.v1.json`, `src/gate1/artifacts.py` (`SYNTHETIC_V1_SPECS`), `src/gate1/descriptors.py:155-193`.

### F6 — Control: boundary schema validation is genuinely fail-closed (NOT_A_FINDING)
Malformed / extra-field / missing-field payloads were mutated into a verified run with all outer digests recomputed (test-framework style, `rewrite()`), so only semantics could catch them. All were refused with typed codes:
```
result.json EXTRA {winner:...}      -> SYNTHETIC_NONCLAIM_VIOLATION
result.json MISSING outcome         -> INVALID_ARTIFACT_PAYLOAD
result.json EXTRA benign key        -> INVALID_ARTIFACT_PAYLOAD
evaluation_report.json EXTRA key    -> INVALID_ARTIFACT_PAYLOAD
comparison.json MISSING candidate_ids -> INVALID_ARTIFACT_PAYLOAD
frozen_evaluation_inputs bad comparison -> INVALID_ARTIFACT_PAYLOAD
capability_descriptors row EXTRA/MISSING -> INVALID_ARTIFACT_PAYLOAD
unit_dispositions row EXTRA field   -> INVALID_ARTIFACT_PAYLOAD
ranking_inputs row EXTRA field      -> INVALID_ARTIFACT_PAYLOAD
```
A non-`mean_label` producer request was also refused (`INVALID_ARTIFACT_PAYLOAD`, F4), independently confirming that `validate_document` is live at the boundary rather than vacuous. Mission target 1 ("do the schemas constrain the payloads the code produces, and are they validated at the boundary?") is **substantiated** for every registered artifact.

### F7 — Deferral of preregistration/empirical claims is honoured (NOT_A_FINDING)
- A case-insensitive scan for `winner|superior|outperform|sota|benchmark result|real performance|promot` over `src/gate1/`, `schemas/gate1/`, `tests/gate1/`, and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` returns **only refusal/denylist machinery and its negative tests** — no code, default, docstring, schema description, or test asserts a settled empirical claim or a model/representation winner.
- Fail-closed anchors: `src/gate1/verify.py:91-92` (`_REAL_CLAIM_TERMS`, `_CLAIM_TERMS`), `:164-181` (`_verify_result` rejects claim keys and claim language), `:749-763` (`_verify_envelope_claim_class` refuses `SUCCESS/PARTIAL/FAILED/ESCALATED` provider statuses under a synthetic run, while `UNSUPPORTED` remains permitted because it asserts no invocation). `src/gate1/evaluation.py:5` states no conclusion/winner/promotion is ever emitted.
- `schemas/gate1/result.v1.json` pins `synthetic_nonclaim` by `const` to the exact declared string, and `mode` is `enum:["SYNTHETIC"]`.
- Preregistration wording in `comparison.v1.json:39,49` and `evaluation_inputs.v1.json:5` describes a *frozen declared universe* and explicitly "synthetic test labels … asserts no canonical label truth and no real evidence". `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:70,147,150` keeps Gate-1 comparison as a *future, separately authorized* preregistered activity. No Gate-1 promotion and no real-outcome claim was found.

### F8 — Gate-1 additions are within authorized scope (NOT_A_FINDING)
Master plan Task 3 authorizes `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, and `config/gate1/**` only if justified (S2). All 50 gate1 paths are additions on top of canonical main (S1); no gate1 content sits outside that family; `config/gate1/**` was not created; no canonical-main gate1 path was modified (none exists to modify, so no byte-identity question arises for "unmodified-by-Root-N" Gate-1 paths — every such path is new). The introduction commit is authored by Root J and is an ancestor of both Root-J certified heads.

---

## SEVERITY

| ID | Severity | Load-bearing |
|---|---|---|
| F1 | MATERIAL_NONBLOCKING | NO |
| F2 | MATERIAL_NONBLOCKING | NO |
| F3 | MATERIAL_NONBLOCKING | NO |
| F4 | MATERIAL_NONBLOCKING | NO |
| F5 | MATERIAL_NONBLOCKING | NO |
| F6 | NOT_A_FINDING | NO |
| F7 | NOT_A_FINDING | NO |
| F8 | NOT_A_FINDING | NO |

No CRITICAL, GOAL_BLOCKING, or DEFERRED_EMPIRICAL finding was substantiated. No finding is load-bearing for the
`SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER` disposition on the evidence observed, for the reasons recorded per finding.

---

## LOAD_BEARING

**NO** for every finding. None of F1–F5 blocks the Gate-1 *software framework* from being coherent for future
representation/capability benchmarking, and none permits a forged Gate-1 *empirical* result. F1's forged attestation is
confined to `evaluation_envelope.json` and does not enter `VerifiedRun.report`; F2's divergence leaves no raw
`RecursionError` escape and is unreachable through the current 14 schema-closed registered artifacts; F3/F4 are
vocabulary/coherence divergences whose failure direction is fail-closed; F5 is unwired framework surface.

---

## AFFECTED_PATHS

```
src/gate1/control.py                 (F1:222, F4:43-47,250-257)
src/gate1/descriptors.py             (F1:155-193, F3:26,143-151)
src/gate1/verify.py                  (F1:822-871; F5:840)
src/gate1/lineage.py                 (F2:219-220,264-271,283-284,319-338)
src/gate1/evaluation.py              (F4:34-41,112-116)
src/gate1/types.py                   (F3:19-24)
src/gate1/artifacts.py               (F4:85; F5 SYNTHETIC_V1_SPECS 75-90)
schemas/gate1/evaluation_envelope.v1.json   (F1:109-118)
schemas/gate1/capability_descriptor.v1.json (F3:128-190)
schemas/gate1/evaluation_inputs.v1.json     (F4:25)
schemas/gate1/ranking_envelope.v1.json      (F5)
schemas/gate1/candidate_envelope.v1.json    (F5)
schemas/gate1/arm_output_envelope.v1.json   (F5)
tests/gate1/unit/test_lineage.py            (F2:344-350)
```

---

## REPRODUCTION

Working directory: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`

```
# F2 (the only finding with a failing shipped test)
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate1/unit/test_lineage.py::test_deeply_nested_json_text_fails_closed_with_a_typed_error \
  -q -p no:cacheprovider
# expected here: 1 failed  ("DID NOT RAISE <class 'gate1.errors.Gate1Error'>")
# control, non-Gate-0 interpreter: same command with .venv/bin/python -> 1 passed

# F1, F3, F4, F5, F6 (consolidated, read-only, temp dirs only)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  .orchestration/software-architecture-completion-20260925-v1/goals/root-o/LANE_E_EVIDENCE/verify_findings.py

# full gate1 suite (targeted; never the whole-tree suite)
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate1 -q -p no:cacheprovider

# F8 scope proof
git diff --name-status 72c71b7474968fa2dc88ecf9145489226a4cc986 HEAD -- src/gate1 schemas/gate1 tests/gate1
```

---

## REJECTED_FALSE_POSITIVES

1. **"`_find_label_channel`'s depth cap is broken / label firewall is bypassable."** REJECTED. The cap fires correctly for structural nesting on both interpreters: depth 65/100/300/2000 native payloads all raise `INVALID_ARTIFACT_CHANNEL` (`src/gate1/lineage.py:283-284`). Only the *textual-preimage* path above the parser recursion limit degrades on 3.11, and no registered artifact of the current run shape can carry it (`_reject_label_material`, `src/gate1/verify.py:152-161`, operates on schema-closed payloads with `additionalProperties:false`).
2. **"A raw `RecursionError` escapes the Gate-1 verifier."** REJECTED. No `RecursionError` escaped on either interpreter in any probe; `_parsed_json` (`src/gate1/lineage.py:270`) and the depth guards bound it. F2 is about a *missing typed refusal*, not an escaped exception.
3. **"Gate-1 schemas are not validated at the boundary / validation is decorative."** REJECTED (F6). 12 independent extra/missing/malformed mutations were all refused with typed codes, and even a benign added key to `result.json` is refused.
4. **"Gate-1 introduces a provider/model winner or preregistration outcome."** REJECTED (F7). The only occurrences of winner/superiority language are denylists and the negative tests that prove them.
5. **"Gate-1 additions are unauthorized surface beyond canonical main."** REJECTED (F8). Master plan Task 3 names the exact path family; the design §6.6 expected ownership family matches; no out-of-family path carries Gate-1 content.
6. **"Gate-1 modifies Gate-0/Gate-2 contracts."** REJECTED for the Gate-1 lane's own additions. `schemas/gate0/*.json`, `schemas/gate2/*.json`, and `schemas/vip_fvs/*.json` are modified by *other* roots' work on this branch (J's §6.5 prohibition is on *silent* alteration by Root J); no Gate-1 file touches them. This is outside Lane E's assigned primary surfaces and was not adjudicated here — flagged for the Gate-0/Gate-2 lanes.
7. **"`registry.v1`-style undeclared schemas make the registry incoherent."** REJECTED. `registry.v1` is the registry declaration contract itself, not a run artifact; every one of the 14 *registered* schema identifiers resolves (S4). Only the three envelope schemas are genuinely unwired (F5).
8. **"The envelope is not uniform because `evaluation_envelope` permits evaluation-only fields."** REJECTED. The evaluation-only delta (`gold_label_refs`, `judgment_refs`, `reviewer_refs`, `adjudication_refs`, `label_version_ref`) plus the downstream fields is exactly what `validate_envelope`'s `kind == "evaluation"` branch permits (`src/gate1/descriptors.py:161-165,189-192`), and the pre-evaluation label firewall is enforced (`LABEL_FIELD_FORBIDDEN`). That asymmetry is deliberate contract design, not envelope bypass.

---

## DEFERRED_ITEMS

We named the defects; we did **not** repair them (HARD RULE 1 — review-only). They are returned to the parent for adjudication:

1. F1 — decide whether `evaluation_envelope.stage_status` should be (a) recomputed and cross-checked against `execution_status` in `verify_run`, or (b) removed from the envelope. Owner of the fix must not be Lane E.
2. F2 — decide whether the D4 test's textual-preimage assertion is satisfiable on Python 3.11 at the shipped `json` module's recursion limit, or whether the test must be narrowed / the scan made parser-independent.
3. F3 — reconcile `capability_descriptor`'s `*_status` vocabulary between the shipped schema and `_OBS_STATUS`/`ProviderStatus`.
4. F4 — reconcile `metric_name` between `evaluation_inputs.v1.json`'s single-value enum and the producer/`MetricRules` generality.
5. F5 — either wire ranking/candidate/arm-output envelopes into the run shape or explicitly record them as future-gate surface.
6. Not adjudicated by this lane (out of assigned primary surfaces): the `schemas/gate0/**`, `schemas/gate2/**`, `schemas/vip_fvs/**` modifications present on this branch.
7. NOT_OBSERVED by this lane: real benchmark execution, provider/model behaviour, model/representation winner selection, preregistration outcomes, and any Gate-1 empirical claim — all correctly out of scope and deliberately unexecuted.

---

## LANE_DISPOSITION

**LANE_E_COMPLETE_WITH_MATERIAL_NONBLOCKING_FINDINGS**

Gate-1 framework contracts were attacked on all five assigned falsification axes. Three axes produced substantiated
findings (F1 stage/execution-status coherence; F3/F5 capability-descriptor and envelope uniformity; F2 a
test/interpreter divergence found incidentally); one axis (schema/payload boundary enforcement) **held**, and one axis
(deferral of preregistration/empirical claims) **held**, as did source authorization. No CRITICAL or GOAL_BLOCKING
defect and no load-bearing defect was substantiated on the evidence observed, so this lane does not by itself veto
`SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER`; F1 should nevertheless be adjudicated before any future
real-benchmark consumer treats an envelope's `stage_status` as execution evidence.

No product/test/script/schema/config/doc file was modified. No commit, push, ref update, reset, or clean was performed.
No dependency was installed and no provider/model/cloud call was made. The only writes were under
`.orchestration/software-architecture-completion-20260925-v1/goals/root-o/` (this memo and `LANE_E_EVIDENCE/`).
