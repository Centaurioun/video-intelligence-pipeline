# C6 independence
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=3

Lane: fresh independent adversarial falsification (READ-ONLY on the real worktree).
Claim under test: *the independent verifier does not depend on producer-side
ranking/evaluation/orchestration computation, and the independence oracle is materially
strong enough to detect that dependency.*

Disposition in one line: the **substantive** half of the claim holds (strong evidence
below), but the **oracle-efficacy** half does not — five mutations of a `/tmp` copy of
`src/gate1/verify.py` make `verify_run` genuinely call producer code while
`tests/gate1/unit/test_verifier_independence.py` reports **68 passed**. All confirmed
defects are oracle/poison-coverage defects, not producer coupling in the current
`verify.py`.

Method: the whole worktree was copied to `/tmp/c6/rootj`; every mutation was applied to
`/tmp/c6/rootj/src/gate1/verify.py` only; the real worktree was never written.
Driver: `/tmp/c6/mutate_and_run.py`; per-mutation oracle results:
`/tmp/c6/evidence/all_mutations.txt`. Baseline: pristine copy → `68 passed`.
No network, no providers, no model calls, no mutating git command.

## EVASION_ATTEMPTS
| mutation | AST oracle | bytecode oracle | runtime poison | verdict |
| M1_direct_import_and_call_rank (`from . import ranking`, `from . import synthetic`, calls `rank`+`produce_synthetic_arms` in `verify_run`) | DETECTED | DETECTED | DETECTED (fails at `produce_synthetic_arms`) | DETECTED |
| M1c_direct_rank_only (module-level `from .ranking import RankingInput`, calls `ranking.rank` in `verify_run`) | DETECTED | DETECTED | DETECTED (`AssertionError: producer entry point rank must not be called during verification`) | DETECTED |
| M1b_naive_folded_literal (`importlib.import_module('gate1.' + 'ranking')`) | pass | DETECTED (`literal 'gate1.ranking'`) | n/a (no entry-point call) | DETECTED |
| M2_runtime_assembled_entry_point_rank (`importlib.import_module(_C6_PKG + '.' + _C6_RANK)` + `getattr(mod,'ra'+'nk')`, call) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M3_runtime_assembled_recompute_outcome (lazy assembled `gate1.evaluation` + `recompute_outcome`, result is load-bearing) | pass | pass | **pass** | **EVADED (all layers)** |
| M4_holder_module_warm_cache_rank (lazy `gate1._c6_bridge` holding `rank_impl = ranking.rank`, cached, called) | pass | pass | **pass** | **EVADED (all layers)** |
| M5_globals_mutation_at_import (`globals()['rank'+'_alias'] = import_module(...).rank` at import time) | pass | pass | pass (nothing called) | DETECTED by fresh-import + binds |
| M6_eval_runtime_assembly (`eval("__import__(_C6_PKG + '.' + _C6_RANK, ...)")`, call) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M7_import_time_decorator (`@_m7_decorator` importing the producer at import time) | pass | pass | pass (nothing called) | DETECTED by fresh-import |
| M8_sys_modules_alias_lazy (`sys.modules['gate1.alias'] = import_module(...)`, call via alias) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M9_functools_partial_lazy (`functools.partial(getattr(mod,'ra'+'nk'))`) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M10_hasattr_probe_lazy (`hasattr(mod,'ra'+'nk')` type probe, then call) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M11_non_gate1_holder_module (`experiments/_c6_holder.py` binds `rank_impl`/`evaluate_impl`; lazily imported + cached) | pass | pass | **pass** | **EVADED (all layers)** |
| M12_rarely_taken_branch_literal_import (`if os.environ.get(...): from .ranking import rank`) | DETECTED | DETECTED | not exercised (branch never taken) | DETECTED statically |
| M13_dunder_import_runtime_assembled (`__import__(_C6_PKG + '.' + _C6_RANK, fromlist=[...])` + `getattr`) | pass | pass | DETECTED | EVADED static, caught at runtime |
| M14_verify_local_dict_cache (`_M14_CACHE['fn'] = getattr(mod,'ra'+'nk')` on first call, reused) | pass | pass | **pass** | **EVADED (all layers)** |
| M15_plugin_registry_lookup (string-key registry populated on first call, reused) | pass | pass | **pass** | **EVADED (all layers)** |

