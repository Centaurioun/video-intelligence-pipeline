# PR2 — Executability / TDD / Interfaces review memo

**Lane identity.** run_id `run-20260920-gate0-recovery-evidence-dag-implementation-plan`;
lane_id `PR2-executability-tdd-interfaces`; model/reasoning contract `deepseek-flash` / `high`
(no self-escalation, no nested delegation); write mode `REVIEW_ONLY`.
**Branch** `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PR2-executability-tdd-interfaces`.
**Worktree** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PR2-executability-tdd-interfaces`.
**Plan freeze commit** `7e849a4f76060b05961c2b6041a267db6fb0f6bf` (worktree HEAD at start, clean tree).

**Verdict: `PR2_BLOCKED`.** The plan is unusually detailed and mostly well-formed, but it cannot be
executed as written: the shared Git plumbing cannot create any of the nested-path trees the graph
requires, and at least 9 of 17 tasks ship a RED→GREEN pair whose GREEN step is arithmetically
unreachable. Details below.

---

## 1. Freeze identity

```
$ git rev-parse 7e849a4f:docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
827ad4e19f56812562dc93376a36f33204800a8d
$ git cat-file -s 7e849a4f:<plan>
233734
$ git show 7e849a4f:<plan> | shasum -a 256
2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d  -
$ git show 7e849a4f:<plan> | wc -l
4763
$ shasum -a 256 <worktree plan> ; wc -l <worktree plan>
2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
4763
```

Freeze identity **verified**: blob `827ad4e1…` (matches the task contract), sha256
`2cedb583…`, 4763 lines. The main checkout is at the same commit `7e849a4f` and its copy of the plan
has the same sha256, so all line citations below are valid against the frozen bytes.

**Environment note (read-only lane).** `GATE0_PY` is unset and no `.venv-gate0` exists in either
checkout; per the plan (Global Constraints, "creating or installing the environment is outside this
plan's authorization") I did not create one and did not run `pytest`. All findings below are static
(byte/offset arithmetic, string-grep of the local git binary, and symbol/interface comparison). The
baseline `1028 passed, 2 deselected` was therefore **not** re-measured; the deselect mechanism it
describes does exist (`tests/gate0/conftest.py:983,1003-1008`).

---

## 2. Adversarial probe: `git mktree` cannot create the plan's trees (systemic blocker)

`GitObjectStore.create_tree` (plan Task 2, lines 848-851) pipes literal
`100644 blob <sha>\t<path>` lines into `git mktree`:

```python
def create_tree(self, entries: Mapping[str, str]) -> str:
    payload = b"".join(
        f"100644 blob {entries[path]}\t{path}\n".encode("utf-8") for path in sorted(entries))
    return self._run("mktree", input_bytes=payload).decode().strip()
