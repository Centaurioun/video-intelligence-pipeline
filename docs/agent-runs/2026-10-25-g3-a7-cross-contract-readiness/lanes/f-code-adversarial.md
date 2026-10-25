# Lane F — Adversarial code / feasibility review (G3 A-7 / P2)

Base: `813f1982416fda7cb5619c903a607df148df2140`. Interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.9, pytest 8.3.3). All experiments under `/tmp`; no repo file modified except this memo. Tags: **MEASURED** (I ran it), **CODE_STATE** (static read), **NOT_OBSERVED**.

## Baseline (MEASURED prefix for every claim below)

```
rsync -a --exclude .venv --exclude .git <worktree>/ /tmp/w2f-repo/
cd /tmp/w2f-repo && PYTHONPATH=experiments:src:. .../python -m pytest tests/gate3 tests/vip_fvs -q
→ 1223 passed, 1 xfailed in 7.63s
```
Plan line 73's baseline and the single xfail (`tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py::test_bind_refuses_when_tool_identity_absent`) are confirmed.

---

## W2F-1 — BLOCKER — S1 cannot land GREEN inside its own write set; plan line 70 is false (MEASURED)

Plan line 70: *"There is **no committed byte-pin of `fixturegen` output**; the hardcoded 64-hex constants in the tree are Gate-0 signature/snapshot/legacy-bundle values, not fixture digests."*

MEASURED by applying exactly plan line 51 to `/tmp/w2f-repo/src/gate3/fixturegen.py:21` (`_tkhd` → `struct.pack(">IIII",0,0,track,0)+struct.pack(">I",d)+b"\0"*60`) and rerunning the suite: **`2 failed, 1221 passed, 1 xfailed`**.

- `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py::test_iso_bmff_timing_measurement_is_unchanged` — `assert measured == _FROZEN_PARSE`, sole diff `source_bytes_sha256: 31d15b1c… != f0911b54…`
- `…::test_temporal_binding_facts_are_unchanged` — same pin via `_FROZEN_BINDING["source_sha256"]`

The pins are `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:55` and `:70`, derived from `_REORDER_BYTES = build_mp4(media_timescale=1000, sample_deltas=(40,40,80,80), ctts_offsets=(0,80,-40,-40))` at `:34-39`. `grep -rn f0911b54` returns exactly those two lines — they **are** committed `fixturegen` byte digests. The line-71 stop guard covers rows asserting `track_ID`/`modification_time`/`duration`/`id`, ffprobe-derived ids, and pin groups R-01…R-04; these rows assert a **source-byte digest**, so they are outside it. S1 therefore hits the plan's own "A pin outside the documented rows changes" stop condition, and the pin file is **not** in S1's exclusive write set — S1 is unimplementable as scoped, GREEN or STOP. An executor who re-baselines `f0911b54…` is doing undeclared, unowned, unprotected test surgery.
Fix: add `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py` to S1's write set with a pre-authorized re-baseline of exactly `:55` and `:70` (or compute those pins from `_REORDER_BYTES` so they cannot rot), correct plan line 70, and add this row category to the line-71 stop guard.

## W2F-2 — BLOCKER — S3 step 1's canonical-JSON digest omits the producer's trailing newline; all genuine probe artifacts are refused (MEASURED)

Plan S3 step 1 (line 182): *"Read the probe artifact bytes; require `sha256(canonical_json(payload)) == probe_digest`"*.

CODE_STATE: the only producer, `src/vip_fvs/real_source_probe.py:198-199`, digests `(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()`. MEASURED on one sample payload: with the newline `9d0cc913…9c0dc1`, without `a94475c9…3a4567b` — different digests. As written S3 refuses 100 % of producer artifacts, so R-G1's "matching rows and digest" fixture can only pass if the test invents a canonical form the producer never emits (passes for the wrong reason), and S5's R-U2/R-U3 would exercise a path no real bundle can reach.
Fix: accept `{canonical, canonical + b"\n"}`, exactly as `src/vip_fvs/review_bundle.py:340-341` already does; add a RED row built from a `probe_real_source` artifact rather than a hand-written one.

