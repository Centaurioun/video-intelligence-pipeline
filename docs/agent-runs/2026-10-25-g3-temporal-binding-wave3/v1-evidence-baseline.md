# v1 temporal evidence baseline — what the existing object actually proves

- Status: `READ_ONLY_AUDIT` (no source, test, or fixture changes; one new doc only).
- Worktree: `.worktrees/g3-temporal-binding-wave3`, branch `implementation/g3-temporal-binding-wave3-20261025`.
- Audit target for receipt semantics: base SHA `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` (all `:NNN` cites below are base-commit lines unless prefixed `HEAD:`).
- Branch drift observed during the audit: HEAD `b790488aa` = `3779cad05` (A-9 origin-zero at bind) + `b790488aa` (IT-2 VFR RED evidence). Later test-only commits (`30a794013`, the 12-case matrix) are outside this audit's scope; the audit's code and doc targets were unchanged by them (`git diff --stat b790488aa..30a794013 -- src/` is empty). `src/gate3/container.py` is byte-identical base→HEAD; only `src/vip_fvs/source_snapshot.py` (+9/−1) changed. Consequences of that drift are separated in §3.2 and §8.1.
- Scope of "v1 evidence": the object produced by `VerifiedSourceTemporalBinding.as_evidence()` (`src/vip_fvs/source_snapshot.py:73-90`) and re-verified by `SourceSnapshotStore.verify_temporal_authority()` (`:642-677`).
- No product caller was observed for `bind_temporal_authority`/`verify_temporal_authority` in `src/` (`docs/agent-runs/2026-10-25-g3-dual-temporal-authority/01-refinement-composition-map.md:15`); consumers today are tests and the store's own verifier. Product blast radius is therefore `NOT_OBSERVED`, not `none`.

Class vocabulary used below (root `AGENTS.md`): approved assertion classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a status, not a class. This audit adds two local sub-labels where the approved set has no fit: `DERIVED` = computed from measured values (an audit-local alias, still a measurement statement) and `CALLER-DECLARED` = value supplied by the caller and never derived from bytes.

## 1. The v1 object

`as_evidence()` (`src/vip_fvs/source_snapshot.py:73-90`) emits a 14-key dict: `schema_version`, `snapshot_id`, `snapshot_manifest_sha256`, `source_revision_id`, `source_sha256`, `source_byte_count`, `selected_stream_index`, `stream_count`, `timebase {num, den}`, `pts_ticks`, `dts_ticks`, `declared_vfr`, `declared_reordering`, `evidence_sha256`. The binding dataclass carries the same 14 facts (`:54-71`). The body is built in `bind_temporal_authority` (`:607-621`), hashed at `:622-624`, and the returned binding is constructed field-by-field at `:625-640`.

Nothing else survives the binding. The parser measurably returns ≥20 keys; v1 retains 14 and of those only 9 are byte-derived (§6).

## 2. Per-field provenance

`MEASURED` = recomputed from digest-verified retained snapshot bytes on every bind; `MATCHED` = cross-checked against an independent computation/record; `DERIVED` = computed from measured values; `CALLER-DECLARED` = only caller-supplied.