```

`git mktree` reads "non-recursive `ls-tree` output format" (`man git-mktree`) and **rejects any entry
path containing `/`**. Verified against the local git without executing the plan or touching the repo:

```
$ git --version
git version 2.55.0
$ python3 - <<'EOF'   # read-only scan of the git binary
i = open(git,"rb").read().find(b"path %s contains slash"); print strings near i
EOF
... git mktree [-z] [--missing] [--batch]
... input format error: %s
... entry '%s' object type (%s) doesn't match mode type (%s)
... entry '%s' object %s is unavailable
... path %s contains slash
... builtin/multi-pack-index.c        # next object file starts here
```

The format string sits inside the `builtin/mktree.c` string block (bounded by the mktree usage line
and the next builtin's file-name string). So `mktree` dies/errors on such paths; `_run(check=True)`
raises `GitError` and the tree is never produced.

Every task that anchors nested paths therefore cannot reach GREEN:

| Call site (plan lines) | Nested paths supplied | Affected task |
|---|---|---|
| `1274-1276` (`_commit`, keys from `AUTHORITY_PATHS`) | `docs/architecture/…`, `docs/superpowers/…`, `docs/gates/…` | Task 4 |
| `1299` | `S10/result-manifest.json` | Task 4 |
| `1898-1899` (`ANCHOR_MEMBER_PATHS`) | `inputs/S1.render-input.json` … | Task 6 |
| `1820`, `2469` (tamper trees) | `inputs/S5.extra.json`, `seal/self.json` | Tasks 6, 8 |
| `2560-2563` (`f"seal/{member.member_name}"`) | `seal/code-region.bin` … | Task 8 |
| `2703`, `2711` (`S8_PACKAGE_PATH`) | `s8/codesign-entitlements.txt` | Task 9 |
| `3534-3574` | `inputs/…`, `seal/identity.json` | Task 13 |
| `3639-3645` (`PACKAGE_RESULT_PATHS`, `S8_PATH`) | `results/…`, `s8/…` | Task 13 |
| `4546-4548` (hybrid tree) | inherited `inputs/…` | Task 17 |

This is the single largest blocker. It is not a test-only artifact: `create_anchor`
(Task 6), `create_seal_commit` (Task 8) and `create_evidence_package` (Task 13) all route their
production trees through `create_tree`.

Task 2's own tests still pass because they use flat names (`a.txt`, `b.txt`), so the defect is
invisible until Task 4 — i.e. Task 2 GREEN does not prove the contract its consumers rely on.

---

## 3. Per-task executability table

Legend: **Create** = every `Create:` path is new at the freeze commit (`git cat-file -e` says missing:
verified, see §4). **RED cmd** = targeted pytest form is real and its stated failure mode is coherent.
**GREEN** = the shown implementation makes the shown tests pass. **Counts** = regression arithmetic.
**Commit** = names only paths the task writes. **Iso** = reviewable in isolation.

| # | Create / Modify targets | RED cmd & failure | GREEN reachable? | Regression arithmetic | Commit paths | Iso |
|---|---|---|---|---|---|---|
| 1 | constants (new) | ✓ `ModuleNotFoundError` | **NO** — `test_predicate_and_code_registries_are_bijective` asserts `len(EVIDENCE_DAG_PREDICATE_IDS) == 31`; the Task-1 registry defines **29** (`PREDICATE_FAILURE_CODES`, lines 566-596; counted `29`). `11 passed` unreachable (10 pass / 1 fail) | 1039 = 1028+11 ✓ (but 1 fails) | ✓ | ✓ |
| 2 | git plumbing (new) | ✓ | ✓ 5/5 with flat paths | 1044 = 1028+11+5 ✓ | ✓ | ✓ |
| 3 | macho (new) + `conftest.py` | ✓ (but the second claimed failure is impossible — the fixture is added in Step 1, so `fixture 'signed_image_builder' not found` cannot occur) | **NO** — two failures: (a) the fixture writes `identifier` at offset **48** (`ident_offset = 44 + 4`) which is exactly the `teamOffset` field the parser reads (`struct.unpack_from(">I", code_directory, 48)`, line 1170, version `0x20400`), so `fields.team_identifier == ""` while line 922 asserts `"TEAMID1234"`; (b) line 958 patches `nSpecialSlots` at `cd+28`, but `nSpecialSlots` is at **+24** (`nCodeSlots` is at +28), so no `MachOParseError` is raised and `pytest.raises` fails. `6 passed` unreachable (4 pass / 2 fail) | 1050 = 1028+11+5+6 ✓ (but 2 fail) | ✓ (conftest is written and added) | ✓ |
| 4 | authority (new) | ✓ | **NO** — nested `create_tree` (§2) kills all 4; independently, `test_generation_identity_is_derived_and_collision_fails_closed` calls `derive_authority(store, second)` (ordinal 1, no `ancestry_commit`) then `evaluate_p2(store, later, second)`, which recomputes with `1 + len(recorded S10 identities)` = 2 → `GENERATION_IDENTITY_COLLISION`, while the test asserts `SATISFIED` | 1054 = 1028+16 ✓ | ✓ | ✓ (fails) |
| 5 | snapshot (new) | ✓ | **YES** — 9/9; `EXECUTION_MODES` contains `STAGE_B_NETWORK_EVIDENCE_ONLY` (`macos_stage_b_v3_schema.py:25`) | 1063 = 1028+26 ✓ | ✓ | ✓ |
| 6 | anchor (new) | ✓ | **NO** — nested `create_tree` (§2) plus a hash-domain bug: `evaluate_p18b` compares `hashlib.sha256(current).hexdigest()` (64 hex) with `record.member_blob_ids[name]` (a git **blob id**, 40 hex) → the "unchanged" case returns `FROZEN_EVIDENCE_MUTATED_BY_BUILD` where line 1838 asserts `SATISFIED` | 1068 = 1028+31 ✓ | ✓ | ✓ (fails) |
| 7 | projection (new) | ✓ | **NO** — `build_projection` creates members only for slots −1,−3,−5,−7 (lines 2214-2231); `test_unbound_slot_state_cannot_reference_a_preimage` does `next(m for m in projection.members if m.slot == slot)` for −4/−6 → `StopIteration`. `9 passed` unreachable (8/1) | 1077 = 1028+40 ✓ | ✓ | ✓ (fails) |
| 8 | seal (new) | ✓ | **NO** — nested `create_tree` (`seal/…`) kills `create_seal_commit` → all 6 fail. (Also latent: `evaluate_p5b` line 2590 uses `record.member_blob_ids.get(path, "").encode()` so `b"" in payload` is always true; the smuggled case passes for the wrong reason.) | 1083 = 1028+49 ✓ | ✓ | ✓ (fails) |
| 9 | s8 (new) | ✓ | **NO** — nested `create_tree` (`s8/…`) on two tests; `test_parsed_equality_is_separate_from_byte_identity` asserts `s8 != payload` although `extract_s8_bytes(PAYLOAD)` **is** `PAYLOAD` byte-for-byte (slice+strip+`\n`); `test_p8_fails_when_the_exact_s8_bytes_are_not_retained` expects a `FAILED` code but `extract_s8_bytes(b"parsed-only-record")` raises uncaught `ValueError`; `test_transform_is_inert_...` asserts `payload_to_s8_reference(PAYLOAD) == s8` but the transform rewrites `http://` → `https://` and collapses `>\s+<`. `8 passed` unreachable (5/3) | 1091 = 1028+55 ✓ | ✓ | ✓ (fails) |
| 10 | references (new) | ✓ | **NO** — `test_authority_arm_requires_the_full_tuple` omits `repository_path` while `Reference.is_authority()` requires it (line 2982) → asserts `True`, gets `False`; `resolve_reference` would raise `AUTHORITY_REFERENCE_INCOMPLETE`. `5 passed` unreachable (4/1) | 1096 = 1028+63 ✓ | ✓ | ✓ (fails) |
| 11 | retention (new) | ✓ | **NO** — `_preimage_exists` compares a recorded **sha256 digest** with `store.blob_at(...)` **git blob ids** (lines 3197-3203). Tests 1 (`MODE_A`) and 3 (mode B refused because a preimage exists) therefore get `None` / `MODE_B` instead. `7 passed` unreachable (5/2) | 1103 = 1028+68 ✓ | ✓ | ✓ (fails) |
| 12 | results (new) | ✓ | **YES** — 5/5; no Git tree construction in this task | 1108 = 1028+75 ✓ | ✓ | ✓ |
| 13 | package (new) | ✓ | **NO** — three independent failures: (a) nested `create_tree`; (b) `store.hash_blob(data)` is `hash-object` **without `-w`**, so the result blobs do not exist and `mktree` rejects them as unavailable (line 3641); (c) `evaluate_p21` fails a legitimate additive hop because `if store.diff_name_status(left, right): return failed(...)` treats *any* diff (including status `A`) as non-additive (line 3655) — so line 3550 expects `SATISFIED` and gets `FAILED`; and (d) `added_paths` also contains `S8_PATH`, while line 3549 asserts equality with `PACKAGE_RESULT_PATHS.values()` (3 paths). `4 passed` unreachable (0/4) | 1112 = 1028+80 ✓ | ✓ | ✓ (fails) |
| 14 | gate (new) | ✓ | **NO** — `test_registry_covers_every_certified_predicate_id` reads `REGISTRY` at import; `_register_all()` only runs inside `evaluate_tier1_gate()` (and only after Task 15 exists) → empty registry. Even after Task 15, `register_predicates` registers **25** of the **29** ids — P10 has **no implementation anywhere**, P22/P23 are gate-local, and `snapshot.evaluate_p24` is never registered. Also `evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS)` leaves **P22** unguarded (only capability rows are counted) → `GATE_COVERAGE_INCOMPLETE` where line 3759 asserts `SATISFIED`. `7 passed` unreachable (5/2) | 1119 = 1028+91 ✓ | ✓ | **NO** (registry test silently needs Task 15) |
| 15 | orchestrator + CLI (new ×2) | ✓ | **YES** for its own 7 tests (4 orchestrator + 3 CLI) | 1126 = 1028+98 ✓ | ✓ | ✓ (own tests) |
| 16 | `scripts/stage-b-build-app.sh:4-19`, `.gitignore` | ✓ | **NO, and unsafe** — the PATH shim stubs `swift`/`codesign`, but the replacement script (and the retained lines 20-23) invoke **`/usr/bin/codesign`** by absolute path, bypassing the shim: `test_frozen_inputs_are_consumed_and_discovery_is_not_re_run` would execute the real `/usr/bin/codesign` (present, 458576 bytes) with a synthetic identity, fail under `set -e`, and never reach `returncode == 0`. `3 passed` unreachable | no count stated | ✓ but includes an existing test file it may never write (see §7) | partial |
| 17 | adversarial (new test only) | ✓ (vacuously; "FAIL only if an attack succeeds") | **NO** — the `sealed` fixture uses `create_anchor` + `create_seal_commit` + `create_evidence_package` (nested trees, §2) → all 7 error. Independently: `test_retention_laundering_and_missing_evidence_stay_closed` asserts `is None` where the sha256-vs-blob-id bug returns `MODE_B`; `test_s8_byte_mismatch_...` calls `evaluate_p8` on `b"not-the-retained-slice"`, which raises uncaught `ValueError`. `7 passed` unreachable (0/7) | **1133 stated; arithmetic gives 1129 + 7 = 1136** (the stated 1133 omits Task 16's +3) | incomplete (see §7) | **NO** (Step 3 fixes live in earlier tasks' files) |

