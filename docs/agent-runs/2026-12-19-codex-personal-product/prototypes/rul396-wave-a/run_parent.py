import json,os,signal,subprocess,sys,time
from pathlib import Path
D=Path(__file__).parent; PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; S=str(D/'guardian_parent.py'); LOCK=D/'parent-resource.lock'
def free():
 import fcntl
 f=open(LOCK,'a+')
 try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); fcntl.flock(f,fcntl.LOCK_UN); return True
 except BlockingIOError:return False
 finally:f.close()
def run(i,stage='cooperative',prelock=0,duration=1.5,grace=.06,kill_before_stage=False,orderly=False):
 state=D/f'parent-state-{i}.json'; audit=D/f'parent-audit-{i}.json'
 state.unlink(missing_ok=True);audit.unlink(missing_ok=True)
 c=subprocess.Popen([PY,S,'controller',stage,str(duration),str(state),str(audit),str(prelock),str(grace)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 track=json.loads(c.stdout.readline()); phase=None
 if not kill_before_stage:
  deadline=time.monotonic()+5
  while time.monotonic()<deadline:
   line=c.stdout.readline()
   if not line: break
   v=json.loads(line)
   if v.get('event')=='STAGE': phase=v;break
 lock_before_stop=not free()
 if orderly:
  c.terminate(); line=c.stdout.readline(); c.wait(timeout=3); orderly_out=json.loads(line)
 else: c.kill();c.wait(); orderly_out=None
 lock_now=not free()
 time.sleep(min(grace/2,.02)); lock_during=not free()
 deadline=time.monotonic()+3
 while time.monotonic()<deadline and not audit.exists():time.sleep(.002)
 result=json.loads(audit.read_text()) if audit.exists() else {'audit_missing':True}
 replacement=subprocess.run([PY,S,'lockprobe'],capture_output=True,text=True,timeout=3)
 rep=json.loads(replacement.stdout.strip()) if replacement.returncode==0 else {'error':replacement.stderr}
 result.update({'orderly':orderly,'orderly_result':orderly_out,'lock_held_before_stop':lock_before_stop,'i':i,'phase':phase['stage'] if phase else 'PRE_READY','controller_pid':c.pid,'guardian_pid':track['guardian_pid'],'lock_held_after_controller_death':lock_now,'lock_held_during_guardian_grace':lock_during,'replacement_acquired_after_wait':rep.get('lock_acquired'),'audit_time_s':time.monotonic(),'final_free':free()})
 return result
results=[run(i) for i in range(20)]
results += [run(20,'native-startup'),run(21,'native-inference'),run(22,'python-loop',duration=1.5),run(23,'cooperative',prelock=.5,kill_before_stage=True),run(24,'cooperative',orderly=True)]
lat=[r['guardian_termination_latency_s'] for r in results if 'guardian_termination_latency_s'in r]
fail=[r for r in results if r.get('audit_missing') or not r.get('wait_confirmed_child_exit') or (not r.get('orderly') and r.get('phase')!='PRE_READY' and not r.get('lock_held_during_guardian_grace')) or (r.get('phase')=='PRE_READY' and r.get('lock_held_during_guardian_grace')) or not r.get('replacement_acquired_after_wait') or not r.get('lock_free_after_waitpid')]
print(json.dumps({'python':subprocess.check_output([PY,'-c','import platform,sys;print(sys.version.split()[0],platform.machine())'],text=True).strip(),'n':len(results),'failures':len(fail),'failure_rows':fail,'latency_s':{'n':len(lat),'min':min(lat),'median':sorted(lat)[len(lat)//2],'max':max(lat)},'rows':results},indent=2))