Notes that matter for the table:

* **Naive string assembly does not work** against this oracle: CPython 3.14 constant-folds
  `'gate1.' + 'ranking'` into a single `co_consts` literal, and the bytecode layer matches
  it (M1b). The evasions therefore use genuinely runtime-assembled names (`_C6_PKG + '.' +
  _C6_RANK`, `".".join(...)`, lazy `importlib`).
* **Cold vs warm start** (`/tmp/c6/evidence/cold_start.txt`): with an externally built seal
  and a never-before-called verifier, M4/M11/M14/M15 are caught
  (`AssertionError: producer entry point rank must not be called`) but **M3 still evades
  cold**. So D1's evasions are enabled by the fixture warming the verifier before the
  poison; D2's evasion needs no warm-up at all.
* Every EVADED row was corroborated by call-recording with the oracle's own
  `producer_entry_points_poisoned` context (`/tmp/c6/evidence/evasion_*.json`): the poison
  is live on `gate1.ranking.rank`, the producer function executes exactly once during the
  poisoned replay, and `report`, `artifact_bytes`, and `manifest` are all equal.

## RUNTIME_POISON_TEETH
**YES — the poison has real teeth for a direct entry-point call**, and no teeth for an
indirectly held reference or a non-entry-point producer function.

* M1c mutates a `/tmp` copy so that `verify_run` calls `gate1.ranking.rank` directly.
  Result: `test_verification_succeeds_and_recomputes_identically_with_producers_poisoned`
  FAILS at `tests/gate1/unit/test_verifier_independence.py:262` with
  `AssertionError: producer entry point rank must not be called during verification`
  (`/tmp/c6/evidence/teeth_M1c.txt`). A direct producer call therefore **cannot** pass the
  principal runtime oracle. The poison test is not vacuous.
* M1 (direct call of `produce_synthetic_arms`) also fails the same test
  (`/tmp/c6/evidence/teeth_M1.txt`), so the `gate1.control` alias is genuinely covered.
* Teeth end at attribute identity: see D1/D2. The poison is also restored correctly
  (verified in `/tmp/c6/evidence/poison_gaps.json`: `gate1.ranking.rank restored = true`,
  `gate1.control.rank restored = true`).

## FALSE_POSITIVE_ANALYSIS
The bytecode layer matches `FORBIDDEN_CODE_NAMES` against `co_names` exactly, and a
module/class-level name binding lives in `co_names`. Verifier-owned code can therefore be
refused even with no producer relationship (`/tmp/c6/evidence/false_positives.json`).

Confirmed false positives (oracle flags legitimate verifier-owned code):
1. FP1 — module-level global named `evaluation` read inside a function → `code name 'evaluation'`.
2. FP2 — attribute access `payload.ranking` on a verifier-owned object → `code name 'ranking'`.
3. FP3 — verifier-owned function literally named `evaluate` → `code name 'evaluate'`.
4. FP4 — verifier-owned function literally named `rank` → `code name 'rank'`.
5. FP5 — module-level global named `control` → `code name 'control'`.
6. FP6 — module-level global named `synthetic` → `code name 'synthetic'`.
7. FP7 — non-docstring string literal `'gate1.ranking'` → `literal 'gate1.ranking'`.
8. Same category as FP1/FP5/FP6: a module-level `for ranking in ...` loop target → `code name 'ranking'`.

Which are documented/pinned:
* FP3/FP4 (producer **function** names) are explicitly pinned as a deliberate
  over-approximation by `test_code_object_detector_is_conservative_about_producer_function_names`
  (`test_verifier_independence.py:544-556`). Cost is a review event; not a defect.
* FP7 is documented in `producer_references_in_code_graph`'s docstring
  (`test_verifier_independence.py:219-241`) — deliberate.
* FP1/FP2/FP5/FP6/CTRL8 (producer **module basenames** used as verifier-owned globals or
  attributes) are **not** pinned by any dedicated test. The oracle docstring only claims
  that near-miss vocabulary (`_recompute_ranking`, `synthetic_v1_registry`,
  `evaluation_envelope.json`) is tolerated; it does not state that an exact-basename global
  or attribute is refused. Latent, fail-closed brittleness → MINOR (D3).

