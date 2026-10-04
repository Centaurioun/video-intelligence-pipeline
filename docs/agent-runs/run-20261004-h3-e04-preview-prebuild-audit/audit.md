# H3-E04 Preview Render Scoped-Locator Prebuild Audit

**Task:** `H3-E04-PREVIEW-RENDER-SCOPED-LOCATOR-PREBUILD-AUDIT`

**Status:** `E04_PREBUILD_ORACLES_READY`

**Core:** `h3-e04-core-v1.0.0` (`25533df954bbba6f181940b7ca0e76bb2f00751f56cdd2c1e0b201658a551852`)

**Scoped locator contract:** Git blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

**Audit base:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`

## Scope and method

Read-only source and contract inspection only. No ffmpeg or ffprobe command was executed. The audit inspected `src/vip_fvs/local_preview.py`, `src/vip_fvs/real_plan.py`, `src/gate3/render_adapter.py`, the E04/E03 frozen cores and Atlas node records, and focused local preview tests. The synthetic Gate-3 adapter is a test harness; it is not the real preview path and does not establish the behavior of `LocalPreviewAdapter`.

The E04 core markdown hashes to the supplied core SHA. The scoped locator contract is the supplied Git blob and states that a locator is an observation, a path hash followed by a tool reopening that path does not prove which bytes the tool consumed, and measured operations must consume verified private snapshot bytes or bytes bound to a stable handle whose consumed bytes remain digest-bound. A stable descriptor alone does not prevent in-place mutation.

## Finding: ffmpeg consumes a mutable external locator

`LocalPreviewAdapter.render_preview` reads `source_path` into `before_bytes` and verifies its SHA-256 against `authorization.source_sha256` (`src/vip_fvs/local_preview.py:353-359`). It then passes the same external path string to ffprobe (`:361-364`) and ffmpeg (`:393-402`). It reopens and hashes the path after render (`:430-432`) and refuses publication if bytes or byte count differ. The tool does not consume the already hashed byte buffer, a private verified snapshot, or a source descriptor whose bytes are protected against in-place mutation.

Therefore the current path is **hash → external path reopen by tools → post-hash**, not verified-snapshot/stable-consumed-byte binding. A mutation that remains present at the post-check is rejected. This does not prove what ffprobe/ffmpeg consumed: an in-place mutation during tool execution followed by restoration before the post-check can pass the before/after equality check while the tool has consumed different bytes. The current flow cannot establish the locator contract's required byte binding.

## Source identity and plan authority

The existing REAL single-placement plan path has meaningful upstream binding. `build_real_edit_plan` validates the sealed ReviewBundle and exact ACCEPT HumanDecision pins (`real_plan.py:119-138, 200-229`), loads the byte-bound refinement, checks its evidence digest/source probe authority and Gate-3 binding eligibility (`:168-197`), checks `source_content_digest` against the bundle's source SHA (`:223-226`), and pins the source revision and evidence digest into the plan (`:261-282`). The source-to-timeline mapping is direct 1/1 PTS mapping with the same timebase (`:48-105`).

The renderer checks plan digest, placement digest, mapping digest, source revision, source digest, tool digests/configuration, selected stream, source-PTS interval, timebase, and the referenced PTS evidence digest/endpoints (`local_preview.py:270-323, 332-348, 357-359`). This supports refusal of a mismatched plan/source/tool or a non-binding plan produced through the normal sealed builder. The render-time check is not an independent reconstruction of all sealed plan/review/decision lineage; it relies on `RealPlanArtifacts` from the builder.

`PreviewAuthorization` closes its own record digest over scope, plan/source/placement/mapping/output-root/tool/limit and lineage fields, and refuses a non-preview scope or production/export grants (`local_preview.py:99-176`). However, review-bundle and human-decision digest/ref fields are optional and may be empty (`:122-126, 142-145`); there is no constructor requirement that the lineage be present. E04's future generalized authorization should require the sealed review/decision lineage required by its core, rather than treating optional fields as sufficient.

## Temporal authority and render argv

The current path reads integer half-open `source_pts` bounds and a rational source timebase from the pinned refinement, validates the mapping timebase and confirms both endpoints occur in digest-verified probe evidence (`local_preview.py:303-348`). The ffmpeg filter embeds those integer endpoints directly as `trim=start_pts=...:end_pts=...`, uses `-copyts`, and sets the output video track timescale from the source timebase denominator (`:393-398`). No seconds-to-frame or seconds-times-nominal-FPS arithmetic appears in this path. The argv is a tuple passed as a list with `shell=False`; tool digests and a configuration digest are checked before invocation (`:285-296, 361-364, 393-402`).

The `source_pts` claim depends on the binding-eligible refinement and its verified evidence artifact. The producer should retain this measured PTS/timebase authority through any multi-placement extension; semantic seconds or nominal FPS must not replace it.

## Current single-placement limitations and E04 future oracles

The current `RealPlanArtifacts` shape is one placement, one mapping, and one projected decision (`real_plan.py:108-117`). Its builder creates one `TimelinePlacement` (`:258-260`), and the adapter consumes that placement and mapping. The current path therefore does not establish generalized multi-placement ordering or same-domain gap/overlap behavior. H3-E04's frozen core already requires deterministic contiguous video-only multi-placement support and fail-closed rejection of gaps, overlaps, incompatible timeline domains, unsupported streams, and ambiguous audio policy.

At source probe time the adapter filters to video streams, confirms the selected video stream and timebase, then maps only that video stream and supplies `-an` (`local_preview.py:369-379, 394-398`). It does not reject audio streams or make an explicit audio-policy decision; audio is silently omitted. That is inadequate for the E04 core's fail-closed stream/audio oracle. E04 should accept only the documented supported video-only layout, or require a separately explicit supported audio policy; it must not silently discard unsupported/ambiguous streams.

## Output and integrity observations

The adapter stages under the authorized output root in a newly created private directory, uses an output path that did not previously exist, bounds timeout and output file size, probes the result, requires exactly one video stream, checks its timebase and expected integer `duration_ts`, hashes/counts the output, and publishes with a non-overwriting hard link (`local_preview.py:294-296, 384-449`). An existing final output becomes `OUTPUT_EXISTS` and is not overwritten (`:434-439`). The final artifact records output SHA-256/byte count, before/after source hashes/counts, source revision, stream/timebase/PTS values, plan/mapping/authorization and tool identities, argv, and false production/export eligibility (`:179-207, 440-446`).

The output path checks require absolute local paths, equality to the authorized root, a safe plan ID, containment after path resolution, and separation of source/output roles (`:43-58, 278-285, 380-386`). These checks are useful baseline oracles. E04 must retain them for every placement and the final publication path.

One boundedness gap is visible: subprocess calls use `capture_output=True`, but the returned stdout/stderr byte lengths are not checked against an authorization limit. Error excerpts are bounded after capture; capture allocation itself is not. The frozen E04 core already requires bounded timeout/output bytes, so this is a product implementation gap, not a reason for a core successor.

## Scoped-contract impact classification

**Disposition: `CORE_SUCCESSOR_NEEDED`.**

This disposition is narrowly for the scoped locator's concrete byte-consumption binding requirement, which the frozen E04 core does not explicitly state. Its current requirements to hash before/after and refuse a changed source do not rule out the hash/reopen/restore race. The E04 successor core must require the render tools to consume private verified snapshot bytes, or an equivalent stable consumption mechanism that prevents in-place mutation from changing consumed bytes and binds those consumed bytes to the authorized digest. A stable descriptor without mutation protection is insufficient under the supplied contract.

This is a contract update required before E04 implementation. Separately, the frozen core already requires sealed review/decision lineage, explicit stream/audio rejection, generalized timeline validation, and bounded timeout/output bytes. The current implementation gaps in those areas are product repairs against the existing core, not further successor-core deltas. No product changes are made by this audit. The pre-existing FVS path is not claimed compliant with the new locator contract.

## Dependency readiness

At this audit base, the current Atlas lists H3-E03 as `DIRTY_BY_CONTRACT_DELTA` with no candidate generation or verification ref (`atlas.json` around lines 1803-1863). H3-E04 is `PLANNED`, depends on H3-E03 as `HARD_BUILD_DEPENDENCY`, and has no launch overlay (`around lines 1869-1917`). Thus the E03 hard dependency is **not currently evidenced as complete** in repository state. This audit does not dispatch or authorize E04 build work. Reconcile the exact E03 candidate/head and the scoped-locator successor-core fingerprint before any E04 launch.

## Suggested implementation oracles (no commands run here)

1. Each source is copied/read into a private immutable snapshot before the tool call; compute the digest from those exact bytes and point both ffprobe and ffmpeg at the snapshot (or demonstrate an equivalent protected mechanism). Mutate/replace the external locator after snapshot creation; tools must still consume the bound bytes. Ensure no successful artifact is published if snapshot/consumed-byte integrity fails.
2. Mutate the external locator during the render, including mutate-then-restore; the output must still be sourced from the verified snapshot or the attempt must refuse. A simple post-hash-only oracle is insufficient.
3. Reject any plan/authorization outside `NON_PRODUCTION_PREVIEW`, any production/export flag, unsafe root/path, source revision/digest mismatch, placement/mapping/plan digest mismatch, tool/config digest mismatch, or missing sealed review/decision lineage.
4. Reject non-binding or non-`MEASURED` timing evidence and missing/mismatching source PTS evidence. Derive ffmpeg cut args only from the measured integer source-PTS interval and compatible timebase; statically assert no seconds × nominal FPS cut conversion.
5. For generalized plans, reject timeline gaps, overlaps, mixed timeline domains/timebases, unsupported stream layouts, and unapproved audio handling. Accept only explicitly supported cases.
6. Reject pre-existing output collisions and path escapes; leave source immutable; verify output stream count/type, timebase and duration, then persist its exact SHA-256 and byte count plus source, plan, authorization and tool identities.
7. Enforce the frozen core's bounded subprocess output requirement at the capture boundary, as well as bounding diagnostic excerpts.

No tests or media tools were run because this is a read-only prebuild audit and the task expressly prohibits ffmpeg execution.
