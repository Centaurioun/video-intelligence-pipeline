# Root-O VIP-FVS 012 Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore the ordinary real-source preparation path on ffprobe output shapes that combine frames and packets, without weakening source-native PTS authority.

**Architecture:** Keep the probe command and all cross-binding contracts unchanged. Normalize only the measured frame-record projection inside `real_source_service.py`: direct `frames` remains accepted; when absent, `packets_and_frames` is filtered to `type == "frame"`. Both diagnostic and endpoint-authority readers consume the same projection so packet records cannot become exact frame boundaries.

**Tech Stack:** Python 3.14 project venv, pytest, installed local ffprobe/ffmpeg for command-only generated-media verification.

**Spec:** `docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`

## Global Constraints

- Base SHA: `458960a855800ff915a7ab26f7f511f6dcfbf557`.
- Root id: `root-o-remediation-vipfvs-012`.
- Product write path: `src/vip_fvs/real_source_service.py` only.
- Test write path: `tests/vip_fvs/unit/test_real_source_service.py` only.
- `src/vip_fvs/real_source_probe.py` and `src/vip_fvs/source_adapter.py` are read-only.
- No provider/model calls, downloads, protected/archive media, production export, Gate promotion, main mutation, destructive Git, or force push.
- TDD is mandatory; watch the regression fail before product edit.
- Semantic/provider timestamps remain non-authoritative; exact endpoints remain source-native measured frame PTS/timebase only.

## Review Focus

- A `packets_and_frames` payload with packet rows interleaved must admit only `type=="frame"` rows.
- Wrong-stream frame rows must remain excluded.
- Legacy `frames` payload behavior must remain byte/semantic compatible.
- Malformed merged rows must not be coerced into PTS authority.
- A real installed-ffprobe generated-media probe must progress past `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` without fabricating timestamps.

---

### Task 1: Pin the merged ffprobe-shape regression

**Files:**
- Modify: `tests/vip_fvs/unit/test_real_source_service.py`

**Interfaces:**
- Consumes: existing `RealSourceProbeBinding`, `_frame_presentation_pts`, and preparation helpers.
- Produces: regression expectations for direct and merged ffprobe frame records.

- [ ] **Step 1: Add a failing merged-shape test**

Add a test constructing the same minimal probe shape used by existing service tests, but with:
- no top-level `frames`;
- top-level `packets_and_frames`;
- interleaved `{"type":"packet", ...}` and `{"type":"frame", ...}`;
- at least two frame records for the selected stream;
- one frame for a different stream.

Assert the frame projection returns only selected-stream frame presentation ticks, preserving order/multiplicity.

- [ ] **Step 2: Verify RED**

Run the exact new node.

Expected: FAIL because current code returns `()`.

- [ ] **Step 3: Add negative controls before implementation**

Add tests proving:
- packet-only merged payload -> no frame ticks;
- merged entry with missing/wrong `type` -> not frame authority;
- wrong-stream frame -> excluded;
- direct `frames` shape -> unchanged expected ticks;
- malformed timestamp alias falls through only to another valid integer presentation alias, never float/DTS coercion.

- [ ] **Step 4: Run focused tests and record expected RED set**

Expected: only merged-shape positive behavior fails; legacy/negative controls either already pass or fail only where the missing projection is causal.

### Task 2: Implement one shared frame-record projection

**Files:**
- Modify: `src/vip_fvs/real_source_service.py`
- Test: `tests/vip_fvs/unit/test_real_source_service.py`

**Interfaces:**
- Produces: one private helper that yields measured frame records from accepted ffprobe payload shapes.
- Consumers: `_frame_presentation_pts` and diagnostic `_observed_pts`.

- [ ] **Step 1: Implement the minimal helper**

Add one private helper with these semantics:

```text
if payload["frames"] is a list:
    consume those records as the direct frame shape
elif payload["packets_and_frames"] is a list:
    consume only Mapping records whose type == "frame"
else:
    no frame records observed
```

Do not normalize packet rows into frames.

- [ ] **Step 2: Route `_frame_presentation_pts` through the helper**

Keep:
- selected-stream check;
- alias order `best_effort_timestamp -> pts -> pkt_pts`;
- exact integer/string-integer conversion only;
- order and duplicate multiplicity.

- [ ] **Step 3: Route diagnostic `_observed_pts` frame reading through the same helper**

Keep packet diagnostics separate. Do not let packet PTS become frame endpoint authority.

- [ ] **Step 4: Verify GREEN**

Run:
```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/vip_fvs/unit/test_real_source_service.py -q -p no:cacheprovider
```

Expected: 0 failed/errors.

### Task 3: Prove the real local toolchain compatibility

**Files:** Read-only command verification.

- [ ] **Step 1: Generate bounded local media using the already-installed ffmpeg**

Use only temporary/generated local media; no protected/archive source.

- [ ] **Step 2: Run the product's exact ffprobe argv**

Record top-level keys and counts of merged frame/packet rows.

- [ ] **Step 3: Drive the measured payload through the repaired service path**

Required:
- frame presentation ticks observed;
- failure is not `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`;
- no packet-only tick is accepted as an exact endpoint.

- [ ] **Step 4: Run VIP-FVS regression**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/vip_fvs -q -p no:cacheprovider
```

Expected: 0 failed/errors; reconcile existing xfails.

- [ ] **Step 5: Run Root-G exact protected 132-node surface**

Expected: exactly 132 passed.

### Task 4: Review and durable handoff

**Files:**
- Write only authorized Root remediation evidence paths from the task packet.

- [ ] **Step 1: Request fresh code review**

Reviewer attempts to falsify packet/frame separation, stream filtering, temporal authority, and legacy-shape compatibility.

- [ ] **Step 2: Re-run focused tests after review**

No completion claim without fresh output.

- [ ] **Step 3: Audit changed paths**

Require no product/test changes outside the two authorized paths.

- [ ] **Step 4: Push non-force and fetch back**

Require local == remote.

- [ ] **Step 5: Terminal state**

Success:
`ROOT_O_REMEDIATION_VIPFVS_012_COMPLETE`

Otherwise preserve evidence and return exact blocker.
