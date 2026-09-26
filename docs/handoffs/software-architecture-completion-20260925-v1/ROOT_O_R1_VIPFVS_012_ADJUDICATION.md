# Root-O R1 / VIP-FVS 012 Adjudication

## Subject

R1 branch:
`execution/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012`

Original base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

R1 product terminal:
`a091e2997b70a23e04bde3b460b08e9f0c43c922`

R1 final evidence head:
`e3b9aeb961b0c466abb48c5ac3815b61205a3347`

Reported terminal state:
`BLOCKED_VERIFICATION`

## Independent adjudication

### Product remediation

**ACCEPTED AS REMEDIATION CANDIDATE.**

The authorized product/test mutation is bounded to:
- `src/vip_fvs/real_source_service.py`;
- `tests/vip_fvs/unit/test_real_source_service.py`.

The repair preserves the legacy top-level `frames` payload and, when that shape is absent, projects only `type=="frame"` mappings from ffprobe's `packets_and_frames` combined shape. Packet records do not become exact frame-endpoint authority.

Selected-stream filtering, source-native integer PTS/timebase discipline, and semantic/provider timestamp non-authority are preserved.

Recorded verification includes:
- intended RED before implementation;
- focused service GREEN;
- generated-media exact ffprobe combined-shape proof;
- full VIP-FVS green with existing xfails;
- exact Root-G protected 132-node regression green;
- fresh non-author review with no actionable finding.

These recorded results must be freshly re-proved in convergence/re-certification before final software closure.

### Shared verification blocker

The R1 `BLOCKED_VERIFICATION` state was caused by the repository-wide SOURCE-AUTH contract test's stale fixed amendment-cardinality assertion, not by the R1 product repair.

That shared defect is separately remediated by:

`execution/software-architecture-completion-20260925-v1/root-o-source-auth-contract-ordinal-remediation@1fd7d53c3e9c2d75019c1e3a6d13a9d23746365d`

The fix removes only the stale `seen == [1, 2]` assertion and preserves the generic positive/order/identity/base-link contract checks.

### Current disposition

```text
R1_PRODUCT_REMEDIATION = ACCEPTED_AS_CANDIDATE
PROB-ROOT-O-012_PRODUCT_FIX = PROVISIONALLY_CLOSED_PENDING_CONVERGED_RECERTIFICATION
R1_PRODUCT_REWRITE_REQUIRED = NO
R1_SHARED_VERIFICATION_BLOCKER = CLOSED_BY_SOURCE_AUTH_CONTRACT_ORDINAL_REMEDIATION
```

No canonical-main integration or Gate promotion is implied.
