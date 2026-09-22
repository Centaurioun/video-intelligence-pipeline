# NW-G0 Static Lint Fix — Slice A

Scope: local static verification only for `SPL1-GR-01`, `SPL1-GR-03`, and `SPL1-IF-01`.
The full Slice-1 lint was **not** rerun. Authority/safety lint and Six-Cycle were **not** run.
No implementation/source/test file and no review-correction matrix file was modified.

OLD_HEAD=a60f14ca9010c32913a9b7cf248c7131d55171d6
OLD_PLAN_BLOB=0918e431d6084bb37fd955f7bc1c2219c5ebde77

PLAN_CORRECTION_HEAD=aa76bce8d94fe76472e4300afc7895fa7fb628e5
NEW_PLAN_BLOB=e60a6ddc65d86e3edca1ff5e027716e5feeb0e59

## SPL1-GR-01 — PASS

Task 14 row 19 now supplies the JSON-canonical concrete sequence
`{"rows": list(range(1, 19))}` to `_row_record`; the raw Python
`range(1,19)` canonical-input value is absent.

The existing Task-14 production-gate test now additionally requires row 19 to exist and to carry a
64-character evidence digest:

```python
assert 19 in result.rows
assert len(result.rows[19].evidence_digest) == 64
```

This statically makes canonical evidence-digest construction load-bearing in the planned GREEN test
without changing Tier-1 semantics.

LOCAL_RESULT_SPL1_GR_01=PASS

## SPL1-GR-03 — PASS

Task 15 now declares before RED-test/production use:

- `VerifierBoundSubject(commit_sha: str, app_path: Path, destination_token: str)`;
- `PackageOutcome(candidate: PackageRecord, p19: PredicateResult, p20: PredicateResult,
  p21: PredicateResult, final_gate_state: str, p25: PredicateResult | None = None)`;
- production `verifier_token() -> str` using explicit `import secrets` and
  `secrets.token_hex(32)`;
- the exact meaning of `p25 is None` as “not evaluated because an earlier pre-N7 check already
  failed”, never SATISFIED;
- deterministic test-only replacement of `verifier_token` with a fixed 64-hex token;
- exact minimum behavior for `_call_with_minimal_args`, `_fresh_run_to_n3`, `_rerender`,
  `_effective`, and `_non_effective`.

The Task-15 minimal-implementation text also states that the three private declarations precede
`EvidenceDagRun` in the orchestrator module.

LOCAL_RESULT_SPL1_GR_03=PASS

## SPL1-IF-01 — PASS

Task 7 now has one exact closed scan-kind vocabulary matching its producer:

```python
SCAN_SURFACE_KINDS = frozenset({
    "JSON", "PLIST", "PLIST_BLOB", "NAME_SET", "OPAQUE_BINARY"})
```

The unused `TEXT` member was removed from the declared closed vocabulary; `PLIST_BLOB` is explicit.
`ScanSurface.__post_init__` rejects unknown kinds. The existing opaque-binary privacy test was extended
without increasing the planned Task-7 test count to assert both the complete allowed set and the complete
set emitted by `projection_scan_surfaces`.

The consumer retains the dedicated `PLIST_BLOB` parsing branch and the `OPAQUE_BINARY` early return,
so opaque binary evidence remains excluded from privacy-text decoding.

LOCAL_RESULT_SPL1_IF_01=PASS

## Explicitly outside this Slice-A verification

The following findings were neither corrected nor re-evaluated in this turn:

- `SPL1-GR-02`
- `SPL1-IF-02`
- `SPL1-IF-03`

No conclusion about those findings changes here.

STATIC_LINT_FIX_SLICE_A=PASS
SPL1_GR_01=FIXED_IN_DRAFT
SPL1_GR_03=FIXED_IN_DRAFT
SPL1_IF_01=FIXED_IN_DRAFT

PLAN_FREEZE_CREATED=NO
AUTHORITY_SAFETY_LINT_RUN=NO
SIX_CYCLE_RUN=NO
