# Lane R8 — schema-conformance (RED verification)

**Lane id:** `R8-schema-conformance`
**Branch:** `gen2/R8-schema-conformance`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R8-schema-conformance`
**Base SHA (exact):** `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
**Head SHA:** `071104cf73a7db254a0704be9009ef79539d0aeb` (evidence commit — the commit that
first carries the test module and this memo; the lane branch head is the SHA-stamp commit
directly on top of it, whose SHA is recorded in the lane handoff and by
`git rev-parse gen2/R8-schema-conformance`).
**Role:** RED verification lane (MAJOR-B: type-aware stream/index authority at the schema/producer seam)
**Write mode:** exactly two new files — one test module, this memo. No production, schema, script or existing-test file was modified.

---

## 1. Verdict for R8-A

**R8-A: `REPRODUCED` — and generalized beyond the reported sites.**

The adjudicated claim (`ROOT_ADJUDICATION.md` §4 MAJOR-2) is confirmed:

> `refinement.py:83-85,146-147` use `!=` with no int/bool guard, so `stream_index=true` and
> `stream_index=1.0` bind where the schemas require an integer.

Both named sites reproduced by execution. In addition:

* the sub-claim **"Type confusion only; no cross-stream authorization" is CONFIRMED by
  execution, not assumed** (§3 below — a bool/float only ever passes when it coincides
  numerically with the *measured* stream, and is refused for every other stream);
* the defect is **load-bearing as an authority-surface divergence**: `is_binding_eligible`
  grants binding authority to records the normative `refinement.json` schema rejects;
* the same unguarded pattern appears at **11 further sites inside `refinement.py`**, at
  **1 site inside `container.py`'s own "normative pattern" function**, and at **4 adjacent
  FR-06/FR-14 verifier/QC/receipt stream-identity seams**;
* `refine()` raises an uncaught `TypeError` (not a fail-closed refusal) for a float
  `source_frame` ordinal;
* one source interval spelled `(0, 50)` and `(0.0, 50)` mints two distinct binding-eligible
  `refinement_id`s, i.e. one source interval acquires two FR-11 cross-link identities.

`schema_subset.py` is **not** the unsound side for `"type": "integer"` (§5) — it is already
type-aware. The unsound side is the producer.

---

## 2. What a bool/float actually reaches (exact comparison sites)

### 2.1 The two reported sites

| Site | Code at base | Observed |
| --- | --- | --- |
| `refinement.py:83-85` | `if facts["stream_index"]!=stream_index: return None,{"blocked":...}` | Reached from `recompute_tail` (`refinement.py:120-131`), which **has no stream-index guard at all** — unlike `refine`, which guards at `refinement.py:287`. |
| `refinement.py:147` | `if entry.get("measured_stream_index")!=record.get("stream_index"):return False` | Both operands are record-supplied; `True`/`1.0` satisfy the comparison against measured stream `1`, `False`/`0.0` against measured stream `0`. |

### 2.2 Is it merely a shape check, or load-bearing authority?

**Load-bearing.** Three independent consequences were observed:

1. **Authority/schema divergence.** `refine(table, (0.0, 50), …)` returns a record with
   `start_ticks = 0.0` for which `is_structurally_eligible` **and** `is_binding_eligible`
   both return `True`, while `schemas/gate3/refinement.json:15` (`"start_ticks":
   {"type":"integer"}`) rejects it:
   `["$.start_ticks: expected ['integer'], got float"]`.
   Binding authority is therefore granted to a record the frozen normative schema refuses.
   `plan.py:51` consumes exactly this predicate to pin refinements into the immutable plan
   chain, and `plan.py:81` hashes the pinned records — so the divergence propagates.
2. **Identity instability.** `refine(…, (0, 50))` → `ref_abd0a06578c338cf`;
   `refine(…, (0.0, 50))` → `ref_cb3414849f26787f`; both binding-eligible. The same source
   interval acquires two FR-11 identities because `start`/`end` enter the digest at
   `refinement.py:317,334` unnormalised.