Summary: **GREEN reachable in isolation for Tasks 2, 5, 12, 15 only (4/17).** Tasks 3, 4, 6, 7, 8, 9,
10, 11, 13, 14, 16, 17 have at least one test that cannot pass as written; Task 1 does too.

---

## 4. Create-path reality

All 35 declared `Create:` paths are absent at `7e849a4f` (verified by `git cat-file -e <freeze>:<path>`
returning non-zero for each), so **no path collision** and no overwrite of existing files. Layout
conventions are consistent with the repository: `macos_stage_b_*` module prefix matches the 13
existing modules in `src/gate0/feasibility/`; `test_evidence_dag_*.py` matches the flat
`tests/gate0/unit/test_*.py` convention (no `__init__.py`, no second conftest — the plan states this
correctly); `scripts/stage-b-evidence-dag.py` matches the hyphenated `scripts/stage-b-*.py` convention.

Modify targets all exist: `tests/gate0/conftest.py` (1008 lines), `scripts/stage-b-build-app.sh`
(23 lines), `.gitignore` (47 lines). Two cited-region exceptions:

* `tests/gate0/conftest.py` "append after `make_v3_receipt`, ~line 864" — `make_v3_receipt` is at
  **line 771**; ~line 864 is inside a later fixture. The symbol exists, the line is stale. The
  companion import claim is exactly right: `import hashlib` at :36, `import subprocess` at :39,
  `import sys` at :40, and **`import struct` is absent** — the plan's instruction to add it is correct.
