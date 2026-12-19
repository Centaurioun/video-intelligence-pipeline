#!/usr/bin/env python3
"""Bounded 20-iteration model-free Guardian lifecycle repetitions."""
import fcntl,json,os,signal,socket,subprocess,sys,tempfile,time,statistics
from pathlib import Path
PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; S='/tmp/vip-cp04-rul396-waveA/guardian_gates.py'
def lockfree(path):
 f=open(path,'a+')
 try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN);return True
 except BlockingIOError:return False
 finally:f.close()
def start(mode,stage,duration=1.5):
 d=Path(tempfile.mkdtemp(prefix='vip-g-repeat-',dir='/tmp'));d.chmod(0o700);state=d/'state';audit=d/'audit.json';gpfile=d/'guardian.pid';env=dict(os.environ,PYTHONPATH=str(Path(S).parent))
 c=subprocess.Popen([PY,S,'controller',str(d),stage,str(duration),str(state),str(audit),mode,str(gpfile),'0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
 first=json.loads(c.stdout.readline());return d,c,first,state,audit

def read(c,timeout=5):
 import selectors
 q=selectors.DefaultSelector();q.register(c.stdout,selectors.EVENT_READ)
 if not q.select(timeout):raise TimeoutError('bounded read timed out')
 line=c.stdout.readline()
 if not line:raise RuntimeError('controller stream closed')
 return json.loads(line)
def wait_file(path,deadline=3):
 end=time.monotonic()+deadline
 while time.monotonic()<end:
  if path.exists():return json.loads(path.read_text())
  time.sleep(.001)
 raise TimeoutError('guardian audit did not appear')
def one_g03(i):
 d,c,x,state,audit=start('normal','native-inference');read(c);wr=read(c);st=read(c);t=time.monotonic_ns();os.kill(int(x['guardian_pid']),signal.SIGKILL);ev=read(c);c.wait(timeout=3);dt=(time.monotonic_ns()-t)/1e6
 return {'iteration':i,'latency_ms':dt,'stage':st['stage'],'worker_terminated':ev.get('process_terminated'),'worker_absent':ev.get('process_state')=='ABSENT','lock_free':ev.get('lock_free_after_process_observation'),'guardian_pid':x['guardian_pid'],'worker_pid':wr['pid']}
def one_g05b(i):
 d,c,x,state,audit=start('preconstruct','native-startup');read(c);wr=read(c);t=time.monotonic_ns();c.kill();c.wait(timeout=2);r=wait_file(audit);dt=(time.monotonic_ns()-t)/1e6
 return {'iteration':i,'latency_ms':dt,'worker_ready':wr.get('event')=='WORKER_READY','construction_not_started':json.loads(state.read_text()).get('stage')=='LOCKED_WAITING_FOR_GUARDIAN_GO','worker_reaped':r.get('wait_confirmed'),'lock_free_after_waitpid':r.get('lock_free_after_waitpid'),'guardian_event':r.get('event')}
def one_g09(i):
 d,c,x,state,audit=start('normal','idle-ignore-term');read(c);wr=read(c);st=read(c);t=time.monotonic_ns();c.kill();c.wait(timeout=2)
 busy_while_alive=False;end=time.monotonic()+.05
 while time.monotonic()<end:
  ps=subprocess.run(['/bin/ps','-p',str(wr['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip()
  if ps and not ps.startswith('Z') and not lockfree(d/'resource.lock'):busy_while_alive=True;break
  time.sleep(.001)
 r=wait_file(audit);dt=(time.monotonic_ns()-t)/1e6
 return {'iteration':i,'latency_ms':dt,'busy_while_old_worker_alive':busy_while_alive,'guardian_wait_confirmed':r.get('wait_confirmed'),'lock_free_after_waitpid':r.get('lock_free_after_waitpid'),'lock_free_after_cleanup':lockfree(d/'resource.lock'),'worker_pid':wr['pid']}
def summarize(items):
 vals=[x['latency_ms'] for x in items]
 return {'n':len(vals),'min_ms':min(vals),'median_ms':statistics.median(vals),'max_ms':max(vals),'all_pass':all(x.get('worker_terminated') and x.get('worker_absent') and x.get('lock_free') for x in items) if 'worker_terminated' in items[0] else all(x.get('worker_reaped') and x.get('lock_free_after_waitpid') for x in items) if 'worker_reaped' in items[0] else all(x.get('busy_while_old_worker_alive') and x.get('guardian_wait_confirmed') and x.get('lock_free_after_waitpid') and x.get('lock_free_after_cleanup') for x in items)}
if __name__=='__main__':
 allres={}
 for name,fn in [('G03_guardian_loss_during_native_inference',one_g03),('G05b_controller_death_before_construction',one_g05b),('G09_replacement_cleanup_handoff',one_g09)]:
  vals=[]
  for i in range(1,21):
   vals.append(fn(i));Path('/tmp/vip-cp04-rul396-waveA/guardian-repeat-progress.json').write_text(json.dumps({**allres,name:{'summary':summarize(vals),'iterations':vals}},indent=2))
  allres[name]={'summary':summarize(vals),'iterations':vals}
 out=Path('/tmp/vip-cp04-rul396-waveA/guardian-repeat-result.json');out.write_text(json.dumps(allres,indent=2));print(json.dumps({k:v['summary'] for k,v in allres.items()},indent=2))