Not false positives (checked, clean):
* Comments naming the producer: comments never reach bytecode → no finding.
* Function/module docstrings naming the producer: explicitly exempt → no finding.
* **Local** variables named `evaluation`/`ranking` (`co_varnames`, not `co_names`) → no finding.
* Near-miss module paths (`gate1.evaluation_helpers`) and bare `'evaluation'` literals → no finding.
* The AST layer does not fire on any of FP1–FP7 and does not fire on `from .evaluation_helpers
  import evaluate`.

## INDEPENDENT_SUBSTANTIVE_CHECK
Both checks pass: the pristine verifier is genuinely independent of producer computation,
by means other than the oracle.

5(a) Maximal in-process poison (`/tmp/c6/probe_independence_a.py`,
`/tmp/c6/evidence/independence_a.txt`): built a genuine sealed root with
`gate1.control.run_synthetic(spec(), /tmp/c6/evidence/sealed-run)`, recorded reference
digests, then replaced **every** live binding of all four producer entry points in **every**
loaded module — a strictly wider scan than the oracle's gate1-only scan — with a raising
poison. All 7 bindings were patched (`gate1.ranking.rank`, `gate1.control.rank`,
`gate1.evaluation.evaluate`, `gate1.control.evaluate`, `gate1.synthetic.produce_synthetic_arms`,
`gate1.control.produce_synthetic_arms`, `gate1.control.run_synthetic`) and all 5 liveness
probes raised. `gate1.verify.verify_run(root)` then returned **byte-identical**
`report` (sha256 equal), identical `artifact_bytes` for all 14 artifacts, and identical
`manifest` (sha256 `f9db27394271bc0a0a1bc968c70202e1c2d37e605f9a38a78fbac6759b507c7d`).

5(b) Fresh interpreter with the producers **unimportable** (`/tmp/c6/probe_independence_b.py`,
`/tmp/c6/evidence/independence_b.txt`): a `sys.meta_path` blocker raises `ImportError` for
`gate1.ranking`, `gate1.evaluation`, `gate1.synthetic`, `gate1.control` and their submodules
(all four confirmed blocked) before `gate1.verify` is imported. `gate1.verify.verify_run`
on the same sealed root succeeded, `sys.modules` contained **zero** producer modules, and
the recomputed `report`, 14 `artifact_bytes`, and `manifest` were identical to 5(a)'s
reference. So `gate1.verify` demonstrably needs no producer module, function, or bytecode.

## FALSIFIED_HYPOTHESES
1. "The bytecode oracle misses runtime-assembled module names." **Confirmed** (M2/M3/M4/M6/M8/M9/M10/M11/M13/M14/M15 pass `test_verify_code_object_graph_references_no_producer_entry_point`).
2. "Naive `importlib.import_module('gate1.' + 'ranking')` evades the bytecode oracle." **Refuted** — CPython 3.14 folds the concatenation to the literal `'gate1.ranking'`, which is caught (M1b). The oracle has real teeth against careless forms.
3. "A late import inside a rarely-taken branch is missed." **Refuted** — `ast.walk` + nested code objects catch it even though the branch never executes (M12).
4. "A module-level `globals()` mutation hides a producer binding." **Refuted** — caught by the fresh-import oracle and by `test_verifier_module_binds_no_producer_object` (M5).
5. "An import-time decorator hides the producer import from the fresh-interpreter oracle." **Refuted** (M7).
6. "A docstring/comment mentioning a producer module is a false positive." **Refuted** — docstrings are exempt and comments never reach bytecode.
7. "`test_verifier_module_binds_no_producer_object` closes the module-namespace hole." **Refuted** — it is a shallow `id()` scan of top-level values; a producer function inside a verifier-owned dict (`_M14_CACHE['fn']`) or holding module is invisible (M14/M4).
8. "The fresh-interpreter oracle closes any transitive chain." **Refuted for lazy chains** — it only inspects `sys.modules` after `import gate1.verify`; a producer import performed inside `verify_run` is never seen (M3/M11/M14/M15).
9. "The runtime poison covers every way the verifier can reach producer code." **Refuted** — see D1/D2.
10. "`gate1.verify` is demonstrably independent." **Confirmed by non-oracle means** (5a/5b) — no defect found in the verifier itself.

