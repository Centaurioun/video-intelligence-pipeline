# Gate-3 Selected-Candidate Runtime Certification Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Independently certify the exact statically frozen Gate-3 selected SHA through RT-01–RT-04 using synthetic/local target-Mac evidence without modifying code.

**Architecture:** A fresh DeepSeek Harness root starts after Root Epoch 1 has closed. It receives one exact frozen selected SHA, creates a clean certification workspace, executes bounded runtime groups under the one-heavy-lease rule, delegates non-conflicting read/analysis work to fresh children, persists evidence, and stops on any load-bearing failure rather than patching.

**Tech Stack:** macOS target environment, Python 3.14.7 target compatibility, local FFmpeg/ffprobe 9.0.1 where required by the frozen runtime contract, Git, synthetic local media/fixtures only.

**Spec:** `docs/superpowers/specs/2026-09-14-gate3-selected-candidate-orchestration-design.md`

## Global Constraints

- Input is one exact statically certified selected SHA supplied by the runtime handoff.
- Runtime root is certification-only: no production-code/schema/test patching.
- Synthetic/local fixtures only; no protected/archive media.
- No provider/cloud/model calls or downloads.
- One heavy FFmpeg/runtime lease at a time.
- Python-only independent work may overlap a heavy group only if artifact/worktree separation proves it cannot contaminate timing/resource evidence.
- RT-04 resource/timing/restart evidence runs in isolation.
- Any load-bearing FAIL is persisted and stops the campaign.
- PASS claims require fresh commands and exact attributable artifacts.

---

### Task R0: Fresh validator preflight

**Files:**
- Create runtime ledger: `docs/agent-runs/run-20260914-gate3-selected-runtime-v1/ledger.md`
- Lane evidence under `docs/agent-runs/run-20260914-gate3-selected-runtime-v1/lanes/`
- No source-code writes.

**Interfaces:**
- Consumes: exact frozen selected SHA and its static freeze/provenance artifact.
- Produces: clean target-Mac validation workspace and verified tool/runtime inventory.

- [ ] Verify the supplied selected SHA exists and matches the static freeze artifact.
- [ ] Create/enter a clean isolated certification worktree at exactly that SHA.
- [ ] Verify working tree is clean and record all pre-existing local state outside the worktree without deleting it.
- [ ] Record `python3 --version`, `ffmpeg -version`, `ffprobe -version`, platform details and exact command paths.
- [ ] Verify synthetic fixture recipes/catalog are available; do not substitute protected media.
- [ ] Verify heavy lease mechanism is available and no competing heavy Gate execution is active.
- [ ] Run static smoke verification: `python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v`, `python3 scripts/verify-gate3.py`; if the frozen SHA no longer passes statically, record FAIL and stop.
- [ ] Commit only runtime ledger/preflight evidence.

### Task R1: RT-01 source timing and local-tool agreement

**Files:**
- Runtime evidence artifacts only; no code changes.

**Interfaces:**
- Consumes: CFR control, discriminating VFR, rational-rate/non-zero-origin, duplicate-PTS ordinal, reorder/`ctts`, edit-list, multitrack synthetic probes.
- Produces: attributable measurement/verifier timing evidence.

- [ ] Acquire heavy lease.
- [ ] Generate/re-generate synthetic fixtures only from committed recipes.
- [ ] Measure selected stream, source PTS/frame ordinals, VFR classification and supported origin/timing behavior through the selected Gate-3 path.
- [ ] Independently cross-check supported timing facts with local FFmpeg/ffprobe.
- [ ] Verify duplicate PTS retain distinct presentation ordinals.
- [ ] Verify nominal FPS never creates binding exact frame coordinates.
- [ ] Verify unsupported reorder/edit-list/multitrack cases fail closed unless deterministic support is actually present.
- [ ] Persist raw command summary, structured measurements, verifier report and fixture digests.
- [ ] Release heavy lease.
- [ ] Mark RT-01 PASS only if every contract condition is satisfied; otherwise mark FAIL and stop.

### Task R2: RT-02 adversarial authority attacks

**Files:**
- Runtime adversarial ledger/evidence only.

**Interfaces:**
- Consumes: exact frozen selected SHA and synthetic files/digests.
- Produces: honest-chain positive evidence plus negative evidence for each known attack.

