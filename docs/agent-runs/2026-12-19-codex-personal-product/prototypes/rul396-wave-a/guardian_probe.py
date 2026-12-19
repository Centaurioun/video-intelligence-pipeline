#!/usr/bin/env python3
import fcntl, json, os, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).parent
PY=sys.executable
LOCK=ROOT/'guardian-resource.lock'

def alive_state(pid):
    p=subprocess.run(['/bin/ps','-p',str(pid),'-o','stat='],capture_output=True,text=True)
    state=p.stdout.strip()
    return state or 'ABSENT'

def free_lock():
    f=open(LOCK,'a+')
    try:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fcntl.flock(f,fcntl.LOCK_UN)
        return True
    except BlockingIOError:return False
    finally:f.close()

def worker(stage, duration, statefile):
    f=open(LOCK,'a+'); fcntl.flock(f,fcntl.LOCK_EX)
    Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'LOCKED','t':time.monotonic()}))
    if stage.startswith('native'):
        Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'NATIVE','t':time.monotonic()}))
        import nativeblock
        nativeblock.spin_seconds(duration)
    elif stage=='cooperative':
        Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'READY','t':time.monotonic()}))
        while True: time.sleep(.01)
    else:
        Path(statefile).write_text(json.dumps({'pid':os.getpid(),'stage':'READY','t':time.monotonic()}))
        while True: time.sleep(.01)
    while True: time.sleep(.01)

def guardian(fd, audit, grace):
    s=socket.socket(fileno=fd); buf=b''; msg=None
    while b'\n' not in buf:
        b=s.recv(4096)
        if not b: break
        buf+=b
    if b'\n' in buf: msg=json.loads(buf.split(b'\n',1)[0])
    if msg is None: return 42
    pid=msg['pid']; started=time.monotonic()
    # Keep a deliberately observable handoff interval to test exclusion while old owner lives.
    time.sleep(grace)
    try: os.kill(pid,signal.SIGKILL); sent=True
    except ProcessLookupError: sent=False
    deadline=time.monotonic()+3
    state=alive_state(pid)
    while state not in ('ABSENT',) and not state.startswith('Z') and time.monotonic()<deadline:
        time.sleep(.005); state=alive_state(pid)
    result={'worker_pid':pid,'identity_token':msg['token'],'controller_eof_at':started,'kill_sent':sent,'kill_at':time.monotonic(),'worker_process_state':state,'process_terminated_independently':state=='ABSENT' or state.startswith('Z'),'lock_free_after_process_exit':free_lock(),'termination_latency_s':time.monotonic()-started}
    Path(audit).write_text(json.dumps(result))
    return 0

def controller(stage,duration,statefile,audit,grace):
    gparent,gchild=socket.socketpair()
    g=subprocess.Popen([PY,__file__,'guardian',str(gchild.fileno()),audit,str(grace)],pass_fds=(gchild.fileno(),),close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    gchild.close()
    w=subprocess.Popen([PY,__file__,'worker',stage,str(duration),statefile],close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    token=f'{w.pid}:{time.monotonic_ns()}'
    gparent.sendall((json.dumps({'pid':w.pid,'token':token})+'\n').encode())
    print(json.dumps({'event':'TRACKED','controller_pid':os.getpid(),'guardian_pid':g.pid,'worker_pid':w.pid,'token':token}),flush=True)
    deadline=time.monotonic()+5
    wanted='READY' if stage=='cooperative' else 'NATIVE'
    while time.monotonic()<deadline:
        try: st=json.loads(Path(statefile).read_text())
        except (FileNotFoundError,json.JSONDecodeError): time.sleep(.002); continue
        if st['stage']==wanted:
            print(json.dumps({'event':'STAGE','stage':st['stage'],'worker_pid':w.pid,'t':st['t']}),flush=True); break
        time.sleep(.002)
    while True: time.sleep(1)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='worker': worker(sys.argv[2],float(sys.argv[3]),sys.argv[4])
    elif mode=='guardian': raise SystemExit(guardian(int(sys.argv[2]),sys.argv[3],float(sys.argv[4])))
    elif mode=='controller': controller(sys.argv[2],float(sys.argv[3]),sys.argv[4],sys.argv[5],float(sys.argv[6]))
    else: raise SystemExit('bad mode')