3. **Non-fail-closed crash.** `refine(…, (0.0, 4), time_domain="source_frame", …)` raises
   `TypeError: slice indices must be integers or None or have an __index__ method` from
   `refinement.py:300`, rather than a deterministic named refusal.

**What it does NOT do:** it does not select a different stream. See §3.

---

## 3. "No cross-stream authorization" — demonstrated, not assumed

Synthetic byte authorities used: a stream-0 container (single video `trak`) and a stream-1
container (`audio_then_video`: an audio `trak` precedes the sole video `trak`).
`recompute_tail` was driven with every coercible spelling:

```text
recompute_tail stream_index=         1 -> admitted= True   (honest integer)
recompute_tail stream_index=      True -> admitted= True   (bool)
recompute_tail stream_index=       1.0 -> admitted= True   (float)
recompute_tail stream_index=         0 -> admitted=False   STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES
recompute_tail stream_index=     False -> admitted=False   STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES
recompute_tail stream_index=         2 -> admitted=False   STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES
recompute_tail stream_index= 1.0000001 -> admitted=False   STREAM_INDEX_DOES_NOT_MATCH_NAMED_BYTES
```

`True` is admitted *only* against measured stream `1`, `False` only against measured stream
`0`, `0.0` only against `0`, `1.0` only against `1`; `1.0000001` and `"1"` are refused
against every stream. The admitted value always coincides numerically with the stream the
named bytes were actually measured on, so **the comparison cannot select or authorize a
different stream**. This is why it is a type-confusion/authority-surface defect rather than a
cross-stream authorization defect — and it is now pinned permanently by
`TestCoercionNeverAuthorizesADifferentStream` (6 tests, all green on the unfixed base).

---

## 4. Generalized table — every tested integer-identity site

Legend: **Y** = admitted at base; **n/a** = slot is not caller-controlled; **G** = guarded
(explicit `isinstance(x,int) and not isinstance(x,bool)`); **reach** = bool admission only
reachable when the measured integer is literally `0`/`1`.

### 4.1 `src/gate3/refinement.py` (producer / binding predicate)