| Field | Value source | Class | Proves | Does **not** prove |
|---|---|---|---|---|
| `schema_version` | literal `1` at `:608`, hardcoded (not read back from the data) | PRODUCER CONSTANT | the producer claims schema v1 | not measured; verifier only checks `type is int`, never `==1` (`:654`), so `2` passes the type gate and is caught later by the binding-equality gate (`:674-676`) |
| `snapshot_id` | last path component of the retained dir `:609` (= `snapshot_path.parent.name`) | DERIVED | which retained store directory this receipt came from | nothing about media; value is store-layout-derived, and the store name is only equality-checked against the manifest (`:538`) |
| `snapshot_manifest_sha256` | `snapshot.manifest_sha256`, digest of the manifest file bytes computed at capture (`:451`) | MEASURED | the manifest file was not modified (re-digested `:524-525`, content digest re-derived `:540-545`) | does not prove the manifest's *claims* are true; it is a self-consistent store record |
| `source_revision_id` | caller argument to `capture()` (`:343`), written to manifest `:413`, carried at `:611` | **CALLER-DECLARED** (equality-bound at `:535`) | the string is exactly the one captured, manifested, and unchanged | **not** an archive-/byte-derived revision identity. No code path derives it from media. As external source identity: `NOT_OBSERVED` |
| `source_sha256` | `snapshot.sha256` `:612` | MEASURED (`:508`, re-checked `:522-523`) + MATCHED to the parser's own digest of the same bytes (`:579-580`) | byte identity of the retained snapshot as captured | not that the bytes are semantically correct, nor that they came from a particular archive copy |
| `source_byte_count` | `snapshot.byte_count` `:613` | MEASURED (`:508`, `:522-523`) | retained byte length | nothing beyond length |
| `selected_stream_index` | caller selector `:551`, echoed `:614` | CALLER-CONTROLLED SELECTOR, MATCHED to the parser's measured ordinal (`:581-582`) | which trak ordinal the caller asked for, and that the parser resolved that same ordinal | selection *intent* / "the primary stream". Multi-video containers require an explicit caller selector or refuse (`container.py:142-154`); a sole-video fallback is chosen at `:151`, i.e. the receipt may record an index the caller did not consciously choose |
| `stream_count` | parser `:586` ← `len(traks)` (`container.py:199`) | MEASURED | number of `trak` boxes in `moov` | count of *video* or *timing-bearing* traks: `_trak_timing` only admits traks with `mdhd`+`stts` (`container.py:132-139`), so a timing-less trak is counted here but was never parsed |
| `timebase {num:1,den:timescale}` | `num` is a literal (`:616`, `:633`), `den` from `mdhd.timescale` (`container.py:87-88`, `:173`) | DERIVED (half constant, half measured) | the `mdhd.timescale` integer; matches the `(1, media_timescale)` form R3 requires for additivity (`src/gate3/refinement.py:108-115`) | `num=1` is not measured; and it says nothing about whether timescale is internally consistent with any other source's timebase |
| `pts_ticks` | parser `:583` ← `container.py:195` ← `tuple(presentation)` where `presentation=sorted(pts)` (`container.py:185`) | MEASURED input, **sorted/derived ordering** | the *multiset* of presentation ticks implied by `stts`+`ctts`, in ascending order | the decode↔presentation association (destroyed by sorting), the edit-list origin (§3), or that order is authoritative: it is a sorted enumeration, not a presentation event order |
| `dts_ticks` | parser `:584` ← `container.py:174-176` cumulative `stts` deltas | MEASURED | decode-order timestamps and their strict increase (`:597-598`) | presentation order or endpoint truth (Root-G §3.5, `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:159-161`) |
| `declared_vfr` | caller `:552`, echoed `:619` | **CALLER-DECLARED**, gated equal to the v1 predicate (`:599-603`) | the declaration is consistent with the binding's own DTS-basis predicate | presentation-basis VFR. The receipt stores the declaration, not the predicate or its basis, so a consumer cannot tell which basis validated it (§4) |
| `declared_reordering` | caller `:553`, echoed `:620` | **CALLER-DECLARED**, gated equal to `sorted(pts) != dts` (`:601`, `:604-605`) | the declaration is consistent with that specific predicate | true decode/presentation permutation (false negatives and false positives both demonstrated, §5) |
| `evidence_sha256` | `sha256(json.dumps(body, sort_keys, compact))` over the body before the field exists (`:622-624`) | DERIVED (unkeyed canonical digest) | internal integrity of the body under canonical JSON: any field edit is detected by `verify_temporal_authority`'s canonical comparison (`:674-676`) | not a signature; not bound to the producer, store, or policy; does not itself bind the *field set* (that is the set-equality gate `:652-653`) |

### 2.1 Where a caller declaration is mistaken for a measurement