- [ ] Use fresh isolated artifacts and run the exact wrong-CFR-bytes with their real wrong-byte digests while asserting expected VFR classification; require rejection.
- [ ] Tamper VFR strings with otherwise honest paths/digests; require rejection.
- [ ] Use invented digests; require rejection.
- [ ] Remove required measurement paths; require fail-closed.
- [ ] Exercise full M-8 malformed set including bool endpoints and list/dict enum-shaped values; require deterministic disposition and no exception.
- [ ] Exercise same/contradictory verifier identity; require rejection.
- [ ] Exercise wrong subject/digest/stream; require rejection.
- [ ] Exercise wrong candidate SHA, fake pass count, mismatched run/manifest/resource evidence; require rejection.
- [ ] Run the honest exact chain; require eligibility/PASS where the contract says it should pass.
- [ ] Persist one row per attack with exact input identity, expected result, observed result and evidence path.
- [ ] Mark RT-02 PASS only if honest path passes and every attack fails closed without crash; otherwise FAIL and stop.

### Task R3: RT-03 full synthetic Task-35/36 chain

**Files:**
- Runtime chain artifacts only; no source changes.

**Interfaces:**
- Consumes: canonical synthetic fixture set.
- Produces: full source→render→reverse→QC→receipt attributable chain.

- [ ] Acquire heavy lease if render adapter or fixture generation requires it.
- [ ] Execute source refinement from named synthetic bytes.
- [ ] Create synthetic editorial decision/plan/placement under existing authority.
- [ ] Execute synthetic non-production render.
- [ ] Persist rendered-output mapping.
- [ ] Reverse-resolve rendered coordinates to timeline/source under T10.
- [ ] Execute independent verifier coverage and technical QC.
- [ ] Build exact receipt against the same candidate/run/evidence.
- [ ] Assert no production eligibility or real-editorial authority appears.
- [ ] Inject mapping/source/stream/QC/attestation mismatch variants and require fail-closed.
- [ ] Release heavy lease.
- [ ] Mark RT-03 PASS only if the honest chain round-trips under declared exact/quantized rules and all mismatches reject; otherwise FAIL and stop.

### Task R4: RT-04 isolated durability, resource and restart campaign

**Files:**
- Runtime resource/manifest/restart evidence only.

**Interfaces:**
- Consumes: exact selected SHA, authoritative runner/manifest/lease/receipt.
- Produces: isolated whole-run ceilings, fresh-process durability and restart evidence.

- [ ] Ensure no unrelated heavy workload is active; this task must run in isolation.
- [ ] Acquire the single heavy lease.
- [ ] Run the authoritative full Gate-3 suite and record wall clock over the entire run including final phases.
- [ ] Measure transient media/disk usage and heavy concurrency; enforce current ceilings (wall <= 300 s, transient media <= 256 MiB, heavy concurrency = 1).
- [ ] Verify persisted run-manifest digest and all referenced durable artifact paths from a fresh process.
- [ ] Verify exact candidate/run/attempt identity survives fresh-process readback.
- [ ] Exercise live-owner lock rejection.
- [ ] Exercise stale/dead-owner bounded recovery without creating concurrent heavy ownership.
- [ ] Exercise deterministic restart/idempotency behavior and verify a new attempt identity where required.
- [ ] Verify receipt/resource consistency is recomputed, not trusted from a contradictory summary.
- [ ] Release heavy lease.
- [ ] Mark RT-04 PASS only if all durability/resource/restart conditions hold; otherwise FAIL and stop.

### Task R5: Runtime certification closeout

**Files:**
- Runtime ledger and final runtime certification report only.

**Interfaces:**
- Consumes: RT-01–RT-04 PASS evidence.
- Produces: exact runtime disposition for later Gate-3 maturity adjudication.

- [ ] Re-verify the selected SHA and ensure no source/test/schema/script code changed during runtime certification.
- [ ] Verify each RT group artifact is attributable to the same frozen selected SHA and correct run/attempt identities.
- [ ] Run fresh final static smoke check required by verification-before-completion.
- [ ] Produce one final report with RT-01–RT-04 states, evidence paths, environment/tool versions, non-claims and unresolved `NOT_OBSERVED` items.
- [ ] If all four groups PASS, return `GATE3_SELECTED_RUNTIME_CERTIFICATION_PASS`; do not promote maturity yourself.
- [ ] If any group failed, preserve `GATE3_SELECTED_RUNTIME_CERTIFICATION_FAIL` and stop without repairs.