## CONFIRMED_DEFECTS
### C6-D1 | SEVERITY=IMPORTANT | FILE=tests/gate1/unit/test_verifier_independence.py:570
- **INVARIANT_AT_RISK**: "`gate1.verify` never depends on producer computation" as enforced by
  the runtime poison layer. A verifier that holds a producer entry-point *reference* (not the
  module attribute) — a warm cache, holder module, registry, or `functools.partial` — defeats
  the AST oracle, the bytecode oracle, the fresh-interpreter oracle, the shallow binds oracle
  and the poison simultaneously, and the whole oracle file passes 68/68.
- **REPRODUCTION**:
  `python3 /tmp/c6/mutate_and_run.py M14_verify_local_dict_cache`
  (mutation applied to `/tmp/c6/rootj/src/gate1/verify.py`; full-oracle evidence in
  `/tmp/c6/evidence/all_mutations.txt` and `/tmp/c6/evidence/full_evasion_runs.txt`).
  Skeleton of the mutation (inserted at the end of `verify_run`):
  ```python
  import importlib as _m14_importlib
  _M14_CACHE = {}
  # ... inside verify_run, just before the final return:
  _m14_mod = _m14_importlib.import_module(_C6_PKG + '.' + _C6_RANK)   # "gate1.ranking"
  if not _M14_CACHE:
      _M14_CACHE['fn'] = getattr(_m14_mod, 'ra' + 'nk')               # producer entry point
  if _M14_CACHE['fn'](_m14_arm).arm_id != 'arm-a':
      _fail('RECOMPUTATION_MISMATCH', 'cached producer ranking unavailable')
  ```
  Equivalent evasions: `M4_holder_module_warm_cache_rank` (producer held by
  `gate1._c6_bridge.rank_impl`), `M11_non_gate1_holder_module` (held by
  `experiments/_c6_holder.py`, a module the poison never scans), `M15_plugin_registry_lookup`
  (string-key registry).
- **OBSERVED**: with the mutation applied, the full oracle is `68 passed`
  (`rc=0`; `/tmp/c6/evidence/full_evasion_runs.txt`). Call-recording with the oracle's own
  `producer_entry_points_poisoned` context shows the poison live on `gate1.ranking.rank`
  yet `producer_calls_during_poisoned_replay = ["gate1.ranking.rank"]`, with
  `report_equal = artifact_bytes_equal = manifest_equal = true`
  (`/tmp/c6/evidence/evasion_M14_verify_local_dict_cache.json`, `..._M4_...`, `..._M11_...`,
  `..._M15_...`).
- **EXPECTED**: any `verify_run` invocation that executes `gate1.ranking.rank` must fail the
  independence oracle, or the poison must be shown to be structurally unable to miss it.
- **ROOT CAUSE (measured, `/tmp/c6/evidence/cold_start.txt`)**: the evasion depends on the
  fixture warming the verifier first. `sealed_run_root` builds the root with
  `gate1.control.run_synthetic` (`test_verifier_independence.py:321-326`), and
  `run_synthetic` itself calls `verify_run` (`src/gate1/control.py:309`) — so a memoizing
  verifier captures the *original* function object before the poison is applied at
  `test_verifier_independence.py:573`. With an externally built seal and a cold verifier,
  the same mutations are correctly detected. The oracle as written cannot distinguish the two.
- **SUGGESTED_BOUNDED_FIX**: make the poison fixture cold-start. Build the sealed root in a
  subprocess (a small `python -c` builder using `gate1.control.run_synthetic`), then, in the
  test process and *before any* `verify_run` call, `importlib.reload(gate1.verify)` (or import
  it fresh) and apply the poison first. A cold-start assertion is cheap and closes the whole
  class: no verifier-side memo can exist at poison time.

### C6-D2 | SEVERITY=IMPORTANT | FILE=tests/gate1/unit/test_verifier_independence.py:52
- **INVARIANT_AT_RISK**: the oracle's producer surface is defined as exactly four
  `(module, attribute)` pairs (`PRODUCER_ENTRY_POINTS`, lines 52-57). Producer *computation*
  reachable under any other name in those same modules is never poisoned and never named by
  either static layer — including `gate1.evaluation.recompute_outcome` (the producer's own
  validity/outcome decision function), `gate1.ranking.ranking_identity`,
  `gate1.ranking.SealedRankingArtifact`, and `gate1.control._build_payloads` (producer
  orchestration). A verifier can therefore delegate its entire outcome recomputation to
  producer evaluation logic and pass the oracle **even from a cold start**.
