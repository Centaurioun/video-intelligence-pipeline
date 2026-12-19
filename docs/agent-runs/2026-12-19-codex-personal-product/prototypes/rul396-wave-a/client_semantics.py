#!/usr/bin/env python3
"""Generated AF_UNIX request-scheduling/cancellation semantics probe; no models."""
import asyncio,json,os,socket,struct,tempfile,uuid
from collections import deque
from pathlib import Path
MAX=4096; WORKER='generated-model-worker-1'
def enc(x):
 b=json.dumps(x,separators=(',',':')).encode()
 if len(b)>MAX: raise ValueError('oversize')
 return struct.pack('!I',len(b))+b
async def readframe(r):
 h=await r.readexactly(4); n=struct.unpack('!I',h)[0]
 if n>MAX: raise ValueError('oversize')
 return json.loads(await r.readexactly(n))
class Owner:
 def __init__(self,path):self.path=path;self.server=None;self.clients={};self.queues={};self.ready=deque();self.last_served=None;self.active=None;self.requests={};self.events=[];self.worker_count=1;self.max_queue_per_client=8;self.stopping=False
 async def start(self):
  self.server=await asyncio.start_unix_server(self.handle,self.path,limit=MAX+4);os.chmod(self.path,0o600)
 async def close(self):
  self.stopping=True
  if self.active: self.active.cancel(); await asyncio.gather(self.active,return_exceptions=True)
  self.server.close();await self.server.wait_closed()
 async def send(self,w,x):
  try:w.write(enc(x));await w.drain()
  except (ConnectionError,OSError):pass
 async def handle(self,r,w):
  cid=None
  try:
   while True:
    m=await readframe(r);kind=m.get('kind')
    if kind=='hello':
     cid=m['client_id'];self.clients[cid]=w;self.queues.setdefault(cid,[])
     await self.send(w,{'state':'HELLO','owner_id':self.path,'worker_id':WORKER,'release':'r1'})
    elif kind=='request':
     if cid is None or m.get('client_id')!=cid: await self.send(w,{'state':'REJECTED'});continue
     if m.get('deadline_at',0)<=asyncio.get_running_loop().time(): await self.send(w,{'rid':m['rid'],'state':'DEADLINE_EXPIRED'});continue
     if len(self.queues[cid])>=self.max_queue_per_client: await self.send(w,{'rid':m['rid'],'state':'QUEUE_FULL'});continue
     q={'rid':m['rid'],'cid':cid,'duration':min(max(float(m.get('duration',.01)),.001),1.0),'deadline_at':m['deadline_at'],'writer':w,'suppressed':False,'state':'QUEUED'}
     self.requests[q['rid']]=q;self.queues[cid].append(q)
     if cid not in self.ready:self.ready.append(cid)
     self.events.append({'event':'QUEUED','rid':q['rid'],'client':cid});await self.send(w,{'rid':q['rid'],'state':'QUEUED'});self.pump()
    elif kind=='cancel':
     q=self.requests.get(m.get('rid'))
     if not q: await self.send(w,{'rid':m.get('rid'),'state':'CANCEL_NOT_FOUND'})
     elif q['state']=='QUEUED':
      self.queues[q['cid']].remove(q);q['state']='CANCELLED_QUEUED';self.events.append({'event':q['state'],'rid':q['rid']});await self.send(w,{'rid':q['rid'],'state':q['state']});self._ready_cleanup()
     elif q['state']=='RUNNING':
      q['suppressed']=True;self.events.append({'event':'CANCELLED_ACTIVE_RESULT_SUPPRESSED','rid':q['rid']});await self.send(w,{'rid':q['rid'],'state':'CANCELLED_ACTIVE_RESULT_SUPPRESSED'})
    else: await self.send(w,{'state':'INVALID_MESSAGE'})
  except (asyncio.IncompleteReadError,ConnectionError,OSError,ValueError,json.JSONDecodeError):pass
  finally:
   if cid and self.clients.get(cid) is w:
    self.clients.pop(cid,None)
    for q in list(self.queues.get(cid,[])):
     q['state']='CLIENT_DISCONNECTED_BEFORE_DISPATCH';self.queues[cid].remove(q);self.events.append({'event':q['state'],'rid':q['rid']})
    self._ready_cleanup()
   w.close()
 def _ready_cleanup(self):self.ready=deque(cid for cid in self.ready if self.queues.get(cid))
 def pump(self):
  if self.active or not self.ready or self.stopping:return
  if self.last_served in self.ready and len(self.ready)>1:
   items=list(self.ready); start=items.index(self.last_served); cid=items[(start+1)%len(items)]; self.ready.remove(cid)
  else: cid=self.ready.popleft()
  self.last_served=cid; q=self.queues[cid].pop(0)
  if self.queues[cid]:self.ready.append(cid)
  q['state']='RUNNING';self.active=asyncio.create_task(self.execute(q))
 def pump_done(self):self.active=None;self._ready_cleanup();self.pump()
 async def execute(self,q):
  self.events.append({'event':'RUNNING','rid':q['rid'],'client':q['cid'],'worker':WORKER});await self.send(q['writer'],{'rid':q['rid'],'state':'RUNNING','worker_id':WORKER})
  try:await asyncio.sleep(q['duration'])
  except asyncio.CancelledError:return
  if q['suppressed'] or self.clients.get(q['cid']) is not q['writer']:
   state='RESULT_SUPPRESSED' if q['suppressed'] else 'CLIENT_DISCONNECTED_DURING_ACTIVE'
   self.events.append({'event':state,'rid':q['rid']});q['state']=state
  else:
   q['state']='COMPLETED';self.events.append({'event':'COMPLETED','rid':q['rid'],'worker':WORKER});await self.send(q['writer'],{'rid':q['rid'],'state':'COMPLETED','worker_id':WORKER,'result':'generated'})
  self.pump_done()
