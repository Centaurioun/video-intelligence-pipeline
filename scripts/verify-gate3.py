#!/usr/bin/env python3
import argparse,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
from gate3.verify import run_verification
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--evidence-dir',default='docs/gate3/evidence');args=ap.parse_args();rep=run_verification(evidence_dir=args.evidence_dir);print(json.dumps(rep,indent=2,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
