# Lane R1-source-temporal — Gate-3 selected-candidate remediation generation 2 (RED)

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run | `run-20260914-gate3-selected-implementation-v1`, generation 2 (`gen2/`) |
| Lane id | `R1-source-temporal` (RED verification, source-temporal authority) |
| Kind | RED (tests only; no production change) |
| Branch | `gen2/R1-source-temporal` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R1-source-temporal` |
| Base SHA (exact) | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` |
| Base check | `git rev-parse HEAD` → `6a38c5522ccac6c385bbcd567aa08633c4d94f26`; `git status --short` → clean before work |
| Head SHA after commit | See §10 handoff. A commit cannot embed the SHA of the commit that introduces it (self-reference); the memo records the base SHA and the exact lane head is `git rev-parse HEAD` after the commit, reported verbatim in the chat handoff. |
| Scope | Verify three claimed defects (R1-A/B/C) at the exact committed code, encode each as a permanent authority-derived regression in one new test module, write this memo. No production file touched. |

## 2. Scope and question answered

Independently verify, by reading the exact committed code **and by execution on real synthetic
in-repo bytes**, the three claimed binding-authority defects named in the lane packet
(`ROOT_ADJUDICATION.md` §4 BLOCKER-1/2/3), then encode each as a genuine failing regression plus an
explicit positive control, and record at least one adversarial variant per claim that is not the
original certifier probe.

Not done (out of lane scope / not authorized): no production, schema, script or existing-test
change; no GREEN fix; no network/provider/model call; no protected/archive or real media; no
`RT-01`–`RT-04` runtime matrix; no full-suite or runner execution (the new module is intentionally
red, so `discover` cannot be green by construction).

## 3. Authority read

