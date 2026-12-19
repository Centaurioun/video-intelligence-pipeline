import json,os,signal,socket,subprocess,sys,time
from pathlib import Path
D=Path(__file__).parent; PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; SCRIPT=str(D/'guardian_probe.py'); LOCK=D/'guardian-resource.lock'
def free_lock():
 f=open(LOCK,'a+')
 try:
  import fcntl; fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); fcntl.flock(f,fcntl.LOCK_UN); return True
 except BlockingIOError:return False
 finally:f.close()
def run(i,stage,duration=1.5,grace=.08):
 state=D/f'state-{i}.json'; audit=D/f'audit-{i}.json'
 for p in (state,audit): p.unlink(missing_ok=True)
 c=subprocess.Popen([PY,SCRIPT,'controller',stage,str(duration),str(state),str(audit),str(grace)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 track=json.loads(c.stdout.readline()); phase=None
 deadline=time.monotonic()+6
 while time.monotonic()<deadline:
  line=c.stdout.readline()
  if not line: break
  v=json.loads(line)
  if v.get('event')=='STAGE': phase=v; break
 if phase is None:
  c.kill();c.wait(); raise RuntimeError(f'no stage i={i} stderr={c.stderr.read()}')
 t=time.monotonic(); c.kill();c.wait()
 lock_immediate=not free_lock()
 # During the supervisor grace interval, a replacement is explicitly denied by worker-held lock.
 time.sleep(min(grace/2,.03)); lock_during=not free_lock()
 end=time.monotonic()+4
 while time.monotonic()<end and not audit.exists(): time.sleep(.002)
 res=json.loads(audit.read_text()) if audit.exists() else {'audit_missing':True}
 res.update({'iteration':i,'stage':stage,'controller_pid':track['controller_pid'],'guardian_pid':track['guardian_pid'],'worker_pid':track['worker_pid'],'stage_observed':phase['stage'],'lock_held_immediately':lock_immediate,'lock_held_before_guardian_kill':lock_during,'controller_kill_to_audit_s':time.monotonic()-t,'final_lock_free':free_lock()})
 return res
results=[]
for i in range(20): results.append(run(i,'cooperative',.1,.04))
results.append(run(20,'native-startup',1.5,.08))
results.append(run(21,'native-inference',1.5,.08))
print(json.dumps({'python':subprocess.check_output([PY,'-c','import platform,sys; print(sys.version.split()[0],platform.machine())'],text=True).strip(),'results':results,'summary':{'iterations':len(results),'failures':sum(1 for x in results if x.get('audit_missing') or not x.get('process_terminated_independently') or not x.get('lock_free_after_process_exit') or not x.get('lock_held_immediately') or not x.get('lock_held_before_guardian_kill')),'handoff_s':{'min':min(x['termination_latency_s'] for x in results if 'termination_latency_s'in x),'max':max(x['termination_latency_s'] for x in results if 'termination_latency_s'in x)}}},indent=2))
