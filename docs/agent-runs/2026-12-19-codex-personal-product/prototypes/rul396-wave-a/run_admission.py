import json,os,signal,subprocess,sys,tempfile,time,stat
from pathlib import Path
PY='/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python'; S='/tmp/vip-cp04-rul396-waveA/admission.py'
def start(d,rel='release-A'):
 p=subprocess.Popen([PY,S,'owner',str(d),rel],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 line=p.stdout.readline();return p,json.loads(line)
rows=[]
for i in range(20):
 d=Path(tempfile.mkdtemp(prefix='vip-p01-',dir='/tmp'));d.chmod(0o700)
 barrier=d/'GO'
 ps=[subprocess.Popen([PY,S,'owner',str(d),'release-A',str(barrier)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
 time.sleep(.02); barrier.write_text('go')
 out=[json.loads(p.stdout.readline()) for p in ps]; ready=[(p,x) for p,x in zip(ps,out) if x['event']=='READY']; busy=[x for x in out if x['event']=='BUSY']
 if len(ready)!=1 or len(busy)!=1: rows.append({'i':i,'error':'not_exactly_one_owner','out':out})
 else:
  p,meta=ready[0]; clients=[json.loads(subprocess.check_output([PY,S,'client',str(d),'release-A'],text=True)) for _ in range(2)]
  same=len({x['owner_id'] for x in clients})==1 and all(x['owner_id']==meta['owner_id'] for x in clients)
  sock=Path(d/'owner.sock');inode_before=sock.stat().st_ino
  second=subprocess.run([PY,S,'owner',str(d),'release-A'],capture_output=True,text=True)
  busy_while_live=json.loads(second.stdout.strip())['event']=='BUSY'
  inode_preserved=sock.stat().st_ino==inode_before
  mismatch=json.loads(subprocess.check_output([PY,S,'client',str(d),'release-B'],text=True))
  p.kill();p.wait(timeout=2)
  # Preserve the stale socket and a deliberately obsolete PID record; only the released lock permits safe probing/unlink.
  (d/'owner.pid').write_text('99999999\n')
  p2,meta2=start(d)
  c2=json.loads(subprocess.check_output([PY,S,'client',str(d),'release-A'],text=True))
  rows.append({'i':i,'one_owner':len(ready)==1 and len(busy)==1,'client_identity_shared':same,'second_owner_busy':busy_while_live,'socket_unchanged_while_live':inode_preserved,'mismatch_status':mismatch['status'],'stale_socket_removed_after_lock':meta2.get('stale_socket_removed'),'stale_pid_ignored':c2.get('owner_id')==meta2['owner_id'],'runtime_dir_mode':meta['dir_mode'],'socket_mode':meta['socket_mode']})
  p2.kill();p2.wait(timeout=2)
  for child in ps:
   if child.poll() is None:child.kill();child.wait()
fail=[r for r in rows if 'error'in r or not all([r['one_owner'],r['client_identity_shared'],r['second_owner_busy'],r['socket_unchanged_while_live'],r['mismatch_status']=='INCOMPATIBLE_RELEASE',r['stale_socket_removed_after_lock'],r['stale_pid_ignored'],r['runtime_dir_mode']=='0o700',r['socket_mode']=='0o600'])]
print(json.dumps({'iterations':len(rows),'failures':fail,'rows':rows},indent=2))