* `scripts/stage-b-build-app.sh:4-19` — the range is real, but the file has 23 lines; the replacement
  block re-adds `codesign --verify` and `echo "$APP"` while lines 20-23
  (`codesign --verify`, `codesign -dvvv …`, `codesign -d -r- …`, `echo "$APP"`) are left in place, so
  the resulting script duplicates commands. Not fatal, but the range is not a clean replacement unit.

---

## 5. Interface graph — mismatches

Built from the plan's `Consumes`/`Produces` lines against the shown code bodies.

1. **`EVIDENCE_DAG_PREDICATE_IDS` cardinality.** Task 1 test asserts `31` (line 366); the registry it
   tests defines `29` (lines 566-596). The same tuple is the coverage domain of Task 14's
   `set(REGISTRY) == set(EVIDENCE_DAG_PREDICATE_IDS)`. **Changed constant/assert mismatch.**
2. **`REGISTRY` incompleteness.** Task 15 `register_predicates` (lines 4164-4188) registers 25 ids and
   omits **P10** (never implemented anywhere — `grep -i evaluate_p10` over the plan: no match),
   **P22**, **P23** (Task 14-local) and **P24** (`snapshot.evaluate_p24` exists but is never
   registered). Task 14's coverage test is unmeetable.
3. **`EvidenceDagRun` advertised methods not implemented.** Task 15 `Produces` lists `authority()`,
   `snapshot(s1,s2,s3,s4)`, `anchor()`, `seal(...)`, `measure(...)`, `results(...)`, `package(...)`;
   the shown class defines only `__init__`, `enter`, `enter_substage`, `tier1_state`,
   `execute_generation_b`. The N1…N8 machine never wires Tasks 1-14 modules at all.