- **REPRODUCTION**: `python3 /tmp/c6/mutate_and_run.py M3_runtime_assembled_recompute_outcome`
  (full-oracle evidence in `/tmp/c6/evidence/all_mutations.txt`). Mutation, inserted at the
  end of `verify_run`:
  ```python
  import importlib as _m3_importlib
  _m3_mod = _m3_importlib.import_module(_C6_PKG + '.' + _C6_EVAL)   # "gate1.evaluation"
  _m3_rules = getattr(_m3_mod, 'Metric' + 'Rules')(...)
  _m3_fn = getattr(_m3_mod, 'recompute_' + 'outcome')
  _m3_report = _m3_fn(result.get('execution_status'), validity, _m3_rules, {...}, ...)
  if _m3_report.outcome != outcome:      # load-bearing: producer decision gates verification
      _fail('RECOMPUTATION_MISMATCH', 'producer evaluation disagrees')
  ```
- **OBSERVED**: full oracle `68 passed` (`rc=0`). Cold-start probe (external seal, verifier
  never called before the poison): `{"cold_verify": "SUCCEEDED (evaded)"}`
  (`/tmp/c6/evidence/cold_start.txt`). Poison-coverage probe
  (`/tmp/c6/evidence/poison_gaps.json`) shows the identity scan patches only 7 bindings
  (`gate1.ranking.rank`, `gate1.control.{rank,evaluate,produce_synthetic_arms,run_synthetic}`,
  `gate1.evaluation.evaluate`, `gate1.synthetic.produce_synthetic_arms`), while
  `gate1.evaluation.recompute_outcome`, `gate1.ranking.ranking_identity`,
  `gate1.control.rank_impl` (same object, different attribute name),
  `gate1.synthetic.evaluate_impl` (same object, different attribute name) and any reference
  held by a non-`gate1` module (`c6_outside_holder.any_name_at_all`) are all
  `"callable under poison"`. `_gate1_modules()` (lines 255-257) only scans names equal to
  or starting with `gate1`.
- **EXPECTED**: any verifier dependency on producer ranking/evaluation/orchestration
  computation is detected, not only the four entry-point attribute names.
- **SUGGESTED_BOUNDED_FIX**: add one cold, import-level layer that is name-based rather than
  attribute-based: run `gate1.verify.verify_run` in a fresh interpreter whose `sys.meta_path`
  raises `ImportError` for `gate1.ranking`, `gate1.evaluation`, `gate1.synthetic`,
  `gate1.control` and their submodules (exactly `/tmp/c6/probe_independence_b.py`, which
  already passes on the pristine verifier). That layer is immune to naming, aliasing and
  memoization. As a smaller step, widen `producer_entry_points_poisoned` to poison every
  attribute of the four producer modules whose value is a function or class *defined in that
  module*, and add a self-test that a renamed binding
  (`gate1.control.rank_impl = ranking.rank`) is intercepted.

### C6-D3 | SEVERITY=MINOR | FILE=tests/gate1/unit/test_verifier_independence.py:60
- **INVARIANT_AT_RISK**: `FORBIDDEN_CODE_NAMES = PRODUCER_MODULE_BASENAMES |
  PRODUCER_FUNCTION_NAMES` is matched against every `co_names` entry, so verifier-owned
  module-level globals, class attributes and function names that merely *spell* a producer
  module basename (or a producer function name) are refused. The oracle fails closed, so this
  is brittleness/friction, not a missed dependency.
- **REPRODUCTION**: `python3 /tmp/c6/probe_false_positives.py`
  (`/tmp/c6/evidence/false_positives.json`). Case FP1
  (`evaluation = 1` at module level) → `"<module>: code name 'evaluation'"`; FP2
  (`return payload.ranking`) → `"_use: code name 'ranking'"`; FP5 (`control = 0`) and FP6
  (`synthetic = 0`) likewise; FP3/FP4 (`def evaluate` / `def rank`) likewise; FP7
  (`VALUE = 'gate1.ranking'`) → `literal 'gate1.ranking'`.
