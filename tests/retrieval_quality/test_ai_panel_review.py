"""Comprehensive offline tests for M5 simulated 5+5 AI panel review."""
from __future__ import annotations

import ast
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import sys
import tempfile
import urllib.request

import pytest

from gate0.identity import digest_bytes
from retrieval_quality import ai_panel_review as apr
from retrieval_quality.ai_panel_review import (
    PanelValidationError,
    build_blind_eval_packet,
    build_human_review_blind_queue,
    compute_record_response_hash,
    evaluate_panel_diagnostics,
    import_panel_responses,
    report_to_dict,
    serialize_blind_packet_to_dir,
    serialize_bridge_to_file,
    validate_blind_eval_packet,
    write_immutable_bytes,
)


def _sha(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()


def _make_candidates(count: int = 2) -> list[dict]:
    rows = []
    for idx in range(count):
        rows.append(
            {
                "frame_id": f"frame_secret_{idx:02d}",
                "source_id": f"src_{idx:02d}",
                "source_revision_sha256": _sha(f"rev_{idx}"),
                "occurrence_id": f"occ_secret_{idx:02d}",
                "selected_stream_index": 0,
                "integer_pts": 1000 * (idx + 1),
                "timebase_num": 1,
                "timebase_den": 1000,
                "thumbnail_provenance": f"synthetic_thumb_{idx}",
                "source_locator": f"/restricted/archive/secret_video_{idx}.mp4",
                "retrieval_rank": idx + 1,
                "retrieval_score": 0.95 - idx * 0.1,
                "image_id": f"img_syn_{idx:02d}",
                "image_sha256": _sha(f"img_bytes_{idx}"),
                "width": 640,
                "height": 360,
                "readable": True,
            }
        )
    return rows


def _make_intents(count: int = 1) -> list[dict]:
    return [
        {
            "intent_id": f"intent_{idx:02d}",
            "label": f"Ballet rehearsal intent {idx}",
            "criteria": f"Visible dancers or barre practice for intent {idx}",
            "status": "UNSEEN",
            "query_text": f"restricted raw query phrase {idx}",
        }
        for idx in range(count)
    ]


def _make_record(
    packet,
    run_id: str,
    candidate_id: str,
    intent_id: str,
    *,
    grade: str = "STRICT",
    basis: str | None = None,
    image_observed: bool | None = None,
    rationale: str = "Clear visual match to stated ballet rehearsal criteria.",
    uncertainty: str | float = "LOW",
    model_id_if_observed: str | None = None,
) -> dict:
    fam = packet.session_map[run_id].provider_family
    if image_observed is None:
        image_observed = grade not in ("NOT_ASSESSED", "UNJUDGED")
    if basis is None:
        basis = "NOT_OBSERVED" if grade in ("NOT_ASSESSED", "UNJUDGED") else "VISUALLY_OBSERVED"
    if model_id_if_observed is None:
        model_id_if_observed = "gpt-5-sim" if fam == "chatgpt" else "gemini-3-sim"
    content = {
        "eval_id": packet.eval_id,
        "run_id": run_id,
        "provider_family": fam,
        "model_id_if_observed": model_id_if_observed,
        "candidate_id": candidate_id,
        "intent_id": intent_id,
        "grade": grade,
        "basis": basis,
        "rationale": rationale,
        "uncertainty": uncertainty,
        "image_observed": image_observed,
    }
    content["response_hash"] = compute_record_response_hash(content)
    return content


def _build_full_panel_records(packet, overrides: dict[tuple[str, str, str], dict] | None = None) -> list[dict]:
    overrides = overrides or {}
    rows = []
    for session in packet.sessions:
        for cid in packet.candidate_ids:
            for iid in packet.intent_ids:
                kw = dict(overrides.get((session.run_id, cid, iid), {}))
                rows.append(_make_record(packet, session.run_id, cid, iid, **kw))
    return rows


def test_blind_packet_neutral_ids_permutations_and_no_leakage(tmp_path: Path) -> None:
    packet, bridge = build_blind_eval_packet(
        eval_id="eval_m5_001",
        synthetic_fixture_id="synthetic-fixture-m5-01",
        candidates=_make_candidates(4),
        intents=_make_intents(2),
        presentation_seed="seed-alpha",
    )
    assert len(packet.sessions) == 10
    assert sum(1 for s in packet.sessions if s.provider_family == "chatgpt") == 5
    assert sum(1 for s in packet.sessions if s.provider_family == "gemini") == 5
    assert all(cid.startswith("cand_") for cid in packet.candidate_ids)

    perms = list(packet.presentation_permutations.values())
    assert all(len(p) == 4 and set(p) == set(packet.candidate_ids) for p in perms)
    assert len(set(perms)) > 1

    packet_dir = tmp_path / "blind_packet"
    bridge_path = tmp_path / "restricted" / "bridge.json"
    serialize_blind_packet_to_dir(packet, packet_dir, root=tmp_path)
    serialize_bridge_to_file(bridge, bridge_path, root=tmp_path)

    blind_text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in sorted(packet_dir.rglob("*"))
        if p.is_file()
    )
    for secret in ("secret_video", "frame_secret", "occ_secret", "restricted raw query", "retrieval_rank", "retrieval_score", "integer_pts"):
        assert secret not in blind_text
    assert "bridge_digest" in blind_text
    assert bridge.bridge_digest == packet.bridge_digest


