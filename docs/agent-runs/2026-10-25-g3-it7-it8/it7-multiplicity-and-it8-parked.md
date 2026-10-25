# Gate-3 C′ IT-7 (preview/verifier multiplicity) and parked IT-8 (measured provenance)

Status: IT-7 IMPLEMENTED_AND_GREEN; IT-8 PARKED_BLOCKED (implementation evidence preserved).
Worktree: `.g3cprime-worktrees/it7`, branch `implementation/g3-it7-it8-multiplicity-provenance-20261025`,
base `a6fe27a77` (IT-0 head, open PR #170). No real archive media, model, provider, export, or
protected store was accessed.

## Authority trace (no frozen interface changed)

* `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md` §3.2
  (APPROVED authority; `IMPLEMENTATION_AUTHORIZED=false` for that milestone, but §3.2 is the
  governing temporal-evidence contract cited by Gate-3 design C′): endpoint presentation evidence is
  exactly one tick per selected-stream frame, aliases inspected in order
  `best_effort_timestamp`→`pts`→`pkt_pts`, entries with absent/unparseable `stream_index` excluded
  (never guessed), **duplicate presentation ticks preserved with multiplicity, never collapsed**.
* `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` G3.1.6 "Repair only demonstrated
  integration breaks" (OWNER-APPROVED) — the same class used for `57aba44f5`, `23fa35597`,
  `34829bd6c`.
* PR #167 plan Task 7 Step 2: "Preserve multiplicity (no `sorted(set(...))`), unify explicit stream
  admission and make provenance checks load measured source/container facts or refuse."
* `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md` (PR #171): IT-7 verdict
  (a) authorized by Root G §3.2(7)/§12/§9.4; IT-8 verdict (b) refusal-only authorized, derivation
  PENDING; A-8 (when IT-7 lands) and A-11 (IT-8 authorization) independent of the C′ composition.
* Owner scope clarification on PR #165 (2026-10-25T00:25:24Z): broad C′/strict-`elst.media_time==0`
  V1 approval does not individually grant A-1..A-12; behavior changes need traceable authority.

No product/contract interface changed: refusal codes already existed, evidence artifacts keep their
existing shape, and no Gate-3 container/refinement/temporal code was touched.

## IT-7 — what changed

`src/vip_fvs/real_preview_verifier.py`

* `_evidence_facts`:
  * rows whose `stream_index` is absent are now excluded (was: raise
    `SOURCE_PTS_EVIDENCE_INVALID` when a tick was still present) — Root G §3.2(1); this is the same
    admission rule the preview projection already applied, closing Dv-11's "render-admitted evidence
    can be verify-refused" hole;
  * each row contributes exactly the first valid presentation alias (was: every alias value) —
    Root G §3.2(2)(3); alias fields are observations of one tick, not additive evidence;
  * returned projection is `tuple(sorted(values))` (was `tuple(sorted(set(values)))`) —
    Root G §3.2(7) multiplicity.
* `verify_preview` producer-projection comparison is now multiset (`tuple(sorted(...))`, was
  `sorted(set(...))`), so a producer that collapsed duplicate ticks is refused instead of silently
  accepted.

`src/vip_fvs/local_preview.py`

* first evidence reader (~:648) membership list kept as a list (multiset) rather than a set;
* second reader (~:875-893), which feeds `PreviewArtifact.measured_source_pts`, now also applies the
  first-valid-alias-per-row rule before sorting, so the producer projection and the independent
  verifier projection are the same multiset for real FFprobe payloads (a real FFprobe 9 frame row
  carries both `best_effort_timestamp` and `pts`).

`tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` — 4 new adversarial tests:
duplicate-tick producer collapse refused (`PTS_NOT_MEASURED`), multiplicity-preserving projection
passes, one-tick-per-row alias rule, and absent-`stream_index` row excluded rather than refused.

## TDD evidence

RED (before implementation, `/tmp/g3it7-red.txt`): targeted file `6 failed, 32 passed`; the failures
were exactly the new behaviors (collapsed producer accepted, unscoped rows refused, alias rows
double-counted, and the IT-8 provenance cases implemented in the same scratch cycle).

GREEN: targeted file `38 passed` (IT-7 + then-staged IT-8); after parking IT-8 the file retains
4 IT-7 tests and passes.

Canonical suite: `PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate3
tests/vip_fvs -q -p no:cacheprovider` ⇒ **1109 passed in 5.91s** (base `a6fe27a77` = 1105 passed;
+4 new tests, no regressions). Real-tool fixture chain (`preview-fixture`, real FFmpeg/FFprobe 9.0.2
generated `testsrc` MP4) is green with the multiplicity-preserving projection.

## IT-8 — parked, not landed (measured evidence)

IT-8 per design §15: "derive byte/stream/timescale facts from the measured container **or require
them explicitly**, and refuse when the evidence object cannot supply them"; the matrix authorizes the
refusal subset only (no derivation). A strict version was implemented for verification:
`source_bytes_sha256`, `stream_index`, `media_timescale` must be present and well-typed in the planted
evidence object (`SOURCE_PTS_EVIDENCE_INVALID` when absent), with the existing
`SOURCE_DIGEST_MISMATCH` / `STREAM_MISMATCH` / `TIMEBASE_MISMATCH` conflict codes; canonical
`source_probe_artifact_ref` payloads (streams/format/packets_and_frames only) then refuse.

Result: canonical suite `4 failed, 1112 passed` — all four failures are REAL/end-to-end preview
chains whose refinement points at the canonical FFprobe artifact, i.e. `{"all_checks_passed": false,
"error": "SOURCE_PTS_EVIDENCE_INVALID"}` for `test_preview_fixture_end_to_end_pass`,
`test_preview_fixture_refuses_second_run_output_overwrite`,
`test_public_preview_real_executes_full_generated_fixture_chain`,
`test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch`. The strict refusal cannot be
green until a producer-side provenance evidence surface is dispositioned (A-3 additive snapshot/
evidence schema / IT-1 v2 binding, currently PENDING) or derivation inside the verifier is explicitly
authorized (A-11). Rewriting the four e2e tests to expect refusal was rejected: it would document a
product regression as intent while the underlying producer surface is still undecided.

Preserved evidence: strict patch `/tmp/g3it8-strict-provenance.diff` (76 lines), failing-suite log
`/tmp/g3it7-it8-suite.txt`; the patch is reproduced in this commit's parent state only, not applied.

## Accepted limitations / explicit non-claims

* IT-7 does not add a temporal authority composition (C′ IT-3..IT-6 remain blocked on A-1/A-3/A-5/
  A-6/A-7 and the design/plan being unmerged; plan Task 0 forbids implementing from unsigned copies).
* The verifier's inventory still includes corroborative packet `pts` for interval membership (packets
  never contribute endpoint authority; Root G §3.3). No packet-authority behavior changed.
* Evidence-object provenance checks remain shape-vacuous on canonical probe payloads (Dv-10) until
  IT-8 is dispositioned; this PR does not silently claim otherwise.
* `_observed_pts` diagnostics are unchanged; no decode-order/FPS inference, no stream-mapping
  inference, no temporal-evidence promotion.
* Gate-3 `container.py`/`refinement.py`/`temporal.py` untouched; no Gate promotion; no production
  render/export; PR is not auto-merged.

## Next READY tasks (dependency-safe)

1. IT-8: re-open once A-3/IT-1 producer provenance evidence surface or A-11 derivation is
   dispositioned; strict-refusal patch + 4-test failure evidence already measured.
2. IT-2 (A-2 authorized): RED-first presentation-basis VFR measurement test; ships only in v2.
3. IT-9 docs: record strict-V1 selection (A-9) and this IT-7/IT-8 disposition.
4. A-9 record: strict `elst.media_time == 0` V1 behavior is Owner-resolved; no code delta yet.
5. PENDING owner/contract-owner decisions remain A-1, A-3, A-4 binding location, A-5 codes, A-6
   module/identifier, A-7 stream-index mapping, IT-6 stream-tail policy, A-11, A-12 receipt field.
