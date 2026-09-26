# LANE I — CLI / CONFIG / SCHEMA / API COMPATIBILITY (Root-O cold falsification)

## LANE_ID
`LANE_I_CLI_SCHEMA_API` — Root-O cold falsification lane I, fresh context, review-only.

## SUBJECT_SHA
`458960a855800ff915a7ab26f7f511f6dcfbf557` (frozen software candidate)

Verified:
```
$ git rev-parse HEAD
458960a855800ff915a7ab26f7f511f6dcfbf557
$ git rev-parse --abbrev-ref HEAD
execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer
```
Only untracked state at lane start: `.orchestration/software-architecture-completion-20260925-v1/goals/root-o/` (this lane's own evidence surface).

Compatibility baseline (read-only): canonical main `72c71b7474968fa2dc88ecf9145489226a4cc986`.

## REFS/BLOBS VERIFIED
| Artifact | Expected blob/commit | Observed | Result |
|---|---|---|---|
| Launcher prompt | `ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9` | `git cat-file -t` → `commit` | OK |
| Master design | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git cat-file -t` → `blob` | OK |
| Planning ref | `2527dfb91b80ddd3138ecff14f3bf375c84380b8` | `git cat-file -t` → `commit` | OK |
| Root-N normalized evidence head | `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | `git cat-file -t` → `commit` | OK |
| Root-N `handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | `git ls-tree -r d9533a4f -- .../root-n/` matches exactly | OK |
| Root-N `VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | matches exactly | OK |
| Root-N `PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | matches exactly | OK |
| Root-N `MERGE_CHECKPOINTS.json` | `d7e6cd0af98a456aa2867f07cb8107549e420fd7` | matches exactly | OK |
| Canonical main | `72c71b7474968fa2dc88ecf9145489226a4cc986` | `git cat-file -t` → `commit` | OK |

```
$ git ls-tree -r d9533a4f -- .orchestration/software-architecture-completion-20260925-v1/goals/root-n/
100644 blob ec2e1b4d194654b7b06342a4b68c115f056cdc39  .../REPAIR_EVIDENCE.json
100644 blob d7e6cd0af98a456aa2867f07cb8107549e420fd7  .../MERGE_CHECKPOINTS.json
100644 blob 65c70ff2f0442359561d2eb38002b0fc56450739  .../PROBLEMS.json
100644 blob 9523a8c18c0230072f032b951d0f4da01c2bc9fe  .../VERIFICATION_LEDGER.json
100644 blob e10effb716adb5b461cfccb492460fb7cc9ecdae  .../handoff.json
100644 blob c7010b6c53ede953eae027625d89319e908bbb84  .../CONTEXT.md
```
Every authoritative input resolved. No `ROOT_O_BLOCKED_STALE_INPUT` condition arose for this lane's inputs.

## COMMANDS
All commands run from the lane worktree root. Scratch under `/tmp/root-o-lane-i/`; no repository file other than this memo was created or modified.

```bash
# identity / frozen inputs
git rev-parse HEAD
git cat-file -t ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9
git ls-tree -r d9533a4f1998717984f5cb1e46e6259da54ec2ef -- .orchestration/.../goals/root-n/

# K public interface digest (READ-ONLY: no --json, so nothing is written)
PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-i/interface_digest.py

# independent K substrate schema check
PYTHONPATH=src:experiments .venv/bin/python -c "...storage.SCHEMA_SQL sha256..."

# compile / import sanity
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m compileall -q src experiments
PYTHONPATH=src:experiments .venv/bin/python -c "<import every src/ + experiments/ module>"

# import graph + cycle detection (AST, runtime vs function-body vs TYPE_CHECKING)
.venv/bin/python /tmp/root-o-lane-i/import_graph2.py "$PWD"

# CLI arg-surface + public-symbol diff main -> candidate
git show 72c71b74:src/gate0/cli.py | grep -oE 'add_argument\("[^"]+"' | sort -u   # vs candidate
git show 72c71b74:src/vip_fvs/cli.py | grep -oE 'add_argument\("[^"]+"' | sort -u  # vs candidate
git ls-tree -r 72c71b74 -- src/ | ... <per-module AST public-name diff>            # vs candidate

# config fail-closed probes (15 cases)
PYTHONPATH=src .venv/bin/python /tmp/root-o-lane-i/config_probe.py

# schema/producer cross-checks
.venv/bin/python /tmp/root-o-lane-i/enum_drift2.py "$PWD"
.venv/bin/python /tmp/root-o-lane-i/keyset_drift.py "$PWD"
.venv/bin/python /tmp/root-o-lane-i/artifact_conformance.py        # subset JSON-Schema validator
PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-i/review_bundle_probe.py

# runtime load-bearing inventory proof
PYTHONPATH=src:experiments .venv/bin/python -c "from gate3.runmanifest import load_bearing_files, LOAD_BEARING_SURFACES; ..."

# targeted CLI malformed-input probes
PYTHONPATH=src:experiments .venv/bin/python -m vip_fvs.cli index-sources --sources <file> ... --fake-embedder

# targeted tests (never the whole tree)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest --import-mode=importlib \
  tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py tests/vip_fvs/unit/test_coordinator.py \
  tests/vip_fvs/adversarial/test_k_cli_falsify.py -q -p no:cacheprovider
PYTHONPATH=... .venv/bin/python -m pytest --import-mode=importlib \
  tests/gate0/unit/test_producer_schema_coherence.py tests/gate0/unit/test_schema_validation.py \
  tests/gate0/unit/test_schema_validator_fidelity.py -q -p no:cacheprovider
PYTHONPATH=... .venv/bin/python -m pytest --import-mode=importlib \
  tests/vip_fvs/unit/test_real_preview_receipt.py tests/vip_fvs/unit/test_real_receipt.py \
  tests/vip_fvs/unit/test_human_decision_schema.py tests/vip_fvs/adversarial/test_preview_receipt_adversarial.py \
  -q -p no:cacheprovider
```

## STATIC EVIDENCE

### S1 — K public-interface digest is preserved exactly (mission item: K interface frozen)
```
$ PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-i/interface_digest.py
K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
MISSING_SYMBOLS=none
```
Expected `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18` → **exact match, no missing symbols**. Independently confirmed the substrate schema is byte-identical rather than relying on the aggregate digest alone:
```
SCHEMA_SQL sha256: 833a6680f7e26956c88ac2502e8f2692b81a4042044e51889c5d3e9c42e98650
SCHEMA_SQL len   : 1983
stored interface_digest.json entry: {'digest': '833a6680f7e2...8650', 'kind': 'str', 'length': 1983}   # EXACT
```
Note (cross-reference, **not re-claimed**): the digest surface omits the DEF-8 seam and its wire labels — already reported by the sibling Lane F as `F-LANE-F-005`. See DEFERRED_ITEMS.

### S2 — the new `bind_prepared_real_source` seam matches the approved signature exactly
```
$ PYTHONPATH=src:experiments .venv/bin/python -c "import inspect; from vip_fvs.source_adapter import bind_prepared_real_source as f; print(inspect.signature(f))"
(prepared: "'RealSourcePreparationResult'", *, inventory: 'InventoryPayload', policy: 'PolicyDecision',
 inventory_envelope: 'ArtifactEnvelope | None' = None) -> 'SourceBinding'
```
Approved form (`root-n/handoff.json` `/repairs/DEF-8/api`, and Root-N design §8.2):
`bind_prepared_real_source(prepared, *, inventory, policy, inventory_envelope=None) -> SourceBinding` — **exact match**: single positional, three keyword-only, `inventory_envelope` defaults `None`, return `SourceBinding`. `src/vip_fvs/source_adapter.py:472-478` (definition), `:603-611` (constructs `SourceBinding`, returns `order_source_bindings((binding,))[0]`).

### S3 — no CLI argument was removed; the CLI surface is additive only
```
$ # main vs candidate, extracted add_argument literal names
gate0 CLI:            main args:  8   cand args:  8   REMOVED: <none>   ADDED: <none>
vip_fvs CLI:          main args: 27   cand args: 29   REMOVED: <none>   ADDED: --invocation-ref, --top-k
persistent_local_index CLI: main: 10   cand: 10   diff → IDENTICAL
```
`src/vip_fvs/cli.py` subcommands on the candidate: `run`, `prepare-real`, `resume-real`, `preview-real`, `index-sources`. No subcommand was removed or renamed relative to canonical main.

### S4 — no public symbol was removed or renamed in any shared `src/` module
Per-module AST comparison of every module-level public `def`/`class`/UPPER_CASE constant, for all 86 modules that exist in both main and candidate:
```
files compared: 86
REMOVED public symbols: <none>
files in main src/ deleted in candidate: <none>
```
New files are purely additive (28): `src/gate1/*` (16 modules) and `src/gate2/*` (11 modules) + `src/gate1/__init__.py`. No caller can be broken by a removed/renamed name; no `src/` file was deleted.

### S5 — no runtime import cycle; one deferred-import pair only
AST import graph (113 modules; edges classified runtime / function-body / `TYPE_CHECKING`):
```
=== RUNTIME-ONLY CYCLES ===
NONE
=== ALL-EDGE CYCLES ===
   gate0.launcher_attestation -> gate0.stages.preflight -> gate0.launcher_attestation
```
Both edges of that pair are function-body imports, so there is no import-time cycle and no partially-initialized-module hazard:
```
gate0.launcher_attestation runtime -> ['gate0.canonical_json', 'gate0.identity']
gate0.launcher_attestation deferred-> ['gate0.stages.preflight']
gate0.stages.preflight     runtime -> ['gate0.identity', 'gate0.policy']
gate0.stages.preflight     deferred-> ['gate0.launcher_attestation']
```
Cross-package runtime layering (complete set):
```
gate2   -> gate0   (14 edges: canonical_json, identity)
vip_fvs -> gate0   (6 edges via source_adapter: canonical_json, contracts.types, identity, inventory, policy, stages.inventory)
vip_fvs -> gate3   (8 edges via real_plan / real_source_service: authority, editorial, placement, plan, rational, refinement, timeline)
```
No upward/inverted edge was found. The mission's example hazard (gate1 importing gate3) does not exist:
```
$ grep -rn "^from gate[0-9]\|^import gate[0-9]" src/gate1/     → (no output)
$ grep -rn "^from \.\.\|^from \.\.\." src/gate1/*.py            → (no output)
```
`gate1` imports nothing outside itself and **nothing in `src/` imports `gate1`** (`grep -rn "gate1" --include=*.py src/ scripts/` outside `src/gate1/` yields only a comment string and a forbidden-path constant). `gate3` likewise imports none of `gate0/gate1/gate2`, consistent with its own guard `src/gate3/gate_guard.py:2 FORBIDDEN_GATES={"gate0","gate1","gate2"}`.

### S6 — config key compatibility: schema, shipped default and code agree, and the loader fails closed
Schema `required` vs code `_REQUIRED` (`src/gate0/config.py:40-51`) is exact for all 10 sections:
```
ok corpus (5)  ok windows (5)  ok sampling (4)  ok thresholds (6)  ok model (9)
ok runtime (7) ok policy (9)    ok tie_rules (4) ok sandbox (13)    ok blinding (6)
top-level: schema required == code _TOP → True
```
Shipped `config/gate0/default.json` loads against `schemas/gate0/config.json` + `requirements/gate0.lock`:
```
P0 shipped default      : ACCEPTED digest=fbab74c76529a795
```
15/15 malformed / drifted / missing inputs refused (never silently defaulted):
```
PASS unknown top-level key            REFUSED(ConfigError: unknown field: $.extra_section)
PASS unknown nested key               REFUSED(ConfigError: unknown field: $.corpus.bogus)
PASS removed required nested key      REFUSED(ConfigError: required field: $.windows.half_open)
PASS removed required section         REFUSED(ConfigError: required field: $.sandbox)
PASS wrong enum value                 REFUSED(ConfigError: schema enum at $.corpus.relation_policy)
PASS wrong config type                REFUSED(ConfigError: schema type at $.corpus: expected object)
PASS retention missing class          REFUSED(ConfigError: required field: $.retention.TOMBSTONE)
PASS retention extra field            REFUSED(ConfigError: unknown field: $.retention.TOMBSTONE.x)
PASS query count drift                REFUSED(ConfigError: schema invariant at $.corpus.evaluation_query_count)
PASS python_version drift             REFUSED(ConfigError: schema enum at $.runtime.python_version)
PASS model.dtype drift                REFUSED(ConfigError: schema enum at $.model.dtype)
PASS provider_model_boundary flip     REFUSED(ConfigError: schema enum at $.policy.provider_model_boundary)
PASS malformed JSON                   REFUSED(ConfigError: invalid config: Expecting property name ...)
PASS missing file                     REFUSED(ConfigError: invalid config: [Errno 2] No such file ...)
PASS JSON array not object            REFUSED(ConfigError: config must be an object)
```

### S7 — the new seam's refusal map is total (no unreachable / missing reason)
`src/vip_fvs/source_adapter.py` `_REFUSAL_MESSAGES` vs `_refuse_binding(...)` call sites:
```
_REFUSAL_MESSAGES keys: 24
_refuse_binding call sites: 44
CALL SITES WITH NO MESSAGE (would KeyError): NONE
DECLARED BUT NEVER CALLED: NONE
DYNAMIC (non-literal) reason args: NONE
```
Every refusal path raises a stable `ValueError` with a named `SOURCE_BINDING_*` token; no path can degrade into a `KeyError`.

### S8 — CLI runtime malformed-input handling emits exactly one JSON and refuses
`vip_fvs.cli index-sources` (the CLI surface over `run_multi_source`), all with `--fake-embedder`:
```
malformed --sources JSON : exit=1 stdout_lines=1 {"all_checks_passed": false, "error": "Expecting property name enclosed in double quotes: line 1 column 3 (char 2)"}
empty sources[]          : exit=1 stdout_lines=1 {"all_checks_passed": false, "error": "INVALID_MULTISOURCE_MANIFEST"}
nonexistent source path  : exit=1 stdout_lines=1 {"all_checks_passed": false, "error": "[Errno 2] No such file or directory: '/private/tmp/.../missing.mp4'"}
```
No traceback, no partial writes, non-zero exit, exactly one JSON document on stdout. Argparse-level failures (`--top-k abc`, missing required options, unknown subcommand, no subcommand) exit 2 with usage on stderr and **zero** JSON documents — consistent with Root-K's recorded `ADJ-2` (see DEFERRED_ITEMS).

### S9 — import / compile sanity across the whole product tree
```
$ PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m compileall -q src experiments
COMPILEALL_EXIT=0
$ <import every module under src/ and experiments/>
imported OK: 128   FAILED: 5
  FAIL experiments.persistent_local_index.tests.test_cli_e2e: ModuleNotFoundError: No module named 'conftest'
  FAIL experiments.persistent_local_index.tests.test_indexer: ModuleNotFoundError: No module named 'conftest'
  FAIL experiments.persistent_local_index.tests.test_search: ModuleNotFoundError: No module named 'conftest'
  FAIL experiments.persistent_local_index.tests.test_search_materialization: ModuleNotFoundError: No module named 'conftest'
  FAIL experiments.persistent_local_index.tests.test_source_lifecycle: ModuleNotFoundError: No module named 'conftest'
```
All 128 production modules import cleanly. The 5 failures are pytest test modules that import a bare `conftest`; they only resolve when `experiments/persistent_local_index/tests` is on `PYTHONPATH` (it is, in the sanctioned non-Gate-0 command). Not a product defect.

### S10 — targeted suites on the touched surfaces pass
```
tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py tests/vip_fvs/unit/test_coordinator.py
tests/vip_fvs/adversarial/test_k_cli_falsify.py
→ 97 passed, 2 xfailed in 3.52s

tests/gate0/unit/test_producer_schema_coherence.py tests/gate0/unit/test_schema_validation.py
tests/gate0/unit/test_schema_validator_fidelity.py
→ 85 passed in 2.45s

tests/vip_fvs/unit/test_real_preview_receipt.py tests/vip_fvs/unit/test_real_receipt.py
tests/vip_fvs/unit/test_human_decision_schema.py tests/vip_fvs/adversarial/test_preview_receipt_adversarial.py
→ 122 passed in 0.34s
```
The 2 xfails are the Root-K-pinned non-conformances (`DEF-3`, `ADJ-2`); see DEFERRED_ITEMS. Root O's central whole-tree run is the authority for suite totals; this lane ran targeted execution only, per instruction.

## FINDINGS

### I-001 — `gate3` declares `schemas/gate3` as a load-bearing inventory surface that does not exist, and the inventory silently skips a missing surface instead of refusing
**SEVERITY**: MATERIAL_NONBLOCKING
**LOAD_BEARING = NO**

*Producer declaration* — `src/gate3/runmanifest.py:16`:
```python
LOAD_BEARING_SURFACES=("src/gate3","tests/gate3","schemas/gate3","scripts")
```
*documented as* "Recursive load-bearing surface FR-08 must inventory, relative to the repository root" (`:15`), for the FR-08 requirement "a complete recursive load-bearing digest inventory" (`:3-4`).

*Fail-open site* — `src/gate3/runmanifest.py:34-37`:
```python
for surface in LOAD_BEARING_SURFACES:
    base=root/surface
    if not base.is_dir():
        continue
```
A surface that is absent contributes zero files and produces **no** failure entry, no `DIGEST_MISMATCH`, and no reason token. The consumer `reconcile_output_artifact_digests` (`:70-75`) records a `DIGEST_MISMATCH` only for a *declared entry whose file cannot be resolved* — it cannot observe a wholly absent surface.

*Observed*:
```
$ PYTHONPATH=src:experiments .venv/bin/python -c "from gate3.runmanifest import load_bearing_files, LOAD_BEARING_SURFACES; ..."
LOAD_BEARING_SURFACES = ('src/gate3', 'tests/gate3', 'schemas/gate3', 'scripts')
  surface 'src/gate3':    exists=True  files_in_inventory=32
  surface 'tests/gate3':  exists=True  files_in_inventory=23
  surface 'schemas/gate3': exists=False files_in_inventory=0
  surface 'scripts':      exists=True  files_in_inventory=6
total files in load-bearing inventory: 61
```
*The surface is genuinely absent, not merely relocated*:
```
$ git ls-tree -r 458960a8 -- schemas/ | <dirs>
schemas/gate0
schemas/gate1
schemas/gate2
schemas/vip_fvs
$ git ls-tree -r 72c71b74 -- schemas/ | grep gate3   → NO gate3 in main schemas
```
13 gate3 schema documents do exist in the object database, but only on branches that were never merged (`authority-lane/*`, `green/*`, `red/*`, `disc/*`, `gen2/*`, `cert3/*`, `rem/*`, `experiment/gate3-*`) — e.g. `schemas/gate3/ingress_candidate.json`, `run_manifest.json`, `qc_report.json`, `editorial_decision.json`, `verifier_attestation.json`, `presentation_manifest.json`, `refinement.json`, `prerevision.json`, `edit_plan_revision.json`, `mapping_artifact.json`, `fixture_attestation.json`, `module_execution_records.json`, `timeline_placement.json`:
```
$ git log --all --pretty=format: --name-only -- schemas/gate3/ | sort -u
schemas/gate3/AGENTS.md
schemas/gate3/edit_plan_revision.json
... (13 .json + AGENTS.md)
$ git cat-file -e 458960a8:schemas/gate3/ingress_candidate.json   → fails (absent)
```

*A dangling consumer reference also exists* — `src/gate3/ingress.py:123`:
```python
# FX-8 / A.1 (`schemas/gate3/ingress_candidate.json:42`): the field is pinned to
```
This is a comment/docstring provenance citation (not a runtime load), so no runtime path breaks — but the cited normative artifact is not in the frozen candidate.

*Why this is not CRITICAL / not GOAL_BLOCKING*: (a) nothing in the candidate opens a `schemas/gate3/**` file at runtime (`grep -rn "schemas/gate3" src/ tests/ scripts/ docs/` yields only `src/gate3/runmanifest.py:16`, the `src/gate3/ingress.py:123` comment, and `tests/gate3/*` cases that build their **own** temporary `schemas/gate3/` directory under `tmp_path`); (b) the condition is **pre-existing in canonical main** and is therefore not caused by the I→J→K→L→M integration or by Root-N's two source edits; (c) gate3's own test suite passes. The defect is the silent omission in a surface the code itself calls load-bearing, i.e. a fail-open in evidence completeness rather than a runtime break.

*Affected paths*: `src/gate3/runmanifest.py:16` , `src/gate3/runmanifest.py:34-37` , `src/gate3/ingress.py:123` , `schemas/` (absent `schemas/gate3/`)

*Reproduction*:
```bash
cd <worktree-root>
git ls-tree -r 458960a855800ff915a7ab26f7f511f6dcfbf557 -- schemas/   # no gate3
PYTHONPATH=src:experiments .venv/bin/python -c "
import sys; sys.path.insert(0,'src')
from gate3.runmanifest import load_bearing_files, LOAD_BEARING_SURFACES
import os
fs=load_bearing_files('.')
for s in LOAD_BEARING_SURFACES:
    print(s, 'exists=', os.path.isdir(s), 'inventory=', sum(1 for f in fs if f.startswith(s+'/')))
"
```

### I-002 — six `schemas/gate2/*.json` documents and `schemas/vip_fvs/review_bundle.json` are published but read by no consumer; producers hand-mirror them instead (generalization of the Lane-E gate1 class)
**SEVERITY**: MATERIAL_NONBLOCKING
**LOAD_BEARING = NO**
**No producer/schema divergence was substantiated** — see REJECTED_FALSE_POSITIVES R-2/R-3. The finding is enforcement coverage, not present drift.

*No consumer exists.* No `open()`/`read_text()`/`json.load()` of any `schemas/gate2/*.json` or `schemas/vip_fvs/review_bundle.json` appears anywhere in `src/`, `tests/`, `scripts/`, `experiments/`:
```
$ grep -rn "schemas/gate2" --include='*' . | grep -v /.orchestration | grep -v '\.pyc'
  → only SCHEMA_DISPATCH *name* strings, classify_write_path() path strings, docstrings/comments,
    and write-boundary tests that treat the path as a string (test_write_boundary.py:70,251)
```
The gate2 producer instead *declares* the schema document by name (`src/gate2/artifacts.py:174-197`):
```python
SCHEMA_DISPATCH = MappingProxyType({
  "preregistration.json": SchemaBinding("preregistration.json","preregistration","preregistration.json",
                                        "gate2.preregistration.v1", MEDIA_TYPE_JSON, "json_object"),
  ... "bundle.json": SchemaBinding(BUNDLE_MANIFEST_PATH,"manifest","evidence_bundle.json", ...)})
```
and the only test over it asserts the *names*, not the documents' contents (`tests/gate2/integration/test_bundle_verifier.py:1471-1490` compares tuples of strings; `tests/gate2/unit/test_artifacts.py:438-441` asserts `schema_document == "measurement.json"` etc.). There is no `jsonschema` in the runtime (verified: `import jsonschema` → `ModuleNotFoundError`), so the published documents cannot currently be enforced even by a test. The single-occurrence schema with zero references anywhere at all is `schemas/vip_fvs/review_bundle.json` (`grep -rn "review_bundle.json" src/ tests/ scripts/ experiments/ docs/` → only three historical `docs/agent-runs/...` memos, 0 in `src/`/`tests/`).

*Contrast (this is why the gap is real and not merely stylistic)*: gate0 **does** validate producers against the published schemas end-to-end — `tests/gate0/unit/test_producer_schema_coherence.py` runs the success and FAILED producer paths through `--schemas` (`test_producer_success_and_failed_paths_are_schema_valid_end_to_end`, `:285`) and its 85 tests pass. The two `vip_fvs` **receipt** schemas are likewise loaded and enforced by tests (`tests/vip_fvs/unit/test_real_receipt.py:82,119`, `test_real_preview_receipt.py:58,380`, `test_preview_receipt_adversarial.py:730,849,856,903`).

*Adversarial counter-check (drift search came back empty)*: I hand-verified the maintainers' mirrors against the published documents —
```
gate2/preregistration.json::required(32)        vs contracts.PREREGISTRATION_REQUIRED_FIELDS(32)   EXACT
gate2/evidence_bundle.json::required(11)        vs artifacts.MANIFEST_KEYS(11)                      EXACT
gate2/decision.json::required(8)                vs decision.DECISION_DOCUMENT_FIELDS(8)             EXACT
gate2/measurement.json::$defs.attemptRecord(9)  vs artifacts.ATTEMPT_ROW_FIELDS(9)                  EXACT
gate2/measurement.json::$defs.runSentinel(6)    vs artifacts.RUN_SENTINEL_ROW_FIELDS(6)             EXACT
gate2/measurement.json::$defs.observation       vs artifacts.OBSERVATION_ROW_FIELDS                 EXACT
gate2/fault_recovery.json::$defs.faultEvent(8)  vs artifacts.FAULT_EVENT_ROW_FIELDS(8)              EXACT
gate2/fault_recovery.json::$defs.recoveryAssessment vs artifacts.RECOVERY_ROW_FIELDS               EXACT
vip_fvs/review_bundle.json payload(13) + 7 nested mirrors                                           EXACT (8/8)
vip_fvs/real_preview_receipt.v1.json 7 nested mirrors                                               EXACT (7/7)
vip_fvs/real_receipt.v1.json 6 nested mirrors                                                       EXACT (6/6)
```
and ran a 6 + 19 case adversarial mutation sweep on `ReviewBundle` looking for a record the code accepts but the published schema forbids: **0 divergences**.

*Consequence*: no defect is live today, but drift in `schemas/gate2/**` or `schemas/vip_fvs/review_bundle.json` would be undetectable and would ship silently, because nothing reads those documents. This is the same class the sibling Lane E reported inside `schemas/gate1` (unwired envelope schemas), now shown to extend to `schemas/gate2` and `schemas/vip_fvs/review_bundle.json`. I did **not** duplicate Lane E's gate1 findings.

*Affected paths*: `schemas/gate2/decision.json` , `schemas/gate2/evidence_bundle.json` , `schemas/gate2/fault_recovery.json` , `schemas/gate2/measurement.json` , `schemas/gate2/preregistration.json` , `schemas/gate2/workload.json` , `schemas/vip_fvs/review_bundle.json` ; mirror sites `src/gate2/artifacts.py:174-197` , `src/gate2/contracts.py:72` , `src/gate2/decision.py:175` , `src/vip_fvs/review_bundle.py:104-131`

*Reproduction*:
```bash
# 1. prove nothing reads the documents
grep -rn "schemas/gate2" --include='*' . | grep -v /.orchestration | grep -v '\.pyc' \
  | grep -Ei "open\(|read_text|json\.load|Path\(" ; echo "exit=$?  (no match ⇒ no reader)"
grep -rn "review_bundle.json" src/ tests/ scripts/ experiments/ ; echo "exit=$?  (no match ⇒ no reader)"
# 2. prove the mirrors agree (no drift today)
.venv/bin/python /tmp/root-o-lane-i/keyset_drift.py "$PWD"
PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-i/review_bundle_probe.py
```

## SEVERITY
| Finding | SEVERITY | LOAD_BEARING |
|---|---|---|
| I-001 gate3 load-bearing surface `schemas/gate3` absent + silent skip on missing surface | MATERIAL_NONBLOCKING | NO |
| I-002 `schemas/gate2/*` and `schemas/vip_fvs/review_bundle.json` published but unenforced (no divergence found) | MATERIAL_NONBLOCKING | NO |

No CRITICAL and no GOAL_BLOCKING finding was substantiated in this lane.

## LOAD_BEARING = YES|NO
`LOAD_BEARING = NO`
Neither finding blocks the cold software-closure goal on its own terms:
* I-001 breaks no runtime consumer (nothing reads `schemas/gate3/**` in the candidate), is pre-existing in canonical main `72c71b74`, and therefore is not a regression from the I→J→K→L→M integration or Root-N's two source edits. It would become load-bearing only if an owner asserts that FR-08's "complete recursive load-bearing digest inventory" must enumerate `schemas/gate3/**`, or that `src/gate3/ingress.py:123`'s normative citation must resolve inside the certified tree.
* I-002 has no observable effect today: all compared producer/mirror field sets are EXACT and the adversarial mutation sweep produced zero schema-violating-but-accepted records. It is an evidence-instrument coverage gap.

No authority boundary (Gate-0 policy/custody, K public signature, temporal authority, source identity) is breached by either finding.

## AFFECTED_PATHS
```
src/gate3/runmanifest.py:16,34-37          # I-001 declaration + silent skip
src/gate3/ingress.py:123                   # I-001 dangling normative citation
schemas/                                   # I-001: schemas/gate3/** absent from the frozen tree
schemas/gate2/{decision,evidence_bundle,fault_recovery,measurement,preregistration,workload}.json   # I-002
schemas/vip_fvs/review_bundle.json         # I-002 (zero references anywhere in product/test code)
src/gate2/artifacts.py:174-197             # I-002 mirror site (SCHEMA_DISPATCH name-only binding)
src/gate2/contracts.py:72                  # I-002 mirror site
src/gate2/decision.py:175                  # I-002 mirror site
src/vip_fvs/review_bundle.py:104-131       # I-002 mirror site
```
No file under `src/`, `tests/`, `scripts/`, `schemas/`, `config/`, `docs/` or any `.orchestration` path was modified by this lane. Only this memo was written.

## REPRODUCTION
Minimum independent reproduction of both findings, from a clean checkout of `458960a855800ff915a7ab26f7f511f6dcfbf557`:
```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o
git rev-parse HEAD            # expect 458960a855800ff915a7ab26f7f511f6dcfbf557

# I-001
git ls-tree -r HEAD -- schemas/ | awk '{print $4}'   # expect no schemas/gate3/*
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -c "
import sys, os; sys.path.insert(0,'src')
from gate3.runmanifest import load_bearing_files, LOAD_BEARING_SURFACES
fs = load_bearing_files('.')
print([(s, os.path.isdir(s), sum(1 for f in fs if f.startswith(s+'/'))) for s in LOAD_BEARING_SURFACES])
"
# expect: [('src/gate3', True, 32), ('tests/gate3', True, 23), ('schemas/gate3', False, 0), ('scripts', True, 6)]

# I-002
grep -rn "schemas/gate2" --include='*' . | grep -v /.orchestration | grep -v '\.pyc' | grep -Ei "read_text|json\.load"
grep -rn "review_bundle.json" src/ tests/ scripts/ experiments/
# expect: no output from either ⇒ no reader of those published schemas
```
Positive controls proving the instruments in this memo actually detect what they claim to detect are recorded in REJECTED_FALSE_POSITIVES R-3 (a schema-conformant control artifact in the same fixture directory) and R-4 (a conformant positive-control `ReviewBundle`).

## REJECTED_FALSE_POSITIVES
* **R-1 — "vip_fvs receipt producers omit the schema-required `record_digest`".** REJECTED. `src/vip_fvs/real_preview_receipt.py:22` `_FIELDS` is a 16-member **pre-digest body set**, and the emitted document adds the digest: `:252 return {**self.record, "record_digest": self.record_digest}` (identical at `src/vip_fvs/real_receipt.py:156`). Emitted key count 17 == `schemas/vip_fvs/real_preview_receipt.v1.json` and `real_receipt.v1.json` `required` (17 each). Not a mismatch.
* **R-2 — "`real_receipt.v1.json` `artifacts` diverges: code 13 keys vs schema 5 required".** REJECTED. The schema declares `artifacts` as a single object with **13 properties** and only **5 required** (`decision_*`/`plan_*`/`disposition` are optional):
  ```
  schema props: 13   required: 5
  ```
  The code's `_ARTIFACT_FIELDS` closed set equals the 13 properties, with per-shape presence enforced by `allow_empty=True` (`src/vip_fvs/real_receipt.py:98`). Not a divergence.
* **R-3 — "56 schema violations in `tests/gate0/fixtures/semantic-closure/*`".** REJECTED. Those fixtures are documented as intentionally partial — `tests/gate0/unit/test_schema_validator_fidelity.py:80` ("`tests/gate0/fixtures/semantic-closure` is deliberately *incomplete* …"). They are closure/verifier probes, not producer output. `run_manifest.json` there carries the exact 18 schema-required top-level keys; and `runtime_and_failure_ledger.json` in the same directory validated **CONFORM** under my subset validator, which is the positive control showing the validator is not simply rejecting everything:
  ```
  CONFORM  tests/gate0/fixtures/semantic-closure/runtime_and_failure_ledger.json  vs schemas/gate0/runtime_and_failure_ledger.json
  ```
  The real gate0 producer→schema end-to-end check exists and passes (`test_producer_schema_coherence.py::test_producer_success_and_failed_paths_are_schema_valid_end_to_end`).
* **R-4 — "`ReviewBundle` accepts schema-invalid payloads" (a historical lane claim).** REJECTED as the current state. `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/review-task2.md:19` asserted `ReviewBundle.create()` accepts `source.source_sha256=123`, `source.source_byte_count="10"`, `candidate.rank="1"`. On the frozen candidate all three — plus 16 further mutations — are **refused**, and the unmutated positive control is schema-conformant:
  ```
  POSITIVE CONTROL (unmutated)                code=ACCEPTED  schema=CONFORMANT
  source.source_sha256 = 123 (int)            REFUSED ValueError: source.source_sha256 must be a SHA-256 hex digest
  source.source_byte_count = '10' (str)       REFUSED ValueError: source.source_byte_count must be an integer >= 0
  candidate.rank = '1' (str)                  REFUSED ValueError: candidate.rank must be an integer >= 1
  source.source_revision_id = '' (empty)      REFUSED ValueError: source.source_revision_id must be a non-empty string …
  source.selected_stream_index = '0'          REFUSED ValueError: source.selected_stream_index must be an integer >= 0
  extra top-level key                         REFUSED ValueError: payload keys mismatch (missing=[], extra=['EXTRA'])
  <19-case extended sweep>                    0 code-accepted-but-schema-violating records
  ```
  `{'created_at': ''}`, `{'bundle_id': ''}`, `{'run_id': ''}` are all refused by `create()`. The historical gap is closed.
* **R-5 — "schema enum drift in `coverage_status`, `artifact_type`, `stage_status`, `run_status`".** REJECTED. Loose member-overlap matching paired semantically unrelated constants; every hit was a legitimate **subset** or a different domain, e.g. `src/gate0/run_state.py:11 _TERMINAL_STATUSES(5) ⊂ run_manifest.json::$defs.stage_status(7)` and `src/gate0/stages/inventory.py:36 names(3) ⊂ $defs.artifact_type(13)`. Not drift. (The tight, field-name-keyed re-run is the one used for the table in I-002.)
* **R-6 — "four name-keyed enum mismatches (`refinement_eligibility`, `provider_status`, `availability` ×2)".** REJECTED as cross-gate homonyms in distinct domains: `schemas/gate0/gold_events.json::refinement_eligibility` `{ELIGIBLE,INELIGIBLE}` vs `src/gate3/ingress.py:16 REFINEMENT_ELIGIBILITY` `{BLOCKED,ELIGIBLE,NOT_ELIGIBLE}`; `schemas/gate2/{fault_recovery,measurement}.json::$defs.availability` `{OBSERVED,NOT_OBSERVED}` vs `src/gate0/contracts/types.py:22 AVAILABILITY` (artifact envelope lifecycle) `{AVAILABLE,QUARANTINED,TOMBSTONE,…}`. Different gates, different domains, each internally consistent. The one genuine same-domain instance — `schemas/gate1/capability_descriptor.v1.json::provider_status` `{NOT_OBSERVED,REQUESTED,OBSERVED}` vs the 5-value envelope vocabulary — is **Lane E's** finding and is deliberately not re-claimed here. Positive control: `src/gate3/ingress.py:17 PROVIDER_STATUS` matches the 5-value `provider_status` in `schemas/gate0/run_manifest.json` and all four `schemas/gate1/*envelope*.json` exactly.
* **R-7 — "`index-sources` leaks a raw OSError string into the CLI JSON error field".** REJECTED as a defect. `src/vip_fvs/cli.py:413-414` deliberately catch-alls `(OSError, TypeError, ValueError, RuntimeError, sqlite3.Error)` and prints `{"all_checks_passed": False, "error": str(exc)}`; named tokens such as `INVALID_MULTISOURCE_MANIFEST` (`:299`) coexist with pass-through messages by design. The behaviour still fails closed (exit 1, one JSON, no writes), which is what the lane's mission requires.
* **R-8 — "gate1 is a dead/duplicate package".** REJECTED for this lane. `gate1` importing nothing and being imported by nothing is a layering observation; dead/duplicate-path adjudication belongs to Lane K, and `src/gate2/rootc_observe.py:153` explicitly lists `src/gate1/` as a sibling gate outside Root-L's write domain. Recorded here only as layering evidence (S5), not as a Lane-I finding.

## DEFERRED_ITEMS
* **DEF-3 (Root-K, MINOR) — a relative `source_path` resolves against the process CWD, not the manifest directory.** `src/vip_fvs/cli.py:302` (`Path(...).resolve(strict=True)`). Recorded by Root K as deferred: *"operational CLI ergonomics; the authorized operator supplies absolute paths, and resolving relative to the manifest dir is a behaviour change requiring an owner-visible contract decision"* (`d9533a4f:.orchestration/.../root-k/defect_register.json`). Pinned by `tests/vip_fvs/adversarial/test_k_cli_falsify.py::test_claim7_relative_source_path_resolves_against_the_manifest_directory` (XFAIL, observed: "the same manifest fails with FileNotFoundError from one CWD and binds different bytes to the same revision_id from another CWD"). It lies inside this lane's CLI-consumer-assumption scope, but it is **already owned and dispositioned**; I record it as deferred rather than re-filing it. It would become load-bearing if CWD-independent source identity is made an explicit completion criterion.
* **ADJ-2 (Root-K, info) — argparse-level argument errors emit zero JSON documents.** Accepted by Root K as *"conventional CLI behaviour, and the refusal is safe (no index writes, non-zero, no partial state)"*, with the substantive invariant (one JSON on every runtime failure path that reaches `main()`'s body) repaired. Reproduced in this lane (S8): `exit=2`, usage on stderr, empty stdout. Not re-filed.
* **`bind_prepared_real_source` has no production caller** — only `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`. Recorded as **by design**, not a finding: the Root-N design fixes the repair as "one additive helper in `src/vip_fvs/source_adapter.py`" with "a new focused Root-N test module for DEF-8" (`004bbc7e…` §6.3, §8.2), and instructs the helper to hand off via `order_source_bindings((binding,))[0]` while "the normal K consumer must retain its later use-time policy recheck" (§8.4). Whether an operator-facing caller should be wired is an owner/scope question, not a compatibility break.
* **Lane F `F-LANE-F-005`** — the K interface digest does not digest the DEF-8 seam or its wire labels (`interface_digest.py:56-59`). **Not re-claimed**; my S1/S2 reproduce the digest match and the seam signature independently and reach the same reading as Lane F.
* **Lane E `schemas/gate1` findings** — `capability_descriptor` `provider_status` vocabulary divergence, `evaluation_inputs.v1.json` `metric_name` divergence, and 3 of 4 gate1 envelope schemas unwired. **Not duplicated**; I-002 generalizes only the *unwired-schema* class to `schemas/gate2` and `schemas/vip_fvs/review_bundle.json`, and I confirmed that `src/gate1/descriptors.py:105` is still missing the schema-required `fixture_kind` (consistent with Lane E's area; not re-filed here).
* **`schemas/gate3/**` materialization decision** — whether the 13 gate3 schema documents should be merged into the certified tree, or whether `LOAD_BEARING_SURFACES` / the `src/gate3/ingress.py:123` citation should be corrected, is an **owner/authority** decision with repair implications. No repair was attempted (lane is review-only), and no recommendation is asserted here beyond the exact evidence above.

## LANE_DISPOSITION
`LANE_I_COMPLETE — NO CRITICAL / NO GOAL_BLOCKING FINDING; 2 MATERIAL_NONBLOCKING (both LOAD_BEARING=NO)`

Verified clean in this lane:
1. **K public interface preserved exactly** — recomputed digest `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`, `MISSING_SYMBOLS=none`, plus an independent `SCHEMA_SQL` byte-identity check (S1).
2. **The new DEF-8 seam matches its approved signature exactly** (S2).
3. **No CLI contract break** — gate0 unchanged (8 args), `vip_fvs` additive only (+`--invocation-ref`, `--top-k`), `persistent_local_index` CLI identical; no subcommand removed (S3).
4. **No public symbol removed or renamed** across all 86 shared `src/` modules; no `src/` file deleted; additions are purely additive (S4).
5. **No runtime import cycle**; the single cycle is closed by function-body imports; no inverted layering, and specifically no gate1→gate3 edge (S5).
6. **Config compatibility is closed and fail-closed** — schema/code `required` agree on all 10 sections, the shipped default loads, and 15/15 malformed/drifted inputs are refused with no silent defaulting (S6).
7. **Malformed CLI input fails closed** — exactly one JSON with `all_checks_passed=false` on the runtime path; argparse failures exit non-zero with no partial state (S8).
8. **Whole product tree compiles and imports** (128/128 production modules) (S9).
9. **No producer/schema divergence found** in gate0, gate2, `vip_fvs/review_bundle.json`, or the two `vip_fvs` receipt schemas despite an explicit adversarial drift hunt (all compared field sets EXACT; 0 schema-violating-but-accepted records over a 25-case mutation sweep). The only divergences in this class remain the ones Lane E already owns inside `schemas/gate1`.

Residuals routed to the parent: I-001 and I-002 above, plus the four explicitly deferred items. No repair was performed and none is proposed as authorized; both findings are reported as evidence only.

### NOT VERIFIED / limits of this lane
* The whole-tree pytest suite was **not** run (Root O runs it centrally, per instruction); all test evidence here is targeted.
* The Gate-0 sanctioned Python 3.11.9 environment was **not** re-run by this lane. Note the K digest embeds `payload["python"]` in its canonical bytes (`interface_digest.py:159-169`), so the `ddcf7ce4…` match is only meaningful under Python 3.14 — reproduced here on the non-Gate-0 Python 3.14.7 venv. Cross-reference Lane F `F-005`.
* `schemas/gate2/*.json` and `schemas/vip_fvs/review_bundle.json` were **not** validated against emitted artifacts with a real JSON-Schema engine: `jsonschema` is not installed and this lane is forbidden from installing dependencies. I used (a) exact static field-set comparison and (b) a hand-written draft-07 subset validator (`/tmp/root-o-lane-i/minival.py`, supporting `$ref`/`$defs`, `type`, `required`, `enum`, `const`, `properties`, `additionalProperties`, `items`, `oneOf`/`anyOf`/`allOf`/`not`, `pattern`, `minLength`, `minItems`/`maxItems`). Its positive control is the CONFORM result in R-3. A stronger engine-based check is available to a lane permitted to install one.
* `schemas/gate1/*` was **not** independently re-verified (Lane E's scope); I only confirmed that `src/gate1/descriptors.py:105` still lacks the schema-required `fixture_kind`, consistent with Lane E.
* Whether `schemas/gate3/**` should be materialized into the certified tree is unresolved (owner/authority question).
* No provider/model/network call, no media access, no dependency install, and no git mutation (commit/push/ref update/reset/clean) was performed by this lane.
