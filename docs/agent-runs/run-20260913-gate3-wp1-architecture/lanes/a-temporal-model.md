# Lane A — Temporal model (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `a-temporal-model`
**Mode:** READ-ONLY (child wrote nothing; memo persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (independently re-hashed at both refs); authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Disposition:** `INTEGRATED` (evidence accepted into the G3-WP1 synthesis; not a design approval)

## Verdict

The shared §4 typed-interval envelope **already contains every slot** Gate-3 source-native refinement
needs (`origin_description`, `start`/`end`, `endpoint_semantics`, `time_base_or_rate`,
`mapping_artifact_ref`, `precision`, `evidence_assertion_refs`, `producer_attempt_id`,
`refinement_eligibility`). **No shared-contract change is required.** Gate 3 needs only *encoding rules*
on those existing slots, local validation rules, and two artifact types — but **9 semantic choices are
genuinely unfrozen** and must be escalated rather than invented by Gate 3.

## Envelope mapping (proves no contract change)

| §4 slot | Gate-3-local content |
| --- | --- |
| `time_domain` | `source_pts` \| `source_frame` |
| `origin_description` | origin-basis token + numeric origin facts |
| `start` / `end` | integer ticks |
| `endpoint_semantics` | `half_open` (or named external standard) |
| `time_base_or_rate` | exact rational |
| `mapping_artifact_ref` | per-hop / frame-table artifact IDs |
| `precision` | Gate-3-local derivation/projection token |
| `evidence_assertion_refs` | the `MEASURED` assertion IDs |
| `producer_attempt_id` | refinement attempt |
| `refinement_eligibility` | Gate-3-local eligibility value |

Frame-table digest, DTS table, VFR classification and residuals are all reachable through
`mapping_artifact_ref` / `evidence_assertion_refs`. **Note:** §4 does not define the value *type* of
`start`/`end`, so the integer-tick encoding is a Gate-3-local **proposal**, not an authority requirement.

## Minimum Gate-3-local temporal rules

`[A]` = grounded in existing authority; `[P]` = proposed design.

- **R1** `[A for no-bare-float + §4 time_base_or_rate; P for encoding]` Every stored position is an
  integer tick count paired with an exact rational time base (num/den, den>0, reduced). Floats/decimals
  are never positions of record.
- **R2** `[P]` Seconds are **derived** only: `sec = ticks·num/den` kept exact; a decimal projection is a
  labelled convenience value and may never be re-imported as a position.
- **R3** `[A via D10 rejected alternative]` Rate fields are exact rationals; a single "nominal FPS" is
  never the rate of record.
- **R4** `[P; at-or-after convention has a Gate-0 precedent]` Internal arithmetic performs **no
  rounding**. Floor/at-or-after selection picks a frame for a requested target; round-half-even is used
  only for decimal display projection. The applied rule is a recorded field, never implicit.
- **R5** `[A §4 origin requirement; P for granularity]` Every source_pts/source_frame interval records
  absolute stream PTS ticks, stream time_base, `first_presentation_pts`, declared container/stream
  `start_pts` and `start_time`, and an `origin_basis` token. A rebased value is never stored as absolute.
- **R6** `[A §1]` A change of origin basis creates a **NEW** interval record; corrections supersede,
  never overwrite.
- **R7** `[A §4]` `source_pts` is primary; `source_frame` is **derived** and is `NOT_OBSERVED` unless a
  validated presentation-order PTS enumeration for that stream/revision is retained. A frame index
  without enumeration may not be claimed.
- **R8** `[A §4 half-open; P for tick realization]` Half-open on ticks: `start_pts = PTS(first included
  frame)`; `end_pts = PTS(first EXCLUDED frame)`. `end_pts` is never the PTS of the last included frame.
- **R9** `[P]` `source_frame` is a presentation-order ordinal with a declared dedupe policy; a
  decode-order ordinal may never be stored in the `source_frame` field.
- **R10** `[P; §4 has NO DTS slot]` DTS/reorder evidence lives in the **mapping artifact**, not the
  envelope: record `has_b_frames`/reorder depth, whether DTS is available or PTS is
  `best_effort_timestamp`, and per-endpoint pts+dts.
- **R11** `[A §4 verbatim]` **Never** `frame = seconds × nominal FPS`. Deterministic alternative:
  enumerate presentation PTS and select by **lookup** on the enumerated sequence.
- **R12** `[P; research 02]` `vfr` is **tri-state** (`unknown|false|true`) derived from measured
  consecutive presentation-timestamp deltas — never from the count of differing metadata rates. Frame
  arithmetic depends only on enumerated PTS, so classification is advisory metadata, not a gate on
  arithmetic.
- **R13** `[P]` **Necessary** metadata: time_base, source revision digest, stream index, per-frame PTS
  enumeration, tool+version. **Indicative only:** `avg_frame_rate`, `r_frame_rate`, `fps`, `nb_frames`,
  container duration. Claiming frame-level precision from indicative-only metadata is a **hard error**.
- **R14** `[P; grounded in pre-Astra 07 §4.3]` **Hard errors:** `start_pts >= end_pts`; den<=0 or
  time_base absent; endpoint not a member of the validated PTS sequence (except a declared tail); end
  beyond `last_pts + inferred last-frame extent`; stream index absent; source revision digest mismatch;
  `source_frame` claimed without enumeration.
- **R15** `[P]` **Uncertainty** (must be represented, not an error, not silently dropped): non-uniform
  local rate regime; PTS discontinuity inside the interval; end at end-of-stream (true end
  unobservable); container `start_time` ≠ first frame PTS; duplicate PTS; DTS unavailable; PTS from
  `best_effort_timestamp`.
- **R16** `[P]` A requested time landing between frames becomes an explicit snapping **result**; request
  and result are both retained with distinct types.
- **R17** `[A §4 + §1; P for per-hop decomposition]` Every hop
  `source_pts → source_frame → proxy_time → timeline_time → rendered_output` has its **own** opaque-ID
  mapping artifact with digest, parent mapping IDs, from/to domain + revision/artifact identity, method
  (`identity|affine|frame_list|piecewise`), exact rational params or frame-list ref, both time bases,
  exactness class, residual, and the sample points actually validated.
- **R18** `[P]` Affine is sufficient **only** when rate is constant across the hop, no speed change, no
  overlap/transition, no reordering/dup/drop at the boundary, and parameters are exact rationals;
  otherwise frame-list/piecewise is mandatory.
- **R19** `[A §2 + AGENTS.md 13]` A missing hop is `NOT_OBSERVED`, never assumed identity.
- **R20** `[A §4 final paragraph + D24]` A refinement proves **technical bounds only**; it never proves a
  semantic boundary, and a human editorial decision is separately required before an edit plan consumes
  the range.

**Authority strength today:** only R1–R3, R5–R8, R11, R17, R19, R20 rest on existing authority. The lane
recommends **NOT** promoting any `[P]` rule to a frozen Gate-3 rule before U1/U2/U3/U5/U6/U7 are answered.

## Unresolved — needs human decision

- **U1 Tail / last-frame end PTS.** (a) open-ended tail sentinel, exclude final frame from refinable
  ranges; (b) `last_pts + last observed inter-frame delta` (only if locally uniform); (c)
  `last_pts + extent` from `duration_ts`/`nb_frames`; (d) refuse refinement for the final frame.
  *Wrong ⇒* last clip silently truncated by one frame, or carries a fabricated frame extent; render
  duration and QC disagree with the plan.
- **U2 Frame-index basis.** (a) 0-based presentation-order ordinal over all presentation frames;
  (b) ordinal over deduplicated frames; (c) decode-order ordinal; (d) count from declared start frame.
  *Wrong ⇒* off-by-N between tools; "frame 420" is a different frame per tool; order swap under B-frames.
- **U3 Requested-time snapping.** (a) start = first PTS ≥ target, end = first PTS > target; (b) nearest
  frame both ends; (c) floor both ends; (d) refuse and require human pick. *Wrong ⇒* systematic
  one-direction ±1-frame bias on every clip.
- **U4 Decimal projection rounding.** (a) exact rationals everywhere, decimals only in a labelled
  display field, round-half-even; (b) truncate toward zero; (c) truncate toward −inf; (d) stored floats
  with a precision label. *Wrong ⇒* same media yields different stored numbers across runs; a rounded
  value cannot be re-imported to the same tick; false "drift" in diffs.
- **U5 "Duration" semantics** under half-open + speed/transition/overlap. (a) `end_pts − start_pts`
  (excludes last frame's own extent); (b) add the last included frame's extent; (c) declared timeline
  span with overlap accounted separately; (d) refuse when a transition overlaps pending policy.
  *Wrong ⇒* every clip one frame short/long; 1–4 s compliance and montage total measured against the
  wrong quantity; overlap double-counts.
- **U6 `precision` vocabulary shape.** (a) one combined token covering derivation class + projection
  status; (b) two concepts — derivation token plus `assertion_status=UNCERTAIN`; (c) adopt the pre-Astra
  02 `TIMING_*` failure states as authoritative with precision derived; (d) minimal set
  (`semantic-window|source-pts|source-frame|timeline|rendered-output`). *Wrong ⇒* a token like
  "source-pts" implies derivation never performed; status and precision conflate so uncertain
  measurement reads as either missing or exact.
- **U7 Non-uniformity classification criterion/scope.** (a) strict integer-tick equality of consecutive
  deltas, per interval; (b) ±1-tick tolerance; (c) per-stream over the full enumeration only; (d) leave
  tri-state `unknown` unless a human accepts a threshold. *Wrong ⇒* tolerance hides real drift, strict
  equality flags benign timebase rounding as VFR, per-stream leaves long streams permanently unknown.
- **U8 Is DTS evidence mandatory for a `source_frame` claim?** (a) mandatory (no DTS ⇒ downgrade to
  `source_pts` only); (b) best-effort + uncertainty flag; (c) mandatory only when `has_b_frames>0`;
  (d) mandatory only when the orders differ at the endpoint. *Wrong ⇒* (b)/(d) over-claim frame
  validation on reordered streams; (a) blocks valid intra-only media.
- **U9 Discontinuity policy.** (a) hard error; (b) uncertainty flag on one interval; (c) split into
  intervals with an explicit gap record; (d) refuse and require human review. *Wrong with (b) ⇒* one
  interval silently spans a timestamp gap and renders as continuity that never existed.
- **U10 Mapping-hop validation requirement.** (a) sampled round-trip with zero residual before a hop is
  `exact`; (b) permit a residual bound and mark quantized; (c) trust the transcode config (`copyts`)
  without measurement; (d) forbid proxies for refinement. *Wrong with (c) ⇒* exactly the "proxy frame
  number = source frame number" failure; (a) may be unachievable after NLE quantization and would block
  all NLE paths.
- **U11 Timeline-domain representation.** (a) integer ticks in a declared project timebase; (b) exact
  rational seconds; (c) frames at a declared project rate. *Wrong ⇒* silent quantization at export and
  drift between preview and final render.

## Interface sketch (conceptual field names; NOT production schemas)

**`refinement_record`:** `refinement_id`; `interval_id`; `source_revision_id`; `stream_index`;
`time_domain`; `origin{stream_start_pts, stream_start_time, container_start_time,
first_presentation_pts, origin_basis}`; `time_base{num,den}`; `endpoints{start_ticks, end_ticks,
endpoint_semantics, end_is_stream_tail}`; `frame_table_ref` + `frame_table_ordering=presentation`;
`start_frame_index`/`end_frame_index`/`frame_index_basis`/`dedupe_policy`;
`reorder{has_b_frames, max_reorder_depth, dts_available, ordering_basis}`;
`rate_regime{uniform|non_uniform|unknown, scope, nominal_rate_num/den}`; `vfr{unknown|false|true}`;
`precision_token`; `refinement_eligibility`; `evidence_class=MEASURED`;
`method{tool, tool_version, command_profile_digest, derivation}`; `validation_results[]`;
`uncertainty[]`; `supersedes`/`superseded_by`.

**`mapping_artifact` (one per hop):** `mapping_id` + digest; `hop`; `parent_mapping_ids`;
`from_domain`/`to_domain`; `from_ref`+digest / `to_ref`+digest; `method`; exact rational `params` OR
`frame_list_ref`+digest; `from_time_base`/`to_time_base`; `speed_or_time_remap`;
`overlap_or_transition_note`; `exactness(exact|quantized|unverified)`; `residual_bound`;
`validated_sample_points`; `validation_tool_and_run`; `producer_attempt_id`; retention/availability.

## Risks — ways this could lie

1. Three-decimal provider seconds presented as frame-accurate.
2. `seconds × nominal FPS` on a stream merely **labelled** CFR ⇒ silent, unbounded, one-directional
   drift that still passes the in-bounds check.
3. `30000/1001` vs nominal 30 ⇒ ≈3.6 s/hour ⇒ ≈108 frames/hour at 30 fps.
4. Assuming first frame is time zero when `start_pts ≠ 0` (e.g. TS ≈1.4 s) ⇒ constant offset that looks
   precise.
5. Decode-order ordinal used as frame index under B-frames ⇒ scrambled index.
6. `best_effort_timestamp` treated as authoritative PTS.
7. `nb_frames`/container frame count treated as validated.
8. `avg_frame_rate` treated as the true rate.
9. Proxy frame number assumed equal to source frame number.
10. Rendered-output timestamp copied backward as source PTS.
11. `end_pts` = last included frame's PTS instead of the next ⇒ every clip off by one frame.
12. Tail filled with a fabricated frame extent.
13. Rounding applied only for display but the rounded value persisted.
14. Mapping artifact bound to a stale proxy/plan revision reused without digest check.
15. Interval passing `start<end` and in-bounds while spanning a PTS discontinuity.
16. A precision token asserted with no derivation behind it.
17. Provider `frame_accurate` flag or decimal seconds used as cut proof.
18. Inconsistent PTS dedupe between tools ⇒ off-by-N.
19. Rebased-to-zero values stored in a field a consumer reads as absolute.
20. Speed-remapped or transitioned timeline hop assumed affine.

## What the child could not verify

No ffprobe/ffmpeg run, no media probed, no render; no VFR fixture exists on this branch; archive codec/
reorder composition is protected and `NOT_OBSERVED`; OTIO/Premiere quantization and relink behavior never
tested; §4's `start`/`end` value type and the precision vocabulary are not fixed by authority; all `[P]`
rules are proposals, not repository requirements; v1.0 report read only in cited sections.
