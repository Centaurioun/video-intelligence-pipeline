import fcntl,json,os,signal,socket,subprocess,sys,tempfile,time
from pathlib import Path
PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; S='/tmp/vip-cp04-rul396-waveA/guardian_gates.py'
def lockfree(path):
 f=open(path,'a+')
 try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN);return True
 except BlockingIOError:return False
 finally:f.close()
def start(mode,stage='idle',duration=1.5,extra_env=None):
 d=Path(tempfile.mkdtemp(prefix='vip-gate-',dir='/tmp'));d.chmod(0o700);state=d/'state';audit=d/'audit.json';gpid=d/'guardian.pid';env=dict(os.environ,PYTHONPATH=str(Path(S).parent));env.update(extra_env or {})
 c=subprocess.Popen([PY,S,'controller',str(d),stage,str(duration),str(state),str(audit),mode,str(gpid),'0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
 try: first=json.loads(c.stdout.readline())
 except Exception:
  c.kill(); c.wait(); raise
 return d,c,first,state,audit,gpid

def read(c,timeout=5):
 import selectors
 sel=selectors.DefaultSelector();sel.register(c.stdout,selectors.EVENT_READ)
 if not sel.select(timeout): raise TimeoutError('bounded read timed out')
 line=c.stdout.readline()
 if not line: raise RuntimeError('process output closed before expected event')
 return json.loads(line)
def result():
 out=[]
 output_path=Path('/tmp/vip-cp04-rul396-waveA/guardian-gates-progress.json')
 def record(item):
  out.append(item)
  output_path.write_text(json.dumps({'cases':out},indent=2))
 # G01: Guardian dies before worker startup; Controller receives EOF, no worker construction.
 d,c,x,state,audit,gpid=start('prestart');ready=read(c);os.kill(int(x['guardian_pid']),signal.SIGKILL);fb=read(c,2);c.wait(timeout=3);record({'id':'G01','guardian_ready':ready['event'],'worker_file_exists':state.exists(),'fallback':fb,'lock_free':lockfree(d/'resource.lock')})
 # G02/G03/G04: controller remains live and kills process group when Guardian dies during construction/inference/idle.
 for ident,stage in [('G02','native-startup'),('G03','native-inference'),('G04','idle')]:
  d,c,x,state,audit,gpid=start('normal',stage);rd=read(c);wr=read(c);st=read(c);os.kill(int(x['guardian_pid']),signal.SIGKILL);fb=read(c);c.wait(timeout=3);r=json.loads(audit.read_text());record({'id':ident,'stage':st['stage'],'fallback':fb,'audit':r,'lock_free':lockfree(d/'resource.lock')})
 # G05a: controller dies before it consumes Guardian READY; no worker was authorized.
 d,c,x,state,audit,gpid=start('die-before-ready');time.sleep(.03);c.kill();c.wait(timeout=2);time.sleep(.08);record({'id':'G05a','controller_exit':c.returncode,'worker_file_exists':state.exists(),'guardian_state':subprocess.run(['/bin/ps','-p',str(x['guardian_pid']),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT','audit':json.loads(audit.read_text()) if audit.exists() else None,'lock_free':lockfree(d/'resource.lock')})
 # G05b: controller dies after worker lock/readiness but before CONSTRUCT permission.
 d,c,x,state,audit,gpid=start('preconstruct','native-startup');rd=read(c);wr=read(c);c.kill();c.wait(timeout=2);time.sleep(.12);r=json.loads(audit.read_text());record({'id':'G05b','ready':wr,'state':json.loads(state.read_text()),'audit':r,'lock_free':lockfree(d/'resource.lock')})
 # G06: simultaneous controller+guardian loss leaves worker alive, lock retained; harness cleans it after recording.
 d,c,x,state,audit,gpid=start('normal','native-inference',3);rd=read(c);wr=read(c);st=read(c);os.kill(int(x['guardian_pid']),signal.SIGKILL);c.kill();c.wait(timeout=2);time.sleep(.12);alive=subprocess.run(['/bin/ps','-p',str(wr['pid'] ),'-o','stat='],capture_output=True,text=True).stdout.strip();held=not lockfree(d/'resource.lock');contender=not lockfree(d/'resource.lock');os.killpg(wr['pgid'],signal.SIGKILL);deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  statep=subprocess.run(['/bin/ps','-p',str(wr['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip()
  if not statep or statep.startswith('Z'):break
  time.sleep(.005)
 record({'id':'G06','worker_survived_both_supervisors':bool(alive and not alive.startswith('Z')),'lock_held_while_orphan_alive':held,'replacement_denied':contender,'precleanup_process_state':alive,'postcleanup_state':statep or 'ABSENT','lock_free_after_test_harness_cleanup':lockfree(d/'resource.lock'),'recovery_boundary':'worker can outlive simultaneous controller+guardian loss; lock prevents duplicate owner; temporary harness performed cleanup'})
 # G07: controller rejects a stale/incorrect identity and leaves unrelated process untouched.
 helper=subprocess.Popen(['/bin/sleep','4'],start_new_session=True);env={'VIP_UNRELATED_PID':str(helper.pid)}
 d,c,x,state,audit,gpid=start('bad-identity','idle',1,env);rd=read(c);wr=read(c);ref=read(c);c.wait(timeout=3);helper_alive=subprocess.run(['/bin/ps','-p',str(helper.pid),'-o','stat='],capture_output=True,text=True).stdout.strip();helper.terminate();helper.wait(timeout=2);record({'id':'G07','identity_refused':ref['event']=='IDENTITY_REFUSED','guardian_response':ref.get('guardian_response'),'unrelated_survived':bool(helper_alive),'audit':json.loads(audit.read_text()),'lock_free':lockfree(d/'resource.lock')})
 # G08: Controller sends STOP then loses its channel while Guardian is executing the one termination path.
 d,c,x,state,audit,gpid=start('normal','native-inference',2);rd=read(c);wr=read(c);st=read(c);c.send_signal(signal.SIGTERM);time.sleep(.005);c.kill() if c.poll() is None else None;c.wait(timeout=2);time.sleep(.12);r=json.loads(audit.read_text());record({'id':'G08','audit':r,'lock_free':lockfree(d/'resource.lock'),'worker_state':subprocess.run(['/bin/ps','-p',str(wr['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT'})
 # G09: replacement attempts before and after guardian cleanup.
 d,c,x,state,audit,gpid=start('normal','idle-ignore-term',2);rd=read(c);wr=read(c);st=read(c);c.kill();c.wait(timeout=2);deadline=time.monotonic()+.04;observations=[]
 while time.monotonic()<deadline:
  ps=subprocess.run(['/bin/ps','-p',str(wr['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip()
  observations.append({'worker_state':ps or 'ABSENT','lock_busy':not lockfree(d/'resource.lock')})
  if ps and not ps.startswith('Z') and observations[-1]['lock_busy']:break
  time.sleep(.001)
 deadline=time.monotonic()+3
 while time.monotonic()<deadline and not audit.exists():time.sleep(.002)
 after=lockfree(d/'resource.lock');record({'id':'G09','lock_held_before_cleanup':any(o['lock_busy'] and o['worker_state'] not in ('ABSENT',) and not o['worker_state'].startswith('Z') for o in observations),'race_observations':observations,'lock_reacquired_after_guardian_waitpid':after,'guardian_audit':json.loads(audit.read_text())})
 # G10: normal orderly shutdown must reap both worker and Guardian.
 d,c,x,state,audit,gpid=start('normal','idle');rd=read(c);wr=read(c);st=read(c);c.terminate();stop=read(c);c.wait(timeout=2);gpstate=subprocess.run(['/bin/ps','-p',str(x['guardian_pid']),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT';wpstate=subprocess.run(['/bin/ps','-p',str(wr['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT';record({'id':'G10','stop':stop,'controller_exit':c.returncode,'guardian_state':gpstate,'worker_state':wpstate,'lock_free':lockfree(d/'resource.lock')})
 print(json.dumps({'cases':out},indent=2))
if __name__=='__main__':result()
