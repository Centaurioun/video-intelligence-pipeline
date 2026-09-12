# Cycle 3 Temporal / VFR / Determinism Review

**Reviewer:** Luna  
**Scope:** `docs/implementation-spec-v1.1.md`, sections 7, 8, 9, and the
temporal/determinism portions of sections 12–13.  
**Disposition:** Revise before implementation approval. The draft has the right
high-level invariants (half-open windows, PTS rather than `seconds × FPS`, an
explicit 2-FPS target schedule, typed time domains, a total tie rule, and a
repeatability gate), but several operational details remain under-specified.

## Findings

### C3-T01 — Critical: selected frames can legally fall outside their window

Section 7 says to select “the first decoded presentation frame at or after each
target,” but does not require the selected frame PTS to remain `< end`. At the
last target (`start + 3.5`), a sparse VFR stream can select a frame at `end` or
later (including a frame in the next technical window). That violates the
half-open window contract and can duplicate a frame across adjacent windows.

**Required clarification:** selection must be from presentation frames with
`target <= PTS < end`; if no such frame exists, emit a target-level missing
record and a coverage failure. A frame at exactly `end` belongs only to the next
window (if its target admits it), never to the current one. Add a fixture for a
target whose next available PTS equals or exceeds `end`.

### C3-T02 — High: the window grid and incomplete-tail policy are not defined

“Four-second, non-overlapping” does not define the origin of the grid, whether
windows begin at zero or the first usable stream timestamp, how negative/start
offset PTS values are handled, or whether a final partial interval is emitted.
It also does not state whether only complete `[start,start+4)` windows count in
the denominator. Different choices change the number of windows and the 2-FPS
sample count.

**Required clarification:** specify the canonical origin, stream-time versus
absolute PTS domain, duration/end calculation, and a policy such as “emit only
complete four-second windows; record a truncated tail as excluded coverage” (or
explicitly allow a shorter final window with its expected target count). Freeze
the policy in the manifest and test it.

### C3-T03 — High: floating-point target times are not a deterministic schedule

The notation `start + {0.0, 0.5, 1.0, ...}` is human-readable but does not define
how targets are represented or compared for arbitrary stream time bases. Binary
floating-point conversion can put an exact target on either side of a PTS,
especially when the time base denominator is not divisible by two.

**Required clarification:** represent target positions as rational/integer
time-base ticks (or define an exact rational comparison and rounding policy),
record the target tick and time base in every sample record, and specify the
conversion when `0.5 s` is not exactly representable. The oracle should assert
the exact eight targets for every complete four-second window under the chosen
policy, not merely compare decimal seconds.

### C3-T04 — High: “first decoded presentation frame” is not a stable VFR rule

Decoder order and presentation order are different in streams with B-frames.
The phrase can mean the first frame returned by the decoder whose PTS qualifies,
or the first frame after sorting by PTS. Equal PTS values, non-monotonic PTS,
timestamp discontinuities, and missing timestamps are not operationally defined.
The retained stream index/time base alone is insufficient to reproduce the
choice.

**Required clarification:** define a presentation-ordered candidate sequence and
its stable tie-break fields (for example PTS tick, source frame number/decoded
ordinal, and a documented duplicate policy). Define rejection/coverage behavior
for missing, non-monotonic, discontinuous, negative, or overflowed PTS and
whether timestamp normalization is permitted. Preserve the relevant raw and
normalized timestamp evidence.

### C3-T05 — High: duplicate suppression has no identity or aggregation semantics

The sample manifest includes “duplicate suppression, with a reason,” but the
contract does not define what is duplicate: equal PTS, equal source frame
identity, repeated decoded pixels, or repeated selection of one frame for
multiple targets. It also does not say whether the target record remains, which
sample supplies the window vector, or when deduplication occurs (within a window
versus across windows).

**Required clarification:** define a stable frame identity and a deterministic
dedup key; retain one auditable target row per scheduled target; distinguish
duplicate suppression from missing coverage; and specify whether deduplication
is limited to a window. Add fixtures for equal-PTS frames, repeated decoded
frames, and one frame selected by adjacent targets.

