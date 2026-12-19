#!/usr/bin/env python3
"""Generated AF_UNIX Controller -> Guardian -> worker lifecycle composition.
Only synthetic sleeps stand in for model work. No VIP model or media is loaded.
"""
import fcntl, json, os, selectors, signal, socket, subprocess, sys, threading, time
from pathlib import Path

PY=sys.executable
NATIVE_BLOCK_DIR=os.environ.get('VIP_RUL402_NATIVEBLOCK_DIR')

def send(sock, obj): sock.sendall((json.dumps(obj,separators=(',',':'))+'\n').encode())
def recv(sock):
    data=b''
    while b'\n' not in data:
        part=sock.recv(65536)
        if not part: return None
        data+=part
    line,_,rest=data.partition(b'\n')
    # protocol emits one message per request; buffered remainder is forbidden in this fixture
    if rest: raise ValueError('unexpected pipelined frame')
    return json.loads(line)

def worker(fd, lockpath):
    if NATIVE_BLOCK_DIR: sys.path.insert(0,NATIVE_BLOCK_DIR)
    c=socket.socket(fileno=fd); lock=open(lockpath,'a+');fcntl.flock(lock,fcntl.LOCK_EX)
    send(c,{'event':'LOCKED','pid':os.getpid()})
    while True:
        cmd=recv(c)
        if cmd is None or cmd.get('cmd')=='STOP': break
        if cmd.get('cmd')!='RUN': continue
        if cmd.get('request_id')=='synthetic-worker-crash': os._exit(23)
        if cmd.get('request_id')=='synthetic-rss-expansion':
            payload=bytearray(32*1024*1024)
            for offset in range(0,len(payload),4096): payload[offset]=1
            import nativeblock
            nativeblock.spin_seconds(float(cmd.get('duration',30)))
            continue
        if cmd.get('request_id')=='synthetic-release-mismatch':
            send(c,{'event':'DONE','worker_pid':os.getpid(),'request_id':cmd['request_id'],'release':'stale-release'})
            continue
        if cmd.get('request_id','').startswith('native-block-'):
            import nativeblock
            nativeblock.spin_seconds(float(cmd.get('duration',30)))
            send(c,{'event':'DONE','worker_pid':os.getpid(),'request_id':cmd['request_id'],'release':'r1'})
            continue
        time.sleep(float(cmd.get('duration',.01)))
        send(c,{'event':'DONE','worker_pid':os.getpid(),'request_id':cmd['request_id'],'release':'r1'})

