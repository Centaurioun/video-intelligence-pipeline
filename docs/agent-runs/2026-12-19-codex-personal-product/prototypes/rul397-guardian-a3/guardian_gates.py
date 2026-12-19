#!/usr/bin/env python3
"""RUL-397 generated Controller/Guardian/Worker handshake and failure probes."""
import fcntl,json,os,select,signal,socket,subprocess,sys,time,uuid
from pathlib import Path
ROOT=Path(__file__).parent; PY=sys.executable

def line_recv(s,timeout=5):
 s.settimeout(timeout); b=b''
 while b'\n' not in b:
  x=s.recv(4096)
  if not x: return None
  b+=x
 return json.loads(b.split(b'\n',1)[0])
def send(s,obj):s.sendall((json.dumps(obj,separators=(',',':'))+'\n').encode())
def lockfree(lockpath):
 f=open(lockpath,'a+')
 try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN);return True
 except BlockingIOError:return False
 finally:f.close()
def procstate(pid):
 x=subprocess.run(['/bin/ps','-p',str(pid),'-o','stat='],capture_output=True,text=True).stdout.strip();return x or 'ABSENT'
def worker(lockpath,statepath,gatefd,readyfd,token,stage,duration):
 gate=socket.socket(fileno=gatefd); ready=socket.socket(fileno=readyfd)
 lf=open(lockpath,'a+');fcntl.flock(lf,fcntl.LOCK_EX)
 if stage=='idle-ignore-term':signal.signal(signal.SIGTERM,signal.SIG_IGN)
 Path(statepath).write_text(json.dumps({'pid':os.getpid(),'pgid':os.getpgrp(),'token':token,'stage':'LOCKED_WAITING_FOR_GUARDIAN_GO','at':time.monotonic()}))
 send(ready,{'event':'WORKER_LOCKED','pid':os.getpid(),'pgid':os.getpgrp(),'token':token});ready.close()
 go=gate.recv(1)
 if go!=b'G':Path(statepath).write_text(json.dumps({'pid':os.getpid(),'stage':'ABORTED_BEFORE_CONSTRUCTION'}));os._exit(72)
 Path(statepath).write_text(json.dumps({'pid':os.getpid(),'pgid':os.getpgrp(),'token':token,'stage':stage.upper(),'at':time.monotonic()}))
 if stage.startswith('native'):
  import nativeblock;nativeblock.spin_seconds(duration)
 while True:time.sleep(.02)
def stop_child(p,grace=.1):
 p.terminate();method='SIGTERM'
 try:p.wait(timeout=grace)
 except subprocess.TimeoutExpired:p.kill();method='SIGKILL';p.wait(timeout=2)
 return method,p.returncode

