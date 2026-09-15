#!/usr/bin/env bash
set -euo pipefail
PYTHONPATH=src python3 - <<'PY'
import hashlib,json,os,pathlib,subprocess,sys,tempfile,time
from gate3.lease import Lease,WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY
from gate3.runmanifest import (COLLECTION_REL_PATH,build_module_execution_records,build_run_manifest,
                               derive_module_totals,durable_artifact_paths,generate_attempt_id,
                               load_bearing_digests,persist_run_manifest)
ROOT=pathlib.Path.cwd();E=ROOT/'docs/gate3/evidence';A=pathlib.Path(tempfile.mkdtemp(prefix='gate3-artifacts-'));E.mkdir(parents=True,exist_ok=True);MANIFEST_REL='docs/gate3/run-manifest.json';MANIFEST=ROOT/MANIFEST_REL
mods=sorted(p.stem for p in (ROOT/'tests/gate3').glob('test_*.py'));phase_a='test_lease';phase_c='test_suite_budget';fails=[];executed=[];exec_records=[];start=time.monotonic()
def run(m,timeout):return subprocess.run([sys.executable,'-m','unittest',f'tests.gate3.{m}','-q'],env={**os.environ,'PYTHONPATH':'src','GATE3_ARTIFACT_ROOT':str(A)},text=True,capture_output=True,timeout=max(.1,timeout))
def record_for(m,phase,res,executed_flag,outcome=None):
 # FR-07/Spec §17: every module execution yields an attempt-bound record. The runner's own
 # subprocess result is the source, so the aggregate counts below become DERIVED projections
 # rather than a self-report (closes MAJOR-A2).
 rc=res.returncode if res is not None else -1
 if outcome is None:outcome='PASS' if rc==0 else 'FAILED'
 return dict(module=m,phase=phase,executed=executed_flag,returncode=rc,outcome=outcome,
             stdout=(res.stdout if res is not None else ''),stderr=(res.stderr if res is not None else ''))
r=run(phase_a,120);executed.append(phase_a)
exec_records.append(record_for(phase_a,'A',r,True))
if r.returncode:fails.append({'module':phase_a,'phase':'A','kind':'FAILED','stderr':r.stderr[-1000:]})
lease=Lease(evidence_dir=str(E),watched_dir=str(A))
with lease:
 for m in mods:
  if m in (phase_a,phase_c):continue
  remaining=WALL_CLOCK_CEILING_SECONDS-(time.monotonic()-start)
  if remaining<=0:
   lease.mark_resource_failure('WALL_CLOCK_EXCEEDED')
   for skipped in mods[mods.index(m):]:
    if skipped in (phase_a,phase_c):continue
    exec_records.append(dict(module=skipped,phase='B',executed=False,returncode=-1,outcome='WALL_CLOCK_EXCEEDED',stdout='',stderr=''))
   fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
  lease.heavy_child_enter()
  try:
   rr=run(m,remaining);executed.append(m)
   exec_records.append(record_for(m,'B',rr,True))
  except subprocess.TimeoutExpired:
   lease.mark_resource_failure('WALL_CLOCK_EXCEEDED')
   exec_records.append(record_for(m,'B',None,True,'TIMEOUT'))
   fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
  finally:lease.heavy_child_exit()
  if rr.returncode:fails.append({'module':m,'phase':'B','kind':'FAILED','stderr':rr.stderr[-1000:]})
  lease.sample_disk()
 lease.phase_enter('C');lease.heavy_child_enter()
 try:
  rr=run(phase_c,120);executed.append(phase_c)
  exec_records.append(record_for(phase_c,'C',rr,True))
 finally:
  lease.heavy_child_exit();lease.phase_exit('C');lease.sample_disk()
 if rr.returncode:fails.append({'module':phase_c,'phase':'C','kind':'FAILED','stderr':rr.stderr[-1000:]})
ev=lease.evidence();complete=time.monotonic()-start
if complete>WALL_CLOCK_CEILING_SECONDS:fails.append({'phase':'all','kind':'WALL_CLOCK_EXCEEDED'})
if (ev.get('observed_peak_disk_mib') or 0)>DISK_CEILING_MIB:fails.append({'phase':'all','kind':'DISK_EXCEEDED'})
if (ev.get('observed_max_heavy_children') or 0)>MAX_CONCURRENCY:fails.append({'phase':'all','kind':'CONCURRENCY_EXCEEDED'})
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
# FR-07 D3: the manifest must record the SELECTED CANDIDATE identity consumed by this run, otherwise
# `make-gate3-receipt.py` has nothing to bind `--candidate-sha` against and the receipt can never
# consume the exact persisted manifest. Fail-closed to the 'UNBOUND' sentinel when no revision can be
# resolved (build_receipt then reports CANDIDATE_SHA_UNBOUND).
_revision=subprocess.run(['git','rev-parse','HEAD'],cwd=str(ROOT),text=True,capture_output=True)
candidate_revision=_revision.stdout.strip() if _revision.returncode==0 and _revision.stdout.strip() else 'UNBOUND'
# FR-07 / Spec §17: ONE attempt-bound per-module execution collection. Generate the run attempt
# FIRST so the manifest and the collection share exactly one persisted run identity, then persist the
# collection and derive the aggregates from it (never from a self-reported count).
m_attempt=generate_attempt_id()
collection=build_module_execution_records(run_id='gate3-synthetic-implementation',attempt_id=m_attempt,
  idempotency_key='gate3-synthetic-implementation-suite',candidate_revision=candidate_revision,
  records=exec_records)
