# IT-8 provenance handoff — can the A-3 evidence contract supply the three facts as MEASURED?

Status: analysis only; read-only lane. This document authorizes nothing.
Task: shared `task-3` (wave `2026-10-25-g3-temporal-binding-wave3`).
Worktree: `.worktrees/g3-temporal-binding-wave3`; branch `implementation/g3-temporal-binding-wave3-20261025`;
base `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`; HEAD at time of analysis `b790488aa36cab2f0fa5a7ea00c9efda0779ba80`
(2 wave commits ahead: `3779cad05` A-9 strict-V1 origin refusal, `b790488aa` IT-2 RED evidence). ffprobe 9.0.2.
This lane did not re-run the suite; test counts below are cited from commits, not observed here (`NOT_OBSERVED` by this lane).
The strict IT-8 patch referenced by the IT-7/IT-8 parked memo (`/tmp/g3it8-strict-provenance.diff`) is not re-observed here.

## Verdict

**YES for measurement capability, NO for shipping today.**

1. The facts IT-8's strict guard demands (`source_bytes_sha256`, `stream_index`, `media_timescale`) **can** be supplied as
   genuinely **MEASURED** facts — but never by the canonical FFprobe probe artifact, and not by any field the proposed v2
   binding adds. Two existing measurement surfaces already produce all three from container bytes:
   - `SourceSnapshotStore.bind_temporal_authority` (`src/vip_fvs/source_snapshot.py:547`) measures them from
     digest-verified retained snapshot bytes via `parse_iso_bmff_timing_bytes` (`src/gate3/container.py:155`);
   - `gate3.refinement.refine(..., container_path=...)` already re-reads the named container bytes
     (`src/gate3/refinement.py:56-100`, parse at `:66-68`) and emits them in the refinement's `byte_authority`
     binding (`src/gate3/refinement.py:581-590`).
2. The **v1** binding supplies **all three**, under different key names; the **proposed v2** binding supplies **none of the
   three** (its add list is `nb_frames`, `duration_ts`, `duration_consistency`, `tail_duration_ticks`,
   `composition_offsets`, `has_b_frames`, `presentation_origin_ticks`, `stream_handler`,
   `stream_identity_derivation` — design §15 IT-1). v2's only relevance here is A-7: `stream_identity_derivation` and
   `stream_handler` can *document* which namespace a stream index inhabits, but v2 as specified still asserts no
   correspondence between an FFprobe global stream index and an ISO-BMFF `trak` ordinal.
3. Shipping is blocked by a **shape/persistence/namespace decision**, not by measurement capability: A-3 (c) PENDING,
   plus A-1 (c) if the parse is placed in `real_source_service.py`, plus A-7 (c) for the stream namespace. A-11 (b)
   authorizes the refusal half only, and that exact refusal is what turns the 4 real end-to-end chains red. IT-8 remains
   PARKED_BLOCKED.

Per-field classification:

| strict-guard fact | v1 binding key (`source_snapshot.py:614-632`) | class | proposed v2 binding | class |
|---|---|---|---|---|
| `source_bytes_sha256` | `source_sha256` | **MEASURED** — parser digest of retained snapshot bytes, asserted equal to `snapshot.sha256` (`:582`); store re-hashes the retained file (`:508-522`) | adds nothing for this fact | MEASURED (unchanged) |
| `stream_index` | `selected_stream_index` | **MEASURED but wrong namespace** — the parser's value is the all-`trak` ordinal (`container.py:166-172`, returned as `"stream_index": traks_index` `:198`); v1 asserts `measured["stream_index"] == selected_stream_index` (`:584`) | adds `stream_handler`, `stream_identity_derivation` (`container.py:199-200`) | MEASURED, namespace now *declared* (A-7) but still not cross-checked against FFprobe |
| `media_timescale` | `timebase.den` with `timebase.num` pinned to `1` (`:623`) | **MEASURED** — `mdhd.timescale` (`container.py:173`) | adds nothing for this fact | MEASURED (unchanged) |