def test_freeze_digest_mismatch_fails_closed() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_freeze",
        synthetic_fixture_id="synthetic-fixture-freeze",
        candidates=_make_candidates(2),
        intents=_make_intents(1),
    )
    tampered = apr.BlindEvalPacket(
        **{**packet.__dict__, "intents_digest": _sha("tampered_intents")}
    )
    with pytest.raises(PanelValidationError) as exc_info:
        validate_blind_eval_packet(tampered)
    assert exc_info.value.code == "FREEZE_DIGEST_MISMATCH"


def test_ten_of_ten_wrong_consensus_stays_provisional_with_seeded_random_audit() -> None:
    """Scenario F: 10/10 unanimous agreement stays provisional and still enters seeded audit."""
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_scen_f",
        synthetic_fixture_id="synthetic-fixture-scen-f",
        candidates=_make_candidates(3),
        intents=_make_intents(1),
    )
    records = _build_full_panel_records(packet)
    panel_import = import_panel_responses(packet, records)
    report_a = evaluate_panel_diagnostics(panel_import, packet, audit_rate=0.1, min_audit_sample=1, audit_seed=42)
    report_b = evaluate_panel_diagnostics(panel_import, packet, audit_rate=0.1, min_audit_sample=1, audit_seed=42)

    assert report_a.closeout_state == "CLOSED_DIAGNOSTIC"
    assert report_a.human_gold_accepted is False
    assert report_a.gold_accepted is False
    assert report_a.provisional_only is True
    assert report_a.independent_experts_claimed is False
    assert report_a.dependent_repeated_sessions_notice is True
    assert all(c.status == "AI_CONSENSUS_PROVISIONAL" and not c.human_gold_accepted for c in report_a.cells)
    assert report_a.audit_summary.eligible_count == 3
    assert report_a.audit_summary.sampled_count == 1
    assert report_a.audit_summary.audit_sample_keys == report_b.audit_summary.audit_sample_keys

    assert len(report_a.human_review_queue) == 1
    q_item = report_a.human_review_queue[0]
    assert q_item.tier == 5
    assert q_item.tier_label == "RANDOM_CONSENSUS_AUDIT"
    assert q_item.human_review_state == "HUMAN_PENDING"

    serialized = json.dumps(report_to_dict(report_a))
    assert "HUMAN_GOLD_ACCEPTED" not in serialized
    assert "accuracy_probability" not in serialized


def test_five_vs_five_opposed_families_routes_to_needs_adjudication_tier1() -> None:
    """Scenario G1: 5/5 STRICT vs 5/5 IRRELEVANT triggers Tier 1 OPPOSED_FAMILY_CONSENSUS."""
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_g1",
        synthetic_fixture_id="synthetic-fixture-g1",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    overrides = {
        (s.run_id, cid, iid): {"grade": "IRRELEVANT" if s.provider_family == "gemini" else "STRICT"}
        for s in packet.sessions
    }
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    cell = report.cells[0]
    assert cell.status == "NEEDS_ADJUDICATION"
    assert cell.ordinal_gap == 2
    assert cell.disagreement_severity == "OPPOSED_EXTREME"
    assert math.isclose(cell.tvd, 1.0, rel_tol=1e-9)
    assert math.isclose(cell.jsd_bits, 1.0, rel_tol=1e-9)
    assert report.human_review_queue[0].tier == 1
    assert report.human_review_queue[0].tier_label == "OPPOSED_FAMILY_CONSENSUS"


def test_within_family_three_two_split_and_modal_tie_entropy_and_routing() -> None:
    """Scenario G2: 3/2 split and modal ties preserve exact entropy and route to Tier 2."""
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_g2",
        synthetic_fixture_id="synthetic-fixture-g2",
        candidates=_make_candidates(2),
        intents=_make_intents(1),
    )
    c_split, c_tie = packet.candidate_ids
    iid = packet.intent_ids[0]
    cg_runs = [s.run_id for s in packet.sessions if s.provider_family == "chatgpt"]
    overrides = {}
    for idx, rid in enumerate(cg_runs):
        overrides[(rid, c_split, iid)] = {"grade": "STRICT" if idx < 3 else "BROAD_ONLY"}
        if idx < 2:
            overrides[(rid, c_tie, iid)] = {"grade": "STRICT"}
        elif idx < 4:
            overrides[(rid, c_tie, iid)] = {"grade": "BROAD_ONLY"}
        else:
            overrides[(rid, c_tie, iid)] = {"grade": "UNCERTAIN", "uncertainty": "Motion blur obscures subject"}

    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    by_cid = {c.candidate_id: c for c in report.cells}

    split_cg = by_cid[c_split].family_summaries["chatgpt"]
    expected_entropy = -(0.6 * math.log2(0.6) + 0.4 * math.log2(0.4))
    assert split_cg.modal_grade == "STRICT"
    assert split_cg.modal_count == 3
    assert math.isclose(split_cg.entropy_bits, expected_entropy, rel_tol=1e-9)
    assert math.isclose(split_cg.pairwise_agreement, 0.4, rel_tol=1e-9)
    assert by_cid[c_split].status == "NEEDS_ADJUDICATION"

    tie_cg = by_cid[c_tie].family_summaries["chatgpt"]
    assert tie_cg.is_modal_tie is True
    assert tie_cg.modal_grades == ("BROAD_ONLY", "STRICT")
    assert tie_cg.modal_grade is None
    assert by_cid[c_tie].status == "NEEDS_ADJUDICATION"
    assert all(item.tier == 2 for item in report.human_review_queue)


