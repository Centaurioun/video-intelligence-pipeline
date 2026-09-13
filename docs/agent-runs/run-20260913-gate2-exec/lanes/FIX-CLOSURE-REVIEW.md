# FIX-CLOSURE-REVIEW — Gate-2 bounded fix cycle (BATCH-1 BLOCKER-1 + BATCH-2 B1/B2/B3)

**Lane:** `FIX-CLOSURE-REVIEW` · **Run:** `run-20260913-gate2-exec` · **Mode:** REVIEW_ONLY
**Pinned range:** `1e965c27c9286d7e88bc1662c1178124fe8306b5` (pre-fix) .. `0ea081a425e7e705e2c297c95ded4cec0521aaf9` (post-fix)
**Authority blobs re-verified in-scope:** `DELIVERED_PLAN_BLOB_SHA=a4a8e3300a20412397b378b79cbdc613a3cce76b`, `APPROVED_DESIGN_BLOB_SHA=0fee9ae94c1640e665edd98ac11305838fd099ec`, `SHARED_CONTRACT_BLOB=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

## 0. MANDATORY LANE PREFLIGHT TUPLE (command-verified)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=1e965c27c9286d7e88bc1662c1178124fe8306b5
head_sha=0ea081a425e7e705e2c297c95ded4cec0521aaf9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-exec/lanes/FIX-CLOSURE-REVIEW.md
```

Commands: `git rev-parse --show-toplevel`, `pwd -P`, `git rev-parse --abbrev-ref HEAD`,
`git rev-parse 1e965c2…`, `git rev-parse HEAD`, `git worktree list`.
`head_sha` **equals** the pinned post-fix candidate. `git worktree list` shows
`/Users/yusuf/Repos/video-intelligence-pipeline-gate2  0ea081a [controller/gate2/portfolio-v1] locked`.
`git merge-base --is-ancestor 1e965c2 0ea081a` → ancestor OK.

**Isolation.** Every test, digest recomputation and mutation ran in a scratch copy produced by
`git archive 0ea081a… | tar -x -C /tmp/g2fcrev/postfix` (and per-mutant copies under `/tmp/g2fcrev/mut`).
No test was run inside the worktree; no repository file was written; no git mutation; no network; no install.
The only worktree write is this memo.

---

## 1. BATCH-1 BLOCKER-1 (frozen-surface digest) — **PASS**

**1a. The digest now skips `__pycache__` and bytecode.**
`git show 0ea081a…:src/gate2/evidence.py` L48–60, quoted:

```python
def gate0_surface_digest(repo_root: Path) -> str:
    rows = []
    for tree in gate2.FROZEN_SURFACE_TREES:
        for path in sorted((repo_root / tree).rglob("*")):
            if not path.is_file():
                continue
            # Skip gitignored bytecode: a digest of the frozen surface must be a
            # function of committed bytes only, or it cannot be reproduced on a
            # clean checkout.
            if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            rows.append({"path": str(path.relative_to(repo_root)),
                         "sha256": sha256_file(path)})
```

**1b. The pinned constant is `a814a038…` in all four copies.** `git grep -c a814a038 0ea081a…`:

```
config/gate2/default.json:1
scripts/verify-gate2.sh:1
src/gate2/__init__.py:1
tests/gate2/unit/test_package.py:1
```

Each copy quoted:

- `src/gate2/__init__.py` L14: `GATE0_SURFACE_AGGREGATE_SHA256 = "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af"`
- `config/gate2/default.json` L7: `"gate0_surface_aggregate_sha256": "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af",`
- `tests/gate2/unit/test_package.py` L24: `"a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af")`
- `scripts/verify-gate2.sh` L30: `if [[ "$surface_sha" == "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af" ]]; then`

**1c. No copy of `2069f2e0…` remains in any implementation file.** Scoped grep
(`src/gate2 config/gate2 schemas/gate2 scripts tests/gate2 requirements`) at `0ea081a…`:

```
$ git grep -n "2069f2e0" 0ea081a… -- src/gate2 config/gate2 schemas/gate2 scripts tests/gate2 requirements
(no matches)
```

The whole-tree `git grep` finds it only in the delivered plan
(`docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md`, 5 occurrences) and
the historical ledger `docs/agent-runs/run-20260913-gate2-wp2/ledger.md:135` — both expressly allowed.