1. `source_revision_id` is presented in the evidence body beside byte-measured fields, but is caller text (`:343`, `:413`, `:611`) and is never derived from media. The honest classification is caller-declared; it is bound (manifest equality, digest) but not evidenced.
2. `timebase.num` is a literal `1` inside an otherwise measured structure (`:616`, `:633`).
3. `declared_vfr`/`declared_reordering` are correctly *named* as declarations, and the binding gate makes them equal to the producer's computed predicate — but the receipt never records the predicate basis. Downstream code that treats `declared_vfr=true` as "presentation-basis VFR measured" is mistaking a declaration-plus-DTS-check for a presentation measurement (§4).
4. `selected_stream_index` is a caller selector admitted into the receipt as if it identified the stream; the parser only proves the ordinal exists and is a video trak.

## 3. A — is `elst` media_time / presentation origin measured and enforced?

**Measured:** yes. `_parse_elst` (`container.py:124-131`) admits exactly one non-negative entry (refuses `n<1` at `:127`, `n>1` at `:128`, negative `media_time` at `:130`) and returns `media_time` (`:131`); the parser reports it twice as `media_time_offset` and `presentation_origin_ticks` (`container.py:188-189`, `:198`).

**Enforced by `bind_temporal_authority` at base: no.** The binding reads exactly five numbers (`source_snapshot.py:583-587`):

```
        pts = measured.get("pts_ticks")
        dts = measured.get("dts_ticks")
        timescale = measured.get("media_timescale")
        stream_count = measured.get("stream_count")
        tail = measured.get("tail_duration_ticks")
```

`presentation_origin_ticks` is never read; it appears in neither the body (`:607-621`) nor the dataclass (`:54-71`); no origin gate exists between the facts guard (`:588-595`) and the return (`:625`). The parser's own `duration_consistency` also omits the `−origin` correction (`container.py:187`, `:190`; divergence Dv-8, design spec `:59`).

**What nonzero-origin bytes therefore produce (base):** a binding that asserts full temporal authority for a source whose origin the producer measured as nonzero and then discarded. Experiment A vs B (§9.1) is the direct demonstration: `media_time_offset=0` vs `125`, identical `dts_ticks=(0,40,80,120)`, identical `pts_ticks`, identical `timebase (1,1000)`, identical declarations — the two temporal bodies differ only in identity fields (`source_sha256`, `source_byte_count`, `source_revision_id`, `evidence_sha256`). The receipt cannot distinguish an origin-zero timeline from a nonzero-origin one, so "authority" is claimed without origin-zero proof. The binding docstring at `:555-559` ("Measure exact temporal identity from the snapshot bytes") is stronger than the body supports.

**Branch drift (BASE vs HEAD):** commit `3779cad05` now reads origin and raises `EDIT_LIST_ORIGIN_NOT_APPLIED` when `origin != 0` — at that commit's HEAD the origin read is `src/vip_fvs/source_snapshot.py:591`, the extended facts type gate `:600`, and the refusal `:602-603` (base-numbering equivalents are not applicable: the statements do not exist at base). This closes the *bind-time* omission but **does not change the evidence payload**: the body is still v1 with no origin field, so a v1 receipt still does not *carry* origin-zero proof — it only attests (implicitly, via the encoding/rebind path) that the producer checked it at bind time. A reader cannot verify origin-zero from the receipt alone; it must re-run `bind_temporal_authority` against retained bytes.

**Retroactive effect of the HEAD fix (measured, §9.2):** a receipt that the base code legally produced for a nonzero-origin source now fails `verify_temporal_authority` with `EDIT_LIST_ORIGIN_NOT_APPLIED`, because verification rebinds (`:668-673`). Historical v1 receipts are therefore *not* predicate-stable across the A-9 fix; see §8.1.

**Authority for the intended rule:** design §8.4 (`docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md:209`, `:216`): no normalization, nonzero origin is a refusal on **both** routes; A-9 (`:430`) resolved strict V1; disposition matrix row A-9 (`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:31`) = `AUTHORIZED_BY_OWNER_APPROVAL`. Route R3 already refuses (`src/gate3/refinement.py:116-121`), which is exactly what base R4 lacked.

