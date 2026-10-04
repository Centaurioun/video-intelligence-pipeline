"""Read-only, exact-parent lost-update and evidence identity audit."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
P='.orchestration/remaining-work/'
L='d888ddbed37eada58bfdf041295f02afdef4d9fd'; A='53bea4feb3b64ab009b1ccfce5ad8167ff838018'
def git(*args): return subprocess.check_output(['git','-C',str(ROOT),*args])
def load(ref,p): return json.loads(git('show',ref+':'+p))
def current(p): return json.loads((ROOT/p).read_bytes())
def keyed(items,key): return {v[key]:v for v in items}
def flat(x,p=''):
 if isinstance(x,dict):
  return {k2:v2 for k,v in x.items() for k2,v2 in flat(v,p+'/'+k).items()}
 if isinstance(x,list) and x and all(isinstance(v,dict) and ('id' in v or 'task_id' in v) for v in x):
  return flat({v.get('id',v.get('task_id')):v for v in x},p)
 return {p:x}
at= current(P+'atlas/atlas.json'); ln=keyed(load(L,P+'atlas/atlas.json')['nodes'],'id'); an=keyed(load(A,P+'atlas/atlas.json')['nodes'],'id'); ns=keyed(at['nodes'],'id')
for n in ns:
 if n not in {'H3-A03','H3-A04','H3-E01','H3-E02'}: assert ns[n]==ln[n], 'Ledger node changed '+n
assert ns['H3-A03']==dict(ln['H3-A03'],state='VERIFIED',verification_ref=P+'runs/H3-A03/verification-batch008.json')
assert ns['H3-A04']==dict(an['H3-A04'],state='VERIFIED',verification_ref=P+'runs/H3-A04/verification/receipt.json',candidate_generation=ns['H3-A04']['candidate_generation'])
assert ns['H3-A04']['candidate_generation']==dict(sha='56e6b975840a067c9ee66e15086d24d1a660d78e',tree='ec8b12370f72d1dce351860e612614304987fb50',prompt_core_version='h3-a04-core-v1.0.2',overlay_version='h3-a04-build-overlay-v1.0.2-canonical-main-a03-20261004',contract_fingerprints={c['id']:c['fingerprint'] for c in an['H3-A04']['consumed_contracts']})
ec=dict(an['H3-E01']['candidate_generation'],sha='fe8bb575866522939d93a535ff1dab132bd25c4f',tree='63688e31fb063509ad23c64551dee519e2997b14')
F='78d6c3b26ee877e11cfadc94a4ba0643a4ad8044'
assert ns['H3-E01']==dict(an['H3-E01'],state='VERIFIED',candidate_generation=ec,produced_contracts=[{'id':'gate3_refinement','fingerprint':F}],verification_ref=P+'runs/H3-E01/verification/numerator-binding-exact-candidate-verification-20261004.json',problem_ids=[])
assert ns['H3-E02']==an['H3-E02']; assert ns['H3-E03']==an['H3-E03']
assert ns['H3-E02']['state']=='STALE_IN_FLIGHT'; assert ns['H3-E03']['state']=='DIRTY_BY_CONTRACT_DELTA'
for n in ['H3-A05','H3-E02','H3-E03']: assert ns[n]['candidate_generation'] is None
assert ns['H3-A05']['state']=='PLANNED'
assert at==dict(load(L,P+'atlas/atlas.json'),nodes=at['nodes'],contract_registry=dict(load(L,P+'atlas/atlas.json')['contract_registry'],gate3_refinement=F))
reg=current(P+'atlas/contract-registry.json'); old=load(L,P+'atlas/contract-registry.json')
expected=json.loads(json.dumps(old))
for e in expected['entries']:
 if e['id']=='gate3_refinement': e.update(fingerprint=F,source='src/gate3/refinement.py@fe8bb575866522939d93a535ff1dab132bd25c4f')
assert reg==expected
assert at['contract_registry']['persistent_index_indexer']=='8400a3fb52945a539995b041f72f1c1370f64d40'
idx=current(P+'prompts/index.json'); ix=load(L,P+'prompts/index.json'); ae=keyed(load(A,P+'prompts/index.json')['entries'],'task_id')
for e in ix['entries']:
 if e['task_id']=='H3-A04': e.update(ae['H3-A04'])
 if e['task_id'] in ['H3-A03','H3-A04','H3-E01']: e['atlas_state']='VERIFIED'
assert idx==ix
state=current(P+'controller-state.json'); expected=load(A,P+'controller-state.json')
for k in ['last_reconciliation_ref','reconciliation_verification_ref']: expected[k]=P+'reconciliation/controller-convergence-ledger-a03-a04-e01-20261004/reconciliation.json'
assert state==expected
immutable=[]
for p in git('ls-tree','-r','--name-only',L,P+'atlas/contract-transition-ledger.json',P+'prompts/H3-C03/v1.0.1',P+'runs/H3-E01/problems').decode().splitlines():
 assert (ROOT/p).read_bytes()==git('show',L+':'+p),p;immutable.append(p)
assert (ROOT/'scripts/remaining_work_authority.py').read_bytes()==git('show',A+':scripts/remaining_work_authority.py')
recon=current(P+'reconciliation/controller-convergence-ledger-a03-a04-e01-20261004/reconciliation.json')
for e in recon['verification_evidence']:
 data=(ROOT/e['path']).read_bytes(); assert hashlib.sha256(data).hexdigest()==e['sha256']; assert data==git('show',e['source_commit']+':'+e['path']); assert git('hash-object',str(ROOT/e['path'])).decode().strip()==e['git_blob']
assert (ROOT/recon['historical_transition_ref']).read_bytes()==git('show',A+':'+recon['historical_transition_ref'])
assert git('rev-parse','fe8bb575:src/gate3/refinement.py').decode().strip()==F
assert git('rev-parse','fe8bb575^').decode().strip()=='f23336790bd0e78cbc44d68a3d958749206839dd'
assert git('rev-parse','56e6b975^').decode().strip()=='f688cd74a6a2614dcac4d3199ad70c5586618155'
assert not git('diff',L,'--','src','experiments','prototypes','schemas')
fields=[]
for p in ['atlas/atlas.json','atlas/contract-registry.json','controller-state.json','prompts/index.json']:
 lf,af,cf=flat(load(L,P+p)),flat(load(A,P+p)),flat(current(P+p))
 for k in sorted(lf.keys()|af.keys()|cf.keys()):
  l,a,c=lf.get(k),af.get(k),cf.get(k)
  if l!=a or l!=c:
   fields.append(dict(file=p,field=k,ledger=l,authority=a,converged=c,disposition='PRESERVE_LEDGER' if c==l else 'IMPORT_AUTHORITY' if c==a else 'OWNER_REQUESTED_EXACT_VERIFICATION_ADOPTION'))
print(json.dumps(dict(status='PASS',base_ledger=L,merged_authority=A,authoritative_field_checks='FULL_NODE_AND_REGISTRY_EQUALITY; PROMPT_INDEX_AND_CONTROLLER_FIELD_EQUALITY',immutable_paths=immutable,exact_evidence_files=len(recon['verification_evidence']),product_diff='EMPTY',fields=fields),indent=2))
