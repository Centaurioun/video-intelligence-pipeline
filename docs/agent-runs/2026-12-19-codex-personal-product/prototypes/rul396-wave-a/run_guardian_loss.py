import json,os,signal,subprocess,sys,time
from pathlib import Path
D=Path(__file__).parent; PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; S=str(D/'guardian_parent.py'); LOCK=D/'parent-resource.lock'
def lockfree():
 import fcntl
 f=open(LOCK,'a+')
 try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); fcntl.flock(f,fcntl.LOCK_UN); return True
 except BlockingIOError:return False
 finally:f.close()
rows=[]
for i,stage in enumerate(('cooperative','native-inference')):
 state=D/f'loss-state-{i}.json'; audit=D/f'loss-audit-{i}.json'; state.unlink(missing_ok=True);audit.unlink(missing_ok=True)
 c=subprocess.Popen([PY,S,'controller',stage,'1.5',str(state),str(audit),'0','.05'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 track=json.loads(c.stdout.readline()); phase=json.loads(c.stdout.readline()); assert phase['event']=='STAGE'
 held=not lockfree(); os.kill(track['guardian_pid'],signal.SIGKILL)
 fallback=json.loads(c.stdout.readline()); c.wait(timeout=3)
 a=json.loads(audit.read_text()); a.update({'iteration':i,'stage':stage,'lock_held_before_guardian_death':held,'controller_fallback':fallback,'controller_exit':c.returncode,'lock_free_final':lockfree()}); rows.append(a)
print(json.dumps({'rows':rows,'failures':sum(1 for x in rows if not x['process_terminated_independently'] or not x['lock_free_after_process_observation'] or not x['lock_free_final'] or not x['lock_held_before_guardian_death'])},indent=2))
