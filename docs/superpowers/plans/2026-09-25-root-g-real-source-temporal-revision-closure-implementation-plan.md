# Root G Real-Source Temporal + Revision Closure Implementation Plan

> For agentic workers: REQUIRED SUB-SKILL: use subagent-driven development or executing-plans; all behavior changes use TDD.

**Goal:** Close D-PROV-1 (real-source temporal authority) and D-REALPLAN-1 (decision-to-plan revision binding) in the two Root-G reserved product surfaces, with fail-closed behavior, no second container parser, and no duplicate measurement authority.

**Architecture:** Two independent bounded closures in one milestone.
- *Temporal:* `real_source_service.py` gains a locator-timebase admissibility gate, a frame-presentation-only authoritative endpoint projection, and a pre-publication measured-timebase cross-check that publishes the authoritative Gate-3 timebase. It never parses the container itself.
- *Revision:* `real_plan.py` gains an exact new-decision revision predicate, immediate same-plan prior-revision lineage routed through the existing `gate3.plan.new_revision`, and lineage-preserving save/load.

**Tech Stack:** Python 3.11+, `pytest`, stdlib `json`/`hashlib`. Existing in-repo modules only: `gate3.plan`, `gate3.pts`, `gate3.refinement`, `persistent_local_index.search.SearchHit`. No third-party addition.

**Spec:** `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md` (frozen; governs this plan).

**Global Constraints:**

- `IMPLEMENTATION_AUTHORIZED=false` at plan time:

```
PLAN_APPROVAL_DOES_NOT_AUTHORIZE_IMPLEMENTATION.
A separate explicit owner implementation authorization is mandatory.
The five-path test authority must be remotely durable before any test write.
```

- Writable paths are exactly five (spec §9.1), plus the two product paths (spec §1.3). Nothing else.
- **Never** edit: `src/vip_fvs/cli.py`, `src/gate3/**`, `src/vip_fvs/human_decision.py`, `schemas/vip_fvs/human_decision.json`, `src/vip_fvs/editorial_plan.py`, `tests/vip_fvs/unit/test_real_plan.py`, `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_local_preview.py`.
- No float timebase comparison, no nominal FPS, no `seconds × FPS`, no second `parse_iso_bmff_timing` call in `real_source_service.py`.
- No provider/model/network calls, no model or dependency download, no protected/archive media, no real-media execution, no render/export.
- No `main` mutation, no merge, no force push, no destructive Git, no Gate promotion.
- `_observed_pts` keeps its current body and semantics (diagnostic inventory only). `unit/test_real_source_service.py` must stay green and unedited.
- The REAL plan envelope's top-level keys must not change (spec §6.1).
- Every task ends with a bounded commit whose message names the task.
- Implementation must not begin before Task 0 passes.

**Review Focus:** fail-closed behavior over convenience; no silent equivalence between tick domains; no evidence-class promotion; lineage continuity across save/load; no unauthorized path touched.

---

## Interpreter and test-command convention

There is no root pytest configuration in this repository; tests import `vip_fvs`, `gate3`, and `persistent_local_index`, so both `src` and `experiments` must be importable. Resolve the interpreter in Task 0 and then use it consistently as `$PY` in every command below.

```
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/execution-portfolio-20260924-v1/real-source-editorial-contract-closure
PY=<resolved interpreter>            # see Task 0
export PYTHONPATH="src:experiments"
```

Task 0 records the exact resolved interpreter and the environment-recovery evidence. Do not install anything into a shared project environment; prefer a Goal-local environment if a prerequisite is genuinely missing (repository rule 52–57).

---

## Task 0 — Preflight: authority, base, ownership, environment

**Files:** none written. Read-only gate.

**Interface consumed:** authority records A4/A5, task packet A3, spec §1.4 and §10.

**Steps:**

1. Confirm the Root-G head equals the recorded base and the worktree is clean:

```
git -C /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/execution-portfolio-20260924-v1/real-source-editorial-contract-closure rev-parse HEAD
git -C /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/execution-portfolio-20260924-v1/real-source-editorial-contract-closure status --porcelain
```
   Expected: `d3b477db97541d7cd2775e7c42381eb4875de519` and empty status.