Classes in plain terms:
- **MEASURED**: recomputed from bytes held under digest custody (`source_snapshot.py:574-584`) or from the container bytes
  the refinement record names (`refinement.py:56-100`, `:581-590`).
- **DECLARED**: FFprobe assertions — the probe artifact payload (`real_source_probe.py:163-167`) and
  `_probe_source` (`real_preview_verifier.py:147-163`) yield `streams[0]["index"]` / `streams[0]["time_base"]`; the
  fixture producer then overwrites the refinement's `timebase` and `selected_stream_index` from that FFprobe binding
  (`src/vip_fvs/cli.py:301-302`), so those two keys in a fixture `refinement.json` are DECLARED even though the same
  record's measured `time_base` / `stream_index` fields (`refinement.py:612-616`) are MEASURED.
- **NOT_OBSERVED**: a source-bytes digest inside the persisted canonical probe artifact. That artifact is the raw
  FFprobe JSON (`real_source_probe.py:198-206`), so it has no `source_bytes_sha256`, no top-level
  `media_timescale`, and no container `stream_index`.

**A-7 namespace problem (must not be resolved by equal integers).** `parse_iso_bmff_timing_bytes` enumerates every
`trak` and returns the selected one's ordinal among all traks (`container.py:166-172`); FFprobe's `streams[i].index` is a
global stream index across all stream types. The two integer spaces can coincide by construction (the generated fixture
has one video trak at ordinal 0 and FFprobe index 0), but nothing proves they name the same physical stream. v1 only
asserts that the caller's selector equals the parser's ordinal (`:584`), i.e. it proves *the selector was a valid trak
ordinal*, not *the selector was FFprobe index N*. Under A-7 (c) PENDING the interim rule is refusal only — never accept
an unproven stream mapping.

## Producing component

**Route A (snapshot binding).** `SourceSnapshotStore.bind_temporal_authority` (`src/vip_fvs/source_snapshot.py:547-645`)
with `VerifiedSourceTemporalBinding.as_evidence()` (`:73-86`). It recomputes from the retained snapshot bytes it re-reads
(`:570`) after `self.verify(snapshot)` (`:560`) and a bounds pass (`:573`), then parses (`:574-576`), then checks the
parser digest against `snapshot.sha256` (`:582`) and the stream ordinal (`:584`), validates timescale/stream_count/tail/
origin (`:597-601`), and refuses a nonzero `elst.media_time` as `EDIT_LIST_ORIGIN_NOT_APPLIED` (`:603`, A-9 commit
`3779cad05`).
- Product callers: **none** (`grep -rn bind_temporal_authority src/` → only `source_snapshot.py`; all other hits are
  tests). The binding is currently test-only evidence.
- It requires a live `VerifiedSourceSnapshot` and the store root/limits (`SourceSnapshotStore.__init__:279-315`).
  `prepare_real_source` is the only pipeline stage holding one (`src/vip_fvs/real_source_service.py:476-489`, returned at
  `:683`), and it already hands `snapshot.as_evidence()` to the probe and refinement adapter (`:494`, `:551`). There is
  **no** reader that rebuilds a `VerifiedSourceSnapshot` from persisted `snapshot` evidence (`NOT_OBSERVED`); only
  `verify_snapshot_evidence` shape/digest validation exists (`source_snapshot.py:687`, used at
  `real_receipt.py:118-122`, `review_bundle.py:146-149`).
- Root G §3.4 compatibility: **cannot be called from `real_source_service.py`** — `bind_temporal_authority` calls
  `parse_iso_bmff_timing_bytes` (`:574`), and Root G §3.4 (`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:145-159`)
  forbids Root G from calling `parse_iso_bmff_timing` "or any other container parser" in that module. That is A-1 (c)
  PENDING. Calling it from `cli.py` or the preview verifier is **not** a §3.4 violation textually, but at preview time
  neither producer has a snapshot or store root: `_preview_real` (`src/vip_fvs/cli.py:38-90`) takes `--source`/`--plan`
  only, and `_preview_fixture` (`cli.py:202`) never constructs a snapshot store at all. So Route A is not callable from
  the preview producer path today without new plumbing (producer/CLI change; A-3 scope).