| # | Field / site | file:line | bool admitted | float admitted | Load-bearing? | Required behaviour |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `stream_index` arg → `_resolve_byte_authority` (via `recompute_tail`) | `refinement.py:83-85` | **Y** (`True` vs stream 1) | **Y** (`1.0`) | **Y** — returns tail authority; `recompute_tail` has no guard (contrast `refine` at `:287`) | Named refusal for any non-exact-int, mirroring `refine():287` and `container.py:93-94` |
| 2 | `entry["measured_stream_index"]` vs `record["stream_index"]` | `refinement.py:147` | **Y** reach 0/1 | **Y** | **Y** — grants `is_binding_eligible`; also yields schema-invalid records | Exact-int identity (`int` and not `bool`) on both operands |
| 3 | `entry["nb_frames"]` vs `len(enumerated)` | `refinement.py:152` | **Y** (`True`==1) | **Y** (`1.0`) | **Y** — binding-eligible grant; the binding entry has **no schema** (`validation_results` is bare `{"type":"array"}`) | Exact-int frame count |
| 4 | `record["start_ticks"] not in enumerated` | `refinement.py:154` | **Y** (`False`==0) | **Y** (`0.0`) | **Y** — grants binding; emits `refinement.json:15`-invalid record | Exact-int tick |
| 5 | `record["end_ticks"] not in enumerated` | `refinement.py:155` | **Y** (`True`==1) | **Y** (`50.0`) | **Y** — same | Exact-int tick |
| 6 | `facts["stream_index"]` vs `record["stream_index"]` | `refinement.py:250-251` | **Y** reach 0/1 | **Y** | **Y** — the authoritative predicate | Exact-int stream identity |
| 7 | `entry["measured_stream_index"]` vs `stream` | `refinement.py:252` | **Y** reach 0/1 | **Y** | **Y** | Exact-int stream identity |
| 8 | `entry["media_timescale"]` vs measured timescale | `refinement.py:256` | **Y** only when timescale==1 | **Y** (`25.0`) | **Y** (admission); schema is silent because the entry is unconstrained | Exact-int timescale |
| 9 | `record["time_base"]["den"]` vs measured timescale | `refinement.py:258` | **Y** only when timescale==1 | **Y** | **Y** — grants binding to a `refinement.json:19`-invalid record | Exact-int denominator |
| 10 | `entry["dts_ticks"]` vs measured DTS | `refinement.py:260` | **Y** (`False`==0) | **Y** (`0.0,…`) | **Y** (FR-02/T8 evidence path) | Exact-int decode ticks |
| 11 | `facts["duration_ts"]` vs `record["end_ticks"]` (tail) | `refinement.py:265` | n/a for realistic durations | **Y** (`40.0`) | **Y** — tail end authority | Exact-int tail end |
| 12 | `table.time_base.den` vs measured timescale | `refinement.py:95-97` | **Y** only when timescale==1 | **Y** | **Y** — input-table admission gate | Exact-int denominator |
| 13 | `refine()` `requested` start/end (`source_pts`) | `refinement.py:285,302-304` (membership via `pts.py:14`) | **Y** (`False`/`True`) | **Y** (`0.0`,`50.0`) | **Y** — emits schema-invalid binding-eligible record (§2.2.1) | Reject non-exact-int coordinates, or normalise before authority is granted |
| 14 | `refine()` `requested` start/end (`source_frame` ordinal slice) | `refinement.py:296-300` | **Y** silently (`bool.__index__`) | **raises `TypeError`** | **Y** — bool admitted to authority; float is a crash, not a refusal | Exact-int ordinal + deterministic refusal for float (FR-02/FR-05 discipline) |
| 15 | `refinement_id` derivation inputs `start`/`end` | `refinement.py:317,334` | — | **Y** — identity instability | **Y** — FR-11 cross-link identity; hashed into the plan at `plan.py:81` | One source interval ⇒ one identity |
| 16 | `attempt_id`, `source_revision_id` | `refinement.py:317,334,360` | n/a | n/a | n/a | String identity, not an integer-identity comparison; no equality gate exists (see §8 NOT_OBSERVED) |
| 17 | `has_b_frames` | `refinement.py:338-339`, `ordinal.py:16` | n/a | n/a | n/a | Derived from measured bytes via `int(facts.get("has_b_frames") or 0)`; never a caller admission slot |

### 4.2 `src/gate3/container.py` (the in-repo **normative pattern**, verified)

| # | Field / site | file:line | bool admitted | float admitted | Load-bearing? | Required behaviour |
| --- | --- | --- | --- | --- | --- | --- |
| 18 | `selected_stream_index` → `_select_stream` | `container.py:93-94` | **G** (refused, `ValueError`) | **G** (refused) | no | already correct — **use as the normative refusal shape** |
| 19 | artifact `media_timescale` | `container.py:157` | **G** | **G** | no | already correct |
| 20 | artifact `pts_ticks` items | `container.py:160` | **G** | **G** | no | already correct |
| 21 | artifact `stream_index` | `container.py:164` | **G** | **G** | no | already correct |
| 22 | artifact `stream_count` | `container.py:166` | **G** | **G** | no | already correct |
| 23 | artifact `duration_ts` | `container.py:168` | **G** | **G** | no | already correct |
| 24 | artifact `tail_duration_ticks` | `container.py:177` | **G** | **G** | no | already correct |
| 25 | **artifact `nb_frames`** | `container.py:162` | **Y** on a 1-frame artifact (`True`==1) | **Y** (any frame count) | admission **Y**; returned `facts["nb_frames"]` is normalised to `len(pts)` at `:181`, so the coerced value does not escape | **The one gap in the named normative pattern.** Must be `isinstance(x,int) and not isinstance(x,bool)`, matching `:157,160,164,166,168,177` |
| 26 | `has_b_frames` | not a `MEASUREMENT_ARTIFACT_FIELDS` member (`container.py:16-17`) | n/a | n/a | no artifact admission channel exists | see §8 NOT_OBSERVED |
| 27 | `dts_ticks` | not a `MEASUREMENT_ARTIFACT_FIELDS` member | n/a | n/a | no artifact admission channel exists | see §8 NOT_OBSERVED |
| 28 | `media_timescale` / `duration_ts` / `nb_frames` returned from bytes | `container.py:116,133-137` | n/a | n/a | n/a | `struct.unpack` yields exact `int`; not caller-controlled |

