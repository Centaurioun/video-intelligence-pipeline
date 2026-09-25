"""R3 fidelity regressions for the Gate-0 schema validator and safety flags.

These tests encode the confirmed, reproduced defects found by the adversarial
falsification lanes.  Each one fails on the pre-repair tree and passes only
after the narrow repair in ``scripts/verify-gate0.py`` /
``schemas/gate0/*.json``:

* DEFECT 1 - the embedded ``pattern`` implementation used Python ``re``
  semantics, so a trailing newline satisfied an anchored pattern and Unicode
  digits satisfied ``\\d``.  Both were FALSE PASSES.
* DEFECT 2 - ``run_manifest.json`` rejected the frozen producer's own
  ``artifact_type`` vocabulary (registry filenames contain a dot) and declared
  lowercase representation enums that ``gate0.contracts.validator`` contradicts.
* DEFECT 3 - ``runtime_and_failure_ledger.json`` ``$defs.event`` omitted
  properties that the frozen validator/emitters require.
* DEFECT 4 - the ``EGRESS_BLOCKED`` conditional was unsatisfiable, so its
  ``then`` clause never constrained a real event.
* DEFECT 5 - ``--deny-network`` and ``--no-provider`` were string stubs.

No third-party package (``jsonschema`` included) is used or required.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
VERIFIER_PATH = ROOT / "scripts" / "verify-gate0.py"
SCHEMA_ROOT = ROOT / "schemas" / "gate0"
FIXTURE_ROOT = ROOT / "tests/gate0/fixtures/semantic-closure"
REGISTRY = json.loads((SCHEMA_ROOT / "registry.json").read_text(encoding="utf-8"))
DIGEST = "a" * 64
ARABIC_INDIC = str.maketrans("0123456789", "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")


def _load_verifier():
    spec = importlib.util.spec_from_file_location("gate0_verifier_fidelity_under_test", VERIFIER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def verifier():
    return _load_verifier()


def _schema(name: str) -> dict:
    return json.loads((SCHEMA_ROOT / REGISTRY["schemas"][name]).read_text(encoding="utf-8"))


def _run(*args: object, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VERIFIER_PATH), *[str(item) for item in args]],
        cwd=cwd,
        text=True,
        capture_output=True,
    )


def _run_script(script: Path, *args: object, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *[str(item) for item in args]],
        cwd=cwd,
        text=True,
        capture_output=True,
    )


# ---------------------------------------------------------------------------
# A fully schema-valid candidate root (the frozen producer shape).
#
# ``tests/gate0/fixtures/semantic-closure`` is deliberately *incomplete* (it is
# the foreign-key/closure fixture and must fail schema enforcement), so the
# fidelity tests build a complete, machine-readable candidate root locally.
# ---------------------------------------------------------------------------

def _envelope(record_id: str, record_type: str, payload: dict) -> dict:
    return {
        "record_id": record_id,
        "record_type": record_type,
        "record_schema_version": "gate0.v1",
        "record_digest": DIGEST,
        "payload": payload,
    }


def _valid_run_manifest() -> dict:
    return {
        "schema_version": "gate0.run_manifest.v1",
        "run_id": "run_1",
        "gate_owner_id": "owner_1",
        "source_revision_ids": ["rev_1"],
        "config_digest": DIGEST,
        "dependency_lock_digest": DIGEST,
        "policy_decision_ids": ["policy_decision_1"],
        "thresholds": {
            "semantic_hit_at_10_num": 0, "semantic_hit_at_10_den": 1,
            "paired_lift_num": 0, "paired_lift_den": 1,
            "family_hit_at_10_num": 0, "family_hit_at_10_den": 1,
        },
        "runtime": {
            "python_version": "3.11.9", "os_release_digest": DIGEST,
            "runtime_executable_digest": DIGEST, "dependency_lock_digest": DIGEST,
            "config_digest": DIGEST, "blas_thread_control_digest": DIGEST,
            "tool_environment_digest": DIGEST,
        },
        "sandbox": {
            "bwrap_path": "/usr/bin/bwrap", "bwrap_version": "0.0.0",
            "bwrap_digest": DIGEST, "interpreter_path": "/usr/bin/python3",
            "interpreter_version": "3.11.9", "interpreter_digest": DIGEST,
            "read_only_mounts": ["REPO_ROOT"], "writable_mounts": ["OUTPUT_ROOT"],
            "clearenv": True, "net_unshared": True, "argv_digest": DIGEST,
            "mount_policy_digest": DIGEST, "child_network_sentinel": True,
        },
        "invocations": [],
        "blinding": {
            "mapping_version": "v1", "blind_mapping_digest": DIGEST, "token_map": [],
            "reviewer_count": 1, "reviewer_visible_fields": ["arm"],
            "reviewer_hidden_fields": ["model"], "access_scope": "T08_only",
        },
        "stage_transitions": [],
        "attempts": [],
        "artifact_envelopes": [],
        "representations": [],
        "repeat_comparisons": [],
        "status": "SUCCEEDED",
    }


def _valid_candidate_documents() -> dict:
    return {
        "source_manifest.json": _envelope(
            "source_manifest_1", "occurrence_revision",
            {
                "occurrence_id": "occurrence_1", "revision_id": "rev_1", "content_id": "content_1",
                "locator": "synthetic://archive/one", "byte_count": 1, "digest_algorithm": "sha256",
                "content_digest": DIGEST, "stream_refs": [{"stream_index": 0, "stream_type": "video"}],
                "probe_ref": "probe_1", "discovery_authorization_id": "auth_1",
                "source_status": "INCLUDED", "relation_ids": [],
            },
        ),
        "discovery_authorizations.jsonl": _envelope(
            "discovery_authorization_1", "discovery_authorization",
            {
                "discovery_authorization_id": "auth_1", "occurrence_scope": ["occurrence_1"],
                "locator_scope": ["synthetic://archive/one"], "authority": "synthetic-authority",
                "purpose": "DISCOVER", "operations": ["DISCOVER"], "expires_at": "2099-01-01T00:00:00Z",
                "decision": "ALLOW", "decision_digest": DIGEST, "policy_decision_id": "policy_decision_1",
            },
        ),
        "policy_decisions.jsonl": _envelope(
            "policy_decision_1", "policy_decision",
            {
                "policy_decision_id": "policy_decision_1", "revision_scope": ["rev_1"],
                "purpose": "PROCESS", "sensitivity_consent": "SYNTHETIC",
                "allowed_artifact_types": ["source_manifest"], "retention_class": "SOURCE_REFERENCE",
                "expires_at": "2099-01-01T00:00:00Z", "egress_manifest_digest": DIGEST,
                "decision": "ALLOW", "effective_at_use": True,
            },
        ),
        "split_manifest.json": _envelope(
            "split_manifest_1", "split_allocation",
            {
                "split_version": "v1", "relation_component_id": "component_1",
                "allocation": "DEVELOPMENT", "frozen_at": "2026-01-01T00:00:00Z",
                "relation_inventory_digest": DIGEST, "leakage_status": "VALID",
            },
        ),
        "queries.jsonl": _envelope(
            "query_1", "query",
            {
                "query_id": "query_1", "text": "synthetic query", "family": "APPEARANCE",
                "presence": "POSITIVE", "split": "DEVELOPMENT", "query_version": "v1",
                "query_version_digest": DIGEST,
            },
        ),
        "gold_events.jsonl": _envelope(
            "gold_event_1", "gold_event",
            {
                "assertion_id": "assertion_1", "interval_id": "interval_1", "query_id": "query_1",
                "revision_id": "rev_1", "reviewer_id": "reviewer_1", "grade": 1,
                "rationale": "synthetic", "label_version": "v1", "review_status": "ACCEPTED",
                "evidence_class": "MEASURED", "stream_index": 0, "time_domain": "SOURCE_PTS",
                "origin": {"numerator": 0, "denominator": 1},
                "start": {"numerator": 0, "denominator": 1},
                "end": {"numerator": 1, "denominator": 1},
                "time_base": {"numerator": 1, "denominator": 25},
                "endpoint_semantics": "HALF_OPEN", "precision": "tick",
                "producer_attempt_id": "attempt_1", "refinement_eligibility": "ELIGIBLE",
            },
        ),
        "window_judgments.jsonl": _envelope(
            "window_judgment_1", "window_judgment",
            {
                "judgment_id": "judgment_1", "assertion_id": "assertion_1", "query_id": "query_1",
                "window_id": "window_1", "arm_id": "arm_1", "reviewer_id": "reviewer_1",
                "grade": 1, "ambiguity": "NONE", "review_status": "ACCEPTED",
            },
        ),
        "window_sample_manifest.jsonl": _envelope(
            "sample_target_1", "sample_target",
            {
                "target_id": "target_1", "window_id": "window_1", "interval_id": "interval_1",
                "tick": 0, "target_offset": {"numerator": 0, "denominator": 1},
                "pts_status": "AMBIGUOUS", "coverage_status": "SELECTED", "mapping_ref": "target_1-f0", "normalized_pts": {"numerator": 0, "denominator": 1},
                "stream_index": 0, "dts_ticks": 1234, "frame_index": 7,
                "source_frame_identity": "frame_identity_1",
            },
        ),
        "ranked_candidates.jsonl": _envelope(
            "ranked_candidate_1", "ranked_candidate",
            {
                "candidate_id": "candidate_1", "query_id": "query_1",
                "representation_id": "representation_1", "score_status": "FINITE",
                "coverage_status": "SELECTED", "gold_accessed": False, "score": 1.0, "rank": 1,
            },
        ),
        "run_manifest.json": _valid_run_manifest(),
        "runtime_and_failure_ledger.json": {
            "schema_version": "gate0.runtime_and_failure_ledger.v1", "events": [],
        },
        "metrics.json": {"schema_version": "gate0.metrics.v1", "metrics": []},
    }


def _write_valid_candidate_root(tmp_path: Path, documents: dict | None = None) -> Path:
    root = tmp_path / "candidate"
    root.mkdir()
    (root / "gate_decision.md").write_text(
        (FIXTURE_ROOT / "gate_decision.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    for name, document in (documents or _valid_candidate_documents()).items():
        text = json.dumps(document) + "\n" if name.endswith(".jsonl") else json.dumps(document)
        (root / name).write_text(text, encoding="utf-8")
    assert set(p.name for p in root.iterdir()) == set(REGISTRY["artifacts"])
    return root


# ---------------------------------------------------------------------------
# DEFECT 1 - pattern fidelity (false PASS) and lower-severity format gaps.
# ---------------------------------------------------------------------------

def test_anchored_pattern_rejects_a_trailing_newline(verifier):
    """Python ``$`` matches before a trailing newline; JSON Schema ``$`` does not."""
    schema = {
        "type": "object", "required": ["record_digest"],
        "properties": {"record_digest": {"type": "string", "pattern": "^[a-f0-9]{64}$"}},
    }
    errors = verifier.validate_instance({"record_digest": "a" * 64 + "\n"}, schema)
    assert errors, "a trailing newline satisfied an anchored digest pattern (false PASS)"


def test_anchored_pattern_rejects_unicode_digits(verifier):
    """Python ``\\d`` is Unicode-aware; ECMA-262 ``\\d`` is ASCII-only."""
    schema = {
        "type": "object", "required": ["frozen_at"],
        "properties": {"frozen_at": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"}},
    }
    value = "2026-01-01T00:00:00Z".translate(ARABIC_INDIC)
    errors = verifier.validate_instance({"frozen_at": value}, schema)
    assert errors, "Unicode digits satisfied an ASCII time pattern (false PASS)"


def test_pattern_still_accepts_well_formed_values(verifier):
    schema = {
        "type": "object", "required": ["record_digest"],
        "properties": {"record_digest": {"type": "string", "pattern": "^[a-f0-9]{64}$"}},
    }
    assert verifier.validate_instance({"record_digest": "a" * 64}, schema) == []


def test_unescaped_dollar_and_literal_dollar_are_handled(verifier):
    schema = {"type": "object", "required": ["v"], "properties": {"v": {"type": "string", "pattern": r"^a\$b$"}}}
    assert verifier.validate_instance({"v": "a$b"}, schema) == []
    assert verifier.validate_instance({"v": "a$b\n"}, schema) != []


def test_trailing_newline_digest_is_rejected_end_to_end(tmp_path):
    """The reproduced end-to-end false PASS on ``source_manifest.record_digest``."""
    documents = _valid_candidate_documents()
    documents["source_manifest.json"]["record_digest"] = "a" * 64 + "\n"
    root = _write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID:" in result.stderr, result.stderr


def test_unicode_digit_timestamp_is_rejected_end_to_end(tmp_path):
    """The reproduced end-to-end false PASS on ``split_manifest.payload.frozen_at``."""
    documents = _valid_candidate_documents()
    documents["split_manifest.json"]["payload"]["frozen_at"] = "2026-01-01T00:00:00Z".translate(ARABIC_INDIC)
    root = _write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID:" in result.stderr, result.stderr


def test_integer_accepts_an_integral_json_number_and_rejects_a_fraction(verifier):
    """JSON has one number type; an integral float is an integer, ``1.5`` is not."""
    schema = {"type": "object", "required": ["n"], "properties": {"n": {"type": "integer"}}}
    assert verifier.validate_instance({"n": 1.0}, schema) == []
    assert verifier.validate_instance({"n": 1}, schema) == []
    assert verifier.validate_instance({"n": 1.5}, schema) != []
    assert verifier.validate_instance({"n": True}, schema) != []


def test_date_time_format_accepts_an_rfc3339_leap_second(verifier):
    schema = {"type": "object", "required": ["t"], "properties": {"t": {"type": "string", "format": "date-time"}}}
    assert verifier.validate_instance({"t": "2026-12-31T23:59:60Z"}, schema) == []
    assert verifier.validate_instance({"t": "2026-06-30T23:59:60+00:00"}, schema) == []
    assert verifier.validate_instance({"t": "2026-12-31T23:59:61Z"}, schema) != []


# ---------------------------------------------------------------------------
# DEFECT 2 - the schema must match the frozen producer.
# ---------------------------------------------------------------------------

def test_run_manifest_artifact_type_enum_is_the_frozen_registry_vocabulary():
    schema = _schema("run_manifest.json")
    expected = list(REGISTRY["artifacts"])
    assert sorted(schema["$defs"]["artifact_type"]["enum"]) == sorted(expected)
    for location in (
        schema["$defs"]["envelope"]["properties"]["artifact_type"],
        schema["$defs"]["ref"]["properties"]["artifact_type"],
    ):
        assert location == {"$ref": "#/$defs/artifact_type"}, location
    # $defs.id is also used for genuine opaque ids and must keep rejecting dots.
    assert schema["$defs"]["id"]["pattern"] == "^[a-z0-9][a-z0-9_-]{0,127}$"


def test_opaque_id_still_rejects_a_dotted_artifact_type(verifier):
    schema = _schema("run_manifest.json")
    schema = {**schema, "properties": {"run_id": schema["$defs"]["id"]}, "required": ["run_id"]}
    manifest = {"run_id": "source_manifest.json"}
    assert verifier.validate_instance(manifest, schema) != []


def test_frozen_artifact_envelope_and_ref_conform_to_the_schema(verifier):
    sys.path.insert(0, str(ROOT / "src"))
    from gate0.contracts.types import ArtifactEnvelope, ArtifactRef

    ref = ArtifactRef("artifact_source", DIGEST, "source_manifest.json")
    envelope = ArtifactEnvelope.create("metrics.json", {"synthetic": True})
    envelope = type(envelope)(**{**envelope.__dict__, "input_artifact_refs": (ref,)})
    manifest = _valid_run_manifest()
    manifest["artifact_envelopes"] = [envelope.to_dict()]
    assert verifier.validate_instance(manifest, _schema("run_manifest.json")) == [], envelope.to_dict()


def test_representations_schema_matches_the_frozen_producer_and_validator():
    schema = _schema("run_manifest.json")["$defs"]["representation"]["properties"]
    assert "MEAN_TARGET_SLOTS" in schema["pooling"]["enum"]
    assert "L2" in schema["normalization"]["enum"]
    assert "COSINE" in schema["metric"]["enum"]
    assert "SUCCEEDED" in schema["representation_status"]["enum"]
    assert "float64" in schema["dtype"]["enum"]


def test_frozen_representation_record_conforms_to_the_schema(verifier):
    sys.path.insert(0, str(ROOT / "src"))
    from gate0.adapters.embedding import FakeEmbeddingAdapter
    from gate0.arms.semantic import embed_windows
    from gate0.temporal import Rational, SampleTarget

    rows = [
        SampleTarget(f"target_{tick}", "window_0", "interval_0", tick, Rational(tick, 2), None, None,
                     "VALID", "SUCCEEDED", f"frame_{tick}")
        for tick in range(4)
    ]
    pixels = {f"frame_{tick}": f"pixels-{tick}".encode() for tick in range(4)}
    adapter = FakeEmbeddingAdapter({value: (1.0, 0.0, 0.0, 1.0) for value in pixels.values()})
    produced = embed_windows(rows, adapter, pixels_by_frame=pixels, revision_id="rev_1",
                             sampling_manifest_digest=DIGEST, generation_attempt_id="attempt_1")
    assert len(produced) == 1
    manifest = _valid_run_manifest()
    manifest["representations"] = [produced[0].to_dict()]
    errors = verifier.validate_instance(manifest, _schema("run_manifest.json"))
    assert errors == [], errors


def test_valid_candidate_root_with_producer_envelopes_is_accepted_end_to_end(tmp_path):
    sys.path.insert(0, str(ROOT / "src"))
    from gate0.contracts.types import ArtifactEnvelope

    documents = _valid_candidate_documents()
    documents["run_manifest.json"]["artifact_envelopes"] = [
        ArtifactEnvelope.create("source_manifest.json", documents["source_manifest.json"]).to_dict()
    ]
    root = _write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "schemas=PASS" in result.stdout


# ---------------------------------------------------------------------------
# DEFECT 3 - real ledger emitters must conform.
# ---------------------------------------------------------------------------

def _ledger(events: list) -> dict:
    return {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": events}


def _preflight_sentinel_rows() -> list:
    sys.path.insert(0, str(ROOT / "src"))
    from gate0.launcher_attestation import sentinel_ledger_events

    rows = []
    for event in sentinel_ledger_events(run_id="run_1", attempt_id="attempt_preflight_1",
                                        policy_decision_id="policy_decision_1",
                                        egress_manifest_digest=DIGEST, now="1970-01-01T00:00:00Z"):
        row = event.copy()
        row.update({"event_type": "EGRESS_BLOCKED", "affected_refs": [],
                    "reason": "child network denied", "occurred_at": "1970-01-01T00:00:00Z"})
        rows.append(row)
    return rows


def test_real_preflight_sentinel_rows_conform(verifier):
    rows = _preflight_sentinel_rows()
    assert len(rows) == 4
    assert verifier.validate_instance(_ledger(rows), _schema("runtime_and_failure_ledger.json")) == []


def test_real_invalidation_and_rollback_rows_conform(verifier):
    sys.path.insert(0, str(ROOT / "src"))
    from gate0.failure import invalidation_event, rollback_event

    events = [
        invalidation_event("attempt_1", ["artifact_a"], reason="crossed-policy",
                           authority="gate0-owner", now="1970-01-01T00:00:00Z").to_dict(),
        rollback_event("attempt_1", ["artifact_a"], before_status="AVAILABLE", after_status="QUARANTINED",
                       trigger="rollback", actor="gate0-owner", quarantine_destination="quarantine",
                       now="1970-01-01T00:00:00Z").to_dict(),
    ]
    errors = verifier.validate_instance(_ledger(events), _schema("runtime_and_failure_ledger.json"))
    assert errors == [], errors


def test_checked_in_ledger_events_conform(verifier):
    ledger = json.loads((FIXTURE_ROOT / "runtime_and_failure_ledger.json").read_text(encoding="utf-8"))
    errors = verifier.validate_instance(ledger, _schema("runtime_and_failure_ledger.json"))
    assert errors == [], errors


# ---------------------------------------------------------------------------
# DEFECT 4 - the EGRESS_BLOCKED conditional must be reachable and meaningful.
# ---------------------------------------------------------------------------

def _egress_blocked_row(**overrides) -> dict:
    row = {
        "event_id": "sentinel_dns", "event_type": "EGRESS_BLOCKED", "attempt_id": "attempt_preflight_1",
        "affected_refs": [], "reason": "sentinel", "occurred_at": "2026-01-01T00:00:00Z",
        "policy_decision_id": "policy_decision_1", "tool_identity": "child-network-sentinel",
        "destination": "dns://sentinel.invalid", "protocol": "DNS", "attempted_bytes": 1,
        "transmitted_bytes": 0, "payload": None, "decision": "DENY", "outcome": "BLOCKED",
    }
    row.update(overrides)
    return row


def test_egress_blocked_conforming_row_is_accepted(verifier):
    errors = verifier.validate_instance(_ledger([_egress_blocked_row()]), _schema("runtime_and_failure_ledger.json"))
    assert errors == [], errors


def test_egress_blocked_violating_row_is_rejected_by_the_conditional(verifier):
    row = _egress_blocked_row(decision="ALLOW", outcome="ALLOW", transmitted_bytes=999, payload={"leak": True})
    errors = verifier.validate_instance(_ledger([row]), _schema("runtime_and_failure_ledger.json"))
    assert any("then.transmitted_bytes" in error or "const 0" in error for error in errors), errors
    assert any("then.decision" in error or "const 'DENY'" in error for error in errors), errors
    assert any("then.payload" in error for error in errors), errors


def test_egress_blocked_row_without_a_decision_is_rejected(verifier):
    row = _egress_blocked_row()
    del row["decision"]
    del row["outcome"]
    errors = verifier.validate_instance(_ledger([row]), _schema("runtime_and_failure_ledger.json"))
    assert any("decision" in error for error in errors), errors
    assert any("outcome" in error for error in errors), errors


def test_egress_blocked_violation_exits_30_end_to_end(tmp_path):
    documents = _valid_candidate_documents()
    documents["runtime_and_failure_ledger.json"] = _ledger([
        _egress_blocked_row(transmitted_bytes=999, payload={"leak": True})
    ])
    root = _write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID:" in result.stderr, result.stderr
    assert "EGRESS_BLOCKED" not in result.stderr  # the failure must name the property, not shout


def test_dead_conditional_warning_is_gone(verifier):
    warnings = verifier.check_schema_warnings(_schema("runtime_and_failure_ledger.json"),
                                              name="runtime_and_failure_ledger.json")
    assert warnings == [], warnings


# ---------------------------------------------------------------------------
# DEFECT 5 - static safety flags must be real and fail closed.
# ---------------------------------------------------------------------------

def _clone_verifier_tree(tmp_path: Path) -> Path:
    tree = tmp_path / "tree"
    (tree / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFIER_PATH, tree / "scripts" / "verify-gate0.py")
    shutil.copy2(ROOT / "scripts" / "gate0-run.sh", tree / "scripts" / "gate0-run.sh")
    shutil.copytree(ROOT / "src", tree / "src", ignore=shutil.ignore_patterns("__pycache__"))
    return tree


def test_deny_network_passes_on_the_real_launcher_tree():
    result = _run("--deny-network")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "deny_network=PASS" in result.stdout


def test_deny_network_fails_when_the_real_argv_template_loses_network_isolation(tmp_path):
    tree = _clone_verifier_tree(tmp_path)
    launcher = tree / "src" / "gate0" / "launcher_attestation.py"
    text = launcher.read_text(encoding="utf-8")
    assert "--unshare-net" in text
    launcher.write_text(text.replace('"--unshare-net", ', "").replace(', "--unshare-net"', ""),
                        encoding="utf-8")
    result = _run_script(tree / "scripts" / "verify-gate0.py", "--deny-network", cwd=tree)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "VERIFY_INVALID:" in result.stderr, result.stderr


def test_deny_network_fails_when_die_with_parent_is_removed(tmp_path):
    tree = _clone_verifier_tree(tmp_path)
    launcher = tree / "src" / "gate0" / "launcher_attestation.py"
    text = launcher.read_text(encoding="utf-8")
    launcher.write_text(text.replace('"--die-with-parent", ', ""), encoding="utf-8")
    result = _run_script(tree / "scripts" / "verify-gate0.py", "--deny-network", cwd=tree)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "VERIFY_INVALID:" in result.stderr, result.stderr


def test_no_provider_passes_on_the_real_tree_including_the_egress_sentinel():
    result = _run("--no-provider")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "no_provider=PASS" in result.stdout


def test_no_provider_detects_a_socket_call_surface(tmp_path):
    tree = _clone_verifier_tree(tmp_path)
    module = tree / "src" / "gate0" / "egress.py"
    module.write_text(
        module.read_text(encoding="utf-8")
        + "\n\nimport socket\n\n\ndef _unexpected_connection():\n"
          "    return socket.create_connection((\"127.0.0.1\", 1), timeout=1)\n",
        encoding="utf-8",
    )
    result = _run_script(tree / "scripts" / "verify-gate0.py", "--no-provider", cwd=tree)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "VERIFY_INVALID:" in result.stderr, result.stderr


@pytest.mark.parametrize("module", ["requests", "httpx", "aiohttp", "boto3", "openai", "google.generativeai"])
def test_no_provider_detects_provider_sdk_imports(tmp_path, module):
    tree = _clone_verifier_tree(tmp_path)
    target = tree / "src" / "gate0" / "adapters" / "embedding.py"
    target.write_text(target.read_text(encoding="utf-8") + f"\n\nimport {module}\n", encoding="utf-8")
    result = _run_script(tree / "scripts" / "verify-gate0.py", "--no-provider", cwd=tree)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "VERIFY_INVALID:" in result.stderr, result.stderr


def test_no_provider_does_not_flag_urllib_parse(tmp_path):
    result = _run("--no-provider")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "urllib.parse" not in result.stderr