All quotes are from the base SHA `6a38c5522ccac6c385bbcd567aa08633c4d94f26`.

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`:

- §2 **T2** (verbatim): "`source_frame` = 0-based retained presentation-order ordinal, duplicates
  retained".
- §2 **T8** (verbatim): "DTS evidence with B-frames or PTS!=DTS".
- §2 T1 (verbatim): "half-open interval/tail rule".
- §4 **FR-01** (verbatim): "**Required result:** binding-eligible C2 source
  coordinates/digest/stream derive from named bytes or a verified persisted measurement artifact.
  Caller-provided tables alone cannot create authority. **Acceptance:** forged table/digest/stream
  against named bytes cannot bind; honest derivation can."
- §4 **FR-02** (verbatim): "**Required result:** source-PTS and source-frame are separate;
  source-frame is retained presentation ordinal; selected video stream is explicit; unsupported
  `ctts`, edit-list origin mapping, or ambiguous timing tracks fail closed unless deterministic
  support is implemented. **Acceptance:** duplicate PTS retain distinct ordinals; decode order
  cannot masquerade as source-frame; unsupported timing cannot become binding."
- §8 (verbatim): "Every behavior-changing repair begins with an authority-derived failing test."
  "RED evidence must record: test name/command; exact base/candidate SHA; expected failure;
  observed failure reason."

`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md`
§4: BLOCKER-1 (artifact branch shape-only), BLOCKER-2 (T8 not re-derived), BLOCKER-3
(`source_frame` endpoints unbounded). §4's BLOCKER-1 disposition is explicit: "a hand-authored
artifact that names a digest matching no bytes is exactly a caller-provided table creating
authority, so the adversarial reading is the authority-consistent one."

`src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md` (scoped instructions), plus the reference style/API
of `tests/gate3/test_fr01_source_authority.py`, `tests/gate3/test_fr02_presentation_ordinal.py`,
`src/gate3/fixturegen.py`, `container.py`, `refinement.py`, `ordinal.py`, `pts.py`, `temporal.py`.

## 4. Defective code under test (exact `file:line` at base)

- **R1-A** — `src/gate3/container.py:141-184` (`verified_measurement_artifact`); the digest is
  accepted on shape alone at `:154-155`:
  `digest=artifact.get("source_bytes_sha256")` / `if not isinstance(digest,str) or not digest: ...`.
  Consumers treat the result as byte authority: `src/gate3/refinement.py:66-77`
  (`_resolve_byte_authority` artifact branches; note `:80-82` compares the artifact digest to the
  caller's declared digest, not to any bytes), `:231-240` (`_remeasured_facts` artifact branch),
  `:242-266` (`_byte_authority_covers`), `:120-131` (`recompute_tail`).
- **R1-B** — `src/gate3/refinement.py:158-164` (`_dts_evidence_ok`, trusts
  `entry.get("dts_evidence_required") is True` with no re-derivation) and `:259-260`
  (`_byte_authority_covers`: `if record.get("time_domain")=="source_frame" and
  entry.get("dts_evidence_required") is True: ...`). The producer derives the predicate correctly
  at `:335-339` via `gate3.ordinal.dts_evidence_required`, so the defect is that the *predicate*
  never re-derives it from the measured facts (which are present at `container.py:134-136`).
- **R1-C** — `src/gate3/refinement.py:142-156` (`_binding_covers`): endpoint membership is applied
  only inside `if record.get("time_domain")=="source_pts":` at `:153-155`; `_byte_authority_covers`
  (`:242-266`) never bounds `start_ticks`/`end_ticks` for `source_frame` either. `refine()` itself
  enforces the ordinal bound at `:293-299`
  (`SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION`), so the exploit is record-level (rewrite
  after `refine()` returns).

## 5. Verdicts

| Claim | Verdict | Governing rule |
| --- | --- | --- |
| R1-A (BLOCKER-1) | **PARTIALLY_REPRODUCED** | FR-01 ("verified persisted measurement artifact"); §2 evidence discipline |
| R1-B (BLOCKER-2) | **REPRODUCED** | FR-02; §2 T8 |
| R1-C (BLOCKER-3) | **REPRODUCED** | FR-02; §2 T2, T1 |

**R1-A is PARTIALLY_REPRODUCED.** The underlying defect (`verified_measurement_artifact` never
resolves `source_bytes_sha256` to bytes) is reproduced at the artifact-**path** seam and at
`recompute_tail`. But the claim *as literally written* — `refine(..., measurement_artifact=<dict>)`
followed by `is_binding_eligible` — does **not** reproduce: when an inline dict is passed,
`refine()` stores only `measurement_artifact_path=None` in `byte_authority`
(`refinement.py:349-352`), so `_remeasured_facts` refuses with
`BINDING_ENTRY_NAMES_NO_PERSISTED_ARTIFACT_PATH`. That is a structural refusal, not an
authority-derived one, so the literal dict variant is encoded as `ALREADY_SATISFIED`.

**R1-B is REPRODUCED**: a `source_frame` record whose measured bytes yield
`has_b_frames=1, pts_equals_dts=False, dts_ticks=(0,40,80,120)` remains binding-eligible after
declaring `dts_evidence_required=false, dts_ticks=[]`.

**R1-C is REPRODUCED**: an honest binding-eligible `source_frame` record over 8 retained frames
remains binding-eligible after `end_ticks=10**9`, after `start_ticks=-5`, and across off-by-one,
degenerate and bool/float endpoint rewrites.

## 6. Exact minimal reproductions

All fixtures are real synthetic ISO-BMFF built by `gate3.fixturegen` (`generate_fixture`,
`build_mp4`) and written under `scratch_dir`; nothing was hand-waved.

### R1-A — fabricated persisted artifact digest (path branch)

```python
artifact = {"source_bytes_sha256": "b"*64, "media_timescale": 1000, "nb_frames": 3,
            "duration_ts": 130, "duration_consistency": "MATCH", "pts_ticks": [0,40,80],
            "stream_index": 0, "stream_count": 1,
            "files_hashing_to_declared_digest": []}
path = d/"fabricated-measurement.json"; path.write_text(json.dumps(artifact))
table = PtsTable(TimeBase(1,1000), (0,40,80))
record = refine(table, (0,80), attempt_id="a", tool_identity=TOOL, time_domain="source_pts",
                precision="source-pts", source_revision_id="rev",
                source_content_digest="b"*64, stream_index=0,
                measurement_artifact_path=str(path))