### 4.3 `frame_ordinal_basis` and the ordinal/table seams

| # | Field / site | file:line | bool admitted | float admitted | Load-bearing? | Required behaviour |
| --- | --- | --- | --- | --- | --- | --- |
| 29 | `FrameOrdinalBasis.ordinal_to_tick` | `ordinal.py:9` | **G** | **G** | no | already correct |
| 30 | `FrameOrdinalBasis.is_retained_ordinal` | `ordinal.py:14` | **G** | **G** | no | already correct |
| 31 | `frame_ordinal_basis` emitted object | `refinement.py:369`, `ordinal.py:15` | n/a | n/a | n/a | Carries only `ordering`/`dedupe_policy` string constants — no integer ordinal field exists to coerce |
| 32 | `PtsTable.ticks` | `pts.py:12` | **G** | **G** | no | already correct |
| 33 | `PtsTable.ordinal_of(occurrence=…)` | `pts.py:40` | **G** | **G** | no | already correct |
| 34 | `source_frame` ordinals as `refine()` coordinates | `refinement.py:296-300` | **Y** | `TypeError` | **Y** | see row 14 |

### 4.4 Additional sites found by generalization (adjacent FR-06 / FR-14 / FR-07 seams)

The same unguarded `==`/`!=` stream-identity comparison is repeated downstream, where it gates
evidence consumption and claimability.

| # | Field / site | file:line | bool admitted | float admitted | Load-bearing? | Required behaviour |
| --- | --- | --- | --- | --- | --- | --- |
| 35 | `_stream_binding_ok`: `o["measured_stream_index"] != r["stream_index"]` | `evidence.py:52` | **Y** | **Y** | **Y** — composed into `may_consume_for_pass`, i.e. it can license a technical **PASS** | Exact-int stream identity (regression added) |
| 36 | technical QC: `observation["measured_stream_index"] != named_stream` and `record["stream_index"] != named_stream` | `qc.py:31-32` | **Y** (code read) | **Y** (code read) | **Y** — gates technical-QC support | Exact-int stream identity |
| 37 | `_re_derive`: `stream_ok = refinement["stream_index"] == m["stream_index"]` | `verify.py:34` | **Y** (code read) | **Y** (code read) | **Y** — populates `stream_identity_matches` | Exact-int stream identity |
| 38 | `observation_identity_errors`: `o["claimed_stream_index"] != o["measured_stream_index"]` | `verify.py:75` | **Y** (code read) | **Y** (code read) | **Y** | Exact-int stream identity |
| 39 | receipt attestation: `claimed != observed_stream` and `o["measured_stream_index"] != stream_index` | `receipt.py:64,71` | **Y** (code read) | **Y** (code read) | **Y** — receipt claimability | Exact-int stream identity |

`evidence.py:52` is pinned by a permanent regression
(`TestVerifierStreamIdentitySeamIsTypeAware`); rows 36–39 are recorded by code read plus the
same arithmetic demonstration and are flagged for the remediation writer.

### 4.5 `src/gate3/schema_subset.py` (validator side)

