# LANE C — TEMPORAL AUTHORITY (Root-O cold falsification)

LANE_ID: lane-c-temporal-authority
SUBJECT_SHA: 458960a855800ff915a7ab26f7f511f6dcfbf557
BRANCH: execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer
WORKTREE: .worktrees/software-architecture-completion-20260925-v1/root-o
WRITE_MODE: review-only; this memo is the only artifact written in this lane.
FRESH CONTEXT DECLARATION: I did not author Roots I–N. No prior root transcript was consumed.

## REFS/BLOBS VERIFIED

All verified with `git rev-parse <ref>:<path>` before consumption.

| Ref/blob | Expected | Observed | Verdict |
|---|---|---|---|
| launcher `ceae63b3...:docs/handoffs/.../ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | exists | exists (400+ lines read) | OK |
| design `bd82a8a878ff28771ff57f98ad617655869c1df7` | exists | 1575 lines; §9.4 + §19 read | OK |
| Root-N `d9533a4f...:.orchestration/.../root-n/handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | identical | OK |
| Root-N `.../root-n/VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | identical | OK |
| Root-N `.../root-n/PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | identical | OK |
| Root-N `.../root-n/MERGE_CHECKPOINTS.json` | `d7e6cd0af98a456aa2867f07cb8107549e420fd7` | identical | OK |
| Root-N `.../root-n/REPAIR_EVIDENCE.json` | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | identical | OK |
| Root-N `.../root-n/CONTEXT.md` | `c7010b6c53ede953eae027625d89319e908bbb84` | identical | OK |
| `git rev-parse HEAD` | 458960a855800ff915a7ab26f7f511f6dcfbf557 | identical; `git status --porcelain` empty at start | OK |

Root-G protected surface is NOT a standalone artifact. It is the Root-N verification node
`T-ROOTG132` ("Protected Root-G 132-node regression surface"), defined only as an explicit 8-file
pytest argv in `VERIFICATION_LEDGER.json:387-407` and re-quoted in `handoff.json:281,489`.
That argv is the definition; there is no `protected_surface` symbol or registry anywhere in
`src/`, `schemas/`, `config/`, or `docs/` (grep for `132`/`protected_surface` returns nothing).

## COMMANDS

All commands executed in the worktree above. Exact strings.

```
# identity
git rev-parse HEAD
git status --porcelain

# blob verification (loop over the 6 Root-N files)
git rev-parse "d9533a4f1998717984f5cb1e46e6259da54ec2ef:.orchestration/software-architecture-completion-20260925-v1/goals/root-n/<name>"

# T-ROOTG132 — independent re-run of the claimed 132-node Root-G protected surface
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/vip_fvs/unit/test_real_source_temporal_authority.py tests/vip_fvs/unit/test_real_plan.py \
  tests/vip_fvs/unit/test_real_plan_revision_binding.py tests/vip_fvs/unit/test_refinement_adapter.py \
  tests/vip_fvs/adversarial/test_temporal_authority.py tests/vip_fvs/adversarial/test_v4_refinement_evidence.py \
  tests/vip_fvs/adversarial/test_real_plan_authority.py tests/vip_fvs/adversarial/test_provenance_authority.py

# Gate-0 temporal contract (Gate-0 sanctioned interpreter)
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q -p no:cacheprovider \
  tests/gate0/unit/test_temporal_status_contract.py

# integrated Root-G consumers (DEF-8 seam + real_source_service + A-prime preparer)
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
  tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py \
  tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py tests/vip_fvs/integration/test_real_source_prepare.py

# Gate-3 A-prime receipt claimability boundary
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
  tests/gate3/test_receipt_authoritative_subject_binding.py tests/gate3/test_receipt_honest_path_preservation.py \
  tests/gate3/test_aprime_honest_path.py tests/gate3/test_third_continuation_honest_path.py

# adversarial probes (inline heredocs, no repo writes)
#   E1 VFR nominal-FPS discriminator, E2 gate0 invalid/VFR timebase matrix,
#   E3 A-prime semantic-record admission, E4 media.py PTS-recovery arithmetic,
#   E5 advisory-mode bypass end-to-end through the honest-path harness
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'EOF' ... EOF

# static searches
grep -rnE "fps\s*\*|\*\s*fps|frame_rate\s*\*" --include=*.py src/ experiments/
grep -rnE "int\(round\(|\* *timebase_den|/ *fps" --include=*.py src/ experiments/
grep -rn "subject_authority_advisory" --include=*.py src/ scripts/ experiments/
grep -rn "build_receipt(" --include=*.py src/ scripts/ experiments/
grep -rn "classify_vfr" --include=*.py src/ tests/ scripts/ experiments/
```

