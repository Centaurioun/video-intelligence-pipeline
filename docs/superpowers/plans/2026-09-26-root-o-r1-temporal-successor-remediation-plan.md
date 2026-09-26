# Root-O R1 Temporal Successor Remediation Plan

> **For agentic workers:** Use superpowers:test-driven-development, systematic-debugging, requesting-code-review, receiving-code-review, and verification-before-completion. Use the Codex parallel sub-agent execution profile.

**Goal:** Repair the two confirmed Root-G temporal-contract defects on the exact blocked convergence candidate and produce a freshly certified successor candidate ready for Root-O re-certification.

**Base candidate:** `d9cd3b5275715821e39465d1ec5bc7d1dd84723b`

**Blocked convergence evidence:** `b0f8fdcbad486a39278a91c13f39c01d8f9f7d65`

## Exact write surface

Product:
- `src/vip_fvs/real_source_service.py`

Test:
- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

Evidence:
- exact root evidence files defined by the task packet.

No other product/test/script/schema/config path is authorized.

## Frozen contract to preserve

The authoritative frame projection:
- selected-stream frame records only;
- alias order `best_effort_timestamp -> pts -> pkt_pts`;
- first valid alias wins;
- exact non-boolean `int`, or exact-format signed decimal string with at most one optional leading minus and digits only;
- malformed earlier alias falls through;
- no float/rounding/truncation/DTS coercion;
- projection preserves encounter order and duplicate multiplicity.

The interval:
- start must be a member of that projection;
- end is the **least** authoritative tick strictly greater than start;
- no packet/top-level/semantic/nominal-rate fallback.

## Mandatory RED tests before product edit

Add focused tests in `test_real_source_temporal_authority.py` proving current candidate fails:

1. whitespace-padded `best_effort_timestamp=" 40 "` is invalid and a later valid `pts` alias is used;
2. `best_effort_timestamp="--40"` is invalid and does not raise raw `ValueError`; later valid `pts="40"` is used;
3. `best_effort_timestamp="+40"` is invalid and falls through;
4. an `int` subclass is not accepted as an exact integer presentation tick and falls through;
5. valid negative decimal string such as `"-40"` remains accepted;
6. projection `(40, 120, 80)` remains exactly that ordered tuple, while interval for start `40` ends at `80`.

Observe the intended RED before editing product.

## Minimal implementation

Inside `real_source_service.py`:

- make the authoritative presentation-tick parser non-coercive;
- no `.strip()`, no `.lstrip()`, no numeric float conversion;
- exact integer acceptance should use exact type semantics required by the frozen contract;
- signed string acceptance should use exact full-shape validation before `int()`, so malformed strings return invalid rather than raise;
- malformed aliases continue to the next alias.

For interval selection:
- preserve `_frame_presentation_pts` encounter order/multiplicity;
- select end with the minimum value strictly greater than start;
- do not sort/deduplicate the projection itself.

Do not change `_observed_pts`; it is diagnostics-only under the frozen Root-G design unless a failing authorized test proves the product repair cannot be correct without widening scope. If widening is required, STOP with `BLOCKED_AUTHORITY_SCOPE`.

## Required verification

After GREEN:

- focused new temporal nodes;
- complete `tests/vip_fvs/unit/test_real_source_temporal_authority.py`;
- complete VIP-FVS suite;
- exact Root-G protected 132-node surface, adjusted only if the newly added authorized temporal tests intentionally increase the count; preserve and report both old protected 132 surface and new successor-specific nodes separately rather than silently relabeling 132;
- generated local ffprobe/product-path proof for the combined `packets_and_frames` shape;
- original malformed-alias reproducer;
- out-of-order interval reproducer;
- Gate-2 full suite;
- SOURCE-AUTH contract 67/67;
- SOURCE-AUTH runtime: unauthorized-count=0, no DENY;
- K digest exact;
- environment-partitioned Gate-0 and non-Gate-0 certification;
- compile/import and secret/prohibited scans.

## Parallel Codex lanes

Use fresh read-only sub-agents concurrently for:
- frozen Root-G contract audit;
- parser edge-case/adversarial test design;
- interval-order semantics;
- expected changed-path/authority audit;
- post-fix code review;
- false-green review.

One writer only: main Codex.

## Completion

Freeze one exact tested successor candidate SHA before later evidence-only commits.

Success terminal:

`ROOT_O_R1_TEMPORAL_SUCCESSOR_CANDIDATE_READY_FOR_RECERT`

Do not begin Root-O re-certification in the same instance.
