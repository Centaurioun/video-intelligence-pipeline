# T00 scoped re-review

run_id=issue9-gate0-20260912
lane_id=T00-rereview
model=gpt-5.6-luna
reasoning=medium
review_base=aa5e6228aa44811269c0daf7f79b2703c86d3e5a
review_head=a538e92
review_scope=aa5e6228aa44811269c0daf7f79b2703c86d3e5a..a538e92

## Verdict

REQUEST_CHANGES — the two configuration-contract findings are addressed and
no new implementation breakage was found, but the TDD evidence finding remains
open: the required pytest test command still cannot execute in the available
runtime. The task should not be accepted as a clean gate until the approved
pytest runtime is available and the focused test suite is run.

## Prior findings

### ADDRESSED — required ownership fields

`config/gate0/default.json` now contains `policy.gate_owner_id` and
`policy.review_input.authorized_root`. Both are listed in the loader's required
fields, represented as required fields in the schema, and asserted by the
default-config test.

### ADDRESSED — nested closed schema and loader enforcement

`schemas/gate0/config.json` now describes required nested fields, types,
constants/enums, array cardinalities, retention-class closure, and nested
`additionalProperties: false` boundaries. `load_config()` loads that schema
from the repository and applies `_validate_schema()` before the existing
invariant checks. Direct probes against the fixed tree rejected an unknown
`review_input` field, a missing `gate_owner_id`, and an invalid provider-boundary
enum. No new breakage was observed in the fixed range.

### NOT ADDRESSED — required TDD execution evidence

The lane memo truthfully records that the exact required command
`PYTHONPATH=src python -m pytest tests/gate0/unit/test_config.py -q` cannot
start because `python` is absent, and the available `python3` has no pytest.
Re-review reproduced the latter failure in an extracted `a538e92` tree:
`python3 -m pytest ...` exits before collection with `No module named pytest`.
The fallback checks do not substitute for the required behavior-test evidence.

## Verification performed

- Extracted commit `a538e92` into a temporary review tree without modifying
  repository source files.
- `PYTHONPATH=src python3 -m py_compile src/gate0/config.py scripts/verify-gate0.py` — pass.
- Direct `load_config()` smoke probe — pass; observed owner `gate0-owner` and
  authorized root `tests/gate0/fixtures/review-input`.
- Direct rejection probes for unknown nested field, missing owner, and bad enum
  — all rejected with the expected `ConfigError` class/messages.
- `python3 scripts/verify-gate0.py --config --digests` — exit 0; emitted the
  expected config and lock digests and `runtime_feasibility=NOT_OBSERVED`.
- `PYTHONPATH=src python3 -m pytest tests/gate0/unit/test_config.py -q` —
  blocked before collection: `No module named pytest`.

## New-breakage check

No new correctness, scope, provider/network, credential, media, or schema-loader
regression was identified in `aa5e6228aa44811269c0daf7f79b2703c86d3e5a..a538e92`.
The remaining issue is the pre-existing environment/TDD gate, not a new code
defect introduced by the fix.
