# Gate-0 Revision-18 Implementation Plan v5 — Moderator Convergence and v6 Remediation Direction

Date: 2026-09-23

## 1. Frozen v5 subject

Reviewed subject:

`66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v5.md`

Plan blob:

`7df69992b520def485eb4a1cda6b7f0fe8982fdd`

Approved Revision-18 authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## 2. Reviewer integrity

All three v5 reviewer branches were independently verified.

### V5R-1

- head: `3d741691a8a1c7575c69b1b65e3138d6a7e9aa33`
- memo blob: `e5c523a33b73f8b5478ecd424ea34094faebac9b`
- exactly one commit ahead / zero behind the frozen subject
- exact merge base
- only authorized memo changed
- verdict: PASS
- material findings: none

### V5R-2

- head: `a92110f1d24f5afffb36e0618c58ebd74513d8dc`
- memo blob: `e8c194ead65461cbd7ce64380b4a95e79b2b1cbc`
- exactly one commit ahead / zero behind
- exact merge base
- only authorized memo changed
- verdict: BLOCKED
- material findings: V5R2-F01, V5R2-F02, V5R2-F03

### V5R-3

- head: `0057c04cfa893686b33ce2ff475ee7614a7ca3e5`
- memo blob: `13f28f68877ae841691943a5ea0e691c1e03c2dd`
- exactly one commit ahead / zero behind
- exact merge base
- only authorized memo changed
- verdict: BLOCKED
- material finding: V5R3-F01

No reviewer mutated plan/spec/ruling/code.

## 3. Moderator verdict

`PLAN_V5_VERDICT = NEEDS_WORK`

After full memo review, direct plan inspection, current repository inspection, exact Revision-18 row inspection and independent pytest-8.3.3 source verification:

- unique material plan blockers = 4
- nonblocking findings = 0
- architecture-decision findings = 0

All four are valid and are:

`PLAN_REMEDIATION_WITHIN_APPROVED_REV18`

Revision 18 remains final and owner-approved.

## 4. Independent corroboration

### Pytest 8.3.3 strict XPASS

Official `pytest-dev/pytest@8.3.3` `src/_pytest/skipping.py` sets a strict XPASS call report to:

- `rep.outcome = "failed"`
- `rep.longrepr = "[XPASS(strict)] " + reason`
- it does NOT assign `rep.wasxfail` in that strict branch.

Therefore v5's recorder claim that strict-xpass reports carry `wasxfail` is false for the pinned version.

### EffectPolicy mismatch / process gap

V5 §5.2 `EffectPolicy` does not carry every field in §10.3's frozen policy JSON. In particular the machine dataclass omits fields such as the literal process-surface table/local-resolution/shell rule while §10.3 depends on them.

Also `os` is safe at module-prefix level while the literal process table omits real process-creation calls such as `os.posix_spawn`; a scanner author would need to widen policy beyond machine-carried truth to reject them.

### Controlled command stdin gap

V5 command-ledger events bind argv/cwd/environment/task-step/marker/exit status but not stdin bytes or digest.

Several exact verification commands execute:

`"$GATE0_PY" - <<'PY'`

Two different Python bodies can therefore have the same ledger argv `python -`.

This is a bounded controlled-run verification defect, not an omniscience objection.

### Adversarial row 160

Exact Rev18 row 160 deterministic case is:

`callable measurer parameter added to production boundary`

with required outcome:

`row 5 negative scan fails`.

V5 maps the mutation to:

`INSERT_SOURCE_FORM target=oracle.surface value=UNKNOWN`.

The entire v5 plan contains no exact source-form definition for that `UNKNOWN` symbol. Adjacent Oracle-isolation rows use semantic names such as `SETTER_HOOK`, `FACTORY`, `REGISTRY`, etc.

The implementation would therefore have to invent the mutation semantics.

## 5. Preserved closures

V6 MUST NOT regress:

- all V5R-1 PASS results:
  - V5-01 fixture binding
  - V5-02 one temp-Git/S7/context lineage
  - V5-03 CensusFS FV8 protocol truth
  - V5-04 shell sink classifier
  - task graph/writer/TDD closure
- exact §7 v5 count arithmetic principle (but v6 test count must be freshly recomputed)
- V5-06 hook-order-independent baseline
- V5-09 exact PRE/POST path-set closure, subject to recomputation if v6 writer surface changes
- V5-10 stable-census expectation separation
- V5-11 oracle expectation separation
- all V5R-3 regression PASS surfaces:
  - VerifiedRepositoryContext direction
  - AnchoredS1 provenance
  - exact-instance opaque handles
  - empty-origin build env
  - M1R one-argument classifier
  - RR18-2-N01
  - exact native serialization
  - exact 32-hop precedence
  - Mach-O 8/54/43
  - five-field N4a primitive
  - P20 closed set
  - row21 retained-only/no-reobservation
  - capability/event honesty
  - NOT_OBSERVED baseline
  - Generation-B blocked state

## 6. Accepted v6 blockers

### V6-01 — strict XPASS terminal classification is wrong for pinned pytest 8.3.3

Source: `V5R2-F01`.

Repair:

- freeze the recorder specifically against pinned pytest 8.3.3 semantics;
- classify strict XPASS before generic call failure;
- exact strict-XPASS recognizer must require call phase, failed outcome and exact pytest-8.3.3 strict-XPASS longrepr form `[XPASS(strict)] ...`, with the pinned-version assumption explicit;
- non-strict XPASS remains recognized from `wasxfail`;
- expected XFAIL remains XFAILED;
- ordinary call failure remains FAILED;
- setup/teardown failure remains ERROR.

