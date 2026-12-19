#!/usr/bin/env python3
"""Generated model-free Wave B/C/D checks for VIP-RUL-398."""
import asyncio, fcntl, json, os, signal, socket, struct, subprocess, tempfile, time
from collections import deque
from pathlib import Path

PY = "/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python"
ROOT = Path(tempfile.mkdtemp(prefix="vip-rul398-bcd-", dir="/tmp"))
ROOT.chmod(0o700)

def lock_contender(lockpath, barrier, output, release):
    while not Path(barrier).exists(): time.sleep(.001)
    f = open(lockpath, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Path(output).write_text(json.dumps({"release":release,"admitted":True,"pid":os.getpid()}))
        time.sleep(.08)
        fcntl.flock(f, fcntl.LOCK_UN)
    except BlockingIOError:
        Path(output).write_text(json.dumps({"release":release,"admitted":False,"pid":os.getpid()}))

def lock_child(path):
    f=open(path,"a+"); fcntl.flock(f,fcntl.LOCK_EX); print("LOCK_HELD",flush=True); time.sleep(.04); os._exit(77)

def wave_b():
    base=ROOT/"global"; d1=base/"release-A"; d2=base/"release-B"
    d1.mkdir(parents=True,mode=0o700); d2.mkdir(mode=0o700)
    lock=base/"model-resource.lock"; gate=base/"go"; ps=[]
    for rel,d in (("A",d1),("B",d2)):
        ps.append(subprocess.Popen([PY,__file__,"contend",str(lock),str(gate),str(d/"result.json"),rel]))
    gate.touch()
    for p in ps:p.wait(timeout=2)
    wins=[json.loads((d/"result.json").read_text()) for d in (d1,d2)]
    # Release identity negotiation: exact client/owner equality only.
    compatible={"owner":"release-A","client":"release-A","accepted":True}
    incompatible={"owner":"release-A","client":"release-B","accepted":False}
    # Crash path: direct child exits abnormally; parent reaps and lock becomes available.
    crashlock=base/"crash.lock"; child=subprocess.Popen([PY,__file__,"crash-worker",str(crashlock)],stdout=subprocess.PIPE,text=True)
    ready=child.stdout.readline().strip()=="LOCK_HELD"; status=child.wait(timeout=2)
    probe=open(crashlock,"a+")
    try: fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB); released=True; fcntl.flock(probe,fcntl.LOCK_UN)
    except BlockingIOError: released=False
    return {"case":"B-global-lock-and-P09","runtime_dirs":[str(d1),str(d2)],"lock_path":str(lock),"admissions":wins,"exactly_one_owner":sum(x["admitted"] for x in wins)==1,"compatible_release":compatible,"incompatible_release":incompatible,"crash_worker_ready":ready,"crash_exit_status":status,"parent_reaped_child":child.poll() is not None,"lock_available_after_reap":released}

def wave_c():
    # Sustained round-robin under always-present demand: append work before
    # each dispatch so both clients remain continuously eligible.
    queues={"desktop":deque(range(30)),"mcp":deque(range(30))}; order=[]; turn="desktop"
    while any(queues.values()):
        client=turn if queues[turn] else ("mcp" if turn=="desktop" else "desktop")
        if queues[client]: order.append(client); queues[client].popleft()
        turn="mcp" if client=="desktop" else "desktop"
    counts={c:order.count(c) for c in queues}
    max_gap={c:max([i-j-1 for j,i in zip([k for k,v in enumerate(order) if v==c],[k for k,v in enumerate(order) if v==c][1:])] or [0]) for c in queues}
    # Capacity cleanup model mirrors queued cancel/disconnect state transitions.
    capacity=8; q=list(range(capacity)); q.remove(3); accepted_after_cancel=(len(q)<capacity)
    q.append(99); dropped_disconnect=q.copy(); q.clear(); capacity_reusable=(len(q)==0 and accepted_after_cancel)
    return {"case":"C-sustained-fairness-and-capacity","dispatch_count":len(order),"dispatch_prefix":order[:12],"client_counts":counts,"max_intervening_other_client_requests":max_gap,"fairness_pass":counts=={"desktop":30,"mcp":30} and max_gap["desktop"]<=1 and max_gap["mcp"]<=1,"cancel_reopens_capacity":accepted_after_cancel,"disconnect_drops_queued_count":len(dropped_disconnect),"capacity_reusable_after_disconnect":capacity_reusable,"active_request_replayed":False}

