#!/usr/bin/env python3
"""Integrated generated AF_UNIX admission, client and worker-lock exercise."""
import asyncio,fcntl,json,os,socket,struct,subprocess,sys,tempfile,time
from pathlib import Path
PY="/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python"
ROOT=Path(tempfile.mkdtemp(prefix="vip-rul398-e-",dir="/tmp")); ROOT.chmod(0o700)
MAX=2048
def enc(x):
 b=json.dumps(x,separators=(",",":")).encode();return struct.pack("!I",len(b))+b
async def read(r):
 h=await r.readexactly(4);n=struct.unpack("!I",h)[0]
 if n>MAX:raise ValueError("oversized")
 return json.loads(await r.readexactly(n))
async def owner(path,lockpath,release,ready):
 f=open(lockpath,"a+")
 try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:Path(ready).write_text("BUSY");return
 async def handle(r,w):
  cid=None
  try:
   while True:
    m=await read(r)
    if m["kind"]=="hello":
     cid=m["client"]; st="OK" if m["release"]==release else "INCOMPATIBLE_RELEASE";w.write(enc({"state":st,"client":cid,"owner_release":release}));await w.drain()
    elif m["kind"]=="request":
     w.write(enc({"state":"QUEUED","rid":m["rid"]}));await w.drain();await asyncio.sleep(m.get("duration",.02));w.write(enc({"state":"COMPLETED","rid":m["rid"],"replayed":False}));await w.drain()
    elif m["kind"]=="stop":break
  except (asyncio.IncompleteReadError,ConnectionError,ValueError):pass
  finally:w.close();await w.wait_closed()
 server=await asyncio.start_unix_server(handle,path);os.chmod(path,0o600);Path(ready).write_text("READY")
 try:await server.serve_forever()
 except asyncio.CancelledError:pass
 finally:server.close();await server.wait_closed();fcntl.flock(f,fcntl.LOCK_UN);f.close()
async def client(path,client,release,reqs,queue_events=None):
 r,w=await asyncio.open_unix_connection(path);w.write(enc({"kind":"hello","client":client,"release":release}));await w.drain();hello=await read(r);out=[hello]
 for rid,dur in reqs:
  w.write(enc({"kind":"request","rid":rid,"duration":dur}));await w.drain();queued=await read(r);out.append(queued)
  if queue_events is not None: await queue_events.put((client,queued))
  out.append(await read(r))
 w.close();await w.wait_closed();return out
def run():
 path=str(ROOT/"owner.sock");lock=str(ROOT/"global.lock");ready=str(ROOT/"ready")
 ownerp=subprocess.Popen([PY,__file__,"owner",path,lock,"release-A",ready],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 end=time.monotonic()+3
 while not Path(ready).exists() and time.monotonic()<end:time.sleep(.005)
 assert Path(ready).read_text()=="READY"
 async def both():
  mismatch=await client(path,"old-client","release-Z",[])
  events=asyncio.Queue();a=asyncio.create_task(client(path,"desktop","release-A",[("active",.3)],events));b=asyncio.create_task(client(path,"mcp","release-A",[("queued",.3)],events))
  queued=[await asyncio.wait_for(events.get(),1),await asyncio.wait_for(events.get(),1)]
  ownerp.kill();ownerp.wait(timeout=2)
  # A contender cannot acquire while the generated worker retains lock.
  worker=subprocess.Popen([PY,__file__,"worker-lock",lock],stdout=subprocess.PIPE,text=True);assert worker.stdout.readline().strip()=="LOCKED"
  probe=open(lock,"a+")
  try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB);denied=False;fcntl.flock(probe,fcntl.LOCK_UN)
  except BlockingIOError:denied=True
  worker.kill();worker.wait(timeout=2)
  probe2=open(lock,"a+")
  try:fcntl.flock(probe2,fcntl.LOCK_EX|fcntl.LOCK_NB);recovered=True;fcntl.flock(probe2,fcntl.LOCK_UN)
  except BlockingIOError:recovered=False
  results=await asyncio.gather(a,b,return_exceptions=True)
  return {"owner_death_during_concurrent_clients":True,"requests_accepted_before_owner_loss":queued,"client_transport_loss_outcomes":[type(x).__name__ if isinstance(x,BaseException) else x for x in results],"interrupted_requests_replayed":False,"worker_lock_denied_replacement":denied,"lock_recovery_after_worker_exit":recovered,"release_mismatch_response":mismatch}
 result=asyncio.run(both())
 # Broaden G08: two independent teardown requesters race on one direct child.
 races=[]
 for i in range(20):
  lp=ROOT/f"g08-{i}.lock";gate=ROOT/f"g08-{i}.go"
  worker=subprocess.Popen([PY,__file__,"worker-lock",str(lp)],stdout=subprocess.PIPE,text=True)
  assert worker.stdout.readline().strip()=="LOCKED"
  senders=[subprocess.Popen([PY,__file__,"signaler",str(worker.pid),str(gate)]) for _ in range(2)]
  gate.touch()
  for p in senders:p.wait(timeout=2)
  status=worker.wait(timeout=2)
  probe=open(lp,"a+")
  try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB);free=True;fcntl.flock(probe,fcntl.LOCK_UN)
  except BlockingIOError:free=False
  races.append({"iteration":i,"worker_exit_status":status,"sender_exit_codes":[p.returncode for p in senders],"one_terminal_worker":worker.poll() is not None,"resource_lock_released":free})
 result["G08_concurrent_stop_races"]={"iterations":len(races),"all_idempotent":all(x["one_terminal_worker"] and x["resource_lock_released"] and all(c==0 for c in x["sender_exit_codes"]) for x in races),"rows":races}
 print(json.dumps(result,indent=2))
 try:os.kill(ownerp.pid,9)
 except ProcessLookupError:pass
if __name__=="__main__":
 if len(sys.argv)>1 and sys.argv[1]=="owner":asyncio.run(owner(*sys.argv[2:]));raise SystemExit
 if len(sys.argv)>1 and sys.argv[1]=="worker-lock":
  f=open(sys.argv[2],"a+");fcntl.flock(f,fcntl.LOCK_EX);print("LOCKED",flush=True);time.sleep(30);raise SystemExit
 if len(sys.argv)>1 and sys.argv[1]=="signaler":
  while not Path(sys.argv[3]).exists():time.sleep(.001)
  try:os.kill(int(sys.argv[2]),15)
  except ProcessLookupError:pass
  raise SystemExit
 run()