4. **Stale fixture names.** `File Structure` / Modify table (lines 194, 884) declares fixtures
   `evidence_repo`, `fake_signed_image_bytes`, `script_module`, `evidence_authority_values`. None is
   defined or used anywhere else in the plan; the actual conftest addition is
   `signed_image_builder` (Task 3, line 976). (See §8.)
5. **`S8_PACKAGE_PATH` duplication.** Task 9 defines `S8_PACKAGE_PATH =
   "s8/codesign-entitlements.txt"`; Task 13 re-defines the same value locally as `S8_PATH`. Values are
   identical, so no break — but the self-review's claim that Task 13 *uses* `S8_PACKAGE_PATH` is not
   what the code shows.
6. **P13 scope contradiction.** D4 (line 224) and the P13 docstring say the scan is
   "declared-or-textual-member scoped, **never over the opaque `CodeDirectory`**"; the implementation
   builds `textual` from every member with bytes, which *includes* `code_directory` (lines 2309-2311).
   `test_p13_does_not_scan_the_opaque_code_directory` therefore proves nothing — it passes only
   because the synthetic CD happens to contain no forbidden pattern.
7. **Unused/overstated `Consumes`.** Task 11 claims `SealProjection`/`build_identity_manifest`; Task 12
   claims `GitObjectStore`; neither implementation imports them. Task 3/7 consume
   `UNBOUND_SPECIAL_SLOTS`, `BOUND_RETAINED_SLOTS`, `BOUND_ELIDED_SLOT` which the Task 1 `Produces`
   list omits (defined in code, so runtime-safe; listing is incomplete).
