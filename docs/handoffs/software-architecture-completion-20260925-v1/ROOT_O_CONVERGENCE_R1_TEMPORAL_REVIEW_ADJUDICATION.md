# Root-O Convergence R1 Temporal Review Adjudication

## Subject

Convergence candidate:
`d9cd3b5275715821e39465d1ec5bc7d1dd84723b`

Convergence evidence head:
`b0f8fdcbad486a39278a91c13f39c01d8f9f7d65`

Reported terminal:
`BLOCKED_VERIFICATION`

## Independent adjudication

### Finding A — permissive timestamp-string parser

**UPHELD — GOAL_BLOCKING.**

Frozen Root-G design §3.2 requires the first valid presentation alias to be:
- an exact non-boolean `int`; or
- a `str` matching an optional single leading `-` followed by digits only.

Malformed earlier aliases must be skipped so a later valid alias can be used.

The convergence candidate instead uses:

`value.strip().lstrip("-").isdigit()`

followed by:

`int(value.strip())`.

Consequences:
- whitespace-padded values such as `" 40 "` are accepted although they do not match the frozen exact string format;
- multi-sign values such as `"--40"` pass the predicate because `lstrip("-")` removes both signs, then `int("--40")` raises before fallback to a later valid alias;
- `isinstance(value, int)` accepts integer subclasses despite the frozen exact-int rule.

This is the same root cause: coercive/permissive tick parsing at the endpoint-authority boundary.

### Finding B — interval upper endpoint uses encounter-first instead of least-greater

**UPHELD — GOAL_BLOCKING.**

The convergence review rejected this finding as a false positive, but that rejection conflicts with the frozen Root-G design.

The frozen design separately requires:
- the authoritative projection tuple preserve input encounter order and duplicate multiplicity; AND
- interval coordinates use the **least authoritative tick strictly greater than start**.

The implementation currently preserves projection order correctly but computes:

`following = tuple(tick for tick in observed if tick > pts)`

then returns:

`following[0]`.

For an out-of-order authoritative projection such as `(40, 120, 80)`, the frozen interval contract requires end `80`, while the implementation returns `120`.

Preserving projection encounter order does not authorize encounter-first interval selection.

### Scope conclusion

Both findings are in the same exact product path:
`src/vip_fvs/real_source_service.py`.

A bounded TDD successor remediation may fix both without touching probe, adapter, Gate-2, SOURCE-AUTH, schema, config, or canonical main.

The convergence record that rejected Finding B remains historical evidence and is not rewritten; this adjudication corrects its disposition additively.
