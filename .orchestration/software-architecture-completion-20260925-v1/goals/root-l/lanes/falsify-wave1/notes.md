# falsify-wave1 — independent adversarial falsification of the committed Wave-1 Gate-2 contract surface

- **Lane:** `lane-falsify-wave1`
- **Base SHA (verified):** `93a2379b2a3064d5b0a7233e67c83f3604c832a4` (`git rev-parse HEAD` at lane start)
- **Verdict:** `DEFECT_FOUND` — 7 confirmed defects (1 HIGH, 4 MEDIUM, 2 LOW), 17 schema↔validator
  divergences, 10 write-boundary escapes. Targets 2 and 6 held completely.
- **Confidence:** HIGH (every claim is an executed probe, run twice, byte-identical output)
- **Write mode honoured:** this lane wrote only inside its own lane directory and `/tmp/falsify-wave1/`.
  No product file, test, schema, doc, index or git state was touched. `PYTHONDONTWRITEBYTECODE=1` on
  every interpreter invocation.

## 1. How to re-run

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
LANE=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-wave1
for p in p1_not_observed p2_population p3_summary p4_sealing \
         p5_fields_schema p6_substrate p7_write_boundary p8_digest; do
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments .venv/bin/python "$LANE/$p.py"
done
```

Every probe is self-contained, prints a JSON result block, and exits 0. `harness.py` and
`jsonschema_min.py` are the two shared modules. `evidence/run1_*.txt` / `evidence/run2_*.txt` are the
captured outputs of the two verification runs; all 8 pairs are byte-identical (`diff -q` clean).

### Environment conditions that shaped the probes

1. **A concurrent sibling lane wrote into the attack surface while this lane ran.**
   `src/gate2/faults.py`, `src/gate2/recovery.py`, `schemas/gate2/fault_recovery.json` appeared and
   `tests/gate2/conftest.py` was modified (none of it by this lane). Consequence: the real
   `gate2.preregistration.resolve_execution_identity()` raised `the committed Gate-2 identity surface
   (src/gate2, schemas/gate2) must be clean` (probe `4b`, reported verbatim). Identity-binding probes
   therefore pin the **committed base tree**: `harness.resolve_at_base()` recomputes the D-L-12 identity
   from `93a2379b` with git plumbing and reproduces exactly the digest observed while the tree was still
   clean, `2767c2cedc7d1b8830d39891417d6c475d8b14688e33a944fb6b2ab696fe6064` (probes `4a`, `8f2`). This
   makes the whole lane reproducible regardless of sibling writers.
2. **`jsonschema` is not installed and installing it is forbidden.** The schema side of target 5 is
   evaluated by `jsonschema_min.py`, a hand-written draft-2020-12 subset evaluator (no `not`,
   `contains`, or external `$ref`). Every divergence is reported with **three** verdicts — schema,
   frozen validator, full sealing path — so no finding rests on my evaluator alone; in each case the
   hand-written validator's own accept/reject is shown next to it.
3. **One attack class is NOT_OBSERVED.** An in-repo symlink under an allowed prefix cannot be created
   inside this lane's write boundary. Probe `7-zv` records the status and reasoning; probe `7-zw`
   records the mechanism that makes it dangerous (absolute paths go through `Path.resolve()` and follow
   symlinks, relative paths are purely lexical). The `..` escapes that share the same root cause *are*
   fully executed.

## 2. Findings

### D4 (HIGH) — `_normalized_path` does not collapse `..` in relative paths: 10 write-boundary escapes

`src/gate2/rootc_observe.py:608-629` normalises an absolute path with `Path.resolve()` but returns a
relative path untouched apart from stripping `./`. `classify_write_path` then tests
`normalized.startswith("src/gate2/")`, so an allowed prefix followed by `../` walks straight out of the
authorized subtree. `reject_write_attempt` returns `None`.

| path | classified | expected |
|---|---|---|
| `schemas/gate2/../gate0/registry.json` | `ALLOWED` | `FORBIDDEN` |
| `src/gate2/../gate0/registry.json` | `ALLOWED` | `FORBIDDEN` |
| `src/gate2/../../docs/INDEX.md` | `ALLOWED` | `FORBIDDEN` |
| `tests/gate2/../../src/vip_fvs/x.py` | `ALLOWED` | `FORBIDDEN` |
| `src/gate2/../../scripts/verify.py` | `ALLOWED` | `FORBIDDEN` |
| `schemas/gate2/../vip_fvs/x.json` | `ALLOWED` | `FORBIDDEN` |
| `.orchestration/…/goals/root-l/../root-k/handoff.json` | `ALLOWED` | `FORBIDDEN` |
| `src/gate2/../gate2x/evil.py` | `ALLOWED` | `UNAUTHORIZED` |
| `config/gate2/../../../etc/passwd` | `ALLOWED` | `UNAUTHORIZED` |
| `src/gate2/%2e%2e/../gate0/x.py` | `ALLOWED` | `UNAUTHORIZED` |

The absolute form of every one of these is classified correctly, which isolates the cause to the
relative branch. The committed adversarial suite (`tests/gate2/adversarial/test_write_boundary.py`)
contains **no `..` case at all**, so this is a genuinely untested hole. Fix direction: resolve relative
paths lexically (e.g. `posixpath.normpath`) *before* the prefix test, and reject any path that still
contains a `..` segment or escapes the repository root.

### D1 (MEDIUM) — `MetricSummary` skips its statistic cross-check whenever any row is `NOT_OBSERVED`

`src/gate2/contracts.py:208-219`. The only consistency check is
`values = [row.value for row in raw_observations if availability is OBSERVED]; if len(values) == self.n:`
— so the check is skipped *exactly* when some rows are unavailable. Consequences, all executed:

- `n=2` with 1 `OBSERVED` + 1 `NOT_OBSERVED` and `min=max=mean=5.0` → **accepted** (a "distribution
  statistic" from a single observation, which is precisely the invariant the record documents).
- `n=3` with 2 `OBSERVED` and deliberately wrong statistics (`1.0/2.0/3.0`, or `mean=4.0`) → **accepted**.

The in-repo producer (`reconcile_attempts`) computes statistics correctly, so this is a record-level
validation hole; but `MetricSummary` is a frozen interchange record
(`AccountingSummary.metric_summaries`) and the Task-9 verifier is documented to import
`gate2.contracts` only, so a deserialised or hand-built summary can carry a fabricated distribution.

### D2 (MEDIUM) — `MetricObservation.value` is never type- or domain-checked

`src/gate2/contracts.py:160-175` only tests `value is not None`. `value="not-a-number"`,
`value=True`, `value=[1.0, 2.0]` and `value=float("nan")` are all accepted as an **OBSERVED**
measurement, while `schemas/gate2/measurement.json` requires `number|null`. Downstream:

- three boolean values → `reconcile_attempts` reports `mean = 0.6666666666666666`;
- one string value survives into `MetricAccounting.rows`;
- three string values raise a raw `TypeError: unsupported operand type(s) for +: 'int' and 'str'`
  out of `reconcile_attempts` instead of a contract error;
- two NaN values fail later with the misleading `summary statistics must match raw observations`.

### D3 (MEDIUM) — `NOT_OBSERVED` accepts a whitespace-only reason

`src/gate2/contracts.py:168` tests `not self.reason` instead of `not self.reason.strip()`. `reason="   "`
and `reason="\t\n "` are accepted, and `reconcile_attempts` then accepts a blank "reasoned omission" for
an `OMITTED` attempt's required `NOT_OBSERVED` cell. The two sibling records in the same file **do**
strip: `contracts.RootCObservation` (line 417) and `contracts.RecoveryAssessment` (line 489) both refuse
`"   "`. The inconsistency is the evidence that this is a slip, not a decision.

### D5 (MEDIUM) — six payload shapes the published schema rejects are sealed **and** verified `VALID`

`src/gate2/contracts.py:584-667` never enforces `$defs/id`'s pattern (`^[a-z0-9][a-z0-9_-]{0,127}$`), the
`schema_version` `const "1.0"`, or the `patternProperties` key patterns of `dimension_bounds`,
`resource_bounds` and `fixture_digests`. Each of these therefore seals and `verify_preregistration`
returns `VALID` with no failure reasons:

| mutation | schema | hand-written validator | seal → verify |
|---|---|---|---|
| `schema_version = "9.9"` | REJECT | ACCEPT | **VALID** |
| `preregistration_id = "Prereg Baseline 1"` | REJECT | ACCEPT | **VALID** |
| `metric_id = "QueryLatency"` (both id sites) | REJECT | ACCEPT | **VALID** |
| `dimension_bounds` key `"9rows"` | REJECT | ACCEPT | **VALID** |
| `resource_bounds` key `"max seconds"` | REJECT | ACCEPT | **VALID** |
| `fixture_digests` key `""` | REJECT | ACCEPT | **VALID** |

### D6 (LOW) — candidate/baseline pairing compares paired fields with Python `==`

`src/gate2/preregistration.py:261-263`. A candidate whose `threshold.value` is `100.0` pairs against a
baseline whose value is `100`, although the two sealed records have different canonical bytes and
different digests (`100 != 100.0` in canonical JSON). All 19 *value* drifts are refused, so the impact is
representational only; it is still an identity comparison that is not digest-bound.

### D7 (LOW) — `SealedPreregistration` construction is a bypass of the sealing path's checks

`src/gate2/contracts.py:292-297` validates with `contracts._validate_preregistration_payload`, which is
weaker than `preregistration._validate` used by `verify_preregistration` and `seal_preregistration`. A
record with `threshold.metric_id="no_such_metric"` constructs successfully and then verifies `INVALID`
(`threshold must bind one preregistered metric`). Same shape for `execution_commit="not-a-sha"` and an
`artifact_policy_refs` map missing a governed type (the two extra divergences below). Fail-closed at the
documented `verify_preregistration` entry point, but "sealed" and "verified" disagree.

## 3. Schema ↔ validator divergence summary (target 5)

17 divergences in three directions. **None of them is a case where the two new D-L-3/D-L-4 fields are
under-validated at runtime** — the direction there is the opposite (schema under-specified).

- **6 × validator weaker than schema** (silent under-validation, D5 above).
- **2 × frozen contract validator weaker than both schema and full path** (D7 above):
  `XX-13 execution_commit="not-a-sha"`, `XX-14 artifact_policy_refs` missing a governed type.
- **9 × schema under-specified (validator stricter)**. Five of these are on the two new fields:
  `CM-09` whitespace-only `mechanism_id`, `CM-10` whitespace-only `description`, `CM-11` duplicate
  `mechanism_id`, `CM-16` duplicate identical mechanism records, `BP-10` whitespace-only `reason`.
  The schema uses `{type: string, minLength: 1}` (which accepts `"   "`) and declares no
  `mechanism_id` uniqueness, so the JSON Schema does **not** encode decision D-L-3's rule; the
  hand-written validator does. The remaining four are pre-existing: `XX-08` `threshold.metric_id`
  binding, `XX-09` `dimension_bounds.maximum < minimum`, `XX-10` `fresh_process_requirements`
  coverage, `XX-16` identity-map `NOT_OBSERVED` blank reason.

## 4. Write-boundary escape table

Full table in `report.json → write_boundary_escapes` (10 entries) and in the D4 section above. The one
NOT_OBSERVED class (in-repo symlink under an allowed prefix) is recorded at probe `7-zv` with the
mechanism at `7-zw`.

## 5. Non-findings (attacks that failed, and why that is correct)

46 entries in `report.json → non_findings`. Highlights:

- **Closed vocabularies are closed.** `NOT_OBSERVED` cannot be constructed as an `EvidenceClass`,
  `Disposition` or `AttemptTerminalState`; `NOT_STARTED` is its own run-sentinel slot and cannot become
  an attempt terminal state; `measurement.parse` maps an `evidence_class` of `"NOT_OBSERVED"` to
  `MeasurementError`.
- **`NOT_OBSERVED` is never a value.** `value` 0 / 0.0 / `False` with `NOT_OBSERVED` are all refused, and
  an unavailable row cannot be an assertion or carry an evidence class. A genuine measured `0.0` is
  legal and stays distinguishable because availability, not value, carries the meaning.
- **Target 2 held completely (36/36).** Duplicate attempt ids, missing and extra attempts, metric cells
  for non-existent attempts, duplicate cells, unpreregistered metric ids, unit/derivation/digest/run
  drift, uncovered required metrics, unauthorized exclusions, cells outside the denominator,
  unregistered denominator tokens, unregistered metric exclusions and unregistered/duplicate run
  sentinels all fail closed — **in every ordering** (all 6 permutations of the extra-attempt population,
  both of the missing case). All 6 permutations of a valid population agree, so order is not a lever.
- **Exclusions are permissions, not deletions.** `allowed_exclusions` authorizes only the `EXCLUDED`
  terminal state (a listed but `COMPLETED` attempt is untouched) and an `EXCLUDED` attempt is removed
  from every denominator, so a metric cell for it is refused.
- **n=0 / n=1 statistics refused; n=2 all-observed statistics cross-checked both ways** (a fabricated
  mean of 99.0 is refused, and `None` is refused when the statistics are computable).
- **Target 6 held completely (16/16).** The bound revision `ba4e0f84…` is byte-present in
  `src/gate2/preregistration.py:36` and `schemas/gate2/preregistration.json:27`; the superseded
  `6ce41c7a…` survives only inside a `$comment`; superseded/third/uppercase/whitespace/empty/null
  values, `execution_commit == root_c_commit`, and `execution_commit`/`execution_digest` drift are all
  refused.
- **Sealing is immutable and digest-bound.** Every in-place mutation of the frozen payload raises
  (`MappingProxyType` / tuples); zeroed, swapped, truncated, uppercased, non-hex, empty and
  newline-suffixed digests are refused; the `object.__setattr__` bypass still fails verification.
  Key-order permutations give identical canonical bytes, so no "equal mapping, different bytes"
  ambiguity exists inside gate2. Amendment cannot rewrite the parent, cannot reuse its ids, and cannot
  change the substrate pin.
- **All 19 paired fields** flipped one at a time are refused, while the five legal intervention deltas
  pair successfully.
- **Other write-boundary attacks fail closed:** prefix siblings (`src/gate2x/…`), a directory entry
  without its slash, `indexer.py.bak` against an exact-file entry, case variants, URL-encoded-only
  traversal, Windows-style relative traversal, an absolute path outside the repository, the empty
  claim, and a mixed lawful+forbidden list.
- **Digest primitives are genuinely reused and stable** — identity-equal function objects, one digest
  over 200 in-process canonicalisations, and zero disagreement across four child processes under
  `PYTHONHASHSEED ∈ {0, 1, 42, random}`; non-finite values cannot enter a sealed digest. One raw
  `hashlib.sha256` call remains at `src/gate2/preregistration.py:92`; it is byte-identical to
  `digest_bytes`.

## 6. Tracked-tree / index state at lane finish

`git status --porcelain -uno` is **not** empty — it has **61 entries** (29 of them this lane's
artifacts) — and none of the mutation was produced by this lane. Two distinct external events happened
during the run:

1. **Before this lane started:** `state.json` and `survey/contract_decisions.json` were already
   modified (captured at the lane's first command).
2. **During the run:** a concurrent sibling lane created `src/gate2/faults.py`,
   `src/gate2/recovery.py`, `schemas/gate2/fault_recovery.json`,
   `tests/gate2/integration/test_fault_recovery.py`, `src/gate2/decision.py`,
   `schemas/gate2/decision.json`, `tests/gate2/unit/test_decision.py` and modified
   `tests/gate2/conftest.py`; then **another agent ran `git add`**, staging 29 of this lane's artifacts
   (`A ` entries) together with its own work.

```
A  .orchestration/…/lanes/falsify-def4/**            # 27 entries, sibling falsification lane
A  .orchestration/…/lanes/falsify-wave1/**           # 29 entries, THIS lane's artifacts, staged by another agent
M  .orchestration/…/goals/root-l/state.json          # pre-existing
M  .orchestration/…/goals/root-l/survey/contract_decisions.json   # pre-existing
A  .orchestration/…/goals/root-l/survey/adjudications.json
A  .orchestration/…/goals/root-l/survey/salvage_provenance.json
A  schemas/gate2/decision.json
A  src/gate2/decision.py
A  tests/gate2/unit/test_decision.py
?? schemas/gate2/fault_recovery.json  ?? src/gate2/faults.py  ?? src/gate2/recovery.py
?? .orchestration/…/lanes/falsify-wave1/report.json  ?? …/notes.md   # the 2 files written last
```

Verbatim captures: `git status --porcelain -uno` (61 lines) is preserved at
`/tmp/falsify-wave1/final_porcelain_uno.txt`, and the untracked-inclusive form (87 lines) at
`/tmp/falsify-wave1/final_porcelain_all.txt`.

This lane ran **no** `git add`, `git rm`, `git checkout`, `git stash`, `git reset`, `git commit`, or any
other index/worktree mutation, and wrote only inside its own lane directory and `/tmp/falsify-wave1/`.
`PYTHONDONTWRITEBYTECODE=1` was set on every interpreter invocation, so not even `__pycache__` was added
inside the attack surface. The staged index is a foreign action for the parent to adjudicate, not a
lane-write-boundary violation; it is also why the lane did not delete its two runtime scratch files
(`p5_fields_schema.out.json`, `p8_child.py`) after another agent had already staged them.

The concurrent writes are also the reason the real `resolve_execution_identity()` refused at probe `4b`
(mid-run `conftest.py` modification plus new `src/gate2` files), which is why every identity-dependent
probe pins the committed base tree instead.