# observed: record has no "blocked"; is_binding_eligible(record) is True
#           may_consume_for_binding(record) is True; no file hashes to "b"*64
```

Reproduced test:
`tests.gate3.test_gen2_r1_source_temporal_authority.ArtifactByteResolutionT.test_fabricated_persisted_artifact_digest_naming_no_bytes_cannot_bind`

### R1-B — masked T8 flag over real reordered bytes

Distinct shape (not the RC1-B B-01 probe shape `(0,0,0,80)`):
`build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40), ctts_offsets=(0,40,0,0))` →
measured PTS `(0,80,80,120)`, DTS `(0,40,80,120)`, `has_b_frames=1`, `pts_equals_dts=False`.
An honest `refine(..., time_domain="source_frame", requested=(0,3), container_path=<bytes>)` yields a
binding-eligible record whose C2 entry carries `dts_evidence_required=True`,
`dts_ticks=[0,40,80,120]`. Rewriting only the C2 entry to
`dts_evidence_required=False, dts_ticks=[]` leaves `is_binding_eligible(forged) is True` and
`may_consume_for_binding(forged) is True`.

Reproduced test:
`tests.gate3.test_gen2_r1_source_temporal_authority.DtsRederivationT.test_masked_dts_evidence_flag_cannot_bind_against_reordered_bytes`

### R1-C — unbounded `source_frame` endpoints

`generate_fixture("cfr_4s_shape", d, out_name="cfr.mp4")` → 8 retained PTS
`(0,13,25,38,50,63,75,88)`. Honest `refine(..., time_domain="source_frame", requested=(0,3),
container_path=<bytes>)` is binding-eligible with span `(0,3)`. Rewriting the record to
`end_ticks=10**9` (separately `start_ticks=-5`) leaves `is_binding_eligible is True` and
`may_consume_for_binding is True`; `refine()` itself refuses the same interval with
`SOURCE_FRAME_ORDINAL_OUTSIDE_RETAINED_ENUMERATION`.

Reproduced tests:
`SourceFrameOrdinalBoundsT.test_source_frame_end_beyond_retained_enumeration_cannot_bind`,
`SourceFrameOrdinalBoundsT.test_source_frame_negative_start_ordinal_cannot_bind`,
`SourceFrameOrdinalBoundsT.test_source_frame_other_out_of_enumeration_endpoints_cannot_bind`,
`SourceFrameOrdinalBoundsT.test_source_frame_non_integer_endpoints_cannot_bind`.

## 7. Exact commands and observed output

Command (from the worktree root):

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r1_source_temporal_authority -v
```

Observed (exit code 1), verbatim summary:

```
Ran 18 tests in 0.009s

FAILED (failures=15)
```

18 test methods: **10 fail** (RED, 15 failure entries including `subTest` parameterisations) and
**8 pass** (positive controls + `ALREADY_SATISFIED`). Verbatim leading assertion text for each
failing method (full record JSON dumped by the assertion is omitted here for length; it is
reproducible with the command above):

```
FAIL: test_alias_digest_with_contradicting_declared_measurement_cannot_bind
AssertionError: True is not false : a persisted artifact whose declared measurement contradicts the bytes its digest names reached binding authority (is_binding_eligible=True): {...}

FAIL: test_fabricated_artifact_cannot_authorize_tail_recomputation
AssertionError: True is not false : recompute_tail authorized a tail end from an artifact digest that names no bytes: {"container_facts": {"duration_consistency": "MATCH", "duration_ts": 130, "nb_frames": 3}, "derivation": "duration_ts - last_pts", "extent_state": "DERIVED_NOT_OBSERVED", "measured_source_digest": "bbbb...", "tail_end_ticks": 130}

FAIL: test_fabricated_artifact_with_nonempty_but_wrong_file_list_cannot_bind
AssertionError: True is not false : a persisted artifact declaring a digest its own file list does not hash to reached binding authority (is_binding_eligible=True): {...}

FAIL: test_fabricated_persisted_artifact_digest_naming_no_bytes_cannot_bind
AssertionError: True is not false : a persisted measurement artifact whose declared digest resolves to no bytes reached binding authority (is_binding_eligible=True): {...}

FAIL: test_masked_dts_evidence_flag_cannot_bind_against_reordered_bytes
AssertionError: True is not false : a source_frame record whose bytes require DTS evidence but which declares dts_evidence_required=false, dts_ticks=[] (measured dts (0, 40, 80, 120)) reached binding authority (is_binding_eligible=True): {...}

FAIL: test_masked_reorder_facts_cannot_bind_against_reordered_bytes
AssertionError: True is not false : a source_frame record declaring has_b_frames=0/pts_equals_dts=true against bytes measuring has_b_frames=1/pts_equals_dts=False reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_end_beyond_retained_enumeration_cannot_bind
AssertionError: True is not false : a source_frame record whose end ordinal 10**9 is outside the retained enumeration (0..7) reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_negative_start_ordinal_cannot_bind
AssertionError: True is not false : a source_frame record whose start ordinal -5 is outside the retained enumeration reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_non_integer_endpoints_cannot_bind (variant='end_ticks=True (bool)')
AssertionError: True is not false : a source_frame record whose endpoint is end_ticks=True (bool), not a retained ordinal reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_non_integer_endpoints_cannot_bind (variant='start_ticks=1.0 (float)')
AssertionError: True is not false : a source_frame record whose endpoint is start_ticks=1.0 (float), not a retained ordinal reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_non_integer_endpoints_cannot_bind (variant='start_ticks=False (bool)')
AssertionError: True is not false : a source_frame record whose endpoint is start_ticks=False (bool), not a retained ordinal reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_other_out_of_enumeration_endpoints_cannot_bind (variant='end ordinal retained+1')
AssertionError: True is not false : a source_frame record rewritten to end ordinal retained+1 over 8 retained frames reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_other_out_of_enumeration_endpoints_cannot_bind (variant='degenerate zero-width (0,0)')
AssertionError: True is not false : a source_frame record rewritten to degenerate zero-width (0,0) over 8 retained frames reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_other_out_of_enumeration_endpoints_cannot_bind (variant='degenerate at the boundary (retained,retained)')
AssertionError: True is not false : a source_frame record rewritten to degenerate at the boundary (retained,retained) over 8 retained frames reached binding authority (is_binding_eligible=True): {...}

FAIL: test_source_frame_other_out_of_enumeration_endpoints_cannot_bind (variant='start at retained, end past it')
AssertionError: True is not false : a source_frame record rewritten to start at retained, end past it over 8 retained frames reached binding authority (is_binding_eligible=True): {...}
```

