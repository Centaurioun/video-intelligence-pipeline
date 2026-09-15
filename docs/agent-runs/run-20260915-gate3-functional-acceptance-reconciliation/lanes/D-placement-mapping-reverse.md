# LANE D — PLACEMENT / MAPPING / REVERSE MAPPING

**Lane id:** `D-placement-mapping-reverse`
**Run:** `run-20260915-gate3-functional-acceptance-reconciliation`
**Mode:** READ-ONLY (no repo file inside `video-intelligence-pipeline-functional-v1`
or `video-intelligence-pipeline` was modified, created or deleted; scratch only under `/tmp`)
**Candidate worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
**HEAD SHA inspected:** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only)
**FINAL_FUNCTIONAL_CODE_SHA:** `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
**F2 artifact set:** `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/F2-multi/`
**Scope:** functional only. Security / authority-of-principal is NOT judged here.

---

## 0. SHA / byte-identity precheck

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
$ git log --oneline -3
dadbcfc docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
1eddef9 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
f8b031d docs(gate3): functional-prototype completion handoff (docs-only)

$ git diff 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -- src/gate3/       # EMPTY
$ git diff --stat 1eddef9 -- src/ | wc -l
0
```

**VERIFIED** — the worktree HEAD is docs-only and `src/` bytes are identical to
`FINAL_FUNCTIONAL_CODE_SHA`. The persisted F2-multi run binds the same SHA:
`chain-summary.json:base_code_sha == 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`,
`attempt_id == att-F2-multi` (the handoff's "F2b").

Note: the candidate worktree carries a pre-existing untracked `docs/gate3/` directory and the
F2-multi artifact directory timestamps postdate my session start; I neither created nor wrote
them. Not attributed to this lane.

---

## 1. F2 two-placement construction — VERIFIED

Source: `src/gate3/functional_prototype.py`

| Claim | Evidence |
|---|---|
| F2 real case selects intervals by measured PTS **index** pairs `(2,20)` and `(30,48)` | `functional_prototype.py:60-61` (`("F2","real"): {... "interval_indices": [(2, 20), (30, 48)]}`) |
| indices are resolved against the measured PTS enumeration, never seconds×nominal FPS | `functional_prototype.py:143-158` (`select_intervals`), called at `:337` (`intervals = select_intervals(m, case["interval_indices"])`) |
| placements p1/p2 on track `V1`, `order_index` 0/1, contiguous timeline cursor | `functional_prototype.py:363-379`, specifically `:368-371` (`span = end_ticks - start_ticks`; `TimelinePlacement(f"p{idx+1}", "PLAN-"+attempt, 1, …, "V1", idx, timeline_cursor, timeline_cursor + span, "map-"+attempt, domain)`) |
| complete A.7 records (not id strings) are what the plan is built from | `functional_prototype.py:373-378` (`record = dict(pl.to_record())`; `record["source_interval"] = [start_ticks, end_ticks]`), plan at `:380-386` |

Persisted values (`.gate3-artifacts/.../F2-multi/chain-summary.json`):

```
refined_intervals      = [[1024, 10240], [15360, 24576]]
placements[0] = {placement_id p1, track V1, order_index 0, timeline [0, 9216),   endpoint_semantics half_open, source_interval_ref ref_d30ebd363b78f595}
placements[1] = {placement_id p2, track V1, order_index 1, timeline [9216, 18432), endpoint_semantics half_open, source_interval_ref ref_d30ebd363b78f595}
```

`9216 = 10240 − 1024 = 24576 − 15360` — arithmetic confirmed independently
(`/tmp/laneD_halfopen.py`: `9216 == 10240-1024 == 24576-15360: True`). Independently, the persisted
PTS enumeration (`chain-evidence.json` → refinement `validation_results[1].pts_ticks`) gives
`pts_ticks[2]=1024`, `[20]=10240`, `[30]=15360`, `[48]=24576`, so the boundary values come from the
measured lattice.

**VERIFIED.**

---

## 2. Same-track no-overlap is the PRODUCTION invariant — VERIFIED (not harness-only)

Call path:
* `functional_prototype.py:299` — `from gate3.placement import TimelinePlacement, check_no_overlap`
* `functional_prototype.py:179-189` — `_no_overlap_gate(placement_records, check_no_overlap)` runs
  **the callable it is handed**; the harness owns no overlap predicate of its own
  (`:186` `check_no_overlap(placement_records)`)
* `functional_prototype.py:594` — `"same_track_overlap_absent": _no_overlap_gate(placement_records, check_no_overlap)`
* `functional_prototype.py:591` — `"placements_are_ordered": [p.order_index for p in placements] == list(range(len(placements)))`
* `src/gate3/placement.py:33-45` — `validate_placement_set`: groups by track, compares timeline-domain
  identity, rejects `b.start < a.end`; `:46` — `def check_no_overlap(ps): return validate_placement_set(ps)`
  (thin delegation, not a re-implementation)
* `src/gate3/plan.py:7` imports `validate_placement_set`; `plan.py:65` calls
  `validate_placement_set(self.placements)` inside `EditPlanRevision.__post_init__`, with the
  documented warning at `plan.py:38-45` (`_placement_id_projection` docstring): *"the plan's
  INTERNAL placements stay the full L4 records — FR-13 same-track no-overlap is enforced over them …
  `placement.placement_interval` returns `None` for a bare id string, so an id-only internal
  representation would make FR-13 vacuous."* `plan.py:166` shows the A.6 emission projects to id
  strings only (so the invariant must — and does — run before projection).

Empirical (`PYTHONPATH=src python3 /tmp/laneD_overlap_binding.py`):

```
OVERLAP pair -> ValueError('same-track placements overlap')   <-- production predicate fires
ADJACENT half-open pair [0,9216)/[9216,18432) -> no error (correct)
different track span overlap -> no error
_no_overlap_gate(overlap, check_no_overlap)   -> False
_no_overlap_gate(adjacent, check_no_overlap)  -> True
run_chain line: "same_track_overlap_absent": _no_overlap_gate(placement_records, check_no_overlap),
imported from gate3.placement: from gate3.placement import TimelinePlacement, check_no_overlap
complete A.7 records -> validate_placement_set: None (no error)
ID-ONLY list ['p1','p2'] -> validate_placement_set: None (no error -> FR-13 VACUOUS, exactly plan.py:38-45 warns)
overlapping complete records -> ValueError('same-track placements overlap')
plan.py calls validate_placement_set in __post_init__: ['validate_placement_set(self.placements)']
```

The reported `same_track_overlap_absent: true` is therefore the production FR-13 predicate running
over the same complete A.7 records the plan was constructed from — **not** a harness-only predicate
and **not** vacuous. **VERIFIED.**

---

## 3. Half-open boundary behaviour — VERIFIED

**Model.** `src/gate3/placement.py:7` freezes `endpoint_semantics: str = "half_open"`;
`placement.py:12` rejects any other value: `if self.playback_speed!=… or self.endpoint_semantics!="half_open": raise ValueError("outside initial scope")`.
`placement.py:35-36` documents `[0,100)/[100,200)` as adjacent (only `b.start < a.end` rejects).

Observed refusal (`/tmp/laneD_overlap_binding.py`):

```
default: half_open
endpoint_semantics='closed'      -> ValueError('outside initial scope')
endpoint_semantics='open'        -> ValueError('outside initial scope')
endpoint_semantics='half_closed' -> ValueError('outside initial scope')
endpoint_semantics='HALF_OPEN'   -> ValueError('outside initial scope')
endpoint_semantics=''            -> ValueError('outside initial scope')
```

**Adapter fix.** `src/gate3/render_adapter.py:347` — `if lo<=int(frame)<hi:` (with the authority
comment at `:340-346`). This is the R1 line; it is a strict half-open predicate.

**Independent execution on REAL `TimelinePlacement` records + the real adapter**
(`PYTHONPATH=src python3 /tmp/laneD_halfopen.py`; records built from the persisted F2-multi values,
`plan_scope=SYNTHETIC_FIXTURE`, A.6 id list resolved through the A.7 records):

```
p1 track=V1 order_index=0 [0,9216)  endpoint_semantics='half_open'
p2 track=V1 order_index=1 [9216,18432) endpoint_semantics='half_open'
segments from the real adapter: [('p1', 0, 9216), ('p2', 9216, 18432)]

 frame=     0 -> placement_id='p1'   timeline_interval=(0, 9216)
 frame=     1 -> placement_id='p1'   timeline_interval=(0, 9216)
 frame=  9215 -> placement_id='p1'   timeline_interval=(0, 9216)
 frame=  9216 -> placement_id='p2'   timeline_interval=(9216, 18432)   <-- shared boundary -> p2 (NOT p1)
 frame=  9217 -> placement_id='p2'   timeline_interval=(9216, 18432)
 frame= 18431 -> placement_id='p2'   timeline_interval=(9216, 18432)
 frame= 18432 -> placement_id=None   timeline_interval=None            <-- outside every placement
 frame= 18433 -> placement_id=None   timeline_interval=None
```

Same result reproduced against the **persisted** evidence segments
(`/tmp/laneD_reverse_recompute.py`, section 1):

```
 frame=  9215 -> 'p1'   timeline=(0, 9216)     source=(1024, 10240)
 frame=  9216 -> 'p2'   timeline=(9216, 18432) source=(15360, 24576)   <-- 9216 resolves to p2, not p1
 frame= 18432 -> None   timeline=None          source=None             <-- 18432 does NOT resolve to p2
```

Exact answers for the required two coordinates: **9216 → `p2`** (timeline `(9216,18432)`,
source `(15360,24576)`); **18432 → no placement** (`placement_id=None`, `timeline_interval=None`,
`source_interval=None`). **VERIFIED.**

---

## 4. What artifact the mapping digest binds — VERIFIED (envelope, NOT the MP4)

`src/gate3/render_adapter.py::SyntheticRenderAdapter.render` — the digest is taken from the bytes
actually written to `out_path` and used for **both** the artifact and the mapping:

```python
253:  p=pathlib.Path(out_path);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
254:  written=p.read_bytes();digest=hashlib.sha256(written).hexdigest()
255:  artifact={"artifact_id":"render_"+digest[:16],"artifact_type":"rendered_output","digest":digest,
...
262:  from gate3.mapping import HOP_TIMELINE_TO_RENDERED,MappingArtifact
265:  mapping=MappingArtifact(mapping_id="map_"+digest[:12],artifact_type="mapping_artifact",
266:                          digest=digest,
267:                          parents=(digest,)+tuple(str(seg["placement_id"]) for seg in placements),
```

`src/gate3/render_adapter.py::verify_rendered_output` (`:199-216`) re-measures the artifact's own
bytes:

```python
206:  written=p.read_bytes()
207:  _require(artifact.get("digest")==hashlib.sha256(written).hexdigest(),
208:           "rendered output bytes do not match the recorded digest")
209:  _require(artifact.get("byte_count")==len(written), …)
```

`src/gate3/mapping.py:138-154` (`MappingArtifact`) validates hop/type/provenance/method but contains
**no** comparison of `mapping.digest` against any rendered artifact; `mapping.py:169-181`
(`validate_hop`) recomputes only T10 exactness (`residual`/transform/sample). So there is no
independent `assert mapping.digest == artifact.digest` anywhere in `src/` or `tests/`; the equality
holds by construction in `render()` (one `digest` local feeding both objects) plus the byte
re-measurement of the artifact.

Observed (`/tmp/laneD_overlap_binding.py`, section 5):

```
sha256(envelope.bin)      = 5f16ab2891a6e68e2de70ec1489d39ed8953c8dee1c7c580c9da413acd3b4d09
sha256(rendered_media.mp4)= 3bc2862d4b26911c1acf88ba89bfd20ed242712b89e3c424217a726e264aa80d
summary['render']['digest']   = 5f16ab2891a6e68e2de70ec1489d39ed8953c8dee1c7c580c9da413acd3b4d09
summary['mapping']['digest']  = 5f16ab2891a6e68e2de70ec1489d39ed8953c8dee1c7c580c9da413acd3b4d09
evidence['mapping']['digest'] = 5f16ab2891a6e68e2de70ec1489d39ed8953c8dee1c7c580c9da413acd3b4d09
rendered_media.sha256         = 3bc2862d4b26911c1acf88ba89bfd20ed242712b89e3c424217a726e264aa80d
mapping.digest == envelope sha: True
mapping.digest == mp4 sha     : False
verify_rendered_output(persisted artifact) -> True
mapping parent[0] == envelope sha: True
mp4 appears as a mapping parent: False
mp4 bound by any mapping/artifact digest field: False
```

**Answer:** the `mapping.digest` is the SHA-256 of the deterministic `G3RENDER\0` + JSON
**envelope** `synthetic-render-envelope.bin` (3923 bytes), i.e. the same digest as
`render.digest`. It does **not** bind the decodable `rendered_media.mp4`
(`3bc2862d…`, 3854 bytes); that MP4 is separately attributed as
`rendered_media.sha256` and separately staged (`staging-set.json`:
`mp4 staged: True | digest matches: True`). `functional_prototype.py:29-30` and the handoff
(F1: *"separately digest-attributed"*) disclose exactly this split. This is honest and, on the
verified claims, not a defect; it would only be a defect against a claim that the mapping binds the
decodable media, which neither the handoff nor the run asserts. **VERIFIED.**

---

## 5. Reverse mapping resolves each placement to its claimed source interval — VERIFIED

Persisted `reverse_mapping` (`chain-summary.json`; byte-identical to
`chain-evidence.json:reverse_mapping` — checked equal):

```json
[
 {"coordinate_domain":"rendered_output","timeline_tick":0,    "placement_id":"p1",
  "timeline_interval":[0,9216],    "source_interval":[1024,10240], "source_interval_ref":"ref_d30ebd363b78f595"},
 {"coordinate_domain":"rendered_output","timeline_tick":9216, "placement_id":"p2",
  "timeline_interval":[9216,18432],"source_interval":[15360,24576],"source_interval_ref":"ref_d30ebd363b78f595"}
]
```

`p1 → [1024,10240]` and `p2 → [15360,24576]` confirmed.

Independent recomputation (`PYTHONPATH=src python3 /tmp/laneD_reverse_recompute.py`) — real
`SyntheticRenderAdapter` over the **persisted** segments + persisted mapping record:

```
== (1) real adapter over PERSISTED evidence segments/mapping ==
  tick=     0 placement=p1 timeline=(0, 9216)    source=(1024, 10240)  persisted=[1024, 10240]
  tick=  9216 placement=p2 timeline=(9216, 18432) source=(15360, 24576) persisted=[15360, 24576]
  MATCHES persisted reverse_mapping: True
  p1 -> [1024,10240]: True
  p2 -> [15360,24576]: True
```

Second, independent reconstruction from the persisted `TimelinePlacement` values + the persisted
refined intervals, re-rendered through the real adapter:

```
== (2) reconstructed REAL TimelinePlacement + inline measured source_interval ==
  tick=     0 placement=p1 timeline=(0, 9216)     source=(1024, 10240)
  tick=  9216 placement=p2 timeline=(9216, 18432) source=(15360, 24576)
  segment timeline spans: [(0, 9216), (9216, 18432)]  vs refined intervals: [(1024, 10240), (15360, 24576)]
```

**VERIFIED** — my recomputation matches the persisted values exactly.

---

## 6. R1 is exercised by actual runtime evidence (non-vacuous) — VERIFIED

Persisted fields that exercise the shared boundary tick:

| Field | Value |
|---|---|
| `chain-summary.json:reverse_mapping[1].timeline_tick` | `9216` (== p2's inclusive origin == p1's exclusive end) |
| `chain-summary.json:reverse_mapping[1].placement_id` | `"p2"` |
| `chain-summary.json:mapping.validated_sample` | `[0, 9216, 18432]` (contains the boundary tick) |
| `chain-summary.json:checks.reverse_mapping_resolves_expected_source_interval` | `true` |
| `chain-summary.json:checks.mapping_exact` | `true` |
| `chain-summary.json:checks.same_track_overlap_absent` | `true` |
| `chain-summary.json:all_checks_passed` | `true` |

The reverse list is produced by the production adapter
(`functional_prototype.py:403-404`: `reverse = [adapter.resolve_output_frame(render_out, s["timeline_start_ticks"]) for s in segments]`)
and the check compares each result to the measured interval
(`functional_prototype.py:521-523`, `:576`): `reverse_ok = all(r.get("source_interval") is not None and tuple(r["source_interval"]) == tuple(iv) for r, iv in zip(reverse, intervals))`.

Pre-fix replay over the SAME persisted segments (no repo edit; `/tmp/laneD_reverse_recompute.py`
section 3):

```
   pre-fix frame=     0 -> placement_id='p1' source_interval=(1024, 10240)
   pre-fix frame=  9216 -> placement_id='p1' source_interval=(1024, 10240)   <-- WRONG (post-fix p2)
   pre-fix frame= 18432 -> placement_id='p2' source_interval=(15360, 24576)  <-- WRONG (post-fix None)
  pre-fix would resolve 9216 to p1 (WRONG; post-fix p2): True
  pre-fix would resolve 18432 to p2 (WRONG; post-fix None): True
```

Pre-fix, `reverse[1]["source_interval"] == [1024,10240] != intervals[1] == (15360,24576)` →
`reverse_ok False` → `reverse_mapping_resolves_expected_source_interval False` →
`all_checks_passed False`. The F2-multi evidence therefore **would have failed before the R1 fix**,
and it does so through the production predicate rather than through a harness re-implementation.
**VERIFIED (non-vacuous).**

---

## 7. Defects / vacuous checks / harness-only predicates

**(a) No harness-only overlap predicate.** `_no_overlap_gate` (`functional_prototype.py:179-189`)
is a pure dispatcher; the predicate is `gate3.placement.check_no_overlap`. The `same_track_overlap_absent`
flag cannot be produced by a harness-local re-implementation. **No defect.**

**(b) No vacuous FR-13 check.** The plan is built from complete A.7 records
(`functional_prototype.py:373-378` → `:380`), and `plan.py:65` runs
`validate_placement_set` over them. The id-only alternative is demonstrably vacuous
(`validate_placement_set(["p1","p2"])` → no error) and was avoided. **No defect.**

**(c) Residual: the contradiction precheck in `resolve_output_frame` is inconsistent and
over-broad — FAIL-CLOSED, unreachable via the supported render path.**
`src/gate3/render_adapter.py:328-337` (raise site `:337`, containment test `:336`,
`if int(rendered[0])<=int(frame)<=int(rendered[1]) and [int(timeline[0]),int(timeline[1])]!=[lo,hi]:`)
still uses an **inclusive** upper bound; and, because it iterates the cross-product
`for segment in out["segments"] for declared in self._declared_segments(mapping)`, any caller-declared
segment list covering more than one placement can raise a spurious refusal regardless of the frame.
Demonstrated with a legitimate 1:1 piecewise declaration for the same p1/p2
(`PYTHONPATH=src python3 /tmp/laneD_residual.py`):

```
  frame=     0 -> ValueError('mapping contradicts the rendered output segments')
  frame=  9215 -> ValueError('mapping contradicts the rendered output segments')
  frame=  9216 -> ValueError('mapping contradicts the rendered output segments')
  frame= 18431 -> ValueError('mapping contradicts the rendered output segments')
  frame= 18432 -> ValueError('mapping contradicts the rendered output segments')
  (no declared segments) frame=9216 -> p2
```

Assessment: it **fails closed** (raises, never mis-attributes), it is **not reachable** from the
harness because `render()` always constructs `MappingArtifact(..., params={})`
(`render_adapter.py:269`) so `_declared_segments()` returns `[]`, and the F2/F1 runs are unaffected
(`params: {}` in the persisted `chain-evidence.json:mapping`). The handoff (R1 section, "Declined
(recorded)") discloses the inclusive bound; my evidence additionally shows the scope is broader than
"still inclusive" (it is a per-segment cross-product, so it is wrong for any multi-placement declared
mapping, not only at the shared boundary). Classification: **NOT_OBSERVED in runtime evidence /
PARTIALLY_VERIFIED as characterized** — a latent, non-blocking, fail-closed residual in a frozen
module, not a manifested defect on the verified honest path. Smallest exact locus:
`src/gate3/render_adapter.py:328-337`.

**(d) No mapping/reverse defect found on the supported path.** Selection
(`render_adapter.py:338-360`) is half-open and returns `None` outside every placement; the returned
`source_interval` prefers the segment's declared measured source ticks and falls back to the timeline
interval only when absent (`:351-353`), which is the documented identity-hop behaviour. The mapping
digest binds the envelope (item 4) and the MP4 is separately staged/digested. **No defect.**

---

## Command index (all commands were run from the candidate worktree; nothing written outside `/tmp`)

```
git log --oneline -3
git diff 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -- src/gate3/
PYTHONPATH=src python3 /tmp/laneD_halfopen.py
PYTHONPATH=src python3 /tmp/laneD_reverse_recompute.py
PYTHONPATH=src python3 /tmp/laneD_overlap_binding.py
PYTHONPATH=src python3 /tmp/laneD_residual.py
shasum -a 256 .gate3-artifacts/.../F2-multi/synthetic-render-envelope.bin .gate3-artifacts/.../F2-multi/rendered_media.mp4
```

## Claim classification summary

| # | Claim | Classification |
|---|---|---|
| 0 | `src/` bytes == `FINAL_FUNCTIONAL_CODE_SHA` | VERIFIED |
| 1 | F2 intervals `(1024,10240)/(15360,24576)`, p1 `[0,9216)` / p2 `[9216,18432)` on V1, order 0/1, `9216 = 10240−1024 = 24576−15360` | VERIFIED |
| 2 | No-overlap is the production `gate3.placement.check_no_overlap`; `plan.py` runs it over complete A.7 records | VERIFIED |
| 3 | `endpoint_semantics == "half_open"` frozen; adapter predicate `lo <= frame < hi`; 9216→p2, 18432→nothing | VERIFIED |
| 4 | Mapping digest binds the synthetic envelope bytes; decodable MP4 separately attributed | VERIFIED |
| 5 | `reverse_mapping` p1→[1024,10240], p2→[15360,24576]; independent recomputation matches | VERIFIED |
| 6 | F2-multi runtime evidence exercises tick 9216; pre-fix predicate would fail the check | VERIFIED (non-vacuous) |
| 7c | Contradiction precheck inclusivity/scope (`render_adapter.py:328-337`) | NOT_OBSERVED at runtime / PARTIALLY_VERIFIED as characterized (fail-closed, unreachable via `render()`) |

LANE_D_VERDICT: SOUND — all seven F2 placement/mapping/reverse claims independently reproduced against the persisted run and the real modules; the only residual is a fail-closed, harness-unreachable inconsistency at `src/gate3/render_adapter.py:328-337`.