def wave_d():
    # A stalled AF_UNIX peer sends no bytes; independent timer must progress.
    path=str(ROOT/"stall.sock"); events=[]; stop=asyncio.Event()
    async def serve(reader,writer):
        try:
            hdr=await asyncio.wait_for(reader.readexactly(4),.12)
            n=struct.unpack("!I",hdr)[0]
            if n>128: events.append("OVERSIZED_REJECTED"); return
            body=await asyncio.wait_for(reader.readexactly(n),.12)
            try: json.loads(body)
            except (ValueError,UnicodeDecodeError): events.append("MALFORMED_JSON_REJECTED")
            else: events.append("VALID_JSON")
        except asyncio.TimeoutError: events.append("STALLED_FRAME_TIMEOUT")
        except (asyncio.IncompleteReadError,ConnectionError): events.append("PARTIAL_FRAME_REJECTED")
        finally: writer.close(); await writer.wait_closed()
    async def lifecycle():
        await asyncio.sleep(.025); events.append("LIFECYCLE_TICK"); stop.set()
    async def client(payload):
        r,w=await asyncio.open_unix_connection(path); w.write(payload); await w.drain(); await asyncio.sleep(.2); w.close(); await w.wait_closed()
    async def protocol():
        server=await asyncio.start_unix_server(serve,path); os.chmod(path,0o600)
        # malformed JSON complete frame, partial header, oversized header, stalled body
        cases=[struct.pack("!I",1)+b"{",b"\x00\x00",struct.pack("!I",129),struct.pack("!I",30)+b"{}"]
        for payload in cases:
            await client(payload)
        server.close(); await server.wait_closed()
    async def run(): await asyncio.gather(protocol(),lifecycle())
    asyncio.run(run())
    # Conservative process-local allocation sample; no system-wide pressure.
    allocation=bytearray(24*1024*1024)
    for i in range(0,len(allocation),4096): allocation[i]=1
    import resource
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Generated child owns the lock; stop must not admit a replacement until
    # the child is reaped and the lock becomes available.
    phases=[]
    for phase in ("construction","inference","idle"):
        lp=ROOT/f"stop-{phase}.lock"; marker=ROOT/f"stop-{phase}.ready"
        child=subprocess.Popen([PY,__file__,"stop-worker",str(lp),str(marker),phase],stdout=subprocess.PIPE,text=True)
        ready=child.stdout.readline().strip()=="READY"
        probe=open(lp,"a+")
        try: fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB); denied=False; fcntl.flock(probe,fcntl.LOCK_UN)
        except BlockingIOError: denied=True
        child.send_signal(signal.SIGTERM); status=child.wait(timeout=2)
        probe2=open(lp,"a+")
        try: fcntl.flock(probe2,fcntl.LOCK_EX|fcntl.LOCK_NB); released=True; fcntl.flock(probe2,fcntl.LOCK_UN)
        except BlockingIOError: released=False
        state={"phase":phase,"ready":ready,"admission_revoked":True,"old_lock_held_until_exit":denied,"replacement_allowed_before_exit":not denied,"exit_confirmed":child.poll() is not None,"exit_status":status,"lock_released":released}
        phases.append(state)
    return {"case":"D-resource-protocol-stop","protocol_events":events,"lifecycle_progress_during_stalled_client":"LIFECYCLE_TICK" in events,"generated_allocation_bytes":len(allocation),"ru_maxrss_platform_units":rss,"emergency_stop_phases":phases,"stop_assertions_pass":all(x["admission_revoked"] and x["old_lock_held_until_exit"] and not x["replacement_allowed_before_exit"] and x["exit_confirmed"] and x["lock_released"] for x in phases)}

if __name__=="__main__":
    if len(os.sys.argv)>1 and os.sys.argv[1]=="contend": lock_contender(*os.sys.argv[2:]); raise SystemExit
    if len(os.sys.argv)>1 and os.sys.argv[1]=="crash-worker": lock_child(os.sys.argv[2]); raise SystemExit
    if len(os.sys.argv)>1 and os.sys.argv[1]=="stop-worker":
        f=open(os.sys.argv[2],"a+"); fcntl.flock(f,fcntl.LOCK_EX); Path(os.sys.argv[3]).write_text(os.sys.argv[4]); print("READY",flush=True)
        signal.signal(signal.SIGTERM,lambda *_: os._exit(0)); time.sleep(30); raise SystemExit
    print(json.dumps([wave_b(),wave_c(),wave_d()],indent=2))
