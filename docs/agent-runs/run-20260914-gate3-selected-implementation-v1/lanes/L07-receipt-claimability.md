# L07 — FR-07 Exact receipt candidate/run/suite/evidence binding

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L07-receipt-claimability` |
| Mode | READ-ONLY discovery (no production/test/schema/script edit; memo is the only write) |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L07-receipt-claimability` |
| Branch | `disc/L07-receipt-claimability` |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |
| FR scope | FR-07 (BLOCKER) |
| Candidate-B evidence | `origin/experiment/gate3-challenger-b-v1` @ `5a983d1487a879751b594fb59d53a317614d8092` (parent `50fa58344c77188cb240b77e49a7c974c6a5b2cc`), inspected read-only via the gate3 checkout |

Verified at entry: `git rev-parse HEAD` = base SHA; `git status --porcelain` empty; branch correct.
No nested delegation, no network, no repo writes. All probes ran as throwaway files under `/tmp`.

## 2. Scope / question

Decide whether FR-07's receipt currently binds completeness/success to an **exact persisted run
manifest for the exact selected candidate/attempt**. For each named attack (wrong SHA, fake pass
count, missing/mismatched manifest, absent measurement path, tampered strings/digests, exact B2
wrong-byte attack) state fail-closed or not, with file:line and observed evidence. Produce RED test
designs, classify Candidate-B receipt material ADAPT / TEST_ONLY / REJECT, and flag FR-07's
dependency block on FR-06/08/09/10/14/15.

## 3. Authority read

Execution contract FR-07 (`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94`), verbatim:

> ### FR-07 — Exact receipt candidate/run/suite/evidence binding
> **Severity:** BLOCKER
> **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.
> **Required result:** receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives completeness/success from attributable evidence.
> **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

Section 6 binding line (`:166`): "FR-06/08/09/10/14/15 precede final FR-07 claimability closure."

Candidate-B rows (`:151-156`), binding:

> | B2 implementation as parallel authority | REJECT | do not introduce a second canonical B2 authority path |
> | B2 adversarial matrix | TEST_ONLY | supplement A's stronger normative historical regression |
> | receipt digest/subject/observation/stream checks | ADAPT | place behind full attestation and exact run/candidate binding |

Reconciliation FR-07 (`.../reference/FINAL_RECONCILIATION.79b8b526.md:253-263`) adds: root defect is
"receipt trusts caller `candidate_sha`, pass count and summary fields instead of authoritative
persisted run evidence"; remedy must "reject `UNBOUND`, mismatched SHA/run, arbitrary pass scalars,
absent evidence or contradictory persisted digests"; "Retain Candidate A's exact historical
wrong-byte regression as normative." Reconciliation `:136` records the state as
"caller SHA/pass-count false-GREEN path exists | `STATIC_REPAIR_REQUIRED`".

## 4. Observed current behavior

`src/gate3/receipt.py` is 46 lines. `build_receipt` (`:30`) has **no run-manifest parameter**:

```
receipt.py:30  def build_receipt(*,candidate_sha,suite_command,passed,verifier_report_path=None,
               container_measurement_path=None,resource_evidence_path=None,subject_ref=None,
               discriminating_report_path=None,expected_verifier_attempt_id=None,
               control_container_path=None,fixture_container_path=None,out_dir=None,
               gate0_suite_executed=False):
```

The signature, dumped empirically (`inspect.signature`), contains exactly:
`candidate_sha, container_measurement_path, control_container_path, discriminating_report_path,
expected_verifier_attempt_id, fixture_container_path, gate0_suite_executed, out_dir, passed,
resource_evidence_path, subject_ref, suite_command, verifier_report_path`.
There is **no** `run_manifest_path`, `run_id`, `attempt_id`, `manifest_digest` or suite-execution set.

Success is decided by a literal caller-scalar predicate list (`receipt.py:38`):

