#!/usr/bin/env bash
set -euo pipefail
PYTHONPATH=src python3 - <<'PY'
import hashlib,json,os,pathlib,subprocess,sys,tempfile,time
from gate3.lease import Lease,WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY
from gate3.runmanifest import build_run_manifest
ROOT=pathlib.Path.cwd();E=ROOT/'docs/gate3/evidence';A=pathlib.Path(tempfile.mkdtemp(prefix='gate3-artifacts-'));E.mkdir(parents=True,exist_ok=True)
mods=sorted(p.stem for p in (ROOT/'tests/gate3').glob('test_*.py'));phase_a='test_lease';phase_c='test_suite_budget';fails=[];executed=[];start=time.monotonic()
def run(m,timeout):return subprocess.run([sys.executable,'-m','unittest',f'tests.gate3.{m}','-q'],env={**os.environ,'PYTHONPATH':'src','GATE3_ARTIFACT_ROOT':str(A)},text=True,capture_output=True,timeout=max(.1,timeout))
r=run(phase_a,120);executed.append(phase_a)
if r.returncode:fails.append({'module':phase_a,'phase':'A','kind':'FAILED','stderr':r.stderr[-1000:]})
lease=Lease(evidence_dir=str(E),watched_dir=str(A))
with lease:
 for m in mods:
  if m in (phase_a,phase_c):continue
  remaining=WALL_CLOCK_CEILING_SECONDS-(time.monotonic()-start)
  if remaining<=0:lease.mark_resource_failure('WALL_CLOCK_EXCEEDED');fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
  lease.heavy_child_enter()
  try:
   rr=run(m,remaining);executed.append(m)
  except subprocess.TimeoutExpired:
   lease.mark_resource_failure('WALL_CLOCK_EXCEEDED');fails.append({'module':m,'phase':'B','kind':'WALL_CLOCK_EXCEEDED'});break
  finally:lease.heavy_child_exit()
  if rr.returncode:fails.append({'module':m,'phase':'B','kind':'FAILED','stderr':rr.stderr[-1000:]})
  lease.sample_disk()
ev=lease.evidence();complete=time.monotonic()-start
if complete>WALL_CLOCK_CEILING_SECONDS:fails.append({'phase':'all','kind':'WALL_CLOCK_EXCEEDED'})
if (ev.get('observed_peak_disk_mib') or 0)>DISK_CEILING_MIB:fails.append({'phase':'all','kind':'DISK_EXCEEDED'})
if (ev.get('observed_max_heavy_children') or 0)>MAX_CONCURRENCY:fails.append({'phase':'all','kind':'CONCURRENCY_EXCEEDED'})
rr=run(phase_c,120);executed.append(phase_c)
if rr.returncode:fails.append({'module':phase_c,'phase':'C','kind':'FAILED','stderr':rr.stderr[-1000:]})
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
outputs=sorted(f'{p.as_posix()}:{sha(p)}' for d in ('src/gate3','tests/gate3','schemas/gate3') for p in pathlib.Path(d).glob('*') if p.is_file())
m=build_run_manifest(run_id='gate3-synthetic-implementation',attempt_id='sandbox-linux',idempotency_key='sandbox-linux',input_revision_refs=[],policy_decision_refs=[],profile_config_digests=[],tool_runtime_observations={'python':sys.version.split()[0],'platform':sys.platform,'modules_executed':len(executed)},output_artifact_digests=outputs,failures=fails,resource_evidence_ref=str(E/'lease-evidence.json'),out_dir=str(E))
pathlib.Path('docs/gate3/run-manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True))
print(json.dumps({'modules_executed':len(executed),'modules_expected':len(mods),'complete_suite_wall_clock_seconds':complete,'resource':ev,'failures':fails},indent=2));sys.exit(1 if fails else 0)
PY