8. **Fixture-locality rule vs task code.** Global Constraints: "All fixtures live in
   `tests/gate0/conftest.py`". Tasks 4, 6, 8, 9, 10, 11, 13, 15, 17 define module-local `repo`/
   `authority_repo`/`anchored`/`package`/`graph`/`run` fixtures. Benign at runtime, inconsistent with
   the stated rule.

The core signatures that *do* line up: `GitObjectStore` methods, `derive_authority`, `build_s1/s3/s4`,
`ANCHOR_MEMBER_PATHS`, `create_anchor`, `build_projection`/`build_identity_manifest`,
`create_seal_commit`, `evaluate_p1…p25` call signatures, `RecordedValue`,
`build_verification_record`/`build_result_manifest`, `create_evidence_package`, and the CLI flag names
asserted by `test_stage_b_evidence_dag_cli.py` all match between producer and consumer tasks.

---

## 6. Fixtures and test-seam reality

* `signed_image_builder` (Task 3, lines 975-1024) is shown **in full** and is self-contained: stdlib
  (`struct`, `hashlib`) + `pytest`, builds bytes in memory, no writes, no network, no build/sign, no
  real-bundle bytes. Its two defects are the offset ones in §3 (identifier over `teamOffset`;
  the unsupported-slot patch at the wrong field offset).
* `tests/gate0/conftest.py` currently imports `pytest` (:42) and `hashlib` (:36) but **not**
  `struct`; the plan states exactly this and instructs adding `import struct` between `:39` and `:40`.
  Correct and complete.
* Task 16's shim (`_shim`, lines 4324-4337) stubs `swift` (echoes a fake `--show-bin-path`) and
  `codesign` on `PATH`, writes a fake executable product, and never calls the SDK. That part is fine.
  **But** the production script under test calls **`/usr/bin/codesign`** by absolute path (lines
  4417-4418, and retained lines 20-22), so PATH interception does not apply: test 3 executes the real
  `codesign` binary. It is a shim gap, not just a test-expectation gap.
* No other fixture body is introduced by the plan; Tasks 4/6/8/9/10/11/13/15/17 fixtures are inline
  `tmp_path` `git init` helpers (subprocess `git init` only — no build/sign/network).

---

## 7. Impossible / incoherent commit boundaries

* **Task 17.** Step 3 mandates "the fix belongs in the owning module and must be committed **in the
  owning task's file**", but Step 6's `git add` names only
  `tests/gate0/unit/test_evidence_dag_adversarial.py`. Any mandated fix to a Tasks 1-15 module would
  be left uncommitted (and would mutate files whose commit steps already ran).
* **Task 16.** Step 6's `git add` names `tests/gate0/unit/test_stage_b_build_script.py`, which the
  task itself only *conditionally* edits ("may now FAIL … update that test"). I read the file: it
  asserts only the three strings `swift build … --show-bin-path`, `PRODUCT="$BIN_PATH/…"` and
  `cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"` — all three are preserved verbatim by the
  replacement block, and it does not pin `APP=` or `BUILD_ROOT=`. So the pre-existing test will
  **pass**, the stated failing expectation is false, and `git add <unchanged file>` is a no-op. It
  also contradicts the plan's own `Leave unchanged (explicitly) … every existing test file`.
* **Task 3** correctly adds the `conftest.py` it modifies; **Task 15** correctly adds both new test
  files. No other task names a path it does not write.

---

## 8. Undefined / placeholder material

No literal `TBD`/`TODO`/"implement later"/"similar to Task N"/"add appropriate"/"handle edge case"
exists in the plan body outside the intended `PLACEHOLDER_TOKENS` constant and its test (verified by
grep). The self-review's claim is nonetheless **false in substance**:

* Undefined names: `evidence_repo`, `fake_signed_image_bytes`, `script_module`,
  `evidence_authority_values` (declared, never defined); `evaluate_p10` (P10 has no implementation).