```
receipt.py:38  gates=[("NO_VERIFIER_REPORT",isinstance(report,dict) and not re),
               ("NO_CONTAINER_MEASUREMENT",isinstance(meas,dict) and not me),
               ("NO_RESOURCE_EVIDENCE",isinstance(res,dict) and not rr),
               ("RESOURCE_FAILURE",not isinstance(res,dict) or res.get("resource_failure") is None),
               ("NO_TESTS_PASSED",passed>0),
               ("VERIFIER_REPORT_INVALID",att is not None),
               ("NO_DISCRIMINATING_VFR",disc_ok)]
receipt.py:39  blocked=next((n for n,ok in gates if not ok),None)
receipt.py:43  r={"candidate_sha":candidate_sha,"suite_command":suite_command,
               "tests_passed":passed, ... "m3_would_be_claimable":blocked is None, ...}
```

So `candidate_sha` is echoed verbatim into the record and **never compared to any measured or
persisted identity**; `passed>0` is the whole suite-completeness rule; `suite_command` is an
unexecuted caller string. `container_source_sha256` (`:32`) is read from the **persisted
measurement file**, not re-derived from container bytes at receipt time:

```
receipt.py:31  report,re=load_persisted_json(verifier_report_path,...);meas,me=load_persisted_json(container_measurement_path,...)
receipt.py:32  measured_sha=meas.get("source_bytes_sha256") if isinstance(meas,dict) else None;stream=meas.get("stream_index") ...
receipt.py:33  att,ae=verify_verifier_report(report,subject_ref=subject_ref,
               source_content_digest=measured_sha,stream_index=stream) ...
```

`runmanifest.py:4-7` can build/persist `<out_dir>/run-manifest.json`, and
`scripts/run-gate3-suite.sh:34-35` does persist one at `docs/gate3/run-manifest.json` — but
`receipt.py` never reads it. `docs/gate3/` contains no durable receipt/manifest artifacts today
(`ls docs/gate3/` → empty; `grep -rn build_receipt src scripts tests` → only `receipt.py`,
`scripts/make-gate3-receipt.py`, `tests/gate3/test_receipt.py`). There is **no**
`schemas/gate3/receipt.json`; the receipt record is schema-unvalidated.

### Empirical fail-closed matrix

Command: `cd <worktree> && PYTHONPATH=src python3 /tmp/l07_probe/probe_receipt.py`
(throwaway probe, never committed; builds an honest persisted chain then mutates one axis).

| # | Attack | Verdict today | Observed |
| --- | --- | --- | --- |
| 0 | honest baseline | claimable (correct) | `m3_would_be_claimable = True`, errors `[]` |
| 1 | **wrong selected SHA** `'0'*40` | **NOT fail-closed** | `m3_would_be_claimable = True`, `blocked_by = None`, `candidate_sha = 0000…0000` |
| 1b | **`candidate_sha='UNBOUND'`** | **NOT fail-closed** | `m3_would_be_claimable = True`, `blocked_by = None` |
| 2 | **fake pass count** `10**6`, zero tests run | **NOT fail-closed** | `True`, `tests_passed = 1000000` |
| 3 | **missing/mismatched manifest** | **NOT fail-closed (interface absent)** | `TypeError: build_receipt() got an unexpected keyword argument 'run_manifest_path'` |
| 4 | absent measurement path | fail-closed | `False`, `blocked_by = NO_CONTAINER_MEASUREMENT`, `['CONTAINER_MEASUREMENT_FILE_ABSENT','VERIFIER_REPORT_INVALID']` |
| 5 | contradictory digest, measurement tampered only | fail-closed | `False`, `blocked_by = VERIFIER_REPORT_INVALID`, `['NAMED_INPUT_DIGEST_MISMATCH']` |
| 6 | **self-consistent forged attestation + measurement** | **NOT fail-closed** | `True`, `blocked_by = None`, errors `[]` |
| 7 | tampered VFR strings | fail-closed | `False`, `NO_DISCRIMINATING_VFR`, `['REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT','REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT']` |
| 8 | **exact B2 wrong-byte via receipt** | fail-closed | `False`, `NO_DISCRIMINATING_VFR`, `['REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT','MEASURED_FIXTURE_IS_NOT_VFR']` |
| 9 | **B2 report reused with attempt binding omitted** | **NOT fail-closed** | `True` with `expected_verifier_attempt_id=None` |
| 10 | **self-inconsistent resource evidence** (wall 9999 s, disk 9999 MiB, 7 heavy children, `resource_failure: null`) | **NOT fail-closed** | `True`, `blocked_by = None` |
| 11 | absent resource path | fail-closed | `False`, `NO_RESOURCE_EVIDENCE`, `['RESOURCE_EVIDENCE_FILE_ABSENT']` |

