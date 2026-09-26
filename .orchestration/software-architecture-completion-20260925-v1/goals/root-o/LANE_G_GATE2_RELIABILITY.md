# LANE G — GATE-2 RELIABILITY / RECOVERY (cold falsification)

## LANE_ID

`LANE_G_GATE2_RELIABILITY` — Root O cold final software closer, lane G of the launcher's
independent coverage lanes (`ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` §9 Lane G).
Fresh context; the author of Roots I–N is not trusted. REVIEW-ONLY: no repair performed.

## SUBJECT_SHA

```
git rev-parse HEAD
458960a855800ff915a7ab26f7f511f6dcfbf557
git branch --show-current
execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer
git status --porcelain
?? .orchestration/software-architecture-completion-20260925-v1/goals/root-o/     # this lane's own evidence dir only
```

Frozen candidate `458960a855800ff915a7ab26f7f511f6dcfbf557` confirmed as subject.
`git log --oneline -1 458960a8` = `458960a8 test(root-n): align semantic identity fixture with selected coverage`.
`git merge-base --is-ancestor 458960a8 d9533a4f` → YES (candidate is an ancestor of the Root-N
normalized evidence head). `git diff --stat 458960a8 d9533a4f -- src tests scripts schemas config docs`
→ EMPTY, i.e. the candidate software tree is unchanged by the later evidence-only descendants.

## REFS/BLOBS VERIFIED

Every consumed blob was verified by `git show <ref>:<path> | git hash-object --stdin` before use.

| ref | path | expected blob | observed | ok |
|---|---|---|---|---|
| `ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9` | `docs/handoffs/.../prompts/ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | (launcher) | read in full | YES |
| `2527dfb9…` | `docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md` | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `bd82a8a878ff28771ff57f98ad617655869c1df7` | YES |
| `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | `.orchestration/.../goals/root-n/handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | YES |
| `d9533a4f…` | `.orchestration/.../goals/root-n/VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | YES |
| `d9533a4f…` | `.orchestration/.../goals/root-n/PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | `65c70ff2f0442359561d2eb38002b0fc56450739` | YES |
| `d9533a4f…` | `.orchestration/.../goals/root-n/REPAIR_EVIDENCE.json` | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | YES |

Worktree-staleness claim independently confirmed: `diff` of the worktree copies against the
`d9533a4f` blobs — `handoff.json`, `VERIFICATION_LEDGER.json`, `MERGE_CHECKPOINTS.json` DIFFER
(stale); `PROBLEMS.json` and `REPAIR_EVIDENCE.json` are byte-identical. **All Root-N reads below
therefore come from the `d9533a4f` blobs, never the worktree copies.**

Root-N normalized dispositions consumed: `terminal_state = ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`,
`blockers = []`, `verification_summary.gate2_suite = "231 passed, 0 failed"`,
`remaining_deferred_residuals.from_root_l = [U1/U3, U5, FL2R6B-S1, DELTA-L-4]`,
`from_root_m = ["M3-OPEN-3 …"]`, and the `non_claims` block (no archive-scale reliability claim,
`verification_is_not_certification = true`). Root-N did **not** close U1/U3/U5; it routed them to Root O.

## COMMANDS

All Python runs use the sanctioned non-Gate-0 interpreter
`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (Python 3.14.7) with
`PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:.` and `--import-mode=importlib`.
No Gate-0 sanctioned surface was involved, so the Python 3.11.9 `.venv-gate0` partition was not needed.
All pytest runs carry `-p no:cacheprovider`. No whole-tree suite was run. No dependency was installed;
no provider/model/cloud call; no protected/archive media; no real-archive reliability execution.

```bash
# C1 — baseline Gate-2 subtree (targeted, not whole-tree)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib tests/gate2 -q -p no:cacheprovider
# observed: 231 passed in 11.47s

# C2 — recovery + verifier + end-to-end integration nodes
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib tests/gate2/integration/test_fault_recovery.py \
  tests/gate2/integration/test_bundle_verifier.py tests/gate2/integration/test_protocol_end_to_end.py \
  -q -p no:cacheprovider
# observed: 35 passed in 10.93s

# C3 — deterministic-persistence node
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  "tests/gate2/unit/test_artifacts.py::test_bundle_bytes_are_deterministic_for_same_records" \
  -q -p no:cacheprovider
# observed: 1 passed in 0.26s

# C4..C9 — lane-authored adversarial probes (scratch only, under /tmp/laneg; NOTHING written to the repo)
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe_recovery_contract.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe2.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe3.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe4.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe5.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe6.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe7.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe8.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/laneg/probe9.py

# C10 — blob verification
git show <ref>:<path> | git hash-object --stdin
```

## STATIC EVIDENCE

Every claim below is anchored at path:line at subject SHA `458960a8`.

**Determinism / persistence contract**
- `src/gate2/artifacts.py:26-40` — "No wall clock, pid, uuid, hostname, CWD, environment value or
  dict-insertion order can reach a sealed value or a digest (decision D-L-7)"; manifest `artifacts`
  order pinned to the canonical seven-path order (D-L-8). No `uuid`/`time.`/`datetime`/`mkstemp`
  occurrence in `artifacts.py` (grep).
- `src/gate2/artifacts.py:1329-1335` `_prepare_root` — refuses a non-empty or symlinked root with
  `ArtifactError("BUNDLE_ROOT_NOT_EMPTY")`; `write_bundle` at `:1333-1388` validates entirely
  in memory, writes the seven members, then re-reads with `validate_bundle_directory`.