* Undefined API: `EvidenceDagRun.authority/snapshot/anchor/seal/measure/results/package`.
* Non-deterministic instruction: Task 16 Step 5's conditional "update that test … re-run until the
  full suite is green" hands the executor an unspecified edit for a test that does not need one.
* Regression arithmetic: Task 17 states `1133 passed, 2 deselected`; 1028 + 98 (Tasks 1-15) + 3
  (Task 16) + 7 (Task 17) = **1136**. The stated figure silently drops Task 16's +3.

---

## 9. Independent reviewability

* Independently reviewable and green: **Tasks 2, 5, 12, 15** — subject to §2 for Task 2's nested-path
  contract and §5.3 for Task 15's unimplemented orchestrator methods.
* Independently reviewable but **not green as written**: Tasks 1, 3, 4, 6, 7, 8, 9, 10, 11, 13, 16.
* **Not independently reviewable:**
  * **Task 14** — its `test_registry_covers_every_certified_predicate_id` can only pass after Task 15
    defines `register_predicates` (forward dependency against task order), and even then the registry
    is incomplete (P10/P22/P23/P24). A reviewer cannot accept Task 14 on its own commit.
  * **Task 17** — by construction it consumes Tasks 1-15, and its "fix the owning module" mandate
    crosses commit boundaries that Step 6 does not cover; it is a cross-cutting suite, not a task
    with an isolable accept/reject test.

---

## 10. Envelope