## STATIC EVIDENCE

Observed command results (verbatim tails):

1. `T-ROOTG132` → `132 passed in 0.28s` (exit 0). Root-N's claim of "132 passed, exact expected
   count" is independently REPRODUCED. Mapping of the 8 files to design §9.4's four protections is
   sound: `test_real_source_temporal_authority.py` → `real_source_service` measured-time selection;
   `test_v4_refinement_evidence.py`+`test_provenance_authority.py` → persisted refinement
   evidence-digest binding; `test_real_plan_revision_binding.py` → revision binding;
   `test_temporal_authority.py` → exact timebase/PTS authority.
2. `tests/gate0/unit/test_temporal_status_contract.py` → `55 passed in 0.03s`.
3. Integrated Root-G consumers → `40 passed in 0.16s`.
4. Gate-3 A-prime receipt suites → `788 passed in 49.27s`.
5. `git status --porcelain` empty before and after; no repo path mutated.

Authority enforcement actually present in code (positive findings, read at the cited lines):

- `src/vip_fvs/real_source_service.py:237-252` `_locator_timebase`: a locator `pts` may be read as a
  source tick only if `locator_num * probe.timebase_den == probe.timebase_num * locator_den`
  (exact integer cross-multiplication). No float, no nominal FPS, no rescaling. Refusal:
  `SOURCE_LOCATOR_TIMEBASE_INVALID` / `SOURCE_LOCATOR_TIMEBASE_MISMATCH`.
- `src/vip_fvs/real_source_service.py:254-265` `_source_pts_interval`: the locator `pts` must be an
  exact non-bool `int` **and** a member of `_frame_presentation_pts(probe)`, which reads only
  measured per-frame `best_effort_timestamp`/`pts`/`pkt_pts` of the selected stream
  (`:191-236`, packets and top-level `pts_ticks` explicitly excluded). Refusals:
  `SOURCE_PTS_NOT_OBSERVED`, `SOURCE_PTS_INTERVAL_NOT_OBSERVED`.
- `src/vip_fvs/refinement_adapter.py:53-54,147-148`: a retrieval hit must carry an integer source
  PTS; the admitted semantic candidate must remain `binding_eligible is False`. Docstring `:118-119`:
  "this function never converts seconds or nominal FPS to PTS."
- `src/gate3/refinement.py:162-198` `_binding_covers`: endpoints must be exact ints and (for
  `source_pts`) members of the byte-bound enumerated PTS enumeration; monotonicity re-verified;
  `nb_frames == len(enumerated)`.
- `src/gate3/receipt.py:204-250` M-R2 `endpoint_membership_errors`: membership is rederived from the
  measured named bytes, never from the `endpoints_are_pts_members` boolean; `time_domain` must be
  the exact `str` `source_pts`.
- `src/gate3/receipt.py:649-662` A-prime kind admission: only `evidence_class == "MEASURED"`
  is admitted; `MATCHED`/other classes are refused with `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED`,
  primitive_bound=False.