Production-shaped entry point (`scripts/make-gate3-receipt.py`, invoked from a `/tmp` cwd with only
`src` symlinked so no repo file was written), `--candidate-sha UNBOUND --passed 1`:

```
{
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "evidence_errors": []
}
EXIT_CODE=0
```
and it wrote `# Gate-3 implementation receipt / - m3_would_be_claimable: True`. The script's
`--candidate-sha` default is literally `'UNBOUND'` (`scripts/make-gate3-receipt.py:14`) and
`--passed` defaults to `0`; `--passed 1` is enough for a claimable receipt with no manifest, no
suite execution and no run identity. `scripts/make-gate3-receipt.py:16-17` guards only
`lease-evidence.json` existence, not a run manifest.

Focused regression baseline is currently green (all pre-existing tests, so FR-07 RED tests must be
*new*): `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt tests.gate3.test_m3_discriminating_vfr tests.gate3.test_verify tests.gate3.test_m3_end_to_end -v`
→ `Ran 11 tests … OK`.

## 5. Gap analysis

1. **No manifest consumption at all.** FR-07's "consumes exact persisted run manifest for exact
   selected candidate/attempt" is unimplemented: the manifest is produced
   (`run-gate3-suite.sh:34-35`) and ignored. `candidate_sha`, `suite_command`, `passed` and
   `expected_verifier_attempt_id` are caller scalars; `candidate_sha`/`suite_command` are never
   validated (no commit-reachability, format, or digest check).
2. **Completeness/success is not derived from attributable evidence.** `passed>0` is the only
   suite rule; there is no `modules_executed == modules_expected` check, no failures list, no
   suite output digest. `run-gate3-suite.sh:36` computes exactly those (`modules_expected`,
   `failures`) but the receipt never sees them.
3. **Measurement/attestation trust is file-trust, not byte-trust.** The receipt compares the
   verifier attestation's `named_input_digest` against the *persisted measurement file's*
   `source_bytes_sha256`; neither is re-derived from named container bytes inside
   `build_receipt`. A matched tamper of both files (probe 6) yields an authoritative-looking
   claimable receipt. This is precisely the "contradictory persisted digests" clause, and it is
   only half-closed (one-sided tamper is caught).
4. **B2 evidence is not bound to the selected run/candidate.** `discriminating_report_path`,
   `control_container_path`, `fixture_container_path` and `expected_verifier_attempt_id` are all
   caller-supplied; omitting the attempt id (probe 9) disables the only attempt check
   (`discriminating.py:50`). The B2 wrong-byte *classification* attack is caught (probe 8) because
   `verify_discriminating_report` re-measures named bytes — but nothing ties those bytes, or the
   report, to the selected candidate/run/manifest, so honest B2 evidence from a different run is
   reusable. That is the FR-07 "B2 has not yet been proven through the final production-shaped
   receipt path" defect.
5. **Resource evidence is trusted.** Probe 10 confirms reconciliation FR-09's root defect
   ("receipt can trust inconsistent `resource_failure`"): no recomputation of
   wall/disk/concurrency consistency, and the gate at `receipt.py:38` only asks whether the
   `resource_failure` key is `None`.
