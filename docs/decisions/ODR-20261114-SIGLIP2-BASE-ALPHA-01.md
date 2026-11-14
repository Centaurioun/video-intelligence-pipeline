# OWNER DECISION RECORD: ODR-20261114-SIGLIP2-BASE-ALPHA-01

**Title:** Narrow SigLIP2 Base Single-Video Technical Alpha Authorization  
**Decision Date:** 2026-11-14T03:50:33Z  
**Authority:** Repository Owner, Explicit CONDITIONAL ALPHA IMPLEMENTATION GO  
**Status:** APPROVED — SCOPED OWNER EXCEPTION ONLY; GATE B NOT PROMOTED  
**Governing Authority & Precedents:**
- `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`
- `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`
- `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`
- `docs/project/15_2026-11-14_ALPHA_TEAMWORK_REVIEW_PACKET.md`

---

## 1. Context & Reconciled Decision

1. **Gate B Remains Blocked:** Gate B remains strictly `NO_GO_BLOCKED` for full repository migration, SigLIP2 SO400M, three-way benchmarks, multi-video archive rollout, and production release. ADR-0002 and historical SigLIP1 V1 completion evidence remain fully preserved.
2. **Narrow Bounded Exception:** An explicit, narrow, versioned exception is granted exclusively for Campaign `SIGLIP2_BASE_SINGLE_VIDEO_ALPHA_20261114` on branch `alpha/siglip2-base-single-video-20261114` at baseline `main@7d906c92993a51592d60467db7bfd3d215d1b3d9` and initial campaign HEAD `e2f8f0423af7d5a9faf59ba9505ee5792db853c7`.
3. **Authorized Scope:** Permits the execution of tasks A00 through A06 under Teamwork orchestration for the sole purpose of personal technical evaluation by the Owner.

---

## 2. Authorized Operations

- **Single Candidate Video:** Bounded local verification, filesystem metadata inspection, SHA-256 calculation, source snapshotting, FFprobe/FFmpeg coarse sampling, indexing, and querying of exactly one video:
  - Path: `/Users/yusuf/Movies/kolaj-1-uzun.mp4`
  - Expected SHA-256: `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`
  - Source media must remain strictly immutable (no modification, transcoding in place, or deletion).
- **Pinned Local Model:** Local loading, offline tokenizer verification, and inference of the pinned SigLIP2 Base checkpoint:
  - Model: `google/siglip2-base-patch16-224`
  - Pinned Revision: `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`
  - Expected Weights SHA-256: `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`
- **Cold Persistence & Reopening:** Cold persistence of the single-video index to SQLite and vector files, termination of the writing process, and fresh-process natural language querying without video decoding or re-indexing.
- **Offline Environment Activation:** Provisioning and running within the campaign's isolated `.venv` using exclusively pre-cached dependencies.
- **Attributable Timebase & Integrity:** Verification of attributable source PTS/timebase, known dance studio moments, and fail-closed security/provenance checks.

---

## 3. Explicit Exclusions & Prohibitions

1. **No Network Access:** No remote model downloads, Hugging Face Hub egress, API calls, or external network activity. All model/processor loading must enforce `local_files_only=True`.
2. **No Additional Media:** No access to protected archives, multi-video datasets, or unapproved source files.
3. **No Out-of-Scope Features (Feature Freeze):** Strict adherence to the Feature Freeze. All deferred commitments `D01–D09` remain completely excluded:
   - `D01`: SigLIP2 SO400M authentic implementation/verification (`google/siglip2-so400m-patch14-384`).
   - `D02`: ADR-0002 3-Way Benchmark (V1 Base vs SigLIP2 Base vs SO400M).
   - `D03`: Gate-0 formal diagnostic experiment, metadata baseline, and blinded human/editor relevance evaluation.
   - `D04`: Gate-2 real scale, restart, failure/recovery performance studies, queue/caching/concurrency optimization.
   - `D05`: Multi-source and full-archive rollout / scalable inventory.
   - `D06`: Gate-3 source-native interval refinement to exact edit cut boundaries, human editorial decisions, sealed edit plans.
   - `D07`: Render/export and technical/editorial QC pipeline.
   - `D08`: CodeScene legacy maintainability debt refactoring.
   - `D09`: Existing draft PR / portfolio cleanup and optional observability studies.
4. **No Gate Promotion:** This ruling does not promote Gate B or approve production release.

---

## 4. Expiration & Termination

- This authorization expires automatically upon Owner acceptance of Milestone A06 or on **2026-11-20T23:59:59Z**, whichever occurs first.
- The campaign halts immediately upon delivery of the A06 Owner runbook and acceptance demonstration.