(ROOT/COLLECTION_REL_PATH).parent.mkdir(parents=True,exist_ok=True)
collection_digest=persist_run_manifest(collection,ROOT/COLLECTION_REL_PATH)
totals=derive_module_totals(collection)
# FR-08: complete recursive load-bearing inventory (replaces the top-level non-recursive glob).
# Computed AFTER the collection is persisted so its digest reflects the final bytes.
outputs=load_bearing_digests(ROOT)
# FR-08 / contract §5 DIRECT: consume durable_artifact_paths; the manifest is load-bearing and first.
staging_candidates=('docs/gate3/evidence/lease-evidence.json',COLLECTION_REL_PATH,'docs/gate3/evidence/verification-report.json','docs/gate3/evidence/container-measurement.json','docs/gate3/evidence/discriminating-vfr-report.json','docs/gate3/evidence/receipt.json','docs/gate3/implementation-receipt.md')
staging=durable_artifact_paths(MANIFEST_REL,[rel for rel in staging_candidates if (ROOT/rel).is_file()])
# R-P26 (root ruling): the manifest's BINDING digest inventory may contain only artifacts whose
# bytes are FIXED at manifest time. The receipt/verification chain CONSUMES this manifest and then
# RE-DERIVES the receipt-chain artifacts (verification-report.json, container-measurement.json,
# discriminating-vfr-report.json, receipt.json, implementation-receipt.md) before build_receipt
# revalidates the inventory -- so binding their digests here is a self-reference cycle that can never
# be satisfied and made the shipped CLI unreachable (`RUN_MANIFEST_INVENTORY_INCONSISTENT`). The
# runner-owned durable artifacts remain bound; every downstream-derived artifact is still recorded,
# with its digest, in the staging record below (`staging-set.json`). The receipt still recomputes
# EVERY digest the manifest declares -- nothing is trusted.
RUNNER_OWNED_STAGING=(COLLECTION_REL_PATH,'docs/gate3/evidence/lease-evidence.json')
outputs=sorted(set(outputs)|{'%s:%s'%(rel,sha(ROOT/rel)) for rel in RUNNER_OWNED_STAGING if (ROOT/rel).is_file()})
m=build_run_manifest(run_id='gate3-synthetic-implementation',attempt_id=m_attempt,idempotency_key='gate3-synthetic-implementation-suite',input_revision_refs=[candidate_revision],policy_decision_refs=[],profile_config_digests=[],tool_runtime_observations={'python':sys.version.split()[0],'platform':sys.platform,'modules_executed':totals['modules_executed'],'tests_passed':totals['modules_passed'],'candidate_revision':candidate_revision},output_artifact_digests=outputs,failures=fails,resource_evidence_ref=str(E/'lease-evidence.json'))
manifest_digest=persist_run_manifest(m,MANIFEST)
def fresh_process_readback(path,staged):
 code=("import hashlib,json,pathlib,sys\n"
       "raw=pathlib.Path(sys.argv[1]).read_bytes()\n"
       "m=json.loads(raw.decode('utf-8'))\n"
       "print(json.dumps({'digest':hashlib.sha256(raw).hexdigest(),'resource_evidence_ref':pathlib.Path(m['resource_evidence_ref']).is_file(),'staged':[pathlib.Path(p).is_file() for p in sys.argv[2:]]}))\n")
 p=subprocess.run([sys.executable,'-c',code,str(path)]+[str(s) for s in staged],text=True,capture_output=True)
 if p.returncode:return {'ok':False,'stderr':p.stderr[-500:]}
 o=json.loads(p.stdout);o['ok']=bool(o['resource_evidence_ref']) and all(o['staged']);return o
observation=fresh_process_readback(MANIFEST,staging)
if not observation['ok'] or observation.get('digest')!=manifest_digest:
 readback_failure={'phase':'all','kind':'MANIFEST_READBACK_FAILED','observed':observation};fails.append(readback_failure);m['failures']=list(m['failures'])+[readback_failure];manifest_digest=persist_run_manifest(m,MANIFEST)
staging_record={'run_id':m['run_id'],'attempt_id':m['attempt_id'],'idempotency_key':m['idempotency_key'],'run_manifest':MANIFEST_REL,'run_manifest_sha256':manifest_digest,'staging':staging,'staged_digests':{rel:sha(ROOT/rel) for rel in staging},'fresh_process_readback':observation}
persist_run_manifest(staging_record,E/'staging-set.json')
print(json.dumps({'modules_executed':totals['modules_executed'],'modules_expected':len(mods),'modules_passed':totals['modules_passed'],'complete_suite_wall_clock_seconds':complete,'attempt_id':m['attempt_id'],'idempotency_key':m['idempotency_key'],'candidate_revision':candidate_revision,'manifest_path':MANIFEST_REL,'manifest_sha256':manifest_digest,'module_execution_path':COLLECTION_REL_PATH,'module_execution_sha256':sha(ROOT/COLLECTION_REL_PATH),'module_execution_records':len(collection['records']),'staging':staging,'resource':ev,'failures':fails},indent=2));sys.exit(1 if fails else 0)
PY