- `src/vip_fvs/source_adapter.py:393-455` (Root-N DEF-8 seam): exact timebase equality
  (`declared_timebase != {"num": probe_timebase_num, "den": probe_timebase_den}` → `TIMEBASE_MISMATCH`),
  live-byte rehash, canonical probe rehash, Gate-0 record/inventory digest recomputation. No
  timestamp is minted or normalized.
- `src/vip_fvs/coordinator.py:326-328`: semantic hits are tagged
  `semantic_timestamp_status="CANDIDATE_ONLY"`.
- `experiments/persistent_local_index/search.py:89-96` `pts_instant` = `Fraction(pts*num, den)`;
  `search.py:337` SELECT list excludes the stored float `pts_time`, so the float is persistence-only
  and never re-enters as authority.

## FINDINGS

### FINDING C-1 — `subject_authority_advisory=True` makes a MATCHED (semantic) record claimable, and the documented "frozen axes always gate" invariant is false for non-MEASURED records

SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

PRE-RECORDED: this exact behaviour is Root-M `OBS-TF3-01`
(`.orchestration/.../goals/root-m/OPEN_PROBLEMS.md:330`, `goals/root-m/lanes/TF3.json:361`) and is
independently reproduced by the sibling lane `LANE_H_GATE3_EDITORIAL_QC.md` (its F1). My result is a
CONFIRMATION, not a new discovery. The increment is the two clauses marked (*) below.

AFFECTED_PATHS:
- `src/gate3/receipt.py:849` public keyword `subject_authority_advisory=False`
- `src/gate3/receipt.py:656-662` (*) kind-admission EARLY RETURN
- `src/gate3/receipt.py:803-830` `_subject_authority_verdict` advisory split
- `src/gate3/receipt.py:916` gate tuple `("SUBJECT_AUTHORITY_INVALID", not present_invalid)`
- `src/gate3/receipt.py:929` `m3_would_be_claimable = blocked is None and not module_errs and not subject_authority_errors`
- `src/gate3/receipt.py:627-631` (*) code-comment claim "The two FROZEN axes ... are ALWAYS claimability-gating"