2. Confirm the target product blobs are unchanged (spec §13 trigger):

```
git -C <worktree> rev-parse HEAD:src/vip_fvs/real_source_service.py   # expect 7840268a5cd7775aeb7c64d09cbdd9a1cfe66058
git -C <worktree> rev-parse HEAD:src/vip_fvs/real_plan.py             # expect 02a5798d97b4133f82b69183137fd052f9717bc6
```

3. Confirm the five-path test authority is remotely durable and that implementation is still unauthorized:

```
git -C /Users/yusuf/Repos/video-intelligence-pipeline fetch --prune origin
git -C /Users/yusuf/Repos/video-intelligence-pipeline show \
  origin/execution/execution-portfolio-20260924-v1/bootstrap:.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-g-test-path-scope-amendment-20260925-v1.json | grep -n "total_contemplated_root_g_test_paths"
```
   Expected: `5`.

4. **HARD STOP unless an explicit owner implementation authorization exists.** Allocation is not write authority. Record the authorization reference. If it is absent, stop here and report the blocker.

5. Resolve the interpreter and record evidence:

```
python3 -c "import sys; print(sys.version)"
python3 -c "import numpy, PIL, pytest; print('ok')" 2>&1 || echo "MISSING_PREREQ: record exact command/error/runtime and recover per repository rules 52-57"
```
   Record the resolved absolute path as `$PY`.

6. Baseline the authorized suite (read-only):

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
```
   Expected: all currently-collected tests pass (265 at plan time). Any failure here is a pre-existing environment/state issue, **not** TDD RED; diagnose before proceeding.

**Commit:** none (preflight writes nothing).

---

## Task 1 — Temporal locator contract tests (RED)

**Files:**
- Create: `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

**Interface consumed:**
- `vip_fvs.real_source_service.RealSourceRequest`, `RealSourcePreparationRefusal`, `prepare_real_source`
- `vip_fvs.real_source_service._source_pts_interval` (module-private helper, exercised directly for RED)
- `vip_fvs.real_source_probe.RealSourceProbeBinding`
- `persistent_local_index.search.SearchHit`

**Interface produced:** none (test file only).

**Why this is RED:** `_source_pts_interval` currently ignores the locator timebase entirely and selects endpoints from a set that unions frame and packet `pts`. Every case below asserts the post-implementation contract.

**Test body (write exactly this skeleton, filling only marked helpers):**

