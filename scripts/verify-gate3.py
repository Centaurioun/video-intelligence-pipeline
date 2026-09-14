#!/usr/bin/env python3
"""Independent Gate-3 verifier entry point.

R-04.a: this wrapper previously returned exit 0 unconditionally and could only run the
no-subject diagnostic path, so it reported success while its own mandatory checks FAILed.
It now reaches a SUBJECT-BEARING verification path and exits non-zero unless every mandatory
check is PASS and the attestation agreement is AGREE. The emitted JSON is the authority; the
exit code is a convenience that must not disagree with it.
"""
import argparse,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))


def _subjects_from_fixture(evidence_dir,recipe):
    """Synthesize one honest synthetic source, refine it from its own named bytes, return the pair."""
    from gate3.fixturegen import generate_fixture
    from gate3.container import parse_iso_bmff_timing
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine
    out=pathlib.Path(evidence_dir);out.mkdir(parents=True,exist_ok=True)
    # The synthetic container must OUTLIVE the verification (a TemporaryDirectory would delete it),
    # so it is materialized beside the evidence and its digest is reported with the attestation.
    d=out/"verify-fixture";d.mkdir(parents=True,exist_ok=True)
    o=generate_fixture(recipe,str(d),out_name="verify.mp4")
    m=parse_iso_bmff_timing(o["path"])
    t=PtsTable(TimeBase(1,m["media_timescale"]),m["pts_ticks"])
    end=m["pts_ticks"][-1]
    r=refine(t,(m["pts_ticks"][0],end),attempt_id="verify-gate3-attempt",
             tool_identity={"name":"verify-gate3","version":"1"},
             time_domain="source_pts",precision="source-pts",
             source_revision_id="verify-gate3-revision",
             source_content_digest=o["sha256"],stream_index=m["stream_index"],
             container_path=o["path"])
    if not isinstance(r,dict) or "blocked" in r:
        raise SystemExit(f"verify-gate3: could not build an honest subject: {r}")
    return [r],o["path"]


def main():
    ap=argparse.ArgumentParser(description="Gate-3 independent verifier (subject-bearing).")
    ap.add_argument('--evidence-dir',default='docs/gate3/evidence')
    ap.add_argument('--container',default=None,
                    help="named source bytes to re-derive against; omitted => synthesize a synthetic fixture")
    ap.add_argument('--fixture-recipe',default='cfr_4s_shape',
                    help="synthetic recipe used when --container is omitted")
    ap.add_argument('--no-subjects',action='store_true',
                    help="run the diagnostic no-subject path (never certification authority)")
    args=ap.parse_args()

    from gate3.verify import run_verification,mandatory_checks_passed

    if args.no_subjects:
        rep=run_verification(evidence_dir=args.evidence_dir)
    else:
        if args.container:
            rep=_verify_existing(args.evidence_dir,args.container)
        else:
            subjects,container=_subjects_from_fixture(args.evidence_dir,args.fixture_recipe)
            rep=run_verification(evidence_dir=args.evidence_dir,subjects=subjects,container_path=container)

    checks=rep.get("checks") or []
    agreement=(rep.get("attestation") or {}).get("agreement")
    all_pass=bool(checks) and all(isinstance(c,dict) and c.get("result")=="PASS" for c in checks)
    try: ok,missing=mandatory_checks_passed(rep)
    except Exception: ok,missing=(all_pass,[])
    verdict=bool(ok) and all_pass and agreement=="AGREE"

    print(json.dumps(rep,indent=2,sort_keys=True))
    if not verdict:
        failed=[c.get("check") for c in checks if not (isinstance(c,dict) and c.get("result")=="PASS")]
        print(f"verify-gate3: FAIL agreement={agreement!r} not_pass={failed} missing={missing}",
              file=sys.stderr)
        return 1
    print("verify-gate3: PASS",file=sys.stderr)
    return 0


def _verify_existing(evidence_dir,container):
    """Re-derive against caller-supplied named bytes using a refinement built from those bytes."""
    from gate3.verify import run_verification
    from gate3.container import parse_iso_bmff_timing
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine
    m=parse_iso_bmff_timing(container)
    t=PtsTable(TimeBase(1,m["media_timescale"]),m["pts_ticks"])
    r=refine(t,(m["pts_ticks"][0],m["pts_ticks"][-1]),attempt_id="verify-gate3-attempt",
             tool_identity={"name":"verify-gate3","version":"1"},
             time_domain="source_pts",precision="source-pts",
             source_revision_id="verify-gate3-revision",
             source_content_digest=m["source_bytes_sha256"],stream_index=m["stream_index"],
             container_path=container)
    return run_verification(evidence_dir=evidence_dir,subjects=[r],container_path=container)


if __name__=='__main__':
    raise SystemExit(main())