def test_adjacent_vs_extreme_cross_family_disagreement_metrics() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_adj",
        synthetic_fixture_id="synthetic-fixture-adj",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    overrides = {
        (s.run_id, cid, iid): {"grade": "BROAD_ONLY" if s.provider_family == "gemini" else "STRICT"}
        for s in packet.sessions
    }
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    cell = report.cells[0]
    assert cell.ordinal_gap == 1
    assert cell.disagreement_severity == "ADJACENT_RELEVANCE_GAP"
    assert cell.status == "NEEDS_ADJUDICATION"
    assert report.human_review_queue[0].tier == 2


def test_not_assessed_and_unjudged_never_coerced_to_irrelevant_or_zero() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_na",
        synthetic_fixture_id="synthetic-fixture-na",
        candidates=_make_candidates(3),
        intents=_make_intents(1),
    )
    c_all_na, c_mixed_na, c_all_unjudged = packet.candidate_ids
    iid = packet.intent_ids[0]
    overrides = {}
    for s in packet.sessions:
        overrides[(s.run_id, c_all_na, iid)] = {
            "grade": "NOT_ASSESSED",
            "basis": "NOT_OBSERVED",
            "image_observed": False,
            "rationale": "Image resolution insufficient",
        }
        overrides[(s.run_id, c_all_unjudged, iid)] = {
            "grade": "UNJUDGED",
            "basis": "NOT_OBSERVED",
            "image_observed": False,
            "rationale": "",
        }
        if s.session_index > 3:
            overrides[(s.run_id, c_mixed_na, iid)] = {
                "grade": "NOT_ASSESSED",
                "basis": "NOT_OBSERVED",
                "image_observed": False,
                "rationale": "Occluded frame in 2 runs",
            }

    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    by_cid = {c.candidate_id: c for c in report.cells}

    assert by_cid[c_all_na].status == "NOT_ASSESSED"
    assert by_cid[c_all_na].combined_grade_counts["IRRELEVANT"] == 0
    assert by_cid[c_all_na].family_summaries["chatgpt"].assessed_count == 0
    assert by_cid[c_all_na].family_summaries["chatgpt"].entropy_bits is None

    assert by_cid[c_all_unjudged].status == "UNJUDGED"
    assert by_cid[c_all_unjudged].combined_grade_counts["IRRELEVANT"] == 0

    mixed_cg = by_cid[c_mixed_na].family_summaries["chatgpt"]
    assert mixed_cg.assessed_count == 3
    assert mixed_cg.not_assessed_count == 2
    assert mixed_cg.grade_counts["IRRELEVANT"] == 0
    assert math.isclose(mixed_cg.modal_share, 1.0, rel_tol=1e-9)
    assert math.isclose(mixed_cg.modal_share_expected, 0.6, rel_tol=1e-9)
    assert by_cid[c_mixed_na].status == "REVIEW_REQUIRED"


def test_partial_coverage_strict_refusal_and_diagnostic_accounting() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_part",
        synthetic_fixture_id="synthetic-fixture-part",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    records = _build_full_panel_records(packet)[:-1]
    with pytest.raises(PanelValidationError) as exc_info:
        import_panel_responses(packet, records, allow_partial_coverage=False)
    assert exc_info.value.code == "INCOMPLETE_PANEL_COVERAGE"

    partial_import = import_panel_responses(packet, records, allow_partial_coverage=True)
    assert partial_import.panel_status == "PARTIAL_COVERAGE"
    assert len(partial_import.missing_cells) == 1

    report = evaluate_panel_diagnostics(partial_import, packet)
    assert report.closeout_state == "CLOSED_PARTIAL_DIAGNOSTIC"
    cell = report.cells[0]
    assert cell.status == "REVIEW_REQUIRED"
    assert cell.combined_missing_count == 1
    assert cell.combined_unjudged_count == 1