```python
"""D-PROV-1 temporal-authority closure tests for the REAL preparation boundary."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, _source_pts_interval

PROBE_TB = (1, 1000)

# Sentinel: distinguishes "field omitted entirely" from "field present but None".
_MISSING = object()


def _source(tmp_path: Path) -> Path:
    path = tmp_path / "generated-source.mp4"
    path.write_bytes(b"generated fixture bytes")
    return path


def _probe(source: Path, run_dir: Path, *, frames=(), packets=(), pts_ticks=None) -> RealSourceProbeBinding:
    payload: dict = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "stream_index": 0,
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": str(t)} for t in frames
        ],
        "packets": [
            {"stream_index": 0, "pts": str(t)} for t in packets
        ],
    }
    if pts_ticks is not None:
        payload["pts_ticks"] = list(pts_ticks)
    return RealSourceProbeBinding(
        source_path=source,
        source_revision_id="rev-tb-1",
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        source_byte_count=source.stat().st_size,
        selected_stream_index=0,
        timebase_num=PROBE_TB[0],
        timebase_den=PROBE_TB[1],
        ffprobe_json=payload,
        probe_digest="c" * 64,
        probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )


def _hit(*, pts: int, tb_num=_MISSING, tb_den=_MISSING) -> SimpleNamespace:
    fields = {
        "source_sha256": None, "source_path": None, "rank": 1, "score": 0.9,
        "pts": pts, "timestamp_human": "00:00:00.040",
    }
    if tb_num is not _MISSING:
        fields["timebase_num"] = tb_num
    if tb_den is not _MISSING:
        fields["timebase_den"] = tb_den
    return SimpleNamespace(**fields)


def test_locator_timebase_equal_to_probe_is_admissible(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80))
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert interval["start"] == 40 and interval["end"] == 80
    assert interval["time_domain"] == "source_pts"
    assert interval["endpoint_semantics"] == "half_open"


def test_locator_timebase_rationally_equivalent_but_unreduced_is_admissible(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80))
    interval = _source_pts_interval(_hit(pts=40, tb_num=2, tb_den=2000), probe)
    assert (interval["start"], interval["end"]) == (40, 80)


def test_locator_timebase_mismatch_refuses_before_reinterpretation(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80))
    with pytest.raises(RealSourcePreparationRefusal, match="SOURCE_LOCATOR_TIMEBASE_MISMATCH"):
        _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=2000), probe)


@pytest.mark.parametrize("tb_num,tb_den,expected", [
    (_MISSING, 1000, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
    (1, _MISSING, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
    (None, 1000, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
    (True, 1000, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
    (0, 1000, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
    (1, -1000, "SOURCE_LOCATOR_TIMEBASE_INVALID"),
])
def test_locator_timebase_invalid_refuses(tmp_path: Path, tb_num, tb_den, expected: str) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80))
    with pytest.raises(RealSourcePreparationRefusal, match=expected):
        _source_pts_interval(_hit(pts=40, tb_num=tb_num, tb_den=tb_den), probe)


def test_packet_only_tick_cannot_be_an_endpoint(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80), packets=(120,))
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert interval["end"] == 80


def test_packet_only_hit_tick_is_not_admissible(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80), packets=(120,))
    with pytest.raises(RealSourcePreparationRefusal, match="SOURCE_PTS_NOT_OBSERVED"):
        _source_pts_interval(_hit(pts=120, tb_num=1, tb_den=1000), probe)


def test_same_tick_in_frame_and_packet_is_eligible_via_frame(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80), packets=(80,))
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert interval["end"] == 80


def test_top_level_pts_ticks_never_confers_endpoint_authority(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", pts_ticks=(40, 80))
    with pytest.raises(RealSourcePreparationRefusal, match="SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED"):
        _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)


def test_alias_fallback_skips_malformed_earlier_alias(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run")
    probe = RealSourceProbeBinding(**{
        **probe.__dict__,
        "ffprobe_json": {
            "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
            "stream_index": 0,
            "frames": [
                {"stream_index": 0, "best_effort_timestamp": "40.5", "pts": "40"},
                {"stream_index": 0, "best_effort_timestamp": None, "pts": "80"},
            ],
            "packets": [],
        },
    })
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert (interval["start"], interval["end"]) == (40, 80)


def test_no_authoritative_frame_evidence_refuses_distinctly(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", packets=(40, 80))
    with pytest.raises(RealSourcePreparationRefusal, match="SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED"):
        _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)


def test_duplicate_presentation_ticks_do_not_change_endpoint_selection(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 40, 80))
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert (interval["start"], interval["end"]) == (40, 80)


def test_non_selected_stream_frames_are_ignored(tmp_path: Path) -> None:
    source = _source(tmp_path)
    probe = _probe(source, tmp_path / "run", frames=(40, 80))
    probe = RealSourceProbeBinding(**{
        **probe.__dict__,
        "ffprobe_json": {
            **probe.ffprobe_json,
            "frames": list(probe.ffprobe_json["frames"]) + [
                {"stream_index": 1, "best_effort_timestamp": "999"}
            ],
        },
    })
    interval = _source_pts_interval(_hit(pts=40, tb_num=1, tb_den=1000), probe)
    assert interval["end"] == 80


def test_no_rate_field_is_consulted_for_endpoint_selection() -> None:
    import inspect
    import vip_fvs.real_source_service as service
    source_text = inspect.getsource(service)
    for forbidden in ("r_frame_rate", "avg_frame_rate", "nb_frames", "duration_ts"):
        assert forbidden not in source_text, f"nominal-rate field consulted: {forbidden}"
```