REPRODUCTION:
```bash
# predicate level
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'EOF'
from gate3.receipt import _subject_authority_verdict, authoritative_subject_errors
att={"observations":[],"subject_assertion_refs":["subj"]}
semantic={"evidence_class":"MATCHED","refinement_id":"subj","source_revision_id":"rev","stream_index":0,
          "start_ticks":0,"end_ticks":1,"time_domain":"semantic_seconds",
          "source_content_digest":"a"*64,"attempt_id":"att"}
for advisory in (False, True):
    v=_subject_authority_verdict(semantic,att,subject_ref="subj",source_content_digest="a"*64,
        measured_stream_index=0,authoritative_subject_ref="subj",advisory=advisory)
    print(advisory, v["present_invalid"], v["gating"], v["advisory"])
EOF
# end-to-end: reuse tests/gate3/test_aprime_honest_path.py harness (importlib), flip evidence_class
# to MATCHED, pass subject_authority_advisory=True to build_receipt
```
Observed (predicate):
```
advisory=False -> present_invalid=True  gating=['SUBJECT_AUTHORITY_INVALID','SUBJECT_AUTHORITY_KIND_NOT_ADMITTED']
advisory=True  -> present_invalid=False gating=[]  advisory=['SUBJECT_AUTHORITY_INVALID','SUBJECT_AUTHORITY_KIND_NOT_ADMITTED']
```
Observed (end-to-end `build_receipt`, real bytes/attestation/discriminating/manifest/module records):
```
CONTROL   honest MEASURED, advisory default : m3_would_be_claimable=True  m3_blocked_by=None   subject_authority_errors=[]
ADVERSARIAL MATCHED, advisory=True          : m3_would_be_claimable=True  m3_blocked_by=None   subject_authority_errors=[]
              subject_authority_advisory_errors=['SUBJECT_AUTHORITY_INVALID','SUBJECT_AUTHORITY_KIND_NOT_ADMITTED']
              evidence_errors contains no SUBJECT_AUTHORITY entry
ADVERSARIAL MATCHED, advisory default       : m3_would_be_claimable=False m3_blocked_by='SUBJECT_AUTHORITY_INVALID'
```
(*) Increment 1 — the frozen-axis guarantee is itself false for a non-MEASURED record. With a
MATCHED record and a deliberately WRONG interval (observation declares `start_ticks=999,end_ticks=1000`;
record declares `0..1`), the derived axes are `['SUBJECT_AUTHORITY_KIND_NOT_ADMITTED']` only, because
`receipt.py:660-662` returns before `interval_identity_matches` is ever evaluated. So
`SUBJECT_AUTHORITY_INTERVAL_MISMATCH` never fires and cannot gate. The same wrong interval on a
MEASURED record does gate:
```
MATCHED (semantic): axes=['SUBJECT_AUTHORITY_KIND_NOT_ADMITTED'] advisory=True -> gating=[] present_invalid=False
MEASURED          : axes=[...,'SUBJECT_AUTHORITY_INTERVAL_MISMATCH',...] advisory=True -> gating=['SUBJECT_AUTHORITY_INVALID','SUBJECT_AUTHORITY_INTERVAL_MISMATCH'] present_invalid=True
```
(*) Increment 2 — the recorded mitigation is prose-only. `OPEN_PROBLEMS.md:330` states the
constraint "advisory mode must never be wired from a production caller without first promoting
`SUBJECT_AUTHORITY_KIND_NOT_ADMITTED` into the always-gating set", but no test enforces it. The only
locked facts are the default value (`tests/gate3/test_receipt_binding_falsification.py:890`,
`default is False`) and that advisory demotion works as written
(`tests/gate3/test_aprime_composition_falsification.py:1037-1111`). `grep -rn
"subject_authority_advisory" src/ scripts/ experiments/` returns only the `receipt.py` definition
and the two call sites (`coordinator.py:614`, `functional_prototype.py:867`), neither of which sets
the flag; no CLI flag exposes it. So there is no mechanical guard against a future production caller
opting in.

Direction: fail-CLOSED by default; the escape requires an explicit non-default keyword. No current
production caller and no CLI path reaches it. Hence LOAD_BEARING=NO.

### FINDING C-2 — `experiments/persistent_local_index/media.py:159` recovers integer PTS with the wrong inverse (omits `/ timebase_num`), masked only by its own round-trip guard

SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

AFFECTED_PATHS:
- `experiments/persistent_local_index/media.py:159` — `pts = int(round(pts_time * info.timebase_den))`
- `experiments/persistent_local_index/media.py:160-164` — round-trip guard (the only thing that saves it)
- `experiments/persistent_local_index/media.py:100-103` — timebase parsing (`num/den`, `num>0,den>0`)
- `experiments/persistent_local_index/tests/test_media_pts.py:100-121` — coverage uses only 1/N fixtures

The declared timebase is `num/den` seconds per tick, so the inverse is `ticks = seconds * den / num`.
Line 159 omits `/ num`. Line 161's round-trip check uses the correct forward map
(`pts * num / den`), so for `num != 1` the guard fails and raises `SAMPLE_PTS_ROUNDTRIP_FAILED`.