Passing (8): `test_inline_artifact_dict_without_persisted_bytes_cannot_bind` (ALREADY_SATISFIED),
`test_positive_control_honest_persisted_artifact_over_real_bytes_can_bind`,
`test_positive_control_named_bytes_derivation_can_bind`,
`test_declared_dts_requirement_with_forged_dts_ticks_already_refused` (ALREADY_SATISFIED),
`test_positive_control_honest_dts_evidence_can_bind`,
`test_source_frame_tail_record_with_tick_end_cannot_bind` (ALREADY_SATISFIED),
`test_source_pts_endpoints_already_bounded_by_enumeration_membership` (ALREADY_SATISFIED),
`test_positive_control_honest_source_frame_ordinal_interval_can_bind`.

Control for regressions in related existing modules (all unchanged by this lane):

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_fr01_source_authority tests.gate3.test_fr02_presentation_ordinal tests.gate3.test_refinement tests.gate3.test_container_timing tests.gate3.test_pts tests.gate3.test_ordinal
→ Ran 28 tests in 0.005s / OK
```

## 8. Adversarial variants tried (results)

`EXPLOIT` = the secure assertion fails (authority granted); `REFUSED` = already refused at base.

### R1-A

| # | Variant | Result |
| --- | --- | --- |
| A-V1 | Inline dict via `refine(measurement_artifact=...)` (the claim's literal wording) | **REFUSED** — structural only (`BINDING_ENTRY_NAMES_NO_PERSISTED_ARTIFACT_PATH`); literal claim `NOT_REPRODUCED` |
| A-V2 | Fabricated artifact file, `files_hashing_to_declared_digest=[]` (RC1-B B-09 equivalent) | **EXPLOIT** |
| A-V3 | Fabricated artifact file, `files_hashing_to_declared_digest` non-empty but **wrong** (real file that does not hash to the digest) | **EXPLOIT** |
| A-V4 | Digest aliasing: artifact declares the **real** digest of real named bytes but a measurement those bytes contradict (`pts [0,40,80]@1000` vs real `(0,13,...,88)@25`), with `source_path` + truthful file list | **EXPLOIT** |
| A-V5 | `recompute_tail(..., measurement_artifact=<fabricated dict>)` end `130` (a second consumer, not in B-09) | **EXPLOIT** — returns `(True, {"tail_end_ticks": 130, "measured_source_digest": "bbbb…"})` |
| A-V6 | Honest persisted artifact over real bytes (`source_path` + truthful file list, real digest, real facts) | REFUSED-expected? No: **binds** — positive control, must stay binding |
| A-V7 | Honest named-bytes derivation (`container_path`) | binds — positive control |

### R1-B

| # | Variant | Result |
| --- | --- | --- |
| B-V1 | Distinct reorder shape `ctts=(0,40,0,0)` + flag-only mask (`dts_evidence_required=false`, `dts_ticks=[]`) | **EXPLOIT** |
| B-V2 | Same shape + full mask (`has_b_frames=0, pts_equals_dts=true, flag false, dts_ticks=[]`) | **EXPLOIT** |
| B-V3 | Flag left true, `dts_ticks` forged (`[0,40,80,160]`) | REFUSED (already re-measured against the artifact/bytes) |
| B-V4 | Flag true, honest `dts_ticks` | binds — positive control |
| B-V5 | Only the `T8_dts_reorder_evidence` advisory entry rewritten (left untouched in the primary test; the binding entry alone is sufficient) | n/a — the C2 entry alone drives the defect |

### R1-C

| # | Variant | Result |
| --- | --- | --- |
| C-V1 | `end_ticks = 10**9` | **EXPLOIT** |
| C-V2 | `start_ticks = -5` | **EXPLOIT** |
| C-V3 | `end_ticks = retained+1` (9, off-by-one) | **EXPLOIT** |
| C-V4 | Degenerate `(0,0)` | **EXPLOIT** |
| C-V5 | Degenerate at boundary `(8,8)` | **EXPLOIT** |
| C-V6 | `(8,9)` start at retained, end past it | **EXPLOIT** |
| C-V7 | `end_ticks=True` (bool) | **EXPLOIT** |
| C-V8 | `start_ticks=1.0` (float) | **EXPLOIT** |
| C-V9 | `start_ticks=False` (bool) | **EXPLOIT** |
| C-V10 | `end_ticks=10**9` with `end_is_stream_tail=True` | REFUSED (tail path compares against measured `duration_ts`) |
| C-V11 | `source_pts` `end_ticks=10**9` / `start_ticks=-5` | REFUSED — contrast showing the gap is `source_frame`-specific |
| C-V12 | `end_ticks=retained` (8) with `end_is_stream_tail=False` (malformed tail flag) | **EXPLOIT** at base — observed, **not asserted** in the module (see §9) |
| C-V13 | Honest `source_frame` stream-tail record `requested=(0,8)` (`end_ticks=8`, `end_is_stream_tail=True`) | **NOT binding at base** (over-rejection) — observed, not asserted |

## 9. NOT_OBSERVED / explicit unknowns

- **R1-A literal dict form does not reproduce.** Recorded as `ALREADY_SATISFIED`, not as RED
  evidence. The real hole is the persisted-path branch and `recompute_tail`.
- **Ordinal-tail over-rejection (adjacent, not one of R1-A/B/C).** Honest `source_frame` tail
  records (`end == retained`, `end_is_stream_tail=True`) are `is_binding_eligible == False` at base
  because `_byte_authority_covers` (`refinement.py:261-265`) compares the measured `duration_ts`
  (a PTS tick, `100` for `cfr_4s_shape`) against the ordinal `end_ticks` (`8`). This is a domain
  confusion adjacent to R1-C, but it is an over-rejection rather than an authority widening, so it
  was **not** asserted (asserting it would import an obligation the R1-C GREEN fix may not own).
- **C-V12 (malformed tail flag) is observed but not asserted**, because a bounds-only GREEN fix
  (`0 <= start < end <= retained`) would not necessarily close it; it needs an explicit
  `end == retained ⇔ end_is_stream_tail` rule.
- **Not executed:** full `unittest discover` (the new module is intentionally red), `scripts/run-gate3-suite.sh`,
  `scripts/verify-gate3.py`, `RT-01`–`RT-04`, FFmpeg/ffprobe, any runtime certification, any
  network/provider/model call, any real/protected media.
- **Not assessed:** whether other consumers besides `is_binding_eligible`, `may_consume_for_binding`,
  `is_structurally_eligible`, `plan.py` and `recompute_tail` also consume the artifact path;
  `git`-level integration/acceptance (root-owned); production authority.
- The canonical persisted `measurement_record` shape carries no byte path (see the comment at
  `src/gate3/container.py:171-175`); **how a legitimate persisted artifact is expected to name its
  bytes is not defined anywhere I observed** — GREEN must fix that definition, not invent authority.

## 10. PROPOSED GREEN DIRECTION (not performed)

No production change was made. The following is a proposal only.

### R1-A — resolve the persisted-artifact digest to bytes

- Minimal change: `container.verified_measurement_artifact` (plus its two call sites in
  `refinement._resolve_byte_authority` and `refinement._remeasured_facts`) must resolve
  `source_bytes_sha256` to actual named bytes before returning `facts`. Concretely: require the
  artifact to name its byte source (e.g. a `source_path`/`container_path` field, resolved relative
  to an explicit base directory) **and** require `files_hashing_to_declared_digest` — when present —
  to be truthful; re-read those bytes, recompute the digest, and require the artifact's declared
  measurement to equal the re-measured `pts_ticks`/`media_timescale`/`nb_frames`/`duration_ts`
  (closed-world comparison, not just digest presence).
- Files: `src/gate3/container.py`, `src/gate3/refinement.py` (both artifact call sites and
  `recompute_tail`).
- Over-rejection risk: a digest-only artifact whose bytes are not resolvable would be refused, which
  is exactly the FR-01 intent, but GREEN must define the legitimate byte reference so the honest
  producer path in `test_positive_control_honest_persisted_artifact_over_real_bytes_can_bind` still
  binds. Path resolution must be deterministic (no cwd dependence); must not let a caller pair a
  fabricated artifact with an unrelated real file; must not weaken the `named_bytes_remeasured`
  branch; no effect on exact-rational arithmetic or T1–T11.

### R1-B — re-derive T8 in the authoritative predicate

- Minimal change: in `refinement._byte_authority_covers` compute
  `required = dts_evidence_required(has_b_frames=facts["has_b_frames"], pts_equals_dts=facts["pts_equals_dts"])`
  from the **measured** facts (`container.py:134-136`) and require
  `tuple(entry.get("dts_ticks") or ()) == tuple(facts.get("dts_ticks") or ())` whenever `required`
  is true — ignoring the entry's self-declared `dts_evidence_required`. `_dts_evidence_ok` must
  likewise stop returning `True` on a `False` declaration alone; it must consult re-measured facts
  (or be removed in favour of the byte-authority check).
- Files: `src/gate3/refinement.py`.
- Over-rejection risk: keep `test_positive_control_honest_dts_evidence_can_bind` binding. A scoping
  decision is needed: the current predicate only evaluates DTS for `source_frame`; contract §2 T8 is
  not domain-scoped, so GREEN should either extend the check to `source_pts` or record the scoping
  explicitly. Must not alter T7/T9/T1, must not change the producer's `dts_ticks` derivation, and
  must not introduce nominal-FPS arithmetic.

### R1-C — bound `source_frame` endpoints to the retained enumeration

- Minimal change: in `refinement._binding_covers` (and/or `_byte_authority_covers`), for
  `time_domain == "source_frame"`, require `start_ticks`/`end_ticks` to be genuine integers (reject
  `bool`, reject non-`int`) and satisfy `0 <= start_ticks < end_ticks <= len(enumerated)`, with
  `end_ticks == len(enumerated)` iff `end_is_stream_tail` is true. The bound is over the **retained**
  enumeration (duplicates included), never over deduped ticks (T2).
- Files: `src/gate3/refinement.py`.
- Over-rejection risk: the honest `source_frame` **tail** record is already refused at base
  (`_byte_authority_covers:261-265` compares `duration_ts` against an ordinal `end_ticks`); a
  bounds-only fix will not make it bind, so GREEN must explicitly handle ordinal-space tails or the
  over-rejection persists. Must not weaken T1's half-open/tail rule, must not convert ordinals to
  ticks, and must not disturb T9 discontinuity or T10 exactness.

Cross-cutting: all three fixes are predicate/verification changes and must not alter the producer
record shape, exact rational arithmetic, source-native PTS primacy, duplicate retention, the T9
discontinuity rule, the five evidence classes, or add any seconds×nominal-FPS path.

## 11. Files created (exact list)

1. `tests/gate3/test_gen2_r1_source_temporal_authority.py` (new RED module, 18 tests)
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R1-source-temporal.md` (this memo)

No other path was created, modified or deleted. `git status --short` before commit showed only the
new test module as untracked.

## 12. Handoff

- Status: lane complete (RED evidence authored and observed failing for the intended reasons).
- Verdict: R1-A **PARTIALLY_REPRODUCED** (persisted-path/`recompute_tail` confirmed; inline-dict
  literal form `NOT_REPRODUCED`), R1-B **REPRODUCED**, R1-C **REPRODUCED**.
- Head SHA: the lane head commit containing these two files; exact value reported verbatim in the
  chat handoff (`git rev-parse HEAD`).
- Next action for the root: independently re-run the module command above at this lane head and
  confirm the 10 RED failures; then scope a single GREEN pass over `src/gate3/refinement.py` (and
  `src/gate3/container.py` for R1-A) that keeps the 8 positive-control/`ALREADY_SATISFIED` tests
  green.