**Route B (existing refinement byte authority).** `gate3.refinement.refine(..., container_path=...)` is **already called
by both producers**: fixture `cli.py:269-283` (`container_path=str(source)`) and the REAL adapter
`real_source_service.py:541-552` → `refine_retrieval_candidate` (`src/vip_fvs/refinement_adapter.py:256-305`) →
`refine_requested_candidate`/`refine`. `_resolve_byte_authority` re-reads the named bytes and parses them
(`refinement.py:56-100`, parse `:66-68`), then builds
`binding={"check":..., "derivation":..., "source_bytes_sha256": ..., "measured_stream_index": ..., "media_timescale": ...,
"nb_frames": ..., "pts_ticks": [...], "ordinal_space": ..., "has_b_frames": ..., "pts_equals_dts": ...,
"dts_evidence_required": ..., "composition_offsets": [...], "dts_ticks": [...], "byte_authority": {...}, "origin": {...}}`
(`refinement.py:581-607`), and the record itself carries `"source_content_digest": facts["source_bytes_sha256"]`,
`"stream_index": facts["stream_index"]`, `"time_base": {...}` (`:612-616`). In the REAL chain the byte-authority entry
also carries the full `snapshot_evidence` (`refinement.py:591-592`, fed from `real_source_service.py:551`); in the
fixture chain it does not (no snapshot exists there).
- This route satisfies Root G §3.4 because the measurement already happened inside the frozen Gate-3 producer; no new
  container parse is introduced anywhere. It is digest-covered by Gate-3's `assert_evidence_digest`
  (`src/gate3/authority.py:279-285`) and pinned by the plan (`real_plan.py:265-266`, `:308-309`).
- The three facts are therefore **already measured and persisted today** in `refinement.json` — the verifier simply
  never looks at them: it prefers `source_probe_artifact_ref` (`real_preview_verifier.py:369`), which points at the raw
  FFprobe artifact.

## Field ownership

| item | creation owner | verification owner at consumption | today |
|---|---|---|---|
| bytes digest | Gate-3 container parser (`container.py:201`); snapshot store custody (`source_snapshot.py:508-522`) | snapshot binding (`:582`) / refinement binding (`refinement.py:90-95` for stream, `is_binding_eligible` `:461` for bytes) | only Gate-3 refinement replay checks it; preview verifier does not |
| stream index | parser = trak ordinal (`container.py:166-172`); FFprobe = global index (`real_source_probe.py:163-167`) | `bind_temporal_authority` ordinal equality (`:581-584`); refinement `_resolve_byte_authority` stream check (`refinement.py:90-95`) | A-7 unresolved (c) |
| media timescale | parser `mdhd.timescale` (`container.py:188`); FFprobe `time_base` (`real_source_probe.py:192`) | binding normalizes `1/timescale` (`source_snapshot.py:623`); verifier compares to plan `timebase.den` (`:367`) | verifier's evidence-level check is vacuous (`:377-378`) |
| persistence/reference of a provenance evidence object | VIP producer (`real_source_service.py` / `cli.py`) | nobody today | **not implemented**; A-3 PENDING |
| refusal code ownership | `real_preview_verifier.py` (IT-8 scope) | same | vacuous now; strict patch preserved in parked memo |

## Source identity

Digest chain actually present in code:

1. `authorization.source_sha256` is pinned into the plan and re-derived by `_authority_from_plan`
   (`real_preview_verifier.py:53-92`).