**Idempotency / second-writer**
- `src/gate2/artifacts.py:1333-1352` (docstring "Fail-closed order: every closed check runs in memory
  BEFORE any directory is created").
- `tests/gate2/integration/test_fault_recovery.py:303-375` `test_t6_lock_paused_first_writer_refuses_second`
  — real paused first writer owns `storage.WriterLock`; second writer refuses `CONCURRENT_WRITER`
  with `digest_tree(index_root)` unchanged.
- `tests/gate2/integration/test_fault_recovery.py:699-736` — SQLite transaction abort leaves the
  fsynced tail; only the writer-resume `reconcile_vector_tail` repair truncates it; state is
  `FAILED`, and "No hard-kill atomicity or power-loss durability is claimed".

**Recovery decision contracts**
- `src/gate2/recovery.py:142-248` `evaluate_recovery` — pure; derives
  `assessment_id = f"recovery-{event.event_id}"`, `invariant_preserved = all(result for _, result in
  predicate_results)` (`:242`), `availability` per the four-step precedence.
- `src/gate2/recovery.py:58-79` `RECOVERY_PREDICATES` = the 6-name *closed* vocabulary, and
  `PREDICATE_DERIVATIONS` documents one derivation per predicate.
- `src/gate2/contracts.py:520-553` `RecoveryAssessment.__post_init__` — validates only that each
  predicate name is a **nonblank string**; it never constrains the name to `RECOVERY_PREDICATES` and
  never reconciles `invariant_preserved` with `predicate_results`.
- `src/gate2/verify.py:283-291` `_RECOVERY_ROW_FIELDS` / `_FAULT_EVENT_ROW_FIELDS` — **no digest,
  hash, path or artifact field in either row**; `InjectionRecord.evidence` (the only field naming the
  executed injection evidence, `src/gate2/faults.py:903-916`) is not persisted into the bundle.
- `src/gate2/verify.py:1013-1055` `_validate_fault_rows` — validates row key closure, derived
  `record_id`, run/attempt membership, predicate `name`/`result` **shape** (nonblank string + bool),
  the three booleans, availability value and `observed_fault_point`; `invariant_preserved` is
  type-checked (`:1038`) and then **dropped** from the verifier's assessment dict (`:1048-1055`).
- `src/gate2/verify.py:1245-1256` — the recovery gate requires `usable and injection_confirmed and
  not harness_failed and observed_fault_point == fault_point`; it reads neither `invariant_preserved`
  nor any predicate semantic.
- `src/gate2/decision.py:520-565` level 5/6 — the only consumer of `predicate_results`: `survivors`
  are causes for which every supporting assessment has a predicate whose **name equals `cause_id`**
  with `result is True`; `invariant_preserved` is never read by the producer reducer either.
- `tests/gate2/integration/test_protocol_end_to_end.py:131-134` — "The candidate cause must name a
  REAL recovery-oracle predicate: the closed predicate vocabulary is the only causal evidence the
  reducer can classify, so an invented cause id can never reach ELIGIBLE_FOR_LATER_EVALUATION"
  (`CAUSE_ID = "after_query_path_available"`). Contradicted by
  `tests/gate2/integration/test_bundle_verifier.py:208-217,241-248` which builds
  `predicate_results=(("cause-a", True),)` and asserts
  `ELIGIBLE_FOR_LATER_EVALUATION` at `:425-426`.

**Fault boundaries**
- `src/gate2/verify.py:1340-1362` `verify_bundle` — symlink root, non-directory root, missing member,
  unexpected member, and `_read_member` refusals accumulate as `failures`; the function returns a
  report and never raises for attacker-controlled bytes.
- `src/gate2/artifacts.py:983-1005` `_parse_payload` — `NON_CANONICAL_BYTES` for non-canonical JSON,
  `normalize_jsonl_bytes` for JSONL, `INVALID_PAYLOAD` for non-objects.

**Workload member (unverified member)**
- `src/gate2/verify.py:310-314` `_WORKLOAD_REQUIRED_FIELDS` (17 declared keys) and
  `:732-741` `_validate_workload` — the **complete** verifier-side workload validation is: is a
  Mapping; key set equals the 17-key set; `schema_version == "1.0"`. No parameter names, no value
  spaces, no dimension bounds, no derived-parameter couplings, no `seed`/`scenario`/`process_state`/
  `fault_point`/`sources[]`/`queries[]`/`vectors[]`, no `identity_digest`/`workload_digest`
  recomputation, and no cross-check against `preregistration.json`.
- `src/gate2/verify.py:197,581-611` — `preregistration.json` carries its own `workload_generator`,
  `workload_version`, `seed`, `scenario`, `dimension_bounds`, `fixture_digests`, validated for shape
  only and **never compared** to `workload.json` (neither generator/version, nor seed, nor scenario,
  nor dimension bounds, nor `sources[].sha256`). The only fixture authority is the preregistration's
  `fixture_digests`, consumed at `src/gate2/verify.py:930` (`row["source_digest"] not in
  fixture_digests`).
- `src/gate2/artifacts.py:667-668` `build_payloads` — the **only** write-time workload check is
  `isinstance(source.workload, Mapping)`; `:1333-1388` `write_bundle` never validates workload
  semantics and calls `validate_bundle_directory` at `:1388`, whose `_validate_semantics`
  (`:1046-1135`) contains no workload branch.
- `src/gate2/workload.py` exports **no document validator** (function list at `:263-707`: only
  `_validate_declared_bounds`, `_validate_requests` over the in-memory `WorkloadSpec`, plus pure
  builders/serializer). `schemas/gate2/workload.json:1-30` is a strict-closed
  (`additionalProperties: false`) draft-2020-12 document with 17 required keys.
- Repo-wide: `grep -rn "workload.json" src/ scripts/ --include=*.py --include=*.sh` yields only
  `artifacts.py` (dispatch/keys), `verify.py` (key set + schema_version), and `rootc_observe.py`
  (path-authorization strings). No schema file for `gate2` is opened by any runtime path
  (`grep -rn "schemas/gate2" src/ scripts/`); the Gate-2 JSONL members, by contrast, do have
  hand-written validators (`gate2/measurement.py:319 validate_measurement_rows`,
  `gate2/faults.py:1048 validate_fault_rows`), and Gate-1 verifies payload schemas through
  `src/gate1/verify.py:184 _verify_payload_schemas` — the asymmetry is specific to `workload.json`.

**Restart-boundary representation**
- `src/gate2/contracts.py:330-341` `FaultSpec.restart_boundary: Optional[str]` — `__post_init__`
  requires only `fault_id`, `fault_class`, `injection_point`, `schedule` nonblank and
  `repetitions >= 1`; `restart_boundary` is unconstrained.
- `grep -rn "restart_boundary" src/ tests/ schemas/` → only `contracts.py:336`,
  `faults.py:167,884`, `schemas/gate2/fault_recovery.json:82,90`, and test constructions. **No
  consumer**: no read in `recovery.py`, `decision.py`, `artifacts.py`, `verify.py`; not a
  `FAULT_EVENT`/`RECOVERY_ASSESSMENT` row field (`verify.py:283-291`), so it never reaches a
  persisted bundle.

**Root-K confinement code (for the U1/U3/U5 adjudication)**
- `experiments/persistent_local_index/model_space.py:305-306` — rule 3 is
  `os.path.lexists(...) and os.path.islink(...)`; `:193-194` staging child is
  `generation.staging / f"{source_sha256[:16]}-{uuid.uuid4().hex[:8]}"` then
  `staging.mkdir(parents=True, exist_ok=True)`.
- `experiments/persistent_local_index/storage.py:265,653,704,738,746` — managed writes are
  path-based (`paths.vectors.touch(exist_ok=True)`, `.open("r+b")`, `.open("ab")`), i.e. they follow
  hard links exactly as they follow symlinks.
- `experiments/persistent_local_index/model_space.py:210-212` — `index.sqlite-wal` / `-shm` /
  `-journal` **are** present in `GENERATION_DESCENDANT_ENTRY_NAMES` with an in-code rationale
  (`:200-209`).

## FINDINGS

### G-1 — `workload.json` schema and semantics are enforced nowhere (GOAL_BLOCKING, load-bearing)

*Facet A — verify-time.* `verify_bundle` semantically re-derives six of the seven governed members
(preregistration, decision, attempts, observations, fault/recovery) but for `workload.json`
(`verify.py:732-741`) checks only key-set closure and `schema_version`. A re-sealed bundle whose
`workload.json` has been gutted still verifies `valid=True` with `failures=()`.

*Facet B — write-time.* `write_bundle` (`artifacts.py:667-668`) accepts **any** `Mapping` as the
workload and publishes it; its own read-back `validate_bundle_directory` accepts it too, despite the
documented "every closed check runs in memory BEFORE any directory is created" ordering
(`artifacts.py:1336-1339`). Only the separate, optional verifier catches the `{}` key-set case.

*Facet C — the shipped schema is dead code.* `schemas/gate2/workload.json` is strict-closed with 17
required keys and `additionalProperties: false`, and **no** code path in the repository opens or
enforces it (write, producer read-back, independent verifier, or any script).

Bounded consequence (stated explicitly so the parent can calibrate): the *disposition* is recomputed
from other members and is not forged by this; fixture identity is independently pinned by the
verified preregistration's `fixture_digests` (`verify.py:930`). What is not verified is the declared
protocol-substrate descriptor itself — `scenario`, `reindex_mode`, `fault_point`, `parameters`,
`process_state` (the restart/reopen dimension), `dimension_bounds`, `sampling`, `generation`,
`sources[]`, `queries[]`, `vectors[]`, `identity_digest`, `workload_digest` — plus the whole-member
schema conformance at publication time. Root-L's own doctrine for the verifier is "after re-sealing
there is no digest left; only recomputed MEANING can refuse"
(`tests/gate2/integration/test_bundle_verifier.py:943-944`); facet A is a counterexample to that
doctrine for one of the seven members, and the required deliverable is
"independent bundle verification/recomputation" (design §8.4).

*Exact remediation proposal (NOT applied — review-only lane, launcher §2 "If a load-bearing defect
requires mutation, STOP and return an exact remediation proposal"):* add a verifier-local
`_validate_workload_semantics` to `src/gate2/verify.py` holding its own copies of
`ROOT_C_SCENARIOS`/`_SCENARIO_REINDEX_MODES`/`ROOT_C_FAULT_POINTS`/`ROOT_C_PROCESS_STATES`/
`ROOT_C_VECTOR_DTYPES`/`ROOT_C_REQUIRED_PARAMETER_NAMES` and the derived-parameter couplings,
asserting set-equality of `parameters` keys and value spaces, `scenario → reindex_mode →
fault_point`, `active_rows`/`inactive_rows`/`inactive_proportion_pct`/`sampling.span_ms` arithmetic,
non-empty `sources`/`queries`/`vectors` with 64-hex digests, `identity_digest`/`workload_digest`
recomputation, and cross-checks against the preregistration's `workload_generator`/`workload_version`/
`seed`/`scenario`/`dimension_bounds`/`fixture_digests` — mirroring the existing verifier-local copies
for `gate2.decision`/`gate2.preregistration`, and mirroring `gate1/verify.py:184
_verify_payload_schemas`. Add the same closed check to `artifacts.build_payloads`/`write_bundle`
before any directory is created, and add adversarial nodes to
`tests/gate2/integration/test_bundle_verifier.py` (`semantic-tamper-after-reseal` params) and
`tests/gate2/unit/test_artifacts.py`. An owner-recorded explicit decision that workload.json
semantics are outside the verifier's scope would instead downgrade this to MATERIAL_NONBLOCKING.

### G-2 — a recovery decision is bound to attempt identity only, never to artifact identity/digest (MATERIAL_NONBLOCKING)

`_RECOVERY_ROW_FIELDS` and `_FAULT_EVENT_ROW_FIELDS` (`verify.py:283-291`) carry no digest, path or
artifact reference, and `InjectionRecord.evidence` — the only field naming what was actually
interrupted — is not persisted into the bundle at all. A recovery assessment is therefore bound only
to `(run_id, attempt_id)`, and it is byte-portable between bundles that describe different measured
artifacts. Demonstrated: bundle A (values 120/131/145, `ELIGIBLE_FOR_LATER_EVALUATION`) and bundle B
(values 12/13/14, `NO_DEFICIT_OBSERVED`) have byte-identical `fault_recovery.jsonl`; transplanting
A's rows into B leaves B `valid=True, failures=()`.

### G-3 — `invariant_preserved` is never reconciled with `predicate_results` (MATERIAL_NONBLOCKING)

`recovery.py:242` derives `invariant_preserved = all(predicate_results)`. Neither
`RecoveryAssessment.__post_init__` (`contracts.py:536-544`), nor the producer reducer
(`decision.py:520-565`), nor the verifier (`verify.py:1038` type-check only, then dropped at
`:1048-1055`) ever reconciles the two. A row declaring a **VIOLATED** recovery invariant while every
predicate is `True` is accepted and recomputed to `ELIGIBLE_FOR_LATER_EVALUATION`. Demonstrated with
a legitimate closed-vocabulary predicate and matching `cause_id`
(`cause_id = "after_query_path_available"`): persisted row
`(invariant_preserved=False, (("after_query_path_available", True),))` → `valid=True, failures=()`,
`recomputed_disposition=ELIGIBLE_FOR_LATER_EVALUATION`. Under design §8.4's "reasoned `NOT_OBSERVED`
availability without swallowing genuine mismatch", a verifier-approved bundle may therefore carry a
self-contradictory recovery verdict.

### G-4 — the declared "closed" recovery predicate vocabulary is not a contract (MATERIAL_NONBLOCKING)

`recovery.py:58` declares `RECOVERY_PREDICATES` a *closed* vocabulary, but the declaration is
enforced only against `evaluate_recovery`'s own output in one test
(`tests/gate2/integration/test_fault_recovery.py:1082-1083`). The wire contract
(`contracts.py:536-544`) and the verifier (`verify.py:1033-1037`) accept any nonblank predicate name.
A real producer bundle with `predicate_results=[("cause-a", True)]` verifies `valid=True` and
recomputes `ELIGIBLE_FOR_LATER_EVALUATION`, which directly contradicts the stated invariant at
`tests/gate2/integration/test_protocol_end_to_end.py:131-134` ("an invented cause id can never reach
ELIGIBLE_FOR_LATER_EVALUATION") while being *relied on* as a happy path at
`tests/gate2/integration/test_bundle_verifier.py:425-426`. Two test modules encode contradictory
expectations about the same contract; the weaker one is the enforced one.

### G-5 — `FaultSpec.restart_boundary` is an unvalidated, unconsumed, unpersisted representation (MATERIAL_NONBLOCKING)

Design §8.4 requires restart/reopen/idempotency behaviour and deterministic fault-injection
contracts. The true restart/reopen mechanisms live in the Root-C workload dimension
`ROOT_C_PROCESS_STATES = ("fresh_process", "reopened_process")` (`workload.py:65-96`, derived at
`:472-473`) and in the writer-resume repair tests (`test_fault_recovery.py:699-736`). The
fault-injection-side representation `FaultSpec.restart_boundary` is a free `Optional[str]`
(`contracts.py:330-341`) that no code reads, that is not cross-checked against
`ROOT_C_PROCESS_STATES`, and that is not a `FAULT_EVENT`/`RECOVERY_ASSESSMENT` row field, so it
never reaches a persisted bundle (`faults.py:884` serializes it only into the non-member
`FAULT_SPEC` document). Its presence is representational, not behavioural, and it is not verified.

### PER-ID ADJUDICATION TABLE

| id | authoritative record | independently re-derived mechanism | my severity | LOAD_BEARING | reasoning (independent, not inherited) |
|---|---|---|---|---|---|
| **U1/U3** | Root-L `handoff.json` `REMAINING_N_O_RESIDUALS.U1_U3_hard_link_indirection` ("MEDIUM, ROOT_N_O triage"); Root-L lane `falsify-rule3/report.json` `disclosed_residuals[U1/U3]`; Root-N normalized `remaining_deferred_residuals.from_root_l` | CONFIRMED statically: rule 3 is `os.path.lexists`+`os.path.islink` (`model_space.py:305-306`) and `islink()` is structurally False for a hard link; the writer opens managed paths by path (`storage.py:265,653,704,738,746`). Root-L's reproducible probe `probe_hardlink.py` recorded a real external write (`vectors.f32` 21→3072 bytes; `index.sqlite` content changed) | **MATERIAL_NONBLOCKING** | **NO** | A real defect with a demonstrated write outside `index_root`, but the precondition is a *static, attacker-planted hard link inside `index_root/generations/<valid-id>/`*, i.e. the adversary already has write access to the managed generation tree; the incremental capability is only to redirect the writer's bytes onto an external file the adversary cannot write directly. `experiments/persistent_local_index/**` is the Root-K experimental substrate, not a Gate-2 reliability/recovery surface. Closing it requires an owner policy decision (refuse `st_nlink > 1` at fixed managed names, or accept multi-linked files with a compensating control) with real false-positive risk on legitimately multi-linked files — Root-L's recorded reason. Disclosed, not hidden; `does_it_block_the_rule3_contract = false`. Not goal-blocking for software completeness. |
| **U5** | Root-L `handoff.json` `REMAINING_N_O_RESIDUALS.U5_random_staging_child_symlink`; Root-L `falsify-rule3/report.json` `disclosed_residuals[U5]` and `missed_paths["staging/<sha16>-<uuid8>"]` | CONFIRMED statically: `staging = generation.staging / f"{sha16}-{uuid4().hex[:8]}"` then `staging.mkdir(parents=True, exist_ok=True)` (`indexer.py:193-194`) accepts a pre-existing directory symlink and every later write follows it. Root-L's `probe_residuals.py` (with `uuid.uuid4` frozen) recorded `frames/s_000001.png` + `thumbs/` landing in an external directory | **MATERIAL_NONBLOCKING** | **NO** | A real defect, and *not* covered by the owner's race exclusion (it is a static pre-population, not a check-then-use race). Reachability is gated by predicting a 32-bit `uuid4` suffix *and* by write access inside the generation directory, so it is a narrow hardening residual of the same class as U1/U3, not a fail-open reachable from honest operation. Root-N routed it to Root O as LOW. Not goal-blocking. |
| **FL2R6B-S1** | Root-L `handoff.json` `REMAINING_N_O_RESIDUALS.FL2R6B_S1_check_then_use_race` = `SCOPE_LIMITATION_NOT_A_DEFECT, per the owner's explicit ruling`; Root-L `lanes/falsify-l2r6b/report.json` `scope_limitations[FL2R6B-S1]` with a deterministic 2-process PoC | CONFIRMED as an accurate record: the label is `SCOPE_LIMITATION_NOT_A_DEFECT`; a fix requires a `dirfd`/`openat` hostile-concurrent-filesystem redesign that the owner placed out of scope, so `GOAL_BLOCKED_ARCHITECTURE_DECISION` was correctly *not* triggered. Rule 3 remains `lexists`+`islink` at validation time (`model_space.py:305`) | **NOT_A_FINDING** | **NO** | An explicit, quoted owner exclusion with matching rationale, therefore not a software-completeness defect under the current charter. It is nevertheless load-bearing for any *future* claim of race-free confinement: the multi-writer/production threat model that would make it critical is precisely what design §8.6 forbids adopting now. Recorded as a scope limitation, not as a defect. |
| **FL2R6B-R3-D1** (related; carried in the same records) | Root-L lane `falsify-rule3/report.json` `defects[FL2R6B-R3-D1]` (`LOW_MEDIUM`, latent, no escape demonstrated); Root-L closed it at `a04daad5` | INDEPENDENTLY VERIFIED CLOSED at the subject SHA: the three SQLite sidecar names are present in `GENERATION_DESCENDANT_ENTRY_NAMES` (`model_space.py:210-212`) with the falsification history recorded in-code (`:200-209`) | **NOT_A_FINDING** | **NO** | Closed. No residual remains to adjudicate; recorded here only because it shares a record family with U1/U3/U5. |
| **M3-OPEN-3** | Root-M `OPEN_PROBLEMS.md` §"M3-OPEN-3 (PROMOTED)"; Root-M `handoff.json:716,723,925`; Root-N normalized `remaining_deferred_residuals.from_root_m` | CONFIRMED STILL OPEN at the subject SHA: `src/gate3/authority.py:182-185` `_ATTESTATION_EVIDENCE_FIELDS` omits `attestation_id`, `expected_total_tests` and the content of `producing_entry_point_ids`, so those fields are outside the attestation evidence projection (`authority.py:237`) and can be rewritten without rehashing it. `attestation_id` is then persisted as the receipt/QC `verifier_attestation_ref` (`gate3/qc.py:91`). Consumers checked: `gate3/verify.py:11` requires presence only; `:172` and `gate3/evidence.py:78` refuse only the **disjointness** direction; `gate3/receipt.py:441` uses `expected_total_tests` as an extra *upper bound* while the derived per-module records remain the authority | **MATERIAL_NONBLOCKING** | **NO** | Real shared identity-contract debt but not load-bearing: no in-repo consumer derives a Pass or claimability from the *content* of those three fields beyond the disjointness direction, which **is** refused, and the suite-completeness authority is the persisted per-module execution record collection (`receipt.py:404-441`). Enlarging the projection would change the persisted identity of every attestation — a shared-contract change, correctly not bundled by Root-M. It is also a **Gate-3** surface (`src/gate3/**`), outside this lane's Gate-2 scope and outside the ids whose load-bearing status the mission asks me to settle. Correctly routed to N/O cold review; it does not block software completeness. |

## SEVERITY

| finding | severity | load_bearing |
|---|---|---|
| G-1 `workload.json` schema/semantics enforced nowhere | **GOAL_BLOCKING** | **YES** |
| G-2 recovery decision not bound to artifact identity/digest | MATERIAL_NONBLOCKING | NO |
| G-3 `invariant_preserved` never reconciled with `predicate_results` | MATERIAL_NONBLOCKING | NO |
| G-4 declared closed recovery predicate vocabulary unenforced | MATERIAL_NONBLOCKING | NO |
| G-5 `FaultSpec.restart_boundary` unvalidated/unconsumed/unpersisted | MATERIAL_NONBLOCKING | NO |
| U1/U3 hard-link indirection | MATERIAL_NONBLOCKING | NO |
| U5 random staging-child symlink | MATERIAL_NONBLOCKING | NO |
| FL2R6B-S1 check-then-use race | NOT_A_FINDING (owner scope limitation) | NO |
| FL2R6B-R3-D1 SQLite sidecar coverage | NOT_A_FINDING (closed at subject SHA) | NO |
| M3-OPEN-3 attestation identity-contract debt | MATERIAL_NONBLOCKING | NO |

No CRITICAL was found. Everything else the lane attacked held: byte-level corruption/truncation/
absence/malformation/non-regular substitution/symlink substitution/CRLF/duplicate-`record_id` are all
refused fail-closed **without raising**; bundle bytes are cross-process, cross-`PYTHONHASHSEED`
identical; re-publication of a completed bundle is refused with byte-unchanged residue; a partial
publication is refused and diagnosed rather than silently repaired.

## LOAD_BEARING = YES|NO

**YES** — one finding only: **G-1**, on the verifier/producer `workload.json` contract. It is inside
the current software-completion scope (`src/gate2/**`, a Root-L required deliverable), it is
demonstrated against the exact threat model the independent verifier exists to defeat (a re-sealed
directory with no digest left to catch the tamper), and the shipped strict-closed schema for that
member has no enforcement anywhere in the repository. **NO** for every other finding, including all
four re-adjudicated residual ids.

## AFFECTED_PATHS

- `src/gate2/verify.py` (`:310-314`, `:732-741`, `:1013-1055`, `:1245-1256`, `:1552`) — G-1, G-2, G-3, G-4
- `src/gate2/artifacts.py` (`:667-668`, `:993-1005`, `:1046-1135`, `:1329-1388`) — G-1
- `src/gate2/workload.py` (`:65-96`, `:263-707`) — G-1
- `schemas/gate2/workload.json` (unenforced strict-closed document) — G-1
- `src/gate2/contracts.py` (`:330-341`, `:520-553`) — G-3, G-4, G-5
- `src/gate2/recovery.py` (`:58-79`, `:142-248`) — G-3, G-4
- `src/gate2/faults.py` (`:167`, `:835-916`) — G-2, G-5
- `tests/gate2/integration/test_protocol_end_to_end.py` (`:131-134`) and
  `tests/gate2/integration/test_bundle_verifier.py` (`:208-217`, `:241-248`, `:425-426`,
  `:943-944`) — G-4 (contradictory test-level expectations)
- Read-only, for the per-id adjudication: `experiments/persistent_local_index/model_space.py`
  (`:193-194`, `:200-212`, `:284-306`), `experiments/persistent_local_index/storage.py`
  (`:265`, `:653`, `:704`, `:738`, `:746`), `experiments/persistent_local_index/indexer.py`
  (`:193-204`), `src/gate3/authority.py` (`:182-185`, `:237`), `src/gate3/evidence.py` (`:78`),
  `src/gate3/qc.py` (`:91`), `src/gate3/receipt.py` (`:441`), `src/gate3/verify.py` (`:11`, `:172`)

## REPRODUCTION

Each finding is reproducible from the subject SHA with no network, no install, no media and no
provider call. The scratch probes are lane-authored and live outside the repository; they import only
the frozen public APIs plus the existing in-repo test helper
`tests/gate2/integration/test_bundle_verifier.py` (`_publish`/`_crossed_case`/`_write_payload`/
`_assert_hash_consistent`), and the documented execution-identity seam
(`monkeypatch`-equivalent assignment of `gate2.preregistration.resolve_execution_identity`) — the
same seam the suite's autouse fixture uses.

- **G-1 Facet A** — `/tmp/laneg/probe5.py`. Materialize `_crossed_case`, then for each mutation
  `w = _payload(root,"workload.json"); <mutate>; _write_payload(root,"workload.json",w)` and call
  `verify.verify_bundle(root)`. Observed, all ten mutations `valid=True failures=()` with
  `disposition=ELIGIBLE_FOR_LATER_EVALUATION`: `parameters: {}`, `dimension_bounds: {}`,
  `sources: []`, `scenario := "not_a_rootc_scenario"`, `process_state := "INVENTED_STATE"`,
  `reindex_mode := "partial"` (contradicting `scenario = unchanged_reindex`),
  `fault_point := "invented_fault_point"`, `identity_digest := "0"*64`,
  `workload_digest := "0"*64`, `generator := "evil"`.
- **G-1 Facet A (hardened precondition)** — `/tmp/laneg/probe6.py`. Same mutation with
  `_assert_hash_consistent(root)` called first (it passes: "no digest left"), then
  `verify_bundle` → `valid = True | failures = () | disposition = ELIGIBLE_FOR_LATER_EVALUATION |
  eligible = mechanism-a`, against the control bundle which is also `valid=True`.
- **G-1 Facet B** — `/tmp/laneg/probe7.py`. `dataclasses.replace(m._source(), workload={})` then
  `write_bundle` → `WRITE ACCEPTED`, and `workload.json` on disk is literally `b'{}'`; the same for
  `{"evil": 1}`. The key-complete-but-empty variant is `WRITE ACCEPTED` and then
  `verify_bundle` → `valid=True failures=()`.
- **G-2** — `/tmp/laneg/probe8.py`. Build A (`values 120/131/145`) and B (`values 12/13/14`); assert
  `_rows(A,"fault_recovery.jsonl") == _rows(B,"fault_recovery.jsonl")` → `True`; then
  `_write_payload(B,"fault_recovery.jsonl", _rows(A,...))` → `verify_bundle(B)` =
  `valid=True | failures=() | disposition=NO_DEFICIT_OBSERVED` even though A's recovery verdict was
  reached on a crossing artifact.
- **G-3** — `/tmp/laneg/probe9.py`. Seal a preregistration whose single mechanism's
  `cause_id = "after_query_path_available"` (a member of `recovery.RECOVERY_PREDICATES`), build three
  `RecoveryAssessment`s with `predicate_results=((cause_id, True),)` and `invariant_preserved=False`,
  publish, then `verify_bundle` → `valid=True | failures=()` and
  `disposition=ELIGIBLE_FOR_LATER_EVALUATION`; persisted row is
  `[(False, (('after_query_path_available', True),))]`.
- **G-4** — `/tmp/laneg/probe_recovery_contract.py` (P1) and `/tmp/laneg/probe2.py`. Default
  `_crossed_case` rows carry `predicate_results=[{"name":"cause-a","result":true}]`;
  `"cause-a" in recovery.RECOVERY_PREDICATES` → `False`; `verify_bundle` → `valid=True` with
  `disposition=ELIGIBLE_FOR_LATER_EVALUATION`, `eligible=mechanism-a`.
- **G-5** — `grep -rn "restart_boundary" src/ tests/ schemas/` (only the contract, the non-member
  `FAULT_SPEC` serializer, the schema document and test literals) plus
  `grep -n "def " src/gate2/workload.py` (no document validator).
- **Fault boundaries (negative controls)** — `/tmp/laneg/probe4.py`. Eleven re-sealed mutations of a
  valid bundle, all `valid=False` and **no raise**: truncated `observations.jsonl`
  (`NON_CANONICAL_BYTES, DIGEST_MISMATCH, BYTE_COUNT_MISMATCH, RECORD_COUNT_MISMATCH, …`), byte-flipped
  `preregistration.json` (`PREREGISTRATION_NOT_SEALED, DIGEST_MISMATCH, …`), absent `decision.json`
  (`MISSING_ARTIFACT, BUNDLE_DIGEST_MEMBER_NOT_REGULAR`), extra member (`UNEXPECTED_ARTIFACT`),
  malformed `bundle.json` (`NON_CANONICAL_BYTES`), FIFO member (`NON_REGULAR_FILE`), symlinked member
  (`SYMLINK_NOT_REGULAR`), 3-byte `fault_recovery.jsonl`, empty `fault_recovery.jsonl`, CRLF
  `attempts.jsonl`, duplicated `record_id` row.
- **Idempotency** — `/tmp/laneg/probe3.py`. First `write_bundle` → 7 files. Second identical
  `write_bundle` → `ArtifactError: BUNDLE_ROOT_NOT_EMPTY | <root> is not empty`, and all seven file
  digests are unchanged (`True`). Planted partial directory (`attempts.jsonl` + `bundle.json`) →
  re-publication refused `BUNDLE_ROOT_NOT_EMPTY`, residue untouched, `verify_bundle(partial)` →
  `valid=False` with `MISSING_ARTIFACT: decision.json` / `fault_recovery.jsonl`.
- **Determinism** — `/tmp/laneg/probe3.py` (I3) plus C3. Two independent subprocess publications into
  separate roots with `PYTHONHASHSEED=0` and `PYTHONHASHSEED=1`: per-file SHA-256 maps are identical
  (`True`). C3 (`test_bundle_bytes_are_deterministic_for_same_records`, which also compares
  reversed-payload-order and cross-process roots via `tree_digest`) → `1 passed`.

## REJECTED_FALSE_POSITIVES

1. **"The recovery predicate vocabulary is enforced"** — rejected as a *defect claim* in the sense of
   a design violation: `tests/gate2/integration/test_protocol_end_to_end.py:131-134` shows the
   intended contract is that `cause_id` must name a real recovery-oracle predicate, and the honest
   producer path (`evaluate_recovery`) does emit exactly `RECOVERY_PREDICATES`. What survives is the
   narrower G-4: the enforcement is not in the contract class or the verifier, and a second test
   module (`test_bundle_verifier.py:425`) reaches `ELIGIBLE_FOR_LATER_EVALUATION` with `cause-a`,
   so the guarantee is test-local, not software-enforced.
2. **"`workload={}` proves the producer has no workload check"** — partially rejected. The
   *verifier* refuses `{}` and `{"evil": 1}` (`ADDITIONAL_PROPERTY_FORBIDDEN`,
   `SCHEMA_VERSION_UNTRUSTED`), so the hole is not total; the surviving claims are (a) publication
   succeeds for a schema-violating governed artifact, and (b) key-complete-but-invalid workloads
   verify clean.
3. **"Re-running a completed publication double-applies"** — rejected. `_prepare_root`
   (`artifacts.py:1329-1335`) refuses a non-empty root and the first bundle's bytes are provably
   unchanged. Fail-closed, not double-applying. The reverse claim ("re-running is idempotent in the
   returns-the-same-result sense") is also rejected: the second run refuses; it does not succeed
   idempotently. No resume/cleanup path exists for a partial bundle directory, which is
   operator-owned but fail-closed.
4. **"Persisted bytes are non-deterministic (ordering/timestamps/hashing)"** — rejected. No wall
   clock/pid/uuid/hostname/CWD/env value can reach a sealed value (`artifacts.py:26-40`); two
   interpreters with different `PYTHONHASHSEED` produced byte-identical trees.
5. **"Injected faults are silently tolerated"** — rejected for every corruption family attempted
   (see REPRODUCTION, fault boundaries): all refused fail-closed with stable codes and none raised.
6. **"`recovery.py`'s module docstring over-claims crash/power-loss recovery"** — rejected. The
   docstring explicitly disclaims it (`:1-9` "There is no general crash, power-loss, rollback or
   reconstruction claim anywhere in this module"), and the tests label a constructed tail
   `CONSTRUCTED_STATE` / `NOT_OBSERVED` (`test_t6_constructed_tail_labeled_not_observed_crash`).
7. **"U5 is covered by the owner's race exclusion"** — rejected in the *other* direction: U5 is a
   static pre-population, not a check-then-use race, so the owner exclusion does **not** cover it
   (Root-L's lane report says the same); it is a genuine but narrow defect.
8. **"M3-OPEN-3 allows a Pass forgery"** — rejected. The disjointness direction is refused
   (`gate3/verify.py:172`, `gate3/evidence.py:78`), and `expected_total_tests` is only an additional
   upper bound over the derived per-module authority (`receipt.py:404-441`).

## DEFERRED_ITEMS

- **Empirical/scale (design §24 Gate-2 outcome work) — correctly deferred, not software gaps:**
  archive-scale workload measurement; real restart/recovery rates; scale bottleneck measurement;
  infrastructure mechanism justification/adoption (design §8.6 forbids infra preselection by coding).
  Root-N's `non_claims.archive_scale_reliability = NOT_CLAIMED` is consistent with what this lane
  observed: every Gate-2 test path is synthetic-local and single-process.
- **U1/U3 and U5** — deferred as bounded hardening residuals requiring an owner policy decision
  (hard-link handling at fixed managed names; pre-existing content under `staging/`), not as
  goal-blocking defects. Their precondition is write access inside the managed generation tree.
- **FL2R6B-S1** — deferred permanently under the current charter by explicit owner scope ruling;
  it becomes material only for a future multi-writer/production threat model that design §8.6
  currently forbids.
- **M3-OPEN-3** — deferred as shared identity-contract debt on a Gate-3 surface; needs an owner
  decision because enlarging the attestation evidence projection changes the persisted identity of
  every attestation.
- **Not verified by this lane (explicitly out of my coverage):** the Root-G `REVIEW_BUNDLE_CONFLICT_
  PARTIAL_ARTIFACT` residual ingestion and Root-L's `DELTA-L-4` Root-G-side items in
  `src/vip_fvs/real_source_service.py` — recorded by Root-L as
  `REMAINS_FAIL_CLOSED_AND_NON_BLOCKING_WITH_RECORDED_CONTRACT_DELTA`; I consumed the record but did
  not independently reproduce them, as they are outside Lane G's Gate-2 surfaces. Gate-2 *recovery*
  semantics for that residual are reported by Root-L as closed by the synthetic/local
  restart-recovery machinery.
- **Not verified:** any behaviour requiring real media, FFmpeg/Pillow decoding, the Root-C product
  write path, a second OS process, or provider/model execution. The `stage_status`/`execution_status`
  relationship and Chapter-2 empirical items are out of scope for this lane.

## LANE_DISPOSITION

`LANE_G_FALSIFICATION_COMPLETE_WITH_ONE_LOAD_BEARING_FINDING`

- Independently confirmed: candidate SHA, branch, and that the candidate software tree is unchanged
  by the later evidence-only descendants; all six authoritative blobs verified; Root-N's stale
  worktree copies identified and avoided.
- Independently confirmed and **not** falsified: deterministic persisted bytes (cross-process,
  cross-`PYTHONHASHSEED`); fail-closed refusal of corrupt/truncated/absent/malformed/non-regular/
  symlinked members with no raise; no double-apply on re-publication; first-writer/second-writer
  exclusion; honest `NOT_OBSERVED` labelling of constructed fault states; independent disposition
  recomputation and eligibility-without-adoption.
- Falsified: **G-1** — the `workload.json` member of the seven-member Gate-2 evidence bundle is
  semantically unverified by the independent verifier, unvalidated at publication, and its shipped
  strict-closed schema has no enforcement anywhere. This is a load-bearing software defect **inside**
  the current software-completion scope.
- Consequently this lane **cannot** support
  `SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER` as-is. The exact narrower terminal state is:
  `SOFTWARE_ARCHITECTURE_INCOMPLETE_VERIFIER_WORKLOAD_CONTRACT`, with the G-1 remediation proposal
  above (or an explicit owner-recorded scope decision, which would downgrade G-1 to
  MATERIAL_NONBLOCKING) as the only two admissible exits. No repair was performed: the launcher's
  §2 boundary ("If a load-bearing defect requires mutation, STOP and return an exact remediation
  proposal. Do not fix it in this cold pass") was honoured.
- G-2…G-5, U1/U3, U5, FL2R6B-S1, FL2R6B-R3-D1 and M3-OPEN-3 are non-blocking for software
  completeness under the current charter, with the per-id reasoning above.
