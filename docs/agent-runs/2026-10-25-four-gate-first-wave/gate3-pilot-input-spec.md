# Gate 3 — Bounded V1 Real-Media Pilot Input Specification and Production-Export Limitations

**Scope:** G3.2.1 (+ the G3.2.2/G3.3/G3.4/G3.5 boundaries it must not cross). Specification only — no media opened, no model loaded, no provider call, no export executed.
**Baseline:** this worktree, base `fe2e5352a284f0ce39012eb42f062cd3a47681e2` (branch `implementation/g3-editing-qc-fvs-20261025`).
**Status:** `SPECIFIED_NOT_OBSERVED` — every claim below is a reading of committed code/WBS text; no authentic source, preview, or export exists.

Non-negotiable invariants carried into this spec:

- Technical QC `PASS` never implies `production_eligible=True` or `export_eligible=True` (`src/vip_fvs/real_preview_qc.py:11-29`, `src/vip_fvs/real_preview_receipt.py:22-24`).
- `NOT_OBSERVED` is an availability/status marker, never an evidence class; assertion classes stay `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`.
- Source media is immutable and is never rewritten, canonicalized, or deleted (`src/gate3/AGENTS.md:11`; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:107`).
- Exact temporal truth is source-native presentation PTS/timebase; a semantic or nominal-FPS derivation is never a cut (`src/gate3/AGENTS.md:8`; `src/vip_fvs/real_source_service.py:301,361-368`).
- No Gate promotion, no production renderer, no export receipt (`src/gate3/render_adapter.py:1-5,196,225-235`; `src/vip_fvs/coordinator.py:385`).

---

## 1. Bounded V1 pilot input envelope

### 1.1 Owner authorization envelope (exact keys)

The pilot is admitted only through a locally persisted JSON authorization that the code *reads*, never manufactures (`src/vip_fvs/pilot_authorization.py:123`). Two closed shapes are accepted and any other key set is refused:

| Envelope | Exact accepted key set |
|---|---|
| Base (`_FIELDS`, `src/vip_fvs/pilot_authorization.py:21-33`) | `source_path`, `source_sha256`, `purpose`, `model_root`, `model_revision`, `weights_sha256`, `runtime_root`, `index_root`, `output_root`, `allowed_stages` |
| Extended / REAL prepare (`_FIELDS ∪ _PREPARE_FIELDS`, `pilot_authorization.py:36-60`) | the ten above **plus** `authorization_id`, `source_revision_id`, `query_digest`, `semantic_space_id`, `model_identity`, `index_digest`, `local_only`, `expires_at`, `revoked`, `selected_stream_index`, `record_digest`, `policy_digest`, `scope_digest` |

Field semantics that the pilot package must satisfy before any run:

| Requirement | Code authority | Concrete pilot rule |
|---|---|---|
| Every path field absolute | `PILOT_AUTHORIZATION_{NAME}_MUST_BE_ABSOLUTE` (`pilot_authorization.py:65-121`) | Owner-supplied absolute paths only; no `~`, no relative, no PATH lookup |
| Self-digest | `record_digest` = SHA-256 over canonical JSON of the body minus `record_digest`; mismatch → `PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH` | Extended envelope is mandatory for REAL prepare, base envelope alone is refused (`PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED`) |
| Stage scope | `_REQUIRED_STAGES = {"decode","embed","index"}`; REAL prepare needs `{"decode","embed","index","probe","retrieve","refine"}` | `allowed_stages` must be a de-duplicated list containing the operation's required set, else `PILOT_AUTHORIZATION_REQUIRED_STAGE_ABSENT` / `..._OPERATION_SCOPE_MISMATCH` |
| Locality | `local_only` must be exactly `True` (`PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED`) | No cloud/provider/egress permission can be expressed |
| Expiry | `expires_at` timezone-aware ISO-8601, future (`PILOT_AUTHORIZATION_EXPIRY_INVALID`, `PILOT_AUTHORIZATION_EXPIRED`) | Bounded window per pilot attempt |
| Revocation | `revoked` truthy → `PILOT_AUTHORIZATION_REVOKED` / `PREPARE_AUTHORIZATION_REVOKED` | Revocation is checked before digest work and again immediately before publication |
| Source digest | `source_sha256` exactly 64 lowercase hex; content re-hash is deliberately **last** (`PILOT_AUTHORIZATION_SOURCE_DIGEST_MISMATCH`) | Owner pins bytes up front; every non-content predicate fails first |
| Model identity | `model_root`, `model_revision`, `weights_sha256`, `model_identity` all pinned and matched | A locally present, frozen model only; no download (`src/gate3/AGENTS.md:12`) |
| Stream scope | `selected_stream_index` explicit; `PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH` when absent/mismatched | Pilot names one video stream per source revision |
| Policy/scope identity | `policy_identity`, `policy_digest`, `scope_digest` recorded and echoed into artifacts | Ties the run to this spec's envelope versions |

The base envelope is not sufficient for the pilot: `src/vip_fvs/real_source_service.py:134` (`_validate_prepare_authorization`) additionally refuses `PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED` unless the key set is exactly `_FIELDS ∪ _PREPARE_FIELDS`, and re-validates after retrieval/refinement but before publication.

### 1.2 Source revision identity rules

- One source revision = (`source_revision_id`, `source_sha256`, `source_byte_count`, `selected_stream_index`) pinned together and echoed into the review bundle, refinement artifact, plan, preview authorization, preview receipt, and technical-QC record (`src/vip_fvs/real_source_service.py:445`; `src/vip_fvs/review_bundle.py:151,208`; `src/vip_fvs/real_preview_receipt.py:108`).
- `source_revision_id` must be a non-empty string; the snapshot store carries it into the immutable manifest, and `require_snapshot_lifecycle` refuses a lifecycle without `authorization_id` **and** `source_revision_id` (`PILOT_AUTHORIZATION_SNAPSHOT_BINDING_REQUIRED`, `src/vip_fvs/pilot_authorization.py:313`).
- Byte identity dominates: the probe re-hashes before the probe, after the probe, and again after artifact publication (`SOURCE_DIGEST_MISMATCH`, `src/vip_fvs/real_source_probe.py:120-231`); retrieval hits are refused unless their `source_sha256`/`source_path` match the probe (`RETRIEVAL_SOURCE_IDENTITY_MISMATCH`, `src/vip_fvs/real_source_service.py:445`).
- `source_byte_count <= max_source_bytes` is asserted when snapshot evidence is re-verified (`src/vip_fvs/source_snapshot.py:680`).
- A revision is never reused for a different byte stream: any edit, re-container, or truncation is a **new** revision and a new authorization (`PILOT_AUTHORIZATION_SOURCE_PATH_MISMATCH` / `PREPARE_AUTHORIZATION_SOURCE_SHA256_MISMATCH`).

### 1.3 SourceSnapshotStore bounds

`SourceSnapshotStore(root, *, max_source_bytes, max_store_bytes)` — both limits are required keyword arguments with no defaults (`src/vip_fvs/source_snapshot.py:279`); omitting them anywhere in the REAL path is `SOURCE_SNAPSHOT_QUOTAS_REQUIRED` (`src/vip_fvs/real_source_service.py:445`).

| Bound | Exact semantics (code) |
|---|---|
| `max_source_bytes` | Per-snapshot cap on the captured source: refused up front when `st_size > max_source_bytes` (`SOURCE_QUOTA_EXCEEDED`) and re-checked on every streamed 1 MiB block, so a growing file cannot slip past. Also re-asserted when the temporal binding re-reads retained bytes (`_read_snapshot_bytes(path, limit=snapshot.max_source_bytes)`, `source_snapshot.py:234`). |
| `max_store_bytes` | Cumulative cap on the **whole store** (all retained snapshots + their manifests). Admission reserves `retained_before + size + 4096` before writing, and again `retained + manifest_bytes` before publication; over-cap → `STORE_QUOTA_EXCEEDED`. The docstring is explicit that capacity is never assumed from media bytes alone — manifest/replay metadata is reserved. |
| Retention | `"retention": "retain_while_evidence_replayable"` in the manifest; "Successful snapshots are durable evidence inputs and are never automatically expired or evicted" (`source_snapshot.py:1-8`). No eviction/deletion path may be used to make a pilot fit. |
| Threat model | `"protects_against_other_users_and_accidental_changes_not_malicious_same_user_processes"` — POSIX 0400/0700 + digests, not a same-user adversary guarantee. |
| Store preconditions | root absolute and not substituted, parent available and not a symlink, store directory private/owned (0700), lock file regular and 0600 (`SNAPSHOT_ROOT_MUST_BE_ABSOLUTE`, `SNAPSHOT_ROOT_PATH_SUBSTITUTED`, `SNAPSHOT_ROOT_PARENT_UNAVAILABLE`, `SNAPSHOT_STORE_NOT_PRIVATE_DIRECTORY`, `SNAPSHOT_STORE_OWNER_MISMATCH`, `SNAPSHOT_STORE_PERMISSIONS_UNSAFE`, `SNAPSHOT_LOCK_NOT_REGULAR`). |

Pilot sizing consequence: pilot sources must be small enough that `size + 4096 + manifest` fits the owner-declared store, and the store must be dedicated (its whole retained population counts against `max_store_bytes`).

### 1.4 Codec / container acceptance

No codec-name allowlist exists anywhere in `src/`. Acceptance is **structural and measured**, not `codec_name`-gated:

| Route | Acceptance rule | Authority |
|---|---|---|
| Probe-backed V1 prepare (`prepare-real`) | `ffprobe` must report a single eligible video stream (or an explicit `selected_stream_index`), an integer `time_base`, and per-frame integer presentation timestamps. Per frame the first valid alias of `best_effort_timestamp` → `pts` → `pkt_pts` is used; floats and DTS are never exact endpoints | `src/vip_fvs/real_source_probe.py:120`; `src/vip_fvs/real_source_service.py:301` |
| Snapshot-bound temporal authority (ISO-BMFF only) | `mdhd.timescale + stts + elst`, optionally `+ ctts`; exactly one timing-bearing `vide` trak (or explicit ordinal), `ctts` version 0/1 with a covering offset table and no negative offsets, and at most one `elst` segment with deterministic origin | `src/gate3/container.py:1-12` and its refusals |
| Ambiguity | Multiple video streams without a selector is refused, not guessed (`AMBIGUOUS_VIDEO_STREAM`; `"ambiguous container: N timing-bearing video traks require an explicit selected stream selector"`) | `real_source_probe.py:101-116`; `container.py:144-154` |

Therefore the bounded pilot accepts: MP4/MOV-family (ISO-BMFF) single-video-stream sources with interpretable `stts`/`ctts`/`elst`, one selected video stream, and integer `ffprobe` presentation timestamps. Everything else must be refused at probe/measurement time — never reinterpreted. Codecs outside ISO-BMFF are **not disallowed** by code but their exact-endpoint authority on the snapshot route is `NOT_OBSERVED` (see §7 gap G-3).

### 1.5 Immutability, no-follow, digest pinning

- Every open of a source, snapshot, or manifest goes through `_open_regular_nofollow` (`O_NOFOLLOW`, regular-file check) — `source_snapshot.py:206`; refusals `SNAPSHOT_PATH_OPEN_FAILED`, `SNAPSHOT_PATH_NOT_REGULAR_NOFOLLOW`.
- `capture` refuses a substituted locator (`SOURCE_PATH_SUBSTITUTED`: not absolute, or `resolve(strict=True) != path`), a symlink/non-regular source (`SOURCE_PATH_NOT_REGULAR_NOFOLLOW`), and an inode/device change during capture (`SOURCE_PATH_IDENTITY_CHANGED`, `SOURCE_CHANGED_DURING_CAPTURE`).
- The retained copy is written `0600` then `fchmod 0400`, fsynced; the manifest is `0600`→`0400`; the snapshot directory is published by `os.rename` and fsynced. A published-but-unverifiable snapshot is deleted (it is not evidence).
- Every artifact carries a SHA-256 digest and exact JSON key sets; the preview pipe additionally pins `ffprobe_tool_digest`, `ffmpeg_tool_digest`, `tool_config_digest` (`FFPROBE_TOOL_DIGEST_MISMATCH`, `FFMPEG_TOOL_DIGEST_MISMATCH`, `src/vip_fvs/real_preview_verifier.py:188`).
- Tool executables are explicit absolute arguments; a bare name implies PATH resolution and is refused (`EXPLICIT_EXECUTABLE_REQUIRED`, `real_source_probe.py:120`).
- The producer must never re-open the mutable source after the snapshot: CLI captures first and passes `_preverified_source_snapshot` (`src/vip_fvs/cli.py:300-350`), and a mismatched pre-verified snapshot is `PREVERIFIED_SNAPSHOT_AUTHORIZATION_BINDING_MISMATCH`.

### 1.6 Attempt / run identity

- `--run-id`, `--attempt-id` are required on `prepare-real`, `resume-real`, and `preview-real` (`src/vip_fvs/cli.py:151-200`). `--run-dir` and `--plan-revision` are separate identities.
- Producer and verifier attempts must differ: `ATTEMPT_MISMATCH` fires when the verifier's attempt equals `producer_attempt_id` (independence is a checked condition, `real_preview_verifier.py:188`); technical QC independently re-checks `ATTEMPT_MISMATCH` and `VERIFIER_NOT_INDEPENDENT` (`real_preview_qc.py:33-65`).
- `PreviewVerification.independent_of_producer` defaults `True` but is a *claim* that must be structurally satisfied (distinct attempt, no producer imports: the verifier deliberately does not import the Gate-3 verifier or QC).
- Refinement identifiers must be one bare filename segment (`[A-Za-z0-9._-]+`, ≤128, no leading dot, no `..`) — `AUTHORITATIVE_REFINEMENT_ID_UNSAFE`.

---

## 2. Scenario matrix — CFR/VFR × with-audio/no-audio

The pilot MUST cover all four cells with **distinct** source revisions; each cell is one attempt identity. "Must be measured" means code exists that produces `MEASURED` evidence for it; "NOT_OBSERVED" means no code path in this baseline can produce that evidence.

| Axis | CFR, no audio | CFR, with audio | VFR, no audio | VFR, with audio |
|---|---|---|---|---|
| Source-native PTS (absolute) | MUST MEASURE: per-frame integer presentation PTS of the selected video stream in source order; `pts_ticks` list (`real_source_service.py:301`) | same | same, with non-uniform deltas retained verbatim | same |
| Timebase | MUST MEASURE: integer `(num, den)`; snapshot route emits `{"num":1,"den":mdhd.timescale}` | same | same | same |
| DTS vs presentation order | MUST MEASURE `dts_ticks` on the ISO-BMFF route; reordering = `pts != dts` (`source_snapshot.py:547-641`) | same | same, expected reordering `True` where B-frames exist | same |
| CTTS composition offsets | MUST INTERPRET when present (version 0/1, covering table, no negative PTS); unsupported shapes refuse rather than reinterpret (`container.py:100-130`) | same | same | same |
| Interval endpoints | start = observed presentation PTS; end = **strictly following observed presentation tick**, half-open, `time_domain="source_pts"` (`real_source_service.py:361-368`) | same | same — never `start + n/nominal_fps` | same |
| VFR character | Not applicable; a CFR declaration must still match observed: `SNAPSHOT_VFR_DECLARATION_MISMATCH` if the declared/observed delta regime disagrees | same | MUST MEASURE observed VFR = `len(set(durations)) > 1` over inter-DTS deltas plus the tail delta; declaration must match | same |
| Audio stream presence | n/a | MUST MEASURE only that a non-video stream exists and its stream index (probe facts); audio is never selected | n/a | same |
| Audio content | NOT_OBSERVED | NOT_OBSERVED — preview audio policy is `VIDEO_ONLY_DROP_AUDIO_V1` (`src/vip_fvs/local_preview.py:230`); `AUDIO_OBSERVED` is always unavailable | NOT_OBSERVED | NOT_OBSERVED |
| Rendered audio | NOT_OBSERVED | NOT_OBSERVED | NOT_OBSERVED | NOT_OBSERVED |
| Terminal/EOF interval | NOT_OBSERVED — the verifier refuses a terminal interval without a strictly following measured tick (`STREAM_TAIL_NOT_SUPPORTED`, `real_preview_verifier.py:388`) | same | same | same |
| Visual editorial suitability | VISUALLY_OBSERVED only by a human reviewer; otherwise NOT_OBSERVED | same | same | same |
| Production render correctness | NOT_OBSERVED (`real_preview_qc.py:27`) | NOT_OBSERVED | NOT_OBSERVED | NOT_OBSERVED |
| Provider/cloud inference | NOT_OBSERVED | NOT_OBSERVED | NOT_OBSERVED | NOT_OBSERVED |

Ambiguity handling: multiple video streams without an explicit selector, a container with no timing-bearing `vide` trak, or a `ctts`/`elst` shape the parser cannot deterministically interpret must be **refused** (`AMBIGUOUS_VIDEO_STREAM`, `"no timing-bearing video trak: the selected stream must be an explicit video stream"`, `"unsupported ctts version {v}: composition offsets cannot be interpreted"`, `"unsupported edit list (elst): multiple segments have no deterministic origin mapping"`). A refusal is an admissible pilot outcome; reinterpretation is not.

---

## 3. Refusal condition table

Four groups. Strings are exact as emitted (module + symbol cited); "plain" rows are `ValueError` text, everything else is an error/reason code.

### 3.1 Ambiguous or incomplete evidence

| Condition | Exact string | Emitted at |
|---|---|---|
| No presentation timestamps observable | `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` | `src/vip_fvs/real_source_service.py:368` |
| PTS present but not integer/usable | `SOURCE_PTS_NOT_OBSERVED` | `real_source_service.py:445` |
| No following tick to close the interval | `SOURCE_PTS_INTERVAL_NOT_OBSERVED` | `real_source_service.py:445` |
| Locator timebase lacks integer basis | `SOURCE_LOCATOR_TIMEBASE_INVALID` | `real_source_service.py:445` |
| Probe reports no video stream | `NO_VIDEO_STREAM` (compat alias emits `NO_ELIGIBLE_VIDEO_STREAM`) | `src/vip_fvs/real_source_probe.py:66,101` |
| Probe JSON malformed | `PROBE_INVALID_JSON` → `SOURCE_PROBE_MALFORMED` | `real_source_probe.py:120` |
| Probe non-zero exit | `PROBE_NONZERO_EXIT` → `SOURCE_PROBE_FAILED` | `real_source_probe.py:120` |
| Probe timebase unusable | `INVALID_TIMEBASE` | `real_source_probe.py:120` |
| Source probe required for sealed authority but absent | `SOURCE_PROBE_REQUIRED` | `real_preview_verifier.py:188` |
| Refinement not a `MEASURED` binding | `AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE` | `real_source_service.py:445` |
| Evidence class other than exact `MEASURED` | `AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH` | `real_source_service.py:445` |
| Refinement timebase not measured / mismatched | `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`, `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH` | `real_source_service.py:445` |
| Refinement interval does not match request | `AUTHORITATIVE_REFINEMENT_INTERVAL_MISMATCH` | `real_source_service.py:445` |
| Refinement artifact ref missing/oversized | `AUTHORITATIVE_REFINEMENT_ARTIFACT_REF_TOO_LONG` | `real_source_service.py:445` |
| Persisted refinement no longer byte-authoritative | plain `"persisted refinement is not currently byte-authoritative"`, `"persisted refinement failed current E01 revalidation"` | `src/vip_fvs/review_bundle.py:343-345` |
| Review bundle not awaiting a decision | plain `"ReviewBundle must await an editorial decision and have null decision"` | `src/vip_fvs/review_bundle.py:111` |
| No video stream / ambiguous stream in a preview probe | `PROBE_FAILED`, `OUTPUT_PROBE_FAILED`, `OUTPUT_STREAM_AMBIGUOUS` | `src/vip_fvs/local_preview.py:154`; `real_preview_verifier.py:188` |
| Expected duration unbound / timing contradiction | `EXPECTED_DURATION_NOT_BOUND`, `OUTPUT_TIMING_CONTRADICTION` | `src/vip_fvs/real_preview_qc.py:33-65` |
| Output timing not observed | `OUTPUT_TIMING_NOT_OBSERVED`, `OUTPUT_STREAM_NOT_OBSERVED` | `real_preview_qc.py:51-53` |
| Mapping state not measured | plain `"MAPPING_STATE_INVALID"` | `real_preview_verifier.py:188` |
| Terminal interval on this FVS version | plain `"STREAM_TAIL_NOT_SUPPORTED"` | `real_preview_verifier.py:388` |
| Container unparseable | plain `"moov missing"`, `"no timing-bearing trak"`, `"invalid box"`, `"invalid large-size box"` | `src/gate3/container.py:67-170` |
| Unsupported ctts/elst shape | plain `"unsupported ctts version {v}: composition offsets cannot be interpreted"`, `"unsupported ctts entry count {n}: composition offsets do not cover the {m} decoded samples"`, `"unsupported ctts: composition offsets produce a negative presentation PTS"`, `"unsupported edit list (elst): multiple segments have no deterministic origin mapping"`, `"unsupported edit list (elst): entry_count<1 has no deterministic origin mapping"`, `"unsupported edit list (elst): negative media_time has no deterministic origin mapping"` | `container.py:100-130` |
| Declared VFR/reordering contradicts measurement | `SNAPSHOT_VFR_DECLARATION_MISMATCH`, `SNAPSHOT_REORDERING_DECLARATION_MISMATCH` | `src/vip_fvs/source_snapshot.py:547` |

### 3.2 Incorrect identity

| Condition | Exact string | Emitted at |
|---|---|---|
| Source bytes differ from the pinned digest | `PILOT_AUTHORIZATION_SOURCE_DIGEST_MISMATCH` (checked last), `SOURCE_DIGEST_MISMATCH`, `PREPARE_AUTHORIZATION_SOURCE_SHA256_MISMATCH`, `PREPARE_AUTHORIZATION_SOURCE_DIGEST_INVALID` | `pilot_authorization.py:190-242`; `real_source_probe.py:231`; `real_source_service.py:134` |
| Path does not match authorization | `PILOT_AUTHORIZATION_SOURCE_PATH_MISMATCH`, `PILOT_AUTHORIZATION_INDEX_ROOT_MISMATCH`, `PILOT_AUTHORIZATION_OUTPUT_ROOT_MISMATCH`, `PILOT_AUTHORIZATION_MODEL_ROOT_MISMATCH` (+ `PREPARE_AUTHORIZATION_*` equivalents) | `pilot_authorization.py:190-242` |
| Revision id mismatch | `PILOT_AUTHORIZATION_*`, `PREPARE_AUTHORIZATION_SOURCE_REVISION_ID_MISMATCH`, `SOURCE_REVISION_REQUIRED`, `SOURCE_REVISION_SET_MISMATCH`, `SOURCE_REVISION_MISMATCH` | `pilot_authorization.py`; `local_preview.py:154`; `real_preview_verifier.py:188` |
| Model / weights / semantic-space / index identity | `PILOT_AUTHORIZATION_MODEL_REVISION_MISMATCH`, `PILOT_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH`, `PREPARE_AUTHORIZATION_MODEL_IDENTITY_MISMATCH`, `PREPARE_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH`, `PREPARE_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH`, `PREPARE_AUTHORIZATION_INDEX_DIGEST_MISMATCH` | `pilot_authorization.py:242` |
| Query digest mismatch | `PREPARE_AUTHORIZATION_QUERY_DIGEST_MISMATCH` | `pilot_authorization.py:242` |
| Retrieval hit from another source | `RETRIEVAL_SOURCE_IDENTITY_MISMATCH` | `real_source_service.py:445` |
| Envelope self-digest wrong | `PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH`, `PREPARE_AUTHORIZATION_RECORD_DIGEST_REQUIRED` | `pilot_authorization.py:123-242` |
| Source locator substituted / symlinked / mutated | `SOURCE_PATH_SUBSTITUTED`, `SOURCE_PATH_NOT_REGULAR_NOFOLLOW`, `SOURCE_PATH_IDENTITY_CHANGED`, `SOURCE_CHANGED_DURING_CAPTURE`, `SNAPSHOT_PATH_OPEN_FAILED`, `SNAPSHOT_PATH_NOT_REGULAR_NOFOLLOW` | `source_snapshot.py:337-492` |
| Snapshot evidence tampered | `SNAPSHOT_DIGEST_MISMATCH`, `SNAPSHOT_MANIFEST_DIGEST_MISMATCH`, `SNAPSHOT_MANIFEST_MISMATCH`, `SNAPSHOT_EVIDENCE_FIELDS_INVALID`, `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` | `source_snapshot.py:492-680` |
| Temporal evidence shape | `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED`, `SNAPSHOT_TEMPORAL_DIGEST_MISMATCH`, `SNAPSHOT_TEMPORAL_STREAM_MISMATCH`, `SNAPSHOT_TEMPORAL_FACTS_INVALID`, `SNAPSHOT_DECODE_TIMESTAMPS_INVALID`, `SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID` | `source_snapshot.py:547` |
| Tool identity | `TOOL_IDENTITY_MISMATCH`, `TOOL_CONFIG_MISMATCH`, `MISSING_TOOL_IDENTITY`, `FFPROBE_TOOL_DIGEST_MISMATCH`, `FFMPEG_TOOL_DIGEST_MISMATCH`, `EXPLICIT_EXECUTABLE_REQUIRED` | `local_preview.py:154`; `real_preview_verifier.py:188`; `real_source_probe.py:120` |
| Attempt identity | `ATTEMPT_REQUIRED`, `ATTEMPT_MISMATCH`, `VERIFIER_NOT_INDEPENDENT` | `real_preview_verifier.py:188`; `real_preview_qc.py:33` |
| Upstream lifecycle pins | `PREVIEW_PROVENANCE_REQUIRED:{name}`, `UPSTREAM_LIFECYCLE_UNRESOLVED`, `PLAN_DIGEST_MISMATCH`, `REVIEW_BUNDLE_DIGEST_MISMATCH`, `HUMAN_DECISION_DIGEST_MISMATCH`, `UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH`, `SEALED_RECORD_PIN_MISMATCH` | `real_preview_receipt.py:212`; `local_preview.py:154` |
| Refinement id not a safe filename | `AUTHORITATIVE_REFINEMENT_ID_UNSAFE` | `real_source_service.py:445` |
| Source probe binding vs snapshot | `SOURCE_PROBE_SNAPSHOT_BINDING_MISMATCH`, `PREVERIFIED_SNAPSHOT_AUTHORIZATION_BINDING_MISMATCH` | `real_source_service.py:445` |

### 3.3 Unsupported output scope

| Condition | Exact string | Emitted at |
|---|---|---|
| Any production/export authority requested on preview authorization | plain `"preview authorization cannot grant production/export authority"` | `src/vip_fvs/local_preview.py:230` |
| Scope other than `NON_PRODUCTION_PREVIEW` | plain `"authorization scope must be NON_PRODUCTION_PREVIEW"`; `INVALID_SCOPE`; `"invalid preview authorization scope"` | `local_preview.py:154,230`; `real_preview_receipt.py:108` |
| Artifact claims production/export eligibility | `INVALID_SCOPE` | `real_preview_verifier.py:188`; `real_preview_qc.py:33` |
| Receipt would confer production/export | plain `"preview receipt cannot grant production/export authority"` | `real_preview_receipt.py:108` |
| Receipt name collides with Gate-3/synthetic/production claims | plain `"receipt.path contains non-preview claim"` (forbidden keys `gate3`, `gate3_receipt`, `m3`, `M3`, `synthetic`, `synthetic_suite`, `rendered_output`, `production_claim`, `visual_claim`, `audio_claim`, `technical_qc_claim`) | `real_preview_receipt.py:24,94` |
| Audio output requested | plain `"unsupported audio_policy"` (only `VIDEO_ONLY_DROP_AUDIO_V1`) | `local_preview.py:230` |
| Timing domain not `source_pts`/`semantic_seconds`, or not half-open | plain `"…time_domain must be source_pts"`, `"…time_domain must be semantic_seconds"`, `"…endpoint_semantics must be half_open"`; `INVALID_TIMING_DOMAIN` | `review_bundle.py:57-81`; `local_preview.py:154` |
| Plan layout not previewable | `UNSUPPORTED_PLAN_LAYOUT`, `UNSUPPORTED_OPTIONS`, `PLAN_REVISION_REQUIRED` | `local_preview.py:154` |
| `SUCCEEDED` without independent PASS | plain `"SUCCEEDED preview receipt requires verifier and technical QC PASS"` | `real_preview_receipt.py:108` |
| Missing NOT_OBSERVED record | plain `"NOT_OBSERVED must record unavailable inspection"` | `real_preview_receipt.py:135` |

### 3.4 Unauthorized operations

| Condition | Exact string | Emitted at |
|---|---|---|
| No authorization supplied at all | `REAL_MEDIA_AUTHORIZATION_REQUIRED` (also `AUTHORIZATION_REQUIRED` in prepare) | `pilot_authorization.py:123`; `real_source_service.py:445` |
| Not a `PilotAuthorization` object | `PILOT_AUTHORIZATION_REQUIRED` | `pilot_authorization.py:313` |
| Missing authorization for preview | `MISSING_AUTHORIZATION`, `V2_AUTHORIZATION_REQUIRED` | `local_preview.py:154` |
| Revoked | `PILOT_AUTHORIZATION_REVOKED`, `PREPARE_AUTHORIZATION_REVOKED` | `pilot_authorization.py:190-242` |
| Expired / unparseable expiry | `PILOT_AUTHORIZATION_EXPIRED`, `PILOT_AUTHORIZATION_EXPIRY_INVALID`, `PILOT_AUTHORIZATION_EXPIRY_REQUIRED`, `PREPARE_AUTHORIZATION_EXPIRED`, `PREPARE_AUTHORIZATION_EXPIRY_INVALID` | `pilot_authorization.py:190-313` |
| Not local-only | `PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED`, `PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED`, `PREPARE_AUTHORIZATION_LOCAL_ONLY_MISMATCH` | `pilot_authorization.py:190-242` |
| Operation outside `allowed_stages` | `PILOT_AUTHORIZATION_REQUIRED_STAGE_ABSENT`, `PILOT_AUTHORIZATION_OPERATION_SCOPE_MISMATCH`, `PREPARE_AUTHORIZATION_OPERATION_SCOPE_MISMATCH` | `pilot_authorization.py:65-313` |
| Stream not in authorized scope | `PILOT_AUTHORIZATION_STREAM_INVALID`, `PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH` | `pilot_authorization.py:65-242` |
| Exact-scope fields omitted | `PREPARE_AUTHORIZATION_EXACT_SCOPE_REQUIRED`, `PREPARE_AUTHORIZATION_RECORD_DIGEST_REQUIRED`, `PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED` | `pilot_authorization.py:242`; `real_source_service.py:134` |
| Quotas not declared | `SOURCE_SNAPSHOT_QUOTAS_REQUIRED`, `MAX_SOURCE_BYTES_MUST_BE_POSITIVE_FINITE_INTEGER`, `MAX_STORE_BYTES_MUST_BE_POSITIVE_FINITE_INTEGER`; over-cap `SOURCE_QUOTA_EXCEEDED`, `STORE_QUOTA_EXCEEDED` | `real_source_service.py:445`; `source_snapshot.py:279-492` |
| Egress / non-local path | plain `"LOCAL_SOURCE_REQUIRED"` (scheme/`://`/non-file/read error), `"REAL_CHECKED_RUNTIME_REQUIRED"` (runtime not checked or fake), `"EXPLICIT_FAKE_RUNTIME_REQUIRED"` | `real_source_probe.py:120`; `real_source_service.py:445`; `cli.py:300` |
| Output outside authorized root / path escape | `PATH_ESCAPE`, `ABSOLUTE_PATH_REQUIRED`, `OUTPUT_EXISTS` | `local_preview.py:154` |
| Output overwritten or stale | `STALE` | `local_preview.py:154` |
| Upstream lineage not bound to a real plan | `REAL_PLAN_LINEAGE_REQUIRED`, `REAL_PLAN_LINEAGE_MISMATCH` | `local_preview.py:154` |
| Renderer refuses non-synthetic scope | production scope is refused by design (`PRODUCTION_SCOPES = ("REAL","PRODUCTION")`; `"Synthetic only; never production."`) | `src/gate3/render_adapter.py:10-11,225-235` |
| Receipt artifact sealed differently | plain `"sealed preview receipt differs"`, `"preview receipt is not canonical sealed JSON"`, `"preview receipt digest or canonical encoding mismatch"` | `real_preview_receipt.py` |
| Editorial decision by a non-human | plain `"only a real human principal is admitted"`, `"principal_ref must identify a non-fixture human"`, `"current E01 byte-authority revalidation is required before editorial authority"` | `src/vip_fvs/human_decision.py:62-65,130` |

---

## 4. Corpus separation rule

**Repo-authoritative requirement:** Gate-3 pilot media and human judgments must be disjoint from Gate-0 held-out label evidence. The Gate-0 contract fixes that evidence's meaning: 60–120 minutes of authorized already-local media from ≥3 sessions / ≥6 source revisions, a separate 10–15 minute **source-disjoint** development subset that "never contributes to the evaluation denominator", 32 frozen evaluation queries + 8 development queries, and two independent human graders whose labels are versioned (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:19-54,88,107,139`). "A new positive or mistaken absent-query label invalidates the held-out label version" — so any Gate-3 pilot judgment touching a Gate-0 evaluation revision would invalidate Gate-0's held-out label version, and any Gate-0 label exposed to a Gate-3 model call would leak labels into a ranking. Consequently:

1. **No byte reuse.** A pilot source revision may not be any Gate-0 evaluation or development revision (match on `source_sha256`, not path). Transformed/partial copies and same-session siblings are treated as the same group, mirroring the Gate-0 grouping rule (`GATE_0_EXPERIMENT_CONTRACT.md:30`).
2. **No judgment reuse.** Gate-3 `ACCEPT`/`REJECT`/`MODIFY` decisions (`EDITORIAL_INFERENCE`) and technical-QC records are Gate-3 evidence; they may not be used as, or merged into, the Gate-0 event catalog or held-out label version, whose grades are 0/1/2 over semantic candidate intervals.
3. **Marker/registry convention (PROPOSED, not implemented).** Because no corpus-registry code exists in this baseline (gap G-8), the pilot must declare, in the owner authorization `purpose` string and in a run-level registry record beside the pilot outputs:
   - `corpus_id`: one identifier per pilot corpus (e.g. `gate3-pilot-<owner>-v1`),
   - `corpus_role`: exactly `GATE3_PILOT`,
   - `excluded_corpus_ids`: at least `gate0-eval`, `gate0-dev`, plus every later Gate-0 label version,
   - `no_reuse_attestation_digest`: digest over the disjointness check output.
   Verify disjointness by digest-set intersection over `source_sha256` against the Gate-0 source manifest before any pilot run — never by filename.
4. **Storage paths.** Pilot sources live under the owner-designated pilot store; snapshots under a dedicated `SourceSnapshotStore` root with its own `max_store_bytes`; pilot outputs (`refinement/`, `review-bundle.json`, decisions, plans, previews, receipts) under the authorized `output_root`. Nothing is written into Gate-0 corpus, manifest, or artifact directories, and Gate-0 artifacts (`ranked_candidates.jsonl`, `metrics.json`, `gate_decision.md`) are never inputs to a pilot run.
5. **Model exposure.** No Gate-0 evaluation query or label text may appear in a pilot query or prompt; pilot queries are the editor's own language (`GATE_0_EXPERIMENT_CONTRACT.md:41-42`).

---

## 5. Reviewer artifact set and human editorial authority

### 5.1 Artifact set (one bounded pilot attempt)

| # | Artifact | Authority / invariant |
|---|---|---|
| 1 | Owner authorization JSON (extended envelope) | §1.1; read-only to the pipeline |
| 2 | Verified source snapshot + manifest | 11-field `as_evidence()` exact key set; immutable, 0400 |
| 3 | Probe record (raw + canonical) + probe binding | digest-bound; re-hashed before/after |
| 4 | Authoritative refinement artifact (`MEASURED`, source_pts interval) | `AUTHORITATIVE_REFINEMENT_*` checks |
| 5 | Sealed `ReviewBundle` (`review_status = AWAITING_EDITORIAL_DECISION`, `decision = null`) | `review_bundle.py:111`; candidate remains non-binding `MATCHED` (`:198`), presentation `display_only` (`:203`) |
| 6 | `HumanDecisionArtifact` | `EDITORIAL_INFERENCE`; exactly one root per lineage; append-only supersession |
| 7 | Sealed REAL plan revision (+ placements/mapping) | `REAL_PLAN_LINEAGE_REQUIRED`; plan revision 1 cannot have a prior revision and revision >1 requires the immediate prior |
| 8 | Preview materialization (non-production) | `VIDEO_ONLY_DROP_AUDIO_V1`; output inside authorized root |
| 9 | Independent `PreviewVerification` | attempt ≠ producer attempt; verifier does not import producer verifier/QC |
| 10 | `TechnicalQCReport` | `MEASURED`; `production_eligible=False`, `export_eligible=False` always |
| 11 | `RealPreviewReceipt` | 16-key envelope; forbidden-claim scan; `SUCCEEDED` only with both PASS |
| 12 | `NOT_OBSERVED` list | `["VISUALLY_OBSERVED","AUDIO_OBSERVED","provider/cloud inference","production/export authority"]` at minimum |

### 5.2 Human editorial authority

- `principal_kind` must be exactly `"human"` — `"only a real human principal is admitted"` (`human_decision.py:62`). `principal_ref` may not begin with `fixture:`, `synthetic:`, `model:`, or `tool:` (`human_decision.py:64`).
- Authority maturity precondition: the decision can only be created when the bundle is currently byte-authoritative — `bundle.current_e01_validated` must be `True`, else `"current E01 byte-authority revalidation is required before editorial authority"` (`human_decision.py:130`; `review_bundle.py:373-426`).
- Recording: `decision_class` ∈ {`ACCEPT`,`REJECT`,`MODIFY`}; `rationale` non-empty; `evidence_class` exactly `EDITORIAL_INFERENCE`; ACCEPT ⇒ `ACCEPTED_FOR_PLAN` + `BUILD_REAL_PLAN` and no modification request; REJECT ⇒ `REJECTED` + `NONE`; MODIFY ⇒ `MODIFICATION_REQUESTED` + `NONE` + non-null `requested_modification` (`human_decision.py:52-100`).
- Append-only supersession: publication uses exclusive `os.link`, so a sealed decision can never be overwritten (`human_decision.py:223-262`). A changed decision must set `supersedes` to an existing same-lineage digest; lineage covers `bundle_record_digest`, `bundle_dependency_digest`, `refinement_id`, `refinement_evidence_digest`, `source_revision_id`, `source_sha256`. Forks, cycles, and second roots are refused (`"decision lineage cannot fork"`, `"decision lineage contains a cycle"`, `"decision lineage cannot start a second root"`).
- Resume: `resume-real` will not resume after REJECT or MODIFY — `"REJECT and MODIFY require a new review artifact before resume"` (`human_decision.py:187,303`). A MODIFY therefore requires a new refinement/bundle, not an in-place edit.

---

## 6. Production export limitations (concrete)

1. **No production renderer is selected.** `SyntheticRenderAdapter.production_renderer_selected = False` is a checked class property, documented as "A checked property, not a caller-declared literal" (`src/gate3/render_adapter.py:231`); the adapter docstring is "Narrow deterministic synthetic test-harness render adapter; NOT a production renderer." (`render_adapter.py:1`), `RENDER_KIND = "SYNTHETIC_TEST_HARNESS"`, `SYNTHETIC_SCOPE = "SYNTHETIC_FIXTURE"`.
2. **`export_eligible` / `production_eligible` are forced `False`** at every hop: render artifact (`render_adapter.py:196`), coordinator synthetic slice (`coordinator.py:385`), preview authorization (`local_preview.py:230`), technical QC (`real_preview_qc.py:11-29`), preview receipt (`real_preview_receipt.py:108`), and edit-plan scope is `SYNTHETIC_FIXTURE` with `export_eligible: False`.
3. **QC PASS semantics.** `PASS` means only: independent verifier PASS, one measured output stream, measured output timing matching the bound expectation, non-production scope, matching attempt identity (`real_preview_qc.py:33-65`). It carries `production_eligible=False`, `export_eligible=False` and `NOT_OBSERVED: ["visual editorial suitability","production render correctness","audio observation","provider/cloud inference"]`.
4. **No audio observation.** V1 preview only records audio *presence*; the preview policy is `VIDEO_ONLY_DROP_AUDIO_V1`, so audio is dropped, never rendered or measured — `AUDIO_OBSERVED` is unavailable by construction.
5. **No visual editorial observation by the system.** `VISUALLY_OBSERVED` exists only as human inspection; no automated visual-suitability claim is produced, and the receipt forbids visual/audio claim keys outright.
6. **No provider/cloud inference.** `local_only=True` is mandatory, `REAL_CHECKED_RUNTIME_REQUIRED` refuses a fake/unchecked runtime, and the probe is a local explicit-executable subprocess only.
7. **No Gate promotion.** The receipt scope is `LOCAL_REAL_NON_PRODUCTION_PREVIEW` and its key set forbids `gate3`, `gate3_receipt`, `m3`, `M3` claims (`real_preview_receipt.py:24,94`). G3.4.1 (export profiles/acceptance contract) and G3.5.x (Gate-3 acceptance) remain unstarted in the WBS.
8. **No export receipt path exists.** `real_preview_receipt.py` is the only receipt writer for this chain and it is a preview receipt; there is no export receipt schema, writer, or verifier in the worktree.
9. **No export profile contract.** Nothing defines container/codec/burn-in/loudness/QC tolerances for a delivered export; G3.4.1 is a prerequisite that must be authored and approved before any export implementation.
10. **Production export is out of authority entirely** in this epoch: `src/gate3/AGENTS.md:12` ("no protected media, provider/cloud calls, production export, or model downloads"), WBS G3.4.2 requires fresh explicit authorization `[D; A]`.

---

## 7. Open prerequisites and NOT_OBSERVED list

Open prerequisites (owner action or separate authorization required):

| ID | Prerequisite |
|---|---|
| P-1 | Owner designates the pilot media set (already-local, non-protected, performance-arts excerpts) and issues the extended-envelope authorization with absolute paths, quotas, stream indices, model/weights/index/query digests, expiry. |
| P-2 | Owner declares `max_source_bytes` / `max_store_bytes` and a dedicated snapshot store root; the store must be empty or its retained population accounted for. |
| P-3 | Pilot-vs-Gate-0 disjointness check must be run against the Gate-0 source manifest **before** capture; no registry mechanism exists yet (G-8). |
| P-4 | A human reviewer (real `principal_ref`, not `fixture:`/`synthetic:`/`model:`/`tool:`) must be nominated before any `HumanDecisionArtifact` can exist. |
| P-5 | Tool digests for the actual `ffprobe`/`ffmpeg` binaries and a frozen tool configuration must be recorded; a bare executable name is refused. |
| P-6 | G3.4.1 export-profile acceptance contract must be authored and approved before any export work; G3.1.5 end-to-end reconciliation is still open. |

`NOT_OBSERVED` (no evidence exists in this baseline; do not assert either way):

- `N-1` Any authentic V1 source preparation, snapshot, probe record, refinement, bundle, decision, plan, preview, receipt.
- `N-2` Codec/container behavior for sources outside ISO-BMFF on the snapshot temporal route; and for any codec the local `ffprobe` reports with non-integer or absent per-frame presentation timestamps.
- `N-3` Instantiation of `SourceSnapshotStore.bind_temporal_authority` in the `prepare-real` path (no caller exists in `src/`), i.e. whether the ISO-BMFF temporal-authority route and the probe-based `_frame_presentation_pts` route agree on the same bytes (gap G-3).
- `N-4` VFR sources with B-frame reordering *and* an edit list, VFR with negative composition offsets, and any multi-`elst` source — refused by parser, never measured.
- `N-5` Any audio observation (`AUDIO_OBSERVED`), any rendered audio, any loudness/true-peak data.
- `N-6` Visual editorial suitability (`VISUALLY_OBSERVED`) and any production render correctness.
- `N-7` Any provider/cloud inference, cloud fallback, or network egress.
- `N-8` Any production export, export profile, export receipt, or Gate-3 promotion.
- `N-9` Inter-rater agreement handling for Gate-3 (Gate-0 requires two independent graders + adjudication; no Gate-3 equivalent exists in code).
- `N-10` Behavior under a revoked authorization mid-run (revocation is re-checked before publication; the intermediate window is untested).
- `N-11` Whether a preview that is `BLOCKED` by technical QC still yields a resumable reviewer surface (no code path observed).

### Gaps and contradictions found in repo authority

- **G-1 (minor):** `real_preview_qc.py` writes `NOT_OBSERVED` as a *list inside a record whose evidence class is `MEASURED`*, while `AGENTS.md:13` calls `NOT_OBSERVED` a status condition. Consistent in spirit (status marker, not a class) but the field name is easy to misread as a class.
- **G-2 (naming):** `PILOT_AUTHORIZATION_SOURCE_DIGEST_MISMATCH` and `PREPARE_AUTHORIZATION_SOURCE_DIGEST_MISMATCH` both exist for the same underlying condition at different layers; a pilot refusal log will contain either depending on which gate fires first.
- **G-3 (real gap, load-bearing):** the two exact-timeline authorities are not composed. `prepare_real_source` uses ffprobe frame presentation PTS (`real_source_service.py:301`) for container-agnostic sources; `SourceSnapshotStore.bind_temporal_authority` (`source_snapshot.py:547`) measures ISO-BMFF `stts`/`ctts`/`elst` from retained bytes and currently has **no caller** outside `verify_temporal_authority`. The pilot therefore cannot yet prove that the probe-derived cut and the snapshot-derived cut agree for the same revision.
- **G-4 (semantics):** the interval end is "the first following observed presentation PTS", so the last frame of a stream has no admissible interval; `STREAM_TAIL_NOT_SUPPORTED` refuses it in preview. A pilot shot ending exactly on the final frame is not previewable — must be stated in the pilot scenario list, not discovered at run time.
- **G-5 (doc drift):** `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-readiness.md` cites baseline `main@f0d8d7c162cbc172c2965da477ce2d6f588d5095` while this task's base is `fe2e5352a284f0ce39012eb42f062cd3a47681e2`; symbol-level inspection remains valid but line numbers may drift.
- **G-6 (no codec contract):** no codec/container allowlist exists in code, so "supported input" is only decidable empirically per source. The pilot envelope in §1.4 is a derived bound, not an enumerated contract; an owner-approved input contract is a prerequisite (P-6 companion).
- **G-7 (V2 features present, V1 not):** `PreviewAuthorization` already carries v2 multi-placement fields (`placement_set_digest`, `ordered_source_pins`, `audio_policy`) while the bounded V1 pilot is single-source; the pilot must pin `schema_version="v1"` (or `"v2"` if multi-placement is intended) explicitly, because the accepted field set differs.
- **G-8 (no corpus registry):** §4's marker/registry convention is proposed, not implemented; there is no code that enforces Gate-0/Gate-3 corpus disjointness.
