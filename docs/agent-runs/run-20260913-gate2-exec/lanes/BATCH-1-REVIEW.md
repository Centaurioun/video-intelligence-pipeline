# BATCH-1 INDEPENDENT REVIEW — Gate-2 Execution Tasks 1–4

**Lane:** BATCH-1-REVIEW
**Mode:** one-shot, read-only, pinned to `70575fc7..a3978de4`
**Reviewer independence:** no part of the reviewed range was authored in this lane; all reviewed
bytes were read with `git show <sha>:<path>` from the pinned commits, never from the working tree.

---

## 0. MANDATORY LANE PREFLIGHT TUPLE (command-verified)

| Field | Value | How verified |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `70575fc7ce127cfc9c154be1733e7b8558ff527e` | `git rev-parse 70575fc7…` |
| `head_sha` (observed) | worktree `HEAD` = `4414466d34c5256cf084308e5ba41ca0f745b9ee`; **pinned candidate** = `a3978de49cf73170717c08fb57579bd4e80b7048` | `git rev-parse HEAD`, `git rev-parse a3978de4…` |
| `write_mode` | `REVIEW_ONLY` | this memo only |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-exec/lanes/BATCH-1-REVIEW.md` | this file |

The working tree `HEAD` (`4414466d`) is **ahead** of the pinned candidate; every finding below is
derived from the pinned SHAs only. A concurrent writer advanced the worktree `HEAD` further during
this lane (`4414466d` → `1e965c27`, "Task 16 - derived evidence, verifier scans, CLI and M2/M3
receipts"); `a3978de4` remains an ancestor
(`git merge-base --is-ancestor a3978de4 HEAD` → true) and **no path reviewed here changed after
the candidate** (`git diff --name-only a3978de4 HEAD` contains only Tasks 5–16 files and the three
`docs/gates/gate2/receipts/*.md`). The lane wrote exactly one file — this memo — and left the
worktree's tracked state untouched (`git status --porcelain --untracked-files=no` → empty).
Scratch copies were extracted with
`git archive a3978de4 | tar -x -C /tmp/g2cand` and all test execution happened under `/tmp`
(Python 3.14.7, matching `config/gate2/default.json` `runtime.observed_version`).

Pinned range commits:

```
a3978de test(gate2): Task 4 - valid and five invalid protocol fixtures
4663a3b feat(gate2): Task 3 - schema validator with union types and preregistration schema
00b90cd feat(gate2): Task 2 - protocol inputs, freeze sealing and precondition checks
9adba5c feat(gate2): Task 1 - package skeleton and owner-authorized src allowlist widening
```

---

## 1. Diff shape — **PASS**

```
$ git diff --name-status 70575fc7 a3978de4
A	config/gate2/default.json
A	requirements/gate2.lock
A	schemas/gate2/preregistration.json
M	scripts/verify-workspace.sh
A	src/gate2/__init__.py
A	src/gate2/protocol.py
A	src/gate2/schema.py
A	tests/gate2/__init__.py
A	tests/gate2/fixtures/protocol/child_network.json
A	tests/gate2/fixtures/protocol/mechanism_preselect.json
A	tests/gate2/fixtures/protocol/missing_digest.json
A	tests/gate2/fixtures/protocol/placeholder.json
A	tests/gate2/fixtures/protocol/stale_contract.json
A	tests/gate2/fixtures/protocol/valid.json
A	tests/gate2/integration/__init__.py
A	tests/gate2/integration/test_protocol_fixtures.py
A	tests/gate2/unit/__init__.py
A	tests/gate2/unit/test_package.py
A	tests/gate2/unit/test_protocol.py
A	tests/gate2/unit/test_schema.py
```

* Exactly 20 paths; total `730 insertions(+), 5 deletions(-)` (`git diff --stat`).
* Mechanical set comparison against the union of the plan's `**Files:**` blocks for Tasks 1–4
  (`/tmp/plan.md` lines 153–158, 350–352, 688–691, 898–906) returned **EXACT MATCH: True**
  (`actual - authorized = []`, `authorized - actual = []`).
* **No Gate-0 path changed**: `git diff --name-only 70575fc7 a3978de4 | grep -E 'gate0|gate1|gate3|architecture/'` → empty.
* `git diff --name-only 70575fc7 a3978de4 -- docs/architecture/ | wc -l` → `0`.
* No `requirements/gate0.lock`, `config/gate0`, `schemas/gate0`, `tests/gate0`, `src/gate0` path appears.
* No `docs/agent-runs/**` path is in the diff: `git status --porcelain docs/agent-runs/run-20260913-gate2-exec/`
  → `?? docs/agent-runs/run-20260913-gate2-exec/` (the evidence tree is untracked, as stated).

---

## 2. The single authorized shared-file edit — **PASS**

Command: `git diff 70575fc7 a3978de4 -- scripts/verify-workspace.sh`

`git diff --numstat` for this file: **`7  5  scripts/verify-workspace.sh`** (7 insertions, 5 deletions).
The diff is **one hunk** (`grep -c '^@@'` → `1`), at `@@ -241,17 +241,19 @@`. Full added/removed bytes:

```diff
-# Gate-0 implementation is explicitly authorized under src/gate0/. Keep the
-# source boundary fail-closed: src/README.md is repository documentation, and
-# every other src path must be within the authorized Gate-0 subtree.
+# Gate-0 and Gate-2 implementation are separately authorised under src/gate0/ and
+# src/gate2/ (design decision AR-2). Keep the source boundary fail-closed:
+# src/README.md is repository documentation, and every other src path must be
+# within an authorised subtree.
 unexpected_source_path="$(find src -type f \
   ! -path 'src/README.md' \
   ! -path 'src/gate0/*' \
+  ! -path 'src/gate2/*' \
   -print -quit)"
 if [[ -z "$unexpected_source_path" ]]; then
-  pass 'source files are limited to src/README.md and authorized src/gate0/ paths'
+  pass 'source files are limited to src/README.md and the authorized src/gate0/ and src/gate2/ subtrees'
 else
-  fail "unexpected source file exists outside authorized paths: $unexpected_source_path"
+  fail "unexpected source file exists outside the authorized gate0/gate2 subtrees: $unexpected_source_path"
 fi
```

* **Exactly one predicate line added**: `  ! -path 'src/gate2/*' \`. Nothing else in the `find` changed.
* Otherwise **only comments and the two message strings** changed. No other behaviour change; the
  hunk is confined to the source-boundary check.
* Resulting predicate, extracted from the candidate blob
  (`git show a3978de4:scripts/verify-workspace.sh | sed -n '/^unexpected_source_path=/,/^if \[\[ -z/p'`
  with line continuations joined) is **exactly**:

  ```
  find src -type f ! -path 'src/README.md' ! -path 'src/gate0/*' ! -path 'src/gate2/*' -print -quit
  ```

* File mode unchanged: `100755` at both `70575fc7` and `a3978de4`.
* **Deny-by-default preserved** (simulated under `/tmp/srcsim` with the literal predicate):

  ```
  $ find src -type f ! -path 'src/README.md' ! -path 'src/gate0/*' ! -path 'src/gate2/*' -print -quit
  src/ml/train.py          # unauthorized path still reported
  $ rm -rf src/ml
  $ find src -type f ! -path 'src/README.md' ! -path 'src/gate0/*' ! -path 'src/gate2/*' -print -quit
  (empty)
  ```

* Plan citation: Task 1 Step 3, "The single verifier widening … authorised by design decision `AR-2`
  … fail-closed: the allowlist remains deny-by-default for every other path."

---

## 3. Frozen-surface integrity — **BLOCKER-1** (contract half PASS, aggregate half FAIL)

### 3a. `SHARED_CONTRACT_SHA256` — PASS

```
$ git show c0b665d70b311dd98b7ff9f4f564b2d5750ed17b | shasum -a 256
87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa  -
$ git rev-parse 70575fc7:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse a3978de4:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
```

Committed bytes hash to `87d3b05e…d38daa` **and** the blob SHA is unchanged across the range.
Matches `src/gate2/__init__.py` `SHARED_CONTRACT_SHA256` and
`config/gate2/default.json` `bindings.shared_contract_sha256`. **PASS.**

### 3b. `GATE0_SURFACE_AGGREGATE_SHA256` — **FAIL at the candidate SHA**

The plan's own definition (Task 16 block, `/tmp/plan.md` lines 4094–4103) is:

```python
def gate0_surface_digest(repo_root: Path) -> str:
    rows = []
    for tree in gate2.FROZEN_SURFACE_TREES:
        for path in sorted((repo_root / tree).rglob("*")):
            if path.is_file():
                rows.append({"path": str(path.relative_to(repo_root)),
                             "sha256": sha256_file(path)})
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
```

Applied verbatim to the **committed candidate bytes** (`/tmp/g2cand`, produced by
`git archive a3978de4 | tar -x`):

```
file count: 99
aggregate: a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af
expected : 2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7
```

`git ls-tree -r --name-only a3978de4 src/gate0 schemas/gate0 config/gate0 tests/gate0 | wc -l`
→ **99**. The plan's frozen-bindings table (`/tmp/plan.md` line 28) states **109 files**.
The missing 10 are locally generated, **gitignored** bytecode:

```
$ git check-ignore -v src/gate0/__pycache__/identity.cpython-314.pyc
.gitignore:9:__pycache__/	src/gate0/__pycache__/identity.cpython-314.pyc
$ find src/gate0 -name '*.pyc' | wc -l
10
$ find src/gate0 schemas/gate0 config/gate0 tests/gate0 -type f | wc -l
109
```

Computing the same function over the **working tree** (99 committed files + 10 untracked
`__pycache__/*.pyc`) reproduces the plan's constant exactly:

```
worktree files: 109
agg: 2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7   ← equals the plan's value
```

**Therefore:** the committed constant `2069f2e0…` is **not** a content address of the committed
Gate-0 surface. It is a digest of committed sources **plus** this host's CPython-3.14 bytecode
cache. It is not reproducible from `git show`, not reproducible on a fresh clone/CI checkout, and
not stable across interpreter minors (`cpython-314.pyc` → `cpython-313.pyc`). This directly
falsifies the plan's line-30 claim: *"Both frozen-surface digests are **content** addresses, so the
`M2-4` check is environment-independent and does not require Git."* The contract digest satisfies
that claim; the aggregate digest does not.

Consequence, not hypothetical: Task 15's `M2-4` evidence (`/tmp/plan.md` lines 4210–4213
`gate0_surface_digest(repo_root) == gate2.GATE0_SURFACE_AGGREGATE_SHA256`) and Task 16's verifier
(lines 4488–4490 `pass "Gate-0 surface aggregate digest unchanged"`) will **fail on any clean
checkout**, so `M2_SCAFFOLDED` would be unreachable for a reason unrelated to any real defect.

**Range attribution (exonerating for the implementer):** the frozen surface itself is untouched
and byte-identical between base and candidate — the committed aggregate is identical at both ends:

```
base      committed: (99, 'a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af')
candidate committed: (99, 'a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af')
```

The defect is the **binding value the approved plan delivered**; Tasks 1–4 transcribed it verbatim
(see §4a). See BLOCKER-1 for the minimal correction.

---

## 4. Spec compliance (Tasks 1–4) — **PASS (with comments; one binding value wrong per §3b)**

### 4a. Committed code is byte-identical to the plan

Mechanical extraction of every `path`-labelled fenced block from the delivered plan blob
(`a4a8e330…`) and comparison with `git show a3978de4:<path>`:

```
config/gate2/default.json:     IDENTICAL to plan block
requirements/gate2.lock:       IDENTICAL to plan block
schemas/gate2/preregistration.json: IDENTICAL to plan block
src/gate2/__init__.py:         IDENTICAL to plan block
src/gate2/protocol.py:         IDENTICAL to plan block
src/gate2/schema.py:           IDENTICAL to plan block
```

All other `path`-labelled blocks in the plan (`src/gate2/{workload,model,faults,measure,decision,
discrimination,metaguard,experiments,runner,branch_closure,evidence,maturity,verify,cli}.py`,
`schemas/gate2/{measurement,disposition}.json`) report `NOT PRESENT AT CANDIDATE` — correct, they
belong to Tasks 5–16 and are outside this batch.

The four test files and six fixtures are **PRESENT-VERBATIM** as fenced blocks in the plan
(`test_package.py`, `test_protocol.py`, `test_schema.py`, `test_protocol_fixtures.py`, all six
`fixtures/protocol/*.json`). The three `__init__.py` markers are each exactly the single line
`# Gate-2 test package marker.\n` (`od -c` verified), as the plan's Task 1 Step 3 specifies.

### 4b. Frozen binding constants (Task 1 Step 3) — present and exactly as specified

`git show a3978de4:src/gate2/__init__.py`:

```python
SCHEMA_VERSION = "gate2.v1"
SHARED_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
SHARED_CONTRACT_SHA256 = "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa"
GATE0_SURFACE_AGGREGATE_SHA256 = "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7"
APPROVED_DESIGN_BLOB = "0fee9ae94c1640e665edd98ac11305838fd099ec"
ERRATUM_COMMIT_SHA = "a546e65b76a990e6e40d3f67619a8fa2e63bc855"
GATE_EXECUTION_BASE_SHA = "2d9981c1de62b77df6b095aadbc72439a86356a3"
RESOURCE_POLICY_BLOB = "7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c"
EXECUTOR_AMENDMENT_BLOB = "24b7e1cf3f75bae8428b420e01bd620a3c353686"
MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1
FROZEN_SURFACE_TREES = ("src/gate0", "schemas/gate0", "config/gate0", "tests/gate0")
```

All four reviewed constants match the plan's frozen-bindings table textually. The four ancillary
SHAs/blobs all resolve in this repository:
`git cat-file -t` → `a546e65b…` **commit**, `2d9981c1…` **commit**, `7ab1a293…` **blob**,
`24b7e1cf…` **blob**. `SHARED_CONTRACT_BLOB`/`SHARED_CONTRACT_SHA256`/`APPROVED_DESIGN_BLOB` are
value-correct (§3a and §4c). `GATE0_SURFACE_AGGREGATE_SHA256` is value-**incorrect** (§3b).

### 4c. `config/gate2/default.json` bindings + `SYNTHETIC_PROTOCOL_TEST` scope — PASS

`bindings.{shared_contract_blob,shared_contract_sha256,gate0_surface_aggregate_sha256,
approved_design_blob,erratum_commit_sha,gate_execution_base_sha,resource_policy_blob,
executor_amendment_blob}` are present and equal to the `src/gate2/__init__.py` constants
(cross-checked by Task 1 Step 1 `test_config_repeats_the_same_bindings`).
Bound scope is exactly as required — all three experiment-local bounds are labelled synthetic and
nothing else is:

```json
"experiment_bounds": {"duplicate_work_count": 0, "recovery_attempt_count": 2, "conservation_residual": 0},
"bound_scope": {"duplicate_work_count": "SYNTHETIC_PROTOCOL_TEST",
                "recovery_attempt_count": "SYNTHETIC_PROTOCOL_TEST",
                "conservation_residual": "SYNTHETIC_PROTOCOL_TEST"}
```

`resource_ceiling.heavy_local_exec_max_concurrent_without_new_measurement = 1` and
`runtime.third_party_dependencies = []` also match the plan (`AR-4`, `DEP-9`). Plan citation:
Task 1 Step 3 config block.

### 4d. `requirements/gate2.lock` declares no third-party dependency — PASS

```
$ git show a3978de4:requirements/gate2.lock
# Gate-2 synthetic scaffolding intentionally has NO third-party dependencies.
# The observed interpreter identity is recorded in config/gate2/default.json
# runtime.observed_version = 3.14.7.
# Real capacity/reliability measurement remains parked (DEP-9): the Gate-0
# declared runtime (/usr/bin/python3.11) and sandbox (/usr/bin/bwrap) are absent
# on this host, and no accepted real runtime identity exists.
```

No `==` pin, no package name; `test_lock_file_declares_no_third_party_dependency` asserts both.
Plan citation: Task 1 Step 1 and Step 3.

### 4e. Inputs `I1`–`I10` — PASS

`I_FIELDS` has the nine declared inputs, and `I10` is the freeze digest produced by `seal()`:

```python
I_FIELDS = ("workload_identity","configuration_identity","fault_capacity_protocol",
            "metric_definitions","experiment_bounds","classification_rule",
            "evidence_class_declaration","run_attempt_identity","policy_authority")
...
return SealedProtocol(inputs=self, freeze_digest=digest_json(payload))
```

Mapping against design §9.2 is 1:1 (`I1` workload_identity, `I2` configuration_identity, `I3`
fault_capacity_protocol, `I4` metric_definitions, `I5` experiment_bounds, `I6`
classification_rule, `I7` evidence_class_declaration, `I8` run_attempt_identity, `I9`
policy_authority, `I10` `freeze_digest`). Confirmed against `APPROVED_DESIGN_BLOB` §9.2 table.
*Comment (non-blocking):* `canonical_payload()` also folds in a tenth key, `"bindings"`, so `I10`
is a digest over `I1`–`I9` **plus** the contract/design bindings. This is a strengthening superset,
not a weakening, and `upstream_bindings_frozen` is correctly excluded (a runtime precondition, not
a declared input). Design §9.2 says only "a digest over `I1`–`I9`".

### 4f. Seal determinism and tamper detection — PASS

`digest_json` resolves to `gate0.canonical_json.canonical_bytes`, which is
`json.dumps(..., sort_keys=True, separators=(",",":"), ensure_ascii=False, allow_nan=False)`.
Verified independently under `/tmp`:

```
deep order-independent: True
nested tamper detected: YES -> ProtocolError freeze digest mismatch
```

(the invariance probe reordered keys at two nesting levels and inside a list-bearing sub-object).
`verify()` rejects unknown top-level inputs with `ProtocolError("unknown protocol input: …")` and
mismatch with `ProtocolError("freeze digest mismatch")`. Task 2 Step 1 tests
`test_freeze_digest_is_deterministic_and_hex64`, `test_seal_ignores_field_insertion_order`,
`test_any_input_change_changes_the_seal`, `test_verify_seal_rejects_a_tampered_input`,
`test_verify_seal_rejects_an_unknown_input` are all genuinely load-bearing (see §5).
*Comment (non-blocking):* `verify({"workload_identity": "boom"})` raises bare
`ValueError: dictionary update sequence element #0 has length 1; 2 is required` from `dict(value)`
rather than `ProtocolError`. Fail-closed in effect, wrong exception type in contract terms.

### 4g. Placeholder / null / mechanism-preselection rejection — PASS

* Placeholders: `_reject_placeholders` walks mappings, lists/tuples and strings; set is
  `{"", "todo", "tbd", "xxx", "placeholder", "changeme", "0"*64}` (case-folded, stripped).
* Nulls: `elif value is None: raise ProtocolError`.
* Mechanism preselection: `_MECHANISM_TOKENS` (redis, kafka, qdrant, lance, sqlite, celery,
  rabbitmq, zookeeper, nats, lease, durable queue, durable scheduler, vector service,
  drive materializer, proxy service) matched as case-folded substrings anywhere in any string.
* Evidence classes: `CANONICAL_EVIDENCE_CLASSES` is exactly the five approved classes
  (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) —
  `NOT_OBSERVED` is correctly excluded per AGENTS.md §6 and design §9.7.

All three call sites are genuinely exercised — removing any of them turns the suite red (§5).

### 4h. Preconditions `P1`–`P8`, and **P4 = bound policy decision (not ALLOW)** — PASS

```python
record(bool(inputs_.workload_identity), "P1")
record(bool(inputs_.configuration_identity), "P2")
record(isinstance(protocol.get("seed"), int)
       and int(protocol.get("repetitions", 0)) >= 1, "P3")
record(bool(inputs_.policy_authority.get("policy_decision_id")), "P4")
record(_all_numeric(inputs_.experiment_bounds), "P5")
record(bool(inputs_.upstream_bindings_frozen), "P6")
record(inputs_.configuration_identity.get("producer", "deterministic_tool") == "deterministic_tool", "P7")
record(int(protocol.get("concurrency", 1)) <= _MAX_CONCURRENCY, "P8")
```

**P4 confirmed as "a bound policy decision, not ALLOW".** The predicate tests only that
`policy_decision_id` is bound; the `decision` value is never inspected. A `DENY` therefore
satisfies `P4` and reaches `BR-2` `RUN_INVALID_POLICY_OR_IDENTITY`. Verified directly:

```
DENY present in payload but P4: ('P1','P2','P3','P4','P5','P6','P7','P8')
```

This is the correct resolution of the design's own tension (design §9.3 makes `P4` "has an `ALLOW`
decision" while design §9.5 makes a policy failure `BR-2`, which would otherwise be unreachable),
and it is pinned by Task 2 Step 1
`test_p4_is_met_by_a_denied_decision_so_that_BR2_stays_reachable`, whose name states the intent
explicitly. `P4` unmet without a bound id, `P5` unmet for an empty/non-numeric bound set, `P6`
unmet when `upstream_bindings_frozen` is false, `P8` unmet at `concurrency=2` are all genuinely
tested (§5). Wrong-`P4` mutation (`== "ALLOW"`) turns that test red.

### 4i. Union-type support in `gate2.schema` — PASS

`expected_types()` returns a tuple for both the scalar and list forms, and `validate()` accepts a
document matching **any** declared member while raising `SchemaError("expected one of …")`
otherwise. Mutation proof: collapsing `return tuple(declared)` to `return (declared[0],)` turns
`test_union_type_accepts_each_member_and_rejects_others`,
`test_valid_document_passes` and `test_valid_fixture_passes_schema_and_preconditions` red.
The committed `schemas/gate2/preregistration.json` uses a union in exactly one place —
`"supersedes": {"type": ["string", "null"]}` — matching Task 3 Step 3. `required`,
`additionalProperties: false`, `items`, `enum`, `pattern`, `minimum` and the non-standard
`placeholder: false` are all implemented and all mutation-confirmed load-bearing (§5).
*Comment (non-blocking):* `test_valid_fixture_passes_schema_and_preconditions` is the only test
that exercises the `enum` support (`shared_contract_blob` / `approved_design_blob`), and it is
exercised only from the valid side (see §5, C1).

### 4j. Six protocol fixtures — PASS

All six committed, verbatim from the plan (Task 4 Step 3):

| Fixture | Committed content (quoted) | Rejection actually observed |
| --- | --- | --- |
| `valid.json` | `"freeze_digest": "0000…0000"`, `"hypothesis_id": "hyp_gate2_synthetic_1"` | accepted after the test overwrites `freeze_digest` with the real seal |
| `missing_digest.json` | no `freeze_digest` key | `$: missing required field freeze_digest` |
| `placeholder.json` | `"hypothesis_id": "TODO"` | `$.hypothesis_id: pattern mismatch` (**not** the placeholder path — see C2) |
| `stale_contract.json` | `"shared_contract_blob": "1111…1111"` | `$.freeze_digest: placeholder value rejected` (**not** the stale-binding path — see C1) |
| `mechanism_preselect.json` | `"change_reason": "adopt redis for durability"` | `ProtocolError: mechanism preselection: redis` |
| `child_network.json` | `"inputs": {"transport": "vector service", "jobs": 4}` | `ProtocolError: mechanism preselection: vector service` |

Each fixture is individually load-bearing: deleting any one fixture makes its named test fail
(verified for all six, §5). Plan citation: Task 4 Step 3.

### 4k. Suite counts match the plan's stated expectations — PASS

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v
Ran 38 tests in 0.003s
OK
```

38 = Task 1 (5) + Task 2 (16) + Task 3 (9) + Task 4 (8), matching Task 4 Step 5's stated
expectation and the per-task GREEN counts recorded in the commit bodies (5, 16, 9, 8; regressions
21, 30, 38). Independent RED reproductions:
* Task 1 pre-implementation → `Ran 5 tests in 0.001s / FAILED (errors=5)` — matches commit `9adba5c`'s
  "RED: … Ran 5 tests, FAILED (errors=5)".
* Task 4 with `tests/gate2/fixtures/protocol/` removed → `Ran 8 tests / FAILED (failures=1, errors=6)` —
  consistent with the claimed `FileNotFoundError (fixtures absent)`.

---

## 5. Substance over shape — **PASS WITH COMMENTS** (no tautology in the core; two Task-4 assertions are mis-aimed)

Method: 24 targeted source mutations applied to a scratch copy of the committed candidate tree
(`/tmp/mutwork*`), each re-running the relevant committed test modules. Everything below is an
observed result, not an inference.

### 5a. What is genuinely falsifiable (mutation → red)

| Mutation | Test(s) that go red |
| --- | --- |
| delete `src/gate2/__init__.py` | `test_schema_version_is_gate2_v1`, `test_package_exposes_the_frozen_binding_constants`, `test_config_repeats_the_same_bindings` |
| delete `config/gate2/default.json` | `test_config_declares_synthetic_experiment_local_bounds`, `test_config_repeats_the_same_bindings` |
| delete `requirements/gate2.lock` | `test_lock_file_declares_no_third_party_dependency` |
| delete `src/gate2/protocol.py` | all 16 `test_protocol` + all 8 `test_protocol_fixtures` |
| delete `src/gate2/schema.py` | all 9 `test_schema` + all 8 `test_protocol_fixtures` |
| delete `schemas/gate2/preregistration.json` | 5 tests incl. `test_repository_preregistration_schema_loads` |
| drop `_reject_placeholders(payload)` from `seal()` | `test_placeholder_input_is_rejected`, `test_null_input_is_rejected` |
| drop `_require_evidence_classes(...)` from `seal()` | `test_invalid_evidence_class_is_rejected` |
| drop `_reject_mechanism_preselection(payload)` from `seal()` | `test_mechanism_preselection_is_rejected`, `test_child_network_fixture_names_a_forbidden_egress_surface`, `test_mechanism_preselecting_fixture_is_rejected_by_the_protocol` |
| neuter `_reject_mechanism_preselection`'s walk | same three |
| remove the digest-mismatch check in `verify()` | `test_verify_seal_rejects_a_tampered_input` |
| remove `required` enforcement | `test_missing_required_field_is_rejected`, `test_missing_digest_is_rejected` |
| remove `placeholder: false` enforcement | `test_placeholder_values_are_rejected`, `test_array_item_placeholder_is_rejected` |
| remove array `items` recursion | `test_array_item_placeholder_is_rejected` |
| remove `additionalProperties: false` enforcement | `test_unknown_field_is_rejected` |
| remove `minimum` enforcement | `test_minimum_violation_is_rejected` |
| remove `pattern` enforcement | `test_pattern_violation_is_rejected` |
| collapse union types to the first member | `test_union_type_accepts_each_member_and_rejects_others`, `test_valid_document_passes`, `test_valid_fixture_passes_schema_and_preconditions` |
| set the `approved_design_blob` enum to a wrong digest | `test_valid_fixture_passes_schema_and_preconditions` |
| hardcode `P4` as `decision == "ALLOW"` | `test_p4_is_met_by_a_denied_decision_so_that_BR2_stays_reachable` |
| hardcode `P5` met | `test_p5_is_unmet_without_a_numeric_bound`, `test_missing_experiment_local_bound_is_rejected_by_preconditions` |
| hardcode `P6` met | `test_p6_is_unmet_when_upstream_bindings_are_not_frozen` |
| hardcode `P8` met | `test_p8_is_unmet_above_the_resource_ceiling` |
| delete any one of the six fixtures | its named test + `test_all_five_fixtures_exist` |

Direct answers to the four specific falsification questions:

* **"Is the seal genuinely order-independent and tamper-detecting?"** — **Yes.** `digest_json`
  → `canonical_bytes` → `json.dumps(sort_keys=True)`. Reordering keys at two nesting levels
  including inside a list-bearing sub-object yields an identical digest; a single nested leaf
  change is detected as `ProtocolError: freeze digest mismatch`.
* **"Does `_reject_mechanism_preselection` actually fire on the fixture's text?"** — **Yes.**
  `"redis" in "adopt redis for durability".casefold()` → `True`; removing the rejection turns
  `test_mechanism_preselecting_fixture_is_rejected_by_the_protocol` red.
* **"Does the schema validator reject placeholders in array items?"** — **Yes.** The `items`
  recursion re-enters `validate()` and the `placeholder: false` branch fires on the string item;
  removing the recursion turns `test_array_item_placeholder_is_rejected` red.
* **"Any test that would still pass if the implementation were wrong?"** — Yes, four classes:

### C1. `test_stale_shared_contract_binding_is_rejected` passes for the wrong reason (Task 4)

`stale_contract.json` sets `shared_contract_blob` to `1111…1111` **and** leaves
`freeze_digest` at `"0000…0000"`. In `validate()` the object branch iterates `properties` in
declaration order, and `freeze_digest` is declared **before** `shared_contract_blob`. All-zero is
valid hex so the pattern passes, but it is in `PLACEHOLDERS`, so the rejection fires at
`freeze_digest` and `shared_contract_blob` is never examined:

```
stale_contract -> SchemaError: $.freeze_digest: placeholder value rejected
```

Mutation proof: **removing the `enum` check entirely leaves the whole 38-test suite green**
(`[M11-no-enum-check] rc=0 ALL-PASS`, "Ran 17 tests"). The stale-binding rejection the test names
is therefore not enforced by anything. Minimal correction (implementation-level, no plan change):
give `stale_contract.json` a well-formed non-placeholder `freeze_digest` (e.g. `"a"*64`) so the
only remaining defect is the stale contract digest — or, equivalently, drop `placeholder: false`
from `freeze_digest` in the fixture by asserting the specific message. Prefer the fixture edit:
it also removes the redundant second defect flagged in C2's sibling case.

### C2. `test_placeholder_is_rejected` passes for the wrong reason (Task 4)

`placeholder.json` sets `"hypothesis_id": "TODO"`. `hypothesis_id` declares
`"pattern": "^[a-z0-9][a-z0-9_-]{0,127}$"` and the pattern rejects uppercase `TODO` **before** the
placeholder branch is reached:

```
placeholder -> SchemaError: $.hypothesis_id: pattern mismatch
```

So the Task-4 fixture does not exercise placeholder detection at all — confirmed by
`[M9-no-placeholder-check]`, where removing placeholder support from `schema.py` leaves all 8
fixture tests green. Placeholder detection *is* genuinely covered elsewhere in the batch
(`test_placeholder_values_are_rejected` needs it for the `"0"*64` case, which satisfies the
pattern; `test_array_item_placeholder_is_rejected` needs it because `tags.items` has no pattern),
so this is a coverage-placement defect, not a coverage hole. Minimal correction
(implementation-level): use a lowercase-alphabet placeholder for `hypothesis_id` (e.g. `"todo"`)
or move the placeholder defect into `change_reason` (which has `placeholder: false` and no
pattern), so the named mechanism is the one that fires.

### C3. `P1`, `P2`, `P3`, `P7` have no negative test

Hardcoding each of these four predicates to `True` leaves the suite fully green
(`[P1-always-met] rc=0`, `[P2-always-met] rc=0`, `[P3-no-seed-check] rc=0`,
`[P7-always-met] rc=0`), whereas the analogous mutations for `P4`, `P5`, `P6`, `P8` all turn tests
red. This matches the plan's own Design-identifier mapping, which says preconditions are
"Exercised by Task 2 tests (`P4`, `P5`, `P6`, `P8`)" — i.e. it is a stated, not accidental, gap.
Non-blocking; recorded so the later `BR-9`/Task 14 work is not credited with coverage it does not
have.

### C4. `valid.json` is not valid on disk

Validating the committed fixture as-is yields `$.freeze_digest: placeholder value rejected`; the
test must overwrite `freeze_digest` in memory with the real `seal()` digest first. This is exactly
what the plan's Task 4 Step 3 specifies ("`valid.json` carries a zero digest that the test
overwrites with the real seal"), so it is compliant — but the artifact is a fixture *template*, not
a self-contained valid preregistration, and it is worth labelling as such when Task 16 scans the
fixture directory.

### C5. Over-broad rejection tokens and one type leak

`_MECHANISM_TOKENS` matches case-folded **substrings** anywhere in any string, so ordinary prose
containing `lease` (`release`, `please`, `cleanse`) or `lance` (`balance`, `surveillance`) is
rejected as "mechanism preselection". This is fail-closed (over-rejection, never under-rejection)
and is exactly the list the plan specifies, so it is compliant; but a future real preregistration
whose `change_reason` reads "released after the seal" would be rejected with a misleading message.
Related: `SealedProtocol.verify()` raises bare `ValueError` (not `ProtocolError`) when an observed
value is not a mapping, via `dict(value)`.

### C6. `_MAX_CONCURRENCY` is a third, uncross-checked copy of the concurrency ceiling

`src/gate2/protocol.py` hardcodes `_MAX_CONCURRENCY = 1`; `src/gate2/__init__.py` declares
`MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1`; `config/gate2/default.json` declares
`resource_ceiling.heavy_local_exec_max_concurrent_without_new_measurement = 1`. `protocol.py`
imports neither of the other two, and no Task-1..4 test cross-checks the protocol constant against
either. Plan line 4737 records the config/schema duplication as an accepted, tested duplication;
this third copy is not covered by that note.

### C7. Cosmetic

`tests/gate2/unit/test_package.py` imports `hashlib` and never uses it (also present in the plan
block). `test_all_five_fixtures_exist` enumerates six fixtures. Commit subjects differ from the
plan's Task Step 6 `git commit -m` strings (they add the task number and a TDD-evidence body);
this is an improvement on the plan, not drift.

---

## 6. Evidence discipline and maturity — **PASS**

Scanned every added line of the range:

```
$ for s in M2_SCAFFOLDED M3_SYNTHETIC_READY M4_OUTCOME M4_READY "production SLA" \
           "service level" p99 "real deficit" "deficit reproduced" adoption; do
    printf "%-22s " "$s"; git diff 70575fc7 a3978de4 -- . | grep -c "^+.*$s"; done
M2_SCAFFOLDED          0
M3_SYNTHETIC_READY     0
M4_OUTCOME             0
M4_READY               0
production SLA         0
service level          0
p99                    0
real deficit           0
deficit reproduced     0
adoption               0
```

The only `mechanism` hits in added lines are the negating module docstring ("never adopts a
reliability mechanism"), the `_MECHANISM_TOKENS` rejection tuple, and the rejection call/raise
sites. Nothing in the range claims `M2_SCAFFOLDED`, `M3_SYNTHETIC_READY`, `M4`, a production SLA,
a measured/real deficit, or a mechanism justification. The range's own maturity framing stays at
scaffolding: `synthetic_only: true`, `bound_scope` labels every bound `SYNTHETIC_PROTOCOL_TEST`,
the lock file states the real identity "remains parked (DEP-9)", and commit bodies carry only TDD
RED/GREEN/REGRESSION evidence — no maturity assertion. Consistent with plan `AR-3`/`AR-4`/`AR-6`
and AGENTS.md §6/§13.

---

## 7. Prohibitions — **PASS**

| Prohibition | Evidence |
| --- | --- |
| No network use | `NETWORK_IMPORT_PATTERN` (plan lines 4084–4087, anchored `import`/`from` alternation) over all three candidate `src/gate2/*.py` → `[]` matches in each file |
| No package installation | `requirements/gate2.lock` has no `==` and no package name; `config/gate2/default.json` `runtime.third_party_dependencies = []`; added lines contain no `pip`/`install` |
| No provider call | no added line matches `provider`, `api_key`, `requests`, `httpx`, `aiohttp`, `urllib`, `http` |
| No model download | no added line matches `download`, `weights`, `huggingface`, `torch`; the only model-adjacent token is the `NOT_OBSERVED`-style prose in the lock comment |
| No media read | no added line matches `ffmpeg`, `ffprobe`, `media`, `archive`; no file under `src/gate2` opens anything but `schemas/gate2/*.json` and the repo's own config/lock/test-gate paths |
| No mechanism adoption | `scan_lock_files` pattern (`redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib`) over `requirements/gate0.lock` and `requirements/gate2.lock` → `[]` for both; `redis`/`vector service` appear **only** as rejection tokens in `_MECHANISM_TOKENS` and as fixture defect text |

`src/gate2/*` contains no `subprocess`, `socket`, `os` shell-out, or filesystem write call in this
batch. Nothing is installed, downloaded, called out to, or adopted anywhere in the range.

---

## 8. Independence of the RED/GREEN claim — **PASS WITH COMMENTS** (Tasks 1–4 confirmed at file level)

The committed evidence under `docs/agent-runs/run-20260913-gate2-exec/evidence/` is untracked at
`a3978de4` (`git status --porcelain` → `?? docs/agent-runs/run-20260913-gate2-exec/`), so it could
not be read and is **not** credited. Instead each task's *test file* was re-run against the
candidate tree with its *implementation artefact* removed:

| Task | Implementation artefact removed | Result | Confirmed? |
| --- | --- | --- | --- |
| 1 | `src/gate2/__init__.py` / `config/gate2/default.json` / `requirements/gate2.lock` | 3 / 2 / 1 named tests red | **YES** — each of the 5 Task-1 tests is backed by a committed artefact (the other 2 of the 5 are backed by the config and lock files) |
| 2 | `src/gate2/protocol.py` | all 16 `test_protocol` red; all 8 fixture tests red | **YES** |
| 3 | `src/gate2/schema.py` (and `schemas/gate2/preregistration.json`) | all 9 `test_schema` red; 5 tests red for the schema file | **YES** |
| 4 | `tests/gate2/fixtures/protocol/<one>.json` (each of six, individually) | that fixture's named test + `test_all_five_fixtures_exist` red | **YES** |

Additionally the two claimed RED states were reproduced independently **without** the untracked
evidence: Task 1 → `Ran 5 tests / FAILED (errors=5)`; Task 4 → `Ran 8 tests / FAILED
(failures=1, errors=6)`.

**Caveats on the strength of that confirmation:**
* *Task 1* is confirmed only at the import/existence level. Its five assertions are
  consistency checks between a literal and the same literal repeated in `config/gate2/default.json`;
  none of them computes a digest from repository bytes. This is what lets the wrong
  `GATE0_SURFACE_AGGREGATE_SHA256` (§3b) pass unremarked — see BLOCKER-1.
* *Task 4* is confirmed for file presence and for the mechanism/missing-digest/valid assertions,
  but two of its six invalid-variant assertions (`stale_contract`, `placeholder`) are satisfied by a
  different rejection path than the one they name (C1, C2).
* *Tasks 2 and 3* are confirmed most strongly: their tests fail for the intended reasons, not
  merely on import, per the mutation table in §5a.

---

## 9. Post-pinned-range context for BLOCKER-1 (read-only, **outside** the reviewed range; no verdict here is based on it)

While this lane ran, a concurrent writer committed Tasks 5–16, so the blocker's downstream impact
can be stated from committed bytes at `HEAD` without running anything:

```
$ git grep -n "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7" HEAD -- .
HEAD:scripts/verify-gate2.sh:30:if [[ "$surface_sha" == "2069f2e0…c7dfa7" ]]; then
HEAD:src/gate2/__init__.py:14:GATE0_SURFACE_AGGREGATE_SHA256 = "2069f2e0…c7dfa7"
HEAD:config/gate2/default.json:7:    "gate0_surface_aggregate_sha256": "2069f2e0…c7dfa7",
HEAD:tests/gate2/unit/test_package.py:24:                         "2069f2e0…c7dfa7")
HEAD:docs/superpowers/plans/…-scaffolding.md:28,187,235,256,4487  (plan copies)
```

and the post-range implementation is byte-identical to the plan's (and therefore still includes
the gitignored bytecode):

```python
# HEAD:src/gate2/evidence.py:48-57
def gate0_surface_digest(repo_root: Path) -> str:
    rows = []
    for tree in gate2.FROZEN_SURFACE_TREES:
        for path in sorted((repo_root / tree).rglob("*")):
            if path.is_file():
                rows.append({"path": str(path.relative_to(repo_root)),
                             "sha256": sha256_file(path)})
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
```

`scripts/verify-gate2.sh` runs the suite with `PYTHONDONTWRITEBYTECODE=1` and then checks
`surface_sha == "2069f2e0…"`; because `src/gate0/**/__pycache__` already exists in this worktree the
check passes **here**, but on a clean checkout the computed value is
`a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af` and the check reports
`FAIL  Gate-0 surface aggregate digest changed`. BLOCKER-1 is therefore not cosmetic: it is the
gate that Task 16's own verifier will trip first on any fresh clone. Resolving it after Task 16
costs five literal edits (four code/test plus the plan's own table and `verify-gate2.sh` check)
rather than the three listed in §BLOCKER-1.

---

## FINAL VERDICT

### `BATCH_BLOCKED`

**BLOCKER-1 — `GATE0_SURFACE_AGGREGATE_SHA256` is not reproducible from committed bytes; it is a digest of this host's gitignored `__pycache__`.**

* **Where.** `src/gate2/__init__.py:17` and `config/gate2/default.json` `bindings.gate0_surface_aggregate_sha256`, both
  `"2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7"`; asserted by
  `tests/gate2/unit/test_package.py::test_package_exposes_the_frozen_binding_constants` and
  `::test_config_repeats_the_same_bindings`; consumed by plan Task 15 `M2-4` (plan lines 4210–4213)
  and Task 16 (plan lines 4488–4490). Plan citation: Task 1 Step 3 and the frozen-bindings table
  (plan line 28, "109 files").
* **Why it blocks.** The committed surface is 99 files and hashes to
  `a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af`. `2069f2e0…` is produced
  only when the ten gitignored, locally generated `src/gate0/**/__pycache__/*.cpython-314.pyc`
  files are present (99 + 10 = the 109 the plan counted). On the committed tree, on a fresh clone,
  or under any other CPython minor, the value cannot be reproduced, so `M2-4` will fail closed for
  an environmental reason. This falsifies the plan's own claim (line 30) that both frozen-surface
  digests are "content addresses… environment-independent and does not require Git", and it makes
  Task 1's binding test unfalsifiable with respect to this constant.
* **Exact minimal correction.** Change the digest definition and re-derive the constant so it is a
  function of committed bytes only; concretely, in `gate0_surface_digest` skip the gitignored
  bytecode class before hashing —
  `for path in sorted((repo_root / tree).rglob("*")): if "__pycache__" in path.parts or path.suffix == ".pyc": continue`
  — and then replace the literal in three places with the recomputed committed-surface value
  (`a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af` for the 99 tracked files, so
  that the plan's "(109 files)" parenthetical becomes "(99 files)"): `src/gate2/__init__.py`,
  `config/gate2/default.json`, and the literal in `tests/gate2/unit/test_package.py`. Add one
  assertion that recomputes the digest from repository bytes and compares it to the constant, so
  the binding is falsifiable rather than self-referential. Two further copies landed after this
  batch and must move with it (`scripts/verify-gate2.sh:30` and the plan's frozen-bindings table /
  fence copies — see §9).
* **Level.** **Plan-level.** The implementer transcribed the plan verbatim (Task 1 Step 3 config and
  `__init__.py` blocks are byte-identical to the delivered plan), and no Gate-0 byte changed in the
  range. The wrong value is the approved plan's. Correcting it changes a frozen binding that appears
  in the delivered plan's frozen-bindings table, so it requires an owner/plan erratum (or an
  explicit main-agent re-derivation recorded against the plan), not a unilateral implementer edit.

No other blocker found. Items 1, 2, 4, 6, 7 are **PASS**; items 5 and 8 are **PASS WITH COMMENTS**
(C1–C7), none of which prevents merge on its own.

**Disposition recommendation:** if the owner is willing to correct the frozen binding value, the
correction is a three-line plus one-test change and this batch becomes `BATCH_PASS_WITH_COMMENTS`
with C1–C7 recorded as follow-ups for Task 15/16; otherwise the batch ships with a binding that
cannot be satisfied on a clean checkout.