## 4. B — the VFR predicate basis

Base predicate (`source_snapshot.py:599-600`):

```
        durations = tuple(b - a for a, b in zip(dts, dts[1:])) + (tail,)
        observed_vfr = len(set(durations)) > 1
```

- `tail` = `measured["tail_duration_ticks"]` (`:587`) = `deltas[-1]` of the `stts` sample deltas (`container.py:187`). The tuple is therefore **all `stts` decode deltas in decode order**, with the appended `tail` restoring the final sample delta that the `dts`-difference window drops. (For a 1-sample stream the tuple is `(tail,)`.)
- Basis is decode order, not presentation. It is immune to `ctts` entirely: composition offsets never enter `durations`.
- Predicate form is exact set-inequality, not the one-tick tolerance used by Route R3's `classify_vfr` (`src/gate3/temporal.py:22-31`, presentation table + mean-span within-one-tick); the two R3/R4 predicates differ in both basis and form (design spec `:182`).

**Spec authority against this basis:** Root-G §3.5 (`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:159-161`): "Variable-frame-rate sources are handled solely by their measured presentation ticks and validated timebase … Reordering (B-frames) is handled by presentation-order fields only; decode-order values are never endpoint authority." Design §8.6 (`:236`) fixes the v2 basis explicitly as `deltas = [b-a for a,b in zip(pts, pts[1:])]` over presentation ticks, excludes `duration_ts`/`tail_duration_ticks` from the basis, calls this a behaviour change to `bind_temporal_authority` and the highest-risk item (Dv-2/A-2).

**Measured divergence (§9.1 cases C/D):**
- C: `sample_deltas=(40,80,40)`, `ctts=(0,0,-40)` → `dts=(0,40,120)`, `pts=(0,40,80)`. v1 durations `(40,80,40)` ⇒ **v1 VFR True**; presentation deltas `(40,40)` ⇒ **presentation CFR**. The binding therefore *requires* `declared_vfr=True` for a presentation-CFR source (or refuses `SNAPSHOT_VFR_DECLARATION_MISMATCH`, `:602-603`).
- D: `sample_deltas=(40,40,40)`, `ctts=(0,40,0)` → `dts=(0,40,80)`, `pts=(0,80,80)`. v1 durations `(40,40,40)` ⇒ **v1 VFR False**; presentation deltas `(80,0)` ⇒ **presentation VFR True**. The binding *accepts* `declared_vfr=False` for a presentation-VFR source.

So the receipt's `declared_vfr` is a caller claim validated against the wrong basis in both directions; a `true` on a v1 receipt is not evidence of presentation VFR.

## 5. C — the reordering predicate

`observed_reordering = pts != dts` (`:601`), where `pts` is the binding's `pts_ticks` = **sorted** presentation enumeration (`container.py:185`, `:195`; extracted at `:583`) and `dts` is decode order (`container.py:174-176`; `:584`). It is a comparison of a sorted sequence to an unsorted one, not a permutation test.

**Detects:** any source whose sorted presentation tick sequence differs from its decode tick sequence — i.e. most genuine B-frame timelines (reorder + shifted timestamps).

**False positive:** a constant composition shift. Experiment F: `ctts=(40,40,40)` → `pts=(40,80,120)`, `dts=(0,40,80)`; sorted presentation ≠ decode ⇒ `observed_reordering=True` although no sample permutation exists. The binding then **refuses** a caller saying `declared_reordering=False` (`SNAPSHOT_REORDERING_DECLARATION_MISMATCH`, `:604-605`).