6. **No receipt schema, no manifest self-digest binding.** `schemas/gate3/run_manifest.json` has no
   digest-of-manifest field and marks `resource_evidence_ref`, `declared_determinism_scope` and
   `NOT_OBSERVED` optional. A receipt cannot cite "the manifest bytes I consumed".
7. **Weak existing test.** `tests/gate3/test_receipt.py:15-16` `test_no_boolean_authority` asserts
   `TypeError` for an *unknown keyword* `discriminating_vfr_passed`; it passes because Python
   rejects any unexpected kwarg, not because boolean authority is rejected. It carries no FR-07
   load and must not be cited as evidence of a closed authority path.

Exact evidence references FR-07 requires versus the current shape:

| Required (FR-07 + contract §6/§11) | Present today |
| --- | --- |
| selected candidate SHA, bound | `candidate_sha` echoed only (`:43`) |
| run_id + attempt_id + idempotency identity | **absent** |
| run-manifest ref + digest | **absent** |
| suite completeness (executed/expected) + failures | **absent** (`passed` int only) |
| verifier report ref + digest + attestation id | present (`:43`) |
| B2/discriminating report ref + digest | present (`:43`) but unbound to run |
| container measurement ref + digest + source SHA + stream | present but not re-derived |
| resource evidence ref + digest + consistency recompute | ref/digest present; recompute absent |
| technical-QC / render-round-trip evidence refs | **absent** (FR-14/FR-15) |
| evidence-class coverage per consumed support | **absent** |

## 6. RED test design