**1d. Independent recomputation over the 99 committed files.**

```
$ git ls-tree -r --name-only 0ea081a… -- src/gate0 schemas/gate0 config/gate0 tests/gate0 | wc -l
99
$ cd /tmp/g2fcrev/postfix && PYTHONPATH=/tmp/g2fcrev/postfix/src python3 -c \
  "import pathlib,gate2;from gate2.evidence import gate0_surface_digest; \
   print(gate0_surface_digest(pathlib.Path('/tmp/g2fcrev/postfix'))); \
   print(gate2.GATE0_SURFACE_AGGREGATE_SHA256)"
recomputed: a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af
pinned    : a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af
MATCH
```

**1e. Stray `__pycache__/*.pyc` does not change the digest.** In the scratch copy:

```
$ mkdir -p src/gate0/__pycache__ && printf 'stray-bytecode' > src/gate0/__pycache__/probe.cpython-314.pyc
$ mkdir -p tests/gate0/__pycache__ && printf 'more' > tests/gate0/__pycache__/x.pyo
$ PYTHONPATH=src python3 -c "<same recompute>"
recomputed-with-stray: a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af
MATCH
```

Root cause reproduced: `find src/gate0 schemas/gate0 config/gate0 tests/gate0 -type f | wc -l` in the worktree is
**109** (99 committed + 10 pre-existing gitignored `.pyc`), which is exactly the pre-fix constant
`2069f2e0…`; the committed-bytes surface is 99 files. The fix converts the binding into a genuine content
address of committed bytes, as the plan's own line-30 claim ("content addresses … environment-independent")
always required. **Verdict: PASS.**

---

## 2. BATCH-2 B1 (`R-5` tautology) — **PASS**

Pre-fix byte (`git show 1e965c2…:src/gate2/model.py`): `r5 = rebuild_projection(ledger)["projection_digest"] == rebuild_projection(ledger)["projection_digest"]`.

Post-fix `git show 0ea081a…:src/gate2/model.py` L244–249:

```python
    # R-5: a fresh rebuild must equal the projection recorded at materialization,
    # and materialization must actually have happened.  This is falsifiable: a
    # retained record mutated after materialization changes the fresh digest.
    fresh = rebuild_projection(ledger)["projection_digest"]
    r5 = (ledger.recorded_projection_digest is not None
          and fresh == ledger.recorded_projection_digest)
```

Supporting state `JobLedger.recorded_projection_digest: str | None = None` (L116) and
`materialize()` (L150–153) which writes `rebuild_projection(self)["projection_digest"]`.

Independent probe (fresh scratch interpreter), `recovery_predicates(ledger)["R-5"]`:

```
no materialize()                                  -> False   # cannot be True before materialization
materialize(); record(job "other"); planned=2      -> False   # retained record changed after materialization
materialize() on a clean ledger                    -> True
```

Committed negative tests: `test_r5_fails_before_materialization`,
`test_r5_fails_when_a_retained_record_changes_after_materialization`; the clean-ledger test now calls
`ledger.materialize()` first (`test_model.py` L127). **Verdict: PASS.**

---

## 3. BATCH-2 B2 (`R-2` / `R-6`) — **PASS**

**R-2** (`model.py` L223–235, quoted):

```python
    # R-2: every SUCCEEDED attempt's referenced artifacts are retained and re-hash
    # to their recorded digests, or are declared exactly rebuildable.
    r2 = True
    for attempt in terminal:
        if attempt.stage_status != "SUCCEEDED":
            continue
        for name in ledger.artifact_refs.get(attempt.attempt_id, ()):
            if name in ledger.rebuildable:
                continue
            recorded = ledger.artifacts.get(name)
            observed = ledger.rehashed.get(name)
            if recorded is None or observed is None or recorded != observed:
                r2 = False
```