**False negative:** a genuine reorder whose sorted presentation multiset equals the decode sequence. Experiment E: `dts=(0,40,40)+(40)`-derived `(0,40,80)` with `ctts=(40,-40,0)` → unsorted `pts=(40,0,80)`, sorted `(0,40,80)` == `dts`; `observed_reordering=False`, and the binding **accepts** `declared_reordering=False` — while the parser on the same bytes reports `has_b_frames=1` (`container.py:186` uses the *unsorted* `pts != dts`). So parser and binding disagree about "reordering" on identical bytes: one says B-frames, the receipt says none. That is divergence Dv-3 (design spec `:54` region) and it is `MEASURED` here, not inferred.

**Duplicate presentation ticks:** multiplicity is preserved in `pts_ticks` (D: `(0,80,80)`), so a consumer can still see duplicates; but duplicates are not a classification signal in v1, and the sorted encoding destroys which decode sample carried which presentation tick. Recovering the true reorder from a v1 receipt is impossible.

## 6. D — the nine v2 candidate facts: returned by the parser, dropped by v1

`parse_iso_bmff_timing_bytes` (`container.py:155-201`) already computes all nine; `bind_temporal_authority` retains none (`:607-621`, dataclass `:54-71`). The same list appears at `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/00-run-memo.md:44` and design Dv-4 (`:54`).

| v2 fact | Parser line | How computed | v1 |
|---|---|---|---|
| `nb_frames` | `container.py:197` | `len(pts)` — sample count from `stts` expansion (`:91-95`, `:174-176`) | dropped |
| `duration_ts` | `container.py:190` (from `mdhd` `:87-88`, read `:173`) | `mdhd` duration field, unpacked `>IIII` | dropped |
| `duration_consistency` | `container.py:190` | `"MATCH"` iff `mdhd duration == presentation[-1] + tail`, else `"MISMATCH"`; no `−origin` correction (Dv-8, spec `:59`) | dropped |
| `tail_duration_ticks` | `container.py:187`, exposed `:197` | `deltas[-1]`, last `stts` sample delta | used only inside the VFR tuple (`:599`), not carried |
| `composition_offsets` | `container.py:196`, built `:179` | per-sample signed `ctts` offsets, version 0/1 (`_parse_ctts` `:96-123`) | dropped |
| `has_b_frames` | `container.py:196` (basis `:186`) | `1` iff `tuple(unsorted pts) != tuple(dts)` | dropped — and its basis differs from the receipt's predicate (§5) |
| `presentation_origin_ticks` | `container.py:198` (basis `:188-189`) | single-entry `elst` `media_time`, else `0`; multi/negative refused (`:124-131`) | dropped (§3) |
| `stream_handler` | `container.py:199` (`_parse_hdlr` `:89-90`) | `hdlr` handler bytes decoded ASCII, e.g. `"vide"` | dropped |
| `stream_identity_derivation` | `container.py:200` | identity string from the derivation constants (`:14-15`) | dropped |

Also dropped, though not on the v2 list: `presentation_pts_ticks` (duplicate of `pts_ticks`, `container.py:195`), `pts_equals_dts` (`:197`), `derivation` (`:201`), `source_bytes_sha256` (`:201`, re-derived in the binding instead), `selected_stream_index` (`:200`, re-supplied by the caller). The parser returns ~20 keys; the receipt retains 14 of which 9 are byte-derived.

## 7. E — canonical encoding, digest, and the exact-field-set gate

- Digest input is the body **without** `evidence_sha256` (the field does not exist when `:622-624` runs; `as_evidence` appends it at `:89`).
- `verify_temporal_authority` requires the **exact** set: `required` literal `:646-651`, and `set(evidence) != required → SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` (`:652-653`). Adding *any* field — including a legitimate v2 fact — refuses the receipt. Measured: a valid v1 receipt plus `composition_offsets` refuses `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` (§9.3).
- Type gate (`:654-665`) never requires `schema_version == 1`; a `2` passes it, then rebinding (`:668-673`) compares `binding.as_evidence()` (always `schema_version: 1`, `:608`) against the receipt by canonical JSON equality (`:674-676`) → `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`. Measured: the same valid receipt with `schema_version=2` refuses `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` (§9.3).

