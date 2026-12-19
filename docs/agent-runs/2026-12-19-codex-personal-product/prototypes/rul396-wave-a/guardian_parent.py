#!/usr/bin/env python3
"""Generated-only controller -> guardian(parent) -> worker ownership probe."""
import fcntl,json,os,signal,socket,subprocess,sys,time,select
from pathlib import Path
ROOT=Path(__file__).parent; PY=sys.executable; LOCK=ROOT/'parent-resource.lock'
def lockfree():
 f=open(LOCK,'a+')
 try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); fcntl.flock(f,fcntl.LOCK_UN); return True
 except BlockingIOError:return False
 finally:f.close()
def worker(stage,duration,statefile,prelock):
 Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'PRELOCK','at':time.monotonic()}))
 if prelock: time.sleep(prelock)
 lf=open(LOCK,'a+'); fcntl.flock(lf,fcntl.LOCK_EX)
 Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'LOCKED','at':time.monotonic()}))
 if stage.startswith('native'):
  Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'NATIVE','at':time.monotonic()}))
  import nativeblock; nativeblock.spin_seconds(duration)
 elif stage=='python-loop':
  Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'PYTHON_LOOP','at':time.monotonic()}))
  end=time.monotonic()+duration; x=0
  while time.monotonic()<end: x+=1
 Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'READY','at':time.monotonic()}))
 while True: time.sleep(.01)
def guardian(fd,audit,stage,duration,statefile,prelock,grace):
 ctl=socket.socket(fileno=fd)
 w=subprocess.Popen([PY,__file__,'worker',stage,str(duration),statefile,str(prelock)],close_fds=True,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 ctl.sendall((json.dumps({'event':'TRACKED','guardian_pid':os.getpid(),'worker_pid':w.pid})+'\n').encode())
 buf=b''; command=None
 while True:
  b=ctl.recv(4096)
  if not b: break
  buf+=b
  if b'\n' in buf:
   command=buf.split(b'\n',1)[0].decode(); break
 detected=time.monotonic()
 time.sleep(grace)
 w.terminate(); method='SIGTERM'
 try: w.wait(timeout=.12)
 except subprocess.TimeoutExpired:
  w.kill(); method='SIGKILL'; w.wait(timeout=2)
 exited=time.monotonic(); free=lockfree()
 result={'stage':stage,'worker_pid':w.pid,'worker_exit':w.returncode,'wait_confirmed_child_exit':w.poll() is not None,'termination_method':method,'controller_eof_or_stop_observed':detected,'worker_exit_at':exited,'guardian_termination_latency_s':exited-detected,'lock_free_after_waitpid':free,'command':command}
 Path(audit).write_text(json.dumps(result))
 if command=='STOP':
  try: ctl.sendall((json.dumps({'event':'STOPPED',**result})+'\n').encode())
  except OSError: pass
 return 0

def controller(stage,duration,statefile,audit,prelock,grace):
 p,g=socket.socketpair()
 guardian=subprocess.Popen([PY,__file__,'guardian',str(g.fileno()),audit,stage,str(duration),statefile,str(prelock),str(grace)],pass_fds=(g.fileno(),),close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 g.close(); buf=b''
 while b'\n' not in buf: buf+=p.recv(4096)
 track=json.loads(buf.split(b'\n',1)[0]); print(json.dumps(track),flush=True)
 target={'native-startup':'NATIVE','native-inference':'NATIVE','python-loop':'PYTHON_LOOP','cooperative':'READY','idle':'READY'}.get(stage)
 deadline=time.monotonic()+5
 while target and time.monotonic()<deadline:
  try: state=json.loads(Path(statefile).read_text())
  except Exception: time.sleep(.002); continue
  if state['stage']==target:
   print(json.dumps({'event':'STAGE','stage':state['stage'],'at':state['at'],'worker_pid':track['worker_pid']}),flush=True); break
  time.sleep(.002)
 def orderly(signum,frame):
  try:
   p.sendall(b'STOP\n'); response=b''
   while b'\n' not in response: response+=p.recv(8192)
   print(response.split(b'\n',1)[0].decode(),flush=True)
  finally: os._exit(0)
 signal.signal(signal.SIGTERM,orderly)
 while True:
  readable,_,_=select.select([p],[],[],.05)
  if readable:
   data=p.recv(4096)
   if not data:
    began=time.monotonic()
    try: os.killpg(track['worker_pid'],signal.SIGKILL); sent=True
    except ProcessLookupError: sent=False
    deadline=time.monotonic()+3; state='UNKNOWN'
    while time.monotonic()<deadline:
     q=subprocess.run(['/bin/ps','-p',str(track['worker_pid']),'-o','stat='],capture_output=True,text=True)
     state=q.stdout.strip() or 'ABSENT'
     if state=='ABSENT' or state.startswith('Z'): break
     time.sleep(.005)
    Path(audit).write_text(json.dumps({'event':'GUARDIAN_LOST_FALLBACK','worker_pid':track['worker_pid'],'process_group':track['worker_pid'],'kill_sent':sent,'process_state':state,'process_terminated_independently':state=='ABSENT' or state.startswith('Z'),'lock_free_after_process_observation':lockfree(),'fallback_latency_s':time.monotonic()-began}))
    print(json.dumps({'event':'GUARDIAN_LOST_FALLBACK','worker_pid':track['worker_pid'],'process_state':state,'lock_free':lockfree()}),flush=True)
    os._exit(71)
  time.sleep(.01)
def lockprobe(): return {'lock_acquired':lockfree()}
if __name__=='__main__':
 m=sys.argv[1]
 if m=='worker': worker(sys.argv[2],float(sys.argv[3]),sys.argv[4],float(sys.argv[5]))
 elif m=='guardian': raise SystemExit(guardian(int(sys.argv[2]),sys.argv[3],sys.argv[4],float(sys.argv[5]),sys.argv[6],float(sys.argv[7]),float(sys.argv[8])))
 elif m=='controller': controller(sys.argv[2],float(sys.argv[3]),sys.argv[4],sys.argv[5],float(sys.argv[6]),float(sys.argv[7]))
 elif m=='lockprobe': print(json.dumps(lockprobe()))