def test_strict_twelve_field_validation_json_injection_type_confusion_and_nan_inf() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_strict",
        synthetic_fixture_id="synthetic-fixture-strict",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id
    base = _make_record(packet, rid, cid, iid)

    # Duplicate JSON key
    dup_json = ('{"eval_id":"' + packet.eval_id + '","eval_id":"other"}').encode("utf-8")
    with pytest.raises(PanelValidationError) as e1:
        import_panel_responses(packet, [dup_json], allow_partial_coverage=True)
    assert e1.value.code == "DUPLICATE_JSON_KEY"

    # NaN / Infinity
    nan_json = json.dumps({**base, "uncertainty": 0.5}).replace("0.5", "NaN").encode("utf-8")
    with pytest.raises(PanelValidationError) as e2:
        import_panel_responses(packet, [nan_json], allow_partial_coverage=True)
    assert e2.value.code == "NON_FINITE_JSON"

    # NUL byte
    nul_json = json.dumps({**base, "rationale": "bad\x00text"}).encode("utf-8")
    with pytest.raises(PanelValidationError) as e3:
        import_panel_responses(packet, [nul_json], allow_partial_coverage=True)
    assert e3.value.code == "CONTROL_CHAR_INJECTION"

    # Nested dict injection in scalar field
    nested = {**base, "rationale": {"injected": "object"}}
    with pytest.raises(PanelValidationError) as e4:
        import_panel_responses(packet, [nested], allow_partial_coverage=True)
    assert e4.value.code == "NESTED_PAYLOAD_INJECTION"

    # Type confusion (int instead of bool)
    int_bool = {**base, "image_observed": 1}
    with pytest.raises(PanelValidationError) as e5:
        import_panel_responses(packet, [int_bool], allow_partial_coverage=True)
    assert e5.value.code == "INVALID_FIELD_TYPE"

    # Unobserved image graded STRICT
    unobs = {**base, "image_observed": False, "grade": "STRICT"}
    with pytest.raises(PanelValidationError) as e6:
        import_panel_responses(packet, [unobs], allow_partial_coverage=True)
    assert e6.value.code == "UNOBSERVED_IMAGE_GRADED"

    # Observed image marked NOT_ASSESSED
    obs_na = {**base, "image_observed": True, "grade": "NOT_ASSESSED", "basis": "NOT_OBSERVED"}
    with pytest.raises(PanelValidationError) as e7:
        import_panel_responses(packet, [obs_na], allow_partial_coverage=True)
    assert e7.value.code == "IMAGE_OBSERVED_NOT_ASSESSED"

    # Tampered response_hash
    bad_hash = {**base, "response_hash": "0" * 64}
    with pytest.raises(PanelValidationError) as e8:
        import_panel_responses(packet, [bad_hash], allow_partial_coverage=True)
    assert e8.value.code == "RESPONSE_HASH_MISMATCH"

    # Schema drift (extra field)
    drift = {**base, "extra_field": "unexpected"}
    with pytest.raises(PanelValidationError) as e9:
        import_panel_responses(packet, [drift], allow_partial_coverage=True)
    assert e9.value.code == "SCHEMA_DRIFT"

    # Duplicate cell
    with pytest.raises(PanelValidationError) as e10:
        import_panel_responses(packet, [base, dict(base)], allow_partial_coverage=True)
    assert e10.value.code == "DUPLICATE_RESPONSE_CELL"


def test_model_drift_within_family_flagged() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_drift",
        synthetic_fixture_id="synthetic-fixture-drift",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    cg_runs = [s.run_id for s in packet.sessions if s.provider_family == "chatgpt"]
    overrides = {
        (cg_runs[0], cid, iid): {"model_id_if_observed": "gpt-5-snapshot-a"},
        (cg_runs[1], cid, iid): {"model_id_if_observed": "gpt-5-snapshot-b"},
    }
    panel_import = import_panel_responses(packet, _build_full_panel_records(packet, overrides))
    assert panel_import.model_drift_detected is True
    assert panel_import.model_drift_families == ("chatgpt",)
    report = evaluate_panel_diagnostics(panel_import, packet)
    assert report.model_drift_detected is True
    assert report.cells[0].status == "REVIEW_REQUIRED"


def test_human_review_queue_five_tier_priority_dedup_blind_and_human_pending() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_queue",
        synthetic_fixture_id="synthetic-fixture-queue",
        candidates=_make_candidates(5),
        intents=_make_intents(1),
    )
    c1, c2, c3, c4, c5 = packet.candidate_ids
    iid = packet.intent_ids[0]
    overrides = {}
    for s in packet.sessions:
        overrides[(s.run_id, c1, iid)] = {"grade": "IRRELEVANT" if s.provider_family == "gemini" else "STRICT"}
        overrides[(s.run_id, c2, iid)] = {"grade": "BROAD_ONLY" if s.provider_family == "gemini" else "STRICT"}
        overrides[(s.run_id, c3, iid)] = {"grade": "NOT_ASSESSED", "basis": "NOT_OBSERVED", "image_observed": False}
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
        audit_rate=1.0,
        min_audit_sample=1,
        audit_seed=7,
        high_editorial_impact_candidates=[c1, c4],
    )
    tiers_by_cid = {item.candidate_id: item for item in report.human_review_queue}
    assert [item.tier for item in report.human_review_queue] == sorted(item.tier for item in report.human_review_queue)
    assert tiers_by_cid[c1].tier == 1
    assert "HIGH_EDITORIAL_IMPACT" in tiers_by_cid[c1].queue_reasons
    assert tiers_by_cid[c2].tier == 2
    assert tiers_by_cid[c3].tier == 3
    assert tiers_by_cid[c4].tier == 4
    assert tiers_by_cid[c5].tier == 5
    assert all(item.human_review_state == "HUMAN_PENDING" for item in report.human_review_queue)

    blind_queue = build_human_review_blind_queue(report, packet)
    assert len(blind_queue) == 5
    blind_dump = json.dumps(blind_queue)
    for forbidden in ("STRICT", "IRRELEVANT", "BROAD_ONLY", "Clear visual match", "retrieval_rank", "tvd"):
        assert forbidden not in blind_dump