**Exact pytest command:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_source_temporal_authority.py -q -p no:cacheprovider
```

**Expected RED reason:** `_source_pts_interval` has no locator-timebase predicate and unions packet ticks, so the mismatch/invalid/packet-only/top-level-`pts_ticks` cases fail. `test_no_rate_field_is_consulted_for_endpoint_selection` currently **passes** and is a guard, not a RED case.

**Minimal GREEN change:** Task 2. Do not weaken any assertion to reach GREEN.

**Verification command (after Task 2):** same pytest command; expect all pass.

**Commit:**

```
git add tests/vip_fvs/unit/test_real_source_temporal_authority.py
git commit -m "test(root-g): RED temporal-authority contract for D-PROV-1 locator/frame/packet authority"
```
*(Commit only after Task 2 makes it GREEN, or commit RED first per local TDD convention — either is acceptable provided the final state is GREEN and the history shows RED before GREEN.)*

---

## Task 2 — Temporal production implementation (minimal GREEN)

**Files:**
- Modify: `src/vip_fvs/real_source_service.py`

**Interface consumed:** `probe.ffprobe_json`, `probe.selected_stream_index`, `probe.timebase_num/den`, the authoritative refinement record returned by the refinement adapter, existing `_refuse`.

**Interface produced (module-internal):**
- a locator-timebase admissibility predicate;
- a frame-presentation-only authoritative tick projection;
- a measured-timebase cross-check result used before publication.

Implementation-independent requirements (spec §3): exact-integer locator equivalence by cross-multiplication; frame-only projection with per-frame alias order `best_effort_timestamp`→`pts`→`pkt_pts`, first valid lossless tick, malformed aliases skipped, exactly one tick per selected-stream frame, duplicates preserved; distinct refusal when no frame yields a tick; post-refinement tuple-equal measured-timebase check; publication of the authoritative measured timebase; no `parse_iso_bmff_timing` call.

**Minimal GREEN steps:**

1. Add the locator-timebase predicate and call it at the top of `_source_pts_interval` before the locator `pts` is interpreted. Read the locator timebase from the hit using the existing `_value` helper.
2. Add a frame-authority projection over `ffprobe_json["frames"]` for the selected stream implementing the alias order and first-valid rule; return an ordered sequence preserving duplicates.
3. Rewrite `_source_pts_interval` to select `start`/`end` from that projection only. Keep the existing `SOURCE_PTS_NOT_OBSERVED` / `SOURCE_PTS_INTERVAL_NOT_OBSERVED` codes for membership and no-greater-member failures, and raise `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` when the projection is empty.
4. Leave `_observed_pts` **unchanged**.
5. After `authoritative = dict(getattr(refined, "measured_refinement", {}) or {})` and the existing binding-eligibility/scope/digest/interval checks, add: read `authoritative.get("time_base")`; refuse `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED` if absent/invalid; refuse `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH` if the integer tuple differs from `(probe.timebase_num, probe.timebase_den)`.
6. Publish `tb = {"num": authoritative["time_base"]["num"], "den": authoritative["time_base"]["den"]}` instead of the probe declaration, and keep the existing refinement-summary `"timebase": tb` and bundle `source` timebase consistent.
7. Update the stale comment in `_observed_pts` that implies packets are presentation authority, so it states the inventory-only role. Do not change the code path.

**Exact verification commands:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_source_temporal_authority.py -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q -p no:cacheprovider
```
   Expected: new file all GREEN; `test_real_source_service.py` and the probe-boundary tests unchanged and GREEN.

**Commit:**

```
git add src/vip_fvs/real_source_service.py
git commit -m "feat(root-g): close D-PROV-1 locator/frame endpoint authority and pre-publication measured timebase check"
```

---

## Task 3 — Generated fixture alignment (three existing paths only)