2. Snapshot capture binds the authorized bytes: `capture(..., expected_sha256=...)` (`source_snapshot.py:337-344`);
   `verify()` re-opens the retained file and compares `digest != snapshot.sha256 or source_count != snapshot.byte_count`
   (`:508-522`), plus manifest digest/identity (`:526-545`).
3. Parser output `source_bytes_sha256 = sha256(raw)` (`container.py:201`) is asserted equal to the snapshot digest
   (`source_snapshot.py:582`) — so the binding's `source_sha256` is the digest of the exact retained bytes.
4. The binding evidence body carries `snapshot_manifest_sha256` and `source_sha256` and is identified by
   `evidence_sha256` over the canonical body (`:614-632`).
5. Probe side: `probe_real_source` hashes the source before, during and after probe publication
   (`real_source_probe.py:158`, `:194-196`, `:209-211`), sets `probe_digest = sha256(canonical ffprobe payload + "\n")`
   (`:198-199`), and `prepare_real_source` refuses unless `probe.source_path == snapshot.snapshot_path`,
   `probe.source_sha256 == snapshot.sha256`, byte count, locator and `snapshot_evidence` all agree
   (`real_source_service.py:500-505`, `SOURCE_PROBE_SNAPSHOT_BINDING_MISMATCH`).
6. The verifier re-hashes the artifact file bytes against `refinement["source_probe_digest"]`
   (`real_preview_verifier.py:101-102`, `EVIDENCE_DIGEST_MISMATCH`) — but only the *payload* bytes; the source digest
   is not inside that payload.

So the chain is **not** a literal equality `snapshot_sha256 == parser source_bytes_sha256 == probe artifact digest`.
The first two are the same source-bytes digest; the probe artifact digest is a payload digest. They meet only through
(a) `real_source_service.py:500-505` at production time, and (b) the plan/authorization digest pins at consumption
time. If a temporal-binding evidence object is planted, the only closure the verifier can add today is comparing its
`source_sha256` to `auth_values["source_sha256"]` (`SOURCE_DIGEST_MISMATCH`, `:373-374`) plus the `evidence_sha256`/
snapshot-manifest bindings; a full re-measurement would require the store root and a re-bind (A-12/IT-5 territory).

## Serialization

**(a) v1 temporal binding evidence object.** Exact 14-key canonical shape (from `bind_temporal_authority:614-625` and
`as_evidence:73-86`), JSON lists for tick tuples:

```json
{"schema_version":1,"snapshot_id":"<snapshot dir name>","snapshot_manifest_sha256":"<64 hex>",
 "source_revision_id":"<str>","source_sha256":"<64 hex>","source_byte_count":<int>,
 "selected_stream_index":<int>,"stream_count":<int>,"timebase":{"num":1,"den":<media_timescale>},
 "pts_ticks":[...],"dts_ticks":[...],"declared_vfr":<bool>,"declared_reordering":<bool>,
 "evidence_sha256":"<64 hex>"}
```

`evidence_sha256 = sha256(json.dumps(body_without_evidence_sha256, sort_keys=True, separators=(",",":"),
ensure_ascii=False))` (`:629-632`). Refusal codes when the object is absent/malformed at consumption:
`SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` (exact key set, missing *or extra* key — `verify_temporal_authority:649-658`),
`SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID` (`:661-670`), `SNAPSHOT_TEMPORAL_EVIDENCE_DECLARATION_INVALID` (`:671-672`),
`SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` (recomputed canonical body differs, `:677-685`). Binding-time codes:
`SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`, `SNAPSHOT_TEMPORAL_DIGEST_MISMATCH`, `SNAPSHOT_TEMPORAL_STREAM_MISMATCH`,
`SNAPSHOT_TEMPORAL_FACTS_INVALID`, `SNAPSHOT_DECODE_TIMESTAMPS_INVALID`, `SNAPSHOT_VFR_DECLARATION_MISMATCH`,
`SNAPSHOT_REORDERING_DECLARATION_MISMATCH`, `EDIT_LIST_ORIGIN_NOT_APPLIED` (`:578-605`).