def test_raw_response_immutability_and_symlink_hardlink_path_containment(tmp_path: Path) -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_fs",
        synthetic_fixture_id="synthetic-fixture-fs",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    records = _build_full_panel_records(packet)
    raw_dir = tmp_path / "raw"
    raw_file = raw_dir / "panel.json"
    raw_bytes = json.dumps(records).encode("utf-8")
    expected_sha = write_immutable_bytes(raw_file, raw_bytes, root=tmp_path)

    with pytest.raises(PanelValidationError) as e_exists:
        write_immutable_bytes(raw_file, b"{}", root=tmp_path)
    assert e_exists.value.code == "RAW_FILE_EXISTS"

    panel_import = import_panel_responses(packet, [raw_file], root=tmp_path)
    assert panel_import.raw_bytes_sha256s == (expected_sha,)
    assert digest_bytes(raw_file.read_bytes()) == expected_sha

    sym = tmp_path / "sym_panel.json"
    sym.symlink_to(raw_file)
    with pytest.raises(PanelValidationError) as e_sym:
        import_panel_responses(packet, [sym], root=tmp_path)
    assert e_sym.value.code == "UNSAFE_SYMLINK"

    hard = tmp_path / "hard_panel.json"
    os.link(raw_file, hard)
    with pytest.raises(PanelValidationError) as e_hard:
        import_panel_responses(packet, [hard], root=tmp_path)
    assert e_hard.value.code == "UNSAFE_HARDLINK"

    outside = tmp_path.parent / "outside.json"
    outside.write_bytes(raw_bytes)
    with pytest.raises(PanelValidationError) as e_escape:
        import_panel_responses(packet, [outside], root=tmp_path)
    assert e_escape.value.code == "PATH_CONTAINMENT_VIOLATION"


def test_offline_isolation_zero_network_and_frozen_protocol_and_erratum_c_origins(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbid(*args, **kwargs):
        raise AssertionError("network access is strictly prohibited in M5")

    monkeypatch.setattr(socket, "socket", _forbid)
    monkeypatch.setattr(socket, "create_connection", _forbid)
    monkeypatch.setattr(urllib.request, "urlopen", _forbid)

    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_offline",
        synthetic_fixture_id="synthetic-fixture-offline",
        candidates=_make_candidates(2),
        intents=_make_intents(1),
    )
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet)),
        packet,
    )
    assert build_human_review_blind_queue(report, packet)

    wt_root = Path(apr.__file__).resolve().parents[2]
    src_tree = ast.parse(Path(apr.__file__).read_text(encoding="utf-8"))
    imported_modules = set()
    for node in ast.walk(src_tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])
    assert imported_modules.isdisjoint({"socket", "urllib", "http", "requests", "httpx", "openai", "google", "PIL"})

    frozen_proto = wt_root / "docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md"
    assert digest_bytes(frozen_proto.read_bytes()) == "2752c2903058ac554e92a8fe8cd0b1029d460f2ae65138d8255c418e94e68f99"

    import gate0.inventory
    import gate3
    from retrieval_quality import metrics, review_input

    for mod in (apr, metrics, review_input, gate0.inventory, gate3):
        assert Path(mod.__file__).resolve().is_relative_to(wt_root)


def test_basis_and_rationale_and_uncertainty_field_constraints() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_fields",
        synthetic_fixture_id="synthetic-fixture-fields",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id

    for bad_basis in ("MEASURED", "MATCHED", "AUDIO_OBSERVED"):
        rec = _make_record(packet, rid, cid, iid, basis=bad_basis)
        with pytest.raises(PanelValidationError) as exc_info:
            import_panel_responses(packet, [rec], allow_partial_coverage=True)
        assert exc_info.value.code == "INVALID_BASIS"

    with pytest.raises(PanelValidationError) as e_basis_strict:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="STRICT", basis="NOT_OBSERVED", image_observed=True)],
            allow_partial_coverage=True,
        )
    assert e_basis_strict.value.code == "INVALID_BASIS_FOR_GRADE"

    with pytest.raises(PanelValidationError) as e_basis_na:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="NOT_ASSESSED", basis="VISUALLY_OBSERVED", image_observed=False)],
            allow_partial_coverage=True,
        )
    assert e_basis_na.value.code == "INVALID_BASIS_FOR_GRADE"

    with pytest.raises(PanelValidationError) as e_rat:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="STRICT", rationale="   ")],
            allow_partial_coverage=True,
        )
    assert e_rat.value.code == "EMPTY_RATIONALE"

    with pytest.raises(PanelValidationError) as e_unc_empty:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="UNCERTAIN", uncertainty=" ")],
            allow_partial_coverage=True,
        )
    assert e_unc_empty.value.code == "EMPTY_UNCERTAINTY"

    with pytest.raises(PanelValidationError) as e_unc_num:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="UNCERTAIN", uncertainty=0.4)],
            allow_partial_coverage=True,
        )
    assert e_unc_num.value.code == "EMPTY_UNCERTAINTY"

    for bad_num in (-0.1, 1.2):
        with pytest.raises(PanelValidationError) as e_unc_rng:
            import_panel_responses(
                packet,
                [_make_record(packet, rid, cid, iid, grade="STRICT", uncertainty=bad_num)],
                allow_partial_coverage=True,
            )
        assert e_unc_rng.value.code == "INVALID_VALUE_RANGE"

    with pytest.raises(PanelValidationError) as e_unc_bool:
        import_panel_responses(
            packet,
            [_make_record(packet, rid, cid, iid, grade="STRICT", uncertainty=True)],
            allow_partial_coverage=True,
        )
    assert e_unc_bool.value.code == "INVALID_FIELD_TYPE"