| # | Keyword | file:line | Behaviour at base | Hole? |
| --- | --- | --- | --- | --- |
| 40 | `"type":"integer"` | `schema_subset.py:12` | `isinstance(v,int) and not isinstance(v,bool)` — **rejects `True` and `1.0`** | **No hole.** Already type-aware |
| 41 | `"type":"number"` | `schema_subset.py:13` | `isinstance(v,(int,float)) and not isinstance(v,bool)` | No hole |
| 42 | `"minimum"` | `schema_subset.py:35` | Guarded by `isinstance(inst,int) and not isinstance(inst,bool)` | No hole |
| 43 | `"const"` | `schema_subset.py:17-24` (`_const_match`) | Type-aware (FX-7 repair); numbers still compare mathematically so `1`==`1.0` | No hole |
| 44 | **`"enum"`** | `schema_subset.py:33` | `inst not in schema["enum"]` — plain Python membership: `enum:[1]` **admits `True` and `1.0`**; `enum:[0,1]` **admits `False`** | **Latent hole**, but **not reachable** today: every frozen `enum` under `schemas/gate3/**` is string-only (enumerated programmatically; zero numeric/bool enum members found) |

---

## 5. `schema_subset.py` integer/bool behaviour — execution evidence

Command:

```bash
PYTHONPATH=src python3 - <<'EOF'
from gate3.schema_subset import validate
for label, schema, value in [
  ('type integer, value True',  {"type":"integer"}, True),
  ('type integer, value 1.0',   {"type":"integer"}, 1.0),
  ('type integer, value 1',     {"type":"integer"}, 1),
  ('type number,  value True',  {"type":"number"},  True),
  ('minimum 1,     value True', {"type":"integer","minimum":1}, True),
  ('const true,    value 1',    {"const":True}, 1),
  ('const 1,       value True', {"const":1}, True),
  ('enum [1],      value True', {"enum":[1]}, True),
  ('enum [1],      value 1.0',  {"enum":[1]}, 1.0),
  ('enum [0,1],    value False',{"enum":[0,1]}, False),
]:
    print(f"  {label:28} -> errors={validate(value, schema)}")
EOF
```

Verbatim observed output:

```text
  type integer, value True     -> errors=["$: expected ['integer'], got bool"]
  type integer, value 1.0      -> errors=["$: expected ['integer'], got float"]
  type integer, value 1        -> errors=[]
  type number,  value True     -> errors=["$: expected ['number'], got bool"]
  minimum 1,     value True    -> errors=["$: expected ['integer'], got bool"]
  const true,    value 1       -> errors=['$: expected const True, got 1']
  const 1,       value True    -> errors=['$: expected const 1, got True']
  enum [1],      value True    -> errors=[]
  enum [1],      value 1.0     -> errors=[]
  enum [0,1],    value False   -> errors=[]
```

**Conclusion:** the schema-conformance claim that a `{"type":"integer"}` record validates is
**sound** — `schema_subset.py:12` already excludes `bool` and `float` from `integer`. Therefore
the unsoundness is *not* on the validator side for the R8-A slots; rather, the producer
(`refinement.py`) declares records binding-authoritative that the validator correctly rejects.
The only validator-side residual is `enum` at `schema_subset.py:33`, which is **latent
(unreachable)** because no frozen enum is numeric or boolean.

---

## 6. Producer-side vs validator-side vs both — determination and write scope

**Determination: PRODUCER-SIDE ONLY** for closing the reachable R8-A defect. The validator is
already type-aware for `"type":"integer"` (`schema_subset.py:12`), for `minimum`
(`:35`) and for `const` (`:17-24`). The repair must make the producer's integer-identity
comparisons type-aware at the sites in §4.1, §4.2 row 25 and, for consistency, §4.4.

**`schema_subset.py` write scope:** it **is** inside the authorized write scope in principle.
Only the stated *reason* matters here, and no change to it is required to close R8-A:

