# Digest-Bound Media Source Implementation Plan

> **For agentic workers:** This plan is a future implementation handoff. Do not execute until the owner approves the design and plan. Use the repository's current Remaining Work Atlas controller and lane protocol; this plan does not override task authority, exact dependency heads, or exclusive path ownership.

**Goal:** Provide E04 and E05 one attempt-scoped local primitive that supplies seekable media-tool input from bytes copied and verified against an expected SHA-256.

**Architecture:** Add the narrow primitive under `src/vip_fvs/`. It streams a bounded external source into a private temp file, verifies the copied file before minting an opaque live capability, and makes the non-shell media-tool runner consume only that capability. E04 and E05 own separate acquisitions and bind parser/tool evidence to the exact acquisition, input slot, digest, byte count, attempt, executable, and config.

**Tech Stack:** Existing Python standard library (`hashlib`, `os`, `pathlib`, `tempfile`, subprocess facilities); existing FFmpeg/ffprobe integrations and repository test framework. No new runtime dependency is planned.

**Spec:** [2026-10-05-digest-bound-media-source-design.md](../specs/2026-10-05-digest-bound-media-source-design.md)

## Global Constraints

- Keep the initial owner under `src/vip_fvs/`; do not broaden to `src/gate3/`, B05/indexing, or a global utility package.
- Verify SHA-256 over the exact bytes written to and reopened from the private snapshot; enforce a byte limit during streaming.
- Never pass the mutable external source locator to ffprobe/ffmpeg as a media input.
- Keep the live private snapshot until every child process and parser that consumes it has completed.
- Preserve source bytes, source metadata, source permissions, archive layout, and existing evidence-class meanings.
- Do not claim path/database atomicity or same-UID/root mutation resistance.
- Same-UID malicious mutation of the private copy remains outside the design threat model; if that becomes in scope, stop and redesign the isolation boundary.
- No production/export/provider/cloud/model-download/protected-media/Gate-promotion authority is added.
- E04 and E05 use generated/synthetic media fixtures for automated FFmpeg integration checks.
- No semantic timestamp becomes an edit boundary.

## Review Focus

- Expected digest mismatch, truncated/over-limit copy, and disk/read failures produce no capability and no media-tool invocation; private directory/file protections are explicit and set before media bytes are written.
- A launcher cannot accept or substitute the original locator when constructing media input argv.
- Snapshot mutation, path reuse after lifetime, owner crash with a surviving child, cleanup races, and concurrent attempt cleanup fail closed without publishing successful evidence.
- E04 producer evidence and E05 independent verifier evidence bind the same digest and their own tool/config/input acquisition identities.
- Missing tool/platform compatibility remains `NOT_OBSERVED`; no unsupported `/dev/fd` behavior is assumed.

---

## Planned files and ownership

| Path | Responsibility |
|---|---|
| `src/vip_fvs/media_source.py` (new; final name follows local naming conventions) | Bounded acquisition, private temp lifecycle, opaque capability creation/expiry, digest/size checks, cleanup. |
| `src/vip_fvs/tool_input.py` or the existing narrow E04/E05 runner modules | Validate live capability and build non-shell ffmpeg/ffprobe input argv and invocation evidence. Avoid a second generic runner if existing adapters can consume the capability directly. |
| `src/vip_fvs/local_preview.py` | E04 producer path uses the capability for source-consuming tools and records input/tool evidence. |
| `src/vip_fvs/real_preview_verifier.py` | E05 independently reacquires and verifies its own input; binds its parser output to its own capability. |
| `src/vip_fvs/real_preview_qc.py`, `src/vip_fvs/real_preview_receipt.py` | Only if implementation proves a direct field-validation change is needed to refuse missing/mismatched input bindings; preserve current evidence semantics. |
| `tests/vip_fvs/unit/test_media_source.py` (new) | Acquisition, capability boundary, digest, byte limit, cleanup, lifetime, mutation and concurrency behavior. |
| `tests/vip_fvs/unit/test_media_tool_input_binding.py` (new or existing focused test) | Final argv/input slot, external-locator refusal, tool/config/evidence joins. |
| Existing E04/E05 synthetic integration tests | Run actual local ffprobe/ffmpeg on generated fixture files and prove compatibility for snapshot paths and seeking/multiple passes. |