class Client:
 def __init__(self,path,cid):self.path=path;self.cid=cid;self.r=None;self.w=None
 async def open(self):
  self.r,self.w=await asyncio.open_unix_connection(self.path,limit=MAX+4);self.w.write(enc({'kind':'hello','client_id':self.cid}));await self.w.drain();return await readframe(self.r)
 async def request(self,rid,duration=.02):
  self.w.write(enc({'kind':'request','client_id':self.cid,'rid':rid,'duration':duration,'deadline_at':asyncio.get_running_loop().time()+4}));await self.w.drain()
 async def cancel(self,rid):self.w.write(enc({'kind':'cancel','rid':rid}));await self.w.drain()
 async def recv(self):return await asyncio.wait_for(readframe(self.r),2)
 async def until(self,rid,state):
  while True:
   x=await self.recv()
   if x.get('rid')==rid and x.get('state')==state:return x
 async def close(self):
  if self.w:self.w.close();await self.w.wait_closed()
async def scenario(name):
 d=Path(tempfile.mkdtemp(prefix='vip-client-',dir='/tmp'));d.chmod(0o700);path=str(d/'owner.sock');o=Owner(path);await o.start();result={'scenario':name}
 try:
  if name=='P03':
   c=Client(path,'desktop');hello=await c.open();ids=[]
   for i in range(5):
    await c.request(f'r{i}');await c.until(f'r{i}','QUEUED');await c.until(f'r{i}','RUNNING');done=await c.until(f'r{i}','COMPLETED');ids.append(done['worker_id'])
   result.update({'hello':hello,'requests':5,'distinct_worker_ids':len(set(ids))});await c.close()
  elif name=='P04':
   a=Client(path,'desktop');b=Client(path,'mcp');await a.open();await b.open();await a.request('a1',.75);await a.recv();await a.recv()
   for rid in ('a2','a3'):await a.request(rid,.01);await a.recv()
   for rid in ('b1','b2'):await b.request(rid,.01);await b.recv()
   async def finish(c,n):
    vals=[]
    while len(vals)<n:
     x=await c.recv()
     if x['state']=='COMPLETED':vals.append(x['rid'])
    return vals
   await asyncio.gather(finish(a,3),finish(b,2));result['dispatch_order']=[e['rid'] for e in o.events if e['event']=='RUNNING'];await a.close();await b.close()
  elif name=='P05':
   c=Client(path,'desktop');await c.open();await c.request('active',.12);await c.recv();await c.recv();await c.request('queued',.01);await c.recv();await c.cancel('queued');cancel=await c.recv();done=await c.recv();result.update({'queued_cancel':cancel,'active_terminal':done,'events':[e['event'] for e in o.events]});await c.close()
  elif name=='P06':
   c=Client(path,'desktop');await c.open();await c.request('active',.12);await c.recv();await c.recv();await c.cancel('active');cancel=await c.recv();await asyncio.sleep(.15);result.update({'cancel':cancel,'request_state':o.requests['active']['state'],'worker_count':o.worker_count,'worker_still_same':o.requests['active']['state']=='RESULT_SUPPRESSED'});await c.close()
  elif name=='P07':
   idle=Client(path,'desktop');await idle.open();await idle.close();await asyncio.sleep(.01);c=Client(path,'mcp');await c.open();await c.request('after-idle-disconnect');await c.recv();done=await c.until('after-idle-disconnect','COMPLETED');result.update({'request_after_idle_disconnect':done,'worker_count':o.worker_count});await c.close()
  elif name=='P08':
   a=Client(path,'desktop');b=Client(path,'mcp');await a.open();await b.open();await a.request('orphan-active',.12);await a.recv();await a.recv();await a.close();await b.request('after-client-exit',.01);await b.recv();done=await b.until('after-client-exit','COMPLETED');await asyncio.sleep(.14);result.update({'other_client_completed':done,'active_terminal':o.requests['orphan-active']['state'],'worker_count':o.worker_count});await b.close()
  return result|{'dispatch':[e for e in o.events if e['event']=='RUNNING'],'terminal_states':{rid:q['state'] for rid,q in o.requests.items()}}
 finally:await o.close()
async def main():
 rows=[]
 for name in ('P03','P04','P05','P06','P07','P08'):
  print('BEGIN',name,flush=True)
  try: row=await asyncio.wait_for(scenario(name),5)
  except Exception as e: print('FAIL',name,repr(e),flush=True);raise
  rows.append(row);print('DONE',name,flush=True)
 print(json.dumps({'results':rows,'failures':sum(1 for r in rows if r['scenario']=='P03' and r.get('distinct_worker_ids')!=1)+sum(1 for r in rows if r['scenario']=='P04' and r.get('dispatch_order')!=['a1','b1','a2','b2','a3'])+sum(1 for r in rows if r['scenario']=='P05' and r.get('queued_cancel',{}).get('state')!='CANCELLED_QUEUED')+sum(1 for r in rows if r['scenario']=='P06' and not r.get('worker_still_same'))+sum(1 for r in rows if r['scenario'] in ('P07','P08') and r.get('worker_count')!=1)},indent=2))
if __name__=='__main__':asyncio.run(main())