**Compatibility consequence (load-bearing).** Two independent gates, not one. Adding v2 fields necessarily breaks the exact-set gate, and bumping `schema_version` necessarily breaks the binding-equality gate. Therefore:
1. a v2 verifier must branch on `schema_version` **before** the set check; extending `required` in place is impossible without refusing every v1 receipt;
2. because verification *rebinds* (`:668-673`), v2 compatibility is not only about fields but about **predicates**: §4 case C is a legitimately bound v1 receipt with `declared_vfr=True` for a presentation-CFR source. A v2 code path that re-derives the presentation predicate inside `bind_temporal_authority` would refuse that historical receipt with `SNAPSHOT_VFR_DECLARATION_MISMATCH`. So a v2 implementation must keep predicate-version-pinned re-derivation for v1 receipts (v1 receipts → DTS predicate; v2 receipts → presentation predicate), or v1 receipts cannot be verified at all;
3. same for the HEAD origin fix (§3.2): predicate-only version pinning is insufficient unless the origin rule is also versioned per receipt schema.

## 8. F — what keeps historical v1 evidence valid

### 8.1 Store-side retention (byte durability)

- Module contract: "Successful snapshots are durable evidence inputs and are never automatically expired or evicted." (`source_snapshot.py:1-6`).
- Manifest records `retention: "retain_while_evidence_replayable"` (`:419`), equality-verified on every verify (`:529`).
- No TTL/eviction code path exists: grep for `evict|unlink|expire` finds the docstring `:4` and only failure/staging cleanup (`:183`, `:197`, `:482`).
- `verify()` is called at `:560` and again at `:606` before the binding is returned, and enforces directory mode `0o700` (`:499-500`), file mode `0o400` (`:506-507`), source digest+count (`:508`, `:522-523`), manifest-file digest (`:509`, `:524-525`), manifest field equality including `source_revision_id` (`:535`) and `snapshot_id` (`:538`), and manifest content digest (`:540-545`).

So a v1 receipt stays replayable as long as (a) retained bytes and manifest are unmodified, and (b) the producer/verifier code path that produced it is retained.

### 8.2 Code-side validity — the part that is *not* durably retained

Because `verify_temporal_authority` recomputes rather than merely checks a signature (`:668-676`), a receipt's validity is a function of the **current** code, not only of retained bytes. Two measured consequences on this branch:

1. The HEAD A-9 origin fix (`3779cad05`) retroactively refuses a pre-fix receipt for a nonzero-origin source: `EDIT_LIST_ORIGIN_NOT_APPLIED` from `verify_temporal_authority` (§9.2). The bytes are retained and unmodified; the receipt is now unverifiable.
2. The v2 VFR-basis correction (A-2/IT-2) will likewise retroactively refuse v1 receipts whose declarations were validated on the DTS basis if the predicate is changed in place (§7.2, case C).

Therefore "historical v1 evidence remains valid" requires an explicit **dual-version verification path** (design A-3 `:424`: "v1 evidence remains verifiable"; plan `docs/superpowers/plans/2026-10-25-g3-cprime-v1-temporal-authority-implementation.md:18`, `:70`) — schema-version-branched field sets *and* predicate/origin-rule branching. That path does not exist at base or HEAD; today validity is preserved only by not changing the code. Disposition: `NOT_OBSERVED` for any automated guarantee; the guarantee is process-level (documents pinning v1 behavior: `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py`, `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`).

## 9. Experiment (synthetic, read-only, /tmp only)

Harness: `gate3.fixturegen.build_mp4` (synthetic ISO-BMFF; `src/gate3/fixturegen.py:66-72`) → `SourceSnapshotStore.capture` (digest-bound) → `bind_temporal_authority` / `parse_iso_bmff_timing_bytes`. Run from worktree root with:

```
PYTHONPATH=src:experiments:scripts ../../.venv/bin/python /private/tmp/g3-v1-audit-experiment.py
```