def test_jsonl_and_invalid_utf8_and_identity_mismatch_fail_closed(tmp_path: Path) -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_jsonl",
        synthetic_fixture_id="synthetic-fixture-jsonl",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    records = _build_full_panel_records(packet)
    jsonl_bytes = ("\n".join(json.dumps(r) for r in records) + "\n").encode("utf-8")
    jsonl_path = tmp_path / "panel.jsonl"
    write_immutable_bytes(jsonl_path, jsonl_bytes, root=tmp_path)
    imported = import_panel_responses(packet, [jsonl_path], root=tmp_path)
    assert imported.panel_status == "COMPLETE"
    assert len(imported.records) == 10

    with pytest.raises(PanelValidationError) as e_utf8:
        import_panel_responses(packet, [b"\xff\xfe\xfd"], allow_partial_coverage=True)
    assert e_utf8.value.code == "INVALID_UTF8"

    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id
    base = _make_record(packet, rid, cid, iid)

    bad_eval = {**base, "eval_id": "eval_wrong"}
    bad_eval["response_hash"] = compute_record_response_hash(bad_eval)
    with pytest.raises(PanelValidationError) as e_eval:
        import_panel_responses(packet, [bad_eval], allow_partial_coverage=True)
    assert e_eval.value.code == "EVAL_ID_MISMATCH"

    bad_run = {**base, "run_id": "unknown_run"}
    bad_run["response_hash"] = compute_record_response_hash(bad_run)
    with pytest.raises(PanelValidationError) as e_run:
        import_panel_responses(packet, [bad_run], allow_partial_coverage=True)
    assert e_run.value.code == "UNDECLARED_RUN_ID"

    bad_fam = {**base, "provider_family": "gemini" if packet.sessions[0].provider_family == "chatgpt" else "chatgpt"}
    bad_fam["response_hash"] = compute_record_response_hash(bad_fam)
    with pytest.raises(PanelValidationError) as e_fam:
        import_panel_responses(packet, [bad_fam], allow_partial_coverage=True)
    assert e_fam.value.code == "PROVIDER_FAMILY_MISMATCH"

    bad_cand = {**base, "candidate_id": "cand_undeclared"}
    bad_cand["response_hash"] = compute_record_response_hash(bad_cand)
    with pytest.raises(PanelValidationError) as e_cand:
        import_panel_responses(packet, [bad_cand], allow_partial_coverage=True)
    assert e_cand.value.code == "UNDECLARED_CANDIDATE_ID"

    bad_intent = {**base, "intent_id": "intent_undeclared"}
    bad_intent["response_hash"] = compute_record_response_hash(bad_intent)
    with pytest.raises(PanelValidationError) as e_int:
        import_panel_responses(packet, [bad_intent], allow_partial_coverage=True)
    assert e_int.value.code == "UNDECLARED_INTENT_ID"

    prohibited_rat = {**base, "rationale": "We claim HUMAN_GOLD_ACCEPTED here."}
    prohibited_rat["response_hash"] = compute_record_response_hash(prohibited_rat)
    with pytest.raises(PanelValidationError) as e_proh:
        import_panel_responses(packet, [prohibited_rat], allow_partial_coverage=True)
    assert e_proh.value.code == "PROHIBITED_CLAIM"

    leaked_rat = {**base, "rationale": "Matched secret_video_0.mp4"}
    leaked_rat["response_hash"] = compute_record_response_hash(leaked_rat)
    with pytest.raises(PanelValidationError) as e_leak:
        import_panel_responses(
            packet,
            [leaked_rat],
            allow_partial_coverage=True,
            forbidden_leakage_values=["secret_video_0.mp4"],
        )
    assert e_leak.value.code == "LEAKAGE_DETECTED"


def test_partial_assessed_split_vs_unanimous_and_dangling_symlink_and_upscaled_fake(tmp_path: Path) -> None:
    bad_cands = _make_candidates(1)
    bad_cands[0]["upscaled_fake"] = True
    with pytest.raises(PanelValidationError) as e_up:
        build_blind_eval_packet(
            eval_id="eval_m5_up",
            synthetic_fixture_id="synthetic-fixture-up",
            candidates=bad_cands,
            intents=_make_intents(1),
        )
    assert e_up.value.code == "UNVERIFIED_UPSCALED_IMAGE"

    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_psplit",
        synthetic_fixture_id="synthetic-fixture-psplit",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    cg_runs = [s.run_id for s in packet.sessions if s.provider_family == "chatgpt"]
    overrides = {
        (cg_runs[3], cid, iid): {"grade": "BROAD_ONLY"},
        (cg_runs[4], cid, iid): {
            "grade": "NOT_ASSESSED",
            "basis": "NOT_OBSERVED",
            "image_observed": False,
            "rationale": "Occluded frame",
        },
    }
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    assert report.cells[0].status == "NEEDS_ADJUDICATION"
    assert report.human_review_queue[0].tier == 2
    assert "INSUFFICIENT_VISUAL_OR_SEMANTIC_UNCERTAINTY" in report.human_review_queue[0].queue_reasons

    other_packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_other",
        synthetic_fixture_id="synthetic-fixture-other",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    imp = import_panel_responses(packet, _build_full_panel_records(packet))
    with pytest.raises(PanelValidationError) as e_mm:
        evaluate_panel_diagnostics(imp, other_packet)
    assert e_mm.value.code == "FREEZE_DIGEST_MISMATCH"

    dangling = tmp_path / "dangling_dir"
    dangling.symlink_to(tmp_path / "nonexistent_target")
    with pytest.raises(PanelValidationError) as e_dang:
        write_immutable_bytes(dangling / "file.json", b"{}", root=tmp_path)
    assert e_dang.value.code == "UNSAFE_SYMLINK"