### C3-T06 — Medium: stream/time-base and PTS provenance are incomplete

The specification says to retain PTS, stream index, and time base, but does not
require the stream selection rule, time-base numerator/denominator encoding,
timestamp origin/offset, frame duration, or source frame/decoded ordinal. A
multi-stream file or a remuxed VFR input can therefore produce apparently valid
but non-comparable sample records.

**Required clarification:** freeze the eligible video-stream selection rule;
record exact rational time base, raw PTS, normalized comparison PTS, timestamp
offset/discontinuity evidence, and stable frame identity. Make these fields
required schema fields rather than optional mapping evidence.

### C3-T07 — Medium: the total tie order is not fully canonical across runtimes

The ranking rule orders by finite score, source revision ID, window start in
integer time-base units, then window ID. It does not define byte/Unicode
collation for IDs, serialization of integer ticks across differing time bases,
or a final unique fallback if two rows share all three keys. Exact cosine also
leaves accumulation order and floating-point precision unspecified.

**Required clarification:** define canonical ID collation and integer encoding;
include an arm/query/representation scope in the ranking key as appropriate;
require a unique final key (or reject key collisions); and freeze vector dtype,
normalization, accumulation order, and BLAS/thread settings. Non-finite and
zero-vector behavior should be identical in normal and exploratory outputs,
with exploratory ranking clearly excluded from primary metrics.

### C3-T08 — High: repeatability does not establish deterministic computation

Section 9 compares candidate identities/coverage, primary hit count, and top-ten
order, but does not require independent-process execution, fixed seeds, model
evaluation mode, deterministic decoder settings, thread counts, or matching
software/hardware fingerprints. Identical top-ten order can conceal changed
scores, vectors, sample mappings, or lower-ranked candidates; conversely, a
non-deterministic decoder can change coverage before the comparison detects it.

**Required clarification:** define repeat as a fresh process (and, if relevant,
fresh cache) against the same immutable inputs, with seeds and deterministic
runtime/decoder controls recorded. Compare canonical sample manifests, vectors
or their hashes, scores, complete ranked candidate identities/order, coverage
statuses, and primary metrics—not just the top ten. Any mismatch must identify
the first differing artifact and block PASS until explained by a new protocol
version.

### C3-T09 — Medium: 2-FPS cardinality and boundary tests are underspecified

The schedule implies eight targets in a complete four-second half-open window,
but the required tests do not state that cardinality or distinguish targets at
`start`, between PTS values, and at the excluded endpoint. “Four-second endpoint
inclusion” in section 12 is also ambiguous because the endpoint is excluded by
the half-open rule.

**Required clarification:** state `N=8` scheduled targets for each complete
window, zero-based target indices `0..7`, and the exact endpoint rule: `start`
included, `end` excluded. Rename the fixture requirement to “start inclusion /
end exclusion” and assert behavior for PTS exactly at both boundaries.

## Positive controls retained

The following are good foundations and should remain explicit in the next
revision:

- half-open technical intervals and typed separation of semantic, technical,
  source-PTS/frame, proxy, timeline, and rendered coordinates;
- prohibition on deriving source frames from `seconds × FPS`;
- retaining PTS, stream index, and time base in the sample manifest;
- visible coverage failures instead of invented timestamps;
- a deterministic total-order tie rule and frozen thresholds;
- synthetic CFR/VFR, non-unit-time-base, duplicate, missing-timestamp, tie, and
  repeatability fixtures; and
- a PASS block when repeatability differs and no silent fallback to cloud or a
  different arm.

## Recommended acceptance gate

Before implementation approval, the specification should make the target-to-frame
mapping a fully typed, integer/rational, presentation-ordered function with an
explicit in-window predicate and target-level audit rows. It should also define
the complete canonical ranking key and a repeat protocol that compares all
derived temporal artifacts, not only top-ten outcomes. Once those amendments are
made, the temporal contract will be implementable without decoder- or runtime-
specific interpretation.