**(b) refinement byte-authority binding** (already persisted, no `schema_version` field — `NOT_OBSERVED`):
`validation_results[].binding` = `{"check":"...","derivation":"named_bytes_remeasured|measurement_artifact",
"source_bytes_sha256":"<64 hex>","measured_stream_index":<int>,"media_timescale":<int>,"nb_frames":<int>,
"pts_ticks":[...],"ordinal_space":<bool>,"has_b_frames":<int>,"pts_equals_dts":<bool>,"dts_evidence_required":<bool>,
"composition_offsets":[...],"dts_ticks":[...],"byte_authority":{"container_path":...,
"measurement_artifact_path":...,"selected_stream_index":<int>[, "snapshot_evidence":{...}]},
[ "request_identity":{...},] "origin":{"kind":...,"ref":...}}` (`refinement.py:581-607`); record-level
`"source_content_digest"`, `"stream_index"`, `"time_base"` at `:612-616`.

There is **no** refusal code in `real_preview_verifier.py` today for "temporal binding evidence object absent" — the
STREAM/TIMEBASE/DIGEST mismatches exist, but absence is silently skipped (`:373`, `:375`, `:377`). The strict IT-8 patch
used `SOURCE_PTS_EVIDENCE_INVALID` for absence.

## Proof of measurement (what a consumer can actually recompute; no trust in producer strings)

- Snapshot route, the only complete proof: `SourceSnapshotStore.verify(snapshot)` re-reads and re-hashes the retained
  bytes and manifest (`source_snapshot.py:492-545`), then `bind_temporal_authority` re-reads the same bytes and
  re-parses them (`:570-584`), and `verify_temporal_authority` compares the canonical RECOMPUTED evidence body against the
  supplied object and returns a fresh `VerifiedSourceTemporalBinding` (`:649-685`). Every producer-supplied number is
  discarded; only byte-derived values are returned.
- Refinement route: `gate3.refinement.is_binding_eligible(record)` (`:461`) re-resolves the declared byte source
  (`byte_authority`) and re-measures it (`refinement.py:60-100`, replay path `:350-368`), and
  `assert_evidence_digest(RECORD_KIND_REFINEMENT, record)` (`authority.py:279-285`) recomputes the record identity. This
  is available to any consumer willing to import `gate3`.
- What the preview verifier does today is **not** a measurement: `_probe_source` (`real_preview_verifier.py:147-163`)
  re-runs only `-show_streams -show_format` and returns `streams[0]["index"]`/`time_base`; the "independent" PTS set is
  re-read from the *same producer artifact* through `_evidence_facts` and only compared by digest. Independence is
  digest-level, not a second measurement (matrix M5).
- Consequence: simply requiring the three numbers to exist in a planted JSON proves *existence + digest binding*, not
  measurement at consumption. For IT-8's stated RED ("canonical probe payload silently passes") that is sufficient; it
  is not sufficient to claim the numbers were re-measured in the verifier.

## Consumer verification + refusal matrix

Rows are per missing/mismatched field. Codes are the exact literals at HEAD in `src/vip_fvs/real_preview_verifier.py`
unless a file is named.