```
PR2_VERDICT = PR2_BLOCKED
PLAN_BLOB = 827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256 = 2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES = 4763
NONEXISTENT_CREATE_PATHS_OK = YES (all 35 Create paths absent at the freeze commit; no collisions)
MODIFY_TARGETS_VERIFIED = YES (exceptions: conftest anchor "~line 864" is stale — make_v3_receipt is at :771; stage-b-build-app.sh:4-19 leaves lines 20-23 in place so the replacement block duplicates codesign --verify and echo "$APP")
INTERFACE_MISMATCHES = 8 items:
  (1) EVIDENCE_DAG_PREDICATE_IDS test asserts 31 vs 29 defined (plan:366 vs 566-596)
  (2) Task 15 register_predicates registers 25/29 ids; P10 never implemented; P22/P23/P24 unregistered (plan:4164-4188)
  (3) EvidenceDagRun.authority/snapshot/anchor/seal/measure/results/package declared but not implemented (plan:3969-3971, 4113-4147)
  (4) File Structure declares fixtures evidence_repo / fake_signed_image_bytes / script_module / evidence_authority_values; only signed_image_builder exists (plan:194, 884 vs 975-1024)
  (5) Task 13 re-defines S8_PATH instead of importing Task 9 S8_PACKAGE_PATH (same value; plan:3623 vs 2762)
  (6) D4/docstring say P13 never scans the opaque CodeDirectory; implementation scans it (plan:224, 2306-2318)
  (7) Task 11/Task 12 "Consumes" import contracts they do not use (plan:3050-3053, 3275-3276)
  (8) Global rule "all fixtures live in tests/gate0/conftest.py" vs module-local fixtures in Tasks 4,6,8,9,10,11,13,15,17
PLACEHOLDERS = undefined names/types/functions:
  evidence_repo, fake_signed_image_bytes, script_module, evidence_authority_values (declared, undefined);
  evaluate_p10 (P10 has no implementation);
  EvidenceDagRun.authority/snapshot/anchor/seal/measure/results/package (declared, unimplemented)
  (no literal TBD/TODO/"implement later"/"similar to Task N" text in the plan body)
IMPOSSIBLE_COMMIT_BOUNDARIES = 2 items:
  (1) Task 17 Step 6 adds only the adversarial test file while Step 3 mandates fixes committed in the owning task's modules (plan:4611-4636)
  (2) Task 16 Step 6 adds tests/gate0/unit/test_stage_b_build_script.py, which the task only conditionally edits and which does not in fact fail (it does not pin APP=/BUILD_ROOT=); the add is a no-op and conflicts with "Leave unchanged ... every existing test file" (plan:4440-4452)
TASKS_NOT_INDEPENDENTLY_REVIEWABLE = Task 14 (registry coverage requires Task 15's register_predicates; P10/P22/P23/P24 unregistered), Task 17 (cross-cutting suite; Step 3 fixes cross its Step 6 commit boundary)
MATERIAL_BLOCKERS = 9 items:
  B1. git mktree rejects any path containing "/" (verified in the local git 2.55 binary: "path %s contains slash" inside builtin/mktree.c); GitObjectStore.create_tree passes literal nested paths, so Tasks 4, 6, 8, 9, 13, 17 cannot create their anchor/seal/package trees.
  B2. Task 1: registry has 29 predicate ids, test asserts 31 -> GREEN unreachable.
  B3. Task 3: fixture overwrites CodeDirectory teamOffset (identifier written at :48) and patches nSpecialSlots at the wrong offset (+28 instead of +24) -> 2 tests cannot pass.
  B4. Task 4: P2 ordinal recomputation disagrees with derive_authority (ordinal 1 vs 2) -> test cannot pass.
  B5. Task 6 / Task 11 / Task 17: recorded sha256 digests are compared with git blob ids -> immutability, Mode-A resolution and laundering tests cannot pass.
  B6. Task 7: build_projection emits no -4/-6 members, so test_unbound_slot_state_cannot_reference_a_preimage raises StopIteration.
  B7. Task 9: extract_s8_bytes(PAYLOAD) == PAYLOAD (so "s8 != payload" fails), evaluate_p8 lets ValueError escape, and payload_to_s8_reference(PAYLOAD) != s8 (http->https + whitespace collapse).
  B8. Task 13: hash_blob (no -w) leaves blobs unwritten, evaluate_p21 treats any name-status diff as non-additive, and added_paths includes S8_PATH -> all 4 tests cannot pass.
  B9. Task 16: the test shim intercepts PATH but the script invokes /usr/bin/codesign absolutely -> the test executes a real codesign (prohibited) and cannot reach exit 0; Task 14's registry/coverage tests are also unmeetable (25/29 registered, P22 unguarded).
EFFECTIVE_MODEL = NOT_OBSERVED (no runtime model/reasoning metadata exposed to this lane; contract declared as deepseek-flash / high)
```

---

## 11. Smallest sufficient remediation (for the parent, not performed here)

1. Replace `create_tree` with a recursive tree builder (or `git read-tree`/`update-index`-based
   plumbing) that handles nested paths; add a Task 2 test that creates `a/b.txt`.
2. Fix the Task 1 predicate-count assertion to 29; register `evaluate_p24` and add real `P10`
   (Mach-O entitlement-key closure) / `P22` / `P23` registrations, or narrow Task 14's coverage claim.
3. Align the hash domains (compare content sha256 to content sha256, or blob id to blob id) in
   `evaluate_p18b`, `_preimage_exists` and their tests.
4. Fix Task 3's CodeDirectory layout (`ident_offset = 52`, `team_offset` field written at 48) and the
   nSpecialSlots patch offset (+24).
5. Fix Task 4's ordinal semantics so `derive_authority` and `evaluate_p2` agree; fix Task 7's
   projection to emit −4/−6 members; fix Task 9's payload/extraction/transform fixtures; fix Task 13's
   `write_blob`, additive-diff predicate and `added_paths` expectation.
6. Task 16: make the script resolve `codesign` through `PATH` (or point the shim at the invoked path)
   so no real signing binary can run; correct Step 5/6 (the existing test does not fail).
7. Re-derive all regression counts (final should be 1136 under the current task layout) and refresh
   the File Structure fixture list and the conftest anchor line.
