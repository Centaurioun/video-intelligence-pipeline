# L06 — run-manifest identity / digest inventory / persistence+staging (FR-08) and resource consistency / whole-suite timing / stale-lease recovery (FR-09)

## 1 Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `L06-runmanifest-resource`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L06-runmanifest-resource`
- Branch: `disc/L06-runmanifest-resource`
- EXACT BASE SHA: `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (verified via `git rev-parse HEAD`)
- Write mode: READ-ONLY discovery. Only writable file: this memo. No source/test/schema/script edit; no network; no nested delegation.
- Candidate-B inspected read-only from `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` at `5a983d1487a879751b594fb59d53a317614d8092` vs parent `50fa58344c77188cb240b77e49a7c974c6a5b2cc`.

## 2 Scope / question

FR-08 (MAJOR): unique attempt identity vs separate idempotency, complete load-bearing digest inventory, atomic persistence, durable evidence staging surviving a fresh process.
FR-09 (MAJOR): resource consistency recomputed from observed evidence (not trusted from a written blob), whole-suite authoritative timing including the final phase, lease ownership/attempt recording and bounded stale-owner recovery while preserving concurrency = 1.
Plus: exact line-by-line behaviour of `scripts/run-gate3-suite.sh` and the exact shared/colliding hunks with FR-07 / `receipt.py`.

## 3 Authority read (verbatim)

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4:

- FR-08 (line 96-100): "**Required result:** unique attempt identity, separate idempotency, complete load-bearing digest inventory, atomic persistence and durable evidence staging. **Acceptance:** repeated runs have distinct attempts; any load-bearing mutation changes/fails inventory; fresh process recomputes persisted manifest and resolves artifacts."
- FR-09 (line 102-106): "**Required result:** resource consistency is recomputed; authoritative timing covers whole suite including final phase; lease records ownership/attempt and bounded stale-owner recovery while preserving concurrency=1. **Acceptance:** inconsistent resource evidence blocks; ceiling violations become negative evidence; live lease blocks; dead stale owner recovers deterministically."
- §6 line 166: "FR-06/08/09/10/14/15 precede final FR-07 claimability closure."

Adoption matrix rows binding on this lane (§5 line 158-159):

| Contribution | Category | Constraint |
| --- | --- | --- |
| atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
| durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |

`FINAL_RECONCILIATION.79b8b526.md` FR-08 root defect (line 269): "A hard-codes attempt/idempotency identity and omits execution-relevant nested/scripts/fixture surfaces from digest inventory; persistence/staging is weak." Remedy (line 272): "unique immutable run/attempt identity per execution; separate logical idempotency; digest all load-bearing code/tests/schemas/scripts/fixture metadata/config; atomically persist exact manifest bytes; explicitly stage all durable evidence paths used by receipt."
FR-09 root defect (line 281): "receipt can trust inconsistent `resource_failure`; complete-suite timing excludes phase C; fixed global lock has no bounded stale-owner recovery."
Candidate-B matrix (line 385-386): `atomic persist_run_manifest() primitive` = DIRECT, "add independent digest-recompute test"; `durable_artifact_paths() utility` = DIRECT, "evidence exists only once authoritative runner consumes it".

Resource ceiling authority = `reference/resource-policy-v2.origin-main.yaml` (whole file read): `same_gate_simultaneous_writer_controllers: 1`; `max_simultaneous_candidate_writer_controllers: 2`; `canonical_integration_budget: 1`; `heavy_local_exec.policy: SERIAL_OR_EXPLICIT_LEASE`, `max_concurrent_without_new_measurement: 1`; `ffmpeg_or_model_heavy_exec` identical; `writer_children.require_exclusive_path_ownership_or_isolated_worktree: true`. Consumed numerically by `src/gate3/lease.py:3`: `WALL_CLOCK_CEILING_SECONDS=300;DISK_CEILING_MIB=256;MAX_CONCURRENCY=1`; mirrored in reconciliation line 282 "owner ceilings 300 s / 256 MiB / concurrency 1".

## 4 Observed current behaviour (facts, file:line)

### 4.1 FR-08 identity

`src/gate3/runmanifest.py` is 8 lines total. Line 4 signature takes `run_id, attempt_id, idempotency_key` as caller kwargs; line 5 copies them verbatim into the dict; line 7 persists.

Runner `scripts/run-gate3-suite.sh:34` hard-codes both:
`build_run_manifest(run_id='gate3-synthetic-implementation',attempt_id='sandbox-linux',idempotency_key='sandbox-linux',...)`.
So (a) attempt identity is a constant, not per-run; (b) idempotency is structurally a separate field but is assigned the *same constant* as attempt, so "separate idempotency" is present only as a field name; (c) there is no generator, no clock, no pid, no nonce anywhere in `runmanifest.py`. `schemas/gate3/run_manifest.json` requires `run_id`, `attempt_id`, `idempotency_key` (lines 60-70) but has no `additionalProperties`-visible per-run identity and no digest field; `additionalProperties: false` (line 3) means the schema *forbids* any new identity/digest field without an FR-10 schema change.

### 4.2 FR-08 digest inventory

`scripts/run-gate3-suite.sh:33`:
`outputs=sorted(f'{p.as_posix()}:{sha(p)}' for d in ('src/gate3','tests/gate3','schemas/gate3') for p in pathlib.Path(d).glob('*') if p.is_file())`
`Path.glob('*')` is **non-recursive and top-level only**. Excluded load-bearing surfaces include: every `scripts/*` (including `run-gate3-suite.sh` itself and `scripts/make-gate3-receipt.py`), all of `tests/gate3/fixtures/*` (incl. `catalog.json`), all of `src/gate3/**` subdirectories, all of `schemas/gate3/**` subdirectories, and every root config/policy doc. `build_run_manifest` (line 5) only copies `list(output_artifact_digests)` — it never computes, recomputes or verifies any digest, so a caller-forged digest string is accepted unchanged regardless of the bytes on disk (`tests/gate3/test_catalog.py` confirms fixtures live under `tests/gate3/fixtures/`, i.e. exactly the excluded level).

### 4.3 FR-08 persistence / staging

`src/gate3/runmanifest.py:7`: `(d/"run-manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True))` — plain truncating write into the final path; no `tempfile.mkstemp`, no `os.fsync`, no `os.replace`. Static confirmation: `fsync: False | os.replace: False | mkstemp: False | write_text: True` for `runmanifest.py`, `lease.py` and `run-gate3-suite.sh` alike.
`scripts/run-gate3-suite.sh:35` writes the *same* manifest a second time to a *different* path (`docs/gate3/run-manifest.json`) with the same non-atomic helper, while line 34 already persisted it under `docs/gate3/evidence/`. Two locations, one of which (`docs/gate3/run-manifest.json`) is not in the evidence directory consumed by receipt.
Staging: the only durable path recorded in the manifest is `resource_evidence_ref` (line 34 → `docs/gate3/evidence/lease-evidence.json`). `verification-report.json`, `container-measurement.json`, `discriminating-report*.json` and `receipt.json` — all of which `receipt.build_receipt` requires (receipt.py:31, 36) — are never named by the manifest and are absent from its value set. `docs/gate3/` does not exist in the pristine worktree, so no evidence is staged at all today.

### 4.4 FR-09 resource consistency

`src/gate3/receipt.py:31` loads the blob: `res,rr=load_persisted_json(resource_evidence_path,kind="RESOURCE_EVIDENCE")`.
`receipt.py:38` gate: `("RESOURCE_FAILURE", not isinstance(res,dict) or res.get("resource_failure") is None)`.
The only use of the resource artifact is that one `resource_failure` key. `observed_wall_clock_seconds`, `observed_peak_disk_mib`, `observed_max_heavy_children`, `configured_concurrency` and `ceilings` — all written by `lease.py:33` — are never read, compared against their own `ceilings`, or cross-checked. No recomputation exists anywhere in the repo.

### 4.5 FR-09 whole-suite timing

`scripts/run-gate3-suite.sh:26`: `ev=lease.evidence();complete=time.monotonic()-start`. `lease.evidence()` (`lease.py:27-34`) *writes* `lease-evidence.json` at that instant with `observed_wall_clock_seconds = self._released_at - self._acquired_at`.
`scripts/run-gate3-suite.sh:30`: `rr=run(phase_c,120);executed.append(phase_c)` — phase C (`test_suite_budget`) executes **after** the authoritative evidence blob is already persisted and after the lease context has exited. Line 27 appends an ad-hoc `complete` failure entry for the total, but `complete` is not persisted into the manifest (line 34) nor into the resource artifact; the resource artifact is frozen at line 26. Phase C also runs outside any `lease.heavy_child_enter()` (lines 18/23), so it is neither timed by the authoritative artifact nor counted for concurrency.

### 4.6 FR-09 lease ownership / stale recovery

`lease.py:4`: `_lock_path()` = `$TMPDIR/gate3-heavy-lease.lock` — a fixed global path in the shared system temp dir.
`lease.py:15`: `fd=os.open(str(_lock_path()),os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)` — creates an **empty** lock file; no pid, no attempt id, no timestamp, no evidence dir is written into it (verified: file content is `''`).
`lease.py:16`: on `FileExistsError` it raises `RuntimeError("lease held")` unconditionally — no staleness check, no pid liveness probe, no bounded retry.
`lease.py:18`: `__exit__` unlinks the lock; a killed process therefore leaves the lock forever.
Concurrency: `lease.py:20-21` only *counts* live heavy children (`_live`/`_max`); the ceiling verdict is computed in `evidence()` (lines 30-32). Nothing prevents `heavy_child_enter()` above 1 — the limit is post-hoc reporting, not admission control.
`lease.py:33` evidence keys: `observed_wall_clock_seconds`, `observed_peak_disk_mib`, `observed_max_heavy_children`, `configured_concurrency`, `ceilings`, `resource_failure` — no `owner_pid`, no `attempt_id`, no `run_id`, no lock path. Exact current behaviour asked in the brief: (a) inconsistent resource evidence → **accepted**, claimable; (b) ceiling violation → **not** detected when the values contradict `resource_failure=None`; (c) live lease → `RuntimeError("lease held")` (correct blocking, but with no attribution); (d) dead stale owner → `RuntimeError("lease held")` **forever**, never recovered.

### 4.7 `scripts/run-gate3-suite.sh` line by line (whole file, quoted)

```
1  #!/usr/bin/env bash
2  set -euo pipefail
3  PYTHONPATH=src python3 - <<'PY'
4  import hashlib,json,os,pathlib,subprocess,sys,tempfile,time
5  from gate3.lease import Lease,WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY
6  from gate3.runmanifest import build_run_manifest
7  ROOT=pathlib.Path.cwd();E=ROOT/'docs/gate3/evidence';A=pathlib.Path(tempfile.mkdtemp(prefix='gate3-artifacts-'));E.mkdir(parents=True,exist_ok=True)
8  mods=sorted(p.stem for p in (ROOT/'tests/gate3').glob('test_*.py'));phase_a='test_lease';phase_c='test_suite_budget';fails=[];executed=[];start=time.monotonic()
9  def run(m,timeout):return subprocess.run([sys.executable,'-m','unittest',f'tests.gate3.{m}','-q'],env={**os.environ,'PYTHONPATH':'src','GATE3_ARTIFACT_ROOT':str(A)},text=True,capture_output=True,timeout=max(.1,timeout))
10 r=run(phase_a,120);executed.append(phase_a)
11 if r.returncode:fails.append({'module':phase_a,'phase':'A','kind':'FAILED','stderr':r.stderr[-1000:]})
12 lease=Lease(evidence_dir=str(E),watched_dir=str(A))
13 with lease:
14  for m in mods:
15   if m in (phase_a,phase_c):continue
16   remaining=WALL_CLOCK_CEILING_SECONDS-(time.monotonic()-start)
17   if remaining<=0:lease.mark_resource_failure('WALL_CLOCK_EXCEEDED');fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
18   lease.heavy_child_enter()
19   try:
20    rr=run(m,remaining);executed.append(m)
21   except subprocess.TimeoutExpired:
22    lease.mark_resource_failure('WALL_CLOCK_EXCEEDED');fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
23   finally:lease.heavy_child_exit()
24   if rr.returncode:fails.append({'module':m,'phase':'B','kind':'FAILED','stderr':rr.stderr[-1000:]})
25   lease.sample_disk()
26 ev=lease.evidence();complete=time.monotonic()-start
27 if complete>WALL_CLOCK_CEILING_SECONDS:fails.append({'phase':'all','kind':'WALL_CLOCK_EXCEEDED'})
28 if (ev.get('observed_peak_disk_mib') or 0)>DISK_CEILING_MIB:fails.append({'phase':'all','kind':'DISK_EXCEEDED'})
29 if (ev.get('observed_max_heavy_children') or 0)>MAX_CONCURRENCY:fails.append({'phase':'all','kind':'CONCURRENCY_EXCEEDED'})
30 rr=run(phase_c,120);executed.append(phase_c)
31 if rr.returncode:fails.append({'module':phase_c,'phase':'C','kind':'FAILED','stderr':rr.stderr[-1000:]})
32 def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
33 outputs=sorted(f'{p.as_posix()}:{sha(p)}' for d in ('src/gate3','tests/gate3','schemas/gate3') for p in pathlib.Path(d).glob('*') if p.is_file())
34 m=build_run_manifest(run_id='gate3-synthetic-implementation',attempt_id='sandbox-linux',idempotency_key='sandbox-linux',input_revision_refs=[],policy_decision_refs=[],profile_config_digests=[],tool_runtime_observations={'python':sys.version.split()[0],'platform':sys.platform,'modules_executed':len(executed)},output_artifact_digests=outputs,failures=fails,resource_evidence_ref=str(E/'lease-evidence.json'),out_dir=str(E))
35 pathlib.Path('docs/gate3/run-manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True))
36 print(json.dumps({'modules_executed':len(executed),'modules_expected':len(mods),'complete_suite_wall_clock_seconds':complete,'resource':ev,'failures':fails},indent=2));sys.exit(1 if fails else 0)
37 PY
```

Facts derived: phase A (line 10) runs *outside* the lease and outside `executed`-order enforcement; phase B is the 36 non-A/non-C modules (38 `test_*.py` exist); phase C (line 30) is untimed/untracked by the authoritative artifact; `start` (line 8) is the only clock and `complete` (line 26) is not persisted; the manifest is persisted twice (34/35); `input_revision_refs`, `policy_decision_refs`, `profile_config_digests` are hard-coded empty lists; exit code is derived from `fails`, which is regenerated independently of the persisted manifest.

## 5 Gap analysis

| # | FR | Authority requirement | Observed | Gap |
| --- | --- | --- | --- | --- |
| G1 | FR-08 | repeated runs have distinct attempts | constant `'sandbox-linux'`; byte-identical manifest bytes across runs (empirically proven, §6) | no per-run identity source; schema `additionalProperties:false` blocks adding one ⇒ needs FR-10 coordination |
| G2 | FR-08 | separate idempotency | two fields, one constant value; no distinct semantic (e.g. logical run key) | must be a logical key stable across attempts, and must not equal attempt |
| G3 | FR-08 | complete load-bearing digest inventory; any mutation changes/fails inventory | top-level non-recursive glob; `scripts/**` and `**/fixtures/**` unhashed; digest list is caller-supplied and never verified | inventory must be derived recursively from a declared load-bearing surface set, and the persisted manifest must carry a recomputable digest |
| G4 | FR-08 | atomic persistence | `write_text` on final path; torn write leaves an unparseable `run-manifest.json` (empirically proven) | adopt B `persist_run_manifest` (temp + fsync + `os.replace`) with digest-recompute coverage |
| G5 | FR-08 | durable evidence staging; fresh process resolves artifacts | only `resource_evidence_ref`; receipt's verifier/measurement/discriminating/receipt paths unnamed; `docs/gate3/` absent | adopt B `durable_artifact_paths` and have the *authoritative runner* emit the staging set (B's utility alone is not evidence) |
| G6 | FR-09 | resource consistency recomputed | `receipt.py:38` reads only `resource_failure`; observed values never compared to `ceilings` | add recompute-from-observed-evidence validator and wire its verdict into the resource gate |
| G7 | FR-09 | ceiling violations become negative evidence | honest chain + `wall=9999/disk=9000/failure=None` ⇒ `m3_would_be_claimable=True`, `evidence_errors==[]` (empirically proven) | a violation must force a non-null failure verdict / block |
| G8 | FR-09 | whole-suite timing incl. final phase | `evidence()` persisted at line 26; phase C at line 30 outside lease | move authoritative close after final phase; keep phase-C timing inside lease accounting |
| G9 | FR-09 | lease records ownership/attempt | lock file empty; `lease-evidence.json` has no owner/attempt keys (empirically proven) | record pid/host/run/attempt/acquired-at in lock + evidence |
| G10 | FR-09 | bounded stale-owner recovery, concurrency=1 | dead-owner lock ⇒ permanent `RuntimeError("lease held")` (empirically proven) | bounded liveness probe + atomic re-acquisition; live owner must still block |
| G11 | FR-09 | concurrency 1 | admission is a counter, ceiling enforced only post-hoc in `evidence()` | recovery must re-use the same O_EXCL primitive so two recoverers cannot both win |

## 6 RED test design (with OBSERVED failure text)

All probes are throwaway files under `/tmp/l06probe/` (nothing written inside the worktree). Command form: `cd <worktree> && PYTHONPATH=src python3 /tmp/l06probe/<probe>.py`. Base SHA for every observation: `ce4208037ea50c04984562f5e91af4e64a9f2ae2`.

### FR-08

**R-08-1 — repeated attempt identity** · target `tests/gate3/test_runmanifest.py::TestRunManifestIdentity::test_repeated_runs_have_distinct_attempts_and_manifest_bytes`
Setup: `build_run_manifest(run_id='r',attempt_id=<runner-supplied>,idempotency_key='k',out_dir=tmp)` twice, reading `(tmp/'run-manifest.json').read_bytes()` after each.
Assertion: `assertNotEqual(a['attempt_id'],b['attempt_id'])` and `assertNotEqual(bytes1,bytes2)`; `assertEqual(a['idempotency_key'],b['idempotency_key'])`.
Pre-fix failure mode: identity is a caller constant; manifest bytes are byte-identical.
OBSERVED:
```
FAIL: test_repeated_runs_have_distinct_attempts
AssertionError: 'sandbox-linux' == 'sandbox-linux'
FAIL: test_repeated_runs_have_distinct_run_manifest_digest
AssertionError: b'{\n  "NOT_OBSERVED": [...],\n  "attempt_id": "sandbox-linux", ... }' == b'{...same bytes...}'
Ran 2 tests in 0.002s
FAILED (failures=2)
```

**R-08-2 — incomplete digest inventory** · target `tests/gate3/test_runmanifest.py::TestDigestInventory::test_inventory_covers_scripts_and_nested_fixtures`
Setup: reproduce the runner expression from `run-gate3-suite.sh:33`; require presence of `scripts/run-gate3-suite.sh`, `scripts/make-gate3-receipt.py`, `tests/gate3/fixtures/catalog.json`, `src/gate3/runmanifest.py`, `schemas/gate3/run_manifest.json`.
Assertion: `assertEqual(sorted(required-covered),[])`.
Pre-fix failure mode: top-level glob only.
OBSERVED:
```
FAIL: test_digest_inventory_covers_scripts_and_nested_surfaces
AssertionError: Lists differ: ['scripts/make-gate3-receipt.py', 'scripts/run-gate3-suite.sh', 'tests/gate3/fixtures/catalog.json'] != []
```

**R-08-3 — caller-forged digest accepted** · target `tests/gate3/test_runmanifest.py::TestDigestInventory::test_caller_supplied_digest_is_recomputed_or_rejected`
Setup: `output_artifact_digests=['src/gate3/runmanifest.py:'+'0'*64]` (wrong digest for real bytes).
Assertion: forged entry must not appear verbatim (recompute or fail closed).
Pre-fix failure mode: verbatim passthrough.
OBSERVED:
```
AssertionError: 'src/gate3/runmanifest.py:0000...0000' unexpectedly found in ['src/gate3/runmanifest.py:0000...0000']
```

**R-08-4 — non-atomic persistence / torn target** · target `tests/gate3/test_runmanifest.py::TestAtomicPersistence::test_persisted_manifest_digest_recomputes_and_no_partial_target_survives`
Setup: inject a torn write into the final path then raise mid-persist; a *fresh* process then `json.loads()` the target.
Assertion: `assertFalse(tgt.exists())` (or target parses) and a separately published manifest digest equals `sha256(target bytes)`.
Pre-fix failure mode: final path is opened/truncated directly; crash leaves unparseable JSON.
OBSERVED:
```
TORN .../run-manifest.json True
caught crash mid-persist
exists= True
bytes= b'{\n  "NOT_OBSERVED": [\n    "real-media ex'
UNPARSEABLE: JSONDecodeError
```

**R-08-5 — staging set completeness / fresh-process resolution** · target `tests/gate3/test_runmanifest.py::TestDurableStaging::test_manifest_resolves_all_receipt_evidence_paths`
Setup: build a manifest with the runner's real `resource_evidence_ref`; a fresh process parses `run-manifest.json` and resolves every `.json` string value plus the receipt-required sibling artifacts.
Assertion: `assertIn(verification-report.json, refs)` and `assertEqual(unresolved,[])`.
Pre-fix failure mode: only one ref exists.
OBSERVED:
```
FAIL: test_staging_set_covers_all_receipt_evidence_paths
AssertionError: Lists differ: ['docs/gate3/evidence/container-measurement.json', 'docs/gate3/evidence/verification-report.json', 'docs/gate3/run-manifest.json'] != []
FAIL: test_fresh_process_resolves_all_receipt_artifact_paths
AssertionError: '.../evidence/verification-report.json' not found in ['.../evidence/lease-evidence.json']
```

### FR-09

**R-09-1 — inconsistent resource JSON blocks** · target `tests/gate3/test_receipt.py::TestResourceConsistency::test_self_inconsistent_resource_json_blocks`
Setup: full honest receipt chain (fixture → refine → verify → measurement → discriminating report), then write `resource.json` = honest shape but `observed_wall_clock_seconds=9999, observed_peak_disk_mib=9000, resource_failure=None`.
Assertion: `assertIn('RESOURCE_EVIDENCE_INCONSISTENT', rc['evidence_errors'])` and `assertFalse(rc['m3_would_be_claimable'])`.
Pre-fix failure mode: only `resource_failure` is read; honest-baseline probe confirms the chain is otherwise claimable.
OBSERVED:
```
test_honest_chain_is_claimable_baseline ... ok
FAIL: test_self_inconsistent_resource_json_blocks
AssertionError: 'RESOURCE_EVIDENCE_INCONSISTENT' not found in []
FAIL: test_contradictory_resource_failure_field_blocks
AssertionError: True is not false
```

**R-09-2 — ceiling violation is negative evidence** · target `tests/gate3/test_receipt.py::TestResourceConsistency::test_ceiling_violation_is_negative_evidence`
Setup: same honest chain, `observed_wall_clock_seconds=9999` (ceiling 300) with `resource_failure=None`.
Assertion: `assertEqual(rc['m3_blocked_by'],'RESOURCE_FAILURE')`.
Pre-fix failure mode: contradiction is invisible.
OBSERVED: `AssertionError: None != 'RESOURCE_FAILURE'`

**R-09-3 — authoritative timing includes the final phase** · target `tests/gate3/test_suite_budget.py::TSuiteBudget::test_authoritative_timing_covers_final_phase`
Setup: read `scripts/run-gate3-suite.sh` and the persisted `docs/gate3/evidence/lease-evidence.json` after an authoritative run; assert (i) the last `run(phase_c,...)` call site precedes the `lease.evidence()`/authoritative close, and (ii) the persisted artifact's wall clock ≥ end of phase C (e.g. lease evidence records a `phases` list / `suite_completed_at` after phase C). Behavioural variant: run the suite with `GATE3_ARTIFACT_ROOT` pointing under `/tmp` and compare `lease-evidence.json.observed_wall_clock_seconds` against the printed `complete_suite_wall_clock_seconds` (they must not differ by the phase-C duration).
Pre-fix failure mode: `evidence()` at line 26, phase C at line 30 ⇒ phase C outside both timing and concurrency accounting.
Static proof (no repo write): `sed -n '26,31p' scripts/run-gate3-suite.sh` shows line 26 `ev=lease.evidence();complete=...` then line 30 `rr=run(phase_c,120)`.

**R-09-4 — live lease blocks** · target `tests/gate3/test_lease.py::TestLeaseOwnership::test_live_owner_blocks_concurrency_one`
Setup: nested `Lease` contexts on the same lock path.
Assertion: inner `__enter__` raises `RuntimeError`; the lock file content names the *outer* owner pid/attempt.
Pre-fix: blocking already works (probe `test_live_owner_blocks_and_records_identity ... ok`), but attribution does not (R-09-5). This test must stay green — it is the concurrency=1 guard against over-eager recovery.

**R-09-5 — dead stale owner recovers deterministically, and ownership is recorded** · target `tests/gate3/test_lease.py::TestLeaseOwnership::test_dead_stale_owner_lock_recovers_deterministically` + `test_lock_records_owner_and_attempt_identity` + `test_lease_evidence_names_owner_and_attempt`
Setup: pre-write the lock with `{'owner_pid': <dead pid>, 'attempt_id': 'dead', 'acquired_at': <far past>}` (or spawn+kill a child holding it); then `with Lease(...)` must acquire. Second assertion: lock JSON has non-empty `owner_pid` and `attempt_id`; third: `Lease.evidence()` includes `owner_pid`/`attempt_id`/`lock_path`.
Pre-fix failure mode: unconditional `RuntimeError("lease held")`; empty lock file.
OBSERVED:
```
FAIL: test_dead_stale_owner_lock_recovers
AssertionError: False is not true : dead stale owner lock is never recovered
FAIL: test_lock_file_records_owner_and_attempt_identity
AssertionError: None is not true : lock file carries no owner identity: ''
FAIL: test_lease_evidence_has_no_owner_or_attempt_fields
AssertionError: 'owner_pid' not found in {'observed_wall_clock_seconds': 2.22e-05, 'observed_peak_disk_mib': 0.0, 'observed_max_heavy_children': None, 'configured_concurrency': 1, 'ceilings': {...}, 'resource_failure': None}
Ran 4 tests in 0.002s
FAILED (failures=3)
```

Regression constraint for all FR-09 recovery tests: recovery must be attempted only under the same `O_CREAT|O_EXCL` creation primitive so two simultaneous recoverers cannot both acquire; concurrency=1 must remain provable by R-09-4.

## 7 Write-collision file list

Root must reserve the following — these files are shared between FR-08/FR-09 and other FRs, so no two child writers may own them.

### `scripts/run-gate3-suite.sh` (37 lines; FR-08 + FR-09 both, and FR-07 transitively)

| Lines | Current content | Colliding FRs |
| --- | --- | --- |
| 5-6 | `from gate3.lease import ...` / `from gate3.runmanifest import build_run_manifest` | FR-09 and FR-08 both extend these imports (B helper import lands here) |
| 7-8 | `E`/`A` paths, `mods`, `phase_a`/`phase_c`, `start` | FR-08 (manifest output path/staging root) + FR-09 (authoritative clock start, phase list) |
| 10-11 | phase A run outside lease | FR-09 (timing/enforcement scope) |
| 12-13 | `Lease(evidence_dir=E, watched_dir=A)` / `with lease:` | FR-09 (ownership/attempt wiring) |
| 16-17, 21-22 | `remaining`/`mark_resource_failure('WALL_CLOCK_EXCEEDED')` | FR-09 |
| 18-23 | `heavy_child_enter`/`heavy_child_exit` | FR-09 (concurrency accounting) |
| **26** | `ev=lease.evidence();complete=time.monotonic()-start` | **FR-09 authoritative-timing defect point** — close must move past phase C |
| 27-29 | `complete`/disk/concurrency post-checks | FR-09 (and FR-07 if receipt consumes suite verdict) |
| **30-31** | `rr=run(phase_c,120)` | **FR-09 timing/tracking gap point** |
| **32-33** | `sha()` + `outputs=...glob('*')` | **FR-08 digest-inventory defect point** |
| **34** | `build_run_manifest(...)` — hard-coded `attempt_id`/`idempotency_key`, empty `input_revision_refs`/`policy_decision_refs`/`profile_config_digests`, single `resource_evidence_ref` | **FR-08 identity + staging defect point**; also FR-07 (manifest must name candidate/run immutable) and FR-10 (schema shape) |
| **35** | duplicate write to `docs/gate3/run-manifest.json` | FR-08 (should go through B primitive) + FR-07 (receipt reads a manifest path) |
| 36 | summary print incl. `complete_suite_wall_clock_seconds` | FR-08 final-phase inclusion + FR-09 |
| 37 | `PY` heredoc terminator | any structural edit |

### `src/gate3/receipt.py` (46 lines; FR-07 owns this file)

| Lines | Current content | Colliding FRs |
| --- | --- | --- |
| 30 | `build_receipt(... resource_evidence_path=None ...)` signature | FR-09 adds recompute wiring; FR-07 adds manifest/exact-run params |
| **31** | `res,rr=load_persisted_json(resource_evidence_path,kind="RESOURCE_EVIDENCE")` | **FR-09 (recompute hook) + FR-07 (attribution)** |
| 37 | `errors=re+me+rr+ae+de+disc_errors` | FR-09 (new inconsistency errors join the list); FR-07 |
| **38** | `gates=[...("RESOURCE_FAILURE", not isinstance(res,dict) or res.get("resource_failure") is None)...]` | **FR-09 (replace/augment resource gate) + FR-07 (gate tuple is FR-07's claimability surface)** |
| 43-45 | receipt dict incl. `resource_evidence_ref`/`_digest`, `suite_command`, `tests_passed`, `m3_blocked_by` | FR-07 primarily; FR-09 adds recomputed resource fields; FR-08 adds manifest digest/attempt identity |

Other collisions: `src/gate3/lease.py` is exclusively FR-09; `src/gate3/runmanifest.py` exclusively FR-08; `schemas/gate3/run_manifest.json` is FR-08 but gated by FR-10 (`additionalProperties:false`, and FR-10 "must reflect repaired record shapes from FR-03/04/06/08/11/14"); `tests/gate3/test_lease.py` FR-09; `tests/gate3/test_suite_budget.py` FR-09 but its `test_runner_exists` assertions touch the FR-08 runner; `tests/gate3/test_catalog.py` currently touches only fixtures and is the natural host for the fixtures-inventory proof; `tests/gate3/test_receipt.py` is FR-07-owned and must be reserved jointly with FR-09 before any resource-gate test lands there. **Recommendation:** FR-08 and FR-09 are not separable into two concurrent writers on this path set — the runner and `receipt.py` lines 26-38 must be owned by a single writer, with the other lane restricted to memo/design.

## 8 Candidate-B DIRECT extraction (verbatim)

Both primitives live in `src/gate3_challenger_b/runmanifest.py` at `5a983d1487a879751b594fb59d53a317614d8092` (module docstring "Durable run-manifest persistence helpers for Challenger B"). `git diff 50fa5834... 5a983d14... -- src/gate3 tests/gate3 schemas/gate3` is **empty** (0 lines) — B's work is entirely under `src/gate3_challenger_b/` and `tests/gate3_challenger_b/`, so there is no A-path conflict to reconcile; adoption is a fresh port into A's host.

**(1) Atomic persistence primitive — DIRECT, adopt as primitive; digest-recompute coverage must be added.**

File: `src/gate3_challenger_b/runmanifest.py`, lines 11-29:
```python
def persist_run_manifest(manifest: dict, path: str | Path) -> str:
    """Atomically persist canonical JSON and return the digest of the persisted bytes."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=target.name + ".", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    return hashlib.sha256(target.read_bytes()).hexdigest()
```

**(2) Durable-artifact-path helper — DIRECT, adopt as primitive; becomes evidence only once the authoritative runner consumes it.**

File: `src/gate3_challenger_b/runmanifest.py`, lines 32-42:
```python
def durable_artifact_paths(run_manifest_path: str | Path, evidence_paths) -> list[str]:
    """Return the explicit staging set, with the run manifest load-bearing and first."""
    manifest = str(run_manifest_path)
    seen = {manifest}
    out = [manifest]
    for p in evidence_paths:
        s = str(p)
        if s not in seen:
            out.append(s)
            seen.add(s)
    return out
```

B's own test (`tests/gate3_challenger_b/test_runmanifest.py`) asserts only: persisted file parses back equal; `len(digest) == 64`; staging set has the manifest first and contains the verification report. B does **not** recompute the digest from independent bytes, does not test torn-write/crash, and does not test a fresh-process resolution of every receipt-required path.

**Adaptation needed to wire to Candidate A's host:**
1. Drop the `gate3_challenger_b` namespace; land both helpers inside A's `src/gate3/runmanifest.py` (FR-08-owned) with A's compact style, or a new FR-08-owned module.
2. `persist_run_manifest` returns a digest but A's manifest dict must *carry* it and the schema must permit it — blocked by `schemas/gate3/run_manifest.json:3 additionalProperties:false`. Coordinate with FR-10 (reconciliation: "FR-10 must reflect repaired record shapes from ... FR-08").
3. Replace `runmanifest.py:7`'s inline `write_text` and `run-gate3-suite.sh:35`'s second `write_text` with the primitive so there is one atomic writer and one authoritative location.
4. Add the digest-recompute RED/GREEN test the matrix requires (R-08-4): independent read-back `sha256` must equal the returned/persisted digest, and a torn write must leave no partial target. Note the helper currently *returns* the digest after `os.replace` (it doesn't fsync the directory), so the test should also cover the "target absent ⇒ raise, never return a digest" path.
5. `durable_artifact_paths` must be invoked by the authoritative runner with the real receipt evidence set (`lease-evidence.json`, `verification-report.json`, `container-measurement.json`, `discriminating-report*.json`, `receipt.json`, plus the manifest itself); the returned list must be persisted into the manifest (schema/FR-10 coordination) so a fresh process can resolve it. Until `run-gate3-suite.sh` consumes it, it is utility-only and produces no authority (explicit matrix constraint).
6. Input validation: `evidence_paths` is untyped and accepts `None`/non-iterables; A's style elsewhere fails closed, so a str/None guard should be added with a test.

## 9 Risks / NOT_OBSERVED

- `NOT_OBSERVED`: the authoritative runner has never been executed in this worktree (`docs/gate3/` does not exist), so all runner observations are static line analysis plus isolated re-implementations of lines 33-35 under `/tmp`; no end-to-end timing measurement of the real suite was taken (would violate the lane's read-only/artifact-free constraint).
- `NOT_OBSERVED`: cross-platform stale-lock semantics (macOS vs Linux `/tmp` mount, pid reuse) were not measured; the recovery design must specify the bounded rule (dead pid **or** age > ceiling, re-acquire via `O_EXCL`) rather than "try twice".
- `NOT_OBSERVED`: Python 3.14.7 compatibility of `os.fsync`/`os.replace` in B's primitive was not run here (local interpreter differs); reconciliation line 467 defers this to the runtime matrix.
- Risk: `additionalProperties:false` on the run-manifest schema means FR-08's identity/digest/staging fields are unlandable without FR-10; sequencing must be FR-10 shape + FR-08 content, or a coordinated single writer.
- Risk: the runner writes the manifest twice (lines 34 and 35) to different paths; if FR-07 binds receipt to one path while FR-08 deduplicates to the other, claimability silently breaks. Root must fix exactly one authoritative manifest path.
- Risk: moving `lease.evidence()` after phase C changes the meaning of the 300 s ceiling (phase C now consumes budget); the wall-clock design must state whether phase C is inside the authoritative ceiling (authority says "whole suite", so yes) and adjust per-phase timeouts accordingly.
- Risk: stale-lease recovery is the one change that can violate concurrency=1 if implemented loosely; R-09-4 must be preserved as a hard guard.
- Claim scope: no production/test/schema/script file was modified; no network; no nested delegation; this memo is the only artifact.

## 10 Handoff

- Status: discovery complete; 10 RED designs specified, 8 empirically proven failing at base SHA `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (R-08-1..5, R-09-1,2,5; R-09-3 static-proven; R-09-4 already green and must stay green).
- Candidate-B DIRECT primitives extracted verbatim: `persist_run_manifest()` **yes**; `durable_artifact_paths()` **yes**; both DIRECT-as-primitives only, with digest-recompute coverage added and runner consumption required before they count as evidence.
- Critical collision: `scripts/run-gate3-suite.sh` lines **26, 30-35** and `src/gate3/receipt.py` lines **31, 37-38** are shared between FR-08, FR-09 and FR-07. Reserve one writer for those hunks; do not schedule FR-08 and FR-09 as concurrent writers.
- Suggested integration order: FR-10 schema shape → FR-08 identity/digest/atomic-persist/staging → FR-09 lease ownership/recovery + timing close move + receipt recompute → FR-07 claimability closure (per contract §6).
- Verdict: **FR-08 and FR-09 both confirmed STATIC_REPAIR_REQUIRED at base SHA; no counter-evidence found that either is already satisfied.**