**Files (exactly these three, nothing else):**
- Modify: `tests/vip_fvs/integration/test_real_source_prepare.py`
- Modify: `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
- Modify: `tests/vip_fvs/integration/test_real_preview_cli.py`

**Interface consumed:** `persistent_local_index.search.SearchHit`; the §3.2 frame-presentation contract.

**Interface produced:** none (fixtures only).

**Purpose limit (authority A5 — do not exceed):** align fake semantic hits with the real `SearchHit` temporal contract, replace successful exact-boundary dependence on injected top-level `pts_ticks` with explicit frame presentation evidence, and update assertions only insofar as they verify D-PROV-1 behavior. No refactor, no cleanup, no reformatting, no unrelated assertions, no deletion/rename/split.

**Steps:**

1. `test_real_source_prepare.py` — the retrieval monkeypatch hit currently supplies `pts, rank, score, source_path, source_sha256, timestamp_human`. Add `timebase_num=1, timebase_den=1000` (or construct a real `SearchHit`). The probe payload currently injects `pts_ticks` and no frames; add explicit frames with `best_effort_timestamp` `"40"` and `"80"` for `stream_index 0`. Keep the existing `start == 40` / `end == 80` / `timebase == {"num": 1, "den": 1000}` assertions.
2. `test_real_prepare_plan_authority_v3.py` — add locator `timebase_num=1, timebase_den=1000`; replace `pts_ticks: [40, 80]` with frames at `40` and `80`. The existing assertion `calls[0]["requested_pts"] == (40, 80)` must keep passing **from frame evidence**, not from `pts_ticks`.
3. `test_real_preview_cli.py` — add locator `timebase_num=1, timebase_den=25` (the generated media uses `build_mp4(media_timescale=25, ...)`). Its probe already supplies explicit frames (`0, 13, 25, 38`), so no `pts_ticks` migration is needed. Keep existing assertions that the hit tick `0` yields the intended interval.
4. Remove the now-unnecessary top-level `pts_ticks` injection from paths 1 and 2. Do not add `pts_ticks` anywhere else.
5. Do not touch `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_real_plan.py`, or `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`.

**Scope precision (verified):**

- The second test in `test_real_source_prepare.py` (`test_prepare_real_source_fails_closed_on_retrieval_error`) refuses at the retrieval stage, before the endpoint projection runs. It therefore needs no frame change; leave its `pts_ticks` injection as-is unless the new locator gate is reached, in which case only add the locator timebase. Do not add frames to it gratuitously.
- `test_real_preview_cli.py` uses a **real** generated container (`build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12))`) and a real measured refinement, and its probe payload already declares `time_base: "1/25"`. The fixture's media timescale and the probe timebase therefore already agree, so `1/25` is the correct locator timebase and the measured-timebase cross-check passes without any probe change.
- `test_real_source_prepare.py` and `test_real_prepare_plan_authority_v3.py` are fully synthetic (the "source" is a non-media byte string) with declared probe timebase `1/1000`; their frames must be expressed in that same 1/1000 tick domain (`40`, `80`), which is exactly what the existing expected intervals require.

**Exact verification command:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/integration/test_real_source_prepare.py tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider
```

**Expected before the edit:** RED with `SOURCE_LOCATOR_TIMEBASE_INVALID` (all three; paths 1–2 additionally with `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED`).

**Expected after the edit:** all three GREEN, with no production rule relaxed.

**Commit:**

```
git add tests/vip_fvs/integration/test_real_source_prepare.py \
        tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py \
        tests/vip_fvs/integration/test_real_preview_cli.py
git commit -m "test(root-g): align three real-preparation fixtures with the SearchHit + frame-presentation contract"
```

---

## Task 4 — Revision-binding tests (RED)