## W2F-3 — BLOCKER — S3's `stream_count` is caller-asserted and gates the legacy branch before the container is counted (fail-open) (MEASURED + CODE_STATE)

`require_bound_stream_identity(*, …, stream_count)` (plan line 178) decides step 3 ("when `stream_count == 1` … no evidence required") **before** step 2/3 enumerate traks. A caller that passes `stream_count=1` on a two-trak container gets the legacy branch and never needs evidence — the old `stream_count > 1` guard's protection is bypassed by an argument, not by evidence. `src/gate3/container.py:199` already publishes `stream_count = len(traks)`, and S2 rule 3 enumerates traks anyway, so the gate can derive the count from `container_bytes` in the same call.
Worse, S5 cannot supply it: the payload key set is closed (`src/vip_fvs/review_bundle.py:101-104` `set(value) != required → ValueError`) and `source` has exactly 7 keys, so a `stream_count`/trak-count field is a schema change, forbidden by plan lines 18/231 and decision §4.4. S5's fallback ("otherwise pass the container-side count read from the resolved bytes") is therefore **mandatory, not optional**, and `payload["source"]["selected_stream_index"]` is a stream ordinal, not a count.
Fix: delete the parameter; compute `len(direct traks)` inside `gate3.stream_identity` from the same bytes, and let the legacy decision be evidence-derived, not caller-declared. State in S5 that the count comes from bytes only.

## W2F-4 — BLOCKER — S2 drops the `provenance` argument the decision record mandates, so the "strictly stronger, never weaker" replacement condition is not met (CODE_STATE)

Decision §4.5(3): *"the module cannot verify provenance internally, so it *requires* the caller to pass both the digest string and a `provenance` argument naming the artifact, records both in its evidence object, and each caller has a dedicated test that the rows came from the digest-verified artifact."* S2's contract (plan lines 95-108) has no `provenance` parameter and `StreamIdentityEvidence` has no provenance field; `probe_digest` is checked only for 64-hex lowercase shape (rule 2) and is never tied to `probe_streams` or to any artifact. On the S4 path the adapter has no artifact at all (`src/vip_fvs/refinement_adapter.py:194-224` reads the container from `request.source_locator` and nothing else), so rows + digest are both caller-asserted and mutually unconstrained: a caller can pass rows proving one mapping alongside an unrelated digest and get `PROVEN`. At base, `refinement_adapter.py:215-224` refused **every** `stream_count > 1` container unconditionally. So on the effective trust boundary the replacement is weaker for any caller that supplies its own rows, which directly contradicts decision §4.6's precondition ("may be deleted only in the same commit that installs a strictly stronger check").
Fix: `evaluate_stream_identity`/`require_stream_identity` take `probe_artifact_ref` (or the artifact bytes) and re-hash them inside, recording provenance in `StreamIdentityEvidence`; the adapter path passes `probe.canonical_probe_artifact_ref` (already available — see W2F-19). Otherwise the deletion of the heuristic is not authorized by §4.6.

## W2F-5 — MAJOR — R-G5 is impossible under S3's own step order (CODE_STATE)

Plan line 196: *"`stream_count == 1` with no evidence → returns legacy behaviour, no exception"*. Steps 1-2 (lines 182-183) read and hash the probe artifact before step 3, so a single-trak call with **no evidence** raises at step 1 and never reaches the legacy branch. R-G6 ("`stream_count == 2` with no evidence → refusal with the existing prefix") and R-G5 cannot both hold as written, and R-G5's stated purpose (`test_single_trak_explicit_selection_still_binds` stays meaningful) is instead satisfied by S4 item 4 not calling the gate at all for `stream_count == 1` — meaning the gate's own legacy branch is dead code. Fix: put the single-trak decision first (after the byte-derived count of W2F-3), or delete the branch from S3 and keep the exemption solely in S4's policy layer; either way R-G5 must be restated to match.

## W2F-6 — MAJOR — R-G2…R-G6 share one RED cause and are satisfied by a blanket refusal (MEASURED inference)