REPRODUCTION:
```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'EOF'
def recover(pts_time, num, den):
    pts = int(round(pts_time * den)); return pts, abs(pts*num/den - pts_time), abs(pts*num/den - pts_time) > 1e-6
for t in (0.0, 0.04, 1.5, 33.4):
    print(t, "num=1    ->", recover(t, 1, 30000))
    print(t, "num=1001 ->", recover(t, 1001, 30000))
EOF
```
Observed:
```
0.04    num=1    -> (1200,   0.0,     False)
0.04    num=1001 -> (1200,  40.0,     True)
1.5     num=1    -> (45000,  0.0,     False)
1.5     num=1001 -> (45000,1500.0,    True)
33.4    num=1    -> (1002000,0.0,     False)
33.4    num=1001 -> (1002000,33400.0, True)
```
Direction: fail-CLOSED — the round-trip guard refuses the whole sample batch instead of emitting a
fabricated tick, so no fabricated timestamp escapes into `SampledFrame.pts`. The observable cost is
a false refusal (`SAMPLE_PTS_ROUNDTRIP_FAILED`) for a source whose ffprobe `time_base` is unreduced
(`num != 1`), which is latent and untested in this candidate (all fixtures are 1/N). Not
`seconds × nominal FPS` (the denominator is an exact timebase, not a nominal rate), so AGENTS.md
rule 7 is not violated; recorded because it is an exact-temporal-coordinate derivation defect in the
module that produces the semantic hit's `pts`.

### FINDING C-3 — `gate3.temporal.classify_vfr` treats a 2-tick inter-frame gap as CFR (±1-tick tolerance)

SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO

AFFECTED_PATHS:
- `src/gate3/temporal.py:24` `_within_one_tick`
- `src/gate3/temporal.py:25-35` `classify_vfr`
- consumers: `src/gate3/discriminating.py:12,23`, `src/gate3/refinement.py:485` (recorded only as
  `T7_vfr_classification` evidence metadata, not used for a binding decision),
  `src/gate3/functional_prototype.py:794`

REPRODUCTION:
```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'EOF'
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.temporal import classify_vfr
def cls(deltas):
    t=[0]
    for d in deltas: t.append(t[-1]+d)
    return classify_vfr(PtsTable(TimeBase(1,25),tuple(t)),None)[0]
print(cls((1,)*9))            # true 25fps CFR
print(cls((1,1,1,2,1,1,2,1,1)))# 2x frame drops
print(cls((1,1,1,3,1,1,3,1,1)))# 3x
EOF
```
Observed:
```
all deltas =1  (true 25fps CFR)   : false
deltas 1,2 jitter (2x frame drop) : false   <-- VFR reported as CFR
deltas 1,3 jitter                 : true
all deltas =2 (constant 12.5fps)  : false
```
Direction: no fail-open claimability path found. `verify_discriminating_report`
(`src/gate3/discriminating.py:41-42`) requires `control vfr=="false"` and `fixture vfr=="true"`, so a
frame-drop VFR fixture misclassified as CFR makes `fixture_is_vfr` FAIL and the receipt is blocked
(false refusal), and a CFR control that is actually jittery would pass the control axis (fixture
selection weakness only). `classify_vfr` uses only measured PTS deltas — no nominal FPS — so this is
a classification-tolerance limitation, not a rule-7 violation.

## SEVERITY

- FINDING C-1: MATERIAL_NONBLOCKING
- FINDING C-2: MATERIAL_NONBLOCKING
- FINDING C-3: MATERIAL_NONBLOCKING
No CRITICAL or GOAL_BLOCKING temporal finding was substantiated. All three are fail-closed by
default; none is reachable from a shipped production caller or CLI path.

## LOAD_BEARING = NO

For all three findings. Each was additionally checked for a live consumer:
- C-1: `grep -rn "subject_authority_advisory" src/ scripts/ experiments/` → only the definition and
  two call sites, neither passing the flag; default `False` is test-locked
  (`tests/gate3/test_receipt_binding_falsification.py:890`). No CLI exposure.
- C-2: `pts_time` float is persisted but never SELECTed back (`search.py:337`); integer `pts` +
  integer timebase are the consumed authority, and the round-trip guard refuses rather than fabricates.
- C-3: `vfr` is recorded as `T7_vfr_classification` validation metadata in `refine`; it does not gate
  `is_binding_eligible`.

## AFFECTED_PATHS