**Files:**
- Create: `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

**Interface consumed:**
- `vip_fvs.real_plan.build_real_edit_plan`, `save_real_plan`, `load_real_plan`
- `vip_fvs.human_decision.create_human_decision`
- `gate3.plan.EditPlanRevision`

**Interface produced:** asserts the frozen signature `build_real_edit_plan(..., prior_revision: EditPlanRevision | None = None)`.

**Why this is RED:** `build_real_edit_plan` has no `prior_revision` parameter and performs no decision/revision equality check; `load_real_plan` restores no lineage.

**Test skeleton (reuse the existing REAL-plan fixture builders so evidence binding stays real):**

```python
"""D-REALPLAN-1 revision-binding closure tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from vip_fvs.human_decision import create_human_decision
from vip_fvs.real_plan import (
    build_real_edit_plan,
    load_real_plan,
    save_real_plan,
)
from tests.vip_fvs.unit.test_real_plan import _bundle, _binding_fixture   # existing fixture builders


def _accept(bundle, revision: int):
    return create_human_decision(
        bundle=bundle, decision_id=f"decision-{revision}", principal_kind="human",
        principal_ref="human:editor-1", decision_class="ACCEPT",
        rationale="Reviewed measured source interval.", target_plan_revision=revision,
    )


def test_revision_1_with_no_prior_succeeds(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    artifacts = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    assert artifacts.plan.supersedes is None
    assert list(artifacts.plan.derived_from_refs) == []
    assert artifacts.plan.prior_revision is None


def test_revision_1_with_prior_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    with pytest.raises(ValueError, match="PLAN_REVISION_1_CANNOT_HAVE_PRIOR_REVISION"):
        build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1,
                             prior_revision=first.plan)


def test_mismatched_decision_revision_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    with pytest.raises(ValueError, match="PLAN_REVISION_MUST_MATCH_DECISION_REVISION"):
        build_real_edit_plan(bundle, _accept(bundle, 3), plan_id="plan-1", plan_revision=1)


def test_revision_2_without_prior_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    with pytest.raises(ValueError, match="PLAN_REVISION_AFTER_1_REQUIRES_IMMEDIATE_PRIOR_REVISION"):
        build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-1", plan_revision=2)


def test_revision_2_with_immediate_prior_succeeds_with_lineage(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    second = build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-1", plan_revision=2,
                                  prior_revision=first.plan)
    assert second.plan.plan_revision == 2
    assert second.plan.supersedes == first.plan.digest
    assert list(second.plan.derived_from_refs) == [first.plan.digest]
    assert second.plan.prior_revision is first.plan


def test_revision_2_with_target_1_decision_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    with pytest.raises(ValueError, match="PLAN_REVISION_MUST_MATCH_DECISION_REVISION"):
        build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=2,
                             prior_revision=first.plan)


def test_skipped_revision_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_IMMEDIATELY_PRECEDE_THIS_REVISION"):
        build_real_edit_plan(bundle, _accept(bundle, 3), plan_id="plan-1", plan_revision=3,
                             prior_revision=first.plan)


def test_different_plan_id_refuses(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_SHARE_PLAN_ID"):
        build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-2", plan_revision=2,
                             prior_revision=first.plan)


def test_save_load_preserves_lineage(monkeypatch, tmp_path: Path):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    second = build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-1", plan_revision=2,
                                  prior_revision=first.plan)
    path = save_real_plan(second, tmp_path / "real-plan.json")
    loaded = load_real_plan(path)
    assert loaded.plan.plan_revision == 2
    assert loaded.plan.supersedes == first.plan.digest
    assert list(loaded.plan.derived_from_refs) == [first.plan.digest]


def test_load_then_extend_to_next_revision(monkeypatch, tmp_path: Path):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    second = build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-1", plan_revision=2,
                                  prior_revision=first.plan)
    loaded = load_real_plan(save_real_plan(second, tmp_path / "real-plan.json"))
    third = build_real_edit_plan(bundle, _accept(bundle, 3), plan_id="plan-1", plan_revision=3,
                                 prior_revision=loaded.plan)
    assert third.plan.plan_revision == 3
    assert third.plan.supersedes == loaded.plan.digest


def test_export_eligibility_is_never_granted(monkeypatch):
    _binding_fixture(monkeypatch)
    bundle = _bundle()
    first = build_real_edit_plan(bundle, _accept(bundle, 1), plan_id="plan-1", plan_revision=1)
    second = build_real_edit_plan(bundle, _accept(bundle, 2), plan_id="plan-1", plan_revision=2,
                                  prior_revision=first.plan)
    assert second.plan.export_eligible is False
```

**Exact pytest command:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_plan_revision_binding.py -q -p no:cacheprovider
```

**Expected RED reason:** `build_real_edit_plan` rejects the unknown `prior_revision` keyword (`TypeError`), and the mismatch/no-prior cases do not raise the expected codes.

**Note:** `_bundle`, `_accept` and `_binding_fixture` are existing helpers in `tests/vip_fvs/unit/test_real_plan.py` and are already imported cross-module the same way by `tests/vip_fvs/adversarial/test_real_plan_authority.py`. Import them; do **not** edit that file. (The local `_accept` in this new test file deliberately differs by taking an explicit `revision` argument.)

**Commit:** with Task 5 (RED then GREEN).

---

## Task 5 — Revision production implementation (minimal GREEN)

**Files:**
- Modify: `src/vip_fvs/real_plan.py`

**Interface produced (frozen, spec §5):**

```python
def build_real_edit_plan(
    bundle: ReviewBundle,
    decision: HumanDecisionArtifact,
    *,
    plan_id: str,
    plan_revision: int,
    pinned_evidence_digests: Mapping[str, str] | None = None,
    policy_decision_ref: str | None = None,
    prior_revision: EditPlanRevision | None = None,
) -> RealPlanArtifacts:
    ...
```

**Minimal GREEN steps:**

1. Add `prior_revision: EditPlanRevision | None = None` as a keyword-only parameter (after `policy_decision_ref`). Keep the existing `policy_decision_ref` refusal intact.
2. Add the exact decision predicate: after computing `projected`, refuse `PLAN_REVISION_MUST_MATCH_DECISION_REVISION` unless `projected.decided_on_revision == plan_revision`.
3. Add the lineage guards, mirroring Root D's accepted `build_edit_plan` semantics:
   - `prior_revision is not None` and not an `EditPlanRevision` → `PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION`;
   - `plan_revision == 1` and `prior_revision is not None` → `PLAN_REVISION_1_CANNOT_HAVE_PRIOR_REVISION`;
   - `plan_revision > 1` and `prior_revision is None` → `PLAN_REVISION_AFTER_1_REQUIRES_IMMEDIATE_PRIOR_REVISION`;
   - `plan_revision > 1` and `prior_revision.plan_revision != plan_revision - 1` → `PRIOR_REVISION_MUST_IMMEDIATELY_PRECEDE_THIS_REVISION`;
   - `plan_revision > 1` and `prior_revision.plan_id != plan_id` → `PRIOR_REVISION_MUST_SHARE_PLAN_ID`;
   - `plan_revision > 1` and `prior_revision.plan_scope != "REAL"` → `PRIOR_REVISION_MUST_HAVE_COMPATIBLE_PLAN_SCOPE`.
4. Extend the internal `_construct_real_plan` with optional keyword-only `supersedes`, `derived_from_refs`, `prior_revision`, forwarded to `EditPlanRevision`; defaulting so revision-1 behavior is byte-identical.
5. For `plan_revision > 1`, construct via `from gate3.plan import new_revision` and `new_revision(prior_revision, placements=[placement], pinned_refinements={...}, pinned_decisions={...}, source_revision_ids=[...], policy_decision_ref=None, pinned_evidence_digests={...})`. Do **not** call `new_revision` with a non-`None` `policy_decision_ref` (the existing refusal forbids it). Return that object as the plan.
6. In `load_real_plan`, read `supersedes = pr.get("supersedes")` and `derived_from_refs = list(pr.get("derived_from_refs", []))` from the sealed record and pass them into `_construct_real_plan`. Do not synthesize `prior_revision`.
7. Add the lineage coherence checks (spec §6.3): `plan_revision == 1` ⇒ no `supersedes` and empty `derived_from_refs`; `plan_revision > 1` ⇒ `supersedes` present, lowercase-hex (`re.fullmatch(r"[0-9a-f]+", ...)`), and present in `derived_from_refs`; else refuse `REAL_PLAN_LINEAGE_READBACK_MISMATCH`.
8. Do **not** add or remove any top-level record key; `_RECORD_FIELDS` stays as-is.

**Exact verification commands:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_plan_revision_binding.py -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py tests/vip_fvs/unit/test_local_preview.py -q -p no:cacheprovider
```
   Expected: new file GREEN; the three existing revision-1 consumers unchanged and GREEN.

**Commit:**

```
git add tests/vip_fvs/unit/test_real_plan_revision_binding.py src/vip_fvs/real_plan.py
git commit -m "feat(root-g): close D-REALPLAN-1 exact decision revision binding with immediate-prior lineage and load/readback preservation"
```

---

## Task 6 — Focused regression and full authorized suite

**Files:** none written.

**Steps and exact commands:**

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH="src:experiments" $PY -m pytest tests/gate3 -q -p no:cacheprovider
```
   Expected: no regressions. The `tests/vip_fvs` count must be the Task 0 baseline **plus** the two new test files' collected cases. Any pre-existing failure is reported as pre-existing, not silently fixed.

2. Confirm no unauthorized path changed:

```
git -C <worktree> diff --name-only d3b477db97541d7cd2775e7c42381eb4875de519..HEAD
```
   Expected set is exactly: `src/vip_fvs/real_source_service.py`, `src/vip_fvs/real_plan.py`, the two new test files, the three aligned fixtures, plus the two documentation paths from this planning turn. Anything else is a scope violation to revert, not to justify.

3. Confirm the CLI limitation holds (read-only, no execution of real flow):

```
PYTHONPATH="src:experiments" $PY -m pytest tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider
```
   Expected GREEN; a CLI `--plan-revision > 1` request without a prior plan fails closed at the constructor.

4. Run the workspace verifier and treat its result independently:

```
bash scripts/verify-workspace.sh
```
   Record the exact output. A pre-existing unrelated failure (for example the known stale source allowlist) is **not** to be engineered to `EXIT 0`; it is reported as-is and is outside Root G.

**Commit:** none (verification only). If a verification-only ledger is required by local convention, keep it out of the five product/test paths.

---

## Task 7 — Review and completion gates

**Files:** none written.

**Steps:**

1. **Request code review before integration** (Superpowers `requesting-code-review`). Provide: base/head SHAs, the changed-path set, the spec path, the two new test paths, and the evidence commands from Task 6. Reviewer checks specifically: fail-closed ordering before publication; no weakened production rule; no `pts_ticks` authority; exactly one tick per frame; no second parser; lineage continuity; no unauthorized path; no interface change beyond `G-REALPLAN-LINEAGE-INPUT-1`.
2. **Verification before completion** (Superpowers `verification-before-completion`): re-run the Task 6 commands and quote actual output; no completion claim without observed output.
3. **Remote durability:** fetch, confirm a fast-forward-safe push, push the execution branch, then independently re-read the remote refs and blob SHAs. Never force push. Confirm `main` is untouched.
4. **No merge, no Gate promotion:** do not merge to `main`; do not promote any gate; do not produce `export_eligible` authority.
5. Report: `START_ROOT_G_SHA`, `FINAL_REMOTE_ROOT_G_SHA`, changed paths, the two new blob SHAs, focused verification output, and any produced contract delta (`G-REALPLAN-LINEAGE-INPUT-1`).

---

## Self-review checklist (run before the final report)

- [ ] Every spec §3 predicate maps to a Task 1 test and a Task 2 change.
- [ ] Every spec §4 predicate maps to a Task 4 test and a Task 5 change.
- [ ] `prior_revision` is consistently `EditPlanRevision | None` in spec, plan and tests.
- [ ] Load → `.plan` → next revision is covered by a test.
- [ ] No task edits `cli.py`, `gate3/**`, `human_decision.py`, the schema, `editorial_plan.py`, or any test outside the five paths.
- [ ] No task grants implementation authority.
- [ ] No placeholders/TBD remain.
- [ ] All names referenced (`_source_pts_interval`, `_construct_real_plan`, `new_revision`, `SearchHit`) match current code.
- [ ] `git diff --check` clean; changed-path scope equals the expected set.
