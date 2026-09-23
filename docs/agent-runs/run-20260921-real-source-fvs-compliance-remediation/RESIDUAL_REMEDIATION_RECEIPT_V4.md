# V4 authorization/evidence remediation receipt

status=READY
control_packet=d2bf9ffca0659eaa073b5b50751412d22368360b
execution_branch=integration/real-source-fvs-integration-v1
product_head=cf3ad5a5656c484fa300e3a1aec3d2e408ab103c
root_cause_auth=runtime_constructed_before_exact_owner_scope_validation_and_operation_scope_widened
root_cause_evidence=gate3_refinement_evidence_digest_not_recomputed_and_probe_locator_duplicated
real_media_accessed=NO
real_preview_executed=NO
provider_network_activity=NO_OBSERVED
model_download=NO
canonical_main_changed=NO

## RED/GREEN evidence

- `tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py`: 16 passed
  after the V4 validator; its RED contract is persisted in
  `lanes/v4_auth_red.md`.
- `tests/vip_fvs/adversarial/test_v4_refinement_evidence.py`: 3 passed after
  Gate-3 digest recomputation and probe cross-binding; its RED contract is
  persisted in `lanes/v4_evidence_red.md`.
- Full `tests/vip_fvs`: 232 passed.
- `tests/gate0 tests/gate3`: 180 passed.
- `experiments/persistent_local_index/tests`: 179 passed, 10 skipped.

## V4 implementation

- `require_prepare_authorization()` validates the owner digest, source/query,
  model, index/output, stream, local-only, expiry/revocation, and exact six-stage
  operation scope before `_real_runtime()`.
- The derived request preserves the owner `allowed_stages`; no stages are
  manufactured. Runtime semantic-space identity is revalidated after runtime
  construction.
- `_load_authoritative_refinement()` uses
  `gate3.authority.assert_evidence_digest()` and requires the recomputed digest
  to match both the persisted record and sealed ReviewBundle summary.
- Persisted source-probe reference/digest must equal the sealed ReviewBundle
  source probe authority.

## Independent review

Final independent certification: `lanes/v4_final_cert_b.md`, candidate
`cf3ad5a5656c484fa300e3a1aec3d2e408ab103c`, verdict PASS. It reports 21
focused V4/auth/evidence/plan tests, 225 full VIP tests, and 17 Gate-3
authority/preview regressions passing.

The generic workspace verifier's known pre-existing failures remain separate
from this bounded product remediation: non-main checkout, reference-pack
integrity, prototype `.env.local`, and historical `src/vip_fvs/real_receipt.py`
allowlist. Secret scanning passes.