Proposed new file: `tests/gate3/test_fr07_receipt_claimability.py` (dedicated to FR-07 to avoid
colliding with FR-15's edits to `test_receipt.py`/`test_m3_end_to_end.py`). Shared helper builds
the honest persisted chain exactly as `tests/gate3/test_receipt.py:12-14` does. Every assertion is
on `rc["m3_would_be_claimable"] is False` plus the specific `m3_blocked_by`/`evidence_errors`
member — never on a boolean authority field.

Observed pre-fix failure text for every case proved above is quoted in §4; the probes are the RED
evidence for R1–R3, R6–R10, R12.

| ID | Test function | Setup | Assertion | Pre-fix status |
| --- | --- | --- | --- | --- |
| R1 | `test_wrong_selected_sha_blocks_claimability` | honest chain; `candidate_sha='0'*40` | `assertFalse(rc['m3_would_be_claimable'])`; `assertIn('CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA', rc['evidence_errors'])` | **RED today** — probe 1: `True / blocked_by=None / []` |
| R2 | `test_unbound_sentinel_sha_blocks_claimability` | `candidate_sha='UNBOUND'` | `assertFalse(...)`; blocked_by `CANDIDATE_SHA_UNBOUND` | **RED today** — probe 1b: `True / None / []` |
| R3 | `test_fake_pass_scalar_cannot_claim_suite_success` | `passed=10**6`, no suite run | `assertFalse(...)`; `assertEqual(rc['m3_blocked_by'],'SUITE_COMPLETENESS_NOT_DERIVED')` | **RED today** — probe 2: `True`, `tests_passed=1000000` |
| R4 | `test_missing_run_manifest_blocks_claimability` | `run_manifest_path=<absent>` | `assertFalse(...)`; `RUN_MANIFEST_FILE_ABSENT` | **DEPENDENCY-BLOCKED on FR-08/FR-10** — no such parameter (`TypeError`, probe 3) |
| R5 | `test_mismatched_run_manifest_sha_or_attempt_blocks_claimability` | manifest with `attempt_id`/`output_artifact_digests` for another candidate | `assertFalse(...)`; `RUN_MANIFEST_CANDIDATE_MISMATCH` | **DEPENDENCY-BLOCKED on FR-08/FR-10** |
| R6 | `test_absent_measurement_path_blocks_claimability` | `container_measurement_path=<absent>` | `assertFalse(...)`; `NO_CONTAINER_MEASUREMENT` | GREEN guard (probe 4) — keep as regression |
| R7 | `test_contradictory_persisted_digest_blocks_claimability` | tamper measurement SHA only | `assertFalse(...)`; `NAMED_INPUT_DIGEST_MISMATCH` | GREEN guard (probe 5) — keep as regression |
| R8 | `test_self_consistent_forged_attestation_blocks_claimability` | tamper measurement SHA **and** attestation `named_input_digest`/`agreement`/`observations` consistently | `assertFalse(...)`; `MEASUREMENT_NOT_RE_DERIVED_FROM_NAMED_BYTES` | **RED today** (probe 6: `True`) but assertion needs **FR-06** re-derivation contract — author after FR-06 |
| R9 | `test_exact_b2_wrong_byte_attack_blocks_claimability_via_receipt` | two CFR containers + real wrong digests, forged report asserting `fixture vfr=true`; call `build_receipt(..., control_container_path=wrong_control, fixture_container_path=wrong_fixture)` | `assertFalse(...)`; `assertIn('MEASURED_FIXTURE_IS_NOT_VFR', rc['evidence_errors'])` | fail-closed today at the discriminating layer (probe 8); **must be strengthened** to also assert the control/fixture digests appear in the consumed run manifest (blocked on FR-08) |
| R10 | `test_b2_evidence_from_unbound_attempt_blocks_claimability` | honest pair + honest report; `expected_verifier_attempt_id=None` (binding omitted) | `assertFalse(...)`; `B2_EVIDENCE_ATTEMPT_UNBOUND` | **RED today** — probe 9: `True` |
| R11 | `test_inconsistent_resource_evidence_blocks_claimability` | `{'resource_failure':None,'observed_max_heavy_children':7,'observed_wall_clock_seconds':9999.0,'observed_peak_disk_mib':9999.0}` | `assertFalse(...)`; `RESOURCE_EVIDENCE_SELF_INCONSISTENT` | **RED today** (probe 10: `True`); the authoritative recomputation belongs to **FR-09** |
| R12 | `test_absent_resource_path_blocks_claimability` | `resource_evidence_path=<absent>` | `assertFalse(...)`; `NO_RESOURCE_EVIDENCE` | GREEN guard (probe 11) |
| R13 | `test_technical_qc_and_roundtrip_evidence_required_for_claimability` | honest chain without QC/round-trip refs | `assertFalse(...)`; `TECHNICAL_QC_EVIDENCE_ABSENT` | **DEPENDENCY-BLOCKED on FR-14/FR-15** — no such inputs exist |
| R14 | `test_run_manifest_digest_recompute_blocks_tampered_manifest` | mutate a load-bearing manifest field after persistence | `assertFalse(...)`; `RUN_MANIFEST_DIGEST_MISMATCH` | **DEPENDENCY-BLOCKED on FR-08** |
| R15 | `test_receipt_is_schema_valid` | serialize receipt; validate against restored `schemas/gate3/receipt.json` | schema validation fails on missing run identity fields | **DEPENDENCY-BLOCKED on FR-10** (no receipt schema today) |

**Dependency-blocked case count: 6** (R4, R5, R13, R14, R15, and R9's manifest-binding half).
R8 is *authorable* only after FR-06 fixes the attestation's runtime/tool-identity shape; R11's
red assertion is authorable now but its authoritative rule is FR-09's. R1/R2/R3/R6/R7/R10/R12 are
fully authorable against the current interface.

## 7. Write-collision file list

`src/gate3/receipt.py` is claimed by FR-07 **and** FR-06, FR-08, FR-09, FR-15. Exact shared
symbols/hunks:

| Owner | Shared symbol / hunk in `receipt.py` |
| --- | --- |
| FR-06 | `verify_verifier_report` (`:15-29`), esp. `is_verifier_produced(att)` (`:22`), `agreement`/`independent_of_producer` (`:25`), `observations` stream check (`:26-28`) — FR-06 must supply full frozen attestation representation, runtime/tool identity and self-check before FR-07 can require re-derivation |
| FR-07 | `build_receipt` signature (`:30`), `load_persisted_json` (`:8-13`), `measurement_record` (`:14`), gates/list (`:37-39`), receipt dict (`:43`) |
| FR-08 | new `run_manifest_path`/`run_id`/`attempt_id` parameters on `:30`; manifest load + absence/mismatch gates inserted at `:31-39`; manifest ref/digest fields in `:43`; also owns `runmanifest.py` and (with FR-10) `schemas/gate3/run_manifest.json` |
| FR-09 | `res,rr=load_persisted_json(resource_evidence_path,…)` (`:31`), the `("RESOURCE_FAILURE", …)` gate (`:38`), `resource_evidence_digest` (`:43`) — must be replaced by recomputed consistency |
| FR-10 | (with FR-08/FR-14/FR-15) restored schema shapes + the missing receipt schema; `:43` field set must match |
| FR-15 | `build_receipt` signature + gates + `:43` field set (QC/round-trip/render evidence refs); also owns `tests/gate3/test_receipt.py` and `tests/gate3/test_m3_end_to_end.py` |

`scripts/make-gate3-receipt.py` (23 lines, quoted in full for the record):

```python
#!/usr/bin/env python3
import argparse,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt,measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.discriminating import build_discriminating_report,REPORT_NAME
TOOL={'name':'gate3-deterministic','version':'0.1.0'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate-sha',default='UNBOUND');ap.add_argument('--passed',type=int,default=0);ap.add_argument('--evidence-dir',default='docs/gate3/evidence');ap.add_argument('--suite-command',default='bash scripts/run-gate3-suite.sh');args=ap.parse_args()
 e=pathlib.Path(args.evidence_dir);e.mkdir(parents=True,exist_ok=True);resource=e/'lease-evidence.json'
 if not resource.exists():
  print(json.dumps({'error':'NO_RESOURCE_EVIDENCE','path':str(resource)}));return 2
 with scratch_dir('receipt-media') as media:
  c=generate_fixture('cfr_4s_shape',media,out_name='receipt.mp4');m=parse_iso_bmff_timing(c['path']);(e/'container-measurement.json').write_text(json.dumps(measurement_record(m),indent=2,sort_keys=True));t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks']);r=refine(t,(0,50),attempt_id='receipt-attempt',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='receipt-revision',source_content_digest=c['sha256'],stream_index=0);run_verification(evidence_dir=str(e),subjects=[r],container_path=c['path']);v=generate_fixture('vfr_nonuniform',media,out_name='vfr.mp4');build_discriminating_report(control_path=c['path'],fixture_path=v['path'],verifier_attempt_id='receipt-attempt',out_dir=str(e));rc=build_receipt(candidate_sha=args.candidate_sha,suite_command=args.suite_command,passed=args.passed,verifier_report_path=str(e/'verification-report.json'),container_measurement_path=str(e/'container-measurement.json'),resource_evidence_path=str(resource),subject_ref=r['refinement_id'],discriminating_report_path=str(e/REPORT_NAME),expected_verifier_attempt_id='receipt-attempt',control_container_path=c['path'],fixture_container_path=v['path'],out_dir=str(e))
  md=['# Gate-3 implementation receipt','','Maturity: **M1_CONTRACTED**. No promotion performed.','',f"- m3_would_be_claimable: `{rc['m3_would_be_claimable']}`",f"- blocked_by: `{rc['m3_blocked_by']}`",'','## NOT_OBSERVED']+[f'- `{x}`' for x in rc['NOT_OBSERVED']]
  pathlib.Path('docs/gate3').mkdir(parents=True,exist_ok=True);pathlib.Path('docs/gate3/implementation-receipt.md').write_text('\n'.join(md)+'\n')
 print(json.dumps({'m3_would_be_claimable':rc['m3_would_be_claimable'],'m3_blocked_by':rc['m3_blocked_by'],'evidence_errors':rc['evidence_errors']},indent=2));return 0 if rc['m3_would_be_claimable'] else 1
if __name__=='__main__':raise SystemExit(main())
```

Collision notes: `scripts/make-gate3-receipt.py:14` (argparse defaults) and `:19` (the single
`build_receipt` call) are the FR-07/FR-08/FR-09 shared surface. `tests/gate3/test_receipt.py` is
jointly claimed by FR-07 and FR-15 — FR-07 should introduce its own test module (§6) and only
*add* to `test_receipt.py`. `tests/gate3/test_m3_end_to_end.py` belongs to FR-15 and must not be
edited by FR-07.

## 8. Candidate-B classification for the receipt area

B's contribution is additive-only: `git diff --stat 50fa5834… 5a983d14…` shows 17 new files,
1085 insertions, 0 deletions, all under `src/gate3_challenger_b/**`, `tests/gate3_challenger_b/**`
and `docs/agent-runs/gate3-cross-audit/**`. A's `src/gate3/**` is untouched — hence the
"B2 implementation as parallel authority | REJECT" row.

**ADAPT — `bind_receipt_evidence` B:17-55 (digest/subject/observation/stream equality checks).**
B checks `measurement.source_bytes_sha256 == source_digest`, `source_digest ∈ named_input_digests(att.named_inputs)`,
`subject_ref ∈ att.subject_assertion_refs`, per-observation `measured_source_digest == measured_digest`
and `measured_stream_index == measurement.stream_index`, plus `verifier_entry_point_id` not in
`producing_entry_point_ids`. A's `verify_verifier_report` (`receipt.py:15-29`) already covers all
of these **except** two: A compares `named_input_digest` (a single string) rather than the
`named_inputs` set, and A checks only `observations[0]` (`:28`) instead of every matching
observation. How to place behind full attestation + exact run/candidate binding:
(a) after FR-06 freezes the attestation, require the *recomputed* source-bytes digest (not the
measurement file's) to be both the `named_input_digest` **and** an entry of `named_inputs`;
(b) iterate **all** observations whose `refinement_id == subject_ref`, not just the first;
(c) gate the whole check on the consumed run manifest: the same digest/stream must appear in the
manifest's load-bearing digest inventory for the exact `run_id`/`attempt_id`/candidate SHA, so a
digest match that is not attributable to the selected run is still blocked. B's
`_named_input_digests` B:5-14 shape-matching is *not* ported (it would accept a bare digest string
as a named input) — ADAPT the *equality semantics*, not the permissive parser.

**ADAPT (design only) — B's re-measure-both-sides discipline** (`discriminating.py` B:66-107,
`verify_discriminating_report`). Reconciliation `:191` says B's "receipt-side digest/stream
comparison provides design guidance only; no B C2 implementation exists." A's canonical
`src/gate3/discriminating.py:32-51` is already stronger (it re-measures control **and** fixture
bytes, checks both report-level and record-level digests, and enforces all five `REQUIRED_CHECKS`).
Port nothing structurally; use B only to confirm that the receipt must re-measure rather than
trust persisted scalars.

**TEST_ONLY — B's adversarial matrix** (`tests/gate3_challenger_b/test_receipt.py`,
`test_discriminating.py`, `test_measurement.py`, `test_ingress.py`). Usable as a *supplement*: the
per-observation stream disagreement case, the "attestation digest disagrees with measurement"
case, and the malformed-entry-point-list case are worth adding as new negatives — but A's exact
historical real-wrong-digest regression stays normative (`tests/gate3/test_m3_discriminating_vfr.py:37-62`
and `tests/gate3/test_verify.py:15-17`). B tests must be rewritten against A's `build_receipt`
call path, never against `bind_receipt_evidence`.

**REJECT — B2 implementation as a parallel canonical authority path.** Do not vendor
`src/gate3_challenger_b/**` (measurement/discriminating/receipt/runmanifest/ingress) into the
selected branch, do not import it, and do not let `bind_receipt_evidence` become a second
receipt-authority entry point. Also REJECT per reconciliation `:157`: B's report-level verifier
independence logic; independence stays attestation-bound (`evidence.py:13`
`if a["verifier_entry_point_id"] in a["producing_entry_point_ids"]:return False`). B's
`persist_run_manifest` (B runmanifest.py:11-29) and `durable_artifact_paths` (:32-42) are DIRECT
adoptions but belong to **FR-08**, not FR-07 — FR-07 must consume, not re-implement, them.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED:** no durable `docs/gate3/` receipt or manifest artifact exists in this worktree,
  so no historical runtime receipt could be re-verified; every fact above is static plus
  `/tmp`-only synthetic execution.
- **NOT_OBSERVED:** FR-06's final attestation field set (runtime/tool identity, self-check) is not
  frozen, so R8's exact assertion string is provisional.
- **NOT_OBSERVED:** FR-08's manifest interface shape (`run_manifest_path` vs. manifest object) and
  FR-10's restored receipt schema are undecided; R4/R5/R14/R15 must be re-specified after them.
- **Risk — collision:** `build_receipt` is the single hottest shared symbol (FR-06/07/08/09/15).
  Parallel writers on `receipt.py` will conflict; FR-07 should land its signature change only
  after FR-08/FR-09 publish theirs, or FR-07 should prepare RED tests that do not require the new
  interface (R1/R2/R3/R10/R12) and defer R4/R5/R8/R11/R13/R14/R15.
- **Risk — weak guard:** `tests/gate3/test_receipt.py:15-16` gives false comfort. Any future
  keyword added to `build_receipt` is silently not boolean authority; do not treat that test as
  FR-07 coverage.
- **Risk — `promotion_requires` is prose.** `receipt.py:43` records
  `"promotion_requires":"explicit owner promotion record referencing this run"` but there is no run
  identity (`run_id`/`attempt_id`) in the record for a promotion record to reference.
- **Not weakened:** no test was skipped, deleted, loosened or xfailed; no production/schema/script
  file was modified; the only commit on this branch is this memo.

## 10. Handoff

- **Status:** discovery complete; FR-07 confirmed `STATIC_REPAIR_REQUIRED` and **dependency-blocked**
  on FR-06/08/09/10/14/15 for final closure.
- **Highest-value confirmed defect:** the production-shaped entry point
  `scripts/make-gate3-receipt.py` exits 0 with `m3_would_be_claimable: true` for
  `--candidate-sha UNBOUND --passed 1` while consuming **no** run manifest — i.e. the
  `UNBOUND`/wrong-SHA/fake-pass false-GREEN path is live end-to-end (probes 1, 1b, 2, and the
  script run above).
- **Fail-closed today:** absent measurement path, absent resource path, one-sided digest tamper,
  tampered VFR strings, exact B2 wrong-byte classification through `build_receipt`.
- **Not fail-closed today:** wrong SHA, `UNBOUND`, fake pass count, missing/mismatched manifest
  (no interface), self-consistent measurement+attestation forgery, unbound B2 attempt, inconsistent
  resource evidence.
- **Immediately authorable RED:** R1, R2, R3, R6, R7, R10, R12 (7 cases). **Blocked:** 6 cases
  (R4, R5, R13, R14, R15, R9-manifest-half).
- **Advisory:** FR-07 should land in a dedicated test module
  `tests/gate3/test_fr07_receipt_claimability.py` and serialize its `receipt.py:30` signature edit
  after FR-08/FR-09, because `build_receipt` is jointly owned by six repair items.
- **Blockers to FR-07 closure:** FR-06 (attestation re-derivation), FR-08 (manifest identity +
  atomic persistence + digest inventory), FR-09 (resource consistency recompute), FR-10 (restored
  schema set incl. a new receipt schema), FR-14 (technical-QC coverage), FR-15 (render/round-trip
  evidence refs).