Path assignment for concurrent implementation lanes must be resolved from the current frozen E04/E05 cores and candidate handoffs. Do not let two writers own a shared module or test file.

## Task 1: Freeze exact authority and target-tool capability

**Files:** Read-only inspection of the v1.0.1 E04/E05 successor cores, current E03 dependency, current E04/E05 candidate paths, and `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md` blob. Record exact base, accepted dependency heads, and exclusive ownership in the current task ledger.

- [ ] Resolve one current accepted E04/E05 dependency set and confirm the v1.0.1 core digests above.
- [ ] Inspect the pinned local ffprobe/ffmpeg identity and existing generated-fixture integration entrypoints.
- [ ] Add an executable generated-fixture compatibility check to the future implementation task before choosing any descriptor route. The named private-path transport is default; any `/dev/fd`, `fd:` or pipe alternative remains unused unless it passes the exact target-tool checks.
- [ ] If exact core/dependency authority differs, record a consumed-contract delta and stop affected BUILD until reconciled.

## Task 2: Implement bounded private snapshot acquisition

**Files:** `src/vip_fvs/media_source.py`; `tests/vip_fvs/unit/test_media_source.py`.

**Interface contract:** factory consumes `source_occurrence`, external locator, `expected_sha256`, `attempt_id`, and `max_bytes`; it returns a context-managed live capability only after exact copy validation. The capability provides verified digest, byte count, occurrence/acquisition/attempt IDs, and an internal private tool-input locator. It is not constructible from caller-supplied fields or serialized evidence.

- [ ] Add behavioral RED tests for wrong expected digest, unreadable source, symlink/non-regular source policy, over-limit copy, injected short write, and truncated copy; assert no media tool can be launched because no capability exists.
- [ ] Run only the focused new unit test and capture the behavioral RED evidence.
- [ ] Implement an atomically created `0700` attempt-private directory and an exclusive no-follow `0600` snapshot file before media bytes are written; do not rely on ambient umask. Add streaming copy/SHA-256 in bounded chunks, byte cap enforcement, output flush/close, read-only reopen and rehash, and opaque capability minting.
- [ ] Add behavioral RED/GREEN tests for source replacement after acquisition, source mutation during copy, source mutation after copy, and post-snapshot corruption before tool use. Distinguish expected digest authority from stat diagnostics.
- [ ] Ensure failure cleans only paths created by the acquisition; ensure normal context exit closes and removes only that lease's file/directory.
- [ ] Run focused unit tests and inspect filesystem state to prove the original source content, metadata, and permissions are unchanged.

## Task 3: Bind subprocess inputs and evidence to capabilities

**Files:** capability runner module (existing or narrowly new), `tests/vip_fvs/unit/test_media_tool_input_binding.py`.

- [ ] Add tests showing a runner accepts a live capability and produces non-shell argv naming its private input slot.
- [ ] Add tests rejecting a bare original locator, arbitrary path, expired token, input-slot swap, wrong acquisition ID, and a parser record whose digest/count differs from the capability.
- [ ] Bind executable digest/identity, normalized config/argv recipe, actual invocation digest, attempt ID, source occurrence, acquisition ID, expected/verified source digest, byte count, and tool-input role.
- [ ] Keep raw temp paths out of durable identity fields; allow only bounded local diagnostics. Define replay using a new same-digest snapshot plus the normalized invocation recipe.
- [ ] Run unit tests; verify no shell interpolation or source-path fallback exists in the final argv construction path.

## Task 4: Integrate E04 preview production

**Files:** `src/vip_fvs/local_preview.py`; existing E04 unit/integration tests; E04 run artifacts.

- [ ] Add a failing test in which the external source changes or is replaced after authorization but before source-tool open; the current pathname path must fail the test, demonstrating why a shared capability is needed.
- [ ] Route source-consuming ffprobe/ffmpeg calls through one verified snapshot capability and reject source-path fallback.
- [ ] Keep the capability alive until all source-consuming child processes and parser evidence are complete; supervise the attempt's process group, terminate and reap on handled timeout/cancellation, and exercise child wait/termination before cleanup.
- [ ] Add/extend generated-fixture integration coverage for source seeking and multiple tool passes against the named private path.
- [ ] Bind preview producer/parser evidence to the snapshot acquisition, digest, count, tool identity/config and attempt; retain source locator only as occurrence identity and diagnostic observation.
- [ ] Run E04 focused tests and its generated-media integration test under the current HEAVY_CPU/FFMPEG lease policy.