```
src/gate3/receipt.py:627-631, 656-662, 803-830, 849, 916, 929
src/gate3/temporal.py:24, 25-35
src/gate3/discriminating.py:12, 23, 41-42
src/gate3/refinement.py:485-486
src/gate3/functional_prototype.py:794
experiments/persistent_local_index/media.py:100-103, 159-164
experiments/persistent_local_index/search.py:89-96, 337
```
No source/test/schema/config/doc path was modified by this lane; the only write is this memo
(`git status --porcelain` shows the untracked lane directory).

## REPRODUCTION

Deterministic, local, synthetic, no network/provider/model/media. Environment:
`/Users/yusuf/Repos/video-intelligence-pipeline/.venv` (Python 3.14.7) with
`PYTHONPATH=src:experiments[:.]`, and `.venv-gate0` (Python 3.11.9) with `PYTHONPATH` unset for
Gate-0. Exact commands are in COMMANDS; exact expected outputs are in STATIC EVIDENCE and each
FINDING. All pytest runs used `-p no:cacheprovider`; no whole-tree suite was run.

## REJECTED_FALSE_POSITIVES

1. `src/gate3/discriminating.py:18` `naive=target_ms*25//1000` — the ONLY literal
   seconds×nominal-FPS arithmetic in `src/`. REJECTED as a violation: it is an explicitly labelled
   adversarial comparator ("Nominal-25-fps arithmetic is intentionally only an adversarial
   comparator; it NEVER supplies a source-frame binding", `:16-17`). Its value is used solely as a
   boolean `naive != correct` and persisted in a report `detail` dict; `grep -rn
   "_naive_vs_lookup\|naive_ordinal" src/ tests/ experiments/` shows no other consumer, and no
   source-frame binding is derived from it. Verified empirically: a genuine 25 fps CFR file
   (timescale 25, 100×1-tick deltas) yields `discriminating=False` (naive==correct==99), while a VFR
   sparse file yields `discriminating=True` (naive=19 vs correct=4) — the comparator discriminates in
   the correct direction.
2. `src/gate3/rational.py:34` `TimeBase.seconds_to_ticks_floor` — the canonical seconds→ticks
   primitive. REJECTED: `grep -rn "seconds_to_ticks_floor\|ticks_to_seconds" src/ tests/ experiments/`
   returns only the two definitions and one `ticks_to_seconds` wrapper; the function is never called,
   so there is no reachable seconds→tick path through it. (Dead-code observation only; Lane K's remit.)
3. `src/gate3/functional_prototype.py:268-269` `float(_seconds(start_ticks, timescale))` — REJECTED:
   `_seconds` (`:235-236`) is `Fraction(int(ticks), int(timescale))` over source-native ticks; the
   float is only the ffmpeg argv rendering at 9 decimals, and the frame-count verification
   (`:305-320, 395-405`) counts from the SOURCE presentation PTS enumeration, explicitly "never from
   seconds times a nominal frame rate". The exact interval authority is unchanged.
4. Root-N DEF-8 seam (`src/vip_fvs/source_adapter.py`) as a temporal-laundering path — REJECTED. It
   cross-compares the sealed bundle's declared timebase against the live probe's exact
   `{"num","den"}` and refuses on any difference (`:402-407, 421-422`), rehashes live bytes and the
   canonical probe artifact (`:433-455`), and recomputes Gate-0 record/inventory digests
   (`:321-347, 475-480`). It mints no timestamp and normalizes no revision.
5. `_observed_pts` in `src/vip_fvs/real_source_service.py:148-190` (packets + top-level `pts_ticks`)
   as endpoint authority — REJECTED: its own docstring is explicit that it is diagnostics only, and
   `_source_pts_interval` uses `_frame_presentation_pts` instead.
6. F-TEMPORAL-001 ("invalid non-positive timebase reported as OUT_OF_RANGE and silently dropped") —
   REJECTED as a live finding: it IS repaired in this candidate
   (`src/gate0/temporal.py:226-235` `unresolvable_time_base`, widened early return at `:282`).
   Independently verified: `num=0`, `den=0`, `num=-1`, `den=-2` and a valid+invalid sibling all now
   yield `[('AMBIGUOUS','FAILED')]` only, with no sibling row claiming `VALID/SELECTED`.
7. `tests/vip_fvs/adversarial/test_local_semantic_identity.py` 4 node failures (Root-I residual
   PROB-ROOT-N-001) — out of this lane; not re-derived here.

## DEFERRED_ITEMS

- F-TEMPORAL-002 (whole-sequence monotonicity scan unbounded relative to declared windows) —
  reproduced as still present and still classified `DESIGN_LIMITATION`: an inversion entirely
  outside the declared windows fails otherwise-honest in-window rows
  (`src/gate0/temporal.py:146-180, 235, 319-327`). Binding design 9.2 authorizes whole-observed-
  sequence scope, so this is conservative over-refusal, not a rule violation. Owner decision.
- F-TEMPORAL-003 (`sample_targets` trusts iterable order and never reads `presentation_order`) —
  still latent; reproduced: `gate0/adapters/decoder.py` has only `SyntheticDecoder`, so input order
  equals presentation order on every existing path. Unreachable in this candidate.
- F-TEMPORAL-004 (equivalent declared bases `1/2` vs `2/4` refused as AMBIGUOUS) — reproduced:
  `[('AMBIGUOUS','FAILED')]`. Over-refusal only; fail-safe.
- FINDING C-2 remains latent for `time_base` with `num != 1`; no such fixture exists, so the
  behaviour is asserted from the code arithmetic and not from a live ffprobe run.
- `DISCONTINUOUS`, `WRONG_STREAM`, `PLANNED`, `OMITTED`, `QUARANTINED`, `EMPTY` remain inside the
  frozen vocabularies but unreachable from `sample_targets`; not re-fuzzed here (Root-I recorded
  10000 fuzz trials).
- No real-media/VFR decode was exercised (synthetic ISO-BMFF only), per the no-real-archive boundary.

## LANE_DISPOSITION

LANE_C = NO_TEMPORAL_AUTHORITY_FALSIFICATION

The primary mission claims survive independent adversarial attack:
- source-native PTS/timebase is the only exact temporal authority and IS enforced at the FVS/Gate-3
  ingress (`_locator_timebase`, `_source_pts_interval`, `_binding_covers`, M-R2 rederivation);
- no production path derives a frame index or interval from seconds × nominal FPS (the single
  `*25//1000` is a deliberately-labelled adversarial comparator that is asserted to DISAGREE with the
  PTS lookup);
- semantic/model timestamps cannot reach a frame-accurate cut or exact interval through any shipped
  production caller: the semantic hit's `pts` must be an exact member of the measured presentation-PTS
  set, `MATCHED` is refused by A-prime kind admission by default, and the DEF-8 seam re-derives
  timebase/bytes/digests without minting time;
- the Root-G 132-node protected surface is real, is defined as an explicit 8-file argv in Root-N's
  `VERIFICATION_LEDGER.json:387-407`, independently reproduces at exactly 132 passed, and its
  protections are reachable through integrated consumers (coordinator + `real_source_service` +
  `refinement_adapter` + `source_adapter`; 40 integrated + 788 receipt nodes green).

Three non-load-bearing, fail-closed findings are recorded (C-1 advisory opt-in bypass — a
confirmation of the pre-recorded OBS-TF3-01 / sibling Lane H F1, with the two increments that the
"frozen axes always gate" claim is false for a non-MEASURED record and the stated mitigation is not
mechanically enforced; C-2 media.py PTS inverse asymmetry; C-3 `classify_vfr` ±1-tick tolerance).
No repair was performed and none is claimed. No CRITICAL or GOAL_BLOCKING temporal gap is
substantiated, so this lane does not by itself block Root-O cold closure.