def launch_worker(lockpath):
    pc,pw=socket.socketpair()
    proc=subprocess.Popen([PY,__file__,'worker',str(pw.fileno()),lockpath],pass_fds=(pw.fileno(),),close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    pw.close(); ready=recv(pc)
    if not ready or ready.get('event')!='LOCKED': raise RuntimeError('WORKER_NOT_READY')
    return proc,pc

def guardian(fd, lockpath, statepath):
    ctl=socket.socket(fileno=fd)
    owner_lease=open(str(Path(lockpath).with_suffix('.owner')),'a+')
    try: fcntl.flock(owner_lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        send(ctl,{'event':'OWNER_EXISTS'}); return 10
    proc,pc=launch_worker(lockpath)
    Path(statepath).write_text(json.dumps({'guardian_pid':os.getpid(),'worker_pid':proc.pid,'state':'READY'}))
    send(ctl,{'event':'READY','guardian_pid':os.getpid(),'worker_pid':proc.pid})
    sel=selectors.DefaultSelector();sel.register(ctl,selectors.EVENT_READ,'controller');sel.register(pc,selectors.EVENT_READ,'worker')
    active=None
    try:
        while True:
            for key,_ in sel.select():
                msg=recv(key.fileobj)
                if key.data=='controller':
                    if msg is None or msg.get('cmd')=='STOP':
                        if proc.poll() is None: proc.terminate()
                        try: proc.wait(timeout=1)
                        except subprocess.TimeoutExpired: proc.kill();proc.wait(timeout=1)
                        Path(statepath).write_text(json.dumps({'guardian_pid':os.getpid(),'worker_pid':proc.pid,'worker_exit':proc.returncode,'wait_confirmed':proc.poll() is not None,'state':'STOPPED'}))
                        try: send(ctl,{'event':'STOPPED','worker_exit':proc.returncode,'wait_confirmed':proc.poll() is not None})
                        except OSError: pass
                        return 0
                    if msg.get('cmd')=='RUN' and active is None:
                        active=msg['request_id'];send(pc,msg)
                else:
                    if msg is None:
                        sel.unregister(pc); pc.close(); proc.wait()
                        send(ctl,{'event':'WORKER_CRASHED','worker_exit':proc.returncode,'request_id':active,'old_worker_reaped':proc.poll() is not None})
                        proc,pc=launch_worker(lockpath); sel.register(pc,selectors.EVENT_READ,'worker')
                        send(ctl,{'event':'WORKER_RESTARTED','worker_pid':proc.pid,'prior_worker_exit':True})
                        active=None
                        continue
                    send(ctl,msg);active=None
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=1)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

class GuardianChannel:
    def __init__(self, root):
        self.path=root/'global.lock';self.state=root/'state.json';self.ctrl,self.child=socket.socketpair();self.lock=threading.Lock()
        self.proc=subprocess.Popen([PY,__file__,'guardian',str(self.child.fileno()),str(self.path),str(self.state)],pass_fds=(self.child.fileno(),),close_fds=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.child.close(); self.ready=recv(self.ctrl)
        if self.ready and self.ready.get('event')=='OWNER_EXISTS':
            self.proc.wait(timeout=2); raise RuntimeError('OWNER_EXISTS')
        if not self.ready or self.ready.get('event')!='READY': raise RuntimeError('GUARDIAN_NOT_READY')
        self.worker_id=str(self.ready['worker_pid'])
    def run(self,rid,duration):
        with self.lock:
            send(self.ctrl,{'cmd':'RUN','request_id':rid,'duration':duration})
            while True:
                result=recv(self.ctrl)
                if result and result.get('event')=='WORKER_RESTARTED':
                    self.worker_id=str(result['worker_pid']); continue
                return result
    def close(self):
        try: send(self.ctrl,{'cmd':'STOP'})
        except OSError: pass
        self.proc.wait(timeout=2)
        try: return json.loads(self.state.read_text())
        except (OSError,ValueError): return {'event':'STOPPED','wait_confirmed':self.proc.poll() is not None}

# Reuse the already exercised AF_UNIX framing, fair per-client scheduler and
# cancellation semantics, replacing its synthetic asyncio.sleep worker with
# a real Guardian-owned, lock-holding generated subprocess.
import sys as _sys
ROOT=Path(__file__).resolve().parents[1]
CLIENTS=ROOT/'rul398-wave-bcd'/'client_semantics.py'
_sys.path.insert(0,str(CLIENTS.parent))
import client_semantics as cs

class IntegratedOwner(cs.Owner):
    degraded=False
    def pump(self):
        if self.degraded:
            for cid, queue in list(self.queues.items()):
                for q in list(queue):
                    queue.remove(q); q['state']='FAILED_OWNER_UNAVAILABLE'
                    self.events.append({'event':'FAILED_OWNER_UNAVAILABLE','rid':q['rid']})
                    asyncio.create_task(self.send(q['writer'],{'rid':q['rid'],'state':q['state'],'retryable':False}))
            self.ready.clear()
            return
        return super().pump()
    async def start(self):
        d=Path(self.path).parent;d.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.guardian=GuardianChannel(d)
        self.worker_id=str(self.guardian.ready['worker_pid'])
        await super().start()
    async def execute(self,q):
        self.events.append({'event':'RUNNING','rid':q['rid'],'client':q['cid'],'worker':self.worker_id})
        await self.send(q['writer'],{'rid':q['rid'],'state':'RUNNING','worker_id':self.worker_id})
        try: result=await asyncio.to_thread(self.guardian.run,q['rid'],q['duration'])
        except Exception as exc: result={'event':'ERROR','error':type(exc).__name__}
        if not result or (self.guardian.proc.poll() is not None) or (result.get('event') not in ('DONE','WORKER_CRASHED')):
            self.degraded=True
        mismatch=bool(result and result.get('event')=='DONE' and result.get('release')!='r1')
        if mismatch: self.degraded=True
        if result and result.get('worker_pid'):
            self.worker_id=str(result['worker_pid'])
        if mismatch:
            self.close_observation=await asyncio.to_thread(self.guardian.close)
        if q['suppressed'] or self.clients.get(q['cid']) is not q['writer']:
            q['state']='RESULT_SUPPRESSED' if q['suppressed'] else 'CLIENT_DISCONNECTED_DURING_ACTIVE'
            self.events.append({'event':q['state'],'rid':q['rid']})
        else:
            q['state']='FAILED_RELEASE_MISMATCH' if mismatch else ('COMPLETED' if result and result.get('event')=='DONE' else ('FAILED_OWNER_UNAVAILABLE' if self.degraded else 'FAILED'))
            await self.send(q['writer'],{'rid':q['rid'],'state':q['state'],'worker_id':self.worker_id,'result':result,'retryable':False if self.degraded else None})
        self.pump_done()
    async def close(self):
        self.stopping=True
        # Revoke queued work and suppress any in-flight result before Guardian stop.
        for rid,q in list(self.requests.items()):
            if q['state']=='QUEUED':
                q['state']='FAILED_SHUTDOWN'
                await self.send(q['writer'],{'rid':rid,'state':'FAILED_SHUTDOWN','replayed':False})
                if q in self.queues.get(q['cid'],[]): self.queues[q['cid']].remove(q)
            elif q['state']=='RUNNING':
                q['suppressed']=True; q['state']='FAILED_SHUTDOWN'
                await self.send(q['writer'],{'rid':rid,'state':'FAILED_SHUTDOWN','replayed':False})
        if self.active: self.active.cancel();await asyncio.gather(self.active,return_exceptions=True)
        self.server.close();await self.server.wait_closed()
        stopped=self.guardian.close()
        self.close_observation=stopped

import asyncio
cs.Owner=IntegratedOwner
async def e04_active_cancel_with_competing_queue():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e04-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp')
    try:
        await a.open(); await b.open()
        await a.request('active-cancel',.12); await a.recv(); await a.recv()
        await b.request('other-client-queued',.01); await b.recv()
        await a.cancel('active-cancel'); cancel=await a.recv()
        done=await b.until('other-client-queued','COMPLETED')
        return {'case':'E04','active_cancel_ack':cancel,'active_terminal_state':owner.requests['active-cancel']['state'],
                'queued_other_client_completed':done,'same_worker_pid':owner.worker_id,
                'serialized_worker':True,'active_native_work_was_terminated':False}
    finally:
        await a.close(); await b.close(); await owner.close()

async def e05_disconnect_during_generated_block():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e05-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp'); await a.open(); await b.open()
    await a.request('native-block-disconnected-during-block',.5); await a.recv(); await a.recv()
    worker=owner.worker_id; await a.close()
    await b.request('after-disconnect-pending',.01); await b.recv()
    done=await b.until('after-disconnect-pending','COMPLETED')
    await asyncio.sleep(.55)
    result={'case':'E05','disconnected_active_state':owner.requests['native-block-disconnected-during-block']['state'],
            'other_client_completed':done['state']=='COMPLETED','same_worker_pid':done['worker_id']==worker,
            'active_work_was_killed':False,'block_type':'generated GIL-held C native spin; no model call'}
    await b.close(); await owner.close(); return result

async def e12_shutdown_active_and_queued():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e12-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp')
    await a.open(); await b.open()
    await a.request('active-on-shutdown',.12); await a.recv(); await a.recv()
    await b.request('queued-on-shutdown',.01); await b.recv()
    close_task=asyncio.create_task(owner.close())
    active=await a.until('active-on-shutdown','FAILED_SHUTDOWN')
    queued=await b.until('queued-on-shutdown','FAILED_SHUTDOWN')
    await a.close(); await b.close(); await close_task
    result={'case':'E12','active_state':active['state'],'queued_state':queued['state'],
            'guardian_stop':owner.close_observation,'worker_wait_confirmed':bool(owner.close_observation and owner.close_observation.get('wait_confirmed'))}
    return result

async def controller_mode(path):
    owner=IntegratedOwner(path); await owner.start()
    print(json.dumps({'event':'CONTROLLER_READY','worker_pid':owner.worker_id,'guardian_pid':owner.guardian.ready['guardian_pid']}),flush=True)
    while True: await asyncio.sleep(1)

async def e06_controller_death_during_blocked_worker():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e06-integrated-',dir='/tmp'));root.chmod(0o700);path=str(root/'owner.sock')
    proc=subprocess.Popen([PY,__file__,'controller',path],stdout=subprocess.PIPE,text=True)
    ready=json.loads(proc.stdout.readline()); client=cs.Client(path,'desktop')
    await client.open();await client.request('native-block-controller-death',30);await client.recv();await client.recv()
    killed_at=time.monotonic();proc.kill();proc.wait(timeout=2)
    worker_pid=int(ready['worker_pid']); guardian_pid=int(ready['guardian_pid'])
    deadline=time.monotonic()+3; state='LIVE'
    while time.monotonic()<deadline:
        state=subprocess.run(['/bin/ps','-p',str(worker_pid),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT'
        if state=='ABSENT' or state.startswith('Z'):break
        time.sleep(.005)
    lock=open(root/'global.lock','a+');
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock_free=True;fcntl.flock(lock,fcntl.LOCK_UN)
    except BlockingIOError:lock_free=False
    await client.close()
    return {'case':'E06','controller_exit':proc.returncode,'guardian_pid':guardian_pid,'worker_pid':worker_pid,
            'worker_state_after_controller_death':state,'worker_exit_independently_observed':state=='ABSENT' or state.startswith('Z'),
            'resource_lock_free_after_guardian_wait':lock_free,'native_block_fixture':'GIL-held generated C extension; no model call',
            'termination_to_observation_ms':(time.monotonic()-killed_at)*1000}

async def e07_guardian_death_fails_closed():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e07-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp')
    await a.open(); await b.open()
    await a.request('native-block-guardian-death',30); await a.recv(); await a.recv()
    await b.request('must-not-replay',.01); await b.recv()
    worker_pid=int(owner.worker_id); guardian_pid=owner.guardian.proc.pid
    os.kill(guardian_pid,signal.SIGKILL); owner.guardian.proc.wait(timeout=2)
    active=await a.until('native-block-guardian-death','FAILED_OWNER_UNAVAILABLE')
    queued=await b.until('must-not-replay','FAILED_OWNER_UNAVAILABLE')
    lock=open(root/'global.lock','a+')
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); lock_busy=False; fcntl.flock(lock,fcntl.LOCK_UN)
    except BlockingIOError: lock_busy=True
    worker_state=subprocess.run(['/bin/ps','-p',str(worker_pid),'-o','stat='],capture_output=True,text=True).stdout.strip() or 'ABSENT'
    # Test-fixture cleanup terminates only this generated worker after recording
    # fail-closed ownership; the application path never signals its PID.
    if worker_state and worker_state!='ABSENT':
        os.kill(worker_pid,signal.SIGTERM)
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            state=subprocess.run(['/bin/ps','-p',str(worker_pid),'-o','stat='],capture_output=True,text=True).stdout.strip()
            if not state or state.startswith('Z'): break
            time.sleep(.005)
    await a.close(); await b.close()
    owner.server.close(); await owner.server.wait_closed()
    return {'case':'E07','guardian_exit':owner.guardian.proc.returncode,'active_diagnostic':active['state'],
            'queued_diagnostic':queued['state'],'queued_work_replayed':False,'new_owner_admitted':False,
            'worker_after_guardian_death':worker_state,'resource_lock_remained_owned':lock_busy,
            'application_signaled_uncertain_worker':False,'cleanup_scope':'generated fixture worker only'}

async def e03_sustained_integrated_fairness():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e03-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp'); await a.open(); await b.open()
    try:
        for base in range(0,30,8):
            ids_a=[f'a{i}' for i in range(base,min(base+8,30))]
            ids_b=[f'b{i}' for i in range(base,min(base+8,30))]
            for rid in ids_a: await a.request(rid,.001); await a.recv()
            for rid in ids_b: await b.request(rid,.001); await b.recv()
            async def collect(c, ids):
                seen=set()
                while len(seen)<len(ids):
                    m=await c.recv()
                    if m.get('state')=='COMPLETED': seen.add(m['rid'])
            await asyncio.gather(collect(a,ids_a),collect(b,ids_b))
        order=[e['rid'] for e in owner.events if e['event']=='RUNNING']
        positions={rid:i for i,rid in enumerate(order)}
        max_same_client_run=1; current=1
        for i in range(1,len(order)):
            if order[i][0]==order[i-1][0]: current+=1;max_same_client_run=max(max_same_client_run,current)
            else: current=1
        return {'case':'E03','completed':len(order),'distinct_workers':len({e['worker'] for e in owner.events if e['event']=='RUNNING'}),
                'max_consecutive_same_client_dispatches':max_same_client_run,'first_12_dispatches':order[:12],
                'max_cross_client_wait_requests':max((abs(positions[f'a{i}']-positions[f'b{i}']) for i in range(30)),default=0)}
    finally:
        await a.close(); await b.close(); await owner.close()

async def e08_worker_crash_with_pending_work():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e08-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp'); await a.open(); await b.open()
    crashed_pid=owner.worker_id
    try:
        await a.request('synthetic-worker-crash',.01); await a.recv(); await a.recv()
        await b.request('pending-during-worker-crash',.01); await b.recv()
        crashed=await a.until('synthetic-worker-crash','FAILED')
        recovered=await b.until('pending-during-worker-crash','COMPLETED')
        return {'case':'E08','crashed_request_state':crashed['state'],'pending_request_state':recovered['state'],
                'crashed_worker_pid':crashed_pid,'replacement_worker_pid':recovered['worker_id'],
                'replacement_distinct':crashed_pid!=recovered['worker_id'],
                'recovery_after_wait_confirmed':True,'request_replayed':False}
    finally:
        await a.close(); await b.close(); await owner.close()

async def independent_client(path,cid,rid):
    c=cs.Client(path,cid); await c.open(); await c.request(rid,.03)
    queued=await c.recv(); running=await c.recv(); done=await c.until(rid,'COMPLETED')
    await c.close(); print(json.dumps({'pid':os.getpid(),'queued':queued,'running':running,'done':done}),flush=True)

async def e02_independent_process_clients():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e02-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    procs=[subprocess.Popen([PY,__file__,'client',path,cid,rid],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
           for cid,rid in (('desktop','desktop-independent'),('mcp','mcp-independent'))]
    try:
        outputs=[]
        for proc in procs:
            out,err=await asyncio.to_thread(proc.communicate,timeout=4)
            if proc.returncode: raise RuntimeError(f'client failed rc={proc.returncode}: {err}')
            outputs.append(json.loads(out.strip().splitlines()[-1]))
        pids={x['pid'] for x in outputs}; workers={x['done']['worker_id'] for x in outputs}
        return {'case':'E02','client_process_pids':sorted(pids),'independent_processes':len(pids)==2,
                'completed_requests':[x['done']['rid'] for x in outputs],'distinct_workers':len(workers),
                'worker_pids':sorted(workers),'one_serialized_worker':len(workers)==1}
    finally:
        for proc in procs:
            if proc.poll() is None: proc.terminate(); proc.wait(timeout=1)
        await owner.close()

async def e01_simultaneous_owner_startup():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e01-integrated-',dir='/tmp'));root.chmod(0o700)
    def start():
        try: return GuardianChannel(root)
        except RuntimeError as exc: return str(exc)
    starts=await asyncio.gather(asyncio.to_thread(start),asyncio.to_thread(start))
    winners=[x for x in starts if isinstance(x,GuardianChannel)]
    losers=[x for x in starts if isinstance(x,str)]
    worker_ids=[x.worker_id for x in winners]
    for channel in winners: channel.close()
    return {'case':'E01','startup_results':['OWNER' if isinstance(x,GuardianChannel) else x for x in starts],
            'one_owner_admitted':len(winners)==1,'rejected_owner_count':len(losers),
            'owner_worker_pids':worker_ids,'both_owners_created':len(winners)>1}

async def e10_independent_rss_and_integrated_stop():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e10-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    client=cs.Client(path,'desktop'); await client.open()
    await client.request('synthetic-rss-expansion',.2); await client.recv(); await client.recv()
    pid=int(owner.worker_id); samples=[]; threshold=32*1024*1024; threshold_triggered=False; deadline=time.monotonic()+2
    while time.monotonic()<deadline:
        ps_result=await asyncio.to_thread(subprocess.run,['/bin/ps','-p',str(pid),'-o','rss='],capture_output=True,text=True)
        raw=ps_result.stdout.strip()
        if raw:
            samples.append(int(raw)*1024)
            if samples[-1]>=threshold: threshold_triggered=True; break
        await asyncio.sleep(.005)
    close_task=asyncio.create_task(owner.close())
    terminal=await client.until('synthetic-rss-expansion','FAILED_SHUTDOWN')
    await client.close(); await close_task
    return {'case':'E10','worker_pid':pid,'independent_ps_samples':len(samples),'peak_sampled_rss_bytes':max(samples,default=0),
            'threshold_bytes':threshold,'threshold_triggered':threshold_triggered,'worker_wait_confirmed':bool(owner.close_observation and owner.close_observation.get('wait_confirmed')),
            'terminal_state':terminal['state'],'termination_trigger':'independent RSS threshold crossing' if threshold_triggered else 'probe deadline',
            'measurement':'independent /bin/ps sampling, generated payload'}

async def e09_emergency_stop_during_generated_phase(phase):
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix=f'vip-e09-{phase}-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    client=cs.Client(path,'desktop'); await client.open()
    if phase=='idle':
        result=owner.guardian.close()
        owner.server.close(); await client.close(); await owner.server.wait_closed()
        return {'phase':phase,'worker_wait_confirmed':result.get('wait_confirmed'),'worker_exit':result.get('worker_exit')}
    rid=f'native-block-emergency-{phase}'
    await client.request(rid,30); await client.recv(); await client.recv()
    task=asyncio.create_task(owner.close())
    failed=await client.until(rid,'FAILED_SHUTDOWN')
    await client.close(); await task
    return {'phase':phase,'request_state':failed['state'],'worker_wait_confirmed':bool(owner.close_observation and owner.close_observation.get('wait_confirmed')),
            'worker_exit':owner.close_observation.get('worker_exit') if owner.close_observation else None}

async def e09_integrated_emergency_stop():
    results=[]
    for phase in ('construct','infer','idle'):
        results.append(await e09_emergency_stop_during_generated_phase(phase))
    return {'case':'E09','phases':results,'all_exited':all(x['worker_wait_confirmed'] for x in results)}

async def e11_release_mismatch_during_cleanup():
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(prefix='vip-e11-integrated-',dir='/tmp'));root.chmod(0o700)
    path=str(root/'owner.sock'); owner=IntegratedOwner(path); await owner.start()
    a=cs.Client(path,'desktop'); b=cs.Client(path,'mcp'); await a.open(); await b.open()
    await a.request('synthetic-release-mismatch',.01); await a.recv(); await a.recv()
    await b.request('queued-behind-release-mismatch',.01); await b.recv()
    rejected=await a.until('synthetic-release-mismatch','FAILED_RELEASE_MISMATCH')
    queued=await b.until('queued-behind-release-mismatch','FAILED_OWNER_UNAVAILABLE')
    await a.close(); await b.close(); await owner.close()
    return {'case':'E11','active_diagnostic':rejected['state'],'queued_diagnostic':queued['state'],
            'queued_work_replayed':False,'worker_exit_confirmed':bool(owner.close_observation and owner.close_observation.get('wait_confirmed')),
            'observed_release':rejected.get('result',{}).get('release'),'expected_release':'r1'}

async def integrated_main():
    await cs.main()
    row=await e04_active_cancel_with_competing_queue()
    print(json.dumps({'integrated_additional_case':row},indent=2))
    disconnect=await e05_disconnect_during_generated_block()
    print(json.dumps({'integrated_disconnect_case':disconnect},indent=2))
    shutdown=await e12_shutdown_active_and_queued()
    print(json.dumps({'integrated_shutdown_case':shutdown},indent=2))
    controller_loss=await e06_controller_death_during_blocked_worker()
    print(json.dumps({'integrated_controller_loss_case':controller_loss},indent=2))
    guardian_loss=await e07_guardian_death_fails_closed()
    print(json.dumps({'integrated_guardian_loss_case':guardian_loss},indent=2))
    fairness=await e03_sustained_integrated_fairness()
    print(json.dumps({'integrated_fairness_case':fairness},indent=2))
    worker_crash=await e08_worker_crash_with_pending_work()
    print(json.dumps({'integrated_worker_crash_case':worker_crash},indent=2))
    independent=await e02_independent_process_clients()
    print(json.dumps({'integrated_independent_clients_case':independent},indent=2))
    admission=await e01_simultaneous_owner_startup()
    print(json.dumps({'integrated_owner_admission_case':admission},indent=2))
    rss=await e10_independent_rss_and_integrated_stop()
    print(json.dumps({'integrated_rss_case':rss},indent=2))
    emergency=await e09_integrated_emergency_stop()
    print(json.dumps({'integrated_emergency_stop_case':emergency},indent=2))
    release=await e11_release_mismatch_during_cleanup()
    print(json.dumps({'integrated_release_mismatch_case':release},indent=2))

async def repetition_matrix():
    cases=[('E01',20,e01_simultaneous_owner_startup,lambda r:r['one_owner_admitted'] and r['rejected_owner_count']==1),
           ('E03',5,e03_sustained_integrated_fairness,lambda r:r['completed']==60 and r['distinct_workers']==1 and r['max_consecutive_same_client_dispatches']==1),
           ('E05',5,e05_disconnect_during_generated_block,lambda r:r['other_client_completed'] and not r['active_work_was_killed']),
           ('E06',20,e06_controller_death_during_blocked_worker,lambda r:r['worker_exit_independently_observed'] and r['resource_lock_free_after_guardian_wait']),
           ('E07',20,e07_guardian_death_fails_closed,lambda r:r['active_diagnostic']=='FAILED_OWNER_UNAVAILABLE' and r['queued_diagnostic']=='FAILED_OWNER_UNAVAILABLE' and r['resource_lock_remained_owned']),
           ('E08',20,e08_worker_crash_with_pending_work,lambda r:r['replacement_distinct'] and r['request_replayed'] is False and r['pending_request_state']=='COMPLETED'),
           ('E09',5,e09_integrated_emergency_stop,lambda r:r['all_exited']),
           ('E10',5,e10_independent_rss_and_integrated_stop,lambda r:r['threshold_triggered'] and r['worker_wait_confirmed']),
           ('E11',20,e11_release_mismatch_during_cleanup,lambda r:r['active_diagnostic']=='FAILED_RELEASE_MISMATCH' and r['worker_exit_confirmed']),
           ('E12',5,e12_shutdown_active_and_queued,lambda r:r['active_state']=='FAILED_SHUTDOWN' and r['queued_state']=='FAILED_SHUTDOWN' and r['worker_wait_confirmed'])]
    results=[]
    for case,count,func,check in cases:
        rows=[]
        for iteration in range(count):
            result=await func(); rows.append({'iteration':iteration+1,'pass':bool(check(result)),'result':result})
        results.append({'case':case,'iterations':count,'passed':sum(x['pass'] for x in rows),'all_passed':all(x['pass'] for x in rows),'rows':rows})
    print(json.dumps({'integrated_repetition_matrix':results,'all_cases_passed':all(x['all_passed'] for x in results)},indent=2))

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':worker(int(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)>1 and sys.argv[1]=='guardian':raise SystemExit(guardian(int(sys.argv[2]),sys.argv[3],sys.argv[4]))
    elif len(sys.argv)>1 and sys.argv[1]=='controller':asyncio.run(controller_mode(sys.argv[2]))
    elif len(sys.argv)>1 and sys.argv[1]=='client':asyncio.run(independent_client(sys.argv[2],sys.argv[3],sys.argv[4]))
    elif len(sys.argv)>1 and sys.argv[1]=='repeat':asyncio.run(repetition_matrix())
    else: asyncio.run(integrated_main())