## Task 5: Integrate E05 independent verification

**Files:** `src/vip_fvs/real_preview_verifier.py`; focused E05 tests and synthetic integration tests.

- [ ] Add a failing test for mutation/replacement of the original locator between E04 completion and E05 verification. It must not allow E05 to hash the locator and then probe a reopened locator.
- [ ] Independently acquire a fresh snapshot using the authorized expected digest; do not retain or trust E04's temporary path.
- [ ] Probe only the verifier-owned digest-bound input and bind parser/tool output to that acquisition ID, source digest/count, tool identity/config and verifier attempt.
- [ ] Require upstream artifact/source digest agreement before technical QC or receipt success; preserve MEASURED technical evidence and all existing non-MEASURED classes unchanged.
- [ ] Run focused E05 verifier/QC/receipt regressions and generated-fixture ffprobe integration.

## Task 6: Adversarial lifecycle and concurrency regression

**Files:** the exact unit/adversarial test files assigned by the frozen task packet.

- [ ] Test cleanup does not run before a blocked subprocess completes; test failure/timeout waits or terminates child processes before releasing the lease.
- [ ] Test owner interruption with a surviving child: the child can write only attempt-private staging, cannot publish final output or seal evidence, and the snapshot is preserved until the child is confirmed exited; an unresolved orphan is never promoted on restart.
- [ ] Run two independent preview/verifier acquisitions concurrently and assert isolated input bytes, capability identities, and cleanup.
- [ ] Test premature token expiry and stale path reuse; require refusal without opening the stale path.
- [ ] Test snapshot mutation and same-UID limitation: detect ordinary pre/post corruption; explicitly keep malicious same-UID mutate-and-restore out of claimed acceptance unless a stronger approved isolation boundary is implemented.
- [ ] Test output/parser source digest mismatch and ensure no MEASURED/QC/receipt success.
- [ ] Test process interruption leaves no successful evidence; record any orphan cleanup limitation without sweeping unknown temp files.

## Task 7: Close the evidence contract and verify the exact candidates

**Files:** E04/E05-owned artifacts only; no broad schema or platform changes.

- [ ] Produce an evidence matrix mapping source occurrence, expected digest, verified copy digest/count, private input/acquisition ID, tool invocation/config, parser evidence, and consumer attempt for E04 and E05.
- [ ] Ensure E01/E04/E05 classes and locator semantics remain unchanged. Assert no output interprets a semantic timestamp as a cut or promotes editorial evidence to MEASURED.
- [ ] Run all focused tests named by the current exact frozen cores, generated-fixture media integrations, `git diff --check`, applicable workspace verification and secret audit before authorized push.
- [ ] Record the exact candidate commit/tree, consumed contract fingerprints, test outputs, problems, push status, and scope limitations in the authorized E04/E05 ledgers.
- [ ] Do not integrate to canonical `main`, run protected/archive media, or enter a later Gate without separate authority.

## Plan self-review

- **Spec coverage:** acquisition, byte limits, error refusal, API construction boundary, subprocess binding, E04/E05 ownership, evidence classes, seeking/multipass, concurrency, lifetime, cleanup/crash, source immutability, and threat-model caveats each have tasks above.
- **Placeholder scan:** no `TBD`, `TODO`, or unspecified generic implementation step is used; path names that depend on existing current code are explicitly resolved at Task 1 under exclusive path ownership.
- **Type consistency:** one live capability is created by the source factory, passed to the restricted runner, retained until child/parser completion, and independently reacquired by E05.
- **Review focus:** digest/copy failures and file visibility (Task 2), wrong input/lifetime/evidence (Task 3), E04 source race (Task 4), E05 independent source race (Task 5), cleanup/concurrency/crash/corruption (Task 6), and exact evidence class closure (Task 7) are covered.

## Execution boundary

This document is a plan, not authorization to start implementation. The required next step is owner review and approval of both the design and this plan. On approval, launch work only against the then-current E04/E05 authority, exact dependency heads, and isolated exclusive writer lanes.