Add plan-owned tests for:
- non-strict xpass
- strict xpass
- expected xfail
- ordinary assertion failure
- setup error
- teardown error
- ordinary skip
- double-terminal rejection.

No pytest version change and no dependency install.

### V6-02 — effect policy must be one machine truth and default-deny process-capable calls

Source: `V5R2-F02`.

Repair:

1. make the plan-owned `EffectPolicy` machine type carry every normative §FV3 field with exactly matching names/types; no separate prose/JSON truth may contain extra policy semantics unavailable to the scanner;
2. remove scanner-author discretion by freezing a default-deny callable policy for security-relevant stdlib modules.

A robust closure is:

- any `subprocess.*` call = PROCESS;
- imports of forbidden network prefixes = NETWORK;
- network allowlist empty;
- `multiprocessing` process-creation/import surface is PROCESS or outright forbidden;
- for `os`, freeze an exact PURE/HARMLESS callable allowlist required by planned production code; any other `os.*` call is EFFECT_UNKNOWN => FAIL_CLOSED unless it is one exact approved traversal leaf;
- therefore `os.posix_spawn`, `os.posix_spawnp`, `os.fork`, `os.forkpty`, `os.system`, `os.popen`, `os.spawn*`, `os.exec*` cannot silently pass even if one literal name is forgotten;
- similarly freeze exact harmless callable rules for other security-relevant modules used by production;
- unresolved/dynamic local edges and unknown external imports remain fail-closed;
- local wrapper effects propagate transitively;
- exact process leaves remain only the approved three;
- exact bounded traversal leaf remains only CensusFS list_entries -> os.scandir.

Add positive synthetic falsifiers for at least:
- os.posix_spawn
- os.fork
- subprocess alias
- local wrapper -> process leaf
- network import
- unknown external import
- traversal outside approved leaf.

### V6-03 — controlled command ledger does not bind stdin-driven Python bodies

Source: `V5R2-F03`.

Repair the ledger contract.

Each command event pair must additionally bind exact stdin semantics.

Freeze fields such as:

- `stdin_mode: NONE | EXACT_BYTES`
- `stdin_octets: int`
- `stdin_sha256: str | None`

For every plan-controlled here-doc / `python -` command:

- exact stdin bytes come from the frozen plan command block;
- ledger wrapper captures the exact bytes before execution;
- passes those exact bytes to the child;
- records octet count and SHA-256;
- plan-owned allowed-command manifest freezes the expected stdin digest/count for that task-step.

For commands without stdin:
- mode NONE
- octets 0
- digest null.

START/END pairs must agree on stdin metadata.

Altered here-doc body under identical argv must fail FV4.

Add test that two `python -` commands with equal argv but different stdin digests are not equivalent and the altered body is rejected.

No claim about unobserved out-of-band host activity is added.

### V6-04 — row 160 source mutation symbol is undefined

Source: `V5R3-F01`.

Do not fix only one string without closing the class.

Create a plan-owned closed source-form registry for every `INSERT_SOURCE_FORM` value used by the 316 manifest.

Current v5 uses exactly 13 unique values:

- CALLBACK_PLUGIN_MAP
- DEPENDENCY_MANIFEST
- FACTORY
- IMPORT_RESOLVES
- MODULE_LOADER
- MUTABLE_GLOBAL
- ORDINARY_SYS_PATH
- PRODUCTION_SOURCE_PATH
- REEXPORT
- REGISTRY
- SETTER_HOOK
- TEST_PATH_ONLY_IMPORT_FAILS
- UNKNOWN

Replace `UNKNOWN` with an explicit semantic id such as:

`CALLABLE_MEASURER_PARAMETER`.

Freeze a machine-readable `SyntheticForbiddenSourceForm` registry.

For every used source-form id, specify exactly:

- source-form id;
- artifact kind (Python source / package manifest / dependency manifest / import-resolution fixture / etc.);
- exact target path/module;
- exact bytes or deterministic source template;
- exact AST/import/package property that must result;
- exact post-insertion observation.

`INSERT_SOURCE_FORM` may accept only ids present in this registry.

Every used id appears exactly once; no registry ambiguity.

For row 160, exact source must mechanically instantiate a callable `measurer`
parameter on the relevant production-boundary synthetic source form.

Update row 160's action args and post-mutation invariant digest accordingly.
Normative row id/hash/expected outcome remain bound to the frozen Rev18 row.

Add meta-test:
- remove registry item => fail
- unknown registry id => fail
- substitute wrong source form for row160 => post-mutation/property check fails.

## 7. Required v6 disposition

V5 remains a failed historical plan.

Create one v6 successor from the exact v5 review subject.

Do not mutate v1–v5.

After author self-verification stop at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

The next independent review should be limited to V6-01 through V6-04 and preserved-closure regression.

## 8. Preserved state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_V5_SUBJECT                      = 66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d
FAILED_PLAN_V5_BLOB                         = 7df69992b520def485eb4a1cda6b7f0fe8982fdd
PLAN_V5_VERDICT                             = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_FINDINGS               = 4
ARCHITECTURE_DECISION_REQUIRED              = NO
IMPLEMENTATION_AUTHORIZED                   = NO
IMPLEMENTATION_EXECUTED                     = NO
PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO
```