All six S3 rows show `FAIL (ImportError)` pre-implementation (plan table lines 190-196), one observation for six predicates. Post-skeleton, R-G2…R-G6 are `assert raises`-shaped; a stub `raise StreamIdentityUnproven(reason="x")` satisfies five of six, and only R-G1 discriminates. R-G2/R-G3 (probe tamper / non-canonical) and R-G4 (container mutated) also collapse to the same `BOUND-EVIDENCE-UNAVAILABLE` state, so any assertion weaker than the exact reason cannot tell them apart — the same defect S2 line 157 forbids for R-01…R-19 and line 23 bans (`bare pytest.raises`). Fix: land the skeleton module in a separate RED commit; each of R-G2…R-G5 asserts the exact refusal reason + the artifact named; add one row that a *refusing stub* fails (e.g. R-G1's PROVEN).

## W2F-7 — MAJOR — R-B2 is not RED; it passes at base for the wrong reason (MEASURED)

Plan R-B2: *"two-trak one position swapped → refuses, message starts with `stream identity is unproven:`"*. At base, `src/vip_fvs/refinement_adapter.py:215-224` already raises exactly `RefinementRefusal("stream identity is unproven: a container trak ordinal is not an FFprobe stream index")` for **every** two-trak container — that is what makes the five existing tests in `tests/gate3/test_stream_namespace_safety.py:116-130` green (they assert only the prefix). So R-B2 is GREEN before S4 and proves nothing. Fix: assert the appended new diagnostic (e.g. `POSITIONAL-MISMATCH`) is present and that the old "trak ordinal is not an FFprobe stream index" sentence is gone.

## W2F-8 — MAJOR — R-B4's premise is false and R-B3 is a non-evidence PASS/PASS row (CODE_STATE)

R-B4 (plan line 229): *"duplicate track_ID fixture → refuses, FAIL ('binds today because count>1 refuses for the wrong reason — assert the new diagnostic appears')"* — nothing "binds today"; the base guard refuses. The row is RED only on the diagnostic token, and its stated premise will steer the implementer to write a row that asserts the *opposite* of base behaviour. R-B3 is declared "PASS before and after" — a regression row, not RED, and should not sit in the RED table. Fix: rewrite R-B4 as "TRACK-ID-DUPLICATE appears (base emits the generic ordinal sentence)" and move R-B3 to a labelled regression section.

## W2F-9 — MAJOR — S2's rule order contradicts the decision record's declared evaluation order (CODE_STATE)

Decision §3: *"The refusal classes are, in evaluation order: … `TRACK-ID-UNUSABLE`, `TRACK-ID-DUPLICATE`, `PROBE-ID-UNUSABLE`, `COUNT-MISMATCH`, `POSITIONAL-MISMATCH`, …"*; the same section's numbered rule list puts cardinality at (2) — before the tkhd rules. Plan S2 orders: id-validity (5), count (6), probe-id (7), positional (8). For a 2-trak container with one probe row whose id is malformed, the decision record's class order yields `PROBE-ID-UNUSABLE` and the plan yields `COUNT-MISMATCH`. Both documents call their order exact, so the same fixture may be asserted either way and the implementer's choice is unauditable. Fix: choose one order, restate it identically in both documents, and add a collision RED row (2 traks, 1 malformed probe row) that pins the winner.

## W2F-10 — MAJOR — The `size == 0` refusal (§1 C-5) is unobservable through `_boxes` and has no RED row (MEASURED)

`/tmp/t1.py`: built a canonical 2-trak fixture, located the tkhd (`box_start 152`, payload `160`, `len 92`), zeroed its 4-byte `size` at `box_start`, re-enumerated the trak's children → `[(b'tkhd', 8, 314, 314)]`. `_boxes` (`src/gate3/container.py:60-74`) treats `size == 0` as "extends to end", so the box still reports a canonical 8-byte header (`a-p == 8`) and merely swallows `mdia`; it is indistinguishable from a legal header by shape. Detecting it requires reading the raw 32-bit size at `box_start` or asserting the tkhd does not extend to the trak end — neither is stated in plan rule 4, and no R-row covers it. Fix: state the detection ("tkhd `box_end` must not equal the trak's end; size == 0 ⇒ `TKHD-HEADER-UNSUPPORTED`") and add the RED row, or drop C-5 from this slice.

## W2F-11 — MAJOR — "`container._boxes` only / no local box walker" cannot implement S2's own rules 3 and 9 (CODE_STATE)

Rule 9 needs `handler(traks[k]) == b"vide"`, i.e. `_find_path` + `_parse_hdlr`; rule 3 (fragmented / non-`moov`-resident `stts`) needs `_find_path`/`_trak_timing`; the size-0 detector needs the raw size. Plan lines 126-130 permit `_boxes` only and plan line 130's static grep bans `+ 20`/`+20` anywhere in the module (see W2F-17). Fix: "reuse `container`'s existing private helpers (`_boxes`, `_find_path`, `_parse_hdlr`, `_trak_timing`); add no new box walker and no raw offsets".

## W2F-12 — MAJOR — R-17's bool/float cases are not derivable from rule 9 and would crash or silently pass (CODE_STATE)

Rule 9 is `0 <= selected_stream_index < len(traks)`. With `probe_streams` a list, `probe_streams[1.0]` raises `TypeError: list indices must be integers` (an uncaught crash, violating "all refusals are `REFUSED`"), while `True` satisfies `0 <= True < 2` **and** indexes element 1, so a bool selector silently binds stream 1. Nothing in rule 9 requires exact-int typing. Fix: add an explicit exact-int rule (precedent: `container.py`'s `_exact_int`) as its own numbered rule, and make R-17 assert `SELECTION-AMBIGUOUS` for `-1`, `len`, `True`, `1.0`, `"1"`, `None`.

## W2F-13 — MAJOR — Two S2 rules have no RED row, and `build_timingless_trak_mp4` has no consumer (MEASURED)

Rule 3 (`CONTAINER-UNSUPPORTED`, fragmented) is not exercised by any of R-01…R-20: the module could omit it entirely and pass all 20 rows. `/tmp/t2.py` shows a timingless-trak fixture does **not** make container count diverge from probe rows: 2 traks (vide with `stts`, soun without) → `parse_iso_bmff_timing` reports `stream_count=2, stream_index=0` and refuses `k=1` with `ValueError: selected stream 1 has no timing-bearing trak in these bytes`; `_boxes` also counts 2. R-13 is pure probe-list length manipulation and needs no fixture. So `build_timingless_trak_mp4` (plan line 53 item 5) is dead fixture code. Fix: add a RED row for rule 3 (moof/mdat-resident `stts` shape) and either delete `build_timingless_trak_mp4` or give it a named consumer.

## W2F-14 — MAJOR — S4 item 1 modifies the wrong function; the guard's host signature change is undeclared (CODE_STATE)

Plan line 213 adds `probe_streams`/`probe_digest` to `refine_retrieval_candidate` (`src/vip_fvs/refinement_adapter.py:281-330`), but the guard being replaced lives in `refine_requested_candidate` (`:215-224`), which the wrapper calls at `:327`. The kwargs must be plumbed through both, so `refine_requested_candidate`'s public signature changes too (it currently has one in-repo caller, so blast radius is small but real and the plan's "historical positional signature unchanged" claim then needs a stated exception). Fix: name both signatures in S4 item 1 and add the `refine_requested_candidate` RED-row assertion (kwargs forwarded unchanged).

## W2F-15 — MAJOR — S5's `stream_count` sourcing is not implementable as worded (CODE_STATE)

Plan line 244 passes *"`payload["source"]["selected_stream_index"]`-derived `stream_count` only if available without a shape change — otherwise pass the container-side count read from the resolved bytes"*. `source.selected_stream_index` is an ordinal, not a count, and the payload key set is closed (`review_bundle.py:101-104`), so the "otherwise" branch is the **only** legal one — see W2F-3. Fix: state unconditionally "the count is derived from the byte-authority-resolved container bytes; no payload field is read or added".

---

## MINOR

- **W2F-16** (CODE_STATE) — Rule 7 (`index == position`) makes rule 9's `probe_streams[k]["index"] == k` tautological once rule 7 passed; rule 9's second and third clauses are the only non-redundant ones. Delete the clause or make rule 9's check about `int(probe_streams[k]["id"],16)` vs the *selected* trak id (already rule 8).
- **W2F-17** (CODE_STATE) — R-20's static grep for `+ 20`/`+20` and for `vip_fvs` will fire on a lawful module docstring that documents the ban/constraint (e.g. "never use box_start + 20", "must not import vip_fvs") — a self-fulfilling predicate. Fix: grep with a word-boundary/assignment context (`= *\w+ *\+ *20`, `^\s*(from|import) +vip_fvs`) or strip docstrings/comments before scanning.
- **W2F-18** (CODE_STATE) — S1 introduces two spellings for the same fact: `_tkhd(track, d)` positional (item 1) and `_trak_bytes(…, track=, track_id=)` (item 2) with no stated precedence. Pick one name and delete the other, or state `track_id` overrides `track`.
- **W2F-19** (CODE_STATE, positive) — S4 can do better than the plan describes: `src/vip_fvs/real_source_service.py:609-610` **already** persists `source_probe_artifact_ref`/`source_probe_digest` into the refinement record (outside the projection, so unprotected), and `RealSourceProbeBinding` exposes `ffprobe_json=dict(payload)` (`src/vip_fvs/real_source_probe.py:220`) plus `canonical_probe_artifact_ref` (`:224`). Passing the **artifact path** to the gate (W2F-4) is both available and strictly stronger than passing loose rows.
- **W2F-20** (MEASURED, positive) — genuinely RED and worth keeping: R-F1/R-F2/R-F3/R-F4 (base `_tkhd` really writes `modification_time=track`, `track_ID=0`, `reserved=declared`, `duration=0`; after the fix `track_ID=1`, `duration=50`/`120`, `modification_time=0`, box length still 92 — plan line 48's diagnosis and line 51's byte layout are correct); R-B1 (a two-trak audio-then-video fixture cannot bind at base — `refinement_adapter.py:215-224` refuses); R-U1 (**a swapped-position bundle validates at base** — `/tmp/ru2.py` produced a `binding_eligible` refinement via `gate3.refinement.refine(...)`, wrote a forged probe artifact with row 0 audio `0x1`, row 1 video `0x2` and matching sha256, and `ReviewBundle.create` succeeded, `465f60abec53eaa9…`; the adapter cannot produce that artifact, so the test must call `gate3.refinement.refine` directly, and `attempt_id` must be `attempt-refinement-1`). Write sets S1-S5 are pairwise disjoint and no import cycle exists (`gate3.stream_identity` ← both `vip_fvs` modules; `stream_identity_gate` imports `gate3` + stdlib only) — but S4 depends on S2+S3, not on S3 alone as the slice map says.

## Scope of this review

MEASURED: baseline suite, the S1 patch's blast radius, the `_tkhd` layout before/after, `size == 0` through `_boxes`, the timingless-trak shape, the producer probe digest with/without newline, R-U1 reachability, and the two digest-pin lines. CODE_STATE: rule/step ordering, the closed payload key set, `_byte_authority_covers`, the adapter guard, `real_source_service` plumbing, `classify` of "strictly stronger". NOT_OBSERVED: any ffprobe/ffmpeg execution, real media, a landed S2/S3 module (none exists), and R-F5/R-01…R-19/R-G1 actual RED transcripts (no implementation exists to run them against — that is the point of W2F-1..W2F-13).

## Verdict: DO_NOT_SHIP

Three of the plan's load-bearing commitments are false or unimplementable as written: S1 cannot go GREEN inside its exclusive write set (W2F-1), S3's digest step refuses every genuine producer artifact (W2F-2), and the guard replacement is not "strictly stronger" because the probe evidence is caller-asserted rather than artifact-bound (W2F-4) — with the `stream_count` bypass (W2F-3) making the legacy branch callable on a multi-trak container. Fix W2F-1..W2F-4 and renumber/repair R-G5, R-B2, R-B4, R-17 and the rule-3/C-5 coverage gaps, then re-review; the rest of the design (R-F*, R-B1, R-U1, disjoint write sets) is sound.