def guardian(controlfd,audit,lockpath,statepath,stage,duration,grace):
 c=socket.socket(fileno=controlfd);send(c,{'event':'GUARDIAN_READY','guardian_pid':os.getpid()})
 cmd=line_recv(c)
 if not cmd or cmd.get('command')!='START_WORKER':
  Path(audit).write_text(json.dumps({'event':'G01_NO_WORKER_STARTED','command':cmd,'worker_started':False}));return 0
 gctrl,gwork=socket.socketpair(); rparent,rchild=socket.socketpair();token=str(uuid.uuid4())
 w=subprocess.Popen([PY,__file__,'worker',lockpath,statepath,str(gwork.fileno()),str(rchild.fileno()),token,stage,str(duration)],pass_fds=(gwork.fileno(),rchild.fileno()),close_fds=True,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 gwork.close();rchild.close();wr=line_recv(rparent)
 if not wr or wr.get('pid')!=w.pid or wr.get('token')!=token or wr.get('pgid')!=w.pid:
  stop_child(w);Path(audit).write_text(json.dumps({'event':'G07_GUARDIAN_IDENTITY_REJECTED','worker_started':True,'worker_exit':w.returncode}));return 7
 send(c,{'event':'WORKER_READY','pid':w.pid,'pgid':wr['pgid'],'token':token,'guardian_pid':os.getpid()})
 cmd=line_recv(c)
 if not cmd or cmd.get('command')!='CONFIRM_WORKER':
  method,rc=stop_child(w);gwork.close();rparent.close()
  out={'event':'ABORTED_BEFORE_CONSTRUCTION','worker_pid':w.pid,'worker_exit':rc,'wait_confirmed':w.poll() is not None,'termination_method':method,'lock_free_after_waitpid':lockfree(lockpath)}
  Path(audit).write_text(json.dumps(out))
  try:send(c,{'event':'STOPPED',**out})
  except OSError:pass
  return 0
 if cmd.get('pid')!=w.pid or cmd.get('token')!=token:
  method,rc=stop_child(w);gwork.close();rparent.close()
  out={'event':'G07_GUARDIAN_IDENTITY_REJECTED','worker_pid':w.pid,'presented_pid':cmd.get('pid'),'worker_exit':rc,'wait_confirmed':w.poll() is not None,'termination_method':method,'unrelated_process_signalled':False,'lock_free_after_waitpid':lockfree(lockpath)}
  Path(audit).write_text(json.dumps(out));send(c,out);return 0
 send(c,{'event':'IDENTITY_CONFIRMED','worker_pid':w.pid,'monitor_ready':True})
 cmd=line_recv(c)
 if not cmd or cmd.get('command')!='CONSTRUCT':
  method,rc=stop_child(w);gwork.close();rparent.close()
  out={'event':'ABORTED_BEFORE_CONSTRUCTION','worker_pid':w.pid,'worker_exit':rc,'wait_confirmed':w.poll() is not None,'termination_method':method,'lock_free_after_waitpid':lockfree(lockpath)}
  Path(audit).write_text(json.dumps(out))
  try:send(c,{'event':'STOPPED',**out})
  except OSError:pass
  return 0
 gctrl.sendall(b'G');gctrl.close();rparent.close()
 detected=None
 while detected is None:
  ready,_,_=select.select([c],[],[],.02)
  if ready:
   b=c.recv(4096)
   if not b:detected='CONTROLLER_EOF';break
   if b'\n' in b:
    try: msg=json.loads(b.split(b'\n',1)[0])
    except json.JSONDecodeError:msg={}
    if msg.get('command') in ('STOP','ABORT'):detected=msg['command'];break
 method,rc=stop_child(w,grace);exit_at=time.monotonic()
 result={'event':'WORKER_STOPPED','reason':detected,'worker_pid':w.pid,'worker_exit':rc,'wait_confirmed':w.poll() is not None,'termination_method':method,'lock_free_after_waitpid':lockfree(lockpath),'guardian_pid':os.getpid(),'termination_count':1,'terminated_at':exit_at}
 Path(audit).write_text(json.dumps(result))
 try:send(c,{'event':'STOPPED',**result})
 except OSError:pass
 return 0

def identity_ok(pid,pgid,token):
 p=subprocess.run(['/bin/ps','-p',str(pid),'-o','pgid=','-o','command='],capture_output=True,text=True)
 parts=p.stdout.strip().split(None,1)
 return len(parts)==2 and parts[0]==str(pid)==str(pgid) and token in parts[1] and PY in parts[1]
def controller(runtime,stage,duration,statepath,audit,mode,guardian_pidfile,prelock):
 d=Path(runtime); d.mkdir(mode=0o700,parents=True,exist_ok=True);os.chmod(d,0o700)
 adm=open(d/'admission.lock','a+');fcntl.flock(adm,fcntl.LOCK_EX|fcntl.LOCK_NB)
 lockpath=str(d/'resource.lock');c,g=socket.socketpair()
 gp=subprocess.Popen([PY,__file__,'guardian',str(g.fileno()),audit,lockpath,statepath,stage,str(duration),'.08'],pass_fds=(g.fileno(),),close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 g.close();Path(guardian_pidfile).write_text(str(gp.pid));print(json.dumps({'event':'GUARDIAN_SPAWNED','guardian_pid':gp.pid}),flush=True)
 if mode=='die-before-ready':
  while True:time.sleep(1)
 ready=line_recv(c)
 if not ready or ready.get('event')!='GUARDIAN_READY':print(json.dumps({'event':'GUARDIAN_NOT_READY'}),flush=True);return 11
 print(json.dumps(ready),flush=True)
 if mode=='prestart':
  while True:
   readable,_,_=select.select([c],[],[],.02)
   if readable and not c.recv(4096):
    print(json.dumps({'event':'NO_WORKER_FALLBACK','guardian_lost_before_worker_start':True}),flush=True)
    return 0
 send(c,{'command':'START_WORKER'})
 wr=line_recv(c)
 if not wr or wr.get('event')!='WORKER_READY':
  print(json.dumps({'event':'WORKER_NOT_READY'}),flush=True);return 12
 print(json.dumps(wr),flush=True)
 if mode=='preconstruct':
  while True:time.sleep(1)
 candidate=wr['pid'];candidate_pgid=wr['pgid'];token=wr['token']
 if mode=='bad-identity':candidate=int(os.environ.get('VIP_UNRELATED_PID','0'))
 if not identity_ok(candidate,candidate_pgid if candidate==wr['pid'] else candidate,token):
  send(c,{'command':'CONFIRM_WORKER','pid':candidate,'token':token})
  refusal=line_recv(c);print(json.dumps({'event':'IDENTITY_REFUSED','candidate_pid':candidate,'guardian_response':refusal,'unrelated_not_signalled':True}),flush=True)
  return 0
 send(c,{'command':'CONFIRM_WORKER','pid':candidate,'token':token})
 confirmed=line_recv(c)
 if not confirmed or confirmed.get('event')!='IDENTITY_CONFIRMED':
  send(c,{'command':'ABORT'});print(json.dumps({'event':'GUARDIAN_CONFIRMATION_FAILED','guardian_response':confirmed}),flush=True);return 13
 send(c,{'command':'CONSTRUCT'})
 target=stage.upper()
 deadline=time.monotonic()+4
 while time.monotonic()<deadline:
  try:state=json.loads(Path(statepath).read_text())
  except Exception:time.sleep(.002);continue
  if state.get('stage')==target:print(json.dumps({'event':'STAGE','stage':target,'worker_pid':wr['pid'],'at':state['at']}),flush=True);break
  time.sleep(.002)
 def orderly(signum,frame):
  try:
   send(c,{'command':'STOP'});msg=line_recv(c,3);print(json.dumps(msg),flush=True)
  except Exception:pass
  os._exit(0)
 signal.signal(signal.SIGTERM,orderly)
 while True:
  readable,_,_=select.select([c],[],[],.02)
  if readable:
   b=c.recv(4096)
   if not b:
    valid=identity_ok(wr['pid'],wr['pgid'],wr['token'])
    if valid:
     try:os.killpg(wr['pgid'],signal.SIGKILL);sent=True
     except ProcessLookupError:sent=False
     deadline=time.monotonic()+3
     while time.monotonic()<deadline and procstate(wr['pid']) not in ('ABSENT',) and not procstate(wr['pid']).startswith('Z'):time.sleep(.003)
     state=procstate(wr['pid']);free=lockfree(lockpath)
     out={'event':'CONTROLLER_TAKEOVER','worker_pid':wr['pid'],'process_state':state,'target_identity_verified':valid,'kill_sent':sent,'process_terminated':state=='ABSENT' or state.startswith('Z'),'lock_free_after_process_observation':free,'guardian_process_state':procstate(gp.pid)}
    else:out={'event':'IDENTITY_REFUSED','worker_pid':wr['pid'],'target_identity_verified':False,'lock_free_after_process_observation':lockfree(lockpath)}
    Path(audit).write_text(json.dumps(out));print(json.dumps(out),flush=True);os._exit(71)
  time.sleep(.005)

if __name__=='__main__':
 m=sys.argv[1]
 if m=='worker':worker(sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),sys.argv[6],sys.argv[7],float(sys.argv[8]))
 elif m=='guardian':raise SystemExit(guardian(int(sys.argv[2]),sys.argv[3],sys.argv[4],sys.argv[5],sys.argv[6],float(sys.argv[7]),float(sys.argv[8])))
 elif m=='controller':controller(sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5],sys.argv[6],sys.argv[7],sys.argv[8],float(sys.argv[9]))
