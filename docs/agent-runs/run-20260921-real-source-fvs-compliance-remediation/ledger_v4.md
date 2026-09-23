# V4 remediation ledger

run_id=run-20260921-real-source-fvs-compliance-remediation-v4
execution_branch=integration/real-source-fvs-integration-v1
base_sha=3c7582ff325115129ad58f7baf9e8da149417f69
control_packet=d2bf9ffca0659eaa073b5b50751412d22368360b
canonical_main=aed09ca6404c20609d6d14bd11e46e8392254fb9
real_media_accessed=NO
provider_network_activity=NO_OBSERVED
model_download=NO

## Discovery lanes

- `lanes/v4_auth_audit.md`: runtime ordering and operation-scope widening reproduced.
- `lanes/v4_evidence_audit.md`: missing Gate-3 digest recomputation and duplicate
  source-probe authority reproduced.
- `lanes/v4_auth_red.md`: pre-runtime authorization RED contract.
- `lanes/v4_evidence_red.md`: evidence/probe RED contract.

## Candidate

Product candidate: `cf3ad5a5656c484fa300e3a1aec3d2e408ab103c` (`Close V4
authorization and evidence boundaries` plus exact operation-scope
preservation). Independent final review is persisted at
`lanes/v4_final_cert_b.md` with PASS verdict.

Final execution branch HEAD is advanced by evidence/test/memo commits after
the product candidate; it must be fetched and compared before terminal closeout.