| condition | code | source |
|---|---|---|
| evidence artifact path absent from refinement | `SOURCE_PTS_EVIDENCE_REQUIRED` | `:370-371` |
| evidence file unreadable / not JSON / not a mapping | `SOURCE_PTS_EVIDENCE_INVALID` | `:99-106` |
| evidence file bytes ≠ pinned digest | `EVIDENCE_DIGEST_MISMATCH` | `:101-102` |
| payload has top-level `pts_ticks` list but no `stream_index` (or it mismatches) | `SOURCE_PTS_EVIDENCE_INVALID` | `:111-115` |
| payload yields no measurable PTS at all | `SOURCE_PTS_EVIDENCE_INVALID` | `:142-143` |
| `source_bytes_sha256` missing | today: silently skipped; strict IT-8 patch: `SOURCE_PTS_EVIDENCE_INVALID` | `:373` / parked patch |
| `source_bytes_sha256` present but ≠ `auth_values["source_sha256"]` | `SOURCE_DIGEST_MISMATCH` | `:373-374` (also `:430`, `:432`) |
| `stream_index` missing | today: silently skipped; strict patch: `SOURCE_PTS_EVIDENCE_INVALID` | `:375` / parked patch |
| `stream_index` present but ≠ refinement `selected_stream_index` | `STREAM_MISMATCH` | `:375-376` |
| `media_timescale` missing | today: silently skipped; strict patch: `SOURCE_PTS_EVIDENCE_INVALID` | `:377` / parked patch |
| `media_timescale` present but ≠ plan `timebase.den` | `TIMEBASE_MISMATCH` | `:377-378` |
| re-probed FFprobe stream ≠ refinement stream | `STREAM_MISMATCH` | `:384` |
| producer artifact `selected_stream_index` ≠ re-probed stream | `PRODUCER_STREAM_MISMATCH` | `:386` |
| re-probed FFprobe timebase ≠ plan timebase string | `TIMEBASE_MISMATCH` | `:388` |
| artifact interval endpoint not in measured PTS | `PTS_NOT_MEASURED` / `STREAM_TAIL_NOT_SUPPORTED` | `:391-400` |
| binding-evidence route instead of probe route, absent `pts_ticks` at top level | `SOURCE_PTS_EVIDENCE_INVALID` (fails before any 3-field check) | `:142-143` |

Handoff-critical detail: planting the v1 binding object (or the refinement record) as `source_probe_artifact_ref`
**without** a verifier-side extraction change fails at `_evidence_facts` (no top-level `pts_ticks` in the v1 object — it
has `pts_ticks`, actually, but no `stream_index` key, so `:112-115` fires; the refinement record has neither top-level
`pts_ticks` nor frame/packet rows, so `:142-143` fires). Either the verifier gains an extraction branch for the chosen
object (IT-8 scope) or the producer plants a probe-shaped object carrying all four keys.

## Historical compatibility

- **v1 temporal binding evidence**: `verify_temporal_authority` requires the exact 14-key set, so adding v2 keys to the
  same object makes v1 evidence unverifiable (`SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID`). Design §13(2) requires
  dual-version verification (v1 accepted, v2 accepted, mixed refused); that dual acceptance is **not implemented**
  (`NOT_OBSERVED`).
- **v1 preview evidence (all already-recorded refinement + canonical probe artifacts)**: none carries the three fields,
  so the strict IT-8 guard refuses them with `SOURCE_PTS_EVIDENCE_INVALID` — exactly the 4 e2e chains. A grandfathering
  rule ("v1 evidence without the fields still passes") would keep the guard vacuous, which is the defect Dv-10 IT-8
  exists to remove; rewriting the 4 tests to expect refusal was already rejected as documenting a product regression as
  intent (IT-7/IT-8 parked memo).
- **v1 temporal receipts**: `real_receipt.py:206` selects `SCHEMA_V1`/`SCHEMA_V2` by presence of `source.snapshot`, and
  the snapshot projection is verified with `verify_snapshot_evidence` (`:118-122`). Any new required field must be
  additive and re-verified at consumption (A-12); no silent schema upgrade. The A-9 commit (`3779cad05`) is the
  precedent to follow: a refusal with the v1 payload/schema_version unchanged.
- No producer today persists a canonical JSON file of the v1 binding; adding one is a new artifact, not an upgrade of an
  existing one (`NOT_OBSERVED` for any existing reference to such a file).

## Blast radius and acceptance

A future IT-8 implementation, **after** disposition, would touch:

1. `src/vip_fvs/real_preview_verifier.py` — mandatory: non-vacuous guard plus extraction of the three facts from whichever
   evidence object A-3 selects (IT-8 write scope per design §15).