def test_source_id_and_short_secret_blinding_and_string_leakage_and_prohibited_claims() -> None:
    cands = _make_candidates(1)
    cands[0]["source_id"] = "src-secret-reel-01"
    with pytest.raises(PanelValidationError) as e_src_instr:
        build_blind_eval_packet(
            eval_id="eval_m5_src1",
            synthetic_fixture_id="synthetic-fixture-src1",
            candidates=cands,
            intents=_make_intents(1),
            instructions_text="Check src-secret-reel-01 carefully.",
        )
    assert e_src_instr.value.code == "LEAKAGE_DETECTED"

    cands_img = _make_candidates(1)
    cands_img[0]["source_id"] = "src-secret-reel-01"
    cands_img[0]["image_id"] = "img_src-secret-reel-01"
    with pytest.raises(PanelValidationError) as e_src_img:
        build_blind_eval_packet(
            eval_id="eval_m5_src2",
            synthetic_fixture_id="synthetic-fixture-src2",
            candidates=cands_img,
            intents=_make_intents(1),
        )
    assert e_src_img.value.code == "LEAKAGE_DETECTED"

    short_cands = _make_candidates(1)
    short_cands[0]["frame_id"] = "f1"
    short_cands[0]["occurrence_id"] = "o1"
    short_cands[0]["source_id"] = "s1"
    # Valid packet with short IDs must still build cleanly (no false positive on digests/cand_hex)
    ok_pkt, _ = build_blind_eval_packet(
        eval_id="eval_m5_short_ok",
        synthetic_fixture_id="synthetic-fixture-short-ok",
        candidates=short_cands,
        intents=_make_intents(1),
    )
    assert ok_pkt.eval_id == "eval_m5_short_ok"

    for tok in ("o1", "f1", "s1"):
        with pytest.raises(PanelValidationError) as e_short:
            build_blind_eval_packet(
                eval_id="eval_m5_short_bad",
                synthetic_fixture_id="synthetic-fixture-short-bad",
                candidates=short_cands,
                intents=_make_intents(1),
                instructions_text=f"Inspect {tok} carefully.",
            )
        assert e_short.value.code == "LEAKAGE_DETECTED"

    # String-value compound leakage markers & "10 independent experts"
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_strleak",
        synthetic_fixture_id="synthetic-fixture-strleak",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id
    for marker in (
        "retrieval_rank=1",
        "retrieval_score=0.9876",
        "gold_label=STRICT",
        "human_gold_label=STRICT",
        "other_run_votes=[STRICT]",
        "source_revision_sha256=deadbeef",
    ):
        rec = _make_record(packet, rid, cid, iid, rationale=f"Note {marker}")
        with pytest.raises(PanelValidationError) as e_tok:
            import_panel_responses(packet, [rec], allow_partial_coverage=True)
        assert e_tok.value.code == "LEAKAGE_DETECTED"

    experts_rec = _make_record(packet, rid, cid, iid, rationale="Confirmed by 10 independent experts.")
    with pytest.raises(PanelValidationError) as e_exp:
        import_panel_responses(packet, [experts_rec], allow_partial_coverage=True)
    assert e_exp.value.code == "PROHIBITED_CLAIM"

    full_rep = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet)),
        packet,
    )
    bad_rep = apr.PanelDiagnosticReport(
        **{**full_rep.__dict__, "audit_summary": apr.AuditSampleSummary(
            audit_seed="10 independent experts",
            audit_rate=0.2,
            min_audit_sample=1,
            eligible_count=1,
            sampled_count=1,
            audit_sample_keys=((cid, iid),),
        )}
    )
    with pytest.raises(PanelValidationError) as e_rep_exp:
        report_to_dict(bad_rep)
    assert e_rep_exp.value.code == "PROHIBITED_CLAIM"


def test_symlink_parent_with_root_none_and_darwin_tempdir_containment(tmp_path: Path) -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_symparent",
        synthetic_fixture_id="synthetic-fixture-symparent",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    records = _build_full_panel_records(packet)
    raw_bytes = json.dumps(records).encode("utf-8")

    real_sub = tmp_path / "real_sub"
    real_sub.mkdir()
    resp_file = real_sub / "resp.json"
    write_immutable_bytes(resp_file, raw_bytes, root=tmp_path)

    sym_parent = tmp_path / "sym_parent"
    sym_parent.symlink_to(real_sub)
    with pytest.raises(PanelValidationError) as e_sym_parent:
        import_panel_responses(packet, [sym_parent / "resp.json"], root=None)
    assert e_sym_parent.value.code == "UNSAFE_SYMLINK"

    sym_root = tmp_path / "sym_root"
    sym_root.symlink_to(real_sub)
    with pytest.raises(PanelValidationError) as e_sym_root:
        import_panel_responses(packet, [sym_root / "resp.json"], root=sym_root)
    assert e_sym_root.value.code == "UNSAFE_SYMLINK"

    # Unresolved OS prefix (e.g. /var/... on macOS via tempfile.mkdtemp) must remain usable
    mkdtemp_dir = Path(tempfile.mkdtemp())
    try:
        unres_file = mkdtemp_dir / "resp.json"
        write_immutable_bytes(unres_file, raw_bytes, root=mkdtemp_dir)
        imp = import_panel_responses(packet, [unres_file], root=mkdtemp_dir)
        assert imp.panel_status == "COMPLETE"
        imp_none = import_panel_responses(packet, [unres_file], root=None)
        assert imp_none.panel_status == "COMPLETE"
    finally:
        for p in mkdtemp_dir.iterdir():
            p.unlink()
        mkdtemp_dir.rmdir()


