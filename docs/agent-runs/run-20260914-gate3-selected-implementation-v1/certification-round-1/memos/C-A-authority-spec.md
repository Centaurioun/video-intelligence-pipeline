# Lane C-A — Authority / Spec Compliance (Gate-3 Certifier)

## §1 Identity

- Run: `run-20260914-gate3-selected-implementation-v1`
- Lane: `C-A-authority-spec`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/C-A-authority-spec`
- Frozen SHA: `0d539523033e780292b1f9c9258f463ab652983a` — **verified YES** (`git rev-parse HEAD` == frozen SHA)
- Date: 2026-09-14 (UTC)
- Scope: contract §2 (T1–T11), §4 acceptance for FR-01/02/04/06/07, three global checks. Read-only; no suite re-run; no probes.

## §2 Four highest-risk invariants

| Invariant | Enforcing code (file:line) | Real or test-only |
|---|---|---|
| T2 `source_frame` = 0-based retained presentation-order ordinal, duplicates retained | `src/gate3/ordinal.py:4-7` (rejects non-`presentation` ordering / non-`RETENTION` dedupe); `src/gate3/pts.py:21-41` (`ordinals_of` occurrence-aware, `ordinal_of` refuses ambiguous collapse); `src/gate3/refinement.py:184-192`, `167-170` (ordinal basis required, whole-enumeration coverage) | **REAL** (production constructor + predicate; decode order cannot instantiate the basis) |
| T5 duration = end − start, last-frame extent separate | `src/gate3/temporal.py:60-62` (`duration_ticks` returns `end_ticks-start_ticks`); `src/gate3/temporal.py:52-59` (`Interval.last_frame_extent` separate field); `src/gate3/refinement.py:255-265` (`last_frame_extent=None` + separate `UNCERTAIN` tail-extent record) | **REAL** |
| T8 DTS evidence with B-frames or PTS != DTS | `src/gate3/ordinal.py:16` (`dts_evidence_required`); `src/gate3/refinement.py:228-242` (predicate computed from measured `has_b_frames`/`pts_equals_dts`, DTS/ctts recorded, `T8_CHECK` entry); consumed at `src/gate3/refinement.py:135-141` | **REAL in the producer** (computed from named bytes). Caveat: the consumer trusts the record's own `dts_evidence_required` flag — see §5 weakest points |
| T10 sampled round-trip exactness / quantization rule | `src/gate3/mapping.py:90-99` (`_computed_status` = transform eligibility + `_measured_residual`, not caller token); `src/gate3/mapping.py:109-110` (declared `exactness` shape-checked only); `src/gate3/mapping.py:45-79` (measured residual) | **REAL** (caller-declared exactness never decides status) |

## §3 Five FR acceptance clauses

**FR-01** (BLOCKER) — Acceptance: *"forged table/digest/stream against named bytes cannot bind; honest derivation can."*
(a) verbatim as above. (b) `src/gate3/refinement.py:37-79` `_resolve_byte_authority` (re-measures named bytes / validates persisted artifact, then requires digest, stream, enumeration and timebase to match) + `src/gate3/container.py:141-184` `verified_measurement_artifact`. (c) **MET_BY_CONSTRUCTION**.

**FR-02** (BLOCKER) — Acceptance: *"duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing cannot become binding."*
(a) verbatim as above. (b) `src/gate3/ordinal.py:4-7`, `src/gate3/pts.py:21-41`, `src/gate3/container.py:46-81` (unsupported `ctts`/`elst` raise), `src/gate3/refinement.py:184-192`. (c) **MET_BY_CONSTRUCTION**.

**FR-04** (BLOCKER) — Acceptance: *"forged zero residual cannot manufacture `exact`."*
(a) verbatim as above. (b) `src/gate3/mapping.py:90-99` `_computed_status` (requires `measured==0` from `_measured_residual` **and** declared `residual==0`; declared `exactness` ignored at `:109-110`). (c) **MET_BY_CONSTRUCTION**.

**FR-06** (BLOCKER) — Acceptance: *"same-path producer/verifier, missing/contradictory identities, wrong subject/digest/stream, missing runtime identity, or contract mismatch fail closed."*
(a) verbatim as above. (b) `src/gate3/verify.py:75-107` `mandatory_checks_passed` (top-level vs attestation identity contradiction, runtime identity, agreement, independence, required fields), `src/gate3/verify.py:111` contract-blob compare, `src/gate3/evidence.py:7-30` (`_named_inputs_digest_ok` re-hashes named bytes; self-producer rejection), `src/gate3/receipt.py:16-30`. (c) **MET_BY_CONSTRUCTION**.

**FR-07** (BLOCKER) — Acceptance: *"wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability."*
(a) verbatim as above. (b) `src/gate3/receipt.py:31-71` (manifest/SHA membership `:46-55`, gates `:66`), `src/gate3/discriminating.py:32-51`, `src/gate3/evidence.py:7-17`. (c) **NOT_MET** — five of six sub-clauses are construction-enforced, but *fake pass count* is not: see §5 blocker 1 (and blocker 2 for the unreachable manifest binding in the shipped entry point).

## §4 Global checks (exact commands + observed output)

**Check 1 — five canonical evidence classes unchanged; `NOT_OBSERVED` not a class.**
```
$ grep -rn "CANONICAL_EVIDENCE_CLASSES" src/gate3/ingress.py; grep -rn '"MEASURED"' src/gate3/qc.py; grep -rn "NOT_OBSERVED" src/gate3/*.py | grep -iE "class|CANONICAL"
src/gate3/ingress.py:13:CANONICAL_EVIDENCE_CLASSES=("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE")
src/gate3/ingress.py:104:    if raw.get("evidence_class") not in CANONICAL_EVIDENCE_CLASSES: reasons.append("EVIDENCE_CLASS_OUTSIDE_CANONICAL_SET")
src/gate3/qc.py:10:            if c.get("evidence_class") not in ("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"):raise ValueError("bad evidence class")
src/gate3/qc.py:11:            if self.qc_scope=="technical" and c.get("evidence_class")!="MEASURED":raise ValueError("technical qc must measured")
```
No `NOT_OBSERVED` membership/class-set line → **PASS** (it appears only as a status/`NOT_OBSERVED` list marker, e.g. `verify.py:73`, `receipt.py:8`).

**Check 2 — no code derives an exact VFR frame position as seconds × nominal FPS.**
```
$ grep -rnE "[0-9]+ *//|nominal" src/gate3/*.py | grep -E "\* *2[0-9]|\*25|25//|nominal"
src/gate3/discriminating.py:18:    target_ticks=max(0,m["duration_ts"]-1);target_ms=target_ticks*1000//m["media_timescale"];naive=target_ms*25//1000
src/gate3/temporal.py:1:"""T1–T11 temporal semantics. Exact rational, source-native, no nominal-FPS frame inference."""
```
The single occurrence is `_naive_vs_lookup_discriminates`, an explicitly-labelled adversarial comparator (`discriminating.py:14-20`): the B2 check passes only when `naive != correct`, and its comment states it "NEVER supplies a source-frame binding". It produces no binding position. → **PASS with noted nuance** (weakest point 2).

**Check 3 — `docs/architecture/CANONICAL_CONTRACTS.md` blob.**
```
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b        # matches contract blob exactly
$ git cat-file -t c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
blob
```
→ **PASS**.

## §5 Verdict

`CERT_A_VERDICT: BLOCKERS`

1. **FR-07 — fake pass count does not block claimability.** Authority: FR-07 acceptance, "fake pass count … block claimability", and required result "derives completeness/success from attributable evidence". Observed code fact: `src/gate3/receipt.py:31` takes `passed` as a caller scalar and the only use is the gate `("NO_TESTS_PASSED", passed>0)` at `receipt.py:66`; `tests_passed` is copied verbatim into the receipt (`receipt.py:71`). Nothing cross-checks it against the run manifest, the verifier attestation's `expected_total_tests` (`verify.py:73`, never read by `receipt.py`), or any suite record. The FR-07 test named for this (`tests/gate3/test_fr07_receipt_claimability.py:281-290`) is vacuous: its base omits `run_manifest_path`, so the receipt is already blocked by `RUN_MANIFEST_FILE_ABSENT`, which `SUITE_AXIS` (`:76-82`) accepts as a synonym. An honest manifest (`test_receipt.py:14`, `modules_executed` present) plus `passed=10**6` yields `m3_would_be_claimable=True`. Load-bearing because the contract's own negative-case list and the required result both demand attributable success evidence; a forged magnitude of passing tests would ride on an otherwise-honest receipt.
2. **FR-07 — the shipped receipt entry point never consumes the run manifest.** Authority: FR-07 required result "receipt consumes exact persisted run manifest for exact selected candidate/attempt"; affected paths include `scripts/make-gate3-receipt.py`. Observed code fact: `scripts/make-gate3-receipt.py:19` calls `build_receipt(...)` without `run_manifest_path` (nor does `run-gate3-suite.sh` record any candidate SHA in `input_revision_refs`; `run-gate3-suite.sh:43` passes `input_revision_refs=[]`). With `candidate_sha != "UNBOUND"` and no manifest, `receipt.py:48-49` appends `RUN_MANIFEST_FILE_ABSENT` and `CANDIDATE_IDENTITY_UNBOUND` blocks every receipt from the production path. This is fail-closed (no false-GREEN) but the required binding is only reachable through the library API / tests, so the required result is not demonstrated by the shipped entry point.

Weakest points I would probe next (not asserted as blockers):
- **T8 consumption side.** `_dts_evidence_ok` (`refinement.py:135-141`) trusts the record's own `dts_evidence_required` flag instead of recomputing `dts_evidence_required(has_b_frames, pts_equals_dts)` from the binding entry; `verify.py`'s re-derivation does not check DTS at all. A record that declares `has_b_frames=1` but `dts_evidence_required=False` would satisfy the consumer predicate.
- **`discriminating.py:18`.** Literal `target_ms*25//1000` nominal-FPS arithmetic exists in production source. It is a non-binding adversarial comparator today, but it is the only place the forbidden derivation is expressed in code and would be the first thing to break if reused.

No files were modified except this memo; no commit was made (detached HEAD).