2. One producer of the reference/digest: `src/vip_fvs/cli.py` (`_preview_real:38-90`, `_preview_fixture:202-306`) and/or
   `src/vip_fvs/real_source_service.py` (`:541-552` adapter input, `:609-610` provenance attach). The latter is blocked by
   Root G §3.4 / A-1 (c) if the measurement is performed inside it.
3. `src/vip_fvs/real_plan.py` (`:265-266`, `:308-309`) if the plan/refinement must pin a new evidence ref + digest.
4. `src/vip_fvs/source_snapshot.py` only if the snapshot-binding route is chosen (v2 body under A-3, and a persisted
   evidence → `VerifiedSourceSnapshot` loader, which does not exist today).
5. `src/vip_fvs/real_preview_receipt.py` / `real_receipt.py` only if the reference is surfaced in receipts.

Tests that must stay green (not be rewritten):

- `tests/vip_fvs/integration/test_preview_fixture_cli.py:85 test_preview_fixture_end_to_end_pass`
- `tests/vip_fvs/integration/test_preview_fixture_cli.py:169 test_preview_fixture_refuses_second_run_output_overwrite`
- `tests/vip_fvs/integration/test_real_preview_cli.py:53 test_public_preview_real_executes_full_generated_fixture_chain`
- `tests/vip_fvs/integration/test_real_preview_cli.py:57 test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch`
- plus the pinned snapshot-temporal suite (`tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py`,
  `test_source_snapshot_temporal_refusals.py`, `test_source_snapshot_temporal_origin_refusal.py`, `test_source_snapshot_provenance_hardening.py`,
  `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py`,
  `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`) must not lose meaning (design §13(2)).

**Required producer change** so the 4 tests pass without weakening preview behavior: persist and reference an evidence
object that (i) contains the source-bytes digest, the selected stream index, and the media timescale as measured values,
(ii) is referenced from the plan/refinement with its digest pinned, and (iii) is accepted by the verifier with an explicit
extraction rule. For the REAL chain the cheapest measured carrier is the refinement `byte_authority` binding plus
`snapshot_evidence` (already produced, `refinement.py:581-592`); for the fixture chain it is the same binding (already
produced, no snapshot) — but `_preview_fixture` does not create a snapshot, so the fixture path can only supply the
container-measured values, not the snapshot custody link.

Authorization status of that producer change: **NOT authorized today.** The evidence shape/persistence is A-3 (c) PENDING
(contract owner); performing the parse inside `real_source_service.py` is A-1 (c) PENDING; the stream namespace is A-7 (c)
PENDING; deriving the facts inside the verifier is A-11 (c). Only the refusal subset is authorized (A-11 (b), IT-8 (b)),
and it cannot be green while the 4 chains remain v1 producers. This analysis finds **no** authorized-today path that
keeps the 4 tests green without either weakening the guard or silently upgrading v1 evidence.

## Explicit non-claims

This document does **not**:
- authorize the A-3 v2 evidence schema, dual-version verification, A-1 composition location, A-7 stream-index mapping,
  or A-11 verifier-side derivation;
- authorize editing `src/gate3/container.py`, `src/gate3/refinement.py`, or `src/gate3/temporal.py` (design §13(7)), or
  calling any container parser from `real_source_service.py` or from the preview verifier;
- authorize changing, relaxing, or rewriting the 4 named tests, or grandfathering v1 preview evidence;
- claim an ISO-BMFF `trak` ordinal equals an FFprobe global stream index, or that the fixture's equal `0` values prove
  that correspondence (A-7 open);
- claim the canonical FFprobe probe artifact can supply `source_bytes_sha256`/`stream_index`/`media_timescale` — it
  cannot by construction (`real_source_probe.py:198-206`);
- claim a consumer re-measurement exists today: the preview verifier's independence is digest-level only;
- promote any Gate, production export, or real-media/provider/model scope;
- edit source/tests/AGENTS or create commits — this lane wrote only this document.
