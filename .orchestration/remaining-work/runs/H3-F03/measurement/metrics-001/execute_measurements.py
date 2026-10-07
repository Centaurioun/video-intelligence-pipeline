"""Bounded synthetic measurements against exact read-only F01/F02 candidates."""
import hashlib, json, sys, time, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
F01_ROOT = Path('/private/tmp/h3-f03-dependency-f01-20261007')
F02_ROOT = Path('/private/tmp/h3-f03-dependency-f02-20261007')
sys.path[:0] = [str(F01_ROOT / 'src'), str(F02_ROOT / 'src')]
import gate2
gate2.__path__.extend([str(F01_ROOT / 'src' / 'gate2'), str(F02_ROOT / 'src' / 'gate2')])
from gate2.workload import WorkloadSpec, generate
from gate2.recovery import RecoveryBinding, RecoveryHarness
from gate2.measure import Measurement
from gate0.identity import digest_json

F01_SHA='cf8567cbbba321e79059b5e029e58c326dee9d01'; F01_TREE='9d9b34accb355024b1936ebee08af5d7e158c36f'
F02_SHA='83bfb1732e18d58688a008fae27785c9f6c6e4ee'; F02_TREE='a4bcb06e8b7885da045d525ff25c14529007c7d0'
WORKLOAD={"jobs":4,"stages":3,"artifact_bytes_per_stage":64,"cost_units_per_first_stage":5,"concurrency":1,"repetitions":2,"seed":20261007,"fault":"after_side_effect_before_completion"}
BOUNDS={"max_generated_artifact_bytes":8000000,"max_wall_time_ms":30000,"jobs":[1,100],"stages":[1,20],"artifact_bytes_per_stage":[1,1000000],"repetitions":[1,100],"concurrency":[1,1]}
CONFIG={"generator":"F02 gate2.workload.generate","recovery":"F02 gate2.recovery.RecoveryHarness","timer":"time.perf_counter_ns","resource_class":"HEAVY_CPU","concurrency":1}
FAULT={"crash_point":"after_side_effect_before_completion","once_per_repetition":True,"recovery_attempts":2}
freeze={"schema":"h3-f03.metrics-preregistration.v1","scope":"synthetic_generated_only","dependencies":{"F01":{"sha":F01_SHA,"tree":F01_TREE},"F02":{"sha":F02_SHA,"tree":F02_TREE}},"workload":WORKLOAD,"bounds":BOUNDS,"configuration":CONFIG,"fault_schedule":FAULT,"metrics":[{"metric_id":"fixture_generation_wall_time","unit":"milliseconds","bound_max":30000},{"metric_id":"restart_recovery_wall_time","unit":"milliseconds","bound_max":30000},{"metric_id":"idempotent_duplicate_applications","unit":"applications","bound_max":10000},{"metric_id":"peak_memory","unit":"bytes","bound_max":100000000},{"metric_id":"materialization_latency","unit":"milliseconds","bound_max":30000}],"evidence_class":"MEASURED for observed runtime/count carriers; NOT_OBSERVED where carrier absent","correction":"Parent corrected F01 expected tree transcription; exact checkout tree verified against overlay."}
freeze_bytes=json.dumps(freeze,sort_keys=True,separators=(',',':')).encode()
freeze_digest=hashlib.sha256(freeze_bytes).hexdigest()
freeze_path=HERE/'preregistration.json'; digest_path=HERE/'freeze.sha256'
if freeze_path.exists() or digest_path.exists():
    if not freeze_path.exists() or not digest_path.exists() or freeze_path.read_bytes().rstrip(b'\n') != freeze_bytes or digest_path.read_text().strip() != freeze_digest:
        raise RuntimeError('frozen preregistration changed; refusing observations')
else:
    freeze_path.write_bytes(freeze_bytes+b'\n')
    digest_path.write_text(freeze_digest+'\n')