Scratch roots `/private/tmp/g3-v1-audit/{work,work2,work3}`; no fixture was written into the repository. A first attempt placed the script inside the store root, and `SourceSnapshotStore` refused the path (`SNAPSHOT_ROOT_PATH_SUBSTITUTED`, because `/tmp` is a symlink to `/private/tmp` on macOS); every store below therefore uses the resolved `/private/tmp` path. No ffprobe, network, model, or real media involved.

### 9.1 Case matrix (all values `MEASURED` on the synthetic bytes shown)

Common: `media_timescale=1000`.

| Case | `sample_deltas` | `ctts_offsets` | `media_time_offset` | `dts` | `pts` (parser, sorted) | v1 durations | v1 VFR | presentation deltas → VFR | v1 reorder | parser `has_b_frames` | `duration_ts`/consistency | binding verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | `(40,40,40,40)` | none | 0 | `(0,40,80,120)` | `(0,40,80,120)` | `(40,40,40,40)` | False | `(40,40,40)` → False | False | 0 | 160/MATCH | binds `declared_vfr=False, declared_reordering=False` |
| B | `(40,40,40,40)` | none | **125** | `(0,40,80,120)` | `(0,40,80,120)` | `(40,40,40,40)` | False | `(40,40,40)` → False | False | 0 | 160/MATCH | **base: binds**, body identical to A modulo identity fields; **HEAD: refuses `EDIT_LIST_ORIGIN_NOT_APPLIED`** |
| C | `(40,80,40)` | `(0,0,-40)` | 0 | `(0,40,120)` | `(0,40,80)` | `(40,80,40)` | **True** | `(40,40)` → **False** | True | 1 | 160/**MISMATCH** | binds only with `declared_vfr=True` |
| D | `(40,40,40)` | `(0,40,0)` | 0 | `(0,40,80)` | `(0,80,80)` | `(40,40,40)` | **False** | `(80,0)` → **True** | True | 1 | 120/MATCH | binds with `declared_vfr=False` (wrong basis); accepts duplicate ticks |
| E | `(40,40,40)` | `(40,-40,0)` | 0 | `(0,40,80)` | `(0,40,80)` (unsorted `(40,0,80)`) | `(40,40,40)` | False | `(40,40)` → False | **False (miss)** | **1** | 120/MATCH | binds `declared_reordering=False`; parser says B-frames |
| F | `(40,40,40)` | `(40,40,40)` | 0 | `(0,40,80)` | `(40,80,120)` | `(40,40,40)` | False | `(40,40)` → False | **True (false positive)** | 1 | 120/**MISMATCH** | **refuses** `declared_reordering=False` → `SNAPSHOT_REORDERING_DECLARATION_MISMATCH` |

Byte digests (sha256, for reproducibility):

- A: `4b3e097da7261dd9c29f25720caae750fbf1f54226a59b7a7f6a1923935339a6`, 482 bytes
- B: `3ef80c5e8b1ceb71ab1bb33b5d9625d77af4f9690af5906a09cbc4292ad1f124`, 518 bytes
- C: `cfa25a6f035c504f9df06ac838515687e95ac24258aca3863d17044bfa34b82e`, 526 bytes
- D: `7fe06409bddfaac757431349d8e846f5c9eb6db23d840191e01de7266f71ea10`, 510 bytes
- E: `d6f907d847e7407b5d862323b083edd26e9464c9cf24f55da4affb0da680f21d`, 510 bytes
- F: `1847b9a2e023bf7a21cbf35a199a284b649a98e46c4988504be2416aa182a4eb`, 510 bytes

Recorded v1 body for A (`evidence_sha256` `dc71088ec2284ede9c7271a7dc2f0dd362eb67f014b92d38cb025c945d2a946a`):

```json
{"declared_reordering":false,"declared_vfr":false,"dts_ticks":[0,40,80,120],
 "evidence_sha256":"dc71088e…","pts_ticks":[0,40,80,120],"schema_version":1,
 "selected_stream_index":0,"source_byte_count":482,
 "source_revision_id":"revision:A_origin0_cfr","stream_count":1,
 "timebase":{"den":1000,"num":1}}
```

Recorded v1 body for B (`evidence_sha256` `64518e34a70d5e7f0b795034ca8530fa554ab915c519c48df1ef85370cd21888`) is identical except `source_sha256`, `source_byte_count`, `source_revision_id`, `evidence_sha256`. **No origin field exists**, although the parser measured 125 (`container.py:198`). This is the §3 demonstration.

### 9.2 HEAD rerun: A-9 fix closes bind-time gap but invalidates pre-fix receipts

```
HEAD origin125 bind: REFUSED EDIT_LIST_ORIGIN_NOT_APPLIED
pre-fix origin125 receipt verify on HEAD: REFUSED EDIT_LIST_ORIGIN_NOT_APPLIED
```

(The hand-built pre-fix receipt was the exact 14-field v1 body with a correct canonical digest; it was legal at base, since base never read the origin.)

### 9.3 Digest / field-set gate

```
V1_ROUNDTRIP OK
v1 receipt + composition_offsets            -> SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID
v1 receipt with schema_version=2 (same 14)  -> SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH
```

All three outcomes are `MEASURED`, not inferred from reading the gates.

## 10. Producer gaps traceable to Owner-resolved authority

1. **VFR basis (Dv-2 / A-2).** `source_snapshot.py:599-600` derives VFR from decode deltas+tail. Authority: design §17 A-2 `:423`; design §8.6 `:236` (presentation basis is the required correction, highest-risk item); Root-G §3.5 `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:159-161`; disposition matrix A-2 `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:24` = `AUTHORIZED_BY_PREEXISTING_AUTHORITY`, "current predicate is the nonconforming predicate". Measured divergence now captured by C/D (§9.1), so the "capture RED first" condition in that row is satisfied.
2. **Edit-list origin (Dv-1/Dv-7 / A-9).** Base binding omits the origin entirely (`source_snapshot.py:583-587`, body `:607-621`). Authority: design §8.4 `:209`, `:216` (refusal on both routes, no normalization); A-9 `:430`; matrix A-9 `:31` = `AUTHORIZED_BY_OWNER_APPROVAL` (strict V1). HEAD `3779cad05` implements the bind-time refusal, but the receipt schema still carries no origin, and the refusal is not versioned per receipt (§8.1 item 1) — that residual is `OWNER-AUTHORITY-ADJACENT`, not resolved by A-9 alone.
3. **Dropped v2 facts / evidence schema (Dv-4/Dv-5 / A-3).** Nine measured facts survive in the parser (`container.py:190-201`) and are dropped by the binding (`source_snapshot.py:607-621`). Authority: design A-3 `:424` and matrix A-3 `:25` = **PENDING** (contract owner, evidence-schema); IT-1 `:36` blocked on A-3. Until A-3 is dispositioned, carrying any of the nine would violate the exact-set gate (§7) and must not be done by editing the `required` set in place.

## 11. Open questions / NOT_OBSERVED

- No product caller exercises `bind_temporal_authority`/`verify_temporal_authority` in `src/` (run memo `01-refinement-composition-map.md:15`); whether any persisted receipt exists outside tests is `NOT_OBSERVED`.
- Whether any historical v1 receipt was produced from a nonzero-origin source (i.e. whether the retroactive invalidation in §9.2 has real victims outside this scratch experiment) is `NOT_OBSERVED`; no snapshot store enumeration was performed (would require reading retained evidence bytes, outside this task's scope).
- `_parse_elst` admits only a single-entry list; real `ffmpeg` output with `-avoid_negative_ts`/B-frames may carry multi-entry edit lists, which refuse at parse time (`container.py:128`) rather than at the origin gate. Frequency in the archive: `NOT_OBSERVED`.
- Cross-route (R3 `classify_vfr` vs R4 binding) predicate agreement was not executed here; only the code-level basis difference is established (`src/gate3/temporal.py:22-31` vs `source_snapshot.py:599-600`).