* `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §2 "Explicitly authorized
  writes" lists `src/gate3/**` and `schemas/gate3/**`, so `src/gate3/schema_subset.py` is
  inside the authorized area.
* `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 **FR-10** names the affected paths
  explicitly: "`schemas/gate3/*.json`, `schema_subset.py`, schema/contract tests".
* `src/gate3/AGENTS.md` requires the task's exact writable ownership to be obeyed and
  forbids widening scope. This lane is RED-only; it modified nothing but its own two files.

The `enum` residual at `schema_subset.py:33` is **not reachable with the frozen schemas**, so
"patching only one side of a producer/schema seam" is not what closes R8-A. The seam is
disjoint: the producer grants authority the schema denies. A `enum` hardening is an optional,
separately-authorizable defence-in-depth change, not part of the minimal GREEN.

---

## 7. Commands and RED evidence

Environment: worktree root, `PYTHONPATH=src`.

### 7.1 The lane module (RED)

```bash
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r8_stream_index_type_authority -v
```

Verbatim tally at the end of the run:

```text
----------------------------------------------------------------------
Ran 43 tests in 0.015s

FAILED (failures=31)
```

31 RED failures, 12 green controls (6 cross-stream negative controls, 5 honest-integer
positive controls, 1 verifier-seam honest control; 43 − 31 = 12).

Representative verbatim failure texts (intended authority-derived reason in each case):

```text
FAIL: test_recompute_tail_refuses_boolean_true_on_stream_one
AssertionError: True is not false : recompute_tail admitted stream_index=True (bool) on the
stream 1 authority path; an exact integer stream identity is required and bool/float-shaped
values are not admissible

FAIL: test_recompute_tail_refuses_float_one_on_stream_one
AssertionError: True is not false : recompute_tail admitted stream_index=1.0 (float) on the
stream 1 authority path; an exact integer stream identity is required and bool/float-shaped
values are not admissible

FAIL: test_binding_predicate_refuses_boolean_false_on_stream_zero
AssertionError: True is not false : stream 0: is_binding_eligible admitted
stream_index=False (bool); refinement.json:11 requires an exact integer

FAIL: test_float_start_ticks_is_not_admitted_as_authority
AssertionError: ["$.start_ticks: expected ['integer'], got float"] is not false : float start
requested=(0.0, 50): the producer granted binding authority to a record the normative
refinement schema rejects: ["$.start_ticks: expected ['integer'], got float"]

FAIL: test_no_binding_eligible_producer_record_is_schema_invalid
AssertionError: Lists differ: ['float start requested=(0.0, 50): ["$.sta[306 chars]l"]'] != []
First list contains 4 additional elements.

FAIL: test_float_ordinal_refuses_deterministically_and_never_raises_typeerror
AssertionError: Lists differ: ['requested=(0.0, 4): refine() raised Type[331 chars]hod'] != []
First extra element 0:
'requested=(0.0, 4): refine() raised TypeError instead of a deterministic fail-closed refusal
 (FR-02/FR-05 discipline): slice indices must be integers or None or have an __index__ method'

FAIL: test_one_source_interval_does_not_mint_two_binding_identities
AssertionError: True is not false : the same source interval (0, 50) minted two
binding-eligible identities: 'ref_abd0a06578c338cf' (int) and 'ref_cb3414849f26787f' (float)

FAIL: test_float_time_base_den_is_not_binding_eligible
AssertionError: True is not false : is_binding_eligible admitted a float time_base.den
(refinement.py:258); refinement.json:19 requires an exact integer

FAIL: test_boolean_binding_entry_nb_frames_is_not_binding_eligible
AssertionError: True is not false : is_binding_eligible admitted nb_frames=True for a
1-frame enumeration (refinement.py:152); a frame count is an exact integer

FAIL: test_float_binding_entry_dts_ticks_is_not_binding_eligible
AssertionError: True is not false : is_binding_eligible admitted float dts_ticks
(refinement.py:260); decode timestamps are exact integers

FAIL: test_float_facts_duration_ts_versus_tail_end_is_not_admitted
AssertionError: True is not false : is_binding_eligible admitted a float tail end_ticks
(refinement.py:265); a tail end is an exact integer tick

FAIL: test_verified_measurement_artifact_refuses_float_nb_frames
AssertionError: {... 'nb_frames': 1, ...} is not None : verified_measurement_artifact admitted
nb_frames=1.0 (float); every integer identity field of a persisted measurement artifact must be
an exact integer, matching container.py:157,160,164,166,168,177

FAIL: test_evidence_stream_binding_refuses_a_float_stream_index
AssertionError: True is not false : evidence._stream_binding_ok (evidence.py:52) admitted a
float stream identity, so may_consume_for_pass could consume a record whose stream identity is
not an exact integer
```

Green controls on the unfixed base (must stay green after the repair):

```text
ok  TestHonestIntegerStreamIdentityStillBinds.test_stream_zero_record_is_binding_eligible_and_schema_valid
ok  TestHonestIntegerStreamIdentityStillBinds.test_stream_one_record_is_binding_eligible_and_schema_valid
ok  TestHonestIntegerStreamIdentityStillBinds.test_recompute_tail_admits_every_honest_integer_stream_index
ok  TestHonestIntegerStreamIdentityStillBinds.test_verified_measurement_artifact_admits_an_honest_integer_artifact
ok  TestHonestIntegerStreamIdentityStillBinds.test_honest_source_frame_ordinals_are_admitted
ok  TestCoercionNeverAuthorizesADifferentStream.test_boolean_true_is_refused_against_measured_stream_zero
ok  TestCoercionNeverAuthorizesADifferentStream.test_float_one_is_refused_against_measured_stream_zero
ok  TestCoercionNeverAuthorizesADifferentStream.test_boolean_false_is_refused_against_measured_stream_one
ok  TestCoercionNeverAuthorizesADifferentStream.test_float_zero_is_refused_against_measured_stream_one
ok  TestCoercionNeverAuthorizesADifferentStream.test_inexact_float_is_refused_against_any_stream
ok  TestCoercionNeverAuthorizesADifferentStream.test_string_stream_selector_is_refused
ok  TestVerifierStreamIdentitySeamIsTypeAware.test_evidence_stream_binding_admits_an_honest_integer_stream_index
```

### 7.2 No collateral damage to the frozen surface

```bash
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -p "test_*.py"
```

```text
Ran 529 tests in 2.581s

FAILED (failures=31, skipped=1)
```

All 31 failures are attributable to the new module (verified by grouping the `FAIL:` lines by
class); the other 486 tests remain green (1 pre-existing skip). The base is therefore
**green + this lane's 31 RED regressions**.

---

## 8. Files created

| Path | Purpose |
| --- | --- |
| `tests/gate3/test_gen2_r8_stream_index_type_authority.py` | Permanent authority-derived RED regressions (43 tests) + positive and cross-stream controls |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R8-schema-conformance.md` | This memo |

No other file was created, modified or deleted. Test fixture inputs are synthetic in-repo
containers built by `gate3.fixturegen` (`cfr_4s_shape`, `audio_then_video`, and
`build_mp4(media_timescale=…, sample_deltas=…)`), written to a temporary directory and
removed on teardown. No network, provider, model, protected/archive or real media was used.

---

## 9. PROPOSED GREEN DIRECTION (not performed)

**Minimal type-aware change — producer side only.** Introduce one predicate in
`src/gate3/refinement.py` and apply it at the identity comparisons of §4.1, §4.2 row 25 and
§4.4, following the in-repo normative pattern already used at
`src/gate3/container.py:157,160,164,166,168,177` and `src/gate3/container.py:93-94`:

```python
def _is_exact_int(value) -> bool:
    """An exact JSON integer: Python `bool` is not an integer identity (container.py:164 pattern)."""
    return isinstance(value, int) and not isinstance(value, bool)
```

Per-site direction (each a minimal, behaviour-preserving-elsewhere guard):

1. `refine()` — validate `start`/`end` (and the `source_frame` ordinals) as exact ints up
   front, returning a NAMED non-binding refusal (e.g. `COORDINATE_NOT_AN_EXACT_INTEGER`), so
   the float `source_frame` case can no longer raise `TypeError` at `refinement.py:300`.
   This also removes the identity instability at `:317,334` and the
   `refinement.py:258`/`154`/`155` emissions, because no non-int coordinate can reach the
   record.
2. `recompute_tail()` — add the same exact-int guard for `stream_index` that `refine()`
   already has at `:287` (a `stream_index` guard for `selected_stream_index` already exists
   inside `container.py:93`), so `refinement.py:83-85` can never be reached with a bool/float.
3. `_binding_covers()` / `_byte_authority_covers()` — apply `_is_exact_int` to
   `record["stream_index"]`, `entry["measured_stream_index"]`, `entry["nb_frames"]`,
   `record["start_ticks"]`, `record["end_ticks"]`, `entry["media_timescale"]`,
   `record["time_base"]["den"]`, `entry["dts_ticks"]` items and the tail `end_ticks` check,
   so a hand-authored record cannot ride the coercion into `is_binding_eligible`.
4. `container.py:162` — bring the `nb_frames` consistency check in line with the six other
   integer guards in the same function:
   `if not _is_exact_int(artifact.get("nb_frames")) or artifact["nb_frames"] != len(pts): …`.
5. Adjacent seams (`evidence.py:52`, `qc.py:31-32`, `verify.py:34,75`, `receipt.py:64,71`) —
   same guard on both operands of the stream-identity comparison.

**Constraints the GREEN must respect** (pinned by the controls in this module):

* an honest `stream_index=0` and `stream_index=1` must keep binding and validating;
* `verified_measurement_artifact` must keep admitting the canonical honest artifact;
* `1` and `1.0` must **not** be treated as the same JSON value *inside a schema
  `type: integer` slot*, while JSON Schema number-vs-number equality (`const 1` vs `1.0`)
  must be left untouched (`schema_subset.py:17-24` documents this);
* no refuse-everything regression: the cross-stream negative controls already pass and must
  stay passing.

**Do NOT** fix this by weakening `schemas/gate3/refinement.json` to admit bool/float, and do
**not** claim that the schema layer catching the record downstream is a producer fix — that is
exactly the anti-pattern `tests/gate3/test_fx08_ingress_boolean_identity.py` forbids.

---

## 10. NOT_OBSERVED

* **Runtime behaviour of any kind** — this lane executed only local synthetic unit-level
  probes; no RT-01–RT-04, no FFmpeg/ffprobe, no target-Mac measurement.
* **`container.py` artifact `has_b_frames` and `dts_ticks`** — neither field is a member of
  `MEASUREMENT_ARTIFACT_FIELDS` (`container.py:16-17`), so there is no artifact-admission
  slot to coerce. Their only producer-side appearances
  (`refinement.py:335,338-339,343-345,357-358`) derive from measured container facts, not
  from caller input. Not tested as an admission seam because the seam does not exist.
* **`attempt_id` / `refinement_id` integer identity** — both are strings by contract; the only
  type-sensitive effect observed is the *coordinate*-driven identity instability in §2.2.2.
  A string-vs-non-string `attempt_id` admission was not tested (out of the integer-identity
  scope of R8-A).
* **`schema_subset.py:33` `enum` coercion reachability** — demonstrated at the keyword level
  (`enum:[1]` admits `True`/`1.0`) but confirmed **unreachable** with the frozen schemas by
  enumerating every `enum` under `schemas/gate3/**`: all members are strings. No frozen
  numeric or boolean enum exists, so no authority path was found that reaches this hole.
* **Rows marked "code read"** in §4.4 (`qc.py:31-32`, `verify.py:34,75`,
  `receipt.py:64,71`) — the unguarded comparisons are read directly from source and the
  Python coercion arithmetic is demonstrated, but only `evidence.py:52` was exercised through
  a live call in this lane. They are recorded as findings for the remediation writer, not as
  independently executed reproductions.
* **Whether any real (non-synthetic) media, provider or archive path reaches these seams** —
  out of lane scope and unauthorized.