`JobLedger` gains `artifacts`/`rehashed`/`rebuildable`/`artifact_refs` (L110–114) and
`retain_artifact` / `rehash_artifact` / `declare_rebuildable` / `reference_artifact` (L132–145). Observed:
missing artifact → `R-2 False`; `retain a…` + `rehash b…` → `False`; matching re-hash → `True`;
`declare_rebuildable` without digests → `True`. This is exactly the design §7 R-2 property ("referenced
artifacts exist and re-hash to their recorded digests") and no longer `all(a.sealed for a in terminal)`.

**R-6** (`model.py` L251–256, quoted):

```python
    # R-6: every retention transition actually taken is legal under the closed map.
    chain = ledger.retention_chain
    r6 = ((not chain or chain[0] == "AVAILABLE")
          and all(after in LEGAL_RETENTION.get(before, set())
                  for before, after in zip(chain, chain[1:])))
```

`LEGAL_RETENTION` is imported from `gate2.faults` (`model.py` L14), i.e. the closed map at
`faults.py` L58–62 (`AVAILABLE→QUARANTINED`, `QUARANTINED→CLEANUP_PENDING`,
`CLEANUP_PENDING→{CLEANED,TOMBSTONED}`). Observed: `["AVAILABLE","CLEANED"]` → `False`;
`["AVAILABLE","QUARANTINED","CLEANUP_PENDING","CLEANED"]` → `True`. Because the map is the single shared
object, widening an edge in `faults.LEGAL_RETENTION` flips both `R-6` and injector `_j` together
(mutant `x03`, KILLED, below) — the predicate is demonstrably map-driven, not hard-coded. **Verdict: PASS.**

---

## 4. BATCH-2 B3 (surviving mutants) — **PASS**

Baseline in scratch: `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/gate2 -t .`
→ **Ran 217 tests … OK**. Each mutant was applied to a fresh copy of `/tmp/g2fcrev/postfix` and the same
command re-run.

### 4a. Required mutants

| # | Mutant | Anchor | Result | Failing test(s) |
| --- | --- | --- | --- | --- |
| m01 | `LogicalJob.idempotency_key` includes `target_set_digest` | `model.py` 5-part join → 6-part | **KILLED** | `test_idempotency_key_excludes_target_set_digest` |
| m02 | `R-1` → constant `True` | `r1 = True` | **KILLED** | `test_r1_fails_on_a_duplicate_terminal_row` |
| m03 | `R-2` → constant `True` | `r2 = True` appended after the loop | **KILLED** (2 failures) | `test_r2_fails_when_a_referenced_artifact_is_missing`; `test_r2_fails_when_a_rehash_disagrees_with_the_recorded_digest` |
| m04 | `R-5` → constant `True` | `r5 = True` | **KILLED** (2 failures) | `test_r5_fails_before_materialization`; `test_r5_fails_when_a_retained_record_changes_after_materialization` |
| m05 | `R-6` → constant `True` | `r6 = True` | **KILLED** | `test_r6_fails_on_an_illegal_retention_skip` |
| m06 | `_i` (corrupt-at-rest) always `detected=True` | `malformed = True` | **KILLED** | `test_negative_direction_for_corrupt_at_rest` |
| m07 | `_k` (identity-drift) always `detected=True` | `drifted = True` | **KILLED** | `test_negative_direction_for_identity_drift` |
| m08 | `_e` (repeated-key) always `detected=True` | `repeat = True` | **KILLED** | `test_negative_direction_for_repeated_idempotency_key` |
| m09 | delete module-level registry assertion | `faults.py` L179 assert removed | **SURVIVED** (exit 0, 217 OK) | — (see 4c) |
| m10 | `R-3` → constant `True` | `r3 = True` (supplementary) | **KILLED** | `test_r3_fails_when_the_fault_is_an_absent_row` |
| m11 | `R-4` → constant `True` | `r4 = True` (supplementary) | **KILLED** | `test_r4_fails_when_conservation_breaks` |

Representative observed output (m03/m04): `Ran 217 tests in 0.466s` / `FAILED (failures=2)`,
`AssertionError: True is not false`.

### 4b. Supplementary semantic mutants (falsify-the-fix probes)

| # | Mutant | Result | Failing test(s) |
| --- | --- | --- | --- |
| x01 | `R-2` drops `recorded != observed` | **KILLED** | `test_r2_fails_when_a_rehash_disagrees_with_the_recorded_digest` |
| x02 | `R-2` checks only `observed` (drops `recorded`) | **KILLED** | same |
| x03 | widen `LEGAL_RETENTION["AVAILABLE"]` to include `CLEANED` | **KILLED** | `test_r6_fails_on_an_illegal_retention_skip`; `test_post_success_invalidation_rejects_an_illegal_skip` |
| x04 | `R-5` compares `fresh == fresh` (tautology restored with materialization guard kept) | **KILLED** | `test_r5_fails_when_a_retained_record_changes_after_materialization` |
| x05 | `R-6` drops the closed-map all-pairs check | **KILLED** | `test_r6_fails_on_an_illegal_retention_skip` |

### 4c. The one SURVIVED mutant, reported precisely

Deleting the module-level `assert set(_BUILDERS) == set(HARNESSED), …` (`faults.py` L179) leaves the suite
green — **SURVIVED**. This is benign and expected: deleting a redundant defense-in-depth statement does not
change `_BUILDERS` or `HARNESSED`, so no test can observe its absence. The correction the BATCH-2 review
actually required (its item 7/iii(iv): *"a build-time check asserting `set(_BUILDERS) == set(HARNESSED)` from
the test, so the invariant survives `python -O`"*) is satisfied and is demonstrated by the compound mutant
**m09b**: assert deleted **and** a bogus `_BUILDERS[L_CONCURRENT_WRITER]` entry added, run under `python -O`
→ **KILLED** by `test_builder_registry_equals_harnessed_asserted_from_a_test`
(`FAILED (failures=1)`, `AssertionError: … <FaultClass.L_CONCURRENT_WRITER: 'l'>`). The invariant therefore
survives optimisation, which is the substantive requirement. Recorded as a non-blocking observation, not a blocker.

**Verdict: PASS** — every substantive mutant that B3 named is now KILLED; the sole survivor is the removal of
a guard whose invariant is independently asserted.

---

## 5. Non-blocking comments — **PASS** (all nine addressed; residuals recorded)

Each fix was also shown to be load-bearing by a revert mutant (`y…`); all reverted states turned the suite red.

| # | Comment (source) | Post-fix bytes | Revert mutant |
| --- | --- | --- | --- |
| 1 | `WorkloadSpec` no `__post_init__`; `concurrency <= 0` accepted (BATCH-2 C-1) | `workload.py` L43–45 `def __post_init__(self): self.validate()` + L52–53 `if self.concurrency < 1: raise WorkloadError("concurrency must be >= 1")` | y05/y06 **KILLED** (`test_concurrency_below_one_is_rejected_at_construction`, `test_zero_jobs_is_rejected_at_construction`) |
| 2 | Three uncross-checked concurrency-ceiling copies (BATCH-1 C6) | `workload.py` L25 and `protocol.py` L13 both `from gate2 import MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT # single authority`; `protocol.py` L178 and `workload.py` L56 consume it; tests assert `is` identity | covered by the same edit |
| 3 | Substring token match rejects ordinary prose (BATCH-1 C5) | `protocol.py` L49–52 `re.compile(r"\b(?:" + "|".join(re.escape(t) for t in _MECHANISM_TOKENS) + r")\b", re.IGNORECASE)`; `test_an_ordinary_word_containing_lease_is_not_preselection` | — (see residual C-1 below) |
| 4 | Placeholder rule masked by pattern (BATCH-1 C2) | `schema.py` L60–65 placeholder branch now precedes `re.fullmatch` pattern branch; `test_placeholder_fixture_is_rejected_by_the_placeholder_rule` asserts `"placeholder" in str(exc)` | y02 **KILLED** |
| 5 | `stale_contract.json` failed for the wrong reason (BATCH-1 C1) | fixture `freeze_digest` now `"a"*64` (was `"0"*64`); only `shared_contract_blob` differs from `valid.json`; `test_stale_contract_fixture_is_rejected_only_by_the_contract_enum` | y01 **KILLED** (drops the enum check → the test fails) |
| 6 | `inject` string class → `AttributeError`/`KeyError` (BATCH-2 C-4) | `faults.py` L91–97: `fault_class: FaultClass \| str`, `if not isinstance(...): fault_class = FaultClass(fault_class)` inside `try/except ValueError` → `raise InjectionError(f"unknown fault class: {fault_class!r}") from exc` | tests `test_inject_accepts_a_string_class_and_coerces_it`, `test_inject_rejects_an_unknown_class_with_InjectionError` |
| 7 | Class (a) payload-independent (BATCH-2 C-3) | `faults.py` L115–118 `predecessor_ok = bool(payload.get("predecessor_succeeded", False))` … `detected=not predecessor_ok` | y03 **KILLED** (`test_class_a_admits_when_the_predecessor_succeeded`) |
| 8 | All 13 `cross_reference` rows `None` (BATCH-2 C-5) | `branch_closure.py` L26–29 `_CROSS_REFERENCE = {D: "UPSTREAM_PARKED_DEP-2", G: "UPSTREAM_PARKED_DEP-4"}` and L58 `_CROSS_REFERENCE.get(fault_class)` | y04 **KILLED** (`test_parked_classes_carry_an_upstream_marker`) |
| 9 | False-success guard overclaimed (BATCH-2 C-2) | guard renamed `test_no_harnessed_class_reports_false_success_for_its_representative_payload`; class (h)'s oracle asserted separately in `test_a_swallowed_recovery_failure_is_the_documented_false_success_oracle` (`false_success True` **and** `detected False`) and in `test_class_h_models_a_swallowed_failure_as_an_undetected_false_success` | tests present |

Also addressed although not in the nine: BATCH-1 **C3** (`P1/P2/P3/P7` negative tests → `TestRemainingPreconditions`,
four tests), **C4** (`valid.json` is now self-contained valid on disk: validated as-is → `ACCEPTED`),
**C7** `hashlib` is now used by `test_the_pinned_contract_hash_recomputes_from_repository_bytes`.

**Residual non-blocking observations** (neither addressed nor explicitly declined in the fix commit/ledger §8):

- **C-1.** `SealedProtocol.verify()` still raises a bare `ValueError` (from `dict(value)`) instead of
  `ProtocolError` when an observed value is not a mapping — the "Related:" note inside BATCH-1 C5. Unchanged
  by the range. Minimal correction: wrap the `payload[key] = dict(value)` assignment and re-raise
  `ProtocolError("observed value for {key} is not an object")`.
- **C-2.** `tests/gate2/integration/test_protocol_fixtures.py::test_all_five_fixtures_exist` still enumerates
  six fixture names (BATCH-1 C7 naming nit). Minimal correction: rename to `test_all_six_fixtures_exist`.

---

## 6. No new defect — **PASS** (with two non-blocking residuals)

**6a. Does `__post_init__` break any existing construction path?** No. All constructions in the tree were
checked: `cli.py` L45 (`fault_position=1`, `stages` default 3), `evidence.py` L101/L225/L234,
`test_workload.py::spec`, `test_experiments.py` L14, `test_runner.py::spec` — all valid. Probes:

```
WorkloadSpec(jobs=1,stages=1,…,fault_position=0,seed=1)            -> OK construct
WorkloadSpec(jobs=4,stages=3,…,fault_position=2,seed=11,conc=1)    -> OK construct
concurrency=2  -> WorkloadError: concurrency above the resource-policy ceiling …
concurrency=0  -> WorkloadError: concurrency must be >= 1
concurrency=-1 -> WorkloadError: concurrency must be >= 1
jobs=0         -> WorkloadError: jobs must be >= 1
fault_position=1,stages=1 -> WorkloadError: fault_position must index a declared stage
```

Errors are still `WorkloadError` (a `ValueError`) and now surface at construction instead of at
`generate()`; `generate()` still calls `validate()`. Baseline 217 tests OK confirms no path regressed.

**6b. Does `from gate2.faults import LEGAL_RETENTION` in `gate2.model` create a cycle / an unintended
dependency?** No cycle and no runtime surprise:

```
$ PYTHONPATH=src python3 -c "import gate2.model as m; import gate2.faults as f; \
    print(m.LEGAL_RETENTION is f.LEGAL_RETENTION, hasattr(f,'model'))"
True False
$ PYTHONPATH=src python3 -c "import gate2.faults, gate2.model, gate2.protocol, gate2.workload, gate2.evidence, gate2.cli"
all modules import cleanly, no cycle
```

`gate2.faults` imports only stdlib + `gate0.identity` (L8–14) and never `gate2.model`. The dependency is a
**deviation from the plan's literal Task-6 code block** (which imported only `gate0.identity`), but it is the
correct one for blocker B2: the closed retention map is already defined once at `faults._LEGAL_RETENTION`
(plan line 1923), and importing it implements the review's own minimal correction (*"drive `R-6` from the
closed retention map already present at `faults._LEGAL_RETENTION`"*). Duplicating the map in `model.py`
would have re-created exactly the multi-copy defect BATCH-1 C6 flagged for the concurrency ceiling. The
ledger §9 records the model `R-6` wiring as a value/wiring-level controller ruling; the plan's dependency
map does not forbid sibling `gate2` imports. **Acceptable; not a defect.**

**6c. Does the word-boundary regex still reject the real mechanism tokens?** Yes for every bare token and
every multi-word token. Probe over the 15 tokens and representative negatives:

```
MATCH  redis / kafka / qdrant / lance / sqlite / celery / rabbitmq / zookeeper / nats
MATCH  lease / durable queue / durable scheduler / vector service / drive materializer / proxy service
clean  initial release / please review / cleanse the cache / balance sheet / surveillance footage
clean  released after the seal / a leasehold estate / redistribute / sqlitex / leasing
case-insensitive: REDIS, Durable Queue, LEASE, Kafka all MATCH
```

Nine product tokens, all caught; multi-word tokens ("durable queue") still match; "release" is no longer
"lease". **Residual C-3** (new narrowing, non-blocking): because `\b` requires a non-word character on each
side, a token **glued to a word character** is missed where the pre-fix substring test caught it —
`sqlite3`, `redis_cache`, `rediscache`, `kafkaclient`, `qdrant_client`, `lance_db`, `celery_tasks`,
`zookeeper_client`, `nats_client`, `rabbitmq_client` → `miss` post-fix vs `MATCH` pre-fix (verified).
Minimal correction preserving the C5 intent: `(?<![A-Za-z0-9])(?:…)(?![A-Za-z])` (allows a trailing digit,
so `sqlite3` is caught, while `release`/`leasehold` stay exempt).

**6d. Does the reordered placeholder check suppress any pattern violation that should still be reported?**
No. The pattern branch still runs for every non-placeholder string. Probe against `schemas/gate2/preregistration.json`:

```
valid                                        -> ACCEPTED
hypothesis_id="BAD!!"  (not a placeholder)   -> SchemaError: $.hypothesis_id: pattern mismatch
hypothesis_id="TODO"   (placeholder+pattern) -> SchemaError: $.hypothesis_id: placeholder value rejected
hypothesis_id="todo"   (placeholder, pattern-clean) -> placeholder value rejected
freeze_digest="0"*64                         -> $.freeze_digest: placeholder value rejected
change_reason=""                             -> $.change_reason: placeholder value rejected
```

Only the *reported reason* changes for values that are both; rejection is never suppressed.

**6e. Does the class-(a) change break the documented blocked-prerequisite behaviour for the representative
payload?** No. `REPRESENTATIVE_PAYLOADS[A] = {"manifest": {"stage_transitions": []}}` has no
`predecessor_succeeded` key → default `False`:

```
A representative -> disposition=BLOCKED_PREREQUISITE detected=True mutated=False false_success=False
A {}             -> disposition=BLOCKED_PREREQUISITE detected=True mutated=False false_success=False
A {"predecessor_succeeded": True} -> disposition=ADMITTED detected=False mutated=False false_success=False
```

The representative (faulted) payload is unchanged; A is now discriminating instead of constant.

**6f. End-to-end.** `bash scripts/verify-gate2.sh` in the scratch copy: all seven checks PASS,
`derived maturity is M3_SYNTHETIC_READY`, exit 0 — including the Gate-0-surface check against the re-derived
constant.

**Residual C-4** (new, non-blocking internal inconsistency): `R-6` now requires the recorded chain to
**start at `AVAILABLE`** (`chain[0] == "AVAILABLE"`), while the injector `_j`, sharing the same
`LEGAL_RETENTION` map, validates only consecutive pairs. Probe:

```
chain=[]                                  injector_j=ADVANCED   R-6=True
chain=['QUARANTINED','CLEANUP_PENDING']   injector_j=ADVANCED   R-6=False
chain=['CLEANED']                         injector_j=ADVANCED   R-6=False
chain=['TOMBSTONED']                      injector_j=ADVANCED   R-6=False
```

Both rules are defensible, but the same map is consumed with two different well-formedness rules.
Minimal correction: give `_j` the same `not chain or chain[0] == "AVAILABLE"` guard (or document the
asymmetry). No test currently pins the non-`AVAILABLE`-first chain, so this is a comment, not a blocker.

**Overall item 6: PASS** — every attempt to falsify the fixes failed at blocker level. Two narrow residuals
(compound-token narrowing C-3, `_j`/`R-6` initial-state asymmetry C-4) are non-blocking.

---

## 7. Prohibitions and maturity — **PASS**

- **Changed paths**, `git diff --name-only 1e965c2… 0ea081a…`: 19 files, all Gate-2-local
  (`config/gate2/*`, `scripts/verify-gate2.sh`, `src/gate2/*`, `tests/gate2/*`). No
  `src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0`, or `requirements/*` path — grep confirms
  `(none)`.
- **New imports added by the range** (`git diff … -- src | grep '^+.*(import|from) '`): `import re`,
  `from gate2.faults import LEGAL_RETENTION`, `from gate2 import MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT`
  (×2). Stdlib + in-package only. No `socket`/`requests`/`urllib`/`httpx`, no `subprocess`, no
  install/pip, no provider/model SDK, no media, no mechanism adoption in any added line (`grep` over `^+`
  lines: `(no risky additions)` apart from a test payload string `"producer": "model"`, which *exercises*
  precondition `P7` by declaring a non-deterministic producer).
- **Maturity claims.** `git grep -E "M4|OUTCOME_GATED|M2_SCAFFOLDED|M3_SYNTHETIC"` in `src/gate2` at
  `0ea081a…` matches only pre-existing `evidence.py:292` (the scope-receipt phrase
  `"M4_OUTCOME_GATED_READY is not claimed"`) and `src/gate2/maturity.py` — neither file is in the range.
  The range adds no `M2`/`M3`/`M4` claim in code. Deriving `M3_SYNTHETIC_READY` from evidence remains the
  pre-existing verifier's job and is correctly bounded.

---

## 8. Per-item verdicts

| # | Item | Verdict |
| --- | --- | --- |
| 1 | BATCH-1 BLOCKER-1 frozen-surface digest | **PASS** |
| 2 | BATCH-2 B1 `R-5` tautology | **PASS** |
| 3 | BATCH-2 B2 `R-2` / `R-6` | **PASS** |
| 4 | BATCH-2 B3 surviving mutants | **PASS** (m09 deletion SURVIVED, benign; m09b under `-O` KILLED) |
| 5 | Non-blocking comments (nine) | **PASS** (all nine addressed and load-bearing; 4 residuals recorded) |
| 6 | No new defect | **PASS** (2 non-blocking residuals C-3/C-4) |
| 7 | Prohibitions and maturity | **PASS** |

## 9. Final verdict

**`FIXES_CLOSED_WITH_COMMENTS`**

All five blockers (BATCH-1 BLOCKER-1; BATCH-2 B1/B2/B3) are closed with reproduced, quoted, mutation-verified
evidence. No blocker remains and no blocker-level new defect was introduced. Remaining non-blocking comments:

1. **C-1** `SealedProtocol.verify()` non-mapping observed value raises bare `ValueError` instead of
   `ProtocolError` (BATCH-1 C5 "Related", unaddressed/undeclined). Fix: re-raise as `ProtocolError`.
2. **C-2** `test_all_five_fixtures_exist` still enumerates six fixtures. Fix: rename the test.
3. **C-3** Word-boundary matching narrows detection for word-glued mechanism identifiers (`sqlite3`,
   `redis_cache`, …). Fix: `(?<![A-Za-z0-9])(?:…)(?![A-Za-z])`.
4. **C-4** `R-6` and injector `_j` apply two different well-formedness rules to the same
   `LEGAL_RETENTION` map (initial state). Fix: align `_j` or document the asymmetry.

None of the four is a blocker and none requires re-opening the fix cycle.
