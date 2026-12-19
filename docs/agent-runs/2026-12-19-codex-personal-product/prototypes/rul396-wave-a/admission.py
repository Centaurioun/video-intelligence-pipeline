#!/usr/bin/env python3
"""Generated AF_UNIX owner admission and release-negotiation experiment."""
import fcntl,json,os,socket,struct,sys,uuid
from pathlib import Path
MAX=4096

def recvframe(c):
 h=b''
 while len(h)<4:
  b=c.recv(4-len(h))
  if not b: raise EOFError
  h+=b
 n=struct.unpack('!I',h)[0]
 if n>MAX: raise ValueError('oversized')
 b=b''
 while len(b)<n:
  x=c.recv(n-len(b))
  if not x: raise EOFError
  b+=x
 return json.loads(b)
def sendframe(c,obj):
 b=json.dumps(obj,separators=(',',':')).encode(); c.sendall(struct.pack('!I',len(b))+b)
def peer_uid(c):
 get=getattr(c,'getpeereid',None)
 if get:
  return get()[0]
 return None

def owner(runtime,release,barrier=None):
 d=Path(runtime)
 if barrier:
  from time import sleep,monotonic
  end=monotonic()+3
  while not Path(barrier).exists() and monotonic()<end: sleep(.001)
 lock=open(d/'admission.lock','a+')
 try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:
  print(json.dumps({'event':'BUSY','pid':os.getpid()}),flush=True);return 3
 sockpath=d/'owner.sock'
 stale=False
 if sockpath.exists():
  probe=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); probe.settimeout(.15)
  try: probe.connect(str(sockpath)); print(json.dumps({'event':'BUSY_SOCKET'}),flush=True); return 4
  except (ConnectionRefusedError,FileNotFoundError,TimeoutError,OSError):
   stale=True
  finally: probe.close()
  if stale: sockpath.unlink()
 s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.bind(str(sockpath)); os.chmod(sockpath,0o600); s.listen(32); s.settimeout(.2)
 owner_id=str(uuid.uuid4()); print(json.dumps({'event':'READY','pid':os.getpid(),'owner_id':owner_id,'release':release,'socket_mode':oct(sockpath.stat().st_mode&0o777),'dir_mode':oct(d.stat().st_mode&0o777),'stale_socket_removed':stale}),flush=True)
 while True:
  try:c,_=s.accept()
  except TimeoutError:continue
  except OSError:break
  c.settimeout(.3)
  try:
   uid=peer_uid(c); req=recvframe(c)
   if req.get('kind')!='hello': resp={'status':'INVALID_MESSAGE'}
   elif req.get('v')!=1: resp={'status':'VERSION_MISMATCH'}
   elif req.get('release')!=release: resp={'status':'INCOMPATIBLE_RELEASE','owner_release':release,'client_release':req.get('release')}
   else: resp={'status':'OK','owner_id':owner_id,'owner_pid':os.getpid(),'peer_uid':uid,'request_id':req.get('request_id')}
   sendframe(c,resp)
  except (EOFError,ValueError,json.JSONDecodeError,TimeoutError,OSError): pass
  finally:c.close()

def client(runtime,release):
 s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.settimeout(.5);s.connect(str(Path(runtime)/'owner.sock'))
 sendframe(s,{'kind':'hello','v':1,'release':release,'request_id':str(uuid.uuid4())});r=recvframe(s);s.close();print(json.dumps(r));return 0
if __name__=='__main__':
 if sys.argv[1]=='owner':raise SystemExit(owner(sys.argv[2],sys.argv[3],sys.argv[4] if len(sys.argv)>4 else None))
 if sys.argv[1]=='client':raise SystemExit(client(sys.argv[2],sys.argv[3]))