# F02 WorkloadSpec requires the exact F01 generation and its historic C04/E05 identity labels.
spec=WorkloadSpec(jobs=4,stages=3,artifact_bytes=64,cost_units=5,fault_position=1,seed=20261007,
                  f01_sha=F01_SHA,c04_sha='5d482a1016b97d663c57ad31d8bac21c19c8c799',
                  e05_sha='e52b91d38a9f9c6651a4203eccbe59b03d908905',
                  config_digest=hashlib.sha256(json.dumps(CONFIG,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                  concurrency=1,repetitions=2)
fixture_times=[]; fixture=None
for rep in range(2):
    start=time.perf_counter_ns(); fixture=generate(spec); elapsed=(time.perf_counter_ns()-start)/1e6
    fixture_times.append({"repetition":rep+1,"value":elapsed,"unit":"milliseconds","fixture_digest":fixture.fixture_digest,"generated_bytes":4*3*64})

class Adapter:
    def __init__(self): self.completed=set(); self.effects=set(); self.apply_calls=0
    def validate_receipt(self, identity): return identity=='receipt:synthetic-f03'
    def reconcile_sqlite_tail(self): pass
    def start_or_resume(self,bound): return ('op-1','op-2')
    def is_complete(self,op): return op in self.completed
    def apply_idempotent(self,op): self.apply_calls+=1; self.effects.add(op)
    def mark_complete(self,op): self.completed.add(op)
    def state_digest(self): return hashlib.sha256(json.dumps(sorted(self.effects)).encode()).hexdigest()

recovery_rows=[]
for rep in range(2):
    adapter=Adapter(); workload_digest=fixture.fixture_digest
    binding=RecoveryBinding(f01_sha=F01_SHA,c04_sha='5d482a1016b97d663c57ad31d8bac21c19c8c799',e05_sha='e52b91d38a9f9c6651a4203eccbe59b03d908905',workload_digest=workload_digest,configuration_digest=spec.config_digest,previous_manifest_digest='1'*64,current_manifest_digest='2'*64,generation_id=f'f03-synthetic-{rep+1}',semantic_space_id='f03-synthetic-space',receipt_identity='receipt:synthetic-f03')
    with tempfile.TemporaryDirectory(prefix='h3-f03-recovery-') as tmp:
        harness=RecoveryHarness.open(Path(tmp)/'checkpoint.json',binding,adapter)
        start=time.perf_counter_ns()
        try: harness.run(crash_point='after_side_effect_before_completion')
        except RuntimeError as exc:
            if str(exc)!='synthetic crash after side effect before completion': raise
        harness.run()
        elapsed=(time.perf_counter_ns()-start)/1e6
    recovery_rows.append({"repetition":rep+1,"wall_ms":elapsed,"apply_calls":adapter.apply_calls,"unique_effects":len(adapter.effects),"duplicate_applications":adapter.apply_calls-len(adapter.effects),"completed":len(adapter.completed)})

# Immutable raw carriers: each row is the measured value source for a receipt observation.
carriers={"fixture_generation_wall_time":fixture_times,"restart_recovery_wall_time":[{"repetition":r['repetition'],"value":r['wall_ms'],"unit":"milliseconds"} for r in recovery_rows],"idempotent_duplicate_applications":[{"repetition":r['repetition'],"value":r['duplicate_applications'],"unit":"applications"} for r in recovery_rows]}
for name,rows in carriers.items():
    (HERE/f'{name}.raw.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n')

def carrier(name):
    p=HERE/f'{name}.raw.json'; return {"carrier_path":p.name,"carrier_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
obs=[]
for metric, rows in carriers.items():
    for row in rows:
        typed=Measurement.measured(metric_id=metric,value=row['value'],unit=row['unit'],derivation=f"raw carrier {metric}.raw.json repetition {row['repetition']}")
        obs.append({**typed.to_dict(),"status":"MEASURED",**carrier(metric),"dependency_id":"F02" if metric!='fixture_generation_wall_time' else "F01+F02","candidate_sha":F02_SHA,"candidate_tree":F02_TREE,"freeze_digest":freeze_digest,"workload_digest":fixture.fixture_digest,"config_digest":spec.config_digest,"fault_schedule_digest":hashlib.sha256(json.dumps(FAULT,sort_keys=True,separators=(',',':')).encode()).hexdigest(),"repetition":row['repetition']})
for metric,unit,reason in [("peak_memory","bytes","No memory instrumentation/carrier in the approved apparatus."),("materialization_latency","milliseconds","No materialization operation exists in the bounded synthetic apparatus.")]:
    obs.append({"metric_id":metric,"status":"NOT_OBSERVED","value":None,"unit":unit,"evidence_class":None,"carrier_path":None,"carrier_sha256":None,"dependency_id":"F02","candidate_sha":F02_SHA,"candidate_tree":F02_TREE,"freeze_digest":freeze_digest,"workload_digest":fixture.fixture_digest,"config_digest":spec.config_digest,"fault_schedule_digest":hashlib.sha256(json.dumps(FAULT,sort_keys=True,separators=(',',':')).encode()).hexdigest(),"repetition":1,"reason":reason})
receipt={"schema":"h3-f03.measurement-receipt.v1","scope":"synthetic_generated_only","dependencies":{"F01":{"sha":F01_SHA,"tree":F01_TREE},"F02":{"sha":F02_SHA,"tree":F02_TREE}},"corrections":[freeze['correction']],"preregistration":{"path":"preregistration.json","freeze_digest":freeze_digest},"workload":WORKLOAD,"bounds":{"max_generated_artifact_bytes":8000000,"max_wall_time_ms":30000},"configuration":CONFIG,"fault_schedule":FAULT,"workload_digest":fixture.fixture_digest,"measurements":obs,"metrics_summary":{"fixture_generation_wall_time":{"n":2,"min_ms":min(x['value'] for x in fixture_times),"max_ms":max(x['value'] for x in fixture_times)},"restart_recovery_wall_time":{"n":2,"min_ms":min(x['wall_ms'] for x in recovery_rows),"max_ms":max(x['wall_ms'] for x in recovery_rows)},"duplicate_applications":[r['duplicate_applications'] for r in recovery_rows],"completed_operations":[r['completed'] for r in recovery_rows]},"decision_disposition":"measurement evidence only; no mechanism disposition made in this lane","mechanisms":[],"mechanism_adopted":False,"production_eligible":False,"gate_promotion":False,"attempt4_values_used_as_current_evidence":False}
(HERE/'measurement.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
print(json.dumps({"freeze_digest":freeze_digest,"fixture_digest":fixture.fixture_digest,"measurement_count":len(obs),"measured":sum(x['status']=='MEASURED' for x in obs),"not_observed":sum(x['status']=='NOT_OBSERVED' for x in obs),"fixture_bytes":4*3*64,"recovery":recovery_rows},sort_keys=True))
