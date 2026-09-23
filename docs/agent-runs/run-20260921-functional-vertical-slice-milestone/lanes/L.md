# Lane L — FVS adversarial provenance

STATUS=COMPLETED_WITH_FINDING
LANE=L
BASE=e722a7828a0dd850f6528ecdad032731b6d5f157
MODEL_REASONING=GPT-5.6 Luna / Medium (effective settings requested by lane contract; no runtime metadata surface was available in this shell)

## Scope

Added only `tests/vip_fvs/adversarial/test_provenance_authority.py`. The tests attack:

- reuse of an inventory digest after the source path is replaced;
- forged indexed/source digests;
- source mutation during Gate-3 measurement;
- confusion between opaque logical revision IDs and byte SHA-256 content identity.

## Verification

- `python3 -m compileall -q src tests/vip_fvs/adversarial/test_provenance_authority.py` — PASS.
- `git diff --check` — PASS.
- Pytest could not run: neither `pytest` nor a Python installation with the pytest module is available in this lane.

## Finding

The final test intentionally documents a production gap: `inventory_source` currently accepts a digest-shaped `revision_id` when policy scope matches it. The test expects fail-closed rejection, so it is expected to fail until the source identity boundary validates logical revision IDs independently of content digests. No production files were changed under this lane.

## Handoff

Cherry-pick the commit onto the FVS integration branch. Preserve the expected-failing identity test as the remediation contract, or adjudicate it against the canonical revision-ID syntax before integration.
