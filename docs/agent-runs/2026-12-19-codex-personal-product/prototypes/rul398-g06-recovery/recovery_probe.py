#!/usr/bin/env python3
"""Generated RUL-398 orphan-recovery and process-identity experiments."""
import argparse,fcntl,json,os,select,signal,socket,subprocess,sys,tempfile,time,uuid
from pathlib import Path
PY=sys.executable; ROOT=Path(__file__).parent; IDENT=str(ROOT/'proc_identity')
def identity(pid,timeout=1):
 p=subprocess.run([IDENT,str(pid)],capture_output=True,text=True,timeout=timeout)
 if p.returncode:return None
 return json.loads(p.stdout)
def lockbusy(path):
 f=open(path,'a+')
 try:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN);return False
 except BlockingIOError:return True
 finally:f.close()
def worker(runtime,duration):
 d=Path(runtime);lock=open(d/'resource.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX)
 info=identity(os.getpid());state={'pid':os.getpid(),'pgid':os.getpgrp(),'uid':os.getuid(),'start_sec':info['start_sec'],'start_usec':info['start_usec'],'guardian_pid':os.getppid(),'owner_id':(d/'owner-id').read_text().strip(),'lock':'HELD','stage':'LOCKED'}
 (d/'worker.json').write_text(json.dumps(state));print(json.dumps({'event':'WORKER_LOCKED',**state}),flush=True)
 if sys.stdin.readline().strip()!='CONSTRUCT':return 74
 state['stage']='NATIVE_BLOCKING';(d/'worker.json').write_text(json.dumps(state));print(json.dumps({'event':'NATIVE_ENTERING',**state}),flush=True)
 import nativeblock
 nativeblock.spin_seconds(float(duration))
 state['stage']='NATIVE_RETURNED';(d/'worker.json').write_text(json.dumps(state));print(json.dumps({'event':'NATIVE_RETURNED',**state}),flush=True)
 while True:time.sleep(.05)
def guardian(runtime,duration):
 d=Path(runtime);(d/'owner-id').write_text(str(uuid.uuid4()));print(json.dumps({'event':'GUARDIAN_READY','guardian_pid':os.getpid(),'guardian_start':identity(os.getpid()),'owner_id':(d/'owner-id').read_text()}),flush=True)
 w=subprocess.Popen([PY,str(Path(__file__).resolve()),'worker',str(d),str(duration)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
 ev=json.loads(w.stdout.readline());print(json.dumps({'event':'WORKER_READY','guardian_pid':os.getpid(),'guardian_start':identity(os.getpid()),'worker':ev,'owner_id':(d/'owner-id').read_text()}),flush=True)
 cmd=sys.stdin.readline().strip()
 if cmd=='CONSTRUCT':
  w.stdin.write('CONSTRUCT\n');w.stdin.flush();ev=json.loads(w.stdout.readline());print(json.dumps({'event':'NATIVE_STAGE','guardian_pid':os.getpid(),'guardian_start':identity(os.getpid()),'worker':ev,'owner_id':(d/'owner-id').read_text()}),flush=True)
 while True:
  cmd=sys.stdin.readline()
  if not cmd:time.sleep(.1);continue
  if cmd.strip()=='STOP':
   w.kill();w.wait(timeout=2);print(json.dumps({'event':'GUARDIAN_STOPPED','wait_confirmed':True,'worker_pid':w.pid}),flush=True);return 0
def controller(runtime,duration):
 d=Path(runtime);g=subprocess.Popen([PY,str(Path(__file__).resolve()),'guardian',str(d),str(duration)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
 ready=json.loads(g.stdout.readline());print(json.dumps(ready),flush=True)
 worker_ready=json.loads(g.stdout.readline());print(json.dumps(worker_ready),flush=True)
 g.stdin.write('CONSTRUCT\n');g.stdin.flush();stage=json.loads(g.stdout.readline());print(json.dumps(stage),flush=True)
 while True:time.sleep(1)
def recover(runtime,action,hold_seconds=0,expected_override=None):
 d=Path(runtime);rlock=open(d/'recovery.lock','a+')
 try:fcntl.flock(rlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:print(json.dumps({'event':'RECOVERY_DENIED_BUSY','recovery_pid':os.getpid()}),flush=True);return 20
 rec=json.loads((d/'worker.json').read_text());old=json.loads((d/'old-supervisors.json').read_text());now=identity(rec['pid']);expected=(rec['start_sec'],rec['start_usec']) if expected_override is None else tuple(expected_override)
 old_c=identity(old['controller_pid']);old_g=identity(old['guardian_pid'])
 checks={'worker_present':now is not None,'worker_start_matches':now is not None and (now['start_sec'],now['start_usec'])==expected,'uid_matches':now is not None and now['uid']==rec['uid']==os.getuid(),'pid_matches':now is not None and now['pid']==rec['pid'],'worker_reparented':now is not None and now['ppid'] not in (old['controller_pid'],old['guardian_pid']),'old_controller_inactive_or_reused':old_c is None or old_c['status']==5 or [old_c['start_sec'],old_c['start_usec']]!=old['controller_start'],'old_guardian_inactive_or_reused':old_g is None or old_g['status']==5 or [old_g['start_sec'],old_g['start_usec']]!=old['guardian_start'],'resource_lock_busy':lockbusy(d/'resource.lock'),'owner_id_matches_record':(d/'owner-id').read_text().strip()==rec['owner_id']}
 valid=all(checks.values());out={'event':'RECOVERY_IDENTITY_CHECK','recovery_pid':os.getpid(),'checks':checks,'identity':now,'expected_start':[rec['start_sec'],rec['start_usec']],'guardian_pid':rec['guardian_pid'],'worker_pid':rec['pid'],'recovery_lock_owned':True,'action':action}
 print(json.dumps(out),flush=True)
 if hold_seconds:
  print(json.dumps({'event':'RECOVERY_HOLDING_LOCK','valid':valid}),flush=True);time.sleep(hold_seconds)
 if not valid:print(json.dumps({'event':'RECOVERY_FAIL_CLOSED','replacement_admitted':False,'resource_lock_busy':lockbusy(d/'resource.lock')}),flush=True);return 21
 if action=='hold':
  print(json.dumps({'event':'RECOVERY_OBSERVATION_ONLY','replacement_admitted':False,'resource_lock_busy':lockbusy(d/'resource.lock')}),flush=True);return 0
 if action=='simulate-unconfirmed':
  time.sleep(.05);print(json.dumps({'event':'RECOVERY_TERMINATION_UNCONFIRMED','replacement_admitted':False,'worker_still_present':identity(rec['pid']) is not None,'resource_lock_busy':lockbusy(d/'resource.lock')}),flush=True);return 22
 if action=='kill':
  # Model-only action after process start-time/UID/ownership checks. The check-to-signal race remains unresolved.
  before=identity(rec['pid'])
  if before is None or (before['start_sec'],before['start_usec'])!=expected:print(json.dumps({'event':'RECOVERY_REFUSED_CHANGED_IDENTITY'}),flush=True);return 23
  os.kill(rec['pid'],signal.SIGKILL)
  end=time.monotonic()+3;after=None
  while time.monotonic()<end:
   after=identity(rec['pid'])
   if after is None or after.get('status')==5:break
   time.sleep(.002)
  free=not lockbusy(d/'resource.lock')
  confirmed=(after is None or after.get('status')==5) and free
  print(json.dumps({'event':'RECOVERY_TERMINATION_RESULT','signal':'SIGKILL','before':before,'after':after,'termination_confirmed':confirmed,'lock_free':free,'replacement_admitted':False,'identity_signal_atomicity':'NOT_PROVIDED_BY_EXPERIMENT'}),flush=True)
  return 0 if confirmed else 24
 return 64
def run_case(kind):
 d=Path(tempfile.mkdtemp(prefix='vip-rul398-',dir='/tmp'));d.chmod(0o700);(d/'owner-id').write_text(str(uuid.uuid4()))
 env=dict(os.environ,PYTHONPATH=str(ROOT));c=subprocess.Popen([PY,str(Path(__file__).resolve()),'controller',str(d),'30'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
 a=json.loads(c.stdout.readline());b=json.loads(c.stdout.readline());stage=json.loads(c.stdout.readline());rec=json.loads((d/'worker.json').read_text());gpid=b['guardian_pid'];gstart=(b['guardian_start']['start_sec'],b['guardian_start']['start_usec']);cinfo=identity(c.pid)
 time.sleep(.05);os.kill(gpid,signal.SIGKILL);c.kill();c.wait(timeout=2);(d/'old-supervisors.json').write_text(json.dumps({'controller_pid':c.pid,'controller_start':[cinfo['start_sec'],cinfo['start_usec']],'guardian_pid':gpid,'guardian_start':list(gstart)}))
 pre=identity(rec['pid']);busy=lockbusy(d/'resource.lock');observed={'pre_recovery_worker':pre,'lock_busy':busy,'controller_pid':c.pid,'guardian_pid':gpid,'worker_pid':rec['pid'],'stage':stage['worker']['stage']}
 def call(action='hold',override=None,hold=0):
  args=[PY,str(Path(__file__).resolve()),'recover',str(d),action,str(hold)]
  if override is not None:args += [str(override[0]),str(override[1])]
  return subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
 def collect(q,timeout=6):
  out,err=q.communicate(timeout=timeout);return [json.loads(x) for x in out.splitlines() if x.strip()],err
 result={'case':kind,'runtime_mode':oct(d.stat().st_mode&0o777),'old_state':observed}
 try:
  if kind=='R1':
   q=call('hold');lines,err=collect(q);result.update({'recovery':lines,'stderr':err,'worker_still_alive':identity(rec['pid']) is not None,'lock_still_busy':lockbusy(d/'resource.lock')})
  elif kind=='R2':
   p1=call('hold',hold=.2);time.sleep(.03);p2=call('hold');l2,e2=collect(p2);l1,e1=collect(p1);result.update({'attempt1':l1,'attempt2':l2,'stderr':[e1,e2],'exactly_one_recovery_lock_winner':sum(1 for x in l1+l2 if x.get('event')=='RECOVERY_IDENTITY_CHECK' and x.get('recovery_lock_owned'))==1})
  elif kind=='R3':
   helper=subprocess.Popen(['/bin/sleep','5'],start_new_session=True);actual=identity(helper.pid);original_rec=dict(rec);rec['pid']=helper.pid;rec['pgid']=actual['pgid'];rec['start_sec']=actual['start_sec'];rec['start_usec']=max(0,actual['start_usec']-1);(d/'worker.json').write_text(json.dumps(rec));q=call('kill');lines,err=collect(q);result.update({'unrelated_pid':helper.pid,'unrelated_start':actual,'stale_record_start':[rec['start_sec'],rec['start_usec']],'recovery':lines,'stderr':err,'unrelated_alive':identity(helper.pid) is not None,'resource_lock_still_busy':lockbusy(d/'resource.lock')});rec=original_rec;helper.terminate();helper.wait(timeout=2)
  elif kind=='R4':
   q=call('kill');lines,err=collect(q,timeout=4);result.update({'recovery':lines,'stderr':err,'worker_after':identity(rec['pid']),'resource_lock_busy_after':lockbusy(d/'resource.lock')})
  elif kind=='R5':
   q=call('simulate-unconfirmed');lines,err=collect(q,timeout=3);tail=lines[-1:];result.update({'recovery':lines,'stderr':err,'replacement_denied':tail[0].get('replacement_admitted') is False,'worker_alive':identity(rec['pid']) is not None,'lock_busy':lockbusy(d/'resource.lock')})
  elif kind=='R6':
   q=call('kill');lines,err=collect(q,timeout=4);tail=lines[-1:];free=not lockbusy(d/'resource.lock');wins=[]
   contenders=[]
   for j in range(2):
    contenders.append(subprocess.Popen([PY,str(Path(__file__).resolve()),'contender',str(d),str(d/f'contender-{j}.json')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env))
   for p in contenders:p.wait(timeout=3)
   wins=[json.loads((d/f'contender-{j}.json').read_text()) for j in range(2)]
   result.update({'recovery':lines,'stderr':err,'lock_free_before_replacement':free,'replacement_contenders':wins,'exactly_one_replacement_admitted':sum(1 for x in wins if x.get('admitted'))==1,'old_worker_termination_confirmed':tail[0].get('termination_confirmed')})
  elif kind=='R7':
   q=call('hold',hold=10);time.sleep(.1);q.kill();q.wait(timeout=2);time.sleep(.05);result.update({'killed_recovery_pid':q.pid,'orphan_alive':identity(rec['pid']) is not None,'resource_lock_still_busy':lockbusy(d/'resource.lock')});q2=call('kill');lines2,err=collect(q2,timeout=4);result.update({'second_recovery':lines2,'stderr':err,'worker_after':identity(rec['pid'])})
 finally:
  # This is test-harness cleanup only; it is not product recovery evidence.
  p=identity(rec['pid'])
  if p is not None:
   try:os.kill(rec['pid'],signal.SIGKILL)
   except ProcessLookupError:pass
  try:os.kill(gpid,signal.SIGKILL)
  except ProcessLookupError:pass
  try:os.kill(c.pid,signal.SIGKILL)
  except ProcessLookupError:pass
  end=time.monotonic()+2
  while time.monotonic()<end and lockbusy(d/'resource.lock'):time.sleep(.005)
  result['harness_cleanup_lock_free']=not lockbusy(d/'resource.lock')
 return result
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='contender':
  p=Path(sys.argv[2]);res=Path(sys.argv[3]);f=open(p/'resource.lock','a+')
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);res.write_text(json.dumps({'pid':os.getpid(),'admitted':True}));time.sleep(.12);fcntl.flock(f,fcntl.LOCK_UN)
  except BlockingIOError:res.write_text(json.dumps({'pid':os.getpid(),'admitted':False}))
  f.close();raise SystemExit(0)
 if len(sys.argv)>1 and sys.argv[1]=='worker':raise SystemExit(worker(sys.argv[2],float(sys.argv[3])))
 if len(sys.argv)>1 and sys.argv[1]=='guardian':raise SystemExit(guardian(sys.argv[2],float(sys.argv[3])))
 if len(sys.argv)>1 and sys.argv[1]=='controller':raise SystemExit(controller(sys.argv[2],float(sys.argv[3])))
 if len(sys.argv)>1 and sys.argv[1]=='recover':
  ov=(int(sys.argv[5]),int(sys.argv[6])) if len(sys.argv)>6 else None
  raise SystemExit(recover(sys.argv[2],sys.argv[3],float(sys.argv[4]),ov))
 out=[]
 for k in ['R1','R2','R3','R4','R5','R6','R7']:
  r=run_case(k);out.append(r);Path('/tmp/vip-cp04-rul398-recovery/progress.json').write_text(json.dumps(out,indent=2))
 print(json.dumps(out,indent=2));Path('/tmp/vip-cp04-rul398-recovery/result.json').write_text(json.dumps(out,indent=2))