def test_unreadable_candidate_rejects_observation_or_grading_and_allows_not_assessed() -> None:
    cands = _make_candidates(1)
    cands[0]["readable"] = False
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_unreadable",
        synthetic_fixture_id="synthetic-fixture-unreadable",
        candidates=cands,
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id

    strict_rec = _make_record(packet, rid, cid, iid, grade="STRICT", image_observed=True, basis="VISUALLY_OBSERVED")
    with pytest.raises(PanelValidationError) as e_strict:
        import_panel_responses(packet, [strict_rec], allow_partial_coverage=True)
    assert e_strict.value.code == "UNREADABLE_IMAGE_GRADED"

    unc_rec = _make_record(
        packet,
        rid,
        cid,
        iid,
        grade="UNCERTAIN",
        image_observed=False,
        basis="NOT_OBSERVED",
        uncertainty="Low quality",
    )
    with pytest.raises(PanelValidationError) as e_unc:
        import_panel_responses(packet, [unc_rec], allow_partial_coverage=True)
    assert e_unc.value.code == "UNREADABLE_IMAGE_GRADED"

    na_overrides = {
        (s.run_id, cid, iid): {
            "grade": "NOT_ASSESSED",
            "basis": "NOT_OBSERVED",
            "image_observed": False,
            "rationale": "Image marked unreadable in packet",
        }
        for s in packet.sessions
    }
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, na_overrides)),
        packet,
    )
    assert report.cells[0].status == "NOT_ASSESSED"


def test_lone_surrogates_and_non_finite_float_overflow_fail_closed() -> None:
    with pytest.raises(PanelValidationError) as e_inf:
        apr.strict_json_loads('{"x": 1e500}')
    assert e_inf.value.code == "NON_FINITE_JSON"

    with pytest.raises(PanelValidationError) as e_ninf:
        apr.strict_json_loads('{"x": -1e500}')
    assert e_ninf.value.code == "NON_FINITE_JSON"

    with pytest.raises(PanelValidationError) as e_sur_json:
        apr.strict_json_loads(b'{"x": "\\ud800"}')
    assert e_sur_json.value.code == "INVALID_UTF8"

    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_surrogate",
        synthetic_fixture_id="synthetic-fixture-surrogate",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    rid = packet.sessions[0].run_id
    base = _make_record(packet, rid, cid, iid)
    raw_json_surrogate = json.dumps(base).replace(
        base["rationale"],
        "bad\\ud800char",
    ).encode("utf-8")
    with pytest.raises(PanelValidationError) as e_imp_sur:
        import_panel_responses(packet, [raw_json_surrogate], allow_partial_coverage=True)
    assert e_imp_sur.value.code == "INVALID_UTF8"

    with pytest.raises(PanelValidationError) as e_str_sur:
        import_panel_responses(packet, ['{"rationale": "\ud800"}'], allow_partial_coverage=True)
    assert e_str_sur.value.code == "INVALID_UTF8"


def test_validate_packet_eval_id_intent_uniqueness_and_blind_queue_binding() -> None:
    packet, _ = build_blind_eval_packet(
        eval_id="eval_m5_bind",
        synthetic_fixture_id="synthetic-fixture-bind",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )

    bad_eval_pkt = apr.BlindEvalPacket(**{**packet.__dict__, "eval_id": "BAD EVAL!"})
    with pytest.raises(PanelValidationError) as e_eval:
        validate_blind_eval_packet(bad_eval_pkt)
    assert e_eval.value.code == "INVALID_FIELD_TYPE"

    dup_intents = (packet.intents[0], packet.intents[0])
    digests = apr._packet_digest_payloads(
        eval_id=packet.eval_id,
        synthetic_fixture_id=packet.synthetic_fixture_id,
        rubric_version=packet.rubric_version,
        presentation_seed=packet.presentation_seed,
        instructions_text=packet.instructions_text,
        candidates=packet.candidates,
        intents=dup_intents,
        sessions=packet.sessions,
        presentation_permutations=packet.presentation_permutations,
        response_schema=packet.response_schema,
        bridge_digest=packet.bridge_digest,
    )
    dup_pkt = apr.BlindEvalPacket(
        **{
            **packet.__dict__,
            "intents": dup_intents,
            "intents_digest": digests["intents_digest"],
            "manifest_digest": digests["manifest_digest"],
            "packet_digest": digests["packet_digest"],
        }
    )
    with pytest.raises(PanelValidationError) as e_dup:
        validate_blind_eval_packet(dup_pkt)
    assert e_dup.value.code == "DUPLICATE_INTENT_ID"

    other_pkt, _ = build_blind_eval_packet(
        eval_id="eval_m5_bind_other",
        synthetic_fixture_id="synthetic-fixture-bind-other",
        candidates=_make_candidates(1),
        intents=_make_intents(1),
    )
    cid, iid = packet.candidate_ids[0], packet.intent_ids[0]
    overrides = {
        (s.run_id, cid, iid): {"grade": "IRRELEVANT" if s.provider_family == "gemini" else "STRICT"}
        for s in packet.sessions
    }
    report = evaluate_panel_diagnostics(
        import_panel_responses(packet, _build_full_panel_records(packet, overrides)),
        packet,
    )
    with pytest.raises(PanelValidationError) as e_bind:
        build_human_review_blind_queue(report, other_pkt)
    assert e_bind.value.code == "FREEZE_DIGEST_MISMATCH"