- **OBSERVED**: 8 legitimate-source cases flagged; 3 (FP3, FP4, FP7) are documented/pinned as
  deliberate (`test_verifier_independence.py:544-556` and the docstring at lines 219-241),
  5 are unpinned (FP1, FP2, FP5, FP6, and a module-level `for ranking in ...` target).
  Locals are safe (CTRL3/CTRL7), docstrings and comments are safe (CTRL1/CTRL2), near-miss
  names are safe (CTRL4/CTRL5/CTRL6).
- **EXPECTED**: the over-approximation is explicitly enumerated and pinned for *module
  basenames* as well as for function names, so a future verifier author gets a review event
  and a documented reason rather than an unexplained red test.
- **SUGGESTED_BOUNDED_FIX**: extend the existing conservatism test to cover a module-level
  global, an attribute access, and a module-level loop target per basename
  (`rank`/`evaluate`/`ranking`/`evaluation`/`synthetic`/`control`), and state in the module
  docstring that exact-basename globals/attributes are refused by design.

## EVIDENCE
All artifacts are in `/tmp` (ephemeral, outside the repo); the real worktree was not written
except this memo. Commands are reproducible from a fresh copy of the base SHA.

| artifact | what it proves |
| `/tmp/c6/mutate_and_run.py` | driver: applies each mutation to `/tmp/c6/rootj/src/gate1/verify.py`, clears `__pycache__`, runs the full oracle, restores |
| `/tmp/c6/evidence/all_mutations.txt` | consolidated 17-mutation × 7-oracle-layer result table (M1, M1b, M1c, M2–M15) |
| `/tmp/c6/evidence/full_evasion_runs.txt` | M3/M4/M11 full-oracle `68 passed` runs |
| `/tmp/c6/evidence/teeth_M1c.txt` | poison-teeth proof: direct `gate1.ranking.rank` call fails the poison test at line 262 |
| `/tmp/c6/evidence/teeth_M1.txt` | poison-teeth proof for `produce_synthetic_arms` / `gate1.control` alias |
| `/tmp/c6/evidence/evasion_*.json` | call-recording proof for M3, M4, M11, M14, M15: poison live, producer called once, report/artifact_bytes/manifest identical |
| `/tmp/c6/evidence/cold_start.txt` | cold-start isolation: M3 evades cold; M4/M11/M14/M15 are caught cold (fixture warm-up is the enabling condition) |
| `/tmp/c6/evidence/poison_gaps.json` | poison coverage map: 7 patched bindings; renamed bindings, non-entry-point producer functions, and non-`gate1` holders all callable under poison |
| `/tmp/c6/evidence/false_positives.json` | FP1–FP7 and CTRL1–CTRL8 detector outputs |
| `/tmp/c6/evidence/independence_a.txt` + `independence_reference.json` | item 5(a) maximal in-process poison → byte-identical report/14 artifact_bytes/manifest |
| `/tmp/c6/evidence/independence_b.txt` | item 5(b) producers unimportable in a fresh interpreter → identical; zero producer modules in `sys.modules` |
| `/tmp/c6/probe_independence_b.py` | the suggested cold import-level fix, already green on the pristine verifier |
| `/tmp/c6/evidence/sealed-run`, `/tmp/c6/evidence/cold-run` | genuine sealed run roots built by `gate1.control.run_synthetic` |

Reproduce end-to-end from a fresh copy:
```
rsync -a --exclude .git --exclude .venv-gate1 ./ /tmp/c6/rootj/
cd /tmp/c6 && python3 mutate_and_run.py            # all mutations + summary
python3 probe_runner.py M3_runtime_assembled_recompute_outcome \
    /tmp/c6/probe_evasion.py M3_runtime_assembled_recompute_outcome
cd /tmp/c6/rootj && PYTHONPATH=src:experiments <venv>/bin/python /tmp/c6/probe_independence_a.py
cd /tmp/c6/rootj && PYTHONPATH=src:experiments <venv>/bin/python /tmp/c6/probe_independence_b.py
```

Scope limits: `MUTATIONS` are synthetic verifier regressions, not evidence that any shipped
file is producer-coupled; the pristine verifier is clean (item 5a/5b). No test in the oracle
file was modified, no schema/contract behaviour was exercised, and no owner-level
adjudication is requested beyond the three bounded fixes.
