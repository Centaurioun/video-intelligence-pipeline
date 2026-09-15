#!/usr/bin/env python3
import argparse,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt,measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.discriminating import build_discriminating_report,REPORT_NAME
TOOL={'name':'gate3-deterministic','version':'0.1.0'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate-sha',default='UNBOUND');ap.add_argument('--passed',type=int,default=0);ap.add_argument('--evidence-dir',default='docs/gate3/evidence');ap.add_argument('--run-manifest',default=None,help='persisted authoritative run manifest the receipt consumes (default: <evidence-dir>/../run-manifest.json, the path scripts/run-gate3-suite.sh persists)');ap.add_argument('--suite-command',default='bash scripts/run-gate3-suite.sh');args=ap.parse_args()
 e=pathlib.Path(args.evidence_dir);e.mkdir(parents=True,exist_ok=True);resource=e/'lease-evidence.json'
 # FR-07 D3: the shipped entry point must CONSUME the exact persisted run manifest, not only the
 # library API. Absent manifest stays fail-closed (build_receipt reports RUN_MANIFEST_FILE_ABSENT).
 manifest=pathlib.Path(args.run_manifest) if args.run_manifest else e.parent/'run-manifest.json'
 if not resource.exists():
  print(json.dumps({'error':'NO_RESOURCE_EVIDENCE','path':str(resource)}));return 2
 with scratch_dir('receipt-media') as media:
  c=generate_fixture('cfr_4s_shape',media,out_name='receipt.mp4');m=parse_iso_bmff_timing(c['path']);(e/'container-measurement.json').write_text(json.dumps(measurement_record(m),indent=2,sort_keys=True));t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks']);r=refine(t,(0,50),attempt_id='receipt-attempt',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='receipt-revision',source_content_digest=c['sha256'],stream_index=0,container_path=c['path']);run_verification(evidence_dir=str(e),subjects=[r],container_path=c['path'],attempt_id='receipt-attempt');v=generate_fixture('vfr_nonuniform',media,out_name='vfr.mp4');build_discriminating_report(control_path=c['path'],fixture_path=v['path'],verifier_attempt_id='receipt-attempt',out_dir=str(e));rc=build_receipt(candidate_sha=args.candidate_sha,suite_command=args.suite_command,passed=args.passed,verifier_report_path=str(e/'verification-report.json'),container_measurement_path=str(e/'container-measurement.json'),resource_evidence_path=str(resource),subject_ref=r['refinement_id'],discriminating_report_path=str(e/REPORT_NAME),expected_verifier_attempt_id='receipt-attempt',control_container_path=c['path'],fixture_container_path=v['path'],run_manifest_path=str(manifest),out_dir=str(e))
  md=['# Gate-3 implementation receipt','','Maturity: **M1_CONTRACTED**. No promotion performed.','',f"- m3_would_be_claimable: `{rc['m3_would_be_claimable']}`",f"- blocked_by: `{rc['m3_blocked_by']}`",'','## NOT_OBSERVED']+[f'- `{x}`' for x in rc['NOT_OBSERVED']]
  pathlib.Path('docs/gate3').mkdir(parents=True,exist_ok=True);pathlib.Path('docs/gate3/implementation-receipt.md').write_text('\n'.join(md)+'\n')
 print(json.dumps({'m3_would_be_claimable':rc['m3_would_be_claimable'],'m3_blocked_by':rc['m3_blocked_by'],'run_manifest':str(manifest),'run_manifest_present':manifest.is_file(),'evidence_errors':rc['evidence_errors']},indent=2));return 0 if rc.get('m3_would_be_claimable') else 1 if rc['m3_would_be_claimable'] else 1
if __name__=='__main__':raise SystemExit(main())
